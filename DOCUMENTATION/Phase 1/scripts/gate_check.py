"""Gate check on the MDE pilot: is a low sd(d_gap) evidence of a robust, compression-tolerant
model, or of both fp32 and int8 sitting near the trivial baseline (two dead models agreeing)?

mde_pilot.py's per-seed records did not save trivial_baseline or predicted-positive rate - only
macro-F1 and ROC-AUC. This reuses mde_pilot.py's model construction (build_fp32_tm,
quantize_int8) - no retraining, no requantization logic duplicated - and adds the two missing
diagnostics via harness.py's own exposed functions (trivial_baseline(), predict_proba()), without
modifying harness.py or rewriting its metrics.

Reports, per direction per seed, on the TARGET (cross-network): macro-F1, trivial baseline,
ROC-AUC, predicted-positive rate, for both fp32 and int8.
"""
import json
from pathlib import Path

import numpy as np

import harness as h
import mde_pilot as m

HERE = Path(__file__).resolve().parent
OUT_JSON = HERE / 'results_gate_check.json'
OUT_MD = HERE / 'results_gate_check.md'


def main():
    records = []
    for source, target in m.DIRECTIONS:
        print(f'=== {source} -> {target} ===')
        target_df = h.load_pool('target', target)
        yb = target_df.y.values.astype(int)
        baseline = h.trivial_baseline(yb)

        for s in m.SEEDS:
            tm_fp32, X_calib = m.build_fp32_tm(source, s)
            tm_int8 = m.quantize_int8(tm_fp32, X_calib)

            X = tm_fp32.prep_fn(target_df)
            Xs = tm_fp32.scaler.transform(X)
            p_fp32 = h.predict_proba(tm_fp32.model, 'keras_mlp', Xs).ravel()
            p_int8 = h.predict_proba(tm_int8.model, 'keras_mlp', Xs).ravel()

            from sklearn.metrics import f1_score, roc_auc_score
            f1_fp32 = f1_score(yb, (p_fp32 >= 0.5).astype(int), average='macro', zero_division=0)
            f1_int8 = f1_score(yb, (p_int8 >= 0.5).astype(int), average='macro', zero_division=0)
            roc_fp32 = roc_auc_score(yb, p_fp32)
            roc_int8 = roc_auc_score(yb, p_int8)
            pp_fp32 = float((p_fp32 >= 0.5).mean())
            pp_int8 = float((p_int8 >= 0.5).mean())

            rec = {
                'source': source, 'target': target, 'seed': s, 'baseline': round(float(baseline), 4),
                'f1_fp32': round(float(f1_fp32), 4), 'f1_int8': round(float(f1_int8), 4),
                'roc_fp32': round(float(roc_fp32), 4), 'roc_int8': round(float(roc_int8), 4),
                'pred_pos_fp32': round(pp_fp32, 4), 'pred_pos_int8': round(pp_int8, 4),
                'fp32_above_baseline': bool(f1_fp32 > baseline + 0.02 and roc_fp32 > 0.55),
                'int8_above_baseline': bool(f1_int8 > baseline + 0.02 and roc_int8 > 0.55),
            }
            records.append(rec)
            print(f"  seed {s}: base={baseline:.4f}  fp32 F1={f1_fp32:.4f} ROC={roc_fp32:.4f} pp={pp_fp32:.4f}"
                  f"  |  int8 F1={f1_int8:.4f} ROC={roc_int8:.4f} pp={pp_int8:.4f}")

    json.dump(records, open(OUT_JSON, 'w'), indent=1)

    # summary per direction
    lines = ['# Gate check — is the MDE pilot measuring robustness or two degenerate models agreeing?',
             '', 'Generated from results_gate_check.json. Pass rule matches the project standard: '
             'macro-F1 > baseline + 0.02 AND ROC-AUC > 0.55.', '',
             '| Direction | Baseline | fp32 mean F1 | fp32 mean ROC | fp32 clears bar (n/10) | '
             'int8 mean F1 | int8 mean ROC | int8 clears bar (n/10) | fp32 mean pred_pos | int8 mean pred_pos |',
             '|---|---|---|---|---|---|---|---|---|---|']
    by_dir = {}
    for r in records:
        by_dir.setdefault((r['source'], r['target']), []).append(r)
    for (source, target), recs in by_dir.items():
        base = recs[0]['baseline']
        f1_fp32 = np.mean([r['f1_fp32'] for r in recs])
        f1_int8 = np.mean([r['f1_int8'] for r in recs])
        roc_fp32 = np.mean([r['roc_fp32'] for r in recs])
        roc_int8 = np.mean([r['roc_int8'] for r in recs])
        pp_fp32 = np.mean([r['pred_pos_fp32'] for r in recs])
        pp_int8 = np.mean([r['pred_pos_int8'] for r in recs])
        n_fp32 = sum(r['fp32_above_baseline'] for r in recs)
        n_int8 = sum(r['int8_above_baseline'] for r in recs)
        lines.append(f"| {source} → {target} | {base:.4f} | {f1_fp32:.4f} | {roc_fp32:.4f} | "
                      f"{n_fp32}/10 | {f1_int8:.4f} | {roc_int8:.4f} | {n_int8}/10 | "
                      f"{pp_fp32:.4f} | {pp_int8:.4f} |")

    lines += ['', '## Per-seed detail', '',
              '| Direction | Seed | Baseline | F1 fp32 | ROC fp32 | pp fp32 | fp32 clears bar | '
              'F1 int8 | ROC int8 | pp int8 | int8 clears bar |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in records:
        lines.append(f"| {r['source']}→{r['target']} | {r['seed']} | {r['baseline']} | "
                      f"{r['f1_fp32']} | {r['roc_fp32']} | {r['pred_pos_fp32']} | "
                      f"{'YES' if r['fp32_above_baseline'] else 'no'} | {r['f1_int8']} | "
                      f"{r['roc_int8']} | {r['pred_pos_int8']} | "
                      f"{'YES' if r['int8_above_baseline'] else 'no'} |")

    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'\nwrote {OUT_JSON.name}, {OUT_MD.name}')


if __name__ == '__main__':
    main()
