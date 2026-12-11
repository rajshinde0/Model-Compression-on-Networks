"""Phase 4 benchmark harness. RUNS ON THE PI.

Measures, for every artifact in pi_bench_manifest.json:
  - full per-flow call latency  (PRIMARY -- PI_SETUP.md section 4 rule 3)
  - invoke()-only latency       (secondary, reported separately)
  - batched throughput          (flows/sec at several batch sizes)
  - peak RSS of a process that loaded and ran the model  (VmHWM)
  - on-disk bytes

Protocol, all of it mandated by PI_SETUP.md section 4 and section 6a:
  - ONE core, pinned with sched_setaffinity; Interpreter num_threads=1. Multi-threaded
    benchmarking is out of scope: this board throttles under all-core load (measured), and the
    throttling would masquerade as a compression effect.
  - temp / get_throttled / ARM clock read BEFORE and AFTER every single artifact.
  - A run is DISCARDED if live throttle bits (0x000F) are set or the ARM clock falls below 99%
    of nominal at either end. Sticky history bits (0x000F0000) are recorded but are not a pass
    condition -- they report events from earlier boots. The 99% tolerance is not slack: vcgencmd
    quantises the clock by +/-2 kHz and can report ABOVE nominal, so exact equality fails clean
    runs, while a real thermal step on this board is a 14.3% drop.
  - Each artifact is benchmarked in a FORKED CHILD so VmHWM is that model's own high-water mark
    and not the accumulated maximum over every model measured so far.

Why median and not mean: a mean over 2000 reps on a shared-kernel board is dragged by scheduler
preemptions. The median is the number that describes the model; p95 is reported to show the tail.

Usage:
    ~/edi-venv/bin/python pi_benchmark.py --manifest pi_bench_manifest.json --core 3
    ~/edi-venv/bin/python pi_benchmark.py --limit 4          # smoke test on 4 artifacts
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
# vcgencmd measure_clock quantises +/-2 kHz around nominal and can read ABOVE it, so exact
# equality is not a usable test -- it would spuriously discard clean runs. A real thermal step on
# this board is 1400 -> 1200 MHz (14.3%); 99% separates the two by orders of magnitude.
CLOCK_TOLERANCE = 0.99
CLOCK_MIN_OK_HZ = int(NOMINAL_CLOCK_HZ * CLOCK_TOLERANCE)
SOFT_THROTTLE_C = 60.0
LIVE_MASK = 0x000F
STICKY_MASK = 0x000F0000
N_WARMUP = 200
N_REPS = 2000
BATCH_SIZES = (1, 32, 256, 1024)


def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True,
                              timeout=15).stdout.strip()
    except Exception as e:
        return 'ERR {}'.format(e)


def board_state():
    t = sh('vcgencmd measure_temp')
    m = re.search(r'([\d.]+)', t)
    thr = sh('vcgencmd get_throttled')
    mt = re.search(r'0x([0-9a-fA-F]+)', thr)
    raw = int(mt.group(1), 16) if mt else None
    clk = sh('vcgencmd measure_clock arm')
    mc = re.search(r'=(\d+)', clk)
    return {
        'temp_c': float(m.group(1)) if m else None,
        'throttled_raw': ('0x%X' % raw) if raw is not None else None,
        'throttled_live': (raw & LIVE_MASK) if raw is not None else None,
        'throttled_sticky': (raw & STICKY_MASK) if raw is not None else None,
        'arm_clock_hz': int(mc.group(1)) if mc else None,
    }


def clean(s):
    """Is the board in a state where a timing measurement is trustworthy?"""
    return (s['throttled_live'] == 0
            and s['arm_clock_hz'] is not None and s['arm_clock_hz'] >= CLOCK_MIN_OK_HZ
            and s['temp_c'] is not None and s['temp_c'] < SOFT_THROTTLE_C)


def peak_rss_kb():
    for line in open('/proc/self/status'):
        if line.startswith('VmHWM:'):
            return int(line.split()[1])
    return None


def quant_in(x, det):
    s, z = det['quantization']
    if s == 0:
        return x.astype(det['dtype'])
    info = np.iinfo(det['dtype'])
    return np.clip(np.round(x / s + z), info.min, info.max).astype(det['dtype'])


def stats(ns):
    a = sorted(ns)
    return {'median_us': st.median(a) / 1000.0,
            'mean_us': st.fmean(a) / 1000.0,
            'min_us': a[0] / 1000.0,
            'p05_us': a[int(0.05 * len(a))] / 1000.0,
            'p95_us': a[int(0.95 * len(a))] / 1000.0,
            'n': len(a)}


def bench_one(path, int8_io, core, n_reps, n_warmup):
    """Runs INSIDE the forked child. Returns a dict of measurements."""
    os.sched_setaffinity(0, {core})
    from ai_edge_litert.interpreter import Interpreter

    t0 = time.perf_counter()
    it = Interpreter(model_path=str(path), num_threads=1)
    it.allocate_tensors()
    load_s = time.perf_counter() - t0

    inp = it.get_input_details()[0]
    out = it.get_output_details()[0]
    n_feat = int(inp['shape'][-1])
    rng = np.random.default_rng(0)

    # ---------- full per-flow call, batch = 1 (PRIMARY)
    it.resize_tensor_input(inp['index'], [1, n_feat])
    it.allocate_tensors()
    inp = it.get_input_details()[0]
    out = it.get_output_details()[0]
    flows = rng.standard_normal((n_warmup + n_reps, n_feat)).astype(np.float32)

    for i in range(n_warmup):                       # warmup, discarded
        x = flows[i:i + 1]
        it.set_tensor(inp['index'], quant_in(x, inp) if int8_io else x)
        it.invoke()
        it.get_tensor(out['index'])

    per_flow = []
    for i in range(n_warmup, n_warmup + n_reps):
        x = flows[i:i + 1]
        t = time.perf_counter_ns()
        xq = quant_in(x, inp) if int8_io else x       # the client must quantize for int8-I/O
        it.set_tensor(inp['index'], xq)
        it.invoke()
        y = it.get_tensor(out['index'])
        if int8_io:
            so, zo = out['quantization']
            y = (y.astype(np.float32) - zo) * so
        per_flow.append(time.perf_counter_ns() - t)

    # ---------- invoke() only (secondary)
    x = flows[0:1]
    it.set_tensor(inp['index'], quant_in(x, inp) if int8_io else x)
    for _ in range(n_warmup):
        it.invoke()
    invoke_only = []
    for _ in range(n_reps):
        t = time.perf_counter_ns()
        it.invoke()
        invoke_only.append(time.perf_counter_ns() - t)

    # ---------- batched throughput
    thr = {}
    for b in BATCH_SIZES:
        it.resize_tensor_input(inp['index'], [b, n_feat])
        it.allocate_tensors()
        i2 = it.get_input_details()[0]
        o2 = it.get_output_details()[0]
        xb = rng.standard_normal((b, n_feat)).astype(np.float32)
        xbq = quant_in(xb, i2) if int8_io else xb
        for _ in range(5):
            it.set_tensor(i2['index'], xbq)
            it.invoke()
            it.get_tensor(o2['index'])
        reps = max(20, min(400, 200_000 // b))
        t = time.perf_counter()
        for _ in range(reps):
            it.set_tensor(i2['index'], xbq)
            it.invoke()
            it.get_tensor(o2['index'])
        el = time.perf_counter() - t
        thr[str(b)] = {'batch': b, 'reps': reps, 'elapsed_s': el,
                       'flows_per_s': (b * reps) / el,
                       'us_per_batch': (el / reps) * 1e6}

    return {
        'load_s': load_s,
        'n_features': n_feat,
        'input_dtype': str(np.dtype(inp['dtype'])),
        'output_dtype': str(np.dtype(out['dtype'])),
        'per_flow_full_call': stats(per_flow),
        'invoke_only': stats(invoke_only),
        'throughput': thr,
        'peak_rss_kb': peak_rss_kb(),
        'file_bytes': os.path.getsize(path),
    }


def run_child(path, int8_io, core, n_reps, n_warmup):
    """Fork, run bench_one in the child, hand the dict back over a pipe."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(r)
            res = bench_one(path, int8_io, core, n_reps, n_warmup)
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
    ap.add_argument('--manifest', default='pi_bench_manifest.json')
    ap.add_argument('--models-dir', default='models')
    ap.add_argument('--out', default='results_pi_benchmark_mlp.json')
    ap.add_argument('--core', type=int, default=3)
    ap.add_argument('--reps', type=int, default=N_REPS)
    ap.add_argument('--warmup', type=int, default=N_WARMUP)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    man = json.loads(Path(a.manifest).read_text())
    variants = man['variants'][:a.limit] if a.limit else man['variants']

    env = {
        'started_utc': datetime.now(timezone.utc).isoformat(),
        'host': sh('hostname'),
        'board': sh('cat /proc/device-tree/model').replace('\x00', ''),
        'kernel': sh('uname -r'),
        'arch': sh('uname -m'),
        'boot_target': sh('systemctl get-default'),
        'python': sys.version.split()[0],
        'numpy': np.__version__,
        'nproc': sh('nproc'),
        'pinned_core': a.core,
        'num_threads': 1,
        'delegate': 'XNNPACK (LiteRT default on aarch64)',
        'reps': a.reps, 'warmup': a.warmup,
        'batch_sizes': list(BATCH_SIZES),
        'clock_min_ok_hz': CLOCK_MIN_OK_HZ,
        'clock_tolerance': CLOCK_TOLERANCE,
        'protocol': 'PI_SETUP.md section 4 + 6a: single core, pinned, num_threads=1; board state '
                    'read before and after every artifact; runs with live throttle bits set or a '
                    'sub-nominal ARM clock are discarded.',
    }
    try:
        import ai_edge_litert
        env['ai_edge_litert'] = getattr(ai_edge_litert, '__version__', 'unknown')
    except Exception:
        env['ai_edge_litert'] = 'import failed'

    print('{} | {} | core {} | {} artifacts'.format(
        env['board'], env['arch'], a.core, len(variants)))
    pre = board_state()
    print('  pre-run board: {} C, throttled {} (live {}, sticky 0x{:X}), clock {}'.format(
        pre['temp_c'], pre['throttled_raw'], pre['throttled_live'],
        pre['throttled_sticky'] or 0, pre['arm_clock_hz']))
    if pre['throttled_sticky']:
        print('  NOTE sticky bits set from an earlier boot - recorded, not a pass condition (6a)')

    records = []
    discarded = 0
    t_start = time.time()
    for i, v in enumerate(variants, 1):
        path = Path(a.models_dir) / v['artifact']
        if not path.exists():
            print('  [{}/{}] MISSING {}'.format(i, len(variants), v['artifact']))
            records.append(dict(v, error='artifact missing on Pi'))
            continue
        before = board_state()
        res = run_child(path, v['int8_io'], a.core, a.reps, a.warmup)
        after = board_state()
        ok = clean(before) and clean(after) and 'error' not in res
        if not ok:
            discarded += 1
        rec = dict(v)
        rec.update({'board_before': before, 'board_after': after, 'accepted': bool(ok)})
        rec.update(res)
        records.append(rec)
        if 'error' in res:
            print('  [{}/{}] {:58} ERROR {}'.format(
                i, len(variants), v['variant_id'][:58], res['error']))
        else:
            print('  [{}/{}] {:16} {:5} {:10} | per-flow {:7.2f} us | invoke {:6.2f} us | '
                  '1024-batch {:9.0f} flows/s | RSS {:6} kB | {:.1f}C {}'.format(
                      i, len(variants), v['technique'], str(v['level']), v['architecture'],
                      res['per_flow_full_call']['median_us'], res['invoke_only']['median_us'],
                      res['throughput']['1024']['flows_per_s'], res['peak_rss_kb'],
                      after['temp_c'], 'OK' if ok else 'DISCARD'))

    post = board_state()
    out = {'environment': env,
           'manifest': dict((k, man[k]) for k in
                            ('pass', 'seeds_per_cell', 'n_variants', 'n_cells')),
           'board_pre_run': pre, 'board_post_run': post,
           'elapsed_s': time.time() - t_start,
           'n_records': len(records), 'n_discarded': discarded,
           'records': records}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print('\n{} artifacts in {:.0f} s | discarded {}'.format(
        len(records), out['elapsed_s'], discarded))
    print('  post-run board: {} C, throttled {}, clock {}'.format(
        post['temp_c'], post['throttled_raw'], post['arm_clock_hz']))
    print('wrote {}'.format(a.out))


if __name__ == '__main__':
    main()
