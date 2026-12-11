"""Export REAL prepared flow features for Phase 4 pass 2. RUNS ON THE PC.

Why pass 2 cannot reuse pass 1's synthetic input:

  Pass 1 benchmarked MLPs with random normal features. That is sound for a dense network -- a
  matmul does identical work regardless of the values. **A DecisionTree is different: traversal
  depth depends on the data**, so timing it on synthetic input would measure nothing real. Pass 2
  therefore uses actual rows from the frozen pools.

And that opens a question pass 1 could not ask: **does cross-network traffic cost more TIME, not
just accuracy?** If unfamiliar flows traverse deeper in a tree, cross-network deployment carries a
latency penalty nobody in this project has measured. So two input sets are exported per source:

  - `same`  : rows from the SOURCE pool (the network the model was trained on)
  - `cross` : rows from its cross-network TARGET pool (the unseen network)

Both are preprocessed HERE, with the harness, and shipped as plain .npy float arrays. The Pi then
needs no pandas, no pyarrow and no frozen data -- it loads an array and calls predict. That keeps
the measurement to model inference alone and keeps the datasets off the board.

Preprocessing is family-specific and follows Rule 11 exactly as the harness does it:
  decision_tree       -> harness.treeprep   (ordinal proto, raw numerics)
  logistic_regression -> harness.smoothfeat (one-hot proto, log1p numerics) + the model's scaler

Rule 3b is respected: the target pools are read as-is and never deduplicated.

Usage:
    python export_pass2_inputs.py --rows 4096
    python export_pass2_inputs.py --rows 4096 --copy
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                       # DOCUMENTATION/
sys.path.insert(0, str(ROOT / 'Phase 1' / 'scripts'))
import harness as h                                                    # noqa: E402

PI = 'rajshinde@edi-pi.local'
PI_DIR = '~/edi-bench'
SAMPLE_SEED = 7

# The frozen study population (Gate 2). A source's `cross` input comes from its first target.
DIRECTIONS = {
    'Bot-IoT': ['IoT-23', 'TON_IoT'],
    'NF-BoT-IoT': ['NF-ToN-IoT'],
    'NF-ToN-IoT': ['NF-CIC2018'],
}


def take_rows(df, n, seed):
    """A reproducible subsample. No dedup -- Rule 3b forbids it on a target pool, and applying it
    to one side only would make the two input sets incomparable."""
    rng = np.random.default_rng(seed)
    if len(df) <= n:
        return df
    idx = rng.choice(len(df), size=n, replace=False)
    return df.iloc[np.sort(idx)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', type=int, default=4096)
    ap.add_argument('--copy', action='store_true')
    a = ap.parse_args()

    outdir = HERE / 'pass2_inputs'
    outdir.mkdir(exist_ok=True)
    manifest = {'generated_by': 'export_pass2_inputs.py', 'rows_requested': a.rows,
                'sample_seed': SAMPLE_SEED, 'inputs': []}

    for src, targets in DIRECTIONS.items():
        tgt = targets[0]
        for kind, pool_kind, pool_name in (('same', 'source', src),
                                           ('cross', 'target', tgt)):
            df = h.load_pool(pool_kind, pool_name)
            sub = take_rows(df, a.rows, SAMPLE_SEED)
            for fam, prep in (('decision_tree', h.treeprep),
                              ('logistic_regression', h.smoothfeat)):
                X = np.asarray(prep(sub), dtype=np.float64)
                name = 'X_{}_{}_{}.npy'.format(fam, src.replace('/', '-'), kind)
                np.save(outdir / name, X)
                manifest['inputs'].append({
                    'file': name, 'family': fam, 'source': src, 'kind': kind,
                    'pool_kind': pool_kind, 'pool_name': pool_name,
                    'n_rows': int(X.shape[0]), 'n_features': int(X.shape[1]),
                    'dtype': str(X.dtype), 'bytes': int(X.nbytes),
                    'deduplicated': False,
                })
                print('  {:52} {:>6} x {:<3} {:>9,} B'.format(
                    name, X.shape[0], X.shape[1], X.nbytes))

    (HERE / 'pass2_inputs_manifest.json').write_text(json.dumps(manifest, indent=1))
    total = sum(i['bytes'] for i in manifest['inputs'])
    print('\n{} input arrays, {:,} bytes total'.format(len(manifest['inputs']), total))
    print('manifest -> pass2_inputs_manifest.json')

    if a.copy:
        subprocess.run(['ssh', PI, 'mkdir -p {}/pass2_inputs'.format(PI_DIR)], check=True)
        files = [str(outdir / i['file']) for i in manifest['inputs']]
        subprocess.run(['scp', '-q'] + files + ['{}:{}/pass2_inputs/'.format(PI, PI_DIR)],
                       check=True)
        subprocess.run(['scp', '-q', str(HERE / 'pass2_inputs_manifest.json'),
                        '{}:{}/'.format(PI, PI_DIR)], check=True)
        print('copied inputs + manifest to the Pi')


if __name__ == '__main__':
    main()
