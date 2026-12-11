"""
edi_data.py — Phase 0 deliverable: the shared cleaning + alignment module.

The single source of truth for loading TON_IoT and Bot-IoT. Implements every rule in
DOCUMENTATION/Phase 0/06_PREPROCESSING_CONTRACT.md. Members B, C and D import from here;
nobody writes their own loader.

    from edi_data import build_aligned, load_aligned, trivial_baseline, evaluate

    build_aligned(TON_DIR, BOT_DIR, OUT_DIR)      # once — writes versioned parquet
    ds = load_aligned(OUT_DIR)                    # everywhere else

Rules implemented (numbered as in 06):
  1  Bot-IoT concatenated across all four Full5pc files and shuffled. Never split by file.
  2  TON_IoT read by header NAME; shard 6's extra `uid` handled; sampled across all shards.
  3a Training sets deduplicated BEFORE the split.
  3b Cross-network targets NEVER deduplicated — natural distribution.
  4  Identifier, redundant-encoding and per-IP-aggregate leakage columns excluded.
  5  Six aligned features; Bot-IoT renamed to TON_IoT's names.
  6  macro-F1 / balanced accuracy reported against the trivial always-attack baseline.
  8  Target attack-type distribution printed for coverage checking.
  9  Concept-shift screen available for any new dataset pair.
 10  Seeds fixed and recorded in the manifest.
"""
from __future__ import annotations
import glob, json, os
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd
from sklearn.metrics import (balanced_accuracy_score, classification_report, confusion_matrix,
                             f1_score, roc_auc_score)

# --------------------------------------------------------------------------- Rule 5
FEATURES = ["proto", "duration", "src_bytes", "dst_bytes", "src_pkts", "dst_pkts"]
NUMERIC = FEATURES[1:]
CATEGORICAL = ["proto"]
LABEL = "label"                       # 0 = benign, 1 = attack (both datasets agree)
PROTO_MAP = {"tcp": 0, "udp": 1, "icmp": 2}          # everything else -> 3

BOT_RENAME = {"dur": "duration", "sbytes": "src_bytes", "dbytes": "dst_bytes",
              "spkts": "src_pkts", "dpkts": "dst_pkts", "attack": LABEL}

# --------------------------------------------------------------------------- Rule 4
BOT_EXCLUDE = [
    # identifiers
    "pkSeqID", "stime", "ltime", "saddr", "daddr", "sport", "dport", "seq",
    # redundant numeric encodings of columns we already have
    "flgs_number", "proto_number", "state_number",
    # per-IP aggregates computed over the whole capture == label leakage
    "TnBPSrcIP", "TnBPDstIP", "TnP_PSrcIP", "TnP_PDstIP", "TnP_PerProto", "TnP_Per_Dport",
    "AR_P_Proto_P_SrcIP", "AR_P_Proto_P_DstIP", "N_IN_Conn_P_DstIP", "N_IN_Conn_P_SrcIP",
    "AR_P_Proto_P_Sport", "AR_P_Proto_P_Dport",
    "Pkts_P_State_P_Protocol_P_DestIP", "Pkts_P_State_P_Protocol_P_SrcIP",
    # Zeek<->Argus state vocabularies do not overlap; a crosswalk is indefensible
    "state",
]
TON_EXCLUDE = ["ts", "uid", "src_ip", "dst_ip", "src_port", "dst_port", "conn_state"]

SEEDS = {"sample": 7, "split": 11, "model": 0}


@dataclass
class Aligned:
    """Everything downstream phases need, with the train/test contract already applied."""
    ton_train: pd.DataFrame      # deduplicated  (Rule 3a)
    bot_train: pd.DataFrame      # deduplicated  (Rule 3a)
    ton_target: pd.DataFrame     # NATURAL       (Rule 3b)
    bot_target: pd.DataFrame     # NATURAL       (Rule 3b)
    manifest: dict

    def X(self, df: pd.DataFrame) -> np.ndarray:
        """Feature matrix in the canonical column order with proto encoded."""
        M = df[FEATURES].copy()
        M["proto"] = M["proto"].map(PROTO_MAP).fillna(3).astype(int)
        return M.to_numpy(dtype=float)

    def y(self, df: pd.DataFrame) -> np.ndarray:
        return df[LABEL].to_numpy(dtype=int)


# --------------------------------------------------------------------------- helpers
def _coerce(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c].replace("-", np.nan), errors="coerce")
    for c in CATEGORICAL:
        df[c] = df[c].astype(str).str.strip().str.lower()
    df[LABEL] = pd.to_numeric(df[LABEL], errors="coerce")
    return df.dropna(subset=NUMERIC + [LABEL]).reset_index(drop=True)


def dedup(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 3a. Apply to TRAINING data only — never to a cross-network target."""
    return df.drop_duplicates(subset=FEATURES + [LABEL]).reset_index(drop=True)


# --------------------------------------------------------------------------- loaders
def load_ton(ton_usnw_dir: str, kaggle_csv: str | None = None,
             shards: list[int] | None = None, verbose: bool = True) -> pd.DataFrame:
    """Rule 2. Read by header NAME across all 23 shards. Shard 6's extra `uid` is dropped
    automatically because we select columns by name."""
    want = FEATURES + [LABEL, "type"]
    shards = shards or list(range(1, 24))
    frames = []
    for i in shards:
        p = os.path.join(ton_usnw_dir, f"Network_dataset_{i}.csv")
        if not os.path.exists(p):
            if verbose:
                print(f"  [warn] missing shard: {p}")
            continue
        d = pd.read_csv(p, usecols=want, low_memory=False)   # by NAME, never position
        d["source"] = f"usnw_shard_{i}"
        frames.append(d)
    if kaggle_csv and os.path.exists(kaggle_csv):
        # derivative of the same capture — prototyping only, never a "second network"
        d = pd.read_csv(kaggle_csv, usecols=want, low_memory=False)
        d["source"] = "kaggle_split"
        frames.append(d)
    if not frames:
        raise FileNotFoundError(f"no TON_IoT shards found under {ton_usnw_dir}")
    df = _coerce(pd.concat(frames, ignore_index=True))
    if verbose:
        print(f"  TON_IoT: {len(df):,} rows from {len(frames)} file(s) | "
              f"benign {int((df[LABEL] == 0).sum()):,} ({100 * (df[LABEL] == 0).mean():.2f}%)")
    return df


def load_bot(bot_dir: str, seed: int = SEEDS["sample"], verbose: bool = True) -> pd.DataFrame:
    """Rule 1. All four Full5pc files concatenated and SHUFFLED. Never split by file —
    all 477 benign rows live in file 4."""
    paths = sorted(glob.glob(os.path.join(bot_dir, "UNSW_2018_IoT_Botnet_Full5pc_*.csv")))
    if not paths:
        raise FileNotFoundError(f"no Full5pc CSVs under {bot_dir}")
    want = list(BOT_RENAME) + ["proto", "category", "subcategory"]
    frames = []
    for p in paths:
        d = pd.read_csv(p, usecols=lambda c, w=set(want): c in w, low_memory=False)
        d["source"] = os.path.basename(p)
        frames.append(d)
    df = pd.concat(frames, ignore_index=True).rename(columns=BOT_RENAME)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)   # Rule 1: shuffle
    df = _coerce(df)
    if verbose:
        print(f"  Bot-IoT: {len(df):,} rows from {len(paths)} file(s) | "
              f"benign {int((df[LABEL] == 0).sum()):,} ({100 * (df[LABEL] == 0).mean():.3f}%)")
        if (df[LABEL] == 0).sum() < 1000:
            print("  [note] Bot-IoT's benign class is ~0.013% by construction. It is usable as a "
                  "SOURCE only; as a target macro-F1 is capped below the trivial baseline (04 §3).")
    return df


# --------------------------------------------------------------------------- build
def build_aligned(ton_usnw_dir: str, bot_dir: str, out_dir: str,
                  kaggle_csv: str | None = None,
                  train_n: int = 250_000, target_n: int = 300_000,
                  shards: list[int] | None = None) -> Aligned:
    """Produce and persist the versioned aligned dataset — the Phase 0 deliverable."""
    os.makedirs(out_dir, exist_ok=True)
    print("Loading TON_IoT ...");  ton = load_ton(ton_usnw_dir, kaggle_csv, shards)
    print("Loading Bot-IoT ...");  bot = load_bot(bot_dir)

    ton_dd, bot_dd = dedup(ton), dedup(bot)                          # Rule 3a
    rng = SEEDS["sample"]
    ton_train = ton_dd.sample(min(train_n, len(ton_dd)), random_state=rng).reset_index(drop=True)
    bot_train = bot_dd.sample(min(train_n * 3, len(bot_dd)), random_state=rng).reset_index(drop=True)
    ton_target = ton.sample(min(target_n, len(ton)), random_state=SEEDS["split"]).reset_index(drop=True)
    bot_target = bot.sample(min(target_n, len(bot)), random_state=SEEDS["split"]).reset_index(drop=True)  # Rule 3b

    manifest = {
        "features": FEATURES, "label": LABEL, "seeds": SEEDS,
        "excluded_ton": TON_EXCLUDE, "excluded_bot": BOT_EXCLUDE,
        "rows": {
            "ton_raw": len(ton), "ton_dedup": len(ton_dd), "ton_train": len(ton_train),
            "ton_target_natural": len(ton_target),
            "bot_raw": len(bot), "bot_dedup": len(bot_dd), "bot_train": len(bot_train),
            "bot_target_natural": len(bot_target),
        },
        "dup_rate": {"ton": round(1 - len(ton_dd) / len(ton), 4),
                     "bot": round(1 - len(bot_dd) / len(bot), 4)},
        "benign_frac": {
            "ton_train": round(float((ton_train[LABEL] == 0).mean()), 5),
            "bot_train": round(float((bot_train[LABEL] == 0).mean()), 5),
            "ton_target": round(float((ton_target[LABEL] == 0).mean()), 5),
            "bot_target": round(float((bot_target[LABEL] == 0).mean()), 5)},
        "trivial_baseline": {
            "ton_target": round(trivial_baseline(ton_target[LABEL].to_numpy(int)), 4),
            "bot_target": round(trivial_baseline(bot_target[LABEL].to_numpy(int)), 4)},
        "supported_direction": "Bot-IoT -> TON_IoT",
        "unsupported_directions": ["TON_IoT -> Bot-IoT (target benign class 0.013%; see 04 §3)"],
    }
    for name, df in [("ton_train", ton_train), ("bot_train", bot_train),
                     ("ton_target", ton_target), ("bot_target", bot_target)]:
        df.to_parquet(os.path.join(out_dir, f"{name}.parquet"), index=False)
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)

    print("\n--- attack-type coverage (Rule 8) ---")
    print("TON_IoT target:", ton_target["type"].value_counts().to_dict())
    print("Bot-IoT target:", bot_target["category"].value_counts().to_dict())
    print(f"\nWritten to {out_dir}")
    return Aligned(ton_train, bot_train, ton_target, bot_target, manifest)


def load_aligned(out_dir: str) -> Aligned:
    rd = lambda n: pd.read_parquet(os.path.join(out_dir, f"{n}.parquet"))
    with open(os.path.join(out_dir, "manifest.json")) as fh:
        manifest = json.load(fh)
    return Aligned(rd("ton_train"), rd("bot_train"), rd("ton_target"), rd("bot_target"), manifest)


# --------------------------------------------------------------------------- Rule 6
def trivial_baseline(y: np.ndarray) -> float:
    """macro-F1 of a model that ignores every input and always predicts 'attack'.
    Every reported score must clear this or be described as a negative result."""
    return f1_score(y, np.ones_like(y), average="macro", zero_division=0)


def evaluate(y_true: np.ndarray, y_pred: np.ndarray, scores: np.ndarray | None = None,
             name: str = "", n_boot: int = 1000, seed: int = 0) -> dict:
    """Rule 6. macro-F1 + balanced accuracy + trivial baseline + bootstrap CI, and ROC-AUC
    when scores are supplied. ROC-AUC is not optional in practice: it is what distinguishes
    real transfer from a threshold artifact (04 §4c)."""
    y_true = np.asarray(y_true, int); y_pred = np.asarray(y_pred, int)
    base = trivial_baseline(y_true)
    out = {"name": name,
           "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
           "balanced_acc": float(balanced_accuracy_score(y_true, y_pred)),
           "accuracy": float((y_true == y_pred).mean()),
           "trivial_baseline": float(base),
           "confusion": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
           "n": int(len(y_true)), "n_benign": int((y_true == 0).sum())}
    out["beats_baseline"] = bool(out["macro_f1"] > base)
    if scores is not None:
        out["roc_auc"] = float(roc_auc_score(y_true, scores))
        if out["roc_auc"] < 0.5:
            out["warning"] = ("ROC-AUC below 0.5 — the ranking is INVERTED. Any macro-F1 above "
                              "the baseline here is a threshold artifact, not transfer.")
    if n_boot:
        rng = np.random.default_rng(seed)
        bs = [f1_score(y_true[i], y_pred[i], average="macro", zero_division=0)
              for i in (rng.integers(0, len(y_true), len(y_true)) for _ in range(n_boot))]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out["ci95"] = [float(lo), float(hi)]
        out["ci_width"] = float(hi - lo)
    return out


def report(res: dict) -> None:
    tag = "PASS" if res["beats_baseline"] else "FAIL"
    print(f"\n{res['name']}  [{tag}]")
    print(f"  macro-F1 {res['macro_f1']:.4f}   baseline {res['trivial_baseline']:.4f}   "
          f"margin {res['macro_f1'] - res['trivial_baseline']:+.4f}")
    print(f"  balanced-acc {res['balanced_acc']:.4f}   n={res['n']:,} (benign {res['n_benign']:,})")
    if "roc_auc" in res:
        print(f"  ROC-AUC {res['roc_auc']:.4f}")
    if "ci95" in res:
        print(f"  95% CI [{res['ci95'][0]:.4f}, {res['ci95'][1]:.4f}]  width {res['ci_width']:.4f}")
    if "warning" in res:
        print(f"  !! {res['warning']}")


# --------------------------------------------------------------------------- Rule 9
def concept_shift_screen(a: pd.DataFrame, b: pd.DataFrame, features: list[str],
                         label: str = LABEL, name_a: str = "A", name_b: str = "B",
                         categorical: list[str] | None = None) -> pd.DataFrame:
    """Rule 9. Before committing to a NEW dataset pair, check whether any shared feature
    predicts 'attack' in one dataset and 'benign' in the other.

    Measured on full datasets in Phase 0:
        0-1 opposite -> transfer is possible (TON_IoT<->Bot-IoT: 1 of 6, works at 0.6568)
        >=2 opposite -> transfer inverts     (TON_IoT<->UNSW-NB15: 3 of 7, ROC-AUC 0.32)

    Must be run on REPRESENTATIVE samples. On an unrepresentative subset (one TON_IoT shard +
    one Bot-IoT file) this screen reports 3 of 6 for the pair that does transfer.
    """
    categorical = categorical or CATEGORICAL
    rows = []
    for c in features:
        def auc(d):
            v = d[c]
            if c in categorical:                      # map each level to its in-dataset attack rate
                v = d[c].map(d.groupby(c)[label].mean())
            return roc_auc_score(d[label].to_numpy(int), v.astype(float).to_numpy())
        ua, ub = auc(a), auc(b)
        opposite = (ua - .5) * (ub - .5) < 0 and min(abs(ua - .5), abs(ub - .5)) > .05
        rows.append({"feature": c, f"{name_a}_auc": round(ua, 4), f"{name_b}_auc": round(ub, 4),
                     "direction": "OPPOSITE" if opposite else "same"})
    out = pd.DataFrame(rows)
    n_opp = int((out.direction == "OPPOSITE").sum())
    print(out.to_string(index=False))
    print(f"\n  {n_opp} of {len(out)} features point OPPOSITE ways.")
    print("  Measured references (full datasets):")
    print("    TON_IoT <-> Bot-IoT     1 of 6 opposite  -> transfers one way, macro-F1 0.6568")
    print("    TON_IoT <-> UNSW-NB15   3 of 7 opposite  -> inverts, ROC-AUC 0.32")
    print("    TON_IoT <-> IoT-23      conn_state inverted on 4 of 6 states -> inverts, ROC-AUC 0.24")
    print("  NOTE: run this on REPRESENTATIVE samples. On one TON_IoT shard + one Bot-IoT file the")
    print("        same screen reports 3 of 6 for a pair that does transfer (Rule 8 applies here too).")
    if n_opp >= 2:
        print("  => REJECT this pair. Transfer will invert regardless of model or feature set.")
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Build the Phase 0 aligned dataset.")
    ap.add_argument("--ton", required=True, help="Processed_Network_dataset directory")
    ap.add_argument("--bot", required=True, help="directory holding UNSW_2018_IoT_Botnet_Full5pc_*.csv")
    ap.add_argument("--kaggle", default=None, help="optional train_test_network.csv (prototyping only)")
    ap.add_argument("--out", required=True, help="output directory for the aligned parquet files")
    ap.add_argument("--shards", default=None, help="comma-separated shard numbers, default all 23")
    a = ap.parse_args()
    sh = [int(x) for x in a.shards.split(",")] if a.shards else None
    ds = build_aligned(a.ton, a.bot, a.out, kaggle_csv=a.kaggle, shards=sh)
    print("\nmanifest:"); print(json.dumps(ds.manifest, indent=1))
