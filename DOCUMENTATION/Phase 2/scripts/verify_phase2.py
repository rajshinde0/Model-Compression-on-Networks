"""Phase 2 — verify the six acceptance criteria from ../01_COMPRESSION_SWEEP_SPEC.md §5.

Run after compression_sweep.py. Writes results_phase2_verification.json.

Criterion 3 is the load-bearing one: the sweep's float-I/O PTQ variants must reproduce the MDE
pilot's int8 cross-network macro-F1 to 4 decimals, on the 4 frozen directions x 10 seeds. The pilot
already ran that exact conversion on these exact parents, so this is a regression check against a
known-good reference rather than an inspection — the same style as D1's criterion 4, which is what
caught the v1.0 freeze error.
"""
import os

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import json
import sys
import time
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np

warnings.filterwarnings('ignore')

HERE = Path(__file__).resolve().parent
P1_SCRIPTS = HERE.parents[1] / 'Phase 1' / 'scripts'
sys.path.insert(0, str(P1_SCRIPTS))

import harness as h
from mde_pilot import TFLiteAdapter
import compression_sweep as cs

ACCOUNTING = HERE / 'results_compression_accounting.json'
ACCOUNTING_MLP32 = HERE / 'results_compression_accounting_mlp32.json'   # optional arm, spec §7
HASHES = HERE / 'results_phase1_model_hashes.json'
MDE_REF = P1_SCRIPTS / 'results_mde_pilot.json'
OUT = HERE / 'results_phase2_verification.json'
ZOO = HERE.parent / 'models'

FROZEN_DIRECTIONS = [
    ('Bot-IoT', 'IoT-23'), ('Bot-IoT', 'TON_IoT'),
    ('NF-BoT-IoT', 'NF-ToN-IoT'), ('NF-ToN-IoT', 'NF-CIC2018'),
]

_ctx_cache = {}


def ctx_for(source, seed):
    if (source, seed) not in _ctx_cache:
        _ctx_cache[(source, seed)] = cs.load_mlp_context(source, seed)
    return _ctx_cache[(source, seed)]


def c1_paired_integrity(variants):
    """Every variant names an existing fp32 parent + full seed triple. Zero orphans."""
    problems = []
    for v in variants:
        bid = v.get('parent_base_model_id')
        if not bid:
            problems.append({'variant': v['variant_id'], 'issue': 'no parent_base_model_id'})
            continue
        keras = h.MODELS_DIR / f'{bid}.keras'
        job = h.MODELS_DIR / f'{bid}.joblib'
        if not keras.exists() and not job.exists():
            problems.append({'variant': v['variant_id'], 'issue': f'parent not on disk: {bid}'})
        s = v.get('seeds') or {}
        if not all(k in s for k in ('sample', 'split', 'model')):
            problems.append({'variant': v['variant_id'], 'issue': 'incomplete seed triple'})
    return {'pass': not problems, 'n_variants': len(variants), 'problems': problems[:20]}


def c2_parents_untouched():
    d = json.load(open(HASHES))
    return {'pass': len(d['changed']) == 0, 'n_files': len(d['pre']), 'changed': d['changed']}


def c3_ptq_regression(variants, tol):
    """Reproduce results_mde_pilot.json's int8 cross-network macro-F1 to 4 dp."""
    ref = json.load(open(MDE_REF))
    ref_map = {(r['source'], r['target'], r['seed']): r['cross_f1_int8']
               for r in ref['per_seed_records']}

    by_parent = {v['parent_base_model_id']: v for v in variants
                 if v['technique'] == 'ptq_int8' and v['family'] == 'keras_mlp'}

    rows, flagged = [], []
    for source, target in FROZEN_DIRECTIONS:
        for seed in cs.CONFIG['mlp']['seeds']:
            seeds = {'sample': cs.SAMPLE_SEED, 'split': cs.SPLIT_SEED, 'model': seed}
            bid = h.make_base_model_id('keras_mlp', source, cs.CONFIG['mlp']['architecture'], seeds)
            v = by_parent.get(bid)
            if v is None:
                flagged.append({'direction': f'{source}->{target}', 'seed': seed,
                                'issue': 'no ptq_int8 variant for this parent'})
                continue
            expected = ref_map.get((source, target, seed))
            if expected is None:
                continue  # direction/seed not in the pilot's reference set

            ctx = ctx_for(source, seed)
            tm = h.TrainedModel(
                family='keras_mlp', source=source, architecture=ctx['arch'], seeds=seeds,
                base_model_id=v['variant_id'], n_params=v['params_total'],
                model=TFLiteAdapter((ZOO / v['artifact']).read_bytes()),
                prep_fn=h.smoothfeat, scaler=ctx['scaler'],
                calib_threshold=0.5, data_version=h.data_version())
            got = h.evaluate(tm, target)['macro_f1_at_0.5']
            diff = got - expected
            rows.append({'direction': f'{source}->{target}', 'seed': seed,
                         'mde_pilot_int8_f1': expected, 'phase2_ptq_f1': got,
                         'diff': round(float(diff), 6)})
            if abs(diff) > tol:
                flagged.append({'direction': f'{source}->{target}', 'seed': seed,
                                'expected': expected, 'got': got, 'diff': round(float(diff), 6)})
            print(f'    {source}->{target} seed {seed}: pilot={expected:.4f} '
                  f'phase2={got:.4f} diff={diff:+.6f}')
    return {'pass': not flagged, 'tolerance': tol, 'n_compared': len(rows),
            'flagged': flagged, 'comparisons': rows}


def c4_sparsity(variants, tol):
    flagged = []
    for v in variants:
        if v['technique'] not in ('prune', 'prune_then_int8'):
            continue
        nominal, measured = v['level'], v.get('sparsity_measured')
        if measured is None or abs(measured - nominal) > tol:
            flagged.append({'variant': v['variant_id'], 'nominal': nominal,
                            'measured': measured})
    n = sum(1 for v in variants if v['technique'] in ('prune', 'prune_then_int8'))
    return {'pass': not flagged, 'tolerance': tol, 'n_pruned_variants': n, 'flagged': flagged[:20]}


REQUIRED = {
    'keras_mlp': ['params_total', 'params_nonzero', 'macs_dense', 'file_bytes'],
    'logistic_regression': ['params_total', 'file_bytes', 'weights_bytes_theoretical'],
    'decision_tree': ['node_count', 'max_depth_actual', 'file_bytes'],
}


def c5_accounting_complete(variants):
    missing = []
    for v in variants:
        for f in REQUIRED.get(v['family'], []):
            if v.get(f) is None:
                missing.append({'variant': v['variant_id'], 'field': f})
    return {'pass': not missing, 'n_variants': len(variants),
            'required_fields': REQUIRED, 'missing': missing[:20]}


def c6_rule11(variants):
    """Every PTQ-family conversion must have used a source-derived representative dataset.
    QAT is the documented exception — it carries ranges learned during training."""
    needs_rep = ('ptq_int8', 'ptq_int8_io', 'prune_then_int8')
    problems = []
    for v in variants:
        t = v['technique']
        used = v.get('representative_dataset_used')
        if t in needs_rep and used is not True:
            problems.append({'variant': v['variant_id'], 'technique': t,
                             'issue': 'int8 conversion without representative_dataset'})
        if t == 'qat_int8' and used is True:
            problems.append({'variant': v['variant_id'], 'technique': t,
                             'issue': 'QAT should not use a representative dataset'})
    return {'pass': not problems,
            'representative_dataset_source': cs.CONFIG['representative_dataset']['drawn_from'],
            'qat_exception': 'QAT carries quantization ranges learned during training; nothing to '
                             'calibrate. Rule 11\'s purpose (never calibrate on the target) is met '
                             'by a different mechanism.',
            'problems': problems[:20]}


def main():
    t0 = time.time()
    acc = json.load(open(ACCOUNTING))
    variants = list(acc['variants'])
    n_primary = len(variants)
    n_mlp32 = 0
    if ACCOUNTING_MLP32.exists():
        acc32 = json.load(open(ACCOUNTING_MLP32))
        variants += acc32['variants']
        n_mlp32 = len(acc32['variants'])
    tolc = cs.CONFIG['acceptance']

    print('=' * 100)
    print(f'PHASE 2 VERIFICATION — {len(variants)} variants '
          f'({n_primary} primary + {n_mlp32} MLP(32,16) optional arm), '
          f'data version {acc["data_version"]}')
    print('=' * 100)
    print('criteria 1/2/4/5/6 cover BOTH arms; criterion 3 keys on the (128,64,32) arm, which is\n'
          'the only one the MDE pilot measured a reference for.')

    print('\n[1] paired-design integrity ...')
    r1 = c1_paired_integrity(variants)
    print(f'    {"PASS" if r1["pass"] else "FAIL"} — {r1["n_variants"]} variants, '
          f'{len(r1["problems"])} problems')

    print('\n[2] Phase 1 parents untouched ...')
    r2 = c2_parents_untouched()
    print(f'    {"PASS" if r2["pass"] else "FAIL"} — {r2["n_files"]} files, '
          f'{len(r2["changed"])} changed')

    print('\n[3] int8 PTQ regression vs MDE pilot (the load-bearing check) ...')
    r3 = c3_ptq_regression(variants, tolc['ptq_regression_tolerance'])
    print(f'    {"PASS" if r3["pass"] else "FAIL"} — {r3["n_compared"]} compared, '
          f'{len(r3["flagged"])} flagged')

    print('\n[4] pruning actually achieved its nominal sparsity ...')
    r4 = c4_sparsity(variants, tolc['sparsity_tolerance'])
    print(f'    {"PASS" if r4["pass"] else "FAIL"} — {r4["n_pruned_variants"]} pruned variants, '
          f'{len(r4["flagged"])} out of tolerance')

    print('\n[5] accounting table complete ...')
    r5 = c5_accounting_complete(variants)
    print(f'    {"PASS" if r5["pass"] else "FAIL"} — {len(r5["missing"])} missing fields')

    print('\n[6] Rule 11 — representative dataset from the source only ...')
    r6 = c6_rule11(variants)
    print(f'    {"PASS" if r6["pass"] else "FAIL"} — {len(r6["problems"])} problems')

    out = {
        'generated': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data_version': acc['data_version'],
        'n_variants': len(variants),
        'n_variants_primary_arm': n_primary,
        'n_variants_mlp32_optional_arm': n_mlp32,
        'coverage_note': 'criteria 1/2/4/5/6 cover both arms; criterion 3 keys on the '
                         '(128,64,32) arm, the only one with an MDE-pilot reference',
        'criteria': {
            '1_paired_design_integrity': r1,
            '2_phase1_parents_untouched': r2,
            '3_ptq_regression_vs_mde_pilot': r3,
            '4_sparsity_achieved': r4,
            '5_accounting_complete': r5,
            '6_rule11_representative_dataset': r6,
        },
    }
    allpass = all(out['criteria'][k]['pass'] for k in out['criteria'])
    out['all_criteria_pass'] = allpass
    json.dump(out, open(OUT, 'w'), indent=1)

    print('\n' + '=' * 100)
    print(f'ALL SIX CRITERIA: {"PASS" if allpass else "AT LEAST ONE FAILED — see above"}')
    print('=' * 100)
    print(f'wrote {OUT.name}  [{time.time() - t0:.0f}s]')


if __name__ == '__main__':
    main()
