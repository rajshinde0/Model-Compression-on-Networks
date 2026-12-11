# Raspberry Pi — Specification, Setup and Measurement Protocol

**Date:** 23 Aug 2026 · **Owner:** Member D
**Hardware in hand:** borrowed Raspberry Pi 3, 1 GB RAM

> ⚠️ **The board was imaged on 26 Sep 2026 and five of §5's software assumptions are superseded.**
> This remains the **planning and measurement-protocol** document — §3 and §4 still bind in full, and
> §4 is what protects Phase 4's numbers. But for *what the machine actually is* — OS, Python version,
> inference runtime, hostname, access, memory budget — read **`Phase 4/01_PI_AS_BUILT.md`**, which
> wins on every factual question about the deployed board. §5 and §6 below carry inline corrections.
**Verdict:** ✅ **Adequate. Do not buy a Pi 4 or 5.** Plan v1's "Pi 4 / Pi 5 recommended" is downgraded
to "any Pi 3 or later" — see §2 for why the Pi 3 is arguably the *better* choice here.

---

## 1. What you have

Two variants ship as "Raspberry Pi 3, 1 GB". Confirm which before writing anything into the paper:

```bash
cat /proc/device-tree/model      # e.g. "Raspberry Pi 3 Model B Plus Rev 1.3"
```

| | Pi 3 Model B | Pi 3 Model B+ |
|---|---|---|
| SoC | Broadcom BCM2837 | Broadcom BCM2837B0 |
| CPU | 4 × Cortex-A53 (ARMv8, 64-bit) @ 1.2 GHz | 4 × Cortex-A53 (ARMv8, 64-bit) @ **1.4 GHz** |
| RAM | 1 GB LPDDR2 (shared with GPU) | 1 GB LPDDR2 (shared with GPU) |
| Ethernet | 100 Mbit over USB 2.0 | **Gigabit over USB 2.0 — ~300 Mbps real** |
| Wireless | 802.11n 2.4 GHz, BT 4.1 | 802.11ac dual-band, BT 4.2 BLE |
| USB | 4 × USB 2.0 | 4 × USB 2.0 |
| Power input | 5 V / 2.5 A micro-USB | 5 V / 2.5 A micro-USB, or PoE HAT |
| Operating range | 0–50 °C | 0–50 °C |

**Both are 64-bit capable.** This matters for the software stack (§5).

**RAM reality check:** of the 1 GB, the GPU takes 64–76 MB by default and a headless Bookworm Lite
boot sits around 120–180 MB. Budget **~750 MB usable**. That is ample for this project — the models
are kilobytes — but it is not ample for a desktop OS. See §5.

---

## 2. Why the Pi 3 is *better* than a Pi 5 for this project

Counter-intuitive, but it follows directly from what Phase 4 measures.

Phase 4's job is to show that compression buys real hardware savings. **A faster board makes that
harder to demonstrate, not easier** — on a Pi 5 every variant of a kilobyte-scale model runs
instantly, and the differences you are trying to measure vanish into timing noise. The Pi 3 is slow
enough that throughput differences are actually resolvable, and its 1 GB constraint makes memory
footprint a genuine limit rather than a rounding error.

It is also the more honest device for the paper's framing. An IoT edge gateway is a cheap, old,
constrained box. A Pi 3 B+ *is* that box. A Pi 5 is a small desktop.

**Write this into the limitations section as a deliberate choice, not an apology.**

---

## 3. ⚠️ The real Phase 4 risk — and it is not the Pi

The probe architecture, MLP(32, 16) on 9 input dimensions, is **865 parameters.**

| Architecture | Params | fp32 size | int8 size | Bytes saved by int8 |
|---|---|---|---|---|
| **MLP(32, 16)** ← probe | 865 | 3.4 KB | 0.8 KB | **2.5 KB** |
| MLP(64, 32) | 2,753 | 10.8 KB | 2.7 KB | 8.1 KB |
| MLP(128, 64, 32) | 11,649 | 45.5 KB | 11.4 KB ⚠️ | 34.1 KB ⚠️ |
| MLP(256, 128, 64) | 43,777 | 171.0 KB | 42.8 KB | 128.3 KB |

> ⚠️ **These are `params × bytes` figures, not on-disk `.tflite` sizes.** Measured 26 Sep 2026: the
> int8 `.tflite` for MLP(128,64,32) is **16,400 bytes (16.0 KB)**, not 11.4 KB — the extra 4,751 bytes
> is flatbuffer/metadata overhead (+41%). The fp32 `.tflite` was *not* measured, so "34.1 KB saved" is
> not contradicted (overhead appears in both files and largely cancels) but now stands on one measured
> and one computed number. **Phase 2's accounting table must report measured on-disk bytes.** See
> `Phase 4/01_PI_AS_BUILT.md` §5.

**Compressing the probe model saves two and a half kilobytes.** Its per-inference compute is ~865
multiply-accumulates — well under a microsecond on a Cortex-A53 — while a single TFLite `invoke()`
call carries roughly 20–100 µs of interpreter and Python overhead. **The overhead is about two orders
of magnitude larger than the thing being measured.** Latency and power differences between fp32 and
int8 will be pure noise, and a USB inline power meter (~0.05 W resolution, ~1 Hz sampling) cannot see
them at all.

**This would happen identically on a Pi 5.** It is a model-size problem, not a hardware problem, and
it silently makes Phases 2–4 vacuous if nobody notices before week 6.

### Three fixes — apply all three

**(a) Put real range in the Phase 1 architecture sweep.**
The sweep is already scoped for Gate 2 (`implementation_plan.md` §5, Phase 1). Add a second criterion
to it: *the chosen architecture must be large enough that compression changes something measurable.*
Include at least MLP(128, 64, 32) as a candidate. At 11.6 k parameters it is still tiny by any
standard, still trivially edge-deployable, and int8 actually removes 34 KB rather than 2.5 KB.
**Do not choose the architecture on transfer accuracy alone.**

**(b) Report throughput, not per-inference latency.**
Batch the input tensor and push N flows per `invoke()`, then report **flows per second**. This
amortises the interpreter overhead away and measures the model. It is also the operationally correct
metric: an IDS at a gateway either keeps up with the flow arrival rate or it does not. A Pi 3 B+ has
~300 Mbps of usable network throughput, which gives you a natural, defensible "can it keep up"
threshold for the decision rule in Phase 5.

**(c) Measure power as sustained load versus idle, never per inference.**
Record a 60-second idle baseline, then run inference in a tight loop for 60 seconds and record the
average. Report the delta. Three repeats, report mean ± std. If the delta is inside the meter's noise
floor, **say so explicitly and fall back to the FLOPs/size proxy** — that is an honest limitation, and
far better than reporting a number the instrument cannot actually resolve.

---

## 4. Measurement hygiene — anything here silently corrupts Phase 4

A borrowed Pi comes with unknown history. Verify all four before trusting a single timing number.

### 4a. Power supply — the most common cause of bad Pi benchmarks

The Pi 3 needs **5 V / 2.5 A**. A phone charger will boot it and then brown out under sustained CPU
load, at which point the firmware silently drops the clock and every latency number you record is
wrong. The college spare may not have come with its original PSU.

```bash
vcgencmd get_throttled      # 0x0 is the only acceptable answer
```

Bit meanings: `0x1` under-voltage now · `0x2` ARM frequency capped now · `0x4` currently throttled ·
`0x10000` under-voltage has occurred since boot · `0x20000` throttling has occurred since boot.
**Anything non-zero invalidates the run.** Check it before and after every measurement session, and
record the value in the results file.

### 4b. Thermal throttling

The Pi 3 B+ begins soft-throttling notably earlier than the Pi 3 B — reports place it near 60 °C
rather than the 70–80 °C people expect. Sustained inference loops will reach that in minutes on a bare
board. **Fit a heatsink at minimum; a small fan is better.** Log temperature alongside every
measurement:

```bash
vcgencmd measure_temp
```

Discard and re-run any measurement window where the temperature crossed the throttle point. Untracked
throttling produces exactly the pattern you are trying to detect — later variants appearing slower —
and it would look like a real compression effect.

### 4c. microSD card

Use a fresh Class 10 / A1 card, 16 GB or larger. Old college SD cards are frequently worn, and a slow
or failing card will show up as erratic model-load times. Card speed does not affect inference, but it
does affect the load-time column if you report one.

### 4d. Quiet the box

Headless, no desktop, no browser, nothing else running. Disable Bluetooth and, if you are measuring
over Ethernet, WiFi. Pin the benchmark to a core with `taskset` and check load average is near zero
before starting.

---

## 5. Software stack

> ⚠️ **SUPERSEDED BY WHAT WAS ACTUALLY BUILT — 26 Sep 2026. Do not follow this section as install
> instructions.** The reasoning below is kept because it is why the build went the way it did, and
> because **trap 2 correctly predicted the outcome**. As built:
>
> | This section planned | Actually built |
> |---|---|
> | Raspberry Pi OS **Lite**, **Bookworm** | **trixie (Debian 13)**, **desktop** edition — then desktop disabled via `multi-user.target`, freeing 233 MiB → **734 MiB available** (vs. the ~750 MB budgeted here) |
> | **Python 3.11** | **Python 3.13.5** |
> | **`tflite-runtime` 2.14.0** | **`ai-edge-litert` 2.2.0** — exactly the fallback trap 2 below prescribes |
>
> **64-bit/aarch64 was essential and was honoured** — LiteRT ships no 32-bit ARM wheels.
> Full as-built detail: **`Phase 4/01_PI_AS_BUILT.md`**.

**OS: Raspberry Pi OS *Lite*, 64-bit (Bookworm).**

- **Lite** — no desktop environment. On 1 GB this is not optional.
- **64-bit** — the A53 is ARMv8; the 64-bit build uses it properly and matches the aarch64 wheels.
- **Bookworm specifically** — it ships glibc 2.36 and Python 3.11. Both matter, see below.

**Runtime: `tflite-runtime` 2.14.0** (not full TensorFlow — full TF will not fit comfortably in 1 GB
and is not needed for inference).

```bash
python3 -m pip install tflite-runtime
```

Two compatibility traps, both of which bite silently:

1. **glibc.** The published wheels are `manylinux_2_34_aarch64` and `manylinux_2_34_armv7l`, which
   need **glibc ≥ 2.34**. Bookworm has 2.36 ✅. **Bullseye has 2.31 and the install will fail.** If the
   borrowed card has an old Bullseye image on it, reflash rather than fight it.
2. **Python version.** tflite-runtime 2.14.0 publishes wheels for **Python 3.8–3.11**. Bookworm's 3.11
   is the last supported one. If you end up on a newer OS with Python 3.12+, no wheel exists — use
   **`ai-edge-litert`** instead, which is Google's successor package to TensorFlow Lite. Same model
   format, renamed runtime.

**Training happens off-device.** Keras on your laptop → `TFLiteConverter` → `.tflite` files copied to
the Pi. The Pi only ever runs inference. Nothing about Phases 1–3 needs the Pi.

**Dashboard.** Streamlit on a 1 GB Pi 3 works but is heavy — expect 250–400 MB resident and slow first
paint. Two rules keep it usable:

- **Precompute everything.** The dashboard reads a small results CSV/JSON produced by Phase 3. It must
  never train, and never run a sweep on load.
- **Add zram or a swapfile** before the demo, and rehearse the demo on the Pi at least twice. Do not
  discover the memory ceiling during your presentation.

---

## 6. Acceptance test — 4 of 6 passed 26 Sep 2026; two outstanding

Two items are reworded against the as-built stack (§5 banner); the *intent* of each is unchanged.
Status verified from the setup log — see `Phase 4/01_PI_AS_BUILT.md` §4.

- [x] `cat /proc/device-tree/model` — **Pi 3 Model B+** recorded
- [x] ~~Bookworm 64-bit Lite; Python 3.11~~ → **64-bit OS, aarch64, desktop disabled** — trixie 64-bit,
      `multi-user.target`, 734 MiB available
- [x] ~~`tflite-runtime` imports~~ → **inference runtime imports** — `ai-edge-litert` 2.2.0 verified
- [x] A throwaway `.tflite` converted on the laptop runs on the Pi and returns predictions —
      **passed**, int8 in/out, max abs diff 0.0016 vs fp32, ~14 µs/`invoke()`
- [ ] ❌ **`vcgencmd get_throttled` reports `0x0` after a 10-minute CPU stress loop** —
      **RUN 4 Nov: FAIL.** `0x80008` from t=30 s (soft temperature limit). **Thermal bits only — no
      undervoltage at any point, so §4a's power-supply suspect is cleared.**
- [ ] ❌ **Heatsink fitted; `vcgencmd measure_temp` stays below the throttle point under that load** —
      **RUN 4 Nov: FAIL.** Max **65.5 °C**, plateau ~65 °C, against this section's 60 °C bar.

**Both checks have now been run and both fail, purely thermally.** Data:
`Phase 4/scripts/results_pi_acceptance.json`; script `Phase 4/scripts/pi_acceptance.py`.

**§4b's warning is now a measurement, not a caution:** the ARM clock fell
**1.4 GHz → 1.2 GHz (−14.3%)** across the ten-minute run. A benchmark executed in this state would
show later variants running ~14% slower for thermal reasons alone — an artifact the same size as the
compression effect Phase 4 exists to measure.

**RESOLVED the same day — by re-scoping the test, not by cooling.** Heatsinks were fitted and gave
**no measurable benefit** (onset 30 s → 45 s, plateau 65 → ~70 °C, clock still 1200 MHz). But the
checklist above burns **all four cores**, whereas **Phase 4's workload is single-threaded TFLite
inference** — which §4d already says to pin with `taskset`. Measured with the real int8 deployment
artifact, 1 core, 1 interpreter thread, 6 min:

**51.5 °C plateau · ARM clock 1,400,000,000 Hz held throughout · zero live throttle bits · +8.5 °C
headroom · CLEAN.** (`Phase 4/scripts/results_thermal_1core.json`)

**So no fan or heatsink is required, provided Phase 4 benchmarks single-core, `taskset`-pinned, with
`num_threads=1`.** Multi-threaded benchmarking is out of scope — it throttles, and the throttling
would masquerade as a compression effect.

⚠️ **The formal re-run needs a REBOOT first:** `get_throttled` keeps the sticky `0x80000`
("has occurred since boot") from the failed all-core run until the Pi restarts, so check 5 cannot
read `0x0` until then no matter how cool the board is.

### 6a. The amended criteria — these are the ones that bind Phase 4

Checks 5 and 6 above are **left on the record as FAILs.** They were run, they failed, and the failure
is informative: it is the evidence that **multi-threaded benchmarking is out of scope on this board.**
They are not re-run and not reinterpreted.

But a criterion only protects a measurement if it tests the configuration the measurement uses.
Checks 5 and 6 burn **four cores**; every number Phase 4 produces comes from **one**. Re-running an
all-core burn would re-confirm a known physical limit of a passively-cooled Pi 3 B+ while telling us
nothing about whether the benchmarks are valid. So the binding criteria are restated against the
measured workload:

- [ ] **5a. Live throttle bits are `0x0` throughout a 10-minute sustained load in the Phase 4
      configuration** — single core, `taskset`-pinned, `num_threads=1`, real int8 artifact.
      Live bits are `get_throttled & 0x000F`; sticky history (`& 0x000F0000`) is **recorded but not
      a pass condition**, because it reports events from earlier boots.
- [ ] **6a. The ARM clock holds 1,400,000,000 Hz for the whole of that run**, and `measure_temp`
      stays below the 60 °C soft-throttle point.

**Why this is a sharpening and not a weakening:** 6a adds a condition 6 never had — the clock
assertion — and the clock is the quantity that actually corrupts a timing measurement. Temperature
only matters because it causes the clock to drop. Check 6 could in principle have passed on
temperature while the clock sagged; 6a cannot. The amendment also **restricts** scope (no
multi-threaded benchmarking) rather than expanding it, and it is **stricter per-run** than the old
criterion, because every benchmark run must re-verify 5a/6a, not just one acceptance run.

**What would invalidate the amendment:** if single-core sustained load turns out to throttle after
all, 5a/6a fail, and Phase 4 is blocked on active cooling exactly as before. The amendment changes
*which configuration* is tested, not *how forgiving* the test is.

**Deliverable:** a working Pi that runs a TFLite model and reports latency, memory and power, with a
recorded clean-throttle baseline **under load**.

---

## 7. What changes in the plan

| `implementation_plan.md` | Change |
|---|---|
| Phase 0-parallel: "Pi 4 / Pi 5 recommended" | → "any Pi 3 or later; Pi 3 B+ in hand and adequate" |
| Phase 0-parallel: acquire hardware | → **procurement is closed.** Only the PSU, heatsink and SD card may still need buying — all cheap, all locally available |
| Phase 4: "inference latency" | → **throughput (flows/sec)** primary; per-inference latency secondary |
| Phase 4: "power draw" | → sustained-load-minus-idle delta, 60 s windows, 3 repeats, with an explicit noise-floor fallback |
| Phase 1: architecture sweep | → **add a second selection criterion: compressibility range.** Include MLP(128,64,32) |
| Risk register | → "Pi hardware arrives late" **closed**. New risk: "model too small for compression to be measurable" |

**Net effect on the schedule: positive.** The single item with an external delivery dependency — the
one risk that could not be recovered by working harder — is now closed on day one of week 1.
