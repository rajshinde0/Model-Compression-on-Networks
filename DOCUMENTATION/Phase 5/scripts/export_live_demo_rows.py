"""Export a small, labelled, exactly-preprocessed set of REAL flows for the live Pi demo.

RUNS ON THE PC. Reuses the project's own preprocessing exactly as Phase 1/2 defined it
(copied here as pure pandas/numpy/sklearn so this script does not need TensorFlow):

  decision_tree               -> treeprep   (ordinal proto, raw numerics, no scaler)
  logistic_regression/keras_mlp -> smoothfeat (one-hot proto, log1p numerics) + a StandardScaler
                                   fit on the SAME 90% train split train_phase1.py used
                                   (Rule 11: fit on the source only, reproduced via the same
                                   seeds so it matches the deployed model's expected input).

Unlike export_pass2_inputs.py (Phase 4, timing-only, no labels), this script keeps the ground
truth `y` for every row, because the point here is showing a correct/incorrect LIVE VERDICT,
not timing.

Directions (both already in the frozen study population -- see implementation_plan.md SS2):
  NF-BoT-IoT -> NF-ToN-IoT   (DecisionTree ccp_alpha: the real established accuracy-widening cells)
  Bot-IoT    -> IoT-23        (Keras MLP: the deployment-recommended family + the security-reversal
                                 example quoted in the paper, ccp_alpha 0.4)

For each (source, kind) this exports a small stratified sample (half benign, half attack, where
available) with:
  - the 6 raw feature values, human-readable, for display
  - X_tree   (treeprep)                  -> feed straight to the DecisionTree .joblib
  - X_smooth (smoothfeat, SCALED)         -> feed straight to the LR .joblib / MLP .tflite
  - y        (ground truth)

Usage:
    python export_live_demo_rows.py [--copy]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parents[1] / "Phase 0" / "frozen"

PI = "rajshinde@edi-pi.local"
PI_DIR = "~/edi-bench"
SAMPLE_SEED = 7
SPLIT_SEED = 11
CALIB_FRACTION = 0.10
N_PER_KIND = 8  # rows exported per (direction, same/cross)

F6 = ["proto", "duration", "src_bytes", "dst_bytes", "src_pkts", "dst_pkts"]
NUM = F6[1:]
PM = {"tcp": 0, "udp": 1, "icmp": 2}
PROTOS = ["tcp", "udp", "icmp"]

DIRECTIONS = [
    # (source, target, "which family this direction demos")
    ("NF-BoT-IoT", "NF-ToN-IoT", "decision_tree"),
    ("Bot-IoT", "IoT-23", "keras_mlp"),
]


def load_pool(kind, name):
    return pd.read_parquet(FROZEN / f"{kind}_{name}.parquet")


def treeprep(d):
    X = d[F6].copy()
    X["proto"] = X["proto"].map(PM).fillna(3).astype(int)
    return X.values.astype(float)


def smoothfeat(d):
    P = np.stack(
        [(d["proto"].values == p).astype(float) for p in PROTOS]
        + [(~d["proto"].isin(PROTOS)).values.astype(float)],
        axis=1,
    )
    return np.hstack([P, np.log1p(np.clip(d[NUM].values.astype(float), 0, None))])


def fit_source_scaler(source_name):
    """Reproduce train_phase1.py's exact 90% training split for this source, so the scaler
    matches the one the deployed model (LR .joblib / MLP .tflite) was actually trained against."""
    df = load_pool("source", source_name)
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_tr, _ = train_test_split(idx, test_size=CALIB_FRACTION, random_state=SPLIT_SEED, stratify=y)
    d_tr = df.iloc[idx_tr]
    return StandardScaler().fit(smoothfeat(d_tr))


def stratified_sample(df, n, seed):
    """Half benign, half attack where both classes exist; falls back to plain sampling."""
    rng = np.random.default_rng(seed)
    y = df.y.values.astype(int)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    half = n // 2
    picks = []
    if len(pos_idx):
        picks.append(rng.choice(pos_idx, size=min(half, len(pos_idx)), replace=False))
    if len(neg_idx):
        picks.append(rng.choice(neg_idx, size=min(n - half, len(neg_idx)), replace=False))
    chosen = np.concatenate(picks) if picks else rng.choice(len(df), size=min(n, len(df)), replace=False)
    rng.shuffle(chosen)
    return df.iloc[chosen]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--copy", action="store_true")
    a = ap.parse_args()

    outdir = HERE / "live_demo_rows"
    outdir.mkdir(exist_ok=True)
    manifest = {"generated_by": "export_live_demo_rows.py", "sample_seed": SAMPLE_SEED,
                "split_seed": SPLIT_SEED, "n_per_kind": N_PER_KIND, "directions": []}

    scalers = {}  # source_name -> fitted StandardScaler, fit once per source

    for source, target, family in DIRECTIONS:
        for kind, pool_kind, pool_name in (("same", "source", source), ("cross", "target", target)):
            df = load_pool(pool_kind, pool_name)
            sub = stratified_sample(df, N_PER_KIND, seed=SAMPLE_SEED)

            if source not in scalers:
                scalers[source] = fit_source_scaler(source)
            scaler = scalers[source]

            X_tree = treeprep(sub)
            X_smooth_raw = smoothfeat(sub)
            X_smooth = scaler.transform(X_smooth_raw)
            y = sub.y.values.astype(int)
            raw_features = sub[F6].to_dict(orient="records")

            tag = f"{source.replace('/', '-')}_to_{target.replace('/', '-')}_{kind}"
            np.save(outdir / f"Xtree_{tag}.npy", X_tree.astype(np.float32))
            np.save(outdir / f"Xsmooth_{tag}.npy", X_smooth.astype(np.float32))
            np.save(outdir / f"y_{tag}.npy", y.astype(np.int64))
            (outdir / f"raw_{tag}.json").write_text(json.dumps(raw_features, indent=1))

            manifest["directions"].append({
                "tag": tag, "source": source, "target": target, "kind": kind,
                "pool_kind": pool_kind, "pool_name": pool_name, "primary_family": family,
                "n_rows": int(len(sub)), "n_benign": int((y == 0).sum()), "n_attack": int((y == 1).sum()),
            })
            print(f"  {tag:40} n={len(sub)} benign={int((y==0).sum())} attack={int((y==1).sum())}")

    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"\n{len(manifest['directions'])} (direction, kind) groups written -> {outdir}")

    if a.copy:
        subprocess.run(["ssh", PI, f"mkdir -p {PI_DIR}/live_demo_rows"], check=True)
        files = [str(p) for p in outdir.glob("*")]
        subprocess.run(["scp", "-q"] + files + [f"{PI}:{PI_DIR}/live_demo_rows/"], check=True)
        print("copied live_demo_rows/ to the Pi")


if __name__ == "__main__":
    main()
