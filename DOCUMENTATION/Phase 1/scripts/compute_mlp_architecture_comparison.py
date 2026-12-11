"""Compute the MLP architecture comparison (04_MLP_ARCHITECTURE_DECISION.md's evidence table)
from results_phase1_summary.json. Generated, not typed - same reason generate_gate2_table.py
exists.

Scope: the 6 original study-population candidate directions (excludes NF-BoT-IoT -> NF-UNSW,
which is a late candidate admitted under a separate rule, not part of the architecture-selection
comparison).

Also emits the int8 size-savings figure per architecture (params x 3 bytes: fp32 4B/param -> int8
1B/param), and re-derives which architecture wins each direction by mean F1.

Usage: python compute_mlp_architecture_comparison.py
Reads:  results_phase1_summary.json
Writes: results_mlp_architecture_comparison.md
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUMMARY = HERE / 'results_phase1_summary.json'
OUT = HERE / 'results_mlp_architecture_comparison.md'

SIX_DIRECTIONS = [
    ('Bot-IoT', 'IoT-23'), ('Bot-IoT', 'TON_IoT'), ('NF-BoT-IoT', 'NF-ToN-IoT'),
    ('NF-ToN-IoT', 'NF-CIC2018'), ('NF-BoT-IoT', 'NF-CIC2018'), ('UNSW-NB15', 'NF-ToN-IoT'),
]
ARCHS = ['keras_mlp(32,16)', 'keras_mlp(64,32)', 'keras_mlp(128,64,32)']
N_PARAMS = {'keras_mlp(32,16)': 865, 'keras_mlp(64,32)': 2753, 'keras_mlp(128,64,32)': 11649}


def main():
    rows = json.load(open(SUMMARY))

    per_dir = {}
    for s, t in SIX_DIRECTIONS:
        per_dir[(s, t)] = {}
        for a in ARCHS:
            r = [x for x in rows if x['source'] == s and x['target'] == t
                 and not x['same_network'] and x['family'] == a][0]
            per_dir[(s, t)][a] = r

    wins = {a: 0 for a in ARCHS}
    for (s, t), by_arch in per_dir.items():
        best = max(ARCHS, key=lambda a: by_arch[a]['mean_f1_at_0.5'])
        wins[best] += 1

    means = {}
    for a in ARCHS:
        f1s = [per_dir[d][a]['mean_f1_at_0.5'] for d in SIX_DIRECTIONS]
        stds = [per_dir[d][a]['std_f1_at_0.5'] for d in SIX_DIRECTIONS]
        rocs = [per_dir[d][a]['mean_roc_auc'] for d in SIX_DIRECTIONS]
        means[a] = {'mean_f1': sum(f1s) / 6, 'mean_std': sum(stds) / 6, 'mean_roc': sum(rocs) / 6}

    lines = [
        '# MLP architecture comparison — generated from results_phase1_summary.json',
        '',
        '## Per-direction F1 by architecture',
        '',
        '| Source | Target | MLP(32,16) F1 | MLP(64,32) F1 | MLP(128,64,32) F1 | Best |',
        '|---|---|---|---|---|---|',
    ]
    for s, t in SIX_DIRECTIONS:
        by_arch = per_dir[(s, t)]
        best = max(ARCHS, key=lambda a: by_arch[a]['mean_f1_at_0.5'])
        lines.append(
            f"| {s} | {t} | {by_arch[ARCHS[0]]['mean_f1_at_0.5']:.4f} | "
            f"{by_arch[ARCHS[1]]['mean_f1_at_0.5']:.4f} | "
            f"{by_arch[ARCHS[2]]['mean_f1_at_0.5']:.4f} | {best} |"
        )

    lines += [
        '',
        '## Aggregate over the 6 study-population candidate directions',
        '',
        '| Architecture | n_params | int8 size (savings vs fp32) | Mean F1 | Mean seed std | Mean ROC-AUC | Directions won (of 6) |',
        '|---|---|---|---|---|---|---|',
    ]
    for a in ARCHS:
        savings_kb = N_PARAMS[a] * 3 / 1024
        lines.append(
            f"| {a} | {N_PARAMS[a]:,} | {savings_kb:.1f} KB | {means[a]['mean_f1']:.4f} | "
            f"{means[a]['mean_std']:.4f} | {means[a]['mean_roc']:.4f} | {wins[a]} |"
        )

    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))
    print(f'\nwrote {OUT.name}')


if __name__ == '__main__':
    main()
