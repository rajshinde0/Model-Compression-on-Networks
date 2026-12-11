"""Pick the Phase 4 deployment subset and emit a manifest. RUNS ON THE PC.

Why a subset and not the whole 783-variant zoo:

  - Hardware cost is determined by (architecture, technique, level), not by the trained weights.
    Seed-to-seed variation in latency is measurement noise, not model variation, so a handful of
    seeds per cell plus many repeats per measurement beats one repeat on thirty seeds.
  - Phase 2 measured pruned artifacts as the SAME SIZE as their fp32 parent, and Phase 3 showed the
    weights really do differ. So pruning is expected to measure identically on size and latency
    while differing on accuracy. `prune` levels are kept in the subset precisely to TEST that
    expectation rather than assume it -- if a pruned variant times differently, the dense-kernel
    assumption is wrong and Phase 2's conclusion needs revisiting.

PASS 1 is MLP-only: the Pi carries the inference runtime alone (`PI_SETUP.md` §4 rule 4), and
DecisionTree / LogisticRegression are sklearn pickles. They are PASS 2, after scikit-learn is
installed, so the MLP numbers are taken on the as-built minimal environment and cannot be
contaminated by that change.

Usage:
    python stage_pi_subset.py --seeds 3                 # write manifest only
    python stage_pi_subset.py --seeds 3 --copy          # also scp artifacts to the Pi
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]            # DOCUMENTATION/
ACCOUNTING = ROOT / 'Phase 2' / 'scripts'
ZOO = ROOT / 'Phase 2' / 'models'
# mDNS, not a literal IP: the Pi is on DHCP and its address HAS moved (192.168.0.163 -> .164 on
# the 5 Nov reboot). `edi-pi.local` resolves regardless, so it is the stable handle.
PI = 'rajshinde@edi-pi.local'
PI_DIR = '~/edi-bench'

# TFLite families only in pass 1. Every technique that can differ on size or graph structure,
# plus all four prune levels to test the "identical" expectation.
WANT_TECHNIQUES = {'fp32_tflite', 'ptq_int8', 'ptq_int8_io', 'qat_int8',
                   'prune', 'prune_then_int8'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', type=int, default=3,
                    help='model seeds per (arch, technique, level) cell')
    ap.add_argument('--copy', action='store_true', help='scp the artifacts to the Pi')
    a = ap.parse_args()

    variants = []
    for f in ('results_compression_accounting.json',
              'results_compression_accounting_mlp32.json'):
        p = ACCOUNTING / f
        if not p.exists():
            sys.exit(f'missing accounting file: {p}')
        variants += json.loads(p.read_text())['variants']

    sel, skipped = [], 0
    for v in variants:
        if v['family'] != 'keras_mlp' or v['technique'] not in WANT_TECHNIQUES:
            skipped += 1
            continue
        if v['seeds']['model'] >= a.seeds:
            continue
        name = v['artifact']
        if not (ZOO / name).exists():
            sys.exit(f'artifact missing from zoo: {name}')
        sel.append({
            'variant_id': v['variant_id'], 'artifact': name,
            'family': v['family'], 'architecture': v['architecture'],
            'technique': v['technique'], 'level': v['level'],
            'source': v['source'], 'seeds': v['seeds'],
            'pc_file_bytes': v['file_bytes'],
            'int8_io': v['technique'] == 'ptq_int8_io',
        })

    sel.sort(key=lambda d: (d['architecture'], d['technique'],
                            d['level'] if d['level'] is not None else -1,
                            d['source'], d['seeds']['model']))
    cells = {(d['architecture'], d['technique'], d['level']) for d in sel}
    manifest = {
        'generated_by': 'stage_pi_subset.py',
        'pass': 1,
        'pass_note': 'TFLite/keras_mlp only. DecisionTree + LogisticRegression are pass 2, after '
                     'scikit-learn is installed on the Pi.',
        'seeds_per_cell': a.seeds,
        'n_variants': len(sel), 'n_cells': len(cells),
        'variants': sel,
    }
    out = Path(__file__).parent / 'pi_bench_manifest.json'
    out.write_text(json.dumps(manifest, indent=1))

    print(f'selected {len(sel)} artifacts across {len(cells)} cells '
          f'({a.seeds} seeds each); skipped {skipped} non-pass-1 variants')
    by = {}
    for d in sel:
        by.setdefault((d['architecture'], d['technique']), []).append(d)
    for k in sorted(by):
        lv = sorted({str(x['level']) for x in by[k]})
        print(f"  {k[0]:10} {k[1]:17} n={len(by[k]):3}  levels={','.join(lv)}")
    print(f'\nmanifest -> {out.name}')

    if a.copy:
        subprocess.run(['ssh', PI, f'mkdir -p {PI_DIR}/models'], check=True)
        files = [str(ZOO / d['artifact']) for d in sel]
        print(f'copying {len(files)} artifacts to {PI}:{PI_DIR}/models/ ...')
        # one scp invocation, many sources
        subprocess.run(['scp', '-q'] + files + [f'{PI}:{PI_DIR}/models/'], check=True)
        subprocess.run(['scp', '-q', str(out), f'{PI}:{PI_DIR}/'], check=True)
        print('copied manifest + artifacts')


if __name__ == '__main__':
    main()
