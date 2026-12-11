"""Task B / D1 - re-sample NF-BoT-IoT from the held 6 GB raw bag, freeze as v2.1, re-run the
50-direction matrix, and verify all four acceptance criteria before anything downstream is built
on top of this.

Spec: ../03_D1_SPEC.md. Reuses column mapping and the model/eval block from
../../Phase 0/scripts/rerun_matrix_v2.py (via ../baseline_check.py's verbatim copy of it) - does
not re-derive either.

Sequence (spec 03_D1_SPEC.md):
  0. Snapshot pre-run byte hashes of every frozen file that must stay untouched (source_* other
     than NF-BoT-IoT, and all 8 target_*), plus back up the two files this script WILL overwrite.
  1. Pass 1: stream Label only, count total rows / benign / attack (cheap).
  2. Pass 2: stream all needed columns, map to the six features (Rule 5), clean, and deduplicate
     BOTH classes against their full population incrementally per chunk (Rule 3a) - not a
     presample. An earlier version of this script systematically presampled attack rows before
     dedup and found only 9,657 distinct rows; a full-population check showed the true figure is
     33,186 - proving that was undersampling, not the real ceiling. See the note at STAGE 2 below.
  3. Save the deduplicated accumulators to disk (so the fill/cap step doesn't need a re-stream).
  4. Distinct benign count decides pass/fail (criterion 1). ABORT before touching frozen/ if it
     fails.
  5. Fill with attack rows to a 150,000 total cap (matching the other 7 source pools). Shuffle
     (random_state = sample seed, Rule 10). Do NOT balance the classes (spec S3).
  6. Write source_NF-BoT-IoT.parquet + MANIFEST.json (version bumped to v2.1, new per-dataset
     fields added to all 8 entries, not just NF-BoT-IoT).
  7. Verify criteria 2 and 3 (byte-identical untouched files) against the Stage-0 snapshot.
  8. Verify criterion 4: reload all 8 source/target pools from frozen (7 unchanged + new
     NF-BoT-IoT), re-run the exact model/eval block from baseline_check.py, and diff the 44
     non-NF-BoT-IoT-source rows against results_baseline_check.json (Task A's reference, per the
     03_D1_SPEC.md update - NOT the original results_matrix_v2.json) to 4 decimals.
  9. Write results_d1_verification.json and print the spec-mandated should-move / should-not-move
     summary.
"""
import hashlib
import itertools
import json
import shutil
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
ROOT = HERE.parents[2]                       # .../EDI
FROZEN = HERE.parents[1] / 'Phase 0' / 'frozen'
RAW = (ROOT / 'Datasets' / 'NF-BoT-IoT-v2' / 'befb58edf3428167_MOHANAD_A4706'
       / 'data' / 'NF-BoT-IoT-v2.csv')

REF_RESULTS = HERE / 'results_baseline_check.json'     # Task A output - criterion 4 target
OUT_SOURCE = FROZEN / 'source_NF-BoT-IoT.parquet'
OUT_MANIFEST = FROZEN / 'MANIFEST.json'
OUT_RESULTS = HERE / 'results_d1_verification.json'
BACKUP_SOURCE = FROZEN / 'source_NF-BoT-IoT.v2.0.bak.parquet'
BACKUP_MANIFEST = FROZEN / 'MANIFEST.v2.0.bak.json'

F6 = ['proto', 'duration', 'src_bytes', 'dst_bytes', 'src_pkts', 'dst_pkts']
NUM = F6[1:]
SEEDS = {'sample': 7, 'split': 11, 'model': (0, 1, 2)}
DATASETS = ['TON_IoT', 'Bot-IoT', 'IoT-23', 'UNSW-NB15',
            'NF-ToN-IoT', 'NF-BoT-IoT', 'NF-UNSW', 'NF-CIC2018']
NEW_VERSION = 'v2.1-2026-09-06'
TOTAL_CAP = 150_000
MIN_DISTINCT_BENIGN = 500          # criterion 1 hard floor, D3 source-adequacy threshold
TARGET_DISTINCT_BENIGN = 5_000     # criterion 1 stated target, not a hard requirement
DIFF_TOL = 0.0001
RAW_COLS = ['PROTOCOL', 'FLOW_DURATION_MILLISECONDS', 'IN_BYTES', 'OUT_BYTES',
            'IN_PKTS', 'OUT_PKTS', 'Label']
NFMAP = {6: 'tcp', 17: 'udp', 1: 'icmp'}


def clean(d):
    """Verbatim from rerun_matrix_v2.py."""
    d = d.copy()
    for c in NUM:
        d[c] = pd.to_numeric(d[c].replace('-', np.nan), errors='coerce') \
                 .replace([np.inf, -np.inf], np.nan).fillna(0.0)
    d['proto'] = d['proto'].astype(str).str.strip().str.lower()
    d['y'] = pd.to_numeric(d['y'], errors='coerce')
    return d.dropna(subset=['y']).reset_index(drop=True)


def base(y):
    return max(f1_score(y, np.ones_like(y), average='macro', zero_division=0),
               f1_score(y, np.zeros_like(y), average='macro', zero_division=0))


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def content_hash16(df):
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]


t_start = time.time()
print('=' * 104)
print('TASK B / D1 - RE-SAMPLE NF-BoT-IoT -> FREEZE v2.1 -> RE-RUN MATRIX -> VERIFY')
print('=' * 104)

if not RAW.exists():
    sys.exit(f'FATAL: raw input not found: {RAW}')

manifest_v20 = json.load(open(FROZEN / 'MANIFEST.json'))
if manifest_v20['version'] != 'v2.0-2026-08-23':
    print(f"WARNING: frozen/MANIFEST.json version is {manifest_v20['version']!r}, "
          f"expected v2.0-2026-08-23. Proceeding, but double-check nothing already moved this.")

# ---------------------------------------------------------------------------
# STAGE 0 - snapshot pre-run state + backups. Nothing below this point is
# allowed to touch a file whose hash isn't captured here first.
# ---------------------------------------------------------------------------
print('\n[stage 0] snapshotting pre-run hashes of files that must stay untouched ...')
UNTOUCHED_SOURCES = [k for k in DATASETS if k != 'NF-BoT-IoT']
pre_hashes = {}
for k in UNTOUCHED_SOURCES:
    pre_hashes[f'source_{k}'] = file_sha256(FROZEN / f'source_{k}.parquet')
for k in DATASETS:
    pre_hashes[f'target_{k}'] = file_sha256(FROZEN / f'target_{k}.parquet')
print(f'  {len(pre_hashes)} files hashed (7 sources + 8 targets)')

if not BACKUP_SOURCE.exists():
    shutil.copy2(OUT_SOURCE, BACKUP_SOURCE)
    print(f'  backed up v2.0 source_NF-BoT-IoT.parquet -> {BACKUP_SOURCE.name}')
else:
    print(f'  backup already exists ({BACKUP_SOURCE.name}), not overwriting')
if not BACKUP_MANIFEST.exists():
    shutil.copy2(OUT_MANIFEST, BACKUP_MANIFEST)
    print(f'  backed up v2.0 MANIFEST.json -> {BACKUP_MANIFEST.name}')
else:
    print(f'  backup already exists ({BACKUP_MANIFEST.name}), not overwriting')

# ---------------------------------------------------------------------------
# STAGE 1 - pass 1: count rows / benign / attack (Label column only, cheap)
# ---------------------------------------------------------------------------
print(f'\n[stage 1] pass 1/2 - counting rows in {RAW.name} ...')
t0 = time.time()
total_rows = total_benign = total_attack = 0
for chunk in pd.read_csv(RAW, usecols=['Label'], chunksize=2_000_000):
    total_rows += len(chunk)
    total_benign += int((chunk['Label'] == 0).sum())
    total_attack += int((chunk['Label'] == 1).sum())
print(f'  total_rows={total_rows:,}  benign={total_benign:,} '
      f'({100*total_benign/total_rows:.4f}%)  attack={total_attack:,}  [{time.time()-t0:.0f}s]')

# ---------------------------------------------------------------------------
# STAGE 2 - pass 2: incremental FULL-POPULATION dedup on both classes
# (Rule 3a). A first attempt used a systematic 1-in-94 attack presample
# (see d1_resample_run.log for that run) then deduped
# that - it found only 9,657 distinct attack rows. A full-population
# diagnostic (all 37.6M attack rows, no subsampling) found 33,186 distinct
# combinations - over 3x more - proving the presample-then-dedup approach
# was undersampling before dedup could see the true diversity, not
# reflecting a real 9,657-row ceiling. Benign was never subsampled (every
# benign row is kept, Rule 1-style), so its distinct count is unaffected
# and already reflects the full population.
#
# Dedup is done incrementally per chunk against a running accumulator, so
# memory stays bounded by the (small) number of distinct rows found so far
# plus one chunk, not the full 37.6M-row file.
# ---------------------------------------------------------------------------
print(f'\n[stage 2] pass 2/2 - streaming full columns, full-population incremental dedup ...')
t0 = time.time()
benign_acc = pd.DataFrame(columns=F6 + ['y'])
attack_acc = pd.DataFrame(columns=F6 + ['y'])
for chunk in pd.read_csv(RAW, usecols=RAW_COLS, chunksize=1_000_000):
    mapped_chunk = pd.DataFrame({
        'proto': chunk['PROTOCOL'].map(NFMAP).fillna('other'),
        'duration': chunk['FLOW_DURATION_MILLISECONDS'] / 1000.0,
        'src_bytes': chunk['IN_BYTES'],
        'dst_bytes': chunk['OUT_BYTES'],
        'src_pkts': chunk['IN_PKTS'],
        'dst_pkts': chunk['OUT_PKTS'],
        'y': chunk['Label'],
    })
    mapped_chunk = clean(mapped_chunk)
    b = mapped_chunk[mapped_chunk.y == 0]
    a = mapped_chunk[mapped_chunk.y == 1]
    benign_acc = pd.concat([benign_acc, b], ignore_index=True) \
                   .drop_duplicates(subset=F6 + ['y']).reset_index(drop=True)
    attack_acc = pd.concat([attack_acc, a], ignore_index=True) \
                   .drop_duplicates(subset=F6 + ['y']).reset_index(drop=True)
print(f'  full-population distinct: {len(benign_acc):,} benign, {len(attack_acc):,} attack '
      f'[{time.time()-t0:.0f}s]')

# ---------------------------------------------------------------------------
# STAGE 3 - save the deduplicated accumulators (spec S8's "save the
# intermediate" - protects the fill/cap step below from needing to
# re-stream 6 GB; dedup here is already complete, unlike the presample
# approach, so there is no separate "pre-dedup intermediate" to keep).
# ---------------------------------------------------------------------------
benign_acc.to_parquet(HERE / 'd1_intermediate_benign_dedup.parquet', index=False)
attack_acc.to_parquet(HERE / 'd1_intermediate_attack_dedup.parquet', index=False)
print(f'  saved deduped accumulators -> d1_intermediate_{{benign,attack}}_dedup.parquet')

# ---------------------------------------------------------------------------
# STAGE 4 - counts are already final distinct counts (dedup was inline).
# ---------------------------------------------------------------------------
distinct_benign = int(len(benign_acc))
distinct_attack = int(len(attack_acc))
print(f'\n[stage 4] full-population distinct rows: {distinct_benign:,} benign, '
      f'{distinct_attack:,} attack')

# ---------------------------------------------------------------------------
# CRITERION 1 - hard gate. Abort before touching frozen/ if this fails.
# ---------------------------------------------------------------------------
criterion_1_pass = distinct_benign >= MIN_DISTINCT_BENIGN
print(f'\nCRITERION 1 (distinct benign >= {MIN_DISTINCT_BENIGN}, target >= {TARGET_DISTINCT_BENIGN}): '
      f'{"PASS" if criterion_1_pass else "FAIL"}  (got {distinct_benign:,})')
if not criterion_1_pass:
    json.dump({'criterion_1_distinct_benign': distinct_benign, 'pass': False,
               'note': 'D1 FAILED criterion 1. frozen/ NOT modified. Architecture decision reopens.'},
              open(OUT_RESULTS, 'w'), indent=1)
    sys.exit(f'\nFATAL: criterion 1 failed ({distinct_benign} < {MIN_DISTINCT_BENIGN}). '
              f'frozen/ was NOT touched. See {OUT_RESULTS.name}.')
if distinct_benign < TARGET_DISTINCT_BENIGN:
    print(f'  NOTE: below the stated target of {TARGET_DISTINCT_BENIGN:,} but above the {MIN_DISTINCT_BENIGN} '
          f'floor - proceeding, flag this in the changelog.')

# ---------------------------------------------------------------------------
# STAGE 5 - fill to 150,000 cap with attack rows, no class balancing (S3).
# Shuffle with the sampling seed (Rule 10).
# ---------------------------------------------------------------------------
benign_final = benign_acc.reset_index(drop=True)
attack_pool = attack_acc.reset_index(drop=True)
fill_n = TOTAL_CAP - distinct_benign
if fill_n > len(attack_pool):
    print(f'  WARNING: need {fill_n:,} attack rows to reach cap but only {len(attack_pool):,} '
          f'distinct attack rows survived dedup. Using all of them (pool will be under {TOTAL_CAP:,}).')
    fill_n = len(attack_pool)
attack_final = attack_pool.sample(n=fill_n, random_state=SEEDS['sample']).reset_index(drop=True)

pool = pd.concat([benign_final, attack_final], ignore_index=True)
pool = pool.sample(frac=1.0, random_state=SEEDS['sample']).reset_index(drop=True)
pool = pool[F6 + ['y']]
print(f'\n[stage 5] final NF-BoT-IoT v2.1 source pool: {len(pool):,} rows '
      f'({distinct_benign:,} benign / {len(pool)-distinct_benign:,} attack, '
      f'{100*distinct_benign/len(pool):.2f}% benign)')

# ---------------------------------------------------------------------------
# STAGE 6 - write source_NF-BoT-IoT.parquet + MANIFEST.json (v2.1)
# ---------------------------------------------------------------------------
pool.to_parquet(OUT_SOURCE, index=False)
print(f'  wrote {OUT_SOURCE.name}')

new_hash = content_hash16(pool)
new_manifest = json.loads(json.dumps(manifest_v20))   # deep copy
new_manifest['version'] = NEW_VERSION
new_manifest['nf_bot_iot_note'] = (
    f'v2.1: resampled from the full {total_rows:,}-row NF-BoT-IoT-v2 raw release (previously a '
    'partial draw of ~993,777 rows that captured only 777 distinct benign). Both classes '
    f'deduplicated against their FULL population (every row in the {total_rows:,}-row file streamed '
    f'and compared, not a subsample) - benign yields {distinct_benign:,} distinct rows, attack '
    f'yields only {distinct_attack:,} distinct rows out of {total_attack:,} raw attack rows '
    f'({100*(1-distinct_attack/total_attack):.2f}% duplicate rate). That attack-side ceiling is a '
    'genuine property of this dataset, not an artifact of undersampling: a first attempt using a '
    'systematic 1-in-94 attack presample before dedup found only 9,657 distinct rows, which a '
    'full-population check then showed was undersampling, not the true ceiling. The final pool is '
    f'capped at {len(pool):,} rows ({distinct_benign:,} benign + all {len(attack_final):,} distinct '
    'attack rows available), well under the intended 150,000, because no more distinct attack rows '
    'exist in the release. Ratio NOT artificially balanced (03_D1_SPEC.md S3 / Rule 12); the '
    f'resulting pool is {100*distinct_benign/len(pool):.2f}% benign, a large shift from v2.0\'s '
    '6.07%, driven entirely by the attack-side ceiling.'
)

for k in DATASETS:
    entry = new_manifest['datasets'][k]
    if k == 'NF-BoT-IoT':
        entry['full_rows'] = int(total_rows)
        entry['full_benign_pct'] = round(100 * total_benign / total_rows, 4)
        entry['source_pool_rows'] = int(len(pool))
        entry['source_pool_benign'] = int(distinct_benign)
        entry['sampling_strategy'] = 'benign-enriched, attack-filled to cap'
        entry['distinct_benign'] = int(distinct_benign)
        entry['enrichment_applied'] = True
        entry['source_sha256_16'] = new_hash
        # target_pool_rows / target_pool_benign / target_baseline: unchanged, target untouched.
    else:
        src_df = pd.read_parquet(FROZEN / f'source_{k}.parquet')
        src_dedup = src_df.drop_duplicates(subset=F6 + ['y'])
        entry['sampling_strategy'] = ('systematic 1-in-12' if k == 'TON_IoT'
                                       else 'random sample post-dedup')
        entry['distinct_benign'] = int((src_dedup.y == 0).sum())
        entry['enrichment_applied'] = False
        entry['source_sha256_16'] = content_hash16(src_df)

json.dump(new_manifest, open(OUT_MANIFEST, 'w'), indent=1)
print(f'  wrote {OUT_MANIFEST.name} ({NEW_VERSION})')

# ---------------------------------------------------------------------------
# STAGE 7 - criteria 2 & 3: byte-identical checks against the stage-0 snapshot
# ---------------------------------------------------------------------------
print('\n[stage 7] verifying untouched files (criteria 2 & 3) ...')
post_hashes = {}
for k in UNTOUCHED_SOURCES:
    post_hashes[f'source_{k}'] = file_sha256(FROZEN / f'source_{k}.parquet')
for k in DATASETS:
    post_hashes[f'target_{k}'] = file_sha256(FROZEN / f'target_{k}.parquet')

mismatches = {name: (pre_hashes[name], post_hashes[name])
              for name in pre_hashes if pre_hashes[name] != post_hashes[name]}
# criterion 2 is specifically the NF-BoT-IoT target; criterion 3 is the other 7 sources.
c2_relevant = {n: v for n, v in mismatches.items() if n == 'target_NF-BoT-IoT'}
c3_relevant = {n: v for n, v in mismatches.items() if n.startswith('source_')}
criterion_2_pass = len(c2_relevant) == 0
criterion_3_pass = len(c3_relevant) == 0

print(f'CRITERION 2 (target_NF-BoT-IoT.parquet byte-identical to v2.0): '
      f'{"PASS" if criterion_2_pass else "FAIL"}')
print(f'CRITERION 3 (other 7 source pools byte-identical to v2.0): '
      f'{"PASS" if criterion_3_pass else "FAIL"}')
if mismatches:
    for n, (old, new) in mismatches.items():
        print(f'  MISMATCH {n}: {old[:16]} -> {new[:16]}')

# ---------------------------------------------------------------------------
# STAGE 8 - criterion 4: reload all 8 pools from frozen (post-write), re-run
# the exact model/eval block from baseline_check.py, diff the 44
# non-NF-BoT-IoT-source rows against results_baseline_check.json.
# ---------------------------------------------------------------------------
print('\n[stage 8] criterion 4 - re-running the 50-direction matrix ...')
t0 = time.time()

TR, TE = {}, {}
for k in DATASETS:
    TR[k] = pd.read_parquet(FROZEN / f'source_{k}.parquet')
    TE[k] = pd.read_parquet(FROZEN / f'target_{k}.parquet')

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
    print(f'  trained {k}')

TEt = {k: treeprep(TE[k]) for k in DATASETS}
TEn = {k: nnfeat(TE[k]) for k in DATASETS}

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
    rows.append({'source': a, 'target': b, 'rf_f1': round(rF, 4), 'rf_roc': round(rR, 4),
                 'rf_pred_pos': round(rP, 4), 'dt_f1': round(dF, 4), 'dt_roc': round(dR, 4),
                 'nn_f1': round(nF, 4), 'nn_std': round(nS, 4), 'nn_roc': round(nR, 4),
                 'nn_pred_pos': round(nP, 4), 'baseline': round(bl, 4),
                 'target_attack_rate': round(float(yb.mean()), 4), 'tree': tv, 'nn': nv,
                 'verdict': ('BOTH' if tv == 'PASS' and nv == 'PASS'
                             else ('TREE-ONLY' if tv == 'PASS'
                                   else ('NN-ONLY' if nv == 'PASS' else 'neither')))})
print(f'  matrix done  [{time.time()-t0:.0f}s]')

ref_rows = json.load(open(REF_RESULTS))
ref_by_key = {(r['source'], r['target']): r for r in ref_rows}
NUMERIC_FIELDS = ['rf_f1', 'rf_roc', 'dt_f1', 'dt_roc', 'nn_f1', 'nn_roc', 'nn_std',
                  'baseline', 'target_attack_rate', 'rf_pred_pos', 'nn_pred_pos']

moved_nfbotiot_source = []
flagged_isolation = []
for row in rows:
    key = (row['source'], row['target'])
    if row['verdict'] == 'n/a':
        continue
    if row['source'] == 'NF-BoT-IoT':
        moved_nfbotiot_source.append(row)
        continue
    ref = ref_by_key.get(key)
    if ref is None or ref['verdict'] == 'n/a':
        continue
    for field in NUMERIC_FIELDS:
        d = row[field] - ref[field]
        if abs(d) > DIFF_TOL:
            flagged_isolation.append({'source': key[0], 'target': key[1], 'field': field,
                                       'ref': ref[field], 'new': row[field], 'diff': round(d, 6)})
    if row['tree'] != ref['tree'] or row['nn'] != ref['nn'] or row['verdict'] != ref['verdict']:
        flagged_isolation.append({'source': key[0], 'target': key[1], 'field': 'label',
                                   'ref': (ref['tree'], ref['nn'], ref['verdict']),
                                   'new': (row['tree'], row['nn'], row['verdict']), 'diff': None})

criterion_4_pass = len(flagged_isolation) == 0
print(f'\nCRITERION 4 (44 non-NF-BoT-IoT-source directions reproduce {REF_RESULTS.name} to 4dp): '
      f'{"PASS" if criterion_4_pass else "FAIL"}  ({len(flagged_isolation)} flagged field(s))')
if flagged_isolation:
    for f in flagged_isolation:
        print(f"  MOVED: {f['source']:>11} -> {f['target']:<12} {f['field']:<20} "
              f"ref={f['ref']} new={f['new']}")

print(f"\n{len(moved_nfbotiot_source)} NF-BoT-IoT-as-source directions (allowed, expected to move):")
for r in sorted(moved_nfbotiot_source, key=lambda z: -max(z['rf_f1'], z['dt_f1'], z['nn_f1'])):
    print(f"  NF-BoT-IoT -> {r['target']:<12} tree {max(r['rf_f1'], r['dt_f1']):.4f}/"
          f"{max(r['rf_roc'], r['dt_roc']):.3f}  NN {r['nn_f1']:.4f}/{r['nn_roc']:.3f}  "
          f"base {r['baseline']:.4f}  verdict={r['verdict']}")

# ---------------------------------------------------------------------------
# STAGE 9 - write results + final summary
# ---------------------------------------------------------------------------
out = {
    'version': NEW_VERSION,
    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
    'raw_input': str(RAW),
    'raw_total_rows': total_rows,
    'raw_total_benign': total_benign,
    'raw_total_attack': total_attack,
    'dedup_method': 'full-population incremental (both classes streamed and deduped against every row)',
    'deduped_rows': int(distinct_benign + distinct_attack),
    'deduped_benign': distinct_benign,
    'deduped_attack': distinct_attack,
    'attack_duplicate_rate_pct': round(100 * (1 - distinct_attack / total_attack), 4),
    'final_pool_rows': int(len(pool)),
    'final_pool_benign': int(distinct_benign),
    'final_pool_benign_pct': round(100 * distinct_benign / len(pool), 4),
    'criteria': {
        '1_distinct_benign_floor': {'pass': criterion_1_pass, 'value': distinct_benign,
                                     'floor': MIN_DISTINCT_BENIGN, 'target': TARGET_DISTINCT_BENIGN},
        '2_target_untouched': {'pass': criterion_2_pass},
        '3_other_sources_untouched': {'pass': criterion_3_pass},
        '4_matrix_isolation': {'pass': criterion_4_pass, 'flagged': flagged_isolation},
    },
    'nf_bot_iot_as_source_rows': moved_nfbotiot_source,
    'full_matrix': rows,
}
json.dump(out, open(OUT_RESULTS, 'w'), indent=1)
print(f'\nwrote {OUT_RESULTS.name}')

all_pass = criterion_1_pass and criterion_2_pass and criterion_3_pass and criterion_4_pass
print('\n' + '=' * 104)
print(f'ALL FOUR CRITERIA: {"PASS" if all_pass else "AT LEAST ONE FAILED - see above"}')
print('=' * 104)
print(f'\ntotal runtime {time.time()-t_start:.0f}s')
