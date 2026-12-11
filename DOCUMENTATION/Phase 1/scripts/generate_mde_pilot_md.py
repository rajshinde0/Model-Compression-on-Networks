"""Generate results_mde_pilot.md from results_mde_pilot.json. Generated, not typed."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = HERE / 'results_mde_pilot.json'
OUT = HERE / 'results_mde_pilot.md'


def main():
    d = json.load(open(IN))
    lines = [
        '# MDE pilot results — generated from results_mde_pilot.json',
        '',
        f"Architecture: `keras_mlp({d['architecture']})`. Representative dataset: "
        f"{d['representative_dataset']}. Quantization: {d['quantization']}. Seeds: "
        f"{len(d['seeds'])} ({d['seeds'][0]}-{d['seeds'][-1]}). No retraining — existing fp32 "
        "`.keras` files loaded directly.",
        '',
        '| Direction | mean d_same | sd d_same | mean d_cross | sd d_cross | mean d_gap | sd d_gap | raw sd (ref) | variance reduction | paired MDE n=5 | paired MDE n=10 | unpaired MDE n=5 | unpaired MDE n=10 |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|---|',
    ]
    for k, v in d['directions'].items():
        lines.append(
            f"| {k} | {v['mean_d_same']:+.4f} | {v['sd_d_same']:.4f} | {v['mean_d_cross']:+.4f} | "
            f"{v['sd_d_cross']:.4f} | {v['mean_d_gap']:+.4f} | {v['sd_d_gap']:.4f} | "
            f"{v['raw_unpaired_seed_sd_reference']:.4f} | {v['variance_reduction_ratio']:.2f}x | "
            f"{v['paired_mde_n5']:.4f} | {v['paired_mde_n10']:.4f} | {v['unpaired_mde_n5']:.4f} | "
            f"{v['unpaired_mde_n10']:.4f} |"
        )

    lines += ['', '## Measurability check — mean/max |d_cross| vs. paired MDE(n=10)', '',
              '| Direction | mean \\|d_cross\\| | max \\|d_cross\\| | paired MDE n=10 | exceeds MDE? |',
              '|---|---|---|---|---|']
    for k, v in d['directions'].items():
        exceeds = 'YES (mean)' if v['mean_abs_d_cross'] > v['paired_mde_n10'] else 'max only'
        lines.append(f"| {k} | {v['mean_abs_d_cross']:.4f} | {v['max_abs_d_cross']:.4f} | "
                      f"{v['paired_mde_n10']:.4f} | {exceeds} |")

    lines += ['', '## Per-seed records', '',
              '| Direction | Seed | same F1 fp32 | same F1 int8 | cross F1 fp32 | cross F1 int8 | '
              'cross ROC fp32 | cross ROC int8 | d_same | d_cross | d_gap |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in d['per_seed_records']:
        lines.append(
            f"| {r['source']}→{r['target']} | {r['seed']} | {r['same_f1_fp32']:.4f} | "
            f"{r['same_f1_int8']:.4f} | {r['cross_f1_fp32']:.4f} | {r['cross_f1_int8']:.4f} | "
            f"{r['cross_roc_fp32']:.4f} | {r['cross_roc_int8']:.4f} | {r['d_same']:+.4f} | "
            f"{r['d_cross']:+.4f} | {r['d_gap']:+.4f} |"
        )

    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print(f'wrote {OUT.name}')


if __name__ == '__main__':
    main()
