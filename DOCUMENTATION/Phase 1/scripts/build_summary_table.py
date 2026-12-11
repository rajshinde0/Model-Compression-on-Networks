"""Phase 1 - aggregate results_phase1_matrix.json's unaggregated per-seed records into the
which-family-passes-which-direction table (implementation_plan.md v2.2 SS5, item 14 /
02_REVIEW_RESPONSE.md item 3.5).

Aggregation happens ONLY here, in the analysis layer - never inside harness.py, per the harness's
own output contract (unaggregated per-seed rows, so Phase 3's paired design isn't built on
pre-averaged numbers).

Per-cell seed spread (std) is a HARD column, not droppable, per item 3.5: "so it cannot be dropped
for layout reasons."

A direction is a "pass" under a family (mean-of-seeds convention, matching Phase 0's
rerun_matrix_v2.py / baseline_check.py): mean macro-F1 > baseline + 0.02 AND mean ROC-AUC > 0.55.

Output: results_phase1_summary.json (one row per direction x family/architecture, aggregated) and
a printed table.
"""
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
IN = HERE / 'results_phase1_matrix.json'
OUT = HERE / 'results_phase1_summary.json'


def cell_label(r):
    if r['family'] == 'keras_mlp':
        return f"keras_mlp({r['architecture']})"
    return r['family']


def main():
    records = json.load(open(IN))
    groups = defaultdict(list)
    for r in records:
        key = (r['source'], r['target'], r['same_network'], cell_label(r))
        groups[key].append(r)

    rows = []
    for (source, target, same_network, family_label), recs in groups.items():
        f1s = np.array([r['macro_f1_at_0.5'] for r in recs])
        rocs = np.array([r['roc_auc'] for r in recs])
        f1_calibs = np.array([r['macro_f1_at_source_threshold'] for r in recs])
        bl = recs[0]['trivial_baseline']
        mean_f1, std_f1 = float(f1s.mean()), float(f1s.std())
        mean_roc, std_roc = float(rocs.mean()), float(rocs.std())
        passed = bool(mean_f1 > bl + 0.02 and mean_roc > 0.55)
        rows.append({
            'source': source, 'target': target, 'same_network': same_network,
            'family': family_label, 'n_seeds': len(recs),
            'mean_f1_at_0.5': round(mean_f1, 4), 'std_f1_at_0.5': round(std_f1, 4),
            'mean_roc_auc': round(mean_roc, 4), 'std_roc_auc': round(std_roc, 4),
            'mean_f1_at_source_threshold': round(float(f1_calibs.mean()), 4),
            'trivial_baseline': bl, 'pass': passed,
        })

    json.dump(rows, open(OUT, 'w'), indent=1)

    directions = sorted({(r['source'], r['target']) for r in rows if not r['same_network']})
    families = sorted({r['family'] for r in rows})
    print(f"{'source':<12}{'target':<12}" + ''.join(f'{f:<22}' for f in families))
    for source, target in directions:
        line = f'{source:<12}{target:<12}'
        for fam in families:
            match = [r for r in rows if r['source'] == source and r['target'] == target
                     and not r['same_network'] and r['family'] == fam]
            if not match:
                line += f"{'—':<22}"
                continue
            r = match[0]
            tag = 'PASS' if r['pass'] else 'fail'
            line += f"{r['mean_f1_at_0.5']:.3f}±{r['std_f1_at_0.5']:.3f} {tag:<6}"[:22].ljust(22)
        print(line)

    print(f'\nwrote {OUT.name} ({len(rows)} aggregated rows)')


if __name__ == '__main__':
    main()
