# Phase 4 — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

Every entry answers: **what was done · what changed versus before · what it affects.**

---

## 2026-11-10 — Power measurement CLOSED as a deliberate scope decision. Phase 4 is now fully closed.

The fourth cost axis (energy per inference) will **not** be measured. Decision taken by the
author on 9–10 Nov with the deadline three weeks out.

**Why closing beats leaving it open:**
- Phase 4's acceptance **passed without it** — 279 artifacts, 0 discarded. Nothing downstream
  (trade-off table, decision rule, paper, deck) depends on a power number.
- Starting a new measurement on a frozen project three weeks before the deadline is more risk
  than the number is worth, and the inline USB meter was never purchased.
- An item listed "outstanding" at submission reads as an oversight; a scoped-out axis with a
  stated reason reads as a decision.

**What is lost:** energy per inference — the metric a battery-powered deployment would care
about most. It cannot be inferred from latency (a faster model may draw more while running),
so the paper states it as unmeasured with that direction-of-bias note (`02_LIMITATIONS.md`
L3.3, and the paper's Limitations section). No other claim is affected.

---

## 2026-11-05 (later) — Phase 4 pass 2 MEASURED. 126 artifact-runs, 0 discarded. The per-flow ranking inverts when you batch, and one "detectable" finding turned out to be measurement order.

Clean-boot acceptance re-captured, scikit-learn added to the Pi, PC-vs-Pi prediction equivalence
verified, and the sklearn half of the zoo benchmarked twice (once in each measurement order).
`results_acceptance_1core_10min_cleanboot.json`, `results_sklearn_pc_vs_pi.json`,
`results_pi_benchmark_sklearn.json`, `results_pi_benchmark_sklearn_reversed.json`,
`results_pi_cost_table_pass2.{json,md}`.

### Acceptance re-captured on a clean register — now passes on the raw value

The Pi was powered down overnight, which cleared the sticky `0x80000` from the 4 Nov all-core run.
Re-running the 10-minute single-core acceptance in that window:

| Check | Result |
|---|---|
| `get_throttled` before and throughout | **`0x0`** — raw register, no masking |
| `sticky_bit_present_from_earlier_run` | **False** |
| Temperature | max **48.9 °C**, mean 45.5 °C (bar 60) |
| ARM clock | min 1,399,998,000 Hz vs floor 1,386,000,000 |
| Work | **24,248,500 inferences** |
| `CLEAN` | **True** |

**This upgrades the evidence.** The 5 Nov morning run passed §6a on the *live* bits with sticky
history still set, which required accepting the live-vs-sticky distinction. This run passes on the
**entire register reading `0x0`**, so the original criterion 5's literal wording is satisfied too —
in the single-core configuration. Nobody has to accept our bit convention to believe it.

Also recorded: a cold-boot idle clock read **1,400,146,000 Hz — 146 kHz ABOVE nominal**, 73× larger
than the ±2 kHz scatter seen on 4 Nov. More evidence that the exact-equality clock check was
unusable; the ≥99% tolerance absorbs it by orders of magnitude.

### The Pi's IP moved — and the docs now say not to hard-code it

DHCP reassigned `edi-pi` from **192.168.0.163 → 192.168.0.164** across the reboot. `edi-pi.local`
(mDNS) resolved on the first attempt. Replaced the literal IP with the mDNS name in
`stage_pi_subset.py`, `01_PI_AS_BUILT.md`, `Phase 4/00_INDEX.md` and `implementation_plan.md`, and
recorded in the as-built that the address is not stable. This would have broken the next session.

### ⚠️ A version mismatch caught before it could contaminate anything

`pip install scikit-learn` on the Pi pulled **1.9.1** against the locked **1.9.0**. Phase 1 already
logged that **RandomForest does not reproduce on sklearn 1.9.0** while DecisionTree and the MLP do —
so this project has direct evidence that sklearn version differences change model behaviour. Pinned
the Pi to `scikit-learn==1.9.0`. numpy still differs (PC 2.5.2, Pi 2.5.3) and was **not** downgraded,
because that risks `ai-edge-litert`.

**Version strings are a proxy, so the predictions were checked directly**
(`verify_sklearn_pc_vs_pi.py`, 126 cases × 512 rows):

| family | cases | bit-identical | worst elementwise \|diff\| | 0.5-threshold flips |
|---|---|---|---|---|
| decision_tree | 90 | **90 / 90** | **0.000e+00** | **0** |
| logistic_regression | 36 | 3 / 36 | 5.551e-16 | **0** |

**DecisionTree is bit-identical everywhere** — trees compare, they never accumulate, so there is
nothing for a different BLAS to reorder. That is the family carrying Phase 3's surviving finding, so
it is the one that most needed to match. LogisticRegression differs by one float64 ULP from
ARM-vs-x86 matrix-vector ordering.

**A note on the criterion, because my first version was wrong.** The check initially demanded
bit-identity and returned NOT IDENTICAL on 33 LR cases. Bit-identity is not the right criterion for
floating-point across architectures — it fails by construction. Replaced with the decision-relevant
test: elementwise agreement under 1e-9 **and zero predictions changing side of the 0.5 threshold**,
which is what macro-F1 actually reads. Under that criterion: equivalent. Pass 2 measures the same
models Phase 3 evaluated.

### Pass 2: 63 artifacts, run twice (both measurement orders), 0 discarded

DecisionTree `fp32` + `ccp` 0.2/0.4/0.6/0.8 and LogisticRegression `fp32` + `wq_int8`, 9 artifacts
each. **Real prepared flow rows** from the frozen pools, not synthetic input — a dense matmul does
identical work on any input, but **tree traversal depth is data-dependent**, so pass 1's random
normals would have measured nothing here.

### ⚠️ A false finding, caught by running the experiment backwards

Timing same-network and cross-network input separately asked a question pass 1 could not: **does
unfamiliar traffic cost more TIME?** The first run said yes for DecisionTree — `cross − same` =
**−1.54 µs against an MDE of 1.20 µs**, formally detectable.

It was an artifact. `same` is always measured first, which warms caches and branch predictors and
would manufacture exactly such an effect. Re-running with `--reverse-order`:

| family | same-first | cross-first | sign flipped? | worst effect |
|---|---|---|---|---|
| decision_tree | **−1.54 µs** | **+0.57 µs** | **YES** | 0.169% of the call |
| logistic_regression | +1.80 µs | +2.02 µs | no (but NULL anyway) | 0.093% of the call |

**The sign reversed with the ordering, so the effect was warming, not the data.** Without the
control this would have entered the record as a real cross-network latency penalty.

**Answer: cross-network traffic costs no meaningful extra time** — at most 0.169% of a per-flow call
in either family in either ordering. **The cross-network penalty this project measures is an
accuracy penalty, not a latency one.** Clean negative result.

### `ccp_alpha` shrinks the artifact 3.9× and buys nothing at run time

| | |
|---|---|
| Node count range | **13 → 373 (28.7×)** |
| Per-flow latency range | 896.3 → 920.4 µs (**1.027×**) |
| corr(nodes, latency) | **+0.3133** |

A **28.7× change in tree size produces a 2.7% change in latency.** Per-flow cost is scikit-learn's
Python dispatch, not traversal. `ccp_alpha` at 0.8 cuts the artifact **19,600 → 5,055 B (3.9×)** with
latency unchanged, no memory change, and — per Phase 3 — a measured cross-network ranking cost in
4 cells. **The only technique in this study that genuinely shrinks an artifact still buys nothing at
run time.**

### Memory: the same story as pass 1, by an independent route

sklearn's lazy imports cost **17,709 kB** resident; the model itself costs **1.2 kB** — below the
4 kB page granularity the measurement can resolve. Pass 1 found the LiteRT runtime ~892× the model
it interprets. Two different frameworks, same conclusion: **the framework dwarfs the model, so
weight compression cannot move resident footprint.** The agreement is expected, because the cause is
the framework and not the format.

*(The pass 1 RSS confound is fixed here: a throwaway warm load pays the lazy-import cost before the
measured load, so `rss_delta_model_kb` is the model's own and `rss_sklearn_import_cost_kb` reports
the framework separately.)*

### The cross-family table — and the ranking inverts when you batch

All three families, one board, one protocol:

| Family | per-flow µs | vs fastest | bytes | 1024-batch flows/s |
|---|---|---|---|---|
| keras_mlp(32,16) ptq_int8 | **21.3** | 1.0× | 4,946 | **2,586,099** |
| keras_mlp(128,64,32) qat_int8 | 27.2 | 1.3× | 16,312 | 320,135 |
| keras_mlp(128,64,32) ptq_int8 | 27.2 | 1.3× | 21,005 | 320,502 |
| keras_mlp(128,64,32) fp32 | 32.6 | 1.5× | 49,111 | 252,440 |
| decision_tree ccp 0.8 | 908.0 | 42.6× | 5,055 | 828,307 |
| decision_tree fp32 | 908.6 | 42.7× | 19,600 | 796,330 |
| logistic_regression wq_int8 | 2181.0 | 102.4× | 1,677 | 689,268 |
| logistic_regression fp32 | **2182.9** | **102.5×** | **1,529** | 674,045 |

**The runtime matters far more than the model: 102× between fastest and slowest, split entirely by
runtime.** Every LiteRT variant beats every scikit-learn variant per flow. TFLite is compiled C++
with one Python call per inference; scikit-learn pays Python dispatch inside `predict_proba`.

**Artifact size does not predict latency across runtimes — it inverts.** LogisticRegression is the
**smallest artifact in the entire study (1,529 B)** and the **slowest thing measured (2,183 µs)**,
because it pays two sklearn calls per flow (`scaler.transform`, then `predict_proba`). The
MLP(128,64,32) int8 artifact is 14× larger and 80× faster. **Any compression argument that reasons
from file size to deployment cost is wrong on this platform.**

**And the ranking inverts under batching.** At batch 1024, DecisionTree `ccp` 0.8 does **828,307
flows/s against the quantized MLP(128,64,32)'s 320,502 — 2.6× faster**, having been 33× slower per
flow. sklearn amortises its dispatch over the batch; LiteRT has little left to amortise. **An IDS
that scores flows one at a time and one that scores them in windows want different models from the
same zoo.** This is pass 1's "batching is mandatory, not an optimisation" arriving again by an
independent route.

### ⚠️ The tension Phase 5 has to reconcile

After the Phase 3 correction the **only surviving hypothesis-confirming cells are all DecisionTree
`ccp_alpha`** — that is where compression demonstrably costs cross-network ranking quality. Pass 2
shows DecisionTree is **~33× slower per flow** than the quantized MLP, that its compression buys no
latency and no memory, and that the MLP — the thing you would actually deploy per-flow — shows **no
conservatively-established compression penalty at all**.

**The family carrying the scientific finding is the wrong engineering choice, and the family you
would deploy shows no established penalty.** That is the honest headline of Phases 3 and 4 taken
together. It is a finding, not a problem, and it is what Phase 5's decision rule has to be built on.

**Affects:** new `Phase 4/scripts/{export_pass2_inputs.py, pi_benchmark_sklearn.py,
pi_cost_table_pass2.py, verify_sklearn_pc_vs_pi.py, pi_bench_manifest_sklearn.json,
pass2_inputs_manifest.json, pass2_inputs/, results_pi_benchmark_sklearn.json,
results_pi_benchmark_sklearn_reversed.json, results_pi_cost_table_pass2.{json,md},
results_sklearn_pc_vs_pi.json, results_acceptance_1core_10min_cleanboot.json}`;
`01_PI_AS_BUILT.md`, `00_INDEX.md`, `implementation_plan.md`, `stage_pi_subset.py` (mDNS).
**Pi environment changed: scikit-learn 1.9.0 + scipy 1.18.1 + joblib 1.6.0 added.** No frozen data
touched; no Phase 1/2/3 artifact modified; pass 1 results unaffected and not re-run.

---

## 2026-11-05 — Phase 4 pass 1 MEASURED. 216 artifacts, 0 discarded. Acceptance PASSES. Three predictions refuted, one of them by a bug in my own test.

Acceptance criteria amended (`PI_SETUP.md` §6a), acceptance run, the MLP half of the zoo
benchmarked, and the cost table joined to Phase 3's accuracy.
`results_pi_benchmark_mlp.json`, `results_pi_cost_table.{json,md}`,
`results_acceptance_1core_10min.json`, `results_int8io_overhead.json`.

### The acceptance criteria were amended — and the amendment is a sharpening, not a weakening

Checks 5 and 6 burn **four cores**; every Phase 4 number comes from **one**. Re-running an all-core
burn would re-confirm a known physical limit of a passively-cooled Pi 3 B+ while saying nothing
about whether the benchmarks are valid. The old FAILs are **left on the record** as the evidence
that multi-threaded benchmarking is out of scope. New binding criteria (§6a):

- **5a** live throttle bits (`& 0x000F`) clear throughout a 10-min sustained load in the Phase 4
  configuration; sticky history (`& 0x000F0000`) recorded but **not** a pass condition.
- **6a** ARM clock holds nominal for the whole run, and temp stays under 60 °C.

6a **adds** a condition check 6 never had — the clock assertion — and the clock is what actually
corrupts a timing measurement. Temperature only matters because it drops the clock. The amendment
also *restricts* scope and is *stricter per-run*, since every benchmark run re-verifies 5a/6a.

### ⚠️ A bug in my own acceptance test, which would have corrupted the benchmark

The first 10-min run returned **NOT CLEAN**. The cause was my criterion, not the board: it asserted
the ARM clock **exactly equalled** 1,400,000,000 Hz. The actual readings scatter **±2 kHz**, and
**two samples read ABOVE nominal** (1,400,002,000 Hz). A clock reading above nominal cannot be
throttling — that is `vcgencmd measure_clock` quantisation.

Replaced with **≥99% of nominal** (1,386,000,000 Hz), which sits ~7,000× above the observed jitter
and ~17× below the real 1400→1200 MHz thermal step, so it separates them by orders of magnitude.

**This mattered well beyond the acceptance test.** `pi_benchmark.py` used the identical check, so it
would have **spuriously discarded roughly 15% of all 216 benchmark runs** with no thermal event
having occurred. Caught because a 2 kHz "throttle" on a 1.4 GHz clock is not physically meaningful.

### Acceptance: PASS

| Check | Result |
|---|---|
| 5a live throttle bits across 10 min, 1 core | **none set** ✓ |
| 6a ARM clock | min 1,399,998,000 Hz vs floor 1,386,000,000 ✓ |
| Temperature | **max 50.5 °C**, mean 49.1 °C, bar 60 °C ✓ |
| Work completed | **24,433,000 inferences** |
| `CLEAN` | **True** |

Sticky `0x80000` is still set from the 4 Nov all-core run. Per §6a that is recorded, not a pass
condition, so it does not gate — the Pi was never rebooted and did not need to be.

### The benchmark: 216 artifacts, 24 cells, 0 discarded, 192 s

Both MLP arms × {fp32, prune ×4, prune_then_int8 ×4, ptq_int8, ptq_int8_io, qat_int8}, 9 artifacts
per cell (3 sources × 3 seeds). Single core, pinned, `num_threads=1`, board state read before and
after every artifact. **Every run accepted.** Post-run board 51.0 °C, clock nominal.

DecisionTree and LogisticRegression are **pass 2** — they are sklearn pickles and the Pi carries the
inference runtime only. Pass 1 is taken on the as-built minimal environment first, so the MLP
numbers cannot be contaminated by installing scikit-learn.

### Phase 2's pruning prediction CONFIRMED on hardware — 8 of 8 cells

Pruned artifacts are byte-for-byte the same **size** as their fp32 parent and now measure within
**0.12–0.43%** on per-flow latency — inside the 3% noise threshold at every level on both
architectures. Sparse weights are stored densely and dense kernels do identical work.

**Pruning on this pipeline is confirmed strictly a bad trade:** zero size saving, zero latency
saving, zero memory saving, while Phase 3 measured it costing 32 cells their Rule 6 passes.

### REFUTED #1 — int8 *does* help latency, on the big architecture only

`01_PI_AS_BUILT.md` §5 predicted "fp32-vs-int8 latency differences may be negligible."

| Arch | fp32 per-flow | int8 per-flow | ratio | invoke-only ratio |
|---|---|---|---|---|
| 128,64,32 | 32.58 µs | 27.21 µs | **0.835×** | **0.726×** |
| 32,16 | 21.44 µs | 21.30 µs | 0.994× | 0.979× |

On MLP(128,64,32) int8 is a real **17% per-flow / 27% invoke-only** win. On MLP(32,16) it is
nothing. **The same scale threshold as Phase 2's size finding, now in the time domain** — compression
only pays where the model is big enough for compute to matter, and the right-sized model for this
six-feature task is not.

### REFUTED #2 — memory cannot separate the variants at all

§5 predicted size *and memory* would be the separating metrics. Size separates. **Memory does not.**
All 24 cells sit in **42,767–43,682 kB** — a 2.14% spread. The Python + numpy + LiteRT baseline is
~42 MB against a largest model of 48 kB: **the interpreter is ~892× the thing it interprets.**

**And the differences that do appear are not model-attributable — my measurement is confounded**,
which I verified rather than assumed: `32,16 ptq_int8` is 0.6 kB *smaller* on disk than its fp32
sibling yet shows **594 kB MORE** peak RSS, a sign a real size effect cannot have. Cause: each
artifact runs in a child forked from a parent whose footprint grows as it accumulates records, so
`VmHWM` inherits parent state at fork time, and RSS drifts with run order. I also tested an
activation-arena explanation (batch-1024 activations) and it **fails** on the small architecture, so
it is not claimed.

The baseline-dominance conclusion is untouched by the confound and is the one reported. A clean
per-model figure needs RSS sampled across interpreter construction in a fresh process — a pass 2
refinement, not a reason to re-run pass 1, since it cannot move an 892× ratio.

### REFUTED #3 — the int8 *deployment* artifact is the worst per-flow choice, and not because of int8

`ptq_int8_io` — the int8-in/int8-out export built specifically for the Pi — measured **4.9× (128,64,32)
and 7.1× (32,16) slower per flow** than its float-I/O sibling. But its `invoke()` is *faster* and its
batched throughput is the *best of any variant*, so the cost cannot be the model.
`probe_int8io_overhead.py` isolates it:

| Step | µs |
|---|---|
| client-side quantize, numpy (as benchmarked) | 78.91 |
| client-side quantize, scalar Python | **23.49** |
| client-side quantize, buffered numpy | 75.62 |
| client-side dequantize | 26.93 |
| **the inference itself** | **26.20** |
| **float-I/O sibling, whole per-flow call** | **26.88** |

The conversion costs **4.0× the inference** as implemented and still **1.9×** at best. The float-I/O
graph does the *same* quantization internally for **0.68 µs** — so doing it in Python costs **156×
more than letting the graph do it.**

**Deployment recommendation: for per-flow inference ship the float-I/O int8 artifact, not int8-I/O.**
Same int8 arithmetic, same size class, conversion free inside the graph. int8-I/O only wins
**batched**, where the conversion amortises — and there it is the fastest variant measured.

Sub-finding: **numpy is 3.4× slower than plain Python arithmetic here.** At 6 features, numpy's
~20 µs per-call overhead dominates completely.

**The 4.9× figure is implementation-attributable, not intrinsic, and the cost table says so.** It is
reported as measured because a deployment written the obvious way would pay it, but it must never be
quoted as "int8 is slower."

### Cost vs accuracy — the join Phase 5 needs

`results_pi_cost_table.md` §3 puts every hardware cell beside its Phase 3 accuracy result. Verdicts fall
out mechanically: all 8 `prune` cells are **"no hardware gain"**; `ptq_int8`/`qat_int8` on the big
arch are **"trade-off"** (saves 27–32 kB, costs cross-network); several `32,16` int8 cells come out
**"free"** under the conservative floor. QAT is the best artifact on size (16.3 kB, 0.332×) at the
same latency as PTQ.

### Caveat carried into pass 2

Latency here used **random normal** inputs, which is sound for an MLP because dense matmuls are
data-independent. **DecisionTree traversal depth is data-dependent**, so pass 2 must use real flow
data from the frozen pools, not synthetic input.

**Affects:** `PI_SETUP.md` §6a (new); `Phase 4/00_INDEX.md` (status, rule renumbering, pass-2
exception); new `Phase 4/scripts/{stage_pi_subset.py, pi_benchmark.py, pi_cost_table.py,
probe_int8io_overhead.py, pi_bench_manifest.json, results_pi_benchmark_mlp.json,
results_pi_cost_table.json, results_pi_cost_table.md, results_int8io_overhead.json,
results_acceptance_1core_10min.json}`; `pi_thermal_profile.py` (clock tolerance). No frozen data
touched; no Phase 1/2/3 artifact modified.

---

## 2026-11-04 (later) — Heatsinks don't help, but it doesn't matter: single-core REAL inference runs thermally CLEAN. Phase 4 is unblocked — no fan needed.

Two heatsinks were fitted and the all-core test re-run; then the test itself was questioned, which is
where the answer turned out to be. New `Phase 4/scripts/pi_thermal_profile.py`; data in
`results_thermal_1core.json`.

### Heatsinks: no measurable benefit

| | All-core, bare (earlier today) | All-core, **heatsinks fitted** |
|---|---|---|
| Throttle onset | 30 s | **45 s** |
| Clock under load | 1200 MHz | **1200 MHz** |
| Plateau | 65.0–65.5 °C | **69.8–70.9 °C** |

Fifteen seconds of delay, and a *higher* plateau. Part of that is a 3.2 °C warmer starting ambient
(46.7 °C idle vs 43.5 °C), but after allowing for it the heatsinks are neutral at best. Small passive
sinks in still air move little heat; adhesive-pad contact quality is worth checking, since poor
contact can make a sink act as an insulator.

### The real finding: my acceptance test is harsher than Phase 4's workload

`pi_acceptance.py` burns **all four cores** — the PI_SETUP.md §6 worst case. But **Phase 4's workload
is single-threaded TFLite inference** (1 thread, XNNPACK), and §4d already prescribes pinning the
benchmark to one core with `taskset`. So the real workload was measured directly: the **actual int8
deployment artifact from the Phase 2 zoo**
(`keras_mlp_128-64-32_Bot-IoT_s7-11-0__ptq-int8-io.tflite`), one core, one interpreter thread,
6 minutes.

| | All-core stress | **Single-core real inference** |
|---|---|---|
| Plateau | 69.8–70.9 °C | **51.5 °C** (max 52.1, mean 51.29) |
| ARM clock | 1200 MHz | **1,400,000,000 Hz held throughout** |
| Live throttle bit | set from t=45 s | **never set** |
| Headroom to the 60 °C soft limit | −10 °C | **+8.5 °C** |
| Verdict | NOT CLEAN | **CLEAN** |

Flat at 51.5 °C from t=60 s to t=360 s. **14,592,500 inferences completed.**

**Consequence: Phase 4 is NOT blocked and needs no cooling purchase.** It proceeds under a
documented **single-core, `taskset`-pinned protocol**, with the already-mandatory per-run
`get_throttled` / `measure_temp` logging as the guard. Multi-core or multi-threaded benchmarking is
**out of scope** — it throttles, and the throttling would masquerade as a compression effect.

### A free preliminary throughput figure — treat as provisional

14,592,500 inferences in 360 s on one core = **≈40,500 inferences/sec**, i.e. **≈24.7 µs per full
per-flow call**. Against the 26 Sep smoke test's **~14 µs for `invoke()` alone**, that implies
**~10 µs of Python-side overhead per call** — directly confirming the smoke test's own caveat that
per-flow latency is overhead-dominated on a model this small. **This is batch-1 and unbatched**, so
it is a floor, not the Phase 4 number: batching is what turns throughput into a model measurement
rather than an overhead measurement.

### Procedural finding: the sticky throttle bit

`get_throttled` reported `0x80000` ("soft temperature limit **has occurred** since boot") throughout
the single-core run — carried over from the earlier failed all-core test, with no reboot since
(uptime 5 h 15 m at the time). **It clears only on reboot.** So:

- **The formal acceptance run must reboot first**, or check 5 can never read `0x0` however good the
  cooling is.
- `pi_thermal_profile.py` therefore splits **live bits (`0x000F`)** from **sticky history
  (`0x000F0000`)** and additionally asserts the **ARM clock holds nominal** — the clock being the
  thing that actually corrupts a benchmark. `pi_acceptance.py` should be updated the same way before
  the formal re-run.

### Environment note

`"INFO: Created TensorFlow Lite XNNPACK delegate for CPU"` appeared as expected, confirming the
delegate is active by default — which is why it must be recorded with every benchmark.

**Affects:** new `Phase 4/scripts/pi_thermal_profile.py`, `Phase 4/scripts/results_thermal_1core.json`;
`Phase 4/00_INDEX.md`, `01_PI_AS_BUILT.md`; `PI_SETUP.md` §6; `implementation_plan.md` risk register;
`PROJECT_STATUS.html`. **No Phase 4 benchmark run yet** — the formal acceptance re-run (post-reboot)
comes first.

---

## 2026-11-04 — Acceptance checks 5 and 6 RUN and both FAIL — thermal, not electrical. Clock measured dropping 1.4 → 1.2 GHz. Cooling required before any benchmark.

The two outstanding acceptance checks were run end to end. New
`Phase 4/scripts/pi_acceptance.py`; raw data in `Phase 4/scripts/results_pi_acceptance.json`
(40 samples over 10 minutes).

**Run directly from the AIO — no laptop needed.** `edi-pi` is now on the home Wi-Fi at
**192.168.0.163**, same subnet as the AIO, with working SSH key login from this machine. The
"Pi and project on different networks" risk is closed; `scp` from `G:\` to the Pi works directly.

### Result: both checks FAIL, and the cause is unambiguous

| Check | Bar | Measured | Verdict |
|---|---|---|---|
| 5 — `get_throttled` = `0x0` throughout sustained load | `0x0` at every sample | `0x0` → `0x80008` from t=30 s onward | **FAIL** |
| 6 — temperature below the soft-throttle point under load | < 60 °C | **max 65.5 °C, mean 62.76 °C** | **FAIL** |

**Decoded throttle bits — only two ever appeared:** `0x8` (soft temperature limit active now) and
`0x80000` (soft temperature limit has occurred since boot).

### The power supply is definitively fine — this is the important negative result

**No undervoltage bit (`0x1`) and no since-boot undervoltage bit (`0x10000`) appeared at any point**,
across a full 10-minute all-core load on top of 1 h 20 m of uptime. Core voltage steady at 1.3150 V.

`PI_SETUP.md` §4a calls an inadequate PSU *"the most common cause of bad Pi benchmarks"* and it was
the leading suspect. **It is ruled out.** The failure is purely thermal, so the fix is cooling, not a
new power supply.

### Thermal curve, and the measured consequence

| Elapsed | Temp | State |
|---|---|---|
| idle (before load) | 43.5 °C | `0x0` |
| 15 s | 57.5 °C | `0x0` |
| **30 s** | **59.6 °C** | **`0x80008` — soft limit engages** |
| 45–180 s | 60.1 → 62.8 °C | throttled |
| 300–585 s | 63.4 → **65.0–65.5 °C (plateau)** | throttled |

The board **stabilises at ~65 °C** — comfortably below the ~80–85 °C hard limit, so nothing is at
risk of damage. It is simply clock-limited.

**And here is why that cannot be ignored:** ARM clock measured
**1,400,000,000 Hz at t=0 → 1,199,998,000 Hz at t=585 s — a 14.3% reduction.** The CPU is 14% slower
at the end of a ten-minute run than at the start.

That is exactly the corruption mechanism `PI_SETUP.md` §4b describes: *"untracked throttling produces
exactly the pattern you are trying to detect — later variants appearing slower — and it would look
like a real compression effect."* Benchmarking in this state would manufacture a fake compression
effect of roughly the size the study is trying to measure.

### What is needed

**Cooling, before any Phase 4 benchmark.** The requirement is modest and quantified: steady state
must drop from ~65 °C to below 60 °C, i.e. **about 6 °C of headroom**.

- An adhesive heatsink set typically buys 5–10 °C on a Pi 3 — **plausibly sufficient, but marginal**
  against a 6 °C requirement.
- A small fan (or fan case) removes the doubt entirely.

Given that a second failed attempt costs another cycle and the calendar has no buffer left,
**a fan is the recommendation** rather than passive alone.

### Environment re-verified after 5½ weeks

Board, OS (Debian 13 trixie), kernel `6.18.50+rpt-rpi-v8`, aarch64, boot target `multi-user.target`,
`ai-edge-litert` 2.2.0 and numpy 2.5.3 all match the 26 Sep as-built record. 723 MiB available,
consistent with the ~730 MiB Phase 4 budget. Governor and core voltage captured in the results JSON.

**Affects:** new `Phase 4/scripts/pi_acceptance.py` and
`Phase 4/scripts/results_pi_acceptance.json`; `Phase 4/00_INDEX.md` and `01_PI_AS_BUILT.md`
(acceptance status); `PI_SETUP.md` §6 (checklist); `implementation_plan.md` (network-split risk
closed, thermal risk now measured). **No Phase 4 benchmark has been run and none should be until
cooling is fitted and this test re-run clean.**

---

## 2026-11-04 — Pi setup log merged into DOCUMENTATION; five `PI_SETUP.md` assumptions superseded; one documented size figure corrected

The Pi was built on **26 Sep 2026** from the HP laptop while the AIO PC was in repair, and the log
was kept locally with a closing item to *"merge this log into DOCUMENTATION when the AIO is back."*
The AIO is back; this is that merge. New `Phase 4/01_PI_AS_BUILT.md` is the as-built record of
record.

**Phase 4 ran out of order, and that was correct.** With the AIO unavailable no other phase could
proceed, and the Pi work de-risked the toolchain — the failure most likely to surface late.

### What was built

Pi 3 B+, hostname `edi-pi`, headless SSH key login, **Debian 13 (trixie) 64-bit / aarch64**, Python
3.13.5, `apt full-upgrade` done, desktop disabled (`graphical.target` → `multi-user.target`, freeing
**233 MiB** → **734 MiB available** against a ~730 MiB Phase 4 budget), inference runtime
**`ai-edge-litert` 2.2.0** in `~/edi-venv`. Idle 43.5 °C, `get_throttled` = `0x0`.

### int8 toolchain smoke test — PASSED

Throwaway MLP 9→(128,64,32)→1 with **random weights**, converted on the laptop (TF 2.21.0) to
full-integer int8 (**int8 in/out**), run on the Pi under `ai-edge-litert` 2.2.0. Max abs output
difference vs fp32-on-laptop **0.0016**; **`invoke()` ≈ 14 µs**, 1 thread, XNNPACK. **No op-version
errors — laptop converter → Pi runtime is compatible.** This closes the Pi-toolchain risk in the
plan's §7 risk register.

**What it does not establish:** anything about accuracy. Random weights hold outputs near 0.5, the
flattest part of the sigmoid; real models saturate, which is precisely where the Phase 1 MDE pilot
measured int8 calibration drift. Recorded explicitly so the smoke test is never cited as evidence
that int8 is accuracy-neutral.

### Five `PI_SETUP.md` §5 assumptions superseded — none breaks anything

| Planned (23 Aug) | As built (26 Sep) |
|---|---|
| Raspberry Pi OS **Lite**, **Bookworm** | **trixie (Debian 13)**, **desktop** edition, then desktop disabled |
| Python **3.11** | Python **3.13.5** |
| `tflite-runtime` **2.14.0** | **`ai-edge-litert` 2.2.0** |
| "Lite is not optional on 1 GB" | Resolved by `multi-user.target`, verified by measurement (233 MiB freed) |
| int8 MLP(128,64,32) = **11.4 KB** | **16,400 bytes (16.0 KB)** measured |

**`PI_SETUP.md` §5 trap 2 predicted the runtime substitution exactly** — *"If you end up on a newer OS
with Python 3.12+, no wheel exists — use `ai-edge-litert` instead."* The document anticipated its own
obsolescence on this point and the fallback worked. 64-bit/aarch64 was essential and was honoured
(LiteRT ships no 32-bit ARM wheels).

### A documented size figure corrected

`PI_SETUP.md` §3's table lists int8 MLP(128,64,32) as **11.4 KB**. That is `11,649 params × 1 byte` —
a **weights-only** figure. The measured `.tflite` is **16,400 bytes (16.0 KB)**; the extra **4,751
bytes (+41%)** is flatbuffer/metadata overhead. **The fp32 `.tflite` was not measured**, so the
table's "34.1 KB saved by int8" is *not* contradicted — overhead appears in both files and largely
cancels in the difference — but that savings figure now stands on one measured and one computed
number. Flagged in place in `PI_SETUP.md` §3 rather than silently edited. **Consequence: Phase 2's
accounting table must report measured on-disk bytes**, which its criterion 5 already requires.

### Acceptance test: 4 of 6, two genuinely outstanding

Points 1–4 pass (2 and 3 reworded against the as-built stack; intent unchanged). **Points 5 and 6 are
outstanding** — `get_throttled` is `0x0` at **idle only**; the 10-minute stress loop has not been run,
and the heatsink/thermal-under-load check is unevidenced (only idle 43.5 °C recorded). **These are the
two checks that protect every Phase 4 number**: a B+ soft-throttles near 60 °C, and untracked
throttling produces exactly the downward drift Phase 4 would otherwise attribute to compression.
First Phase 4 deliverable.

### A conversion-config discrepancy found while merging — affects Phase 2

The smoke test used **int8 input/output** (full-integer). The Phase 1 MDE pilot used
`Optimize.DEFAULT` + representative dataset with **float32 input/output**. **Different numerics; must
not be conflated** — doing so would break Phase 2's acceptance criterion 3 and silently alter every
accuracy figure. Resolution written into `Phase 2/01_COMPRESSION_SWEEP_SPEC.md` §3a: export **both**
from the same parent — `__ptq-int8` (float I/O) is the **accuracy** artifact Phase 3 consumes and
criterion 3 checks; `__ptq-int8-io` (int8 I/O) is the **deployment** artifact Phase 4 ships, because
it removes the Python-side float→int conversion the smoke test found dominates per-flow latency. Both
must agree on predicted class for a fixed batch on-device; disagreement is itself a reportable finding.

### Plan changes (→ v2.6)

- **Phase 4 timing protocol revised on smoke-test evidence:** time the **full per-flow call** as
  primary, report **`invoke()`-only separately**, and expect fp32-vs-int8 *latency* differences to be
  negligible — **size and memory are the metrics most likely to separate variants.** Batching is
  mandatory, not an optimisation.
- **Record with every run:** boot target, delegate (XNNPACK on by default), `num_threads`.
- **Calendar re-anchored to actual dates, scope unchanged.** The week-14 buffer is gone.
- **Risk register:** Pi-toolchain risk **closed**; three risks opened — **no project backup** (the
  whole project exists only on the AIO's `G:\`, just back from repair), Pi/project **network split**
  (Pi was on a phone hotspot; a 4 Nov sweep of the AIO's subnet found no Pi), and the two outstanding
  acceptance checks.

**Affects:** new `Phase 4/{00_INDEX.md, 01_PI_AS_BUILT.md, 07_CHANGELOG.md, scripts/, evidence/}`;
`PI_SETUP.md` (§header, §3 table, §5 banner, §6 checklist — corrected in place as a live protocol
doc); `implementation_plan.md` (v2.5 → **v2.6**: §1 state table, §5 Phase 4, §6 calendar, §7 risks);
`Phase 2/01_COMPRESSION_SWEEP_SPEC.md` §3a. No measurement invalidated; no frozen data touched.
