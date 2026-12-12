"""Export the live evasion-attack demo rows. RUNS ON THE PC.

Two REAL attack flows, hand-verified (see scratch exploration, not committed) against the actual
deployed DecisionTree artifacts to reliably show the project's real finding:

  - SAME-network (Bot-IoT): ccp_alpha 0.8 evades this flow at the SMALLEST frozen budget (eps=0.12)
  - CROSS-network (Bot-IoT -> IoT-23): the matching flow needs the LARGEST frozen budget (eps=69.0)
    to evade -- i.e. ~575x more attacker effort for the unseen network than the trained one.

This is a live demonstration of the security axis's actual, established result: `ccp_alpha`
destroys evasion-robustness far more on the model's OWN network than on the one it has never seen
-- the reverse of the clean-traffic compression pattern (see main.tex SS Adversarial Robustness).

The two source rows are taken directly from the frozen pools (not synthesised) and are hardcoded
here by their exact raw feature values so this export is 100% reproducible -- no random sampling
at demo-build time. They were found by sweeping every frozen budget level against the real
deployed `decision_tree_default_Bot-IoT_s7-11-0.joblib` / `__ccp-80.joblib` artifacts.

Uses `Security/scripts/perturb.py` -- the project's own feasible-cone implementation -- so the
attack applied here is exactly the one `02_MARGIN_SPEC.md` pre-registered, not an approximation.

Usage:
    python export_adversarial_demo_rows.py [--copy]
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
ROOT = HERE.parents[1]
FROZEN = ROOT / "Phase 0" / "frozen"
sys.path.insert(0, str(ROOT / "Security" / "scripts"))
import perturb  # noqa: E402

PI = "rajshinde@edi-pi.local"
PI_DIR = "~/edi-bench"
SPLIT_SEED = 11
CALIB_FRACTION = 0.10
GRID = [0.12, 0.45, 1.6, 5.6, 20.0, 69.0]

F6 = ["proto", "duration", "src_bytes", "dst_bytes", "src_pkts", "dst_pkts"]
NUM = F6[1:]
PM = {"tcp": 0, "udp": 1, "icmp": 2}
PROTOS = ["tcp", "udp", "icmp"]

# Hand-verified real rows (see module docstring). y is always 1 -- these are real attacks.
DEMO_ROWS = {
    "same": {  # Bot-IoT, flips at eps=0.12 against ccp_alpha-0.8
        "proto": "tcp", "duration": 54.428032, "src_bytes": 867.0,
        "dst_bytes": 766.0, "src_pkts": 6.0, "dst_pkts": 4.0,
    },
    "cross": {  # IoT-23 (unseen), flips only at eps=69.0 against ccp_alpha-0.8
        "proto": "tcp", "duration": 0.000254, "src_bytes": 0.0,
        "dst_bytes": 0.0, "src_pkts": 4.0, "dst_pkts": 0.0,
    },
}


def treeprep(d):
    X = d[F6].copy()
    X["proto"] = X["proto"].map(PM).fillna(3).astype(int)
    return X.values.astype(float)


def smoothfeat(d):
    P = np.stack(
        [(d["proto"].values == p).astype(float) for p in PROTOS]
        + [(~d["proto"].isin(PROTOS)).values.astype(float)], axis=1)
    return np.hstack([P, np.log1p(np.clip(d[NUM].values.astype(float), 0, None))])


def fit_source_scaler(source_name):
    df = pd.read_parquet(FROZEN / f"source_{source_name}.parquet")
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_tr, _ = train_test_split(idx, test_size=CALIB_FRACTION, random_state=SPLIT_SEED, stratify=y)
    return StandardScaler().fit(smoothfeat(df.iloc[idx_tr]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--copy", action="store_true")
    a = ap.parse_args()

    outdir = HERE / "adversarial_demo_rows"
    outdir.mkdir(exist_ok=True)
    scaler = fit_source_scaler("Bot-IoT")  # both models were trained on Bot-IoT

    manifest = {
        "generated_by": "export_adversarial_demo_rows.py", "grid": GRID,
        "direction": "all (upward 3-feature cone: duration, src_bytes, src_pkts)",
        "rows": [],
    }

    for kind, raw in DEMO_ROWS.items():
        row_df = pd.DataFrame([raw])
        Xtree_levels, Xsmooth_levels, raw_levels = [], [], []
        for eps in GRID:
            pert = perturb.perturb(row_df, "all", eps)
            Xtree_levels.append(treeprep(pert)[0])
            Xsmooth_levels.append(scaler.transform(smoothfeat(pert))[0])
            raw_levels.append({k: float(pert.iloc[0][k]) if k != "proto" else pert.iloc[0][k] for k in F6})

        np.save(outdir / f"Xtree_{kind}.npy", np.array(Xtree_levels, dtype=np.float32))
        np.save(outdir / f"Xsmooth_{kind}.npy", np.array(Xsmooth_levels, dtype=np.float32))
        (outdir / f"raw_{kind}.json").write_text(json.dumps({
            "original": raw, "perturbed_by_eps": dict(zip(map(str, GRID), raw_levels)),
        }, indent=1))
        manifest["rows"].append({"kind": kind, "original": raw})
        print(f"  {kind}: exported {len(GRID)} perturbation levels")

    (outdir / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"\nWritten to {outdir}")

    if a.copy:
        subprocess.run(["ssh", PI, f"mkdir -p {PI_DIR}/adversarial_demo_rows"], check=True)
        files = [str(p) for p in outdir.glob("*")]
        subprocess.run(["scp", "-q"] + files + [f"{PI}:{PI_DIR}/adversarial_demo_rows/"], check=True)
        print("copied adversarial_demo_rows/ to the Pi")


if __name__ == "__main__":
    main()
