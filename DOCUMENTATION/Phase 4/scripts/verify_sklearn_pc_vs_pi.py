"""Do the sklearn models predict IDENTICALLY on the Pi and on the PC? RUNS ON BOTH.

Why this exists. Phase 1 logged that **RandomForest does not reproduce on sklearn 1.9.0** while
DecisionTree and the MLP do -- so this project already has direct evidence that sklearn version
differences can silently change a model's behaviour. Pass 2 runs DecisionTree and
LogisticRegression pickles on a *different machine*, and `pip install scikit-learn` on the Pi
initially pulled **1.9.1** against the locked **1.9.0**. It has since been pinned to 1.9.0, but
numpy still differs (PC 2.5.2, Pi 2.5.3 -- not downgraded, because that risks ai-edge-litert).

Version strings are a proxy. Identical predictions are the thing. If the Pi predicts differently,
pass 2's latency numbers would describe a model whose accuracy Phase 3 never measured, and the
cost-vs-accuracy join would be comparing two different models.

Run on each machine with --emit, then compare the two JSON files with --compare.

Usage:
    # on the PC
    python verify_sklearn_pc_vs_pi.py --emit --out preds_pc.json
    # on the Pi
    ~/edi-venv/bin/python verify_sklearn_pc_vs_pi.py --emit --out preds_pi.json \
        --models-dir models_sklearn --inputs-dir pass2_inputs
    # back on the PC
    python verify_sklearn_pc_vs_pi.py --compare preds_pc.json preds_pi.json
"""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N_ROWS = 512          # enough to exercise many tree paths; keeps the JSON small


def emit(models_dir, inputs_dir, manifest, inputs_manifest, out):
    import joblib
    import sklearn

    man = json.loads(Path(manifest).read_text())
    inman = json.loads(Path(inputs_manifest).read_text())
    arrays = {}
    for i in inman['inputs']:
        p = Path(inputs_dir) / i['file']
        if p.exists():
            arrays[(i['family'], i['source'], i['kind'])] = np.load(p)

    rows = []
    for v in man['variants']:
        # On the Pi everything is flattened into one dir. On the PC the fp32 baselines live in
        # Phase 1/models (read-only) and the compressed variants in the Phase 2 zoo, so fall back
        # to the absolute path the manifest recorded.
        p = Path(models_dir) / v['artifact'] if models_dir else Path(v['src_path'])
        if not p.exists():
            continue
        blob = joblib.load(p)
        model = blob['model']
        scaler = blob.get('scaler')
        for kind in ('same', 'cross'):
            X = arrays.get((v['family'], v['source'], kind))
            if X is None:
                continue
            Xs = X[:N_ROWS]
            if scaler is not None:
                Xs = scaler.transform(Xs)
            pr = model.predict_proba(Xs)[:, 1].astype(np.float64)
            rows.append({
                'variant_id': v['variant_id'], 'kind': kind,
                'n': int(pr.shape[0]),
                # full-precision digest: any bit difference changes it
                'sha256': hashlib.sha256(pr.tobytes()).hexdigest(),
                'sum': float(pr.sum()), 'mean': float(pr.mean()),
                'min': float(pr.min()), 'max': float(pr.max()),
                # exact float64 bytes, so elementwise diffs and 0.5-threshold flips are computable
                'pred_b64': base64.b64encode(pr.tobytes()).decode('ascii'),
            })

    payload = {
        'machine': sys.platform,
        'python': sys.version.split()[0],
        'sklearn': sklearn.__version__,
        'numpy': np.__version__,
        'joblib': joblib.__version__,
        'n_rows_per_case': N_ROWS,
        'n_cases': len(rows),
        'cases': rows,
    }
    Path(out).write_text(json.dumps(payload, indent=1))
    print('{}: sklearn {} numpy {} -> {} cases, wrote {}'.format(
        sys.platform, sklearn.__version__, np.__version__, len(rows), out))


def compare(a_path, b_path):
    a = json.loads(Path(a_path).read_text())
    b = json.loads(Path(b_path).read_text())
    print('A: {:10} sklearn {} numpy {} ({} cases)'.format(
        a['machine'], a['sklearn'], a['numpy'], a['n_cases']))
    print('B: {:10} sklearn {} numpy {} ({} cases)'.format(
        b['machine'], b['sklearn'], b['numpy'], b['n_cases']))
    bi = {(c['variant_id'], c['kind']): c for c in b['cases']}

    # Bit-identity is NOT the right criterion across architectures: a float64 matrix-vector
    # product reorders on ARM vs x86, so LogisticRegression legitimately differs in the last bits.
    # What matters is whether any DECISION changes. Two tolerances:
    #   - elementwise agreement to FP64 round-off (TOL_ELEM)
    #   - and zero predictions flipping across the 0.5 threshold, which is what macro-F1 reads
    TOL_ELEM = 1e-9
    identical = 0
    missing = 0
    rows = []
    for c in a['cases']:
        k = (c['variant_id'], c['kind'])
        d = bi.get(k)
        if d is None:
            missing += 1
            continue
        pa = np.frombuffer(base64.b64decode(c['pred_b64']), dtype=np.float64)
        pb = np.frombuffer(base64.b64decode(d['pred_b64']), dtype=np.float64)
        bit_same = (d['sha256'] == c['sha256'])
        if bit_same:
            identical += 1
        max_elem = float(np.max(np.abs(pa - pb))) if pa.size == pb.size else float('inf')
        flips = int(np.sum((pa >= 0.5) != (pb >= 0.5))) if pa.size == pb.size else -1
        rows.append({'variant_id': c['variant_id'], 'kind': c['kind'],
                     'family': ('decision_tree' if 'decision_tree' in c['variant_id']
                                else 'logistic_regression'),
                     'bit_identical': bit_same, 'max_abs_elem_diff': max_elem,
                     'threshold_flips': flips, 'n': int(pa.size)})
    n = len(a['cases'])
    worst_elem = max((r['max_abs_elem_diff'] for r in rows), default=0.0)
    total_flips = sum(r['threshold_flips'] for r in rows)
    by_fam = {}
    for r in rows:
        f = by_fam.setdefault(r['family'], {'n': 0, 'bit_identical': 0, 'worst_elem': 0.0, 'flips': 0})
        f['n'] += 1
        f['bit_identical'] += int(r['bit_identical'])
        f['worst_elem'] = max(f['worst_elem'], r['max_abs_elem_diff'])
        f['flips'] += r['threshold_flips']

    print()
    print('cases compared        : {}  (missing on B: {})'.format(n, missing))
    print('bit-identical         : {} / {}'.format(identical, n))
    print('worst elementwise diff: {:.3e}   (tolerance {:.0e})'.format(worst_elem, TOL_ELEM))
    print('predictions flipping across the 0.5 threshold: {}'.format(total_flips))
    print()
    print('{:22} {:>6} {:>14} {:>14} {:>7}'.format('family', 'cases', 'bit-identical', 'worst |diff|', 'flips'))
    for fam in sorted(by_fam):
        f = by_fam[fam]
        print('{:22} {:>6} {:>14} {:>14.3e} {:>7}'.format(
            fam, f['n'], '{}/{}'.format(f['bit_identical'], f['n']), f['worst_elem'], f['flips']))

    ok = (missing == 0 and worst_elem < TOL_ELEM and total_flips == 0)
    verdict = ('EQUIVALENT — differences are FP64 round-off from ARM-vs-x86 arithmetic ordering; '
               'no prediction changes side of the 0.5 threshold, so no metric at reported '
               'precision can differ. Pass 2 measures the same models Phase 3 evaluated.'
               if ok else
               'NOT EQUIVALENT — a decision actually changes; pass 2 would describe a different '
               'model than Phase 3 evaluated')
    print()
    print('VERDICT:', verdict)
    out = HERE / 'results_sklearn_pc_vs_pi.json'
    out.write_text(json.dumps({
        'a': {k: a[k] for k in ('machine', 'python', 'sklearn', 'numpy', 'joblib')},
        'b': {k: b[k] for k in ('machine', 'python', 'sklearn', 'numpy', 'joblib')},
        'criterion': 'elementwise agreement < {:g} AND zero 0.5-threshold flips. Bit-identity is '
                     'deliberately NOT the criterion: a float64 matvec reorders between ARM and '
                     'x86, so LogisticRegression differs in the last bits by construction.'
                     .format(TOL_ELEM),
        'tolerance_elementwise': TOL_ELEM,
        'n_cases': n, 'n_bit_identical': identical, 'n_missing': missing,
        'worst_abs_elem_diff': worst_elem, 'total_threshold_flips': total_flips,
        'by_family': by_fam, 'per_case': rows,
        'n_rows_per_case': a['n_rows_per_case'], 'verdict': verdict,
    }, indent=1))
    print('wrote', out.name)
    return 0 if ok else 1



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emit', action='store_true')
    ap.add_argument('--compare', nargs=2, metavar=('A', 'B'))
    ap.add_argument('--out', default='preds.json')
    ap.add_argument('--manifest', default='pi_bench_manifest_sklearn.json')
    ap.add_argument('--inputs-manifest', default='pass2_inputs_manifest.json')
    ap.add_argument('--models-dir', default=None)
    ap.add_argument('--inputs-dir', default='pass2_inputs')
    a = ap.parse_args()
    if a.compare:
        sys.exit(compare(*a.compare))
    if a.emit:
        # models_dir None => resolve each pickle from the manifest's recorded absolute path
        emit(a.models_dir, a.inputs_dir, a.manifest, a.inputs_manifest, a.out)
        return
    ap.error('pass --emit or --compare')


if __name__ == '__main__':
    main()
