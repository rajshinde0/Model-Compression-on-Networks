# 01 — Raspberry Pi: as-built record

**Set up:** 26 September 2026 · **Merged into DOCUMENTATION:** 4 November 2026
**Set up from:** HP i7 laptop (Windows, PowerShell) — the main AIO PC was in repair
**Source:** session log kept on the laptop during setup, merged here verbatim-in-substance.

**This document is the as-built record. `../PI_SETUP.md` is the planning/protocol document.**
Where the two disagree on *what the machine is*, this file wins; where they disagree on *how to
measure*, `PI_SETUP.md` §4 still governs. §3 below lists every divergence.

---

## 1. Hardware

| Item | Value |
|---|---|
| Board | Raspberry Pi **3 Model B+** — quad-core ARM Cortex-A53 @ 1.4 GHz |
| RAM | 1 GB (905 MiB visible to Linux) |
| microSD | ~30 GB |
| Hostname | **`edi-pi`** |
| Access | headless, **SSH key login**: `ssh rajshinde@edi-pi.local` |
| Network at setup (26 Sep) | phone hotspot |
| **Network now (4 Nov)** | **home Wi-Fi `Shinde901`** — same subnet as the AIO (`192.168.0.146`). **Key login verified working directly from the AIO**, so Phase 4 needs no laptop intermediary: `scp` straight from `G:\` to the Pi. |
| **Address — DO NOT hard-code** | **The IP is DHCP and has already moved: `192.168.0.163` (4 Nov) → `192.168.0.164` (5 Nov reboot).** Always use **`rajshinde@edi-pi.local`** (mDNS), which resolved correctly across the change. Scripts that hard-coded the IP had to be fixed; don't reintroduce one. |

**Operational notes:**
- `sudo` requires the user password — **non-interactive sudo fails.** Use `ssh -t` for any command
  that needs sudo.
- PowerShell: avoid nested double quotes inside `ssh "..."` — they get mangled.

## 2. Environment, verified 26 Sep 2026

| Item | Value |
|---|---|
| OS | Raspberry Pi OS 64-bit — **Debian 13 (trixie)** |
| Image flashed | **desktop edition, not Lite** (`rpd-*` packages present) |
| Kernel | 6.18.50+rpt-rpi-v8 (built 2026-09-11) |
| Architecture | **aarch64** — required; LiteRT ships no 32-bit ARM wheels |
| Python (system) | **3.13.5** |
| RAM visible | 905 MiB |
| Swap | 904 MiB |
| Idle temperature | 43.5 °C |
| `vcgencmd get_throttled` | **`0x0`** — no under-voltage, no throttling *(at idle; see §4)* |
| Packages | `apt full-upgrade` completed 26 Sep 2026 |
| Boot target | **`graphical.target` → `multi-user.target`** (desktop disabled) |

### Inference runtime (on the Pi)

- venv at `~/edi-venv` (Python 3.13.5) — run via `~/edi-venv/bin/python`
- **`ai-edge-litert` 2.2.0**, numpy 2.5.3, flatbuffers 25.12.19, ml_dtypes 0.6.0, protobuf 7.36.2
- **LiteRT applies the XNNPACK delegate by default** — logs
  `"Created TensorFlow Lite XNNPACK delegate for CPU"`. **Record this with every benchmark.**

### Conversion environment (laptop — second working machine)

- HP i7 laptop, Windows. Default `python` is 3.14 (**no TF wheel**) — **always create venvs with
  `py -3.12`**.
- `C:\Users\User\EDI_PI\smoke_test\.venv`: Python 3.12.10, **tensorflow 2.21.0**, tf-keras 2.21.0,
  keras 3.15.1, numpy 2.5.3, pip 26.2.1
- **Same TF version as the AIO PC (2.21.0)**, so models converted on either machine should match.
  Cross-check: `Phase 1/06_ENVIRONMENT_PROVENANCE.md`.

### Memory: desktop on vs. off (idle, post-upgrade)

| Boot target | Used | Available |
|---|---|---|
| `graphical.target` (desktop) | 403 MiB | 501 MiB |
| **`multi-user.target` (text only)** | **170 MiB** | **734 MiB** |

Disabling the desktop freed **~233 MiB**. Phase 4 budget for model + runtime + harness is
**~730 MiB**. Keep the desktop off for all benchmarks. To restore:
`sudo systemctl set-default graphical.target && sudo reboot`.

---

## 3. Divergences from `PI_SETUP.md` — every one, with the verdict

`PI_SETUP.md` was written 23 Aug, before the board was imaged. Five of its software assumptions are
now superseded. **None of them breaks anything** — but the acceptance checklist in its §6 cannot be
ticked as literally written, and §5's install instructions would mislead anyone repeating the setup.

| `PI_SETUP.md` said | As built | Verdict |
|---|---|---|
| OS: Raspberry Pi OS **Lite**, 64-bit, **Bookworm** | **trixie (Debian 13)**, **desktop** edition | **Superseded.** Equivalent outcome reached differently — the desktop was disabled via `multi-user.target`, yielding 734 MiB available against the doc's own "~750 MB usable" budget. |
| "Bookworm specifically — glibc 2.36 and **Python 3.11**. Both matter" | **Python 3.13.5** | **Superseded.** The glibc/Python reasoning existed only to make `tflite-runtime` installable — see next row. |
| Runtime: **`tflite-runtime` 2.14.0** | **`ai-edge-litert` 2.2.0** | **Superseded, and the doc predicted it.** §5 trap 2 said: *"If you end up on a newer OS with Python 3.12+, no wheel exists — use `ai-edge-litert` instead."* That is exactly what happened and the fallback worked. |
| "**Lite** — on 1 GB this is not optional" | Desktop flashed, then disabled | **Resolved, not violated.** Outcome verified by measurement (233 MiB freed), not assumed. |
| int8 size for MLP(128,64,32): **11.4 KB** (§3 table) | **16,400 bytes = 16.0 KB** measured | **The documented figure is wrong as an on-disk size** — see §5. |

**Nothing in `PI_SETUP.md` §4 (measurement hygiene) is superseded.** Power supply, throttling,
thermal and quiet-box rules all still bind, and §4 is the part that protects Phase 4's numbers.

---

## 4. Acceptance test — status against `PI_SETUP.md` §6

| # | Check | Status |
|---|---|---|
| 1 | `cat /proc/device-tree/model` recorded | ✅ Pi 3 Model B+ |
| 2 | ~~Bookworm 64-bit Lite; Python 3.11~~ → **64-bit OS; aarch64; desktop disabled** | ✅ **as amended** — trixie 64-bit, aarch64, `multi-user.target` |
| 3 | ~~`tflite-runtime` imports~~ → **inference runtime imports** | ✅ **as amended** — `ai-edge-litert` 2.2.0 import-verified |
| 4 | A throwaway `.tflite` converted on the laptop runs on the Pi and returns predictions | ✅ **passed** — see §5 |
| 5 | `get_throttled` = `0x0` **after a 10-minute CPU stress loop** | ❌ **RUN 4 Nov — FAIL.** `0x80008` from t=30 s. Thermal bits only (`0x8` + `0x80000`); **no undervoltage bit at any point.** |
| 6 | **Heatsink fitted**; `measure_temp` stays below throttle point under that load | ❌ **RUN 4 Nov — FAIL.** Max **65.5 °C**, mean 62.76 °C, plateau ~65 °C. Bar is 60 °C. |

**4 of 6 pass. Checks 5 and 6 have now been RUN and both FAIL — purely thermally.**
Full data: `scripts/results_pi_acceptance.json` (40 samples / 10 min), script `scripts/pi_acceptance.py`.

- **The power supply is ruled out.** No `0x1` and no `0x10000` across a full 10-minute all-core load
  on top of 1 h 20 m uptime; core voltage steady at 1.3150 V. `PI_SETUP.md` §4a's prime suspect is
  cleared.
- **Thermal curve:** 43.5 °C idle → 57.5 °C at 15 s → **59.6 °C at 30 s (soft limit engages)** →
  plateau **65.0–65.5 °C**. Stable, and far below the ~80–85 °C hard limit — nothing is at risk.
- **Measured consequence: ARM clock 1,400,000,000 Hz → 1,199,998,000 Hz, a 14.3% reduction** over
  the run. This is precisely the artifact §4b warns about — later measurements appearing slower —
  and it is of the same order as the compression effect Phase 4 is trying to detect.

### Resolved the same day — the workload, not the cooling, was the problem

**Heatsinks were fitted and made no measurable difference** (all-core: throttle onset 30 s → 45 s,
plateau 65 → ~70 °C, clock still 1200 MHz). But the acceptance test burns **all four cores**, whereas
**Phase 4's workload is single-threaded TFLite inference** — and `PI_SETUP.md` §4d already prescribes
pinning to one core with `taskset`.

Measured with the real int8 deployment artifact from the Phase 2 zoo, one core, one interpreter
thread, 6 minutes (`scripts/pi_thermal_profile.py` → `scripts/results_thermal_1core.json`):

| | All-core stress | **Single-core real inference** |
|---|---|---|
| Plateau | 69.8–70.9 °C | **51.5 °C** (max 52.1, mean 51.29) |
| ARM clock | 1200 MHz | **1,400,000,000 Hz held throughout** |
| Live throttle bit | set | **never set** |
| Headroom to 60 °C | −10 °C | **+8.5 °C** |
| | NOT CLEAN | ✅ **CLEAN** |

**Phase 4 is therefore NOT blocked and no cooling purchase is required.** It runs under a
**single-core, `taskset`-pinned protocol**, with the mandatory per-run `get_throttled` /
`measure_temp` logging as the guard. **Multi-core or multi-threaded benchmarking is out of scope** —
it throttles, and that throttling would masquerade as a compression effect.

**Free preliminary throughput, provisional:** 14,592,500 inferences in 360 s on one core ≈
**40,500 inf/sec ≈ 24.7 µs per full per-flow call**. Against the smoke test's ~14 µs for `invoke()`
alone, that implies **~10 µs of Python-side overhead per call**. **Batch-1 and unbatched — a floor,
not the Phase 4 figure.**

⚠️ **Before the formal acceptance re-run: REBOOT.** `get_throttled` carries a sticky `0x80000`
("has occurred since boot") from the failed all-core test, and it clears only on reboot — so check 5
can never read `0x0` until then, regardless of cooling.

---

## 5. int8 toolchain smoke test — PASSED, 26 Sep 2026

Throwaway check with **random weights — not project code.** Files in
`C:\Users\User\EDI_PI\smoke_test`.

- Model: Keras MLP **9 → (128, 64, 32) → 1**, random weights — same architecture as the project's
  compression subject
- Converted on the laptop, TF 2.21.0, to **full-integer int8 (int8 input *and* output)**, random
  representative data
- **int8 `.tflite` size: 16,400 bytes**
- Ran on the Pi with `ai-edge-litert` 2.2.0: input int8 `[1, 9]`, output int8
- Outputs, 5 rows — int8-on-Pi `[0.5156 0.5039 0.5273 0.5234 0.5273]` vs fp32-on-laptop
  `[0.5168 0.5032 0.5289 0.5232 0.5283]`; **max abs diff 0.0016**
- Rough latency: **~0.014 ms (14 µs) per `invoke()`** — 1 thread, XNNPACK, same input repeated,
  `invoke()` only

**Conclusion: laptop TF 2.21 converter → Pi LiteRT 2.2.0 runtime is compatible; no op-version
errors.** This is the single biggest de-risking in Phase 4 — the toolchain gap was the thing most
likely to fail late.

### Size: a documented figure corrected

`PI_SETUP.md` §3's table gives int8 MLP(128,64,32) as **11.4 KB**. That is `11,649 params × 1 byte`
— a **weights-only** figure. The measured `.tflite` is **16,400 bytes (16.0 KB)**; the extra
**4,751 bytes (+41%)** is flatbuffer and metadata overhead.

**The fp32 `.tflite` size was not measured**, so the table's "34.1 KB saved by int8" is *not* yet
contradicted — flatbuffer overhead appears in both files and largely cancels in the difference. But
the savings figure is now an estimate standing on one measured and one computed number.

**Consequence for Phase 2:** the compression accounting table must report **measured on-disk bytes,
never computed `params × bytes`** — already required by `Phase 2/01_COMPRESSION_SWEEP_SPEC.md`
criterion 5.

### Caveats the smoke test itself raises — carried into Phase 4 design

1. **The 0.0016 output difference says nothing about accuracy.** Random weights keep outputs near
   0.5, the flattest part of the sigmoid. Real models have **saturated** outputs, which is precisely
   where the Phase 1 MDE pilot already measured int8 calibration drift (predicted-positive rate
   99.4% → 95.8% on `Bot-IoT → IoT-23`). **Do not read the smoke test as evidence that int8 is
   accuracy-neutral.**
2. **14 µs is `invoke()` alone.** On a model this small, per-flow latency will likely be dominated by
   **Python-side overhead** — input quantization, `set_tensor`/`get_tensor` — so fp32-vs-int8 latency
   differences may be negligible. **Model size and memory are the resource metrics most likely to
   separate variants.** Benchmarks must time the **full per-flow call** and report **invoke-only
   separately**.

---

## 6. Phase 4 rules — as-built additions to `PI_SETUP.md` §4

`PI_SETUP.md` §4 still binds in full. These are additions discovered during setup:

1. Log `vcgencmd measure_temp` **and** `vcgencmd get_throttled` **before and after every benchmark
   run.** Discard any run where `get_throttled != 0x0`.
2. Benchmarks run with **boot target = `multi-user.target`** — record it with each run.
3. **Record the delegate (XNNPACK on/off) and `num_threads` with every run.** LiteRT enables XNNPACK
   by default; an unrecorded delegate change would silently shift every timing.
4. **Only the inference runtime (`ai-edge-litert`) goes on the Pi.** Training and conversion stay on
   the PC/laptop (TF 2.21.0).
5. **Raspberry Pi Connect: not installed.** If added later, `rpi-connect off` during benchmarks.
6. **Report the full per-flow call time as primary, `invoke()`-only as secondary** — per §5 caveat 2.

---

## 7. Open items

| Item | Why it matters |
|---|---|
| **Acceptance points 5 + 6** — 10-min stress loop with `get_throttled`, and heatsink/thermal under load | The two checks that protect every Phase 4 number. First Phase 4 deliverable. |
| **Power supply not recorded in the log** | `PI_SETUP.md` §4a calls an inadequate PSU "the most common cause of bad Pi benchmarks." `0x0` at idle is necessary but not sufficient — point 5 is what tests it under load. |
| **Pi was on a phone hotspot; the project lives on the AIO** | For Phase 4 the Pi and the AIO must share a network (put `edi-pi` on the home Wi-Fi, `192.168.0.x`), or run Phase 4 from the laptop. A sweep of the AIO's subnet on 4 Nov found no Pi. |
| **int8 conversion config differs between the smoke test and the MDE pilot** | Smoke test: **int8 in/out** (full-integer). MDE pilot: `Optimize.DEFAULT` + representative dataset, **float32 in/out**. These are different numerics and must not be conflated — see `Phase 2/01_COMPRESSION_SWEEP_SPEC.md` §3a. |
| **No backup of the project** | The whole of `G:\...\EDI` exists on one machine that has just returned from repair. The setup log's own last item. **Due now.** |
