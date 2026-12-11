"""Phase 3 — push every compressed variant back through the UNCHANGED Phase 1 harness.

Produces unaggregated per-seed records. All aggregation happens in phase3_analyse.py, never here —
the harness output contract (Phase 1/06, implementation_plan.md §5) requires it, because Phase 3's
paired design cannot be rebuilt from pre-averaged numbers.

DESIGN NOTES

1. `harness.py` is imported and used UNCHANGED, exactly as Phase 2 and the MDE pilot did. The only
   adaptation is an `lru_cache` wrapped around `h.load_pool` **in this module**, so the 250k-row
   target parquets are not re-read ~900 times. `harness.py` on disk stays byte-identical.

2. **`ptq_int8_io` variants are excluded.** Those are int8-input/output DEPLOYMENT artifacts for the
   Pi (Phase 4); feeding them float32 features would be meaningless. Their accuracy is represented
   by their float-I/O sibling (`ptq_int8`), which is the artifact the MDE pilot validated.

3. **The source-calibrated-threshold metric is recorded CROSS-NETWORK ONLY.**
   `harness.evaluate(..., same_network=True)` uses the *calibration split* as the same-network test
   set — the same rows the threshold was fitted on — so that metric would be fitted and tested on
   identical data. Nothing earlier is invalidated (Phase 1 and Gate 2 both used the fixed 0.5
   threshold), but a `gap` built from an optimistic same-network number would be wrong by
   construction. Same-network therefore reports fixed-0.5 macro-F1 and ROC-AUC only.

4. DT/LR **fp32 baseline rows point at `Phase 1/models/`** (read-only), not the Phase 2 zoo — the
   accounting table marks them "(Phase 1, read-only)". Handled in `load_variant_model`.

5. Scalers are reconstructed from the parent's deterministic split, not stored — same approach as
   `mde_pilot.build_fp32_tm` and `compression_sweep.load_mlp_context`.
"""
import os

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import functools
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings('ignore')

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1]
P1_SCRIPTS = DOCS / 'Phase 1' / 'scripts'
P2_SCRIPTS = DOCS / 'Phase 2' / 'scripts'
ZOO = DOCS / 'Phase 2' / 'models'
sys.path.insert(0, str(P1_SCRIPTS))
sys.path.insert(0, str(P2_SCRIPTS))

import joblib
import harness as h
from mde_pilot import TFLiteAdapter
import compression_sweep as cs

# --- the only harness adaptation: cache pool loads (harness.py itself untouched) -----------
h.load_pool = functools.lru_cache(maxsize=16)(h.load_pool)

OUT = HERE / 'results_phase3_records.json'

# frozen study population (Gate 2) — source -> cross-network targets
DIRECTIONS = {
    'Bot-IoT': ['IoT-23', 'TON_IoT'],
    'NF-BoT-IoT': ['NF-ToN-IoT'],
    'NF-ToN-IoT': ['NF-CIC2018'],
}
PANEL = {'IoT-23': 1, 'TON_IoT': 1, 'NF-ToN-IoT': 1, 'NF-CIC2018': 2}

ARCH_TO_CFGKEY = {'128,64,32': 'mlp', '32,16': 'mlp_reference'}
EXCLUDE_TECHNIQUES = {'ptq_int8_io'}

_mlp_ctx = {}


def mlp_ctx(source, seed, cfg_key):
    k = (source, seed, cfg_key)
    if k not in _mlp_ctx:
        _mlp_ctx[k] = cs.load_mlp_context(source, seed, cfg_key)
    return _mlp_ctx[k]


def load_accounting():
    files = [P2_SCRIPTS / 'results_compression_accounting.json',
             P2_SCRIPTS / 'results_compression_accounting_mlp32.json']
    variants = []
    for f in files:
        if f.exists():
            d = json.load(open(f))
            for v in d['variants']:
                v['_accounting_file'] = f.name
                variants.append(v)
        else:
            print(f'  NOTE {f.name} not present — skipping that arm')
    return variants


def artifact_path(v):
    """Zoo artifact, or the Phase 1 read-only parent for DT/LR fp32 rows."""
    name = v['artifact']
    if '(Phase 1' in name:
        return h.MODELS_DIR / name.split(' ')[0]
    return ZOO / name


def load_variant_model(v):
    """Return a harness.TrainedModel for this variant, or None if unsupported."""
    fam, src = v['family'], v['source']
    seeds = v['seeds']
    path = artifact_path(v)
    if not path.exists():
        return None, f'artifact missing: {path.name}'

    if fam == 'keras_mlp':
        cfg_key = ARCH_TO_CFGKEY.get(v['architecture'])
        if cfg_key is None:
            return None, f'unknown architecture {v["architecture"]}'
        ctx = mlp_ctx(src, seeds['model'], cfg_key)
        model = TFLiteAdapter(path.read_bytes())
        prep, scaler = h.smoothfeat, ctx['scaler']
    elif fam == 'logistic_regression':
        blob = joblib.load(path)
        model, prep, scaler = blob['model'], h.smoothfeat, blob.get('scaler')
    elif fam == 'decision_tree':
        blob = joblib.load(path)
        model, prep, scaler = blob['model'], h.treeprep, None
    else:
        return None, f'unknown family {fam}'

    thr = v.get('source_calibrated_threshold')
    if thr is None or (isinstance(thr, float) and np.isnan(thr)):
        thr = 0.5

    tm = h.TrainedModel(
        family='keras_mlp' if fam == 'keras_mlp' else fam,
        source=src, architecture=v['architecture'], seeds=seeds,
        base_model_id=v['variant_id'], n_params=v.get('params_total') or 0,
        model=model, prep_fn=prep, scaler=scaler,
        calib_threshold=float(thr), data_version=v['data_version'])
    return tm, None


def record(v, ev, kind, target):
    """One unaggregated row. Calibrated-threshold metric is cross-network only (note 3)."""
    r = {
        'variant_id': v['variant_id'], 'parent_base_model_id': v['parent_base_model_id'],
        'family': v['family'], 'architecture': v['architecture'],
        'technique': v['technique'], 'level': v['level'],
        'source': v['source'], 'target': target, 'kind': kind,
        'panel': PANEL.get(target) if kind == 'cross' else None,
        'seeds': v['seeds'], 'seed': v['seeds']['model'],
        'data_version': v['data_version'],
        'macro_f1_at_0.5': ev['macro_f1_at_0.5'],
        'roc_auc': ev['roc_auc'],
        'trivial_baseline': ev['trivial_baseline'],
        'target_attack_rate': ev['target_attack_rate'],
        'pass_rule6': ev['pass'],
        'file_bytes': v.get('file_bytes'),
        'params_nonzero': v.get('params_nonzero'),
        'node_count': v.get('node_count'),
    }
    if kind == 'cross':
        r['source_calibrated_threshold'] = ev['source_calibrated_threshold']
        r['macro_f1_at_source_threshold'] = ev['macro_f1_at_source_threshold']
    else:
        r['source_calibrated_threshold'] = None
        r['macro_f1_at_source_threshold'] = None
        r['_note'] = 'calibrated-threshold metric omitted same-network: the same-network test set IS '\
                     'the calibration split, so it would be fitted and tested on identical rows'
    return r


def main():
    t0 = time.time()
    print('=' * 100)
    print('PHASE 3 — CROSS-EVALUATION OF THE COMPRESSED ZOO')
    print('=' * 100)

    variants = load_accounting()
    todo = [v for v in variants if v['technique'] not in EXCLUDE_TECHNIQUES]
    print(f'variants in accounting: {len(variants)}')
    print(f'accuracy-relevant (excluding {sorted(EXCLUDE_TECHNIQUES)}): {len(todo)}')
    n_evals = sum(1 + len(DIRECTIONS.get(v['source'], [])) for v in todo)
    print(f'evaluations to run: {n_evals}')
    print(f'data version: {h.data_version()}')
    print('\nmetric policy: fixed-0.5 macro-F1 + ROC-AUC on BOTH sides; '
          'source-calibrated-threshold macro-F1 CROSS-NETWORK ONLY (see module docstring note 3)\n')

    records, skipped = [], []
    for i, v in enumerate(todo, 1):
        tm, err = load_variant_model(v)
        if tm is None:
            skipped.append({'variant_id': v['variant_id'], 'reason': err})
            continue
        try:
            ev = h.evaluate(tm, v['source'], same_network=True)
            records.append(record(v, ev, 'same', v['source']))
            for tgt in DIRECTIONS.get(v['source'], []):
                ev = h.evaluate(tm, tgt)
                records.append(record(v, ev, 'cross', tgt))
        except Exception as e:
            skipped.append({'variant_id': v['variant_id'], 'reason': f'{type(e).__name__}: {e}'})
        if i % 25 == 0 or i == len(todo):
            print(f'  {i}/{len(todo)} variants · {len(records)} records · '
                  f'{len(skipped)} skipped · [{time.time()-t0:.0f}s]', flush=True)

    json.dump({
        'generated': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data_version': h.data_version(),
        'directions': DIRECTIONS, 'panels': PANEL,
        'excluded_techniques': sorted(EXCLUDE_TECHNIQUES),
        'metric_policy': {
            'both_sides': ['macro_f1_at_0.5', 'roc_auc'],
            'cross_network_only': ['macro_f1_at_source_threshold'],
            'why': 'same-network test set IS the calibration split; a calibrated-threshold metric '
                   'there would be fitted and tested on the same rows',
        },
        'n_variants_evaluated': len(todo) - len(skipped),
        'n_records': len(records), 'skipped': skipped,
        'records': records,
    }, open(OUT, 'w'), indent=1)

    print(f'\nwrote {OUT.name} — {len(records)} records, {len(skipped)} skipped '
          f'[{time.time()-t0:.0f}s]')
    if skipped:
        print('SKIPPED:')
        for s in skipped[:10]:
            print(f'  {s["variant_id"]}: {s["reason"]}')
    print('\nNEXT: python phase3_analyse.py')


if __name__ == '__main__':
    main()
