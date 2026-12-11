"""Pi acceptance test — clears the two outstanding checks from PI_SETUP.md §6.

RUNS ON THE PI. Standard library only (plus an OPTIONAL .tflite check if a model is present).
No sudo needed: get_throttled, measure_temp, systemctl get-default and free all work unprivileged.

What it does:
  - re-verifies the environment logged on 26 Sep (board, OS, kernel, arch, Python, boot target, RAM)
  - records vcgencmd get_throttled and measure_temp BEFORE load
  - runs a 10-minute all-core CPU stress loop, sampling temp + throttled every 15 s
  - records get_throttled and measure_temp AFTER load
  - optionally loads a .tflite and runs one inference, if a path is given
  - writes results_pi_acceptance.json

PASS CONDITIONS (PI_SETUP.md §6 points 5 and 6):
  5. get_throttled == 0x0 at every sample, including after sustained load
  6. measure_temp stays below the throttle point for the whole run
     (Pi 3 B+ soft-throttles near 60 C per PI_SETUP.md §4b — the script uses 60 C as the bar
      and also reports the 80 C hard limit)

Usage on the Pi:
    ~/edi-venv/bin/python pi_acceptance.py
    ~/edi-venv/bin/python pi_acceptance.py --minutes 10 --tflite ~/some_model.tflite
    ~/edi-venv/bin/python pi_acceptance.py --heatsink yes
"""
import argparse
import json
import multiprocessing as mp
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

SOFT_THROTTLE_C = 60.0   # Pi 3 B+ soft throttle, PI_SETUP.md §4b
HARD_LIMIT_C = 80.0


def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True,
                              timeout=15).stdout.strip()
    except Exception as e:
        return f'ERROR: {e}'


def read_temp_c():
    out = sh('vcgencmd measure_temp')          # e.g. "temp=43.5'C"
    m = re.search(r'([\d.]+)', out)
    return float(m.group(1)) if m else None


def read_throttled():
    out = sh('vcgencmd get_throttled')         # e.g. "throttled=0x0"
    m = re.search(r'(0x[0-9a-fA-F]+)', out)
    return m.group(1) if m else out


THROTTLE_BITS = {
    0x1: 'under-voltage NOW', 0x2: 'ARM frequency capped NOW', 0x4: 'currently throttled',
    0x8: 'soft temperature limit active NOW',
    0x10000: 'under-voltage HAS OCCURRED since boot',
    0x20000: 'ARM frequency capping has occurred since boot',
    0x40000: 'throttling HAS OCCURRED since boot',
    0x80000: 'soft temperature limit has occurred since boot',
}


def decode_throttled(hexstr):
    try:
        v = int(hexstr, 16)
    except Exception:
        return ['unparseable: ' + str(hexstr)]
    return [msg for bit, msg in THROTTLE_BITS.items() if v & bit] or ['clean (0x0)']


def environment():
    free = sh('free -m')
    mem_total = mem_avail = None
    for line in free.splitlines():
        if line.lower().startswith('mem:'):
            parts = line.split()
            mem_total, mem_avail = int(parts[1]), int(parts[-1])
    return {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'board_model': sh('cat /proc/device-tree/model').replace('\x00', ''),
        'os_pretty_name': sh('. /etc/os-release && echo $PRETTY_NAME'),
        'kernel': sh('uname -r'),
        'architecture': platform.machine(),
        'python': sys.version.split()[0],
        'boot_target': sh('systemctl get-default'),
        'cpu_count': mp.cpu_count(),
        'mem_total_mib': mem_total,
        'mem_available_mib': mem_avail,
        'governor': sh('cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor'),
        'arm_clock_hz': sh('vcgencmd measure_clock arm'),
        'core_voltage': sh('vcgencmd measure_volts core'),
    }


def _burn(stop_at):
    """Busy-loop integer+float work until stop_at (monotonic seconds)."""
    x = 1.0001
    while time.monotonic() < stop_at:
        for _ in range(200000):
            x = (x * 1.000001 + 0.5) % 1000.0


def stress(minutes, sample_every):
    duration = minutes * 60.0
    stop_at = time.monotonic() + duration
    workers = [mp.Process(target=_burn, args=(stop_at,)) for _ in range(mp.cpu_count())]
    for w in workers:
        w.start()

    samples = []
    t0 = time.monotonic()
    nxt = t0
    while time.monotonic() < stop_at:
        if time.monotonic() >= nxt:
            t = read_temp_c()
            th = read_throttled()
            el = round(time.monotonic() - t0, 1)
            samples.append({'elapsed_s': el, 'temp_c': t, 'throttled': th,
                            'arm_clock_hz': sh('vcgencmd measure_clock arm')})
            flag = '' if th == '0x0' else '   <-- THROTTLE FLAG SET'
            print(f'  t={el:6.1f}s  temp={t}C  throttled={th}{flag}', flush=True)
            nxt += sample_every
        time.sleep(0.5)

    for w in workers:
        w.join(timeout=30)
        if w.is_alive():
            w.terminate()
    return samples


def tflite_check(path):
    try:
        import numpy as np
        try:
            from ai_edge_litert.interpreter import Interpreter
            runtime = 'ai_edge_litert'
        except ImportError:
            from tflite_runtime.interpreter import Interpreter
            runtime = 'tflite_runtime'
        it = Interpreter(model_path=path)
        it.allocate_tensors()
        inp, out = it.get_input_details()[0], it.get_output_details()[0]
        shape = list(inp['shape'])
        shape[0] = 1
        it.resize_tensor_input(inp['index'], shape)
        it.allocate_tensors()
        dt = inp['dtype']
        x = (np.zeros(shape, dtype=dt) if np.issubdtype(dt, np.integer)
             else np.random.default_rng(0).standard_normal(shape).astype(dt))
        it.set_tensor(inp['index'], x)
        t0 = time.perf_counter()
        it.invoke()
        dur_ms = (time.perf_counter() - t0) * 1000
        y = it.get_tensor(out['index'])
        return {'ok': True, 'runtime': runtime, 'model_path': path,
                'input_dtype': str(np.dtype(dt)), 'output_dtype': str(np.dtype(out['dtype'])),
                'input_shape': shape, 'output': y.ravel()[:5].tolist(),
                'single_invoke_ms': round(dur_ms, 4)}
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {e}', 'model_path': path}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=10.0, help='stress duration (spec: 10)')
    ap.add_argument('--sample-every', type=float, default=15.0)
    ap.add_argument('--tflite', default=None, help='optional .tflite to load and invoke once')
    ap.add_argument('--heatsink', default='unknown', choices=['yes', 'no', 'unknown'],
                    help='is a heatsink physically fitted? (software cannot detect this)')
    ap.add_argument('--out', default='results_pi_acceptance.json')
    a = ap.parse_args()

    print('=' * 78)
    print('PI ACCEPTANCE TEST — PI_SETUP.md §6, outstanding checks 5 and 6')
    print('=' * 78)

    env = environment()
    for k, v in env.items():
        print(f'  {k}: {v}')

    runtime_import = {}
    try:
        import ai_edge_litert
        runtime_import = {'ai_edge_litert': getattr(ai_edge_litert, '__version__', 'present')}
    except Exception as e:
        runtime_import = {'ai_edge_litert': f'NOT IMPORTABLE: {type(e).__name__}'}
    print(f'  inference runtime: {runtime_import}')

    before = {'temp_c': read_temp_c(), 'throttled': read_throttled()}
    print(f'\nBEFORE load: temp={before["temp_c"]}C  throttled={before["throttled"]} '
          f'{decode_throttled(before["throttled"])}')

    print(f'\nstressing all {env["cpu_count"]} cores for {a.minutes:.0f} min, '
          f'sampling every {a.sample_every:.0f}s ...')
    samples = stress(a.minutes, a.sample_every)

    after = {'temp_c': read_temp_c(), 'throttled': read_throttled()}
    print(f'\nAFTER load:  temp={after["temp_c"]}C  throttled={after["throttled"]} '
          f'{decode_throttled(after["throttled"])}')

    temps = [s['temp_c'] for s in samples if s['temp_c'] is not None]
    all_th = [before['throttled']] + [s['throttled'] for s in samples] + [after['throttled']]
    bad = [t for t in all_th if t != '0x0']

    check5 = {'pass': not bad, 'all_throttled_values_seen': sorted(set(all_th)),
              'non_clean_count': len(bad),
              'decoded_worst': decode_throttled(sorted(set(bad))[-1]) if bad else ['clean (0x0)']}
    check6 = {'pass': bool(temps) and max(temps) < SOFT_THROTTLE_C,
              'temp_max_c': max(temps) if temps else None,
              'temp_min_c': min(temps) if temps else None,
              'temp_mean_c': round(sum(temps) / len(temps), 2) if temps else None,
              'soft_throttle_bar_c': SOFT_THROTTLE_C, 'hard_limit_c': HARD_LIMIT_C,
              'heatsink_fitted': a.heatsink}

    model = tflite_check(a.tflite) if a.tflite else {'skipped': 'no --tflite given'}

    out = {'test': 'pi_acceptance', 'spec': 'PI_SETUP.md §6 checks 5 and 6',
           'environment': env, 'inference_runtime': runtime_import,
           'stress_minutes': a.minutes, 'sample_every_s': a.sample_every,
           'before': before, 'after': after, 'samples': samples,
           'check5_throttled_clean_under_load': check5,
           'check6_thermal_under_load': check6,
           'tflite_check': model}
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=1)

    print('\n' + '=' * 78)
    print(f'CHECK 5 — get_throttled == 0x0 throughout : '
          f'{"PASS" if check5["pass"] else "FAIL"}  (saw {check5["all_throttled_values_seen"]})')
    print(f'CHECK 6 — temp below {SOFT_THROTTLE_C}C under load  : '
          f'{"PASS" if check6["pass"] else "FAIL"}  '
          f'(max {check6["temp_max_c"]}C, mean {check6["temp_mean_c"]}C, '
          f'heatsink={a.heatsink})')
    if a.tflite:
        print(f'tflite load+invoke                        : '
              f'{"OK" if model.get("ok") else "FAILED — " + str(model.get("error"))}')
    print('=' * 78)
    print(f'wrote {a.out}  — copy this back to the project and it goes into Phase 4/scripts/')
    if not check5['pass']:
        print('\n*** CHECK 5 FAILED. Likely an inadequate power supply (PI_SETUP.md §4a calls this')
        print('    "the most common cause of bad Pi benchmarks"). Do NOT benchmark until clean.')
    if not check6['pass']:
        print('\n*** CHECK 6 FAILED. Fit/improve cooling before benchmarking — untracked throttling')
        print('    produces exactly the downward drift Phase 4 would blame on compression.')


if __name__ == '__main__':
    main()
