"""Thermal profile under a REAL inference workload, at a chosen core count.

RUNS ON THE PI. Why this exists separately from pi_acceptance.py:

`pi_acceptance.py` runs a synthetic all-core burn, which is the PI_SETUP.md §6 acceptance test and
deliberately the worst case. But **Phase 4's actual workload is single-threaded TFLite inference**
(1 thread, XNNPACK — per the 26 Sep smoke test), and PI_SETUP.md §4d already says to pin the
benchmark to a core with `taskset`. A 1-core inference load generates far less heat than a 4-core
burn, so the acceptance test can fail while the real workload stays thermally clean.

This script measures the thing Phase 4 will actually do, so the decision "do we need a fan?" is made
against the real workload rather than against a stress test.

It also distinguishes LIVE throttle bits (0x000F) from STICKY history bits (0x000F0000), because
the sticky "has occurred since boot" bit survives until reboot and would otherwise mask a clean run.
And it tracks the ARM clock, which is what actually corrupts a benchmark.

Usage on the Pi:
    ~/edi-venv/bin/python pi_thermal_profile.py --model m.tflite --cores 1 --minutes 6
    ~/edi-venv/bin/python pi_thermal_profile.py --model m.tflite --cores 4 --minutes 6
"""
import argparse
import json
import multiprocessing as mp
import os
import re
import subprocess
import time
from datetime import datetime, timezone

NOMINAL_CLOCK_HZ = 1_400_000_000   # Pi 3 B+ full speed
# `vcgencmd measure_clock arm` quantises: on a 10-minute idle-clock run it returns readings
# scattered +/-2 kHz around nominal, INCLUDING values ABOVE it (1,400,002,000 Hz observed). A
# clock reading above nominal cannot be throttling, so exact equality is not a usable test.
# A real Pi 3 B+ thermal step is 1400 -> 1200 MHz, a 14.3% drop. 99% of nominal sits ~7000x
# above the observed jitter and ~17x below the real throttle step, so it separates them cleanly.
CLOCK_TOLERANCE = 0.99
CLOCK_MIN_OK_HZ = int(NOMINAL_CLOCK_HZ * CLOCK_TOLERANCE)
SOFT_THROTTLE_C = 60.0


def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception as e:
        return f'ERR {e}'


def temp_c():
    m = re.search(r'([\d.]+)', sh('vcgencmd measure_temp'))
    return float(m.group(1)) if m else None


def clock_hz():
    m = re.search(r'=(\d+)', sh('vcgencmd measure_clock arm'))
    return int(m.group(1)) if m else None


def throttled_raw():
    m = re.search(r'(0x[0-9a-fA-F]+)', sh('vcgencmd get_throttled'))
    return m.group(1) if m else '0x0'


def split_throttle(hexstr):
    """Return (live_bits, sticky_bits). Live = now; sticky = has-occurred-since-boot."""
    v = int(hexstr, 16)
    return v & 0x0000000F, v & 0x000F0000


def infer_worker(model_path, core_id, stop_at, counter):
    """Tight TFLite inference loop, pinned to one core, 1 interpreter thread."""
    try:
        os.sched_setaffinity(0, {core_id})
    except Exception:
        pass
    import numpy as np
    from ai_edge_litert.interpreter import Interpreter

    it = Interpreter(model_path=model_path, num_threads=1)
    it.allocate_tensors()
    inp, out = it.get_input_details()[0], it.get_output_details()[0]
    shape = list(inp['shape'])
    shape[0] = 1
    it.resize_tensor_input(inp['index'], shape)
    it.allocate_tensors()
    dt = inp['dtype']
    x = (np.zeros(shape, dtype=dt) if np.issubdtype(dt, np.integer)
         else np.zeros(shape, dtype=dt))
    n = 0
    while time.monotonic() < stop_at:
        for _ in range(500):
            it.set_tensor(inp['index'], x)
            it.invoke()
            it.get_tensor(out['index'])
        n += 500
    counter.value += n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--cores', type=int, default=1)
    ap.add_argument('--minutes', type=float, default=6.0)
    ap.add_argument('--sample-every', type=float, default=15.0)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()

    print(f'THERMAL PROFILE — real TFLite inference, {a.cores} core(s), '
          f'{a.minutes:.0f} min, 1 interpreter thread each')
    print(f'model: {a.model}')
    pre_raw = throttled_raw()
    pre_live, pre_sticky = split_throttle(pre_raw)
    print(f'BEFORE: temp={temp_c()}C clock={clock_hz()} throttled={pre_raw} '
          f'(live=0x{pre_live:x} sticky=0x{pre_sticky:x})')
    if pre_sticky:
        print('  NOTE sticky bit set from an earlier run — only a REBOOT clears it. '
              'Judging this run on LIVE bits and clock.')

    stop_at = time.monotonic() + a.minutes * 60.0
    counter = mp.Value('q', 0)
    workers = [mp.Process(target=infer_worker, args=(a.model, i, stop_at, counter))
               for i in range(a.cores)]
    for w in workers:
        w.start()

    samples, t0, nxt = [], time.monotonic(), time.monotonic()
    while time.monotonic() < stop_at:
        if time.monotonic() >= nxt:
            raw = throttled_raw()
            live, sticky = split_throttle(raw)
            t, ck = temp_c(), clock_hz()
            el = round(time.monotonic() - t0, 1)
            samples.append({'elapsed_s': el, 'temp_c': t, 'clock_hz': ck,
                            'throttled_raw': raw, 'live_bits': live, 'sticky_bits': sticky})
            tag = 'LIVE-THROTTLE' if live else ('clock-low' if ck and ck < CLOCK_MIN_OK_HZ else 'ok')
            print(f'  t={el:6.1f}s temp={t}C clock={ck//1000000 if ck else "?"}MHz '
                  f'throttled={raw} {tag}', flush=True)
            nxt += a.sample_every
        time.sleep(0.5)

    for w in workers:
        w.join(timeout=30)
        if w.is_alive():
            w.terminate()

    temps = [s['temp_c'] for s in samples if s['temp_c'] is not None]
    clocks = [s['clock_hz'] for s in samples if s['clock_hz'] is not None]
    any_live = any(s['live_bits'] for s in samples)
    clock_held = all(c >= CLOCK_MIN_OK_HZ for c in clocks) if clocks else False

    verdict = {
        'cores': a.cores, 'minutes': a.minutes, 'model': a.model,
        'temp_max_c': max(temps) if temps else None,
        'temp_mean_c': round(sum(temps) / len(temps), 2) if temps else None,
        'temp_below_soft_limit': bool(temps) and max(temps) < SOFT_THROTTLE_C,
        'clock_min_hz': min(clocks) if clocks else None,
        'clock_held_at_nominal': clock_held,
        'clock_min_ok_hz': CLOCK_MIN_OK_HZ,
        'clock_tolerance': CLOCK_TOLERANCE,
        'any_live_throttle_bit': any_live,
        'sticky_bit_present_from_earlier_run': bool(pre_sticky),
        'inferences_completed': counter.value,
        'CLEAN': clock_held and not any_live,
    }
    out = {'test': 'pi_thermal_profile',
           'timestamp_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
           'before': {'raw': pre_raw, 'live': pre_live, 'sticky': pre_sticky},
           'samples': samples, 'verdict': verdict}

    print('\n' + '=' * 70)
    for k, v in verdict.items():
        print(f'  {k}: {v}')
    print('=' * 70)
    print('CLEAN' if verdict['CLEAN'] else 'NOT CLEAN — clock dropped or a live throttle bit set')

    if a.out:
        with open(a.out, 'w') as f:
            json.dump(out, f, indent=1)
        print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
