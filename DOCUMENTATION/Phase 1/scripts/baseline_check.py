"""Task A - baseline check.

Reuses the model/evaluation block from ../../Phase 0/scripts/rerun_matrix_v2.py (everything
after its freeze section) EXACTLY as written, against the already-frozen v2.0 parquet files.
Does not reload raw data or re-derive the feature mapping.

Why: Phase 0's numbers came from sklearn 1.8.0 / pandas 3.0.2 / numpy 2.4.4. This machine runs
newer versions. If the matrix reproduces, results_matrix_v2.json stays the reference. If it
doesn't, results_baseline_check.json becomes the new reference and Task B (D1) must be built on
top of that, not the documented numbers. See ../03_D1_SPEC.md and ../../PHASE0_TEAM_REFERENCE.md.
"""
import hashlib
import itertools
import json
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings('ignore')

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parents[1] / 'Phase 0' / 'frozen'
REF_RESULTS = HERE.parents[1] / 'Phase 0' / 'scripts' / 'results_matrix_v2.json'
OUT_RESULTS = HERE / 'results_baseline_check.json'

F6 = ['proto', 'duration', 'src_bytes', 'dst_bytes', 'src_pkts', 'dst_pkts']
NUM = F6[1:]
SEEDS = {'sample': 7, 'split': 11, 'model': (0, 1, 2)}
DATASETS = ['TON_IoT', 'Bot-IoT', 'IoT-23', 'UNSW-NB15',
            'NF-ToN-IoT', 'NF-BoT-IoT', 'NF-UNSW', 'NF-CIC2018']
DIFF_TOL = 0.0001


def base(y):
    return max(f1_score(y, np.ones_like(y), average='macro', zero_division=0),
               f1_score(y, np.zeros_like(y), average='macro', zero_division=0))


# ---------------------------------------------------------------------------
# 1. Load the frozen v2.0 parquet files directly. No raw data, no re-cleaning,
#    no re-dedup, no re-sampling: TR[k]/TE[k] in rerun_matrix_v2.py were written
#    to parquet with no further transformation, so these files already ARE
#    TR/TE (verified: columns are exactly F6 + ['y'], proto already lowercased).
# ---------------------------------------------------------------------------
print('=' * 104)
print('TASK A - BASELINE CHECK  (data version: frozen v2.0, model/eval block reused verbatim)')
print('=' * 104)

manifest = json.load(open(FROZEN / 'MANIFEST.json'))
if set(manifest['datasets']) != set(DATASETS):
    sys.exit(f'FATAL: manifest dataset keys {sorted(manifest["datasets"])} '
             f'do not match expected {sorted(DATASETS)}')

TR, TE = {}, {}
for k in DATASETS:
    TR[k] = pd.read_parquet(FROZEN / f'source_{k}.parquet')
    TE[k] = pd.read_parquet(FROZEN / f'target_{k}.parquet')

# ---------------------------------------------------------------------------
# 2. Preflight: confirm the loaded files are actually what the manifest claims
#    before spending any training time on them.
# ---------------------------------------------------------------------------
print('\npreflight: source hash + target baseline + row counts vs MANIFEST.json v2.0')
preflight_fail = False
for k in DATASETS:
    m = manifest['datasets'][k]
    h = hashlib.sha256(pd.util.hash_pandas_object(TR[k], index=False).values.tobytes()).hexdigest()[:16]
    b = round(float(base(TE[k].y.values)), 4)
    hash_ok = h == m['source_sha256_16']
    base_ok = abs(b - m['target_baseline']) < 1e-9
    rows_ok = len(TR[k]) == m['source_pool_rows'] and len(TE[k]) == m['target_pool_rows']
    status = 'OK' if (hash_ok and base_ok and rows_ok) else 'MISMATCH'
    print(f'  {k:<13} hash={"match" if hash_ok else "MISMATCH:" + h + "!=" + m["source_sha256_16"]}'
          f'  baseline={"match" if base_ok else "MISMATCH:" + str(b) + "!=" + str(m["target_baseline"])}'
          f'  rows={"ok" if rows_ok else "MISMATCH"}  [{status}]')
    if status == 'MISMATCH':
        preflight_fail = True

if preflight_fail:
    sys.exit('\nFATAL: preflight failed - loaded parquet files do not match MANIFEST.json v2.0. '
              'Stopping before training. Do not proceed to Task B until this is resolved.')
print('preflight PASSED - all 8 source hashes, target baselines and row counts match the v2.0 manifest.\n')

# ---------------------------------------------------------------------------
# 3. Model + evaluation block, reused verbatim from
#    ../../Phase 0/scripts/rerun_matrix_v2.py (everything after its freeze section).
# ---------------------------------------------------------------------------
PM = {'tcp': 0, 'udp': 1, 'icmp': 2}
PROTOS = ['tcp', 'udp', 'icmp']


def treeprep(d):
    X = d[F6].copy()
    X['proto'] = X['proto'].map(PM).fillna(3).astype(int)
    return X.values.astype(float)


def nnfeat(d):
    P = np.stack([(d['proto'].values == p).astype(float) for p in PROTOS]
                 + [(~d['proto'].isin(PROTOS)).values.astype(float)], axis=1)
    return np.hstack([P, np.log1p(np.clip(d[NUM].values.astype(float), 0, None))])


def balance(X, y, s):
    rng = np.random.default_rng(s)
    i0, i1 = np.where(y == 0)[0], np.where(y == 1)[0]
    if len(i0) == 0 or len(i1) == 0:
        return X, y
    lo, hi = (i0, i1) if len(i0) < len(i1) else (i1, i0)
    idx = np.concatenate([i0, i1, rng.choice(lo, size=len(hi) - len(lo), replace=True)])
    rng.shuffle(idx)
    return X[idx], y[idx]


INVALID = {('TON_IoT', 'NF-ToN-IoT'), ('NF-ToN-IoT', 'TON_IoT'),
           ('Bot-IoT', 'NF-BoT-IoT'), ('NF-BoT-IoT', 'Bot-IoT'),
           ('UNSW-NB15', 'NF-UNSW'), ('NF-UNSW', 'UNSW-NB15')}

t0 = time.time()
print('training per source ...')
TM = {}
for k in DATASETS:
    Xt, yt = treeprep(TR[k]), TR[k].y.values.astype(int)
    rf = [RandomForestClassifier(n_estimators=60, random_state=s, n_jobs=-1,
                                  min_samples_leaf=5, class_weight='balanced').fit(Xt, yt)
          for s in SEEDS['model']]
    dt = [DecisionTreeClassifier(max_depth=8, random_state=s, class_weight='balanced').fit(Xt, yt)
          for s in SEEDS['model']]
    Xn = nnfeat(TR[k])
    sc = StandardScaler().fit(Xn)
    nn = [MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=120, early_stopping=True,
                         n_iter_no_change=8, random_state=s).fit(*balance(sc.transform(Xn), yt, s))
          for s in SEEDS['model']]
    TM[k] = (rf, dt, sc, nn)
    print(f'  {k}')

TEt = {k: treeprep(TE[k]) for k in DATASETS}
TEn = {k: nnfeat(TE[k]) for k in DATASETS}

print('\n' + '=' * 122)
print('BASELINE CHECK MATRIX - RF / DT / NN, 3 seeds, natural targets, frozen v2.0 data')
print('=' * 122)
print(f'{"source":<12}{"target":<12}{"RF_F1":>8}{"RF_ROC":>8}{"DT_F1":>8}{"DT_ROC":>8}'
      f'{"NN_F1":>8}{"NN_ROC":>8}{"base":>8}  tree  NN')
rows = []
for a, b in itertools.permutations(DATASETS, 2):
    if (a, b) in INVALID:
        rows.append({'source': a, 'target': b, 'verdict': 'n/a'})
        continue
    rf, dt, sc, nn = TM[a]
    yb = TE[b].y.values.astype(int)
    bl = base(yb)
    Xt = TEt[b]
    Xn = sc.transform(TEn[b])

    def ev(ms, X):
        f = [f1_score(yb, m.predict(X), average='macro', zero_division=0) for m in ms]
        r = [roc_auc_score(yb, m.predict_proba(X)[:, 1]) for m in ms]
        pr = float(np.mean([m.predict(X).mean() for m in ms]))
        return float(np.mean(f)), float(np.std(f)), float(np.mean(r)), pr

    rF, rS, rR, rP = ev(rf, Xt)
    dF, dS, dR, dP = ev(dt, Xt)
    nF, nS, nR, nP = ev(nn, Xn)
    ok = lambda f, r: f > bl + 0.02 and r > 0.55
    tv = 'PASS' if (ok(rF, rR) or ok(dF, dR)) else 'fail'
    nv = 'PASS' if ok(nF, nR) else 'fail'
    print(f'{a:<12}{b:<12}{rF:>8.4f}{rR:>8.4f}{dF:>8.4f}{dR:>8.4f}{nF:>8.4f}{nR:>8.4f}{bl:>8.4f}  {tv:<5} {nv}')
    rows.append({'source': a, 'target': b, 'rf_f1': round(rF, 4), 'rf_roc': round(rR, 4),
                 'rf_pred_pos': round(rP, 4), 'dt_f1': round(dF, 4), 'dt_roc': round(dR, 4),
                 'nn_f1': round(nF, 4), 'nn_std': round(nS, 4), 'nn_roc': round(nR, 4),
                 'nn_pred_pos': round(nP, 4), 'baseline': round(bl, 4),
                 'target_attack_rate': round(float(yb.mean()), 4), 'tree': tv, 'nn': nv,
                 'verdict': ('BOTH' if tv == 'PASS' and nv == 'PASS'
                             else ('TREE-ONLY' if tv == 'PASS'
                                   else ('NN-ONLY' if nv == 'PASS' else 'neither')))})

json.dump(rows, open(OUT_RESULTS, 'w'), indent=1)

V = [r for r in rows if r['verdict'] != 'n/a']
print('\n' + Counter(r['verdict'] for r in V).__repr__())
print(f'\ntotal {time.time() - t0:.0f}s')

# ---------------------------------------------------------------------------
# 4. Diff against results_matrix_v2.json
# ---------------------------------------------------------------------------
print('\n' + '=' * 104)
print(f'DIFF vs {REF_RESULTS.name}  (flagging |diff| > {DIFF_TOL})')
print('=' * 104)

ref_rows = json.load(open(REF_RESULTS))
ref_by_key = {(r['source'], r['target']): r for r in ref_rows}
NUMERIC_FIELDS = ['rf_f1', 'rf_roc', 'dt_f1', 'dt_roc', 'nn_f1', 'nn_roc', 'nn_std',
                  'baseline', 'target_attack_rate', 'rf_pred_pos', 'nn_pred_pos']

flagged_numeric = []
flagged_labels = []
for row in rows:
    key = (row['source'], row['target'])
    ref = ref_by_key.get(key)
    if ref is None:
        print(f'  WARNING: {key} present in new run but not in reference')
        continue
    if row['verdict'] == 'n/a' or ref['verdict'] == 'n/a':
        if row['verdict'] != ref['verdict']:
            print(f'  WARNING: {key} n/a status differs: new={row["verdict"]} ref={ref["verdict"]}')
        continue
    for field in NUMERIC_FIELDS:
        d = row[field] - ref[field]
        if abs(d) > DIFF_TOL:
            flagged_numeric.append((key, field, ref[field], row[field], d))
    for field in ('tree', 'nn', 'verdict'):
        if row[field] != ref[field]:
            flagged_labels.append((key, field, ref[field], row[field]))

if flagged_numeric:
    print(f'\n{len(flagged_numeric)} numeric field(s) exceed {DIFF_TOL}:')
    for (src, tgt), field, old, new, d in flagged_numeric:
        print(f'  {src:>11} -> {tgt:<12} {field:<20} ref={old:<8} new={new:<8} diff={d:+.4f}')
else:
    print(f'\nNo numeric field differs by more than {DIFF_TOL}.')

if flagged_labels:
    print(f'\n{len(flagged_labels)} LABEL FLIP(S) (more consequential than a small float drift):')
    for (src, tgt), field, old, new in flagged_labels:
        print(f'  {src:>11} -> {tgt:<12} {field:<8} ref={old} -> new={new}')
else:
    print('\nNo tree/nn/verdict label changed for any direction.')

print('\n' + '=' * 104)
if not flagged_numeric and not flagged_labels:
    print('RESULT: baseline REPRODUCED. results_matrix_v2.json remains the reference. '
          'Proceed to Task B (D1).')
else:
    print('RESULT: baseline DID NOT reproduce exactly. Per CLAUDE.md, results_baseline_check.json '
          'is now the reference for this machine - do not build Task B on the documented numbers '
          'until this is reviewed.')
print('=' * 104)
