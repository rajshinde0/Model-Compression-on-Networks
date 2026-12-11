# Implementation Plan of Action — v2.7

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Version:** 2.7 · 5 Nov 2026 · **supersedes v2.6 (4 Nov)**, v2.5 (7 Sep), v2.4 (7 Sep), v2.3 (6 Sep), v2.2
(24 Aug), v2.1 (23 Aug), v2.0 (23 Aug) and v1.0 (13 Aug 2026), archived as
`implementation_plan_v1_superseded.md`.

**v2.7 (5 Nov)** records that **Phases 2, 3 and 4 are complete** (Phase 4 except power) and adds
**§5a, the security axis** — the evaluation dimension required by the October mid-sem review, which
v2.6 did not mention at all. It also re-points Phase 5 at three inputs rather than two, because the
security axis does **not** follow the project's cross-network pattern and so cannot be folded into
the Phase 3 narrative.

**v2.6 (4 Nov)** folds in the as-built Raspberry Pi record (`Phase 4/01_PI_AS_BUILT.md`, built
26 Sep): revises the Phase 4 timing protocol on smoke-test evidence (full per-flow call primary,
`invoke()`-only secondary; size and memory expected to separate variants rather than latency), adds
delegate/thread/boot-target recording, re-anchors the calendar to actual dates with **scope
unchanged**, closes the Pi-toolchain risk, and opens three new risks — **no project backup**,
Pi/project network split, and the two outstanding Pi acceptance checks.
**v2.5** raised the source-calibrated threshold to co-primary and added the calibration-vs-capacity
labelling rule to the Phase 3 metric policy (§5). **v2.4** retired the Panel 2
divergence-as-primary-contribution claim (`Phase 1/05_PANEL2_DECISION.md`).
See `Phase 1/07_CHANGELOG.md` and `Phase 4/07_CHANGELOG.md` for the entries.
**Deployment target:** Raspberry Pi 3 (1 GB) as an edge gateway / aggregation node — inference and measurement on-device; training off-device.
**Deadline:** first week of December 2026. **14 working weeks from 24 Aug.**

> **Why v2 exists.** v1 assumed a symmetric two-dataset design — train on A test on B, train on B test on A.
> Phase 0 tested that exhaustively (8 datasets, 50 valid directions) and it does not exist: **zero pairs
> transfer in both directions**, for a structural reason documented in `DOCUMENTATION/Phase 0/08` §2.4.
> The guide selected **Option B** (transfer-panel study) on 23 Aug. Every "both directions" and "2×2"
> clause in v1 is dead. This document replaces them.

---

## 1. Current state — 5 Nov 2026

| | |
|---|---|
| **Phase 0** | ✅ **COMPLETE** — Gate 1 partial pass, scope approved, datasets frozen at **v2.0** (v1.0 withdrawn — Rule 2 violation, see `Phase 0/11`) |
| **Gate 1** | ✅ Passed (partial): degraded-but-real transfer confirmed; symmetric design refuted |
| **Scope decision** | ✅ Option B approved by guide, 23 Aug |
| **Aligned dataset deliverable** | ✅ `DOCUMENTATION/Phase 0/frozen/` **v2.1-2026-09-06** (v2.0 preserved as backup; v1.0 withdrawn) — 8 source pools + 8 target pools + manifest |
| **Preprocessing contract** | ✅ `Phase 0/06` — binding (Rule 12 added 6 Sep — D1/D2/D3) |
| **Gate 2** | ✅ **PASS, at the floor** (6 Sep) — 4 of 7 directions, 3 in Panel 1. Population is **4**, down from the probe's 6. See §2. |
| **Phase 1** | ✅ harness, 3 model families, architecture sweep, Gate 2 all complete 6 Sep — see `Phase 1/07_CHANGELOG.md` |
| **Phase 2** | ✅ **COMPLETE** (4 Nov) — 783 variants, **6/6 acceptance criteria**. Pruning yields zero size reduction; int8 saving measured at 27.45 KB; QAT smallest; DT `ccp_alpha` the only family where compression shrinks anything. See `Phase 2/07_CHANGELOG.md` |
| **Phase 3** | ✅ **COMPLETE** (4 Nov) — 1,687 records → 116 cells, **70 NULL**. Decomposition overturns the naive reading: of 46 detectable cells 41 "narrowed the gap" but **only 4 survive a conservative floor, all DecisionTree `ccp_alpha`**. **No surviving MLP evidence.** See `Phase 3/07_CHANGELOG.md` |
| **Phase 4** | ✅ **COMPLETE except power** (5 Nov) — 279 artifact-runs across two passes, **0 discarded**; acceptance PASSES on a clean register. Power needs an inline USB meter. See `Phase 4/07_CHANGELOG.md` |
| **Security axis** | ✅ **COMPLETE** (5 Nov) — threat model, margin analysis and evasion sweep all done, 6/6 criteria on both measurements. Folded into Phase 5 by the trade-off join. See §5a |
| **Phase 5** | ◐ **IN PROGRESS** (5 Nov) — trade-off, decision rule, **paper skeleton and limitations section** all built and verified (`results_tradeoff.md`, `01_PAPER_SKELETON.md`, `02_LIMITATIONS.md`, `verify_phase5_docs.py` 38/38). **Outstanding: the paper's prose, and the dashboard + demo rehearsal** |
| **Pi hardware** | ✅ **SECURED AND BUILT** (26 Sep) — Pi 3 B+, hostname `edi-pi`, headless SSH, desktop disabled (~730 MiB free), `ai-edge-litert` 2.2.0, **int8 toolchain smoke test passed**. 4 of 6 acceptance checks done; **stress-loop + thermal outstanding.** See `Phase 4/01_PI_AS_BUILT.md` |
| **Phase 2** | ⬜ **Specified 4 Nov** (`Phase 2/01_COMPRESSION_SWEEP_SPEC.md`) — full scope, 273-artifact zoo, ~1–2 h compute. One open decision: the DecisionTree compression path |
| **Backup** | ❌ **NONE.** The whole project exists only on the AIO's `G:\`, which has just returned from repair. Single point of failure — see §7 |

### What Phase 0 established

- **8 datasets acquired and tested**, 28 pairings, **50 valid transfer directions**, 2 tree model families,
  3 seeds, bootstrap CIs.
- **9 directions transfer under trees, 7 under a neural network, 6 under both. 0 pairs transfer both ways.**
- All 41 failures reduce to exactly 3 mechanisms: target has no benign class (12), concept inversion (18),
  the ranking survives but the threshold does not — a calibration failure, not a transfer failure (11).
- **Gate 2 probe (23 Aug): 6 of the 9 survive a change of model family.** Of the 3 that do not,
  **only one is a real model-class effect** (`IoT-23 → NF-CIC2018`, where both smooth models rank
  backwards while a tree scores ROC 0.894). On the other two, logistic regression beats every other
  model — the MLP was the failure, not the transfer. See `Phase 0/11`.
- **A dataset-provenance error was caught and corrected** — the v1.0 TON_IoT freeze used 2 of 23
  shards and overstated benign traffic 3.7×. Rebuilt as v2.0; the whole matrix re-measured.

---

## 2. The study population

**FROZEN at Gate 2, 6 Sep 2026 — 4 directions, down from the 6-direction Phase 0 candidate set.**
Gate 2 ran on `frozen/` v2.1 with the model families Phase 1 actually specifies (DecisionTree, Keras
MLP, logistic regression — **not** RandomForest, which had carried one Phase 0 direction). Result:
PASS, at the floor (4 of 7 evaluated directions, 3 in Panel 1). See `Phase 1/07_CHANGELOG.md`, 6 Sep,
for the full per-family table and why `NF-BoT-IoT → NF-CIC2018` dropped out (a genuine RandomForest-
vs-DecisionTree effect, not a bug — see that entry for the isolation test).

| # | Source → Target | DT F1 | Best smooth F1 (family) | Baseline | Panel | Type |
|---|---|---|---|---|---|---|
| 1 | Bot-IoT → IoT-23 | 0.727 | 0.537 (MLP 128,64,32) | 0.469 | 1 | **IoT → IoT** |
| 2 | Bot-IoT → TON_IoT | 0.626 | 0.549 (MLP 32,16) | 0.491 | 1 | **IoT → IoT** |
| 3 | NF-BoT-IoT → NF-ToN-IoT | 0.592 | 0.527 (MLP 32,16) | 0.390 | 1 | **IoT → IoT** |
| 4 | NF-ToN-IoT → NF-CIC2018 | 0.553 | 0.643 (MLP 64,32) | 0.468 | 2 | IoT → enterprise |

**Dropped at Gate 2** (evaluated, did not clear the restated criterion — DecisionTree AND ≥1 smooth
family, both at the fixed 0.5 headline threshold):

| Source → Target | DT | Smooth | Note |
|---|---|---|---|
| NF-BoT-IoT → NF-CIC2018 | fail (0.482, was RF-carried in Phase 0) | fail (best MLP 0.485) | Ranking intact (ROC ≈0.80); rescued by the source-calibrated *secondary* threshold, but that's not the headline per the pre-registered policy. Candidate for a follow-up calibration experiment. |
| UNSW-NB15 → NF-ToN-IoT | PASS (0.4856, ROC 0.609) | fail — all 3 MLPs rank backwards (ROC 0.481/0.438/0.424, all <0.5) despite clearing the F1 bar | Model-class failure, not marginality: Rule 6 rejects an F1 pass with an inverted ranking. Not recoverable by calibration — a backwards ranking has no threshold fix. Full evidence: `Phase 1/07_CHANGELOG.md` Error #2. |
| NF-BoT-IoT → NF-UNSW (candidate, item 5.3) | fail (0.093) | fail (best MLP 0.273) | Fails outright under corrected v2.1 data — no longer a borderline call. |

**Sources trained:** Bot-IoT, UNSW-NB15, NF-BoT-IoT, NF-ToN-IoT — 4 training runs, 10 NN seeds ×
3 architectures + 3 seeds for DT/LR. **Targets evaluated:** IoT-23, TON_IoT, NF-ToN-IoT, NF-CIC2018,
NF-UNSW. Full per-seed data: `Phase 1/scripts/results_phase1_matrix.json` (396 records).

### Pre-registered analysis split — fixed 23 Aug, before any compression result exists; population sizes updated 6 Sep post-Gate-2

| Panel | Directions | Targets | Target benign % | Role |
|---|---|---|---|---|
| **Panel 1** | 3 | IoT-23, TON_IoT, NF-ToN-IoT | 3.9 – 49.1% | **carries the headline claim** |
| **Panel 2** | 1 | NF-CIC2018 | 88.0% | single benign-heavy-target observation, reported descriptively |

**Decided (Option A), 6 Sep 2026 — see `Phase 1/05_PANEL2_DECISION.md`:** the split stays exactly as
pre-registered; Panel 2 is demoted from "robustness check" to a single descriptive observation, since
n=1 cannot support a robustness-check inference. `NF-BoT-IoT → NF-CIC2018` is not re-admitted to
restore n=2, and the panels are not merged — both rejected alternatives, reasoning in the decision
record.

### Framing — strengthened by the population shrinking, worth confirming with the guide

**3 of the 4** directions are now IoT → IoT (`Bot-IoT → IoT-23`, `Bot-IoT → TON_IoT`,
`NF-BoT-IoT → NF-ToN-IoT`) — a *higher* fraction than the original 6-direction population (3 of 6),
because the direction that dropped out was an enterprise-target one. The recommendation is
unchanged and now easier to defend: **lead with the three IoT→IoT directions**, present
`NF-ToN-IoT → NF-CIC2018` as the sole enterprise-target check. Confirm with the guide before Phase 5
writing starts — this is also where the guide needs to hear that the population moved from 9 → 6 → 4
across two corrections, both self-found and both logged.

---

## 3. Guiding principles (revised)

1. **Gate before you parallelize.** Gate 1 is passed. **Gate 2 gates Phase 2** — Member C does not scope
   the compression zoo until the study population is frozen.
2. **The research finding is hardware-independent.** The Pi adds real deployment cost; it does not change
   the finding.
3. **Curves, not points.** Every compression result is a sweep across levels, over ≥5 seeds, mean ± std,
   **reported per panel**. One number is not a result.
4. **Metric discipline.** Macro-F1 headline, **always with the trivial baseline AND ROC-AUC**
   (`Phase 0/06` Rule 6). Rule 6 has caught four false positives so far. Raw accuracy is never a headline.
5. **Report seed spread, not just the mean.** Cross-network NN variance reaches std 0.29. A mean without a
   spread is misleading here.
6. **Disclose, don't hide.** The zero-two-way result, the 5-of-9 model-family sensitivity, the panel split,
   and the IoT/enterprise mix all go in the paper as findings and limitations — not omitted.

---

## 4. Team ownership

| Owner | Workstream | Responsibility |
|---|---|---|
| Member A | Data + alignment | ✅ Phase 0 delivered. Now: maintain `frozen/`, enforce `06`, amend docs |
| Member B | Modelling + baselines | Phase 1 harness, **Gate 2**, Phase 3 cross-evaluation |
| Member C | Compression | PTQ / QAT / pruning sweep, model zoo, size & FLOPs accounting |
| Member D | Deployment + analysis + paper | Pi setup, on-device measurement, dashboard, write-up |

---

## 5. Phases

### Phase 0 — Feasibility gate ✅ COMPLETE

Delivered: 8 aligned datasets, 50-direction transfer matrix, 3-mechanism failure taxonomy, 11-rule
preprocessing contract, shared loader `edi_data.py`, frozen versioned datasets + manifest,
11 documents in `DOCUMENTATION/Phase 0/`.

---

### Phase 1 — Baseline models + **GATE 2**
**Weeks 1–3 (24 Aug – 13 Sep). Owner: Member B.**

- Build the reusable evaluation harness: given a model and a test set → macro-F1, balanced accuracy,
  precision, recall, **trivial baseline, ROC-AUC**, and per-seed spread. Phase 3 reuses this unchanged.
- Train **three** model families on each of the 4 sources:
  1. **DecisionTree** — axis-aligned partition
  2. **Small Keras MLP** — smooth non-linear (Keras, not scikit-learn: Phase 2 needs QAT and Phase 4
     needs TFLite; sklearn supports neither)
  3. **Logistic regression** — smooth *linear*. **Added 23 Aug.** Best transferer on two directions
     (ROC 0.918 / 0.911, beating both trees and the MLP); a better edge model for a Pi 3 than either
     alternative (a few dozen weights, trivially quantised); and it gives the which-survives map a
     third structurally distinct point. ~half a day. See `Phase 0/11` §7.
- **Architecture sweep** on the MLP — at least 3 sizes. The probe used an untuned (32,16).
  **Select on two criteria, not one:** transfer accuracy *and* compressibility range. MLP(32,16) is
  865 parameters — int8 saves 2.5 KB, which no instrument can measure. Include **MLP(128,64,32)**
  (11,649 params; int8 saves 34 KB) as a candidate so Phases 2–4 have something to measure.
  See `DOCUMENTATION/PI_SETUP.md` §3.
- **10 seeds** for the NN (raised from ≥5 on 24 Aug), and **report the spread, never the mean alone**.
- **Paired design is mandatory.** Every compression variant in Phase 2 must derive from the *same*
  base model per seed, and Phase 3 reports `gap(compressed_s) − gap(fp32_s)` **per seed**, not the
  difference of two independent means. The seed-driven component cancels. This is impossible to
  retrofit — the harness must emit **unaggregated per-seed output** from day one (see below).
- **Harness output contract.** Per run, emit: the seed triple (sample/split/model), a base-model
  identifier, per-seed metrics **unaggregated**, the raw score vector (or a sufficient statistic for
  post-hoc thresholding), the target's attack-type distribution (Rule 8), and the data version tag.
  **Aggregation happens in the analysis layer, never in the harness.**
- **Threshold policy, fixed now because Phase 3 reuses the harness unchanged. Strengthened 7 Sep on
  measured evidence — see the calibration-drift finding below:**
  (a) report **ROC-AUC gap as a co-headline** alongside macro-F1 gap — ROC-AUC is threshold-free, so
  the divergence between the two curves *is* the calibration signal, measured for free;
  (b) headline threshold stays at 0.5, stated explicitly;
  (c) **the source-validation-calibrated threshold is CO-PRIMARY, not a secondary column**
  (raised 7 Sep) — chosen on a held-out split of the *source*, never the target. **Macro-F1 at a
  fixed 0.5 threshold is not sufficient on its own as the Phase 3 headline.** All three — fixed-0.5
  macro-F1, ROC-AUC, and source-calibrated-threshold macro-F1 — are reported together for every
  compression variant;
  (d) **mandatory labelling rule.** Any compression result where **ROC-AUC is flat but fixed-threshold
  macro-F1 moves must be labelled a *calibration* effect, not a *capacity* effect.** The two are not
  interchangeable: a calibration effect means the model still ranks attacks above benign as well as it
  did, and only the position of the 0.5 cut has shifted; a capacity effect means the model has
  genuinely lost discriminative power. Reporting the first as the second would overstate compression's
  cost — and this is the same mechanism as Phase 0 failure **Mechanism 3** (`PHASE0_TEAM_REFERENCE.md`
  §5: ranking survives, threshold does not), now appearing in *compression* rather than in *transfer*.

- **Calibration-drift evidence — observed cleanly on 1 of 4 directions. Do not generalise beyond
  this.** The 7 Sep MDE pilot (`Phase 1/scripts/results_mde_pilot.json`, `results_gate_check.json`)
  measured fp32→int8 on all 4 frozen directions, 10 seeds each, `keras_mlp(128,64,32)`:
  - **`Bot-IoT → IoT-23` — clean calibration drift.** macro-F1 moves +0.1998 (over 3× that
    direction's own paired MDE) while ROC-AUC is flat (+0.0008); predicted-positive rate falls
    99.4% → 95.8% as the output distribution de-saturates. Ranking essentially unchanged, threshold
    placement entirely changed. This is the case the labelling rule in (d) exists for.
  - **`Bot-IoT → TON_IoT` — mixed, not clean.** Detectable (ΔF1 +0.0480 vs MDE 0.0186) but ROC-AUC
    *also* moves (+0.0197), so part of the gain is a genuine ranking change. It must **not** be
    reported as a calibration-only effect.
  - **`NF-ToN-IoT → NF-CIC2018` and `NF-BoT-IoT → NF-ToN-IoT` — no detectable compression effect at
    all** at n=10; both sit below their own paired MDE. The gate check confirms both are robust,
    well-above-baseline models on every seed for both fp32 and int8 — **these are real nulls, not
    degenerate models agreeing at the floor.** The calibration-drift interpretation does not apply to
    them, because there is no effect to interpret.

  **So: the labelling rule is adopted as policy on the strength of 1 clean case out of 4, plus 1
  mixed case — not because the pattern is general.** It is cheap insurance against misreading a
  result, and Phase 3 would have no way to recover the distinction after the fact if it were not
  recorded per variant from the start.
- **Measurement resolution — measured directly on all 4 frozen directions, 7 Sep, not assumed.**
  The paired MDE (the quantity Phase 3 actually reports, `d_gap` per seed) varies too widely across
  directions to state as one figure — see `Phase 1/scripts/results_mde_pilot.json` / `.md` for the
  current per-direction numbers, and `Phase 1/07_CHANGELOG.md` 7 Sep for the method and the finding
  that pairing **substantially reduces variance on some directions and shows no measurable benefit on
  others** (2 of 4 each way). Note the wording: ratios near 1.0 mean *no measurable benefit*, not
  "pairing hurts" — an sd estimated from n=10 carries roughly ±40% sampling error, so 0.92–0.93× is
  not distinguishable from 1.00×. The practical consequence is unchanged: **pairing cannot be assumed
  to work, and a uniform seed budget across directions is not safe.** **Neither earlier figure (the bootstrap-CI "~0.01" nor the
  6-direction sklearn-probe "~0.019/0.013") is current — do not quote either, and do not restate the
  pilot's numbers here either: they are re-measured whenever the pilot re-runs, and this line has
  already gone stale once from doing exactly that.**
- Record same-network and cross-network performance for all candidate directions.

**Deliverable:** uncompressed transfer table + same-network references + the harness.

> ### 🚪 GATE 2 — freeze the study population (end week 3)
> **Pass criterion (restated 6 Sep 2026 — item 1.6):** ≥4 directions clear
> `macro-F1 > baseline + 0.02` **and** `ROC-AUC > 0.55` under **DecisionTree AND at least one smooth
> family (Keras MLP or logistic regression)**, with ≥2 in Panel 1.
>
> This replaces the "at least two of three families" wording. That version was strictly looser than
> the original 2-of-2 bar it silently replaced on 23 Aug — it could be satisfied by MLP + logistic
> regression agreeing with each other while DecisionTree fails, which never tests whether transfer
> survives a change of function class at all (the axis the study's own headline finding, §6 of
> `PHASE0_TEAM_REFERENCE.md`, says matters most). Requiring the tree to agree with at least one smooth
> model closes that loophole and restores the original intent. Record which families pass which
> directions regardless — that table *is* the pre-compression which-survives result.
>
> **Pre-registered decision rule for `NF-BoT-IoT → NF-UNSW` (item 5.3):** this candidate is admitted
> to the study population under **exactly the same criterion above — no exception for passing under a
> single family.** It does not get in because it would help reach the count of 4. If it does qualify,
> it is assigned to **Panel 2, not Panel 1** — NF-UNSW is 96.02% benign, far outside Panel 1's IoT
> target-balance range (3.6–36%) and structurally closer to NF-CIC2018's 88% benign regime that
> defines Panel 2. This rule is fixed now, before Gate 2 produces the number that would otherwise
> tempt a post-hoc call.
>
> **If 4–7 directions pass:** proceed as planned.
> **If fewer than 4 pass:** stop and escalate. Fall back to the 2 strongest directions plus a same-network
> compression study — still a complete project (see §8).
>
> **Nothing downstream starts until this reports.**

---

### Phase 2 — Compression sweep
**Weeks 4–6 (14 Sep – 4 Oct). Owner: Member C. Blocked on Gate 2.**

- Post-training int8 quantization, quantization-aware training, and pruning at 20 / 40 / 60 / 80% sparsity.
- Model zoo: every (source × **family**(3) × technique × level) variant, saved and versioned.
- **LR compresses differently** — weight quantization only; no pruning sparsity grid, no QAT. Record
  that asymmetry rather than forcing an equivalent grid.
- Per variant: model size (KB), parameter count, FLOPs/MACs.
- **Drive the whole sweep from one config file.** ~150 NN training runs — this is not a manual job.

**Deliverable:** compressed model zoo + compression accounting table.

---

### Phase 3 — Cross-evaluation of compressed models
**Weeks 7–8 (5 Oct – 18 Oct). Owner: Members B + C.**

- Every variant back through the Phase 1 harness, unchanged.
- Per variant: same-network F1, cross-network F1, gap = same − cross, per direction.
- **Gap-vs-compression curves, reported separately for Panel 1 and Panel 2.**
- The **which-survives map**: which family × technique retains cross-network generalization and which
  collapses. With 6 directions × 3 families this is a map, not an anecdote — and Gate 2 already
  supplies the *pre-compression* row of that map for free.
- **Also report:** seed spread per cell, and whether compression changes the *stability* of transfer as
  well as its level. The Phase 0 probe found a 14× same-vs-cross instability ratio before compression —
  whether compression widens or narrows that is an open question and a cheap one to answer.

**Deliverable:** gap-vs-compression curves (both panels) + which-survives map. **Core research result.**

---

### Phase 4 — Pi deployment and hardware measurement
**Owner: Member D. Depends on Phase 2 zoo + working Pi.**

> **The Pi is built and the toolchain is proven.** Imaged 26 Sep 2026; the int8 smoke test passed
> (laptop TF 2.21.0 converter → Pi `ai-edge-litert` 2.2.0 runtime, no op-version errors). As-built
> record, including five superseded `PI_SETUP.md` §5 assumptions: **`Phase 4/01_PI_AS_BUILT.md`**.
> **Two acceptance checks remain outstanding** — the 10-minute stress loop with `get_throttled`, and
> heatsink/thermal under load. Both must clear before any benchmark is trusted.

- Per compression level on real hardware: **throughput (flows/sec, primary)**, per-inference latency
  (secondary), memory footprint, power draw.
- **Timing protocol, revised 4 Nov on smoke-test evidence.** The measured `invoke()` cost is **~14 µs**
  for MLP(128,64,32) — so per-flow latency will be dominated by **Python-side overhead** (input
  quantization, `set_tensor`/`get_tensor`), not by the model. Therefore:
  **(a)** time the **full per-flow call** as primary and report **`invoke()`-only separately**;
  **(b)** batching (already required above) is what makes throughput a model measurement rather than
  an overhead measurement — it is mandatory, not an optimisation;
  **(c)** expect **fp32-vs-int8 latency differences to be negligible**. **Model size and memory are
  the resource metrics most likely to separate variants** — weight them accordingly in the Phase 5
  decision rule rather than assuming latency will do the work.
- **Record with every run:** boot target (`multi-user.target`), delegate (**XNNPACK is on by default**
  in LiteRT), and `num_threads`. An unrecorded delegate or thread-count change silently shifts every
  timing. Memory budget as built: **~730 MiB** available with the desktop disabled.
- **Do not read the smoke test as evidence int8 is accuracy-neutral.** Its 0.0016 output difference
  came from random weights sitting near 0.5 — the flattest part of the sigmoid. Real models saturate,
  which is exactly where the Phase 1 MDE pilot measured int8 **calibration drift** (predicted-positive
  rate 99.4% → 95.8% on `Bot-IoT → IoT-23`). Accuracy comes from Phase 3, never from the Pi.
- **Throughput, not latency, is the headline.** Batch N flows per `invoke()` so interpreter overhead
  (~20–100 µs) is amortised rather than dominating an ~865-MAC model. It is also the operationally
  correct metric — an IDS gateway either keeps up with the arrival rate or it does not, and the Pi 3's
  ~300 Mbps usable network gives a defensible threshold for the Phase 5 decision rule.
- **Power as sustained-load-minus-idle**, never per inference: 60 s idle baseline, 60 s loop, delta,
  3 repeats, mean ± std. If the delta sits inside the meter's noise floor, say so and fall back to the
  FLOPs/size proxy — an honest limitation beats an unresolvable number.
- **Measurement hygiene is mandatory.** Record `vcgencmd get_throttled` (must be `0x0`) and
  `vcgencmd measure_temp` with every window; discard any run that throttled. Untracked throttling
  produces exactly the pattern being looked for and would read as a real compression effect.
- Cross-check against Phase 2 FLOPs estimates — Pi numbers primary, FLOPs secondary proxy.
- Streamlit dashboard **running on the Pi**: same-F1 / cross-F1 / gap / model size, driven by compression
  selection, **with a panel toggle**.

**Deployment scope — do not deploy all ~150 variants.** Deploy the endpoint models (fp32 and
most-compressed) for all 4 sources, plus the full sweep for the 2–3 directions carrying the headline.
That secures real hardware numbers without a 150-model deployment.

**Deliverable:** Pi cost table (latency / memory / power × compression level) + dashboard on the Pi.

---

### Phase 5 — Analysis, decision rule, paper
**Weeks 11–13 (2 Nov – 22 Nov). Owner: Member D lead, all hands.**

- Combine **three** inputs into the central trade-off per compression level: Phase 3
  (generalization lost), Phase 4 (real cost saved) and **the security axis (robustness lost, §5a)**.
  The third is **not** a restatement of the first — it does not follow the cross-network pattern,
  and merging them would misreport both.
- Derive the decision rule: how far each model type compresses before cross-network reliability drops
  below an acceptable threshold.
- Finalise dashboard; rehearse the live demo on the Pi.
- Write the paper. Fold in Hooker (2019) on compression and disparate impact under distribution shift.

**Deliverable:** decision rule + Pi dashboard + paper draft + presentation.

---

### Week 14 (23 Nov – 29 Nov) — buffer, final review, submission prep.

---

## 5a. The security axis — required by the October mid-sem review

**Not a phase.** One extra evaluation dimension that folds into the Phase 5 write-up. Lives in
`DOCUMENTATION/Security/`, because the threat model spans Phases 0–4 and belongs to none of them.
**Reuses the existing harness and zoo — no new data, no retraining.**

**Ordering: threat model → margin analysis → evasion sweep.** Margins run *before* the evasion
experiment because sweeping a perturbation budget ε *is* measuring distance to the decision
boundary, so measuring margins first makes the evasion budget grid **derived from data rather than
guessed**. This is the same role the Phase 1 MDE pilot played for Phase 3. It also front-loads the
defensible deliverable: margin analysis simulates no attack, so it is immune to the "your attack is
unrealistic" objection the evasion experiment must answer.

| Step | Status |
|---|---|
| 0 · threat model spanning Phases 0–4 | ✅ `Security/01_THREAT_MODEL.md` |
| 1a · pre-registered margin spec | ✅ `Security/02_MARGIN_SPEC.md` |
| 2 · margin measurement | ✅ **354/354 variants, 5,192 records, 6/6 acceptance criteria** |
| 1b · evasion spec | ✅ `Security/03_EVASION_SPEC.md` |
| 3 · evasion sweep | ✅ **354/354 variants, 19,234 records, 6/6 acceptance criteria** |
| 4 · fold into Phase 5 | ✅ closed by the Phase 5 trade-off join |

### The threat model in one paragraph

Only **3 of the 6 aligned features are attacker-controllable, and only upward** — `duration`,
`src_bytes`, `src_pkts`. `dst_bytes` and `dst_pkts` are the victim's responses; `proto` is the
attack's own transport. The manipulation space is therefore a 3-dimensional upward cone, small
enough to enumerate exhaustively and defend, which is what the realistic-attack literature demands.
The adversary is **black-box with no feedback** — the deployment scores flows offline, so there is
no oracle to query.

### ⚠️ Binding: the evasion budget grid is FROZEN

**`[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`** — derived by `02_MARGIN_SPEC.md` §6's pre-registered rule
from 372,736 pooled fp32 flows. **It must not be re-derived after evasion results are seen.** The
rule, not the numbers, was registered in advance; changing it now would void the pre-registration.

### What step 2 found, and why it does not simply extend Phase 3

- **`ccp_alpha` destroys DecisionTree evasion-robustness** — on `Bot-IoT` cross-network the fraction
  of attack flows no in-cone budget can flip falls **99.6% → 0.0%**, at **66× the conservative
  floor**. Pre-registered primary hypothesis, confirmed.
- **But the gap runs the other way.** All 3 established `d_unreach_gap` cells are **positive**:
  compression weakened these models **more on their own network** than on the unseen one. **The
  cross-network pattern that defines this project does not reproduce in the evasion domain.**
- **Consequence for Phase 5, and it is a scoping decision not a presentational one:** Phase 3's
  penalty is about **discrimination on natural traffic**; the security result is about **adversarial
  reachability**. They are separate failure modes. The write-up must report them as two findings,
  not merge them into one narrative about "compression hurting cross-network performance."
- **The deployment-preferred family is the least evasion-robust.** fp32 unreachable: LR **71.5%**,
  DT **52.8%**, MLP **28.3–28.5%**. Phase 4 measured that same MLP as ~33× faster per flow.
  **Speed, compressibility and evasion-robustness do not point at the same model.**

---

## 6. Calendar

**Re-anchored 4 Nov 2026. Dates only — no scope removed.** The original calendar below became
counterfactual: Phase 1 finished *early* (Gate 2 on 6 Sep against a 13 Sep target), then the AIO PC
went in for repair, during which Pi setup proceeded on the laptop (26 Sep) and nothing else could.

| Phase | Originally planned | **Actual / re-anchored** | Status |
|---|---|---|---|
| Phase 0 — feasibility gate | 13–23 Aug | 13–23 Aug | ✅ complete |
| Phase 1 — baselines + **Gate 2** | 24 Aug – 13 Sep | **6 Sep — a week early** | ✅ complete |
| Pi build + smoke test | week 1 (by 30 Aug) | **26 Sep** (laptop, during AIO repair) | ✅ 4 of 6 checks |
| — | — | *AIO in repair; project on hold* | — |
| **Phase 2** — compression sweep + zoo | 14 Sep – 4 Oct | **4–10 Nov** | ⬜ specified, ~1–2 h compute |
| **Phase 3** — cross-eval, curves, map | 5–18 Oct | **11–16 Nov** | ⬜ |
| **Phase 4** — Pi measurement + dashboard | 19 Oct – 1 Nov | **17–23 Nov** | ⬜ 2 acceptance checks first |
| **Phase 5** — decision rule, paper, demo | 2–22 Nov | **24 Nov – 1 Dec** | ⬜ |
| Buffer · review · submission prep | 23–29 Nov | **— none left** | ⚠️ |
| **Deadline** | 1–7 Dec | **1–7 Dec** | unchanged |

⚠️ **The week-14 buffer is gone.** Full scope is retained by explicit decision (4 Nov), and it is
achievable on compute grounds — Phase 2 is ~1–2 hours of compute, Phase 3 reuses the harness
unchanged, and the Pi toolchain is already proven. What has no slack left is **calendar**, not
compute: any phase that overruns now eats Phase 5's write-up time directly. The MVP fallback in §8
is the release valve if that happens — and the Phase 0/1 findings in it are already secured.

**Pi hardware is secured** (Raspberry Pi 3, 1 GB, borrowed) — the one dependency with an
uncontrollable delivery time is closed. It must still be **imaged and acceptance-tested by end of
week 8 (18 Oct)**; do it in week 1 while it is cheap. Only the PSU (5 V/2.5 A), a heatsink and a fresh
Class 10 SD card may still need buying — all cheap and locally available. Full protocol:
`DOCUMENTATION/PI_SETUP.md`.

---

## 7. Risk register

| Risk | Trigger | Fallback |
|---|---|---|
| **Gate 2 fails (<4 directions survive)** | End week 3 | Drop to the 2 strongest directions + a same-network compression study. Still complete — see §8. Decide within week 3; do not drift. |
| Keras NN performs worse than the sklearn probe | Phase 1 | Architecture sweep is already scoped, and there are now **three** families — losing the MLP does not lose the study. Report it as a which-survives finding. |
| **CLOSED, 6 Sep — near-miss-ROC screen was 0 for 2 as a Gate 2 predictor.** Originally: "fragile panel members drop out at Gate 2" — `Bot-IoT → TON_IoT` and `UNSW-NB15 → NF-ToN-IoT` clear the 0.55 ROC bar by <0.02 on Phase 0's v2.0/RF data. | Resolved at Gate 2 | Neither outcome matched the hypothesis. `Bot-IoT → TON_IoT` **survived comfortably** — all 3 MLP architectures clear ROC 0.63–0.64, nowhere near a near-miss. `UNSW-NB15 → NF-ToN-IoT` **dropped**, but not from a marginal ROC creeping below 0.55 — its smooth models rank backwards outright (ROC 0.42–0.48, well under 0.5), an unrelated model-class failure (see the results table above and `07_CHANGELOG.md` Error #2). The screen flagged the right two directions for scrutiny but predicted the wrong mechanism for both. Second screen in this project found not to track outcome — alongside Rule 9 (`06_PREPROCESSING_CONTRACT.md`), which was downgraded 23 Aug for the same reason. |
| Compression behaves differently per model family | Phase 3 | Expected, not a risk — this is the which-survives map and the reason three families exist. |
| A family won't compress (accuracy cliff) | int8 collapses the NN | This *is* a finding. Report it; do not force it. |
| Which-survives map shows no differentiation | Phase 3 | Uniform degradation is still a result. Primary finding (curves + decision rule) stands; drop the map to secondary. |
| **CLOSED, 6 Sep — Panel 2 divergence is no longer an available finding.** Originally: "Panel 1 and Panel 2 diverge — not a risk, this is the best available outcome, write it up as a primary contribution." | Resolved by Gate 2 | Panel 2 dropped to n=1 at Gate 2 (`NF-BoT-IoT → NF-CIC2018` failed under all three families). A single direction cannot "diverge" from another panel in any statistically supportable sense. See `Phase 1/05_PANEL2_DECISION.md` (Option A): the split stays, Panel 2 is demoted to a descriptive single-observation, and this claim is withdrawn as a lost contribution, not an omission. |
| ~~Pi toolchain / measurement issues~~ | — | ✅ **LARGELY CLOSED 26 Sep** — laptop TF 2.21.0 → Pi `ai-edge-litert` 2.2.0 verified end to end with an int8 MLP(128,64,32), no op-version errors. This was the failure most likely to surface late. FLOPs/size proxies remain the backstop for *power* only. |
| **No backup of the project** | **NOW** | ❗ The entire project exists only on the AIO's `G:\`, a machine just returned from repair. 144 trained models, the frozen datasets, every result JSON and the whole documentation set. **Copy to the laptop and to cloud storage today** — this is the one risk whose realisation cannot be recovered by working harder. Noted in the Pi setup log's own closing item. |
| ~~Pi and project are on different networks~~ | — | ✅ **CLOSED 4 Nov.** `edi-pi` is on the home Wi-Fi, same subnet as the AIO (reach it by mDNS as `edi-pi.local` — the DHCP address is not stable), and **SSH key login works directly from the AIO** — verified by running the acceptance test from this machine. The laptop is no longer needed as an intermediary for Phase 4; `scp` straight from `G:\` to the Pi works. |
| ✅ **CLOSED 4 Nov — Pi thermal throttling, resolved by re-scoping the benchmark to its real workload** | Measured | **All-core** load throttles hard (soft limit at 59.6 °C in 30 s; **clock 1.4 → 1.2 GHz**; plateau 65 °C bare, ~70 °C with heatsinks — **heatsinks gave no measurable benefit**). **But Phase 4's workload is single-threaded inference**, and measured with the real int8 artifact it runs **CLEAN: 51.5 °C plateau, 1,400,000,000 Hz held, zero live throttle bits, +8.5 °C headroom.** **No cooling purchase required.** Phase 4 proceeds **single-core, `taskset`-pinned, `num_threads=1`** — multi-threaded benchmarking is out of scope because its throttling would masquerade as a compression effect. Power supply separately cleared (no undervoltage bit at any point). Data: `Phase 4/scripts/results_thermal_1core.json`, `results_pi_acceptance.json`. |
| **Sticky throttle bit blocks the formal acceptance check** | Before the formal re-run | `get_throttled` retains `0x80000` ("has occurred since boot") from the failed all-core test and **clears only on reboot** — so acceptance check 5 cannot read `0x0` until the Pi is rebooted, regardless of cooling. Reboot, then re-run. Live bits (`0x000F`) must be read separately from sticky history, and the **ARM clock holding nominal** is the assertion that actually protects a benchmark. |
| ~~Pi hardware arrives late~~ | — | ✅ **CLOSED 23 Aug** — Pi 3 (1 GB) borrowed and in hand. |
| **Model too small for compression to be measurable** | Phase 1 architecture choice | MLP(32,16) is 865 params; int8 saves 2.5 KB against ~20–100 µs of interpreter overhead — unmeasurable on *any* Pi. Select the architecture on compressibility range as well as accuracy (`PI_SETUP.md` §3). If it is still too small, report throughput + FLOPs/size proxies and state the limitation. |
| Pi under-voltage or thermal throttling corrupts measurements | Phase 4 | 5 V/2.5 A PSU + heatsink. Log `get_throttled` and `measure_temp` per window; discard throttled runs. Verified in the week-1 acceptance test. |
| Streamlit will not run in 1 GB | Phase 4 | Dashboard reads precomputed Phase 3 results only — never trains, never sweeps on load. Add zram/swap. Rehearse the demo on the Pi twice. |
| Timeline slips | Any phase overruns | Protect Phase 1/Gate 2, Phase 3, and endpoint Pi deployment. Trim compression levels or seeds before cutting a phase. |

---

## 8. Minimum viable project

If everything runs late, the smallest defensible deliverable is:

> Gate 1 passed + **the zero-two-way structural finding** + **the model-family-dependence finding** + baseline gap on ≥2 directions + a coarse
> compression sweep + full and most-compressed models measured on the Pi + the decision-rule framing.

That alone is a complete, honest project. Note that the Phase 0 negative results — zero two-way transfer
across 50 directions, the three-mechanism failure taxonomy, and the model-family dependence of transfer itself — are
**already secured and already publishable**, independent of anything Phases 2–5 produce. The project
cannot now fail to have a contribution.

Everything beyond the MVP — fine-grained sweep, full which-survives map, the stability-under-compression
analysis, live demo polish — is upside.

---

## 9. Document map

| Need | Location |
|---|---|
| **Every decision, why, and its outcome** | `DOCUMENTATION/00_PROJECT_RECORD.md` |
| Everything Phase 0 | `DOCUMENTATION/Phase 0/00_INDEX.md` |
| **The security axis — status and what not to re-litigate** | `DOCUMENTATION/Security/CONTINUE_HERE.md` |
| **The adversary, and what each phase does not guarantee** | `DOCUMENTATION/Security/01_THREAT_MODEL.md` |
| What to tell a reviewer | `Phase 0/08_GUIDE_BRIEFING.md` + `evidence/guide_briefing.html` |
| Approved scope + conditions | `Phase 0/09_OPTION_B_SCOPE.md` |
| Why the population is 6 not 9, and why each failure happened | `Phase 0/11_CORRECTION_AND_FAILURE_DIAGNOSIS.md` + `evidence/failure_diagnosis.html` |
| **Rules all code must follow** | `Phase 0/06_PREPROCESSING_CONTRACT.md` — **binding** |
| The data to train on | `Phase 0/frozen/` + `MANIFEST.json` |
| Pi specs, setup, measurement protocol | `DOCUMENTATION/PI_SETUP.md` |
| What changed and when | `Phase 0/07_CHANGELOG.md` |
