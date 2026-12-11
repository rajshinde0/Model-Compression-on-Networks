"""Phase 4 pass 2 benchmark: DecisionTree + LogisticRegression on the Pi. RUNS ON THE PI.

Pass 1 covered the TFLite/MLP half of the zoo on the as-built minimal environment. Pass 2 covers
the sklearn half, and needs scikit-learn installed -- a deliberate, recorded relaxation of
`PI_SETUP.md` section 4 rule 5 ("only the inference runtime goes on the Pi"), because these
variants are joblib pickles and cannot be run any other way. Pass 1 ran FIRST so its numbers can
never be affected by that change.

Pass 2 matters more than its size suggests: after the Phase 3 correction, **DecisionTree carries
the only surviving hypothesis-confirming cells**, and `ccp_alpha` is the one compression technique
in the study that actually shrinks an artifact.

Three things pass 2 does that pass 1 could not:

1. **REAL flow data, not synthetic.** A dense matmul does identical work on any input, so random
   normals were fine for the MLP. **Tree traversal depth depends on the data**, so DecisionTree
   timing on synthetic input would be meaningless. Inputs come from `export_pass2_inputs.py`,
   preprocessed on the PC with the harness.

2. **SAME-network vs CROSS-network input, timed separately.** This asks something new: does
   unfamiliar traffic cost more TIME, not just accuracy? If cross-network flows traverse deeper,
   cross-network deployment carries a latency penalty nobody here has measured.

3. **A clean per-model memory figure.** Pass 1's peak RSS was confounded -- each child inherited a
   parent whose footprint grew as it accumulated records, so RSS drifted with run order. Here RSS
   is sampled in a FRESH forked child immediately before and after loading the model, so the delta
   is attributable to the model itself.

Protocol is otherwise pass 1's, unchanged: one core pinned with sched_setaffinity, board state read
before and after every artifact, and a run discarded if live throttle bits are set or the ARM clock
falls below 99% of nominal. The 99% tolerance is not slack -- vcgencmd quantises the clock and can
report ABOVE nominal (1,400,146,000 Hz observed on a cold boot), while a real thermal step on this
board is a 14.3% drop.

Usage:
    ~/edi-venv/bin/python pi_benchmark_sklearn.py --core 3
    ~/edi-venv/bin/python pi_benchmark_sklearn.py --limit 4 --reps 200   # smoke test
"""
import argparse
import json
import os
import re
import statistics as st
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

NOMINAL_CLOCK_HZ = 1_400_000_000
CLOCK_TOLERANCE = 0.99
CLOCK_MIN_OK_HZ = int(NOMINAL_CLOCK_HZ * CLOCK_TOLERANCE)
SOFT_THROTTLE_C = 60.0
LIVE_MASK = 0x000F
STICKY_MASK = 0x000F0000
N_WARMUP = 100
N_REPS = 1000
BATCH_SIZES = (1, 32, 256, 1024)


def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True,
                              timeout=15).stdout.strip()
    except Exception as e:
        return 'ERR {}'.format(e)


def board_state():
    m = re.search(r'([\d.]+)', sh('vcgencmd measure_temp'))
    mt = re.search(r'0x([0-9a-fA-F]+)', sh('vcgencmd get_throttled'))
    raw = int(mt.group(1), 16) if mt else None
    mc = re.search(r'=(\d+)', sh('vcgencmd measure_clock arm'))
    return {
        'temp_c': float(m.group(1)) if m else None,
        'throttled_raw': ('0x%X' % raw) if raw is not None else None,
        'throttled_live': (raw & LIVE_MASK) if raw is not None else None,
        'throttled_sticky': (raw & STICKY_MASK) if raw is not None else None,
        'arm_clock_hz': int(mc.group(1)) if mc else None,
    }


def clean(s):
    return (s['throttled_live'] == 0
            and s['arm_clock_hz'] is not None and s['arm_clock_hz'] >= CLOCK_MIN_OK_HZ
            and s['temp_c'] is not None and s['temp_c'] < SOFT_THROTTLE_C)


def rss_kb():
    for line in open('/proc/self/status'):
        if line.startswith('VmRSS:'):
            return int(line.split()[1])
    return None


def peak_rss_kb():
    for line in open('/proc/self/status'):
        if line.startswith('VmHWM:'):
            return int(line.split()[1])
    return None


def stats(ns):
    a = sorted(ns)
    return {'median_us': st.median(a) / 1000.0,
            'mean_us': st.fmean(a) / 1000.0,
            'min_us': a[0] / 1000.0,
            'p05_us': a[int(0.05 * len(a))] / 1000.0,
            'p95_us': a[int(0.95 * len(a))] / 1000.0,
            'n': len(a)}


def bench_one(path, X_same, X_cross, core, n_reps, n_warmup, reverse=False):
    """Runs INSIDE a freshly forked child, so the RSS delta is this model's own."""
    os.sched_setaffinity(0, {core})
    import joblib

    # Unpickling a sklearn estimator triggers sklearn's lazy imports INSIDE this child, so a naive
    # before/after around the first joblib.load() measures ~18 MB of import machinery rather than
    # the model. Warm those imports with a throwaway load first, then measure. Both figures are
    # reported: the import baseline is itself the interesting number, because it is the sklearn
    # analogue of pass 1's finding that the runtime dwarfs the model.
    rss_bare = rss_kb()
    _warm = joblib.load(path)
    del _warm
    rss_after_imports = rss_kb()

    rss_before = rss_kb()
    t0 = time.perf_counter()
    blob = joblib.load(path)
    load_s = time.perf_counter() - t0
    rss_after_load = rss_kb()

    model = blob['model']
    scaler = blob.get('scaler')

    node_count = None
    depth = None
    tree = getattr(model, 'tree_', None)
    if tree is not None:
        node_count = int(tree.node_count)
        depth = int(model.get_depth())

    def prep(X):
        """The scaler is part of the deployed per-flow path for LR, so it is timed, not pre-applied."""
        return scaler.transform(X) if scaler is not None else X

    out = {'load_s': load_s, 'node_count': node_count, 'tree_depth': depth,
           'rss_bare_kb': rss_bare,
           'rss_after_sklearn_imports_kb': rss_after_imports,
           'rss_sklearn_import_cost_kb': (rss_after_imports - rss_bare)
           if (rss_bare is not None and rss_after_imports is not None) else None,
           'rss_before_load_kb': rss_before, 'rss_after_load_kb': rss_after_load,
           'rss_delta_model_kb': (rss_after_load - rss_before)
           if (rss_before is not None and rss_after_load is not None) else None,
           'rss_note': 'rss_delta_model_kb is measured AFTER a warm throwaway load, so it excludes '
                       'sklearn lazy-import cost; rss_sklearn_import_cost_kb reports that '
                       'separately. load_s is likewise the warm load, not a cold one.',
           'has_scaler': scaler is not None,
           'per_input_set': {}}

    order = (('cross', X_cross), ('same', X_same)) if reverse else             (('same', X_same), ('cross', X_cross))
    out['measurement_order'] = [k for k, _ in order]
    for kind, X in order:
        if X is None:
            continue
        n = X.shape[0]
        # ---------- full per-flow call, one row at a time (PRIMARY)
        for i in range(n_warmup):
            r = X[i % n:i % n + 1]
            model.predict_proba(prep(r))
        per_flow = []
        for i in range(n_reps):
            r = X[i % n:i % n + 1]
            t = time.perf_counter_ns()
            model.predict_proba(prep(r))
            per_flow.append(time.perf_counter_ns() - t)

        # ---------- batched throughput
        thr = {}
        for b in BATCH_SIZES:
            Xb = X[:b] if b <= n else np.repeat(X, (b // n) + 1, axis=0)[:b]
            Xbp = prep(Xb)
            for _ in range(3):
                model.predict_proba(Xbp)
            reps = max(10, min(200, 100_000 // b))
            t = time.perf_counter()
            for _ in range(reps):
                model.predict_proba(Xbp)
            el = time.perf_counter() - t
            thr[str(b)] = {'batch': b, 'reps': reps, 'elapsed_s': el,
                           'flows_per_s': (b * reps) / el,
                           'us_per_batch': (el / reps) * 1e6}

        out['per_input_set'][kind] = {
            'n_rows_available': n,
            'per_flow_full_call': stats(per_flow),
            'throughput': thr,
        }

    out['peak_rss_kb'] = peak_rss_kb()
    out['file_bytes'] = os.path.getsize(path)
    return out


def run_child(path, X_same, X_cross, core, n_reps, n_warmup, reverse=False):
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(r)
            res = bench_one(path, X_same, X_cross, core, n_reps, n_warmup, reverse)
            with os.fdopen(w, 'w') as f:
                json.dump(res, f)
            os._exit(0)
        except Exception as e:
            try:
                with os.fdopen(w, 'w') as f:
                    json.dump({'error': '{}: {}'.format(type(e).__name__, e)}, f)
            except Exception:
                pass
            os._exit(1)
    os.close(w)
    with os.fdopen(r) as f:
        raw = f.read()
    _, status = os.waitpid(pid, 0)
    if not raw:
        return {'error': 'child died, status {}'.format(status)}
    return json.loads(raw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', default='pi_bench_manifest_sklearn.json')
    ap.add_argument('--inputs-manifest', default='pass2_inputs_manifest.json')
    ap.add_argument('--models-dir', default='models_sklearn')
    ap.add_argument('--inputs-dir', default='pass2_inputs')
    ap.add_argument('--out', default='results_pi_benchmark_sklearn.json')
    ap.add_argument('--core', type=int, default=3)
    ap.add_argument('--reps', type=int, default=N_REPS)
    ap.add_argument('--warmup', type=int, default=N_WARMUP)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--reverse-order', action='store_true',
                    help='measure cross BEFORE same, to test whether the same/cross difference is '
                         'an artifact of measurement order rather than of the data')
    a = ap.parse_args()

    man = json.loads(Path(a.manifest).read_text())
    variants = man['variants'][:a.limit] if a.limit else man['variants']
    inmanifest = json.loads(Path(a.inputs_manifest).read_text())

    # (family, source, kind) -> loaded array
    arrays = {}
    for i in inmanifest['inputs']:
        p = Path(a.inputs_dir) / i['file']
        if p.exists():
            arrays[(i['family'], i['source'], i['kind'])] = np.load(p)

    env = {
        'started_utc': datetime.now(timezone.utc).isoformat(),
        'pass': 2,
        'host': sh('hostname'),
        'board': sh('cat /proc/device-tree/model').replace('\x00', ''),
        'kernel': sh('uname -r'), 'arch': sh('uname -m'),
        'boot_target': sh('systemctl get-default'),
        'python': sys.version.split()[0], 'numpy': np.__version__,
        'pinned_core': a.core, 'reps': a.reps, 'warmup': a.warmup,
        'batch_sizes': list(BATCH_SIZES),
        'clock_min_ok_hz': CLOCK_MIN_OK_HZ, 'clock_tolerance': CLOCK_TOLERANCE,
        'reverse_order': a.reverse_order,
        'input_data': 'REAL prepared flow rows from the frozen pools '
                      '(export_pass2_inputs.py) -- tree traversal depth is data-dependent, so '
                      'synthetic input would measure nothing. Same-network and cross-network '
                      'input sets are timed separately.',
        'env_note': 'scikit-learn installed on the Pi for this pass -- a recorded relaxation of '
                    'PI_SETUP.md section 4 rule 5. Pass 1 (MLP) was measured BEFORE this change.',
    }
    for mod in ('sklearn', 'joblib', 'scipy'):
        try:
            env[mod] = __import__(mod).__version__
        except Exception:
            env[mod] = 'not importable'

    print('{} | {} | core {} | {} artifacts | sklearn {}'.format(
        env['board'], env['arch'], a.core, len(variants), env['sklearn']))
    pre = board_state()
    print('  pre-run: {} C, throttled {} (live {}, sticky 0x{:X}), clock {}'.format(
        pre['temp_c'], pre['throttled_raw'], pre['throttled_live'],
        pre['throttled_sticky'] or 0, pre['arm_clock_hz']))

    records = []
    discarded = 0
    t_start = time.time()
    for i, v in enumerate(variants, 1):
        path = Path(a.models_dir) / v['artifact']
        if not path.exists():
            print('  [{}/{}] MISSING {}'.format(i, len(variants), v['artifact']))
            records.append(dict(v, error='artifact missing on Pi'))
            continue
        Xs = arrays.get((v['family'], v['source'], 'same'))
        Xc = arrays.get((v['family'], v['source'], 'cross'))
        before = board_state()
        res = run_child(path, Xs, Xc, a.core, a.reps, a.warmup, a.reverse_order)
        after = board_state()
        ok = clean(before) and clean(after) and 'error' not in res
        if not ok:
            discarded += 1
        rec = dict(v)
        rec.update({'board_before': before, 'board_after': after, 'accepted': bool(ok)})
        rec.update(res)
        records.append(rec)
        if 'error' in res:
            print('  [{}/{}] {:54} ERROR {}'.format(
                i, len(variants), v['variant_id'][:54], res['error']))
        else:
            ps = res['per_input_set']
            s_us = ps.get('same', {}).get('per_flow_full_call', {}).get('median_us')
            c_us = ps.get('cross', {}).get('per_flow_full_call', {}).get('median_us')
            print('  [{}/{}] {:19} {:6} {:4} | same {:7} us | cross {:7} us | '
                  'nodes {:>6} | RSS+{:>5} kB | {:.1f}C {}'.format(
                      i, len(variants), v['family'], v['technique'], str(v['level']),
                      '{:.2f}'.format(s_us) if s_us else '  n/a',
                      '{:.2f}'.format(c_us) if c_us else '  n/a',
                      res.get('node_count') if res.get('node_count') else '-',
                      res.get('rss_delta_model_kb'),
                      after['temp_c'], 'OK' if ok else 'DISCARD'))

    post = board_state()
    out = {'environment': env, 'inputs': inmanifest['inputs'],
           'board_pre_run': pre, 'board_post_run': post,
           'elapsed_s': time.time() - t_start,
           'n_records': len(records), 'n_discarded': discarded, 'records': records}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print('\n{} artifacts in {:.0f} s | discarded {}'.format(
        len(records), out['elapsed_s'], discarded))
    print('  post-run: {} C, throttled {}, clock {}'.format(
        post['temp_c'], post['throttled_raw'], post['arm_clock_hz']))
    print('wrote {}'.format(a.out))


if __name__ == '__main__':
    main()
