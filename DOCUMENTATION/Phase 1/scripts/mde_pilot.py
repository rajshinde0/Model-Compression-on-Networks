"""MDE pilot - measure the real paired noise floor before Phase 2 spends compute on ~150 runs.

Both figures currently in circulation answer the wrong question: the documented "~0.019 at 5
seeds, ~0.013 at 10" was computed from Phase 0's sklearn-probe seed variance over a 6-direction
population that no longer exists; the raw seed sd re-measured on the real frozen 4-direction
Keras population (0.0448 mean) gives an unpaired MDE of ~0.056 - but the plan mandates a PAIRED
design (every compressed variant derives from the same base model per seed), and in a paired test
the relevant variance is sd(d_gap), the seed-to-seed spread of the per-seed DIFFERENCE, not of the
raw values. How much the seed's shared contribution cancels between fp32 and its compressed
sibling is empirical and unmeasured until this script runs.

NO RETRAINING. Loads the existing fp32 .keras files from Phase 1/models/ (trained by
train_phase1.py), reconstructs the identical preprocessing (same split seed, same scaler - fit is
deterministic given the same data and seed, so refitting reproduces it exactly), then quantizes
each loaded model to int8 post-training (no QAT - that needs retraining and isn't required to
measure paired variance).

Architecture: keras_mlp(128,64,32) only - gate2.py's PREFERRED_MLP, the designated compression
subject (03_MLP... see 04_MLP_ARCHITECTURE_DECISION.md).

Reuses harness.py's evaluate() UNCHANGED for every metric - only a TFLiteAdapter class is added
here so an int8 TFLite interpreter presents the same `.predict(X, verbose=0)` interface as a Keras
model, letting harness.predict_proba()'s existing 'keras_mlp' branch handle it with no modification
to harness.py itself.
"""
import os

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

import harness as h

HERE = Path(__file__).resolve().parent
OUT_JSON = HERE / 'results_mde_pilot.json'
OUT_MD = HERE / 'results_mde_pilot.md'

ARCH_LABEL = '128,64,32'
HIDDEN = (128, 64, 32)
DIRECTIONS = [('Bot-IoT', 'IoT-23'), ('NF-ToN-IoT', 'NF-CIC2018'),
              ('Bot-IoT', 'TON_IoT'), ('NF-BoT-IoT', 'NF-ToN-IoT')]
SEEDS = list(range(10))
SAMPLE_SEED, SPLIT_SEED = 7, 11
REP_N = 200
Z = 2.8  # unpaired/paired MDE coefficient, matching 02_REVIEW_RESPONSE.md SS2's convention


class TFLiteAdapter:
    """Wraps a converted TFLite model so it presents model.predict(X, verbose=0) like Keras,
    so harness.py's predict_proba() dispatch for 'keras_mlp' works unmodified."""

    def __init__(self, tflite_bytes):
        self.tflite_bytes = tflite_bytes

    def predict(self, X, verbose=0):
        X = np.asarray(X, dtype=np.float32)
        interp = tf.lite.Interpreter(model_content=self.tflite_bytes)
        inp = interp.get_input_details()[0]
        outd = interp.get_output_details()[0]
        interp.resize_tensor_input(inp['index'], [X.shape[0], X.shape[1]])
        interp.allocate_tensors()
        interp.set_tensor(inp['index'], X)
        interp.invoke()
        return interp.get_tensor(outd['index']).reshape(-1, 1)


def build_fp32_tm(source_name, seed_model):
    """Reconstruct the TrainedModel wrapper around the EXISTING .keras file for this seed -
    no training happens here. The split/scaler are recomputed, not retrained: both are
    deterministic given the same source data and split seed, so this reproduces the exact
    preprocessing train_phase1.py used originally."""
    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': seed_model}
    df = h.load_pool('source', source_name)
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_train, idx_calib = train_test_split(idx, test_size=h.CALIB_FRACTION,
                                             random_state=SPLIT_SEED, stratify=y)
    d_train, d_calib, y_calib = df.iloc[idx_train], df.iloc[idx_calib], y[idx_calib]

    Xn_train = h.smoothfeat(d_train)
    scaler = StandardScaler().fit(Xn_train)

    base_model_id = h.make_base_model_id('keras_mlp', source_name, ARCH_LABEL, seeds)
    model_path = h.MODELS_DIR / f'{base_model_id}.keras'
    if not model_path.exists():
        raise FileNotFoundError(f'expected existing fp32 model not found: {model_path}')
    model = tf.keras.models.load_model(model_path)

    X_calib = scaler.transform(h.smoothfeat(d_calib))
    proba_calib = model.predict(X_calib, verbose=0).ravel()
    calib_threshold = h.source_calibrated_threshold(y_calib, proba_calib)

    tm = h.TrainedModel(family='keras_mlp', source=source_name, architecture=ARCH_LABEL,
                         seeds=seeds, base_model_id=base_model_id,
                         n_params=h.mlp_param_count(Xn_train.shape[1], HIDDEN), model=model,
                         prep_fn=h.smoothfeat, scaler=scaler, calib_threshold=calib_threshold,
                         data_version=h.data_version())
    return tm, X_calib


def quantize_int8(tm, X_calib):
    """Post-training int8 quantization. Representative dataset drawn from the held-out
    CALIBRATION slice of the SOURCE (never the target - Rule 11), ~200 samples."""
    n = min(REP_N, len(X_calib))
    rep_idx = np.random.default_rng(0).choice(len(X_calib), size=n, replace=False)
    rep_sample = X_calib[rep_idx].astype(np.float32)

    def rep_gen():
        for row in rep_sample:
            yield [row.reshape(1, -1)]

    converter = tf.lite.TFLiteConverter.from_keras_model(tm.model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = rep_gen
    tflite_bytes = converter.convert()
    return replace(tm, model=TFLiteAdapter(tflite_bytes), base_model_id=tm.base_model_id + '_int8')


def main():
    t0 = time.time()
    print('representative_dataset source: held-out CALIBRATION slice of the SOURCE pool '
          f'({REP_N} samples), never the target - Rule 11.')
    per_direction = {}
    all_records = []

    for source, target in DIRECTIONS:
        print(f'\n=== {source} -> {target} ===')
        d_same, d_cross, d_gap = [], [], []
        for s in SEEDS:
            tm_fp32, X_calib = build_fp32_tm(source, s)
            tm_int8 = quantize_int8(tm_fp32, X_calib)

            same_fp32 = h.evaluate(tm_fp32, source, same_network=True)
            same_int8 = h.evaluate(tm_int8, source, same_network=True)
            cross_fp32 = h.evaluate(tm_fp32, target)
            cross_int8 = h.evaluate(tm_int8, target)

            ds = same_int8['macro_f1_at_0.5'] - same_fp32['macro_f1_at_0.5']
            dc = cross_int8['macro_f1_at_0.5'] - cross_fp32['macro_f1_at_0.5']
            dg = ds - dc
            d_same.append(ds)
            d_cross.append(dc)
            d_gap.append(dg)

            all_records.append({
                'source': source, 'target': target, 'seed': s,
                'same_f1_fp32': same_fp32['macro_f1_at_0.5'], 'same_f1_int8': same_int8['macro_f1_at_0.5'],
                'cross_f1_fp32': cross_fp32['macro_f1_at_0.5'], 'cross_f1_int8': cross_int8['macro_f1_at_0.5'],
                'cross_roc_fp32': cross_fp32['roc_auc'], 'cross_roc_int8': cross_int8['roc_auc'],
                'd_same': round(ds, 5), 'd_cross': round(dc, 5), 'd_gap': round(dg, 5),
            })
            print(f'  seed {s}: same_f1 fp32={same_fp32["macro_f1_at_0.5"]:.4f} int8={same_int8["macro_f1_at_0.5"]:.4f}  '
                  f'cross_f1 fp32={cross_fp32["macro_f1_at_0.5"]:.4f} int8={cross_int8["macro_f1_at_0.5"]:.4f}  '
                  f'd_gap={dg:+.4f}')

        d_same, d_cross, d_gap = np.array(d_same), np.array(d_cross), np.array(d_gap)
        per_direction[f'{source}->{target}'] = {
            'mean_d_same': float(d_same.mean()), 'sd_d_same': float(d_same.std(ddof=1)),
            'mean_d_cross': float(d_cross.mean()), 'sd_d_cross': float(d_cross.std(ddof=1)),
            'mean_d_gap': float(d_gap.mean()), 'sd_d_gap': float(d_gap.std(ddof=1)),
            'mean_abs_d_cross': float(np.abs(d_cross).mean()),
            'max_abs_d_cross': float(np.abs(d_cross).max()),
        }
        print(f'  d_same:  mean={d_same.mean():+.4f} sd={d_same.std(ddof=1):.4f}')
        print(f'  d_cross: mean={d_cross.mean():+.4f} sd={d_cross.std(ddof=1):.4f}')
        print(f'  d_gap:   mean={d_gap.mean():+.4f} sd={d_gap.std(ddof=1):.4f}')

    # ---------------------------------------------------------------------
    # Reference raw (unpaired) seed sds - from results_phase1_summary.json, verified before
    # this script was written; recomputed inline here too as a consistency check.
    # ---------------------------------------------------------------------
    summary = json.load(open(HERE / 'results_phase1_summary.json'))
    ref_sd = {}
    for source, target in DIRECTIONS:
        r = [x for x in summary if x['source'] == source and x['target'] == target
             and not x['same_network'] and x['family'] == 'keras_mlp(128,64,32)'][0]
        ref_sd[f'{source}->{target}'] = r['std_f1_at_0.5']

    out = {'seeds': SEEDS, 'architecture': ARCH_LABEL, 'representative_dataset': 'source calibration holdout, 200 samples',
           'quantization': 'post-training int8, tf.lite.TFLiteConverter, optimizations=[DEFAULT]',
           'directions': {}}

    for key in per_direction:
        pd = per_direction[key]
        raw_sd = ref_sd[key]
        var_reduction = raw_sd / pd['sd_d_gap'] if pd['sd_d_gap'] > 0 else float('inf')
        paired_mde_5 = Z * pd['sd_d_gap'] * (1 / 5) ** 0.5
        paired_mde_10 = Z * pd['sd_d_gap'] * (1 / 10) ** 0.5
        unpaired_mde_5 = Z * raw_sd * (2 / 5) ** 0.5
        unpaired_mde_10 = Z * raw_sd * (2 / 10) ** 0.5
        out['directions'][key] = {
            **pd,
            'raw_unpaired_seed_sd_reference': raw_sd,
            'variance_reduction_ratio': var_reduction,
            'paired_mde_n5': paired_mde_5, 'paired_mde_n10': paired_mde_10,
            'unpaired_mde_n5': unpaired_mde_5, 'unpaired_mde_n10': unpaired_mde_10,
        }

    out['per_seed_records'] = all_records
    json.dump(out, open(OUT_JSON, 'w'), indent=1)
    print(f'\nwrote {OUT_JSON.name}, total runtime {time.time()-t0:.0f}s')


if __name__ == '__main__':
    main()
