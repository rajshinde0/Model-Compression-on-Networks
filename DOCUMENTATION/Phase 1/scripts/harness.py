"""Phase 1 Task C - the reusable evaluation harness.

This module is reused UNCHANGED by Phase 3 (implementation_plan.md v2.2 SS5) - the output
contract below is fixed now and must not be retrofitted later:

  - Unaggregated per-seed output. Aggregation happens only in the analysis layer, never here.
  - Every record carries the seed triple (sample/split/model), a `base_model_id`, and the
    frozen data version tag, so Phase 3's paired design can trace every compressed variant back
    to the exact base model + seed it was derived from.
  - Threshold policy: ROC-AUC gap is a co-headline alongside the macro-F1 gap; the headline
    macro-F1 is always reported at a fixed 0.5 threshold; a source-calibrated secondary
    threshold (picked on a held-out split of the SOURCE, never the target) is reported alongside
    it, per 06_PREPROCESSING_CONTRACT.md Rule 11 and the Mechanism-3 calibration diagnosis in
    PHASE0_TEAM_REFERENCE.md SS5.
  - Trained models are persisted to Phase 1/models/ under `base_model_id` so Phase 2 can load the
    exact base model for compression.

Note on Rule 8 (attack-type coverage): the frozen/ parquets carry only the six aligned features
and the binary label `y` - attack-type granularity does not survive the freeze. Rule 8's coverage
check was therefore already performed once, at Phase 0 freeze time (see
Phase 0/01_DATA_INVENTORY.md), on the full raw captures, not on frozen/. This harness reports
`target_attack_rate` (the binary proxy already used throughout Phase 0) per direction; it cannot
recompute a multiclass attack-type distribution from frozen/ alone.

Preprocessing follows 06_PREPROCESSING_CONTRACT.md Rule 11 throughout: every transform (scaler,
one-hot, threshold calibration) is fit on the SOURCE only and applied to the target, never fit on
target or pooled data.
"""
import os

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import hashlib
import json
import time
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings('ignore')

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parents[1] / 'Phase 0' / 'frozen'
MODELS_DIR = HERE.parent / 'models'
MODELS_DIR.mkdir(exist_ok=True)

F6 = ['proto', 'duration', 'src_bytes', 'dst_bytes', 'src_pkts', 'dst_pkts']
NUM = F6[1:]
PM = {'tcp': 0, 'udp': 1, 'icmp': 2}
PROTOS = ['tcp', 'udp', 'icmp']
CALIB_FRACTION = 0.10   # held-out slice of the SOURCE for threshold calibration (Rule 11)


def data_version():
    return json.load(open(FROZEN / 'MANIFEST.json'))['version']


def load_pool(kind, name):
    """kind: 'source' or 'target'."""
    return pd.read_parquet(FROZEN / f'{kind}_{name}.parquet')


def trivial_baseline(y):
    return max(f1_score(y, np.ones_like(y), average='macro', zero_division=0),
               f1_score(y, np.zeros_like(y), average='macro', zero_division=0))


def treeprep(d):
    """Ordinal proto encoding, raw numerics - for DecisionTree (scale/encoding invariant)."""
    X = d[F6].copy()
    X['proto'] = X['proto'].map(PM).fillna(3).astype(int)
    return X.values.astype(float)


def smoothfeat(d):
    """One-hot proto + log1p numerics - for the smooth families (logistic regression, MLP),
    per Rule 11: an ordinal proto code asserts a false ordering a smooth model would believe."""
    P = np.stack([(d['proto'].values == p).astype(float) for p in PROTOS]
                 + [(~d['proto'].isin(PROTOS)).values.astype(float)], axis=1)
    return np.hstack([P, np.log1p(np.clip(d[NUM].values.astype(float), 0, None))])


def build_mlp(n_features, hidden_sizes, seed):
    tf.random.set_seed(seed)
    inputs = tf.keras.Input(shape=(n_features,))
    x = inputs
    for h in hidden_sizes:
        x = tf.keras.layers.Dense(h, activation='relu',
                                   kernel_initializer=tf.keras.initializers.GlorotUniform(seed=seed))(x)
    outputs = tf.keras.layers.Dense(1, activation='sigmoid',
                                     kernel_initializer=tf.keras.initializers.GlorotUniform(seed=seed))(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['AUC'])
    return model


def mlp_param_count(n_features, hidden_sizes):
    sizes = [n_features] + list(hidden_sizes) + [1]
    return sum(sizes[i] * sizes[i + 1] + sizes[i + 1] for i in range(len(sizes) - 1))


def class_weights(y):
    n = len(y)
    n1 = int(y.sum())
    n0 = n - n1
    return {0: n / (2.0 * n0) if n0 else 1.0, 1: n / (2.0 * n1) if n1 else 1.0}


def source_calibrated_threshold(y_true, proba):
    """Threshold maximizing macro-F1 on a held-out SOURCE split. Never called with target data."""
    candidates = np.unique(np.round(proba, 3))
    if len(candidates) == 0:
        return 0.5
    best_t, best_f1 = 0.5, -1.0
    for t in candidates:
        f1 = f1_score(y_true, (proba >= t).astype(int), average='macro', zero_division=0)
        if f1 > best_f1:
            best_f1, best_t = f1, t
    return float(best_t)


@dataclass
class TrainedModel:
    family: str                 # 'decision_tree' | 'logistic_regression' | 'keras_mlp'
    source: str
    architecture: str           # e.g. 'default' or '128,64,32'
    seeds: dict                 # {'sample': 7, 'split': 11, 'model': s}
    base_model_id: str
    n_params: int
    model: object
    prep_fn: callable
    scaler: object              # None for decision_tree
    calib_threshold: float
    data_version: str


def make_base_model_id(family, source, architecture, seeds):
    return (f"{family}_{architecture.replace(',', '-')}_{source}"
            f"_s{seeds['sample']}-{seeds['split']}-{seeds['model']}")


def train_one(family, source_name, seeds, architecture='default', hidden_sizes=(32, 16),
              save=True):
    """Train one model of `family` on `source_name`'s frozen source pool.

    Splits the source pool into a training slice and a small held-out calibration slice
    (Rule 11: the calibration threshold is fit on the source, never the target). Persists the
    trained model under its base_model_id so Phase 2 can load the exact base model later.
    """
    df = load_pool('source', source_name)
    y = df.y.values.astype(int)
    idx = np.arange(len(df))
    idx_train, idx_calib = train_test_split(
        idx, test_size=CALIB_FRACTION, random_state=seeds['split'], stratify=y)
    d_train, y_train = df.iloc[idx_train], y[idx_train]
    d_calib, y_calib = df.iloc[idx_calib], y[idx_calib]

    base_model_id = make_base_model_id(family, source_name, architecture, seeds)
    scaler = None

    if family == 'decision_tree':
        X_train, X_calib = treeprep(d_train), treeprep(d_calib)
        model = DecisionTreeClassifier(max_depth=8, random_state=seeds['model'],
                                        class_weight='balanced').fit(X_train, y_train)
        n_params = model.tree_.node_count
        prep_fn = treeprep

    elif family == 'logistic_regression':
        Xn_train, Xn_calib = smoothfeat(d_train), smoothfeat(d_calib)
        scaler = StandardScaler().fit(Xn_train)
        model = LogisticRegression(class_weight='balanced', max_iter=500,
                                    random_state=seeds['model']).fit(scaler.transform(Xn_train), y_train)
        n_params = model.coef_.size + model.intercept_.size
        X_calib = scaler.transform(Xn_calib)
        prep_fn = smoothfeat

    elif family == 'keras_mlp':
        Xn_train, Xn_calib = smoothfeat(d_train), smoothfeat(d_calib)
        scaler = StandardScaler().fit(Xn_train)
        Xs_train = scaler.transform(Xn_train)
        model = build_mlp(Xs_train.shape[1], hidden_sizes, seeds['model'])
        cw = class_weights(y_train)
        es = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=8,
                                               restore_best_weights=True)
        model.fit(Xs_train, y_train, validation_split=0.1, class_weight=cw, epochs=120,
                  batch_size=256, verbose=0, callbacks=[es])
        n_params = mlp_param_count(Xs_train.shape[1], hidden_sizes)
        X_calib = scaler.transform(Xn_calib)
        prep_fn = smoothfeat
    else:
        raise ValueError(family)

    proba_calib = predict_proba(model, family, X_calib)
    calib_threshold = source_calibrated_threshold(y_calib, proba_calib)

    tm = TrainedModel(family=family, source=source_name, architecture=architecture, seeds=seeds,
                       base_model_id=base_model_id, n_params=n_params, model=model,
                       prep_fn=prep_fn, scaler=scaler, calib_threshold=calib_threshold,
                       data_version=data_version())
    if save:
        persist_model(tm)
    return tm


def predict_proba(model, family, X):
    if family == 'decision_tree':
        return model.predict_proba(X)[:, 1]
    if family == 'logistic_regression':
        return model.predict_proba(X)[:, 1]
    if family == 'keras_mlp':
        return model.predict(X, verbose=0).ravel()
    raise ValueError(family)


def persist_model(tm: TrainedModel):
    if tm.family == 'keras_mlp':
        tm.model.save(MODELS_DIR / f'{tm.base_model_id}.keras')
    else:
        import joblib
        joblib.dump({'model': tm.model, 'scaler': tm.scaler}, MODELS_DIR / f'{tm.base_model_id}.joblib')


def evaluate(tm: TrainedModel, target_name, same_network=False):
    """Evaluate a trained model against a target pool (cross-network, natural, Rule 3b) or,
    if same_network=True, against `target_name`'s own held-out same-network split.

    Returns one unaggregated record - the harness's atomic output unit.
    """
    if same_network:
        # same_network target_name IS the source name; use the calibration-held-out slice as
        # the same-network test set (already deduplicated per Rule 3a, held out from training).
        df = load_pool('source', target_name)
        y_all = df.y.values.astype(int)
        idx = np.arange(len(df))
        _, idx_test = train_test_split(idx, test_size=CALIB_FRACTION,
                                        random_state=tm.seeds['split'], stratify=y_all)
        d_test = df.iloc[idx_test]
        yb = y_all[idx_test]
    else:
        d_test = load_pool('target', target_name)
        yb = d_test.y.values.astype(int)

    X = tm.prep_fn(d_test)
    if tm.scaler is not None:
        X = tm.scaler.transform(X)
    proba = predict_proba(tm.model, tm.family, X)

    bl = trivial_baseline(yb)
    roc = float(roc_auc_score(yb, proba)) if len(np.unique(yb)) > 1 else float('nan')
    f1_05 = f1_score(yb, (proba >= 0.5).astype(int), average='macro', zero_division=0)
    f1_calib = f1_score(yb, (proba >= tm.calib_threshold).astype(int), average='macro', zero_division=0)

    return {
        'data_version': tm.data_version,
        'family': tm.family,
        'architecture': tm.architecture,
        'n_params': tm.n_params,
        'base_model_id': tm.base_model_id,
        'seeds': tm.seeds,
        'source': tm.source,
        'target': target_name,
        'same_network': same_network,
        'macro_f1_at_0.5': round(float(f1_05), 4),
        'roc_auc': round(roc, 4),
        'source_calibrated_threshold': round(tm.calib_threshold, 4),
        'macro_f1_at_source_threshold': round(float(f1_calib), 4),
        'trivial_baseline': round(float(bl), 4),
        'target_attack_rate': round(float(yb.mean()), 4),
        'pass': bool(f1_05 > bl + 0.02 and roc > 0.55),
    }
