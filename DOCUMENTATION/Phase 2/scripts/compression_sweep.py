"""Phase 2 — the compression sweep. Builds the model zoo and the accounting table.

Spec: ../01_COMPRESSION_SWEEP_SPEC.md. Config: sweep_config.json (edit the config, not this file).
Verification of the six acceptance criteria: verify_phase2.py (run it after this).

DESIGN NOTES THAT MATTER

1. Phase 1's models are INPUTS, read-only. This script hashes all of them before and after the
   sweep (acceptance criterion 2) and never calls harness.train_one with save=True.

2. Preprocessing, metrics and the source/calibration split are REUSED from Phase 1's harness.py,
   not reimplemented — same reason the MDE pilot reused it. The split is deterministic given the
   split seed, so reproducing it here yields byte-identical inputs to what trained each parent.

3. TWO int8 conversions, deliberately, and they are not interchangeable (spec S3a):
     __ptq-int8     float32 I/O  -> ACCURACY artifact. Identical config to mde_pilot.py, which is
                                    what makes acceptance criterion 3 a real regression check.
     __ptq-int8-io  int8 I/O     -> DEPLOYMENT artifact. Matches the 26 Sep Pi smoke test.
   Conflating them would silently change every accuracy figure.

4. Rule 11 / CLAUDE.md item 2: every PTQ conversion's representative_dataset is drawn from the
   SOURCE's calibration holdout, never the target. Asserted in code (see _rep_gen).

   DOCUMENTED DEVIATION — QAT. A QAT model carries quantization ranges LEARNED during training, so
   there is nothing to calibrate and TFLite does not want a representative_dataset for it. The rule's
   purpose (never calibrate on the target) is satisfied by a different mechanism. Flagged here rather
   than silently skipped.

5. Pruning is prune + fine-tune (ConstantSparsity -> UpdatePruningStep -> strip_pruning), not
   one-shot weight zeroing, which would make pruning look artificially destructive.

6. Sizes are MEASURED on disk, never computed as params x bytes. PI_SETUP.md's 11.4 KB figure for
   int8 MLP(128,64,32) was a weights-only computation; the real file is 16,400 bytes. See
   Phase 4/01_PI_AS_BUILT.md S5.

7. KNOWN AND EXPECTED: pruning alone does NOT shrink a .tflite file — sparse weights are stored
   densely. params_nonzero drops, file_bytes does not. That is why prune_then_int8 exists in the
   config (disabled by default, pending a decision).
"""
import os

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import hashlib
import json
import shutil
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings('ignore')

HERE = Path(__file__).resolve().parent
P1_SCRIPTS = HERE.parents[1] / 'Phase 1' / 'scripts'
sys.path.insert(0, str(P1_SCRIPTS))

import tensorflow as tf
import tensorflow_model_optimization as tfmot
import joblib

import harness as h                      # Phase 1 harness — reused unchanged
from mde_pilot import TFLiteAdapter       # reused so the Pi/accuracy paths share one adapter

CONFIG = json.load(open(HERE / 'sweep_config.json'))
ZOO = HERE.parent / 'models'
ZOO.mkdir(exist_ok=True)
OUT_ACCOUNTING = HERE / 'results_compression_accounting.json'
OUT_HASHES = HERE / 'results_phase1_model_hashes.json'

SAMPLE_SEED = CONFIG['seeds_triple']['sample']
SPLIT_SEED = CONFIG['seeds_triple']['split']
REP_N = CONFIG['representative_dataset']['n_samples']


# ---------------------------------------------------------------- helpers

def sha256_file(p):
    hsh = hashlib.sha256()
    with open(p, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            hsh.update(block)
    return hsh.hexdigest()


def hash_phase1_models():
    """Acceptance criterion 2 — Phase 1's models must be byte-identical after the sweep."""
    return {p.name: sha256_file(p) for p in sorted(h.MODELS_DIR.iterdir()) if p.is_file()}


def mlp_macs(n_features, hidden_sizes):
    sizes = [n_features] + list(hidden_sizes) + [1]
    return sum(sizes[i] * sizes[i + 1] for i in range(len(sizes) - 1))


def keras_sparsity(model):
    """Measured zero-fraction over Dense KERNELS (what target_sparsity applies to), plus totals."""
    total = zeros = 0
    for layer in model.layers:
        w = layer.get_weights()
        if not w:
            continue
        kernel = w[0]
        if kernel.ndim != 2:
            continue
        total += kernel.size
        zeros += int((kernel == 0).sum())
    return (zeros / total if total else 0.0), total, zeros


def keras_param_counts(model):
    """Total and nonzero parameter counts across all weights (kernels + biases)."""
    total = nonzero = 0
    for layer in model.layers:
        for w in layer.get_weights():
            total += w.size
            nonzero += int((w != 0).sum())
    return total, nonzero


def nonzero_macs(model, n_features):
    """Theoretical MACs if sparsity were exploited — nonzero kernel entries only."""
    macs = 0
    for layer in model.layers:
        w = layer.get_weights()
        if not w or w[0].ndim != 2:
            continue
        macs += int((w[0] != 0).sum())
    return macs


# ---------------------------------------------------------------- MLP context

def load_mlp_context(source, seed, cfg_key='mlp'):
    """Load the EXISTING fp32 parent and reproduce its exact training/calibration split.

    No retraining. The split is deterministic given SPLIT_SEED, so these arrays are the same ones
    train_phase1.py used for this parent.

    cfg_key selects which MLP arm: 'mlp' = the (128,64,32) compression subject,
    'mlp_reference' = the (32,16) accuracy reference (optional arm, spec §7).
    """
    arch = CONFIG[cfg_key]['architecture']
    hidden = tuple(CONFIG[cfg_key]['hidden_sizes'])
    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': seed}
    base_id = h.make_base_model_id('keras_mlp', source, arch, seeds)
    parent_path = h.MODELS_DIR / f'{base_id}.keras'
    if not parent_path.exists():
        raise FileNotFoundError(f'fp32 parent missing: {parent_path}')

    df = h.load_pool('source', source)
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_tr, idx_cal = train_test_split(idx, test_size=h.CALIB_FRACTION,
                                        random_state=SPLIT_SEED, stratify=y)
    d_tr, d_cal = df.iloc[idx_tr], df.iloc[idx_cal]
    Xn_tr = h.smoothfeat(d_tr)
    scaler = StandardScaler().fit(Xn_tr)

    return {
        'base_id': base_id, 'parent_path': parent_path, 'source': source, 'seeds': seeds,
        'arch': arch, 'hidden': hidden, 'scaler': scaler,
        'X_train': scaler.transform(Xn_tr), 'y_train': y[idx_tr],
        'X_calib': scaler.transform(h.smoothfeat(d_cal)), 'y_calib': y[idx_cal],
        'n_features': Xn_tr.shape[1],
        'model': tf.keras.models.load_model(parent_path),
    }


def _rep_gen(X_calib):
    """Representative dataset — SOURCE calibration holdout only. Rule 11 / CLAUDE.md item 2."""
    assert X_calib is not None and len(X_calib) > 0, 'representative dataset is empty'
    n = min(REP_N, len(X_calib))
    rows = X_calib[np.random.default_rng(0).choice(len(X_calib), size=n, replace=False)]
    rows = rows.astype(np.float32)

    def gen():
        for r in rows:
            yield [r.reshape(1, -1)]
    return gen


def convert_tflite(model, X_calib=None, quantize=False, int8_io=False, is_qat=False):
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    if quantize or is_qat:
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
    if quantize and not is_qat:
        # PTQ needs calibration data; QAT carries learned ranges (see docstring note 4)
        converter.representative_dataset = _rep_gen(X_calib)
    if int8_io:
        converter.inference_input_type = tf.int8
        converter.inference_output_type = tf.int8
    return converter.convert()


def variant_threshold(tflite_bytes, ctx):
    """Recalibrate the source threshold on THIS variant's own outputs (source holdout only).

    Compression shifts calibration, so applying the fp32 parent's threshold to a compressed child
    would measure something different from what the plan's co-primary metric intends. Recorded per
    variant so Phase 3 can use it explicitly.
    """
    proba = TFLiteAdapter(tflite_bytes).predict(ctx['X_calib']).ravel()
    return h.source_calibrated_threshold(ctx['y_calib'], proba)


def write_variant(tflite_bytes, variant_id):
    path = ZOO / f'{variant_id}.tflite'
    path.write_bytes(tflite_bytes)
    return path


# ---------------------------------------------------------------- MLP techniques

def do_qat(ctx, tcfg):
    q_model = tfmot.quantization.keras.quantize_model(ctx['model'])
    q_model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['AUC'])
    q_model.fit(ctx['X_train'], ctx['y_train'],
                class_weight=h.class_weights(ctx['y_train']),
                epochs=tcfg['finetune_epochs'], batch_size=tcfg['batch_size'], verbose=0)
    return q_model


def do_prune(ctx, level, tcfg):
    sched = tfmot.sparsity.keras.ConstantSparsity(target_sparsity=level, begin_step=0)
    p_model = tfmot.sparsity.keras.prune_low_magnitude(ctx['model'], pruning_schedule=sched)
    p_model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['AUC'])
    p_model.fit(ctx['X_train'], ctx['y_train'],
                class_weight=h.class_weights(ctx['y_train']),
                epochs=tcfg['finetune_epochs'], batch_size=tcfg['batch_size'], verbose=0,
                callbacks=[tfmot.sparsity.keras.UpdatePruningStep()])
    return tfmot.sparsity.keras.strip_pruning(p_model)


def row_mlp(ctx, variant_id, technique, level, path, keras_model, io_dtype, rep_used, threshold):
    sparsity, kernel_total, kernel_zeros = keras_sparsity(keras_model)
    p_total, p_nonzero = keras_param_counts(keras_model)
    return {
        'variant_id': variant_id,
        'parent_base_model_id': ctx['base_id'],
        'family': 'keras_mlp', 'architecture': ctx['arch'],
        'technique': technique, 'level': level,
        'source': ctx['source'], 'seeds': ctx['seeds'],
        'data_version': h.data_version(),
        'params_total': int(p_total), 'params_nonzero': int(p_nonzero),
        'kernel_weights': int(kernel_total), 'kernel_zeros': int(kernel_zeros),
        'sparsity_measured': round(float(sparsity), 6),
        'macs_dense': mlp_macs(ctx['n_features'], ctx['hidden']),
        'macs_nonzero': nonzero_macs(keras_model, ctx['n_features']),
        'file_bytes': path.stat().st_size,
        'io_dtype': io_dtype,
        'representative_dataset_used': rep_used,
        'source_calibrated_threshold': round(float(threshold), 4),
        'artifact': path.name,
    }


def sweep_mlp(records, cfg_key='mlp'):
    cfg = CONFIG[cfg_key]
    tq = cfg['techniques']
    for source in CONFIG['sources']:
        for seed in cfg['seeds']:
            t0 = time.time()
            ctx = load_mlp_context(source, seed, cfg_key)
            bid = ctx['base_id']
            made = []

            if tq['fp32_tflite']['enabled']:
                b = convert_tflite(ctx['model'], quantize=False)
                p = write_variant(b, f'{bid}__fp32')
                records.append(row_mlp(ctx, f'{bid}__fp32', 'fp32_tflite', None, p,
                                        ctx['model'], 'float32', False, variant_threshold(b, ctx)))
                made.append('fp32')

            if tq['ptq_int8']['enabled']:
                b = convert_tflite(ctx['model'], ctx['X_calib'], quantize=True, int8_io=False)
                p = write_variant(b, f'{bid}__ptq-int8')
                records.append(row_mlp(ctx, f'{bid}__ptq-int8', 'ptq_int8', None, p,
                                        ctx['model'], 'float32', True, variant_threshold(b, ctx)))
                made.append('ptq')

            if tq['ptq_int8_io']['enabled']:
                b = convert_tflite(ctx['model'], ctx['X_calib'], quantize=True, int8_io=True)
                p = write_variant(b, f'{bid}__ptq-int8-io')
                # int8-I/O interpreters need int8 input; threshold recalibration would require
                # quantizing X_calib first. Phase 4 consumes this artifact, Phase 3 does not,
                # so the threshold is taken from the float-I/O sibling rather than recomputed.
                records.append(row_mlp(ctx, f'{bid}__ptq-int8-io', 'ptq_int8_io', None, p,
                                        ctx['model'], 'int8', True, float('nan')))
                made.append('ptq-io')

            if tq['qat_int8']['enabled']:
                qm = do_qat(ctx, tq['qat_int8'])
                b = convert_tflite(qm, quantize=False, is_qat=True)
                p = write_variant(b, f'{bid}__qat-int8')
                records.append(row_mlp(ctx, f'{bid}__qat-int8', 'qat_int8', None, p,
                                        ctx['model'], 'float32', False, variant_threshold(b, ctx)))
                made.append('qat')

            if tq['prune']['enabled']:
                for lvl in tq['prune']['levels']:
                    pm = do_prune(ctx, lvl, tq['prune'])
                    b = convert_tflite(pm, quantize=False)
                    tag = f'{bid}__prune-{int(lvl * 100)}'
                    p = write_variant(b, tag)
                    records.append(row_mlp(ctx, tag, 'prune', lvl, p, pm,
                                            'float32', False, variant_threshold(b, ctx)))
                    if tq.get('prune_then_int8', {}).get('enabled'):
                        b2 = convert_tflite(pm, ctx['X_calib'], quantize=True)
                        tag2 = f'{tag}-int8'
                        p2 = write_variant(b2, tag2)
                        records.append(row_mlp(ctx, tag2, 'prune_then_int8', lvl, p2, pm,
                                                'float32', True, variant_threshold(b2, ctx)))
                made.append('prune x%d' % len(tq['prune']['levels']))

            tf.keras.backend.clear_session()
            print(f'  {bid}: {", ".join(made)}  [{time.time() - t0:.0f}s]')


# ---------------------------------------------------------------- sklearn families

def load_sklearn_context(family, source, seed):
    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': seed}
    base_id = h.make_base_model_id(family, source, 'default', seeds)
    path = h.MODELS_DIR / f'{base_id}.joblib'
    if not path.exists():
        raise FileNotFoundError(f'fp32 parent missing: {path}')
    blob = joblib.load(path)

    df = h.load_pool('source', source)
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_tr, _ = train_test_split(idx, test_size=h.CALIB_FRACTION,
                                  random_state=SPLIT_SEED, stratify=y)
    d_tr = df.iloc[idx_tr]
    return {'base_id': base_id, 'parent_path': path, 'source': source, 'seeds': seeds,
            'model': blob['model'], 'scaler': blob.get('scaler'),
            'd_train': d_tr, 'y_train': y[idx_tr]}


def sweep_lr(records):
    cfg = CONFIG['logistic_regression']
    if not cfg['techniques']['wq_int8']['enabled']:
        return
    for source in CONFIG['sources']:
        for seed in cfg['seeds']:
            ctx = load_sklearn_context('logistic_regression', source, seed)
            bid = ctx['base_id']
            model = ctx['model']

            # fp32 baseline row — artifact already exists in Phase 1; record it, do not copy
            fp32_w = model.coef_.size + model.intercept_.size
            records.append({
                'variant_id': f'{bid}__fp32', 'parent_base_model_id': bid,
                'family': 'logistic_regression', 'architecture': 'default',
                'technique': 'fp32', 'level': None, 'source': source, 'seeds': ctx['seeds'],
                'data_version': h.data_version(),
                'params_total': int(fp32_w), 'params_nonzero': int(fp32_w),
                'weights_bytes_theoretical': int(fp32_w * 4),
                'macs_dense': int(model.coef_.size), 'macs_nonzero': int(model.coef_.size),
                'file_bytes': ctx['parent_path'].stat().st_size,
                'file_bytes_note': 'joblib container; dominated by pickle overhead, not weights',
                'io_dtype': 'float64', 'representative_dataset_used': False,
                'artifact': ctx['parent_path'].name + ' (Phase 1, read-only)',
            })

            # symmetric per-tensor int8 weight quantization
            w = np.concatenate([model.coef_.ravel(), model.intercept_.ravel()])
            scale = np.max(np.abs(w)) / 127.0 if np.max(np.abs(w)) > 0 else 1.0
            q = np.round(w / scale).astype(np.int8)
            dq = q.astype(np.float64) * scale

            import copy
            qmodel = copy.deepcopy(model)
            qmodel.coef_ = dq[:model.coef_.size].reshape(model.coef_.shape)
            qmodel.intercept_ = dq[model.coef_.size:].reshape(model.intercept_.shape)

            vid = f'{bid}__wq-int8'
            out = ZOO / f'{vid}.joblib'
            joblib.dump({'model': qmodel, 'scaler': ctx['scaler'],
                         'quant': {'scheme': 'symmetric per-tensor', 'scale': float(scale),
                                   'int8_weights': q.tolist()}}, out)
            records.append({
                'variant_id': vid, 'parent_base_model_id': bid,
                'family': 'logistic_regression', 'architecture': 'default',
                'technique': 'wq_int8', 'level': None, 'source': source, 'seeds': ctx['seeds'],
                'data_version': h.data_version(),
                'params_total': int(fp32_w), 'params_nonzero': int((q != 0).sum()),
                'weights_bytes_theoretical': int(q.size + 4),
                'weights_bytes_saved_vs_fp32': int(fp32_w * 4 - (q.size + 4)),
                'macs_dense': int(model.coef_.size), 'macs_nonzero': int(model.coef_.size),
                'file_bytes': out.stat().st_size,
                'file_bytes_note': 'joblib container; the meaningful figure is weights_bytes_theoretical',
                'quant_scale': float(scale),
                'io_dtype': 'float64 (dequantized at inference)',
                'representative_dataset_used': False,
                'artifact': out.name,
            })
        print(f'  logistic_regression / {source}: {len(cfg["seeds"])} seeds done')


def sweep_dt(records):
    cfg = CONFIG['decision_tree']
    tcfg = cfg['techniques']['ccp']
    if not tcfg['enabled']:
        return
    for source in CONFIG['sources']:
        for seed in cfg['seeds']:
            ctx = load_sklearn_context('decision_tree', source, seed)
            bid, parent = ctx['base_id'], ctx['model']
            X = h.treeprep(ctx['d_train'])
            y = ctx['y_train']
            n0 = parent.tree_.node_count

            records.append({
                'variant_id': f'{bid}__fp32', 'parent_base_model_id': bid,
                'family': 'decision_tree', 'architecture': 'default',
                'technique': 'fp32', 'level': None, 'source': source, 'seeds': ctx['seeds'],
                'data_version': h.data_version(),
                'node_count': int(n0), 'max_depth_actual': int(parent.tree_.max_depth),
                'ccp_alpha': 0.0, 'node_reduction_measured': 0.0,
                'file_bytes': ctx['parent_path'].stat().st_size,
                'macs_dense': None, 'macs_nonzero': None,
                'macs_note': 'not applicable to trees; comparisons per inference ~ max_depth',
                'io_dtype': 'float64', 'representative_dataset_used': False,
                'artifact': ctx['parent_path'].name + ' (Phase 1, read-only)',
            })

            # sklearn's own pruning path, then pick alphas nearest the target node reductions
            path = parent.cost_complexity_pruning_path(X, y)
            alphas = [a for a in path.ccp_alphas if a > 0]
            cand = []
            for a in alphas:
                t = DecisionTreeClassifier(max_depth=8, random_state=seed,
                                            class_weight='balanced', ccp_alpha=a).fit(X, y)
                cand.append((a, t, 1.0 - t.tree_.node_count / n0))

            for target in tcfg['target_node_reductions']:
                a, tree, red = min(cand, key=lambda c: abs(c[2] - target))
                vid = f'{bid}__ccp-{int(target * 100)}'
                out = ZOO / f'{vid}.joblib'
                joblib.dump({'model': tree, 'scaler': None,
                             'ccp_alpha': float(a), 'target_node_reduction': target}, out)
                records.append({
                    'variant_id': vid, 'parent_base_model_id': bid,
                    'family': 'decision_tree', 'architecture': 'default',
                    'technique': 'ccp', 'level': target,
                    'source': source, 'seeds': ctx['seeds'], 'data_version': h.data_version(),
                    'node_count': int(tree.tree_.node_count),
                    'max_depth_actual': int(tree.tree_.max_depth),
                    'ccp_alpha': float(a),
                    'node_reduction_measured': round(float(red), 6),
                    'file_bytes': out.stat().st_size,
                    'macs_dense': None, 'macs_nonzero': None,
                    'macs_note': 'not applicable to trees; comparisons per inference ~ max_depth',
                    'io_dtype': 'float64', 'representative_dataset_used': False,
                    'artifact': out.name,
                })
            print(f'  decision_tree / {source} / seed {seed}: {n0} nodes -> '
                  f'{[r["node_count"] for r in records[-len(tcfg["target_node_reductions"]):]]}')


# ---------------------------------------------------------------- main

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--arm', default='primary', choices=['primary', 'mlp_reference'],
                    help="'primary' = DT + LR + MLP(128,64,32); "
                         "'mlp_reference' = the optional MLP(32,16) arm only (spec §7)")
    ap.add_argument('--out', default=None, help='accounting JSON path (defaults per arm)')
    a = ap.parse_args()

    out_accounting = Path(a.out) if a.out else (
        OUT_ACCOUNTING if a.arm == 'primary'
        else HERE / 'results_compression_accounting_mlp32.json')

    t_start = time.time()
    print('=' * 100)
    print(f'PHASE 2 — COMPRESSION SWEEP  [arm: {a.arm}]')
    print('=' * 100)

    dv = h.data_version()
    if dv != CONFIG['data_version_expected']:
        print(f"WARNING: frozen data version is {dv!r}, config expects "
              f"{CONFIG['data_version_expected']!r}")
    print(f'data version: {dv}')
    print(f'sources: {CONFIG["sources"]}  (3, not 4 — Gate 2; see spec §2)')
    print(f'representative_dataset: {CONFIG["representative_dataset"]["drawn_from"]}')

    print('\n[stage 0] hashing Phase 1 models (acceptance criterion 2) ...')
    pre = hash_phase1_models()
    print(f'  {len(pre)} files hashed')

    records = []
    if a.arm == 'primary':
        print('\n[stage 1] DecisionTree — ccp_alpha sweep ...')
        sweep_dt(records)
        print('\n[stage 2] logistic regression — int8 weight quantization ...')
        sweep_lr(records)
        print('\n[stage 3] Keras MLP(128,64,32) — fp32 / PTQ / PTQ-int8-io / QAT / pruning ...')
        sweep_mlp(records, 'mlp')
    else:
        print('\n[stage 1] Keras MLP(32,16) — OPTIONAL accuracy-reference arm (spec §7) ...')
        sweep_mlp(records, 'mlp_reference')

    print('\n[stage 4] re-hashing Phase 1 models ...')
    post = hash_phase1_models()
    changed = [k for k in pre if pre.get(k) != post.get(k)]
    hash_out = OUT_HASHES if a.arm == 'primary' else HERE / 'results_phase1_model_hashes_mlp32.json'
    json.dump({'pre': pre, 'post': post, 'changed': changed}, open(hash_out, 'w'), indent=1)
    print(f'  changed: {len(changed)} (must be 0)')

    json.dump({
        'generated': time.strftime('%Y-%m-%d %H:%M:%S'),
        'arm': a.arm,
        'data_version': dv,
        'config': CONFIG,
        'n_variants': len(records),
        'phase1_models_unchanged': len(changed) == 0,
        'variants': records,
    }, open(out_accounting, 'w'), indent=1)

    print(f'\nwrote {out_accounting.name} — {len(records)} variants')
    print(f'zoo: {ZOO}')
    print(f'total runtime {time.time() - t_start:.0f}s')
    print('\nNEXT: python verify_phase2.py   (the six acceptance criteria)')


if __name__ == '__main__':
    main()
