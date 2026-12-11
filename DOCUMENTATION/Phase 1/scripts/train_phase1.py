"""Phase 1 - train the three model families on the 4 sources, sweep the MLP architecture,
run 10 seeds for the NN, and record same-network + cross-network performance.

Covers implementation_plan.md v2.2 SS5 items: 3 model families, architecture sweep (>=3 sizes incl.
128,64,32), 10 NN seeds, same/cross-network recording. Uses harness.py (Task C) for all
train/evaluate calls - this script only decides WHICH sources/targets/architectures/seeds to run.

Scope (implementation_plan.md SS2): "4 training runs cover 6 directions" - Bot-IoT, UNSW-NB15,
NF-BoT-IoT and NF-ToN-IoT are trained; evaluated against exactly the targets needed for the 6
study-population directions plus the NF-BoT-IoT -> NF-UNSW candidate (item 5.3). This is not a
re-run of the full 50-direction matrix.

DecisionTree and logistic regression keep the original 3 model seeds (0,1,2) - low seed
sensitivity, consistent with Phase 0. The neural network gets 10 seeds (0-9), per the corrected
resolution figure in 02_REVIEW_RESPONSE.md SS2.

Output: results_phase1_matrix.json - a flat list of unaggregated per-seed records (harness.py's
`evaluate()` return schema), one per (family, architecture, seed, source, target-or-same-network).
"""
import json
import time
from pathlib import Path

import harness as h

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results_phase1_matrix.json'

SOURCE_TARGETS = {
    'Bot-IoT': ['IoT-23', 'TON_IoT'],
    'UNSW-NB15': ['NF-ToN-IoT'],
    'NF-BoT-IoT': ['NF-ToN-IoT', 'NF-CIC2018', 'NF-UNSW'],
    'NF-ToN-IoT': ['NF-CIC2018'],
}
MLP_ARCHS = [('32,16', (32, 16)), ('64,32', (64, 32)), ('128,64,32', (128, 64, 32))]
SIMPLE_SEEDS = [0, 1, 2]
NN_SEEDS = list(range(10))
SAMPLE_SEED, SPLIT_SEED = 7, 11


def run_family(family, source, targets, model_seed, architecture='default', hidden_sizes=(32, 16)):
    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': model_seed}
    tm = h.train_one(family, source, seeds, architecture=architecture, hidden_sizes=hidden_sizes)
    recs = [h.evaluate(tm, source, same_network=True)]
    for target in targets:
        recs.append(h.evaluate(tm, target))
    return recs


def main():
    t0 = time.time()
    all_records = []

    for source, targets in SOURCE_TARGETS.items():
        print(f'=== {source} -> {targets} ===')

        for family in ('decision_tree', 'logistic_regression'):
            for seed in SIMPLE_SEEDS:
                recs = run_family(family, source, targets, seed)
                all_records.extend(recs)
            print(f'  {family}: {len(SIMPLE_SEEDS)} seeds done')

        for arch_label, hidden_sizes in MLP_ARCHS:
            ta = time.time()
            for seed in NN_SEEDS:
                recs = run_family('keras_mlp', source, targets, seed,
                                   architecture=arch_label, hidden_sizes=hidden_sizes)
                all_records.extend(recs)
            print(f'  keras_mlp({arch_label}): {len(NN_SEEDS)} seeds done [{time.time()-ta:.0f}s]')

        json.dump(all_records, open(OUT, 'w'), indent=1)  # checkpoint after every source

    print(f'\nwrote {OUT.name} ({len(all_records)} records) [{time.time()-t0:.0f}s total]')


if __name__ == '__main__':
    main()
