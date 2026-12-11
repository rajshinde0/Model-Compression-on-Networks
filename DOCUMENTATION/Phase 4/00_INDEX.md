# Phase 4 — Index

**Phase:** 4 — Pi deployment and hardware measurement
**Opened:** 26 September 2026 (Pi built) · **Merged into DOCUMENTATION:** 4 November 2026
**Plan of record:** `../../implementation_plan.md` §5 Phase 4 · **Protocol:** `../PI_SETUP.md` §3–§4
**Hardware:** Raspberry Pi 3 B+, hostname `edi-pi`, headless SSH (`ssh rajshinde@edi-pi.local`)

> Phase 4 ran **out of order** — the Pi was built on 26 Sep while the AIO PC was in repair and no
> other phase could proceed. That was the right call: it de-risked the toolchain, which was the
> failure most likely to surface late.

---

## Status

| # | Task | Status |
|---|---|---|
| 1 | Pi imaged, 64-bit/aarch64, headless SSH key login | ✅ 26 Sep |
| 2 | `apt full-upgrade`; desktop disabled (`multi-user.target`, ~730 MiB free) | ✅ 26 Sep |
| 3 | Inference runtime: `ai-edge-litert` 2.2.0 in `~/edi-venv` | ✅ 26 Sep |
| 4 | Laptop conversion env (TF 2.21.0, Python 3.12.10) | ✅ 26 Sep |
| 5 | **int8 toolchain smoke test** — laptop converter → Pi runtime | ✅ **PASSED** 26 Sep |
| 6 | ~~**Acceptance check 5** — all-core~~ → **superseded by 5a** (`PI_SETUP.md` §6a) | ❌ all-core FAIL kept on record (`0x80008`, thermal only; PSU cleared) · ✅ **5a PASS 5 Nov — zero live throttle bits over 10 min, 1 core** |
| 7 | ~~**Acceptance check 6** — all-core thermal~~ → **superseded by 6a** | ❌ all-core FAIL kept on record (65.5 °C) · ✅ **6a PASS 5 Nov — max 50.5 °C, clock nominal, 24.4M inferences** |
| 7a | ~~Fit cooling~~ → **resolved by re-scoping the test to the real workload** | ✅ 4 Nov — heatsinks gave no measurable benefit, but **single-core real inference runs CLEAN at 51.5 °C, full 1400 MHz, no live throttle.** **No fan needed.** `scripts/results_thermal_1core.json` |
| 7b | ~~Reboot to clear the sticky `0x80000`~~ → **not required.** §6a scores **live** bits; sticky history is recorded, not a pass condition | ✅ 5 Nov — acceptance passed with the sticky bit still set |
| 8 | ~~Join `edi-pi` to the project network~~ | ✅ 4 Nov — on home Wi-Fi, SSH key login verified **directly from the AIO**; no laptop needed. **Reach it as `rajshinde@edi-pi.local` — the DHCP address moved .163 → .164 on the 5 Nov reboot** |
| 9 | Benchmark harness — per-flow call + `invoke()`-only, batched throughput, peak RSS | ✅ 5 Nov — `pi_benchmark.py`; **216 artifacts / 24 cells / 0 discarded in 192 s** |
| 10 | Pi cost table (throughput · latency · memory × compression level) **+ the cost-vs-accuracy join** | ✅ 5 Nov — `results_pi_cost_table.md`. **Power still outstanding** (needs a meter) |
| 11 | **Pass 2** — scikit-learn installed, DecisionTree + LogisticRegression benchmarked on **real flow data**, in **both measurement orders** | ✅ 5 Nov — **126 artifact-runs, 0 discarded.** `results_pi_cost_table_pass2.md` |
| 11a | PC-vs-Pi prediction equivalence before trusting pass 2 | ✅ **DecisionTree bit-identical 90/90; zero 0.5-threshold flips in 126 cases** — `verify_sklearn_pc_vs_pi.py` |
| 12 | Streamlit dashboard on the Pi, with panel toggle | ⬜ |

**Tasks 6 and 7 are done** — under the amended criteria of `PI_SETUP.md` §6a, which test the
configuration Phase 4 actually measures (one core) rather than the one it never runs (four).

### Pass 1 headlines — `results_pi_cost_table.md`

- **Phase 2's pruning prediction holds on hardware, 8 of 8 cells** — same size, latency within
  0.12–0.43%. Pruning buys nothing and costs accuracy: **strictly a bad trade.**
- **int8 helps latency on MLP(128,64,32) — 0.835× per-flow, 0.726× invoke-only — and does nothing
  on MLP(32,16)** (0.994×). The same scale threshold as the size finding, in the time domain.
- **Memory cannot separate the variants.** All 24 cells in 42,767–43,682 kB; the Python+LiteRT
  baseline is **~892× the largest model**. The as-built prediction that memory would separate them
  is refuted, and the small residual differences are confounded (see `07_CHANGELOG.md`).
- **⚠️ `ptq_int8_io` is the WORST per-flow artifact (4.9×/7.1× slower) and it is not int8's fault** —
  it is client-side conversion in Python, costing 4.0× the inference, while the float-I/O graph does
  the same job internally for **0.68 µs**. **Ship float-I/O int8 for per-flow; int8-I/O only for
  batched.**

### Pass 2 headlines — `results_pi_cost_table_pass2.md`

- **The runtime dominates the model: 102× between fastest and slowest, split entirely by runtime.**
  Every LiteRT variant beats every scikit-learn variant per flow (MLP int8 **27.2 µs** vs
  DecisionTree **908.6 µs** vs LogisticRegression **2,182.9 µs**).
- **Artifact size does not predict latency — it inverts.** LogisticRegression is the **smallest
  artifact in the study (1,529 B)** and the **slowest measured (2,183 µs)**. Reasoning from file
  size to deployment cost is wrong on this platform.
- **But the ranking inverts under batching.** At batch 1024 DecisionTree does **828,307 flows/s vs
  the big MLP's 320,502 — 2.6× faster**, having been 33× slower per flow.
- **`ccp_alpha` shrinks the artifact 3.9× (19,600 → 5,055 B) and buys nothing at run time** —
  28.7× node range produces 1.027× latency range.
- **Cross-network traffic costs no extra TIME** (≤0.169% of a call). The apparent DecisionTree
  effect was a **measurement-order artifact**, caught by re-running with the order reversed.
- **Memory is framework again:** sklearn imports **17,709 kB**, the model **1.2 kB**.
- **⚠️ The tension for Phase 5:** the family carrying Phase 3's only surviving finding
  (DecisionTree `ccp_alpha`) is **~33× slower per flow** and its compression buys nothing, while the
  MLP you would actually deploy shows **no conservatively-established compression penalty**.

---

## What the smoke test established, and what it did not

**Established:** laptop TF 2.21.0 converter → Pi `ai-edge-litert` 2.2.0 runtime is compatible, no
op-version errors, int8 MLP(128,64,32) loads and returns predictions on-device. `invoke()` ≈ **14 µs**.

**Did NOT establish:** anything about accuracy. Random weights put outputs near 0.5 — the flattest
part of the sigmoid. Real models saturate, and that is exactly where the Phase 1 MDE pilot measured
int8 **calibration drift**. **Accuracy comes from Phase 3, never from the Pi.**

---

## Measurement rules

`PI_SETUP.md` §4 binds in full. Additions from the as-built record:

1. Log `measure_temp` **and** `get_throttled` **before and after every run**; discard any run where
   `get_throttled != 0x0`.
2. Record **boot target** (`multi-user.target`), **delegate** (XNNPACK is **on by default** in LiteRT)
   and **`num_threads`** with every run.
3. **Time the full per-flow call as primary; report `invoke()`-only separately.** Measured 4 Nov:
   ~14 µs for `invoke()` alone vs **~24.7 µs for the full per-flow call** — so roughly **40% of
   per-flow time is Python-side overhead**, and **size and memory, not latency, are the metrics most
   likely to separate variants.** Batching is mandatory, not an optimisation.
4. **Single core, `taskset`-pinned, `num_threads=1`.** Multi-core throttles (measured); single-core
   does not. Multi-threaded benchmarking is **out of scope** — its throttling would masquerade as a
   compression effect.
5. Only the **inference runtime** goes on the Pi. Training and conversion stay on the PC/laptop.
   *(Pass 2 of the benchmark relaxes this deliberately — scikit-learn is required to run the
   DecisionTree and LogisticRegression variants at all. The MLP numbers are taken first, on the
   minimal environment, so they cannot be affected by that change.)*
6. `rpi-connect off` during benchmarks if Raspberry Pi Connect is ever installed (not currently).
7. `sudo` needs the user password — use `ssh -t`. In PowerShell, avoid nested double quotes inside
   `ssh "..."`.

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `01_PI_AS_BUILT.md` | **The as-built record. Wins over `PI_SETUP.md` on any factual question about the board.** |
| `07_CHANGELOG.md` | Append-only. Newest at the top. Never rewrite. |
| `scripts/` | Benchmark harness + `results_*.json` |
| `evidence/` | HTML pages for anything shown to the guide |
