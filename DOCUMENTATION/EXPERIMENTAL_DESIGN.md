# Experimental Design — the 2×2, and what runs on which machine

**Written:** 4 November 2026 · **Status:** reference. Read this when returning to the project after a
gap, or when explaining the study to anyone.

This document answers two questions that are easy to lose track of:

1. **What is actually being compared** — the 2×2 of compressed/uncompressed × same-network/cross-network.
2. **What hardware is actually needed** — specifically, whether a GPU is required (it is not).

Every number below is quoted from a results file and is traceable. Where a figure appears here and
in a `results_*.json`, **the results file wins.**

---

## 1. The research question

> Compression costs some accuracy on the network a model was trained on. **Does it cost
> disproportionately more on a network the model has never seen?**

If yes, every paper reporting only same-network compression results understates the real-world cost
of deploying a compressed IDS at the edge.

---

## 1.1 What a "model" actually contains — in plain terms

*Added 5 Nov 2026. Read this before §2 if the word "model" is doing unexamined work. Every number
below was read off the actual artifacts on disk, not from memory.*

**A model here is just a file full of numbers.** Not a program, not a database. Numbers that encode
one rule: *given a network connection, is it an attack or not?*

Each connection is described by **6 facts** (`proto`, `duration`, `src_bytes`, `dst_bytes`,
`src_pkts`, `dst_pkts`). The model turns those 6 facts into one answer. The three model families in
this study are three different **shapes** of rule.

### Logistic regression — a scorecard

A points system. Protocol is TCP? **+2.52 points.** Many bytes sent? **−1.79.** Many packets
received? **−3.32.** Add the points up; high total means attack.

**The model is literally those point values** — 9 of them plus a starting score, and the scaler's
18 numbers. That is the whole **1,529-byte** file.

*This is why int8 quantization made the LR file **bigger** (1,529 → 1,677 B): the stored scale and
zero-point cost more than 9 compressed numbers save.*

### DecisionTree — a flowchart of yes/no questions

```
Were fewer than 184 bytes sent?
├─ YES → Is the protocol TCP?  ── YES → ATTACK
└─ NO  → Did it last under 60.8 seconds?  ── ...
```

Ask a question, follow the branch, ask another, land on an answer. The `Bot-IoT` seed-0 tree has
**67 nodes, 34 leaves, depth 8**. The model is the list of *which fact to check* and *what number to
compare it against*. **6,676 bytes.**

### Keras MLP — many scorecards stacked in layers

Take the scorecard idea and stack it: **128** scorecards read the 6 facts, **64** read those 128
outputs, **32** read those 64, and **1** gives the final answer.

```
9 inputs → 128 → 64 → 32 → 1
weights: 9×128 + 128×64 + 64×32 + 32×1 = 11,424
biases:  128 + 64 + 32 + 1             =    225
TOTAL                                  = 11,649 numbers
```

Four weight matrices and four bias vectors. Nothing else. **That is why this file is 49,096 bytes
and the logistic regression is 1,529** — 11,649 numbers versus 10. The MLP(32,16) arm is the same
shape with **865** numbers.

### So what is "compression"?

**Storing the same numbers less precisely.** Like writing ₹2.5 instead of ₹2.5203 — shorter, slightly
less exact.

- Normally each number occupies **4 bytes** (float32).
- **int8** squeezes each into **1 byte**, plus one `scale` and one `zero_point` per tensor. The real
  value is recovered as `(stored_int8 − zero_point) × scale`. Measured on a real artifact:
  `scale = 0.105631, zero_point = −84`.
- 11,649 numbers × 4 bytes → × 1 byte, so the weights shrink ~4× (49,096 → 20,976 B on disk).

**That is the entire mechanism.** No magic — rounding, so the numbers take less room. The project's
whole question is whether that rounding costs more on a network the model has never seen.

### Two results this explanation makes obvious

**Why pruning saved zero bytes (Phase 2, confirmed on hardware in Phase 4).** Pruning sets some
weights to zero. **A zero still occupies its slot** — like writing "0.00" rather than leaving the
line blank. Same file size, same dense matrix multiply, same latency. Pruning is an *accuracy*
intervention here, never a size one.

**Why `ccp_alpha` made the tree so easy to evade (Security step 3).** That 67-node tree splits on:
`duration` **14** times, `src_bytes` **5**, `src_pkts` **5**, `proto` 4, `dst_bytes` 4, `dst_pkts`
1 — **33 split nodes, of which 24 test the three features an attacker controls**
(`01_THREAT_MODEL.md` §4). `ccp_alpha` deletes nodes. Delete enough of those 24 and almost nothing
stands between an attack flow and a "benign" verdict — which is why evasion went **0.4% → 100%**
rather than drifting slightly.

---

## 2. The 2×2 is ONE model, scored four ways — not four models

This is the part that is easy to misread. The two axes are **not** two sets of independently trained
models.

### Axis 1 — compressed vs uncompressed: a parent and its derivative

For each (source, seed) there is **one fp32 parent**, trained once. Every compressed variant is
**derived from that exact parent** — post-training quantization, or pruning followed by fine-tuning
from the parent's weights. No compressed model is independently trained.

This is deliberate, and it is called the **paired design**: because parent and child share a seed and
a starting point, the seed-to-seed noise that dominates cross-network behaviour largely cancels when
you subtract them. It cannot be retrofitted — which is why the harness records a
`base_model_id` on every single variant from day one.

### Axis 2 — same-network vs cross-network: one model, two test sets

The *same trained model* is scored on two different test sets:

| | Trained on | Tested on |
|---|---|---|
| **Same-network** | source's training split | the source's **held-out** split — never seen in training, deduplicated (Rule 3a) |
| **Cross-network** | *the same* training split | the **target's entire pool** — natural distribution, never deduplicated (Rule 3b) |

In code that is two calls on one model:

```python
h.evaluate(tm, 'Bot-IoT', same_network=True)   # same-network  -> source holdout
h.evaluate(tm, 'IoT-23')                        # cross-network -> target pool
```

**Note the asymmetry, and that it is intentional:** the same-network test set is deduplicated and the
cross-network one is not. Both are individually correct (Rule 3a prevents leakage across a *split*;
Rule 3b preserves a target's natural class balance), but it means the headline gap differences two
differently-built test sets. That is a stated limitation, not an oversight — see
`Phase 1/01_IMPROVEMENT_BACKLOG.md` §1.7.

### So: 1 parent × 2 compression states × 2 test sets = 4 numbers per seed per direction

## 2.1 The third axis — the 2×2×2 added by the security work

*Added after the October mid-sem review. Measured in `DOCUMENTATION/Security/`; steps 0–3 complete.*

The 2×2 above scores a model on **natural traffic**. The security axis adds a third dimension:
**clean vs attacked**, where "attacked" means an adversary has padded their own attack flows inside
the feasible cone of `Security/01_THREAT_MODEL.md` §4 (`duration`, `src_bytes`, `src_pkts`, upward
only — the only three of the six features an attacker controls).

```
1 parent × {uncompressed, compressed} × {seen, unseen} × {clean, attacked} = 8 numbers
```

The attacked axis is measured as **evasion rate** = the share of attacks the model *correctly
caught* that an attacker can then slip past. A flow the model already missed needs no evasion and is
excluded, so the metric is not inflated by class balance.

### The results, averaged over seeds and perturbation directions

| Family | | seen | unseen | change vs uncompressed |
|---|---|---|---|---|
| **DecisionTree** | uncompressed | 50.6% | 45.6% | — |
| | `ccp` 0.4 | 69.8% | 48.1% | seen **+19.2** · unseen +2.5 |
| | `ccp` 0.6 | **82.9%** | **92.8%** | seen **+32.3** · unseen **+47.2** |
| | `ccp` 0.8 | 83.0% | 78.9% | seen **+32.4** · unseen **+33.3** |
| **MLP(128,64,32)** | uncompressed | 71.6% | 67.9% | — |
| | int8 PTQ | 71.5% | 67.5% | −0.1 · −0.4 — **nothing** |
| | int8 QAT | 77.9% | 51.2% | seen +6.3 · unseen **−16.7** |
| | prune 80% | 82.0% | 50.2% | seen +10.3 · unseen **−17.8** |
| **MLP(32,16)** | uncompressed | 74.5% | 59.3% | — |
| | int8 PTQ | 74.0% | 58.2% | −0.5 · −1.2 — **nothing** |
| | prune 80% | 76.2% | 47.9% | seen +1.7 · unseen **−11.4** |
| **LogisticRegression** | uncompressed | 32.0% | 25.7% | — |
| | int8 weights | 32.0% | 25.7% | **−0.0 · +0.0 — exactly nothing** |

### Three readings, and the second one matters most

**1. The robustness effect is a DecisionTree phenomenon.** 11 of 12 established cells are DT. The
MLP's PTQ int8 — the variant a deployment would actually ship — moves robustness by 0.1–0.4 points,
i.e. nothing. LogisticRegression moves by exactly zero, which §1.1 explains: int8 on 9 coefficients
changes nothing worth measuring.

**2. ⚠️ The cross-network direction REVERSES under attack.** For the MLP, compression makes it
*harder* to evade on the unseen network (−17.8 pts) while *easier* on the familiar one (+10.3 pts).
Formally, **7 of 7 established gap cells, across two independent measurements (margin and evasion),
say the model's OWN network was hurt more.** Phase 3 found compression costs more on an unseen
network for clean accuracy; under attack the opposite holds.

**So "compression hurts cross-network performance" is too crude a claim.** Compression hurts
*discrimination on natural traffic* cross-network, and hurts *adversarial robustness*
same-network. Two different failure modes. The write-up must separate them rather than blur them —
see §7.

**3. Family choice matters more than compression level.** LogisticRegression sits at 32%/26% and the
MLP at 72%/68% — **a 40-point spread before any compression is applied**, wider than anything
compression then does. And the MLP is the family Phase 4 measured as ~33× faster per flow and the
only one whose artifact compresses usefully. **Speed, compressibility and robustness point at three
different models.**

### A caveat that must travel with every number above

**40% of the underlying evasion curves are non-monotonic** — pushing a flow further can carry it
back *into* the attack region, so more perturbation is not strictly better for the attacker. A
consequence: every figure here is a **grid-dependent lower bound**, not a tight estimate. Two
reasonable budget grids disagreed by up to **0.60** on the same model and pool. Per-cell statistics
with noise floors, and the established/not-established calls, are in
`Security/scripts/results_evasion_summary.md` — not in this table.

---

## 3. Worked example — real measured numbers

`Bot-IoT → IoT-23`, **seed 0**, MLP(128,64,32), fp32 vs post-training int8.
All figures from `Phase 1/scripts/results_mde_pilot.json` and `results_gate_check.json`.

- Trained on Bot-IoT: 135,000 rows (of its 150,000-row source pool)
- Same-network test: Bot-IoT's held-out 15,000 rows
- Cross-network test: IoT-23's full 250,000-row target pool
- Trivial baseline on IoT-23: **0.4690**

| | Same-network macro-F1 | Cross-network macro-F1 | **Generalization gap** |
|---|---|---|---|
| **fp32** (uncompressed) | 0.7775 | 0.5148 | **0.2627** |
| **int8** (compressed) | 0.7700 | 0.7368 | **0.0332** |

Derived quantities — these are what Phase 3 reports:

| Quantity | Definition | Value |
|---|---|---|
| `d_same` | same(int8) − same(fp32) | **−0.0075** |
| `d_cross` | cross(int8) − cross(fp32) | **+0.2220** |
| **`d_gap`** | `d_same − d_cross` ≡ gap(int8) − gap(fp32) | **−0.2295** |

**`d_gap` is the whole research question in one number.** Positive means compression widened the
generalization gap — it cost more on the unseen network. Negative means it narrowed.

### ⚠️ And this example is exactly why ROC-AUC is co-primary

Here `d_gap` is **negative** — naively, "compression *improved* cross-network generalization by 0.22
macro-F1." That reading would be wrong.

Cross-network **ROC-AUC barely moved: 0.6749 → 0.6748.** The model's *ranking* of attack-vs-benign is
unchanged. What changed is where the fixed 0.5 threshold falls: the predicted-positive rate dropped
from **99.4% → 95.8%** as int8 de-saturated the output distribution. The model didn't get better at
discriminating; the cut-point happened to land in a better place on this particular target.

That is **calibration drift, not capacity change** — and it is the same mechanism as Phase 0's
failure Mechanism 3 (ranking survives, threshold doesn't), now appearing in compression instead of
transfer.

**Hence the metric policy** (`implementation_plan.md` §5): macro-F1 at a fixed 0.5 threshold is
**not sufficient alone**. Three co-primaries are reported together for every variant — fixed-0.5
macro-F1, **ROC-AUC**, and source-calibrated-threshold macro-F1 — and any result where ROC-AUC is
flat while fixed-threshold F1 moves **must be labelled a calibration effect, not a capacity effect.**

### One more reason per-direction care is needed

The paired noise floor varies **~33× across the four frozen directions** (paired MDE at n=10 ranges
0.0019 → 0.0636, `results_mde_pilot.json`). **Every result must be read against its own direction's
MDE**, never one project-wide threshold. On 2 of the 4 directions the int8 effect sits *below* that
direction's own noise floor — and the gate check confirmed those are robust, above-baseline models,
so those are **real nulls, not broken models.**

---

## 4. Scale: 4 directions × 10 seeds × 783 compressed variants

The frozen study population (Gate 2, 6 Sep) is **4 directions from 3 sources**:

| Direction | Source | Panel |
|---|---|---|
| Bot-IoT → IoT-23 | Bot-IoT | 1 |
| Bot-IoT → TON_IoT | Bot-IoT | 1 |
| NF-BoT-IoT → NF-ToN-IoT | NF-BoT-IoT | 1 |
| NF-ToN-IoT → NF-CIC2018 | NF-ToN-IoT | 2 |

Three model families — DecisionTree, Keras MLP, logistic regression — each compressed by the
technique appropriate to it (`Phase 2/01_COMPRESSION_SWEEP_SPEC.md`). The Phase 2 zoo holds
**783 variants across two MLP architectures**, of which **723 are accuracy-relevant** — the
`ptq_int8_io` exports are Phase 4 deployment artifacts, not accuracy ones, and Phase 3 excludes them.
Exact counts: `Phase 2/scripts/results_compression_accounting.json` **and**
`results_compression_accounting_mlp32.json` (the optional MLP(32,16) arm; both must be read).

### A direction is a test bed, not a result — how 4 becomes 116

Each direction carries a **full** set of results, because within it the design still varies model
family, compression technique, compression level and seed. One **cell** =
*direction × family × architecture × technique × level*, averaged over its seeds (10 for the MLPs,
3 for DecisionTree and logistic regression).

| Direction | Phase 3 cells | margin cells | evasion cells *(cross only)* | Panel |
|---|---|---|---|---|
| Bot-IoT → IoT-23 | 29 | 128 | 32 | 1 |
| Bot-IoT → TON_IoT | 29 | 128 | 32 | 1 |
| NF-BoT-IoT → NF-ToN-IoT | 29 | 128 | 32 | 1 |
| NF-ToN-IoT → NF-CIC2018 | 29 | 128 | 32 | **2** |
| **total** | **116** | **704** | **128 cross + 48 same = 176** | |

Perfectly even across directions, by construction — the same grid runs on every one.

**Why the evasion column does not sum naively (4 × 32 = 128, not 176).** The per-direction figure
counts **cross-network** cells only. Same-network cells belong to a **source**, not a direction, and
there are only 3 sources — so they add **3 × 16 = 48** on top, giving 176. Phase 3 avoids the
mismatch by folding its same-network side into the paired comparison instead of listing it as
separate cells. Both figures also count the two thresholds (fixed-0.5 and source-calibrated), so the
fixed-0.5 subset alone is half of each.

### ⚠️ 4 directions, but only 3 SOURCES — and this shapes the statistics

```
Bot-IoT     → IoT-23,  TON_IoT      <- two directions, ONE source
NF-BoT-IoT  → NF-ToN-IoT
NF-ToN-IoT  → NF-CIC2018
```

So there are **4 unseen-network measurements but only 3 seen-network ones**: `Bot-IoT`'s
own-network figure is *identical* in two directions, because it is the same trained model on the
same held-out split.

**This is why every comparison is paired against the variant's own fp32 parent at the same seed,
rather than averaging across directions.** Pairing inside a direction cancels the shared-source
structure out. Averaging across directions and then comparing would double-weight `Bot-IoT` on the
seen side, and the resulting "effect" would partly be that weighting. The same reasoning is why
`NF-ToN-IoT → NF-CIC2018` is reported as **Panel 2**: its target is 88% benign, so its class
balance is unlike the other three, and a result driven by that balance must not inflate the
headline.

---

## 5. What runs on which machine — and no, you do not need a GPU

| Machine | Does | Does **not** do |
|---|---|---|
| **AIO PC** (or the HP laptop) | **All** training (Phase 1), **all** compression (Phase 2), **all** accuracy evaluation (Phase 3) | — |
| **Raspberry Pi 3 B+** | **Inference only** — throughput, latency, memory, power (Phase 4) | **No training. No accuracy evaluation.** |
| **A GPU** | nothing | **not needed anywhere in this project** |

### Why no GPU — evidenced, not assumed

- **All 144 Phase 1 models were trained on CPU in 69 minutes total** — `4137s`,
  `Phase 1/scripts/train_phase1_run.log`.
- `Phase 1/scripts/results_environment.json` records `gpu_devices_visible: []`, `cpu_only: true`.
  The entire project to date has run CPU-only.
- Phase 2's compression sweep: **~12 s per QAT model, ~12 s per pruning fine-tune.**
- **MLP(128,64,32) is 11,649 parameters.** A small image classifier is millions; a language model is
  billions. At this scale a GPU would plausibly be *slower* — kernel-launch and host↔device transfer
  overhead would exceed the actual arithmetic.
- `CLAUDE.md`: **TF ≥ 2.11 has no native Windows GPU support.** A GPU machine would need WSL2 or
  Linux before the GPU did anything at all.
- The small architecture is a *deliberate consequence of the design*, not a limitation to spend money
  on: the cross-network alignment admits only six features, and a six-feature task needs very little
  capacity. See `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` §6.

**Conclusion: buying a GPU/gaming laptop would not speed this project up and is not required.**

### Why the Pi exists at all

The accuracy question and the cost question are **different questions**:

- **Phase 3, on the PC** — *does compression hurt cross-network generalization?* (the 2×2 above)
- **Phase 4, on the Pi** — *what does compression actually buy on a realistic constrained edge
  device?* (throughput, memory, power)

Both are needed to state the trade-off, which is the project's contribution. `PI_SETUP.md` §5:
*"Training happens off-device… The Pi only ever runs inference. Nothing about Phases 1–3 needs the
Pi."*

**And the Pi 3 is the right device, not a compromise.** `PI_SETUP.md` §2 argues it beats a Pi 5 here:
a faster board would make the compression differences vanish into timing noise, and a Pi 3 B+ *is*
the cheap, constrained box an IoT edge gateway actually is.

What the Pi receives is tiny — a **~20 KB** `.tflite` file and a few thousand feature rows. Measured
sizes: fp32 `.tflite` **49,096 B**, int8 **20,976 B** (`Phase 2/scripts/results_compression_accounting.json`).

---

## 6. Tasks, per phase

Scope from `implementation_plan.md` §5. Status verified against each phase's `00_INDEX.md` and
`07_CHANGELOG.md`. ✅ done · ⬜ ready · ⛔ blocked.

### Phase 0 — feasibility gate ✅ COMPLETE

| | Task | Evidence |
|---|---|---|
| ✅ | Acquire and align 8 datasets across 3 flow extractors | `Phase 0/01`, `02` |
| ✅ | Build the 50-direction transfer matrix, 3 model families, 3 seeds | `Phase 0/evidence/transfer_matrix_v2.html` |
| ✅ | Diagnose every failure into a mechanism | `Phase 0/11` |
| ✅ | Write the binding preprocessing contract | `Phase 0/06` — 12 rules |
| ✅ | Freeze a versioned dataset deliverable | `Phase 0/frozen/` + `MANIFEST.json` |

### Phase 1 — baselines + Gate 2 ✅ COMPLETE

| | Task | Evidence |
|---|---|---|
| ✅ | Task A — verify the frozen data reproduces on this machine | `results_baseline_check.json` |
| ✅ | Task B / D1 — re-sample NF-BoT-IoT, freeze v2.1, 4 acceptance criteria | `results_d1_verification.json` |
| ✅ | D2 / D3 — pre-register source-prior stratum + adequacy threshold | `Phase 0/06` Rule 12 |
| ✅ | Task C — build the reusable evaluation harness | `harness.py` |
| ✅ | Train 3 families × 4 sources; MLP architecture sweep; 10 NN seeds | `results_phase1_matrix.json` — 396 records |
| ✅ | **Gate 2 — freeze the study population** | `results_gate2_verdict.json` — **PASS at the floor** |
| ✅ | MDE pilot — measure the real paired noise floor | `results_mde_pilot.json` |
| ✅ | Gate check — confirm the nulls aren't degenerate models | `results_gate_check.json` |

### Phase 2 — compression sweep ✅ COMPLETE

| | Task | Evidence |
|---|---|---|
| ✅ | Spec + 6 acceptance criteria | `Phase 2/01_COMPRESSION_SWEEP_SPEC.md` |
| ✅ | Config-driven sweep driver | `compression_sweep.py` + `sweep_config.json` |
| ✅ | MLP(128,64,32): fp32 · PTQ · PTQ-int8-io · QAT · pruning ×4 · prune+int8 ×4 | 360 variants |
| ✅ | Logistic regression: int8 weight quantization | 18 variants |
| ✅ | DecisionTree: `ccp_alpha` cost-complexity pruning | 45 variants |
| ✅ | Compression accounting table, generated | `results_compression_accounting.md` |
| ✅ | **All six acceptance criteria verified** | `results_phase2_verification.json` — **6/6** |
| ✅ | Optional: the same grid on MLP(32,16) | `results_compression_accounting_mlp32.json` |

### Phase 3 — cross-evaluation ✅ COMPLETE (4 Nov 2026)

| | Task |
|---|---|
| ✅ | Push all **723** accuracy-relevant variants through the **unchanged** harness → **1,687 records, 0 skipped, 386 s** |
| ✅ | Per variant per direction: same-network F1, cross-network F1, `gap = same − cross` |
| ✅ | **Paired `d_gap`** against each variant's own fp32 sibling at the same seed |
| ✅ | Gap-vs-compression curves, **Panel 1 and Panel 2 separately** |
| ✅ | **The which-survives map** — family × technique × level |
| ✅ | Seed spread per cell as a hard column |
| ✅ | Does compression change transfer *stability* as well as its level? — **yes, it narrows it** |
| ✅ | Apply the calibration-vs-capacity labelling rule; read every effect against its **own cell's** noise floor |
| ✅ | Gate check: fp32 **TFLite** must reproduce Phase 1's fp32 **Keras** — **exact, diff `+0.000000`** |

**Deliverable:** curves + which-survives map — **delivered.** `Phase 3/scripts/results_phase3_summary.md`.
**This is the core research result; see §7 for what it says and for the trap in reading it.**

Two deviations from the plan, both recorded in `Phase 3/07_CHANGELOG.md`:
the source-calibrated-threshold metric is recorded **cross-network only** (same-network would fit and
test on the same rows), and `detectable` is judged against each cell's **own** `mde_cell` rather than
the Phase 1 pilot's per-direction MDE, which was measured for one family/technique and does not
transfer.

### Phase 4 — Pi hardware measurement ✅ COMPLETE except power (5 Nov 2026)

| | Task |
|---|---|
| ✅ | Pi built, desktop off, `ai-edge-litert` 2.2.0, int8 toolchain proven end to end |
| ✅ | Thermal characterisation — **single-core inference runs clean**; all-core stress does not |
| ✅ | Acceptance re-run under amended §6a criteria — **PASS**: 0 live throttle bits, 50.5 °C max, clock nominal, 24.4M inferences *(reboot proved unnecessary — §6a scores live bits, not sticky history)* |
| ✅ | Deployment subset picked and staged — **216 artifacts / 24 cells**, both MLP arms × every technique and level |
| ✅ | Benchmarked: per-flow (primary), `invoke()`-only, batched throughput at 1/32/256/1024, peak RSS, on-disk bytes — **0 of 216 discarded** |
| ⬜ | **Power** as sustained-load-minus-idle, 60 s × 3 — needs an inline USB meter; the only pass-1 metric not obtained |
| ✅ | **Pass 2** — scikit-learn 1.9.0 on the Pi, DecisionTree + LogisticRegression on **real flow data**, run in **both measurement orders** as a control — **126 artifact-runs, 0 discarded** |
| ✅ | PC-vs-Pi prediction equivalence verified before trusting pass 2 — **DecisionTree bit-identical 90/90, zero threshold flips in 126 cases** |
| ✅ | `get_throttled` (live **and** sticky), `measure_temp`, ARM clock, boot target, delegate, `num_threads` logged before and after **every** artifact |
| ⬜ | Streamlit dashboard on the Pi, with a panel toggle |

### Phase 5 — analysis, decision rule, paper ⬜ depends on 3 + 4 + the security axis

| | Task |
|---|---|
| ⬜ | Combine generalization lost (Phase 3) with cost saved (Phase 4) into the trade-off per level |
| ⬜ | **Derive the decision rule** — how far each family compresses before cross-network reliability breaks |
| ⬜ | Finalise the dashboard; rehearse the demo on the Pi twice |
| ⬜ | Write the paper; fold in **Hooker (2019)** on compression and disparate impact |
| ⬜ | Limitations section — material already gathered, see §7 |

### Security addition ◐ steps 0–3 COMPLETE; only the Phase 5 fold-in remains *(October mid-sem review)*

| | Task |
|---|---|
| ✅ | Threat model running through the whole project — `Security/01_THREAT_MODEL.md`, with a per-phase table of what Phases 0-4 do and do **not** guarantee against an adversary |
| ✅ | **Margin analysis** pre-registered and measured — `Security/02_MARGIN_SPEC.md`, **354/354 variants, 5,192 records, 6/6 acceptance criteria** |
| ✅ | **Evasion spec** pre-registered with predicted outcomes — `Security/03_EVASION_SPEC.md`, using the frozen grid `[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]` |
| ✅ | **Evasion sweep** — **354/354 variants, 19,234 records, 6/6 criteria.** `ccp_alpha` takes a DecisionTree from **0.4% → 100%** evasion; criterion 2 amended **twice** (non-monotonic flipping makes any single-grid evasion rate a grid-dependent lower bound) |
| ⬜ | **Fold into the Phase 5 write-up** — report Phase 3, Phase 4 and the security axis as **three findings that disagree**, not one narrative |

---

## 7. Findings so far

Each with the file that owns it. **Where a figure here and a `results_*.json` disagree, the JSON
wins.**

**Coverage: Phases 0, 1, 2, 3 and 4, plus the security axis** — all measured. Phase 5 has not
started, so it has no findings yet; that absence is expected, not an omission. **Phase 3 is the core
research result, Phase 4 is the cost side it has to be traded against, and the security axis is a
third dimension that does *not* follow the same cross-network pattern.**

### Phase 0 — the study exists at all, but not in the shape originally planned

- **Zero of 25 valid dataset pairs transfer in both directions.** 50 directions measured. Not bad
  luck — structural: what makes a dataset a good *source* (attack-rich) is what makes it useless as a
  *target* (no benign traffic to score against). `Phase 0/evidence/transfer_matrix_v2.html`
- **All 41 failures reduce to exactly three mechanisms** — 12 target has no benign class · 18 concept
  inversion (ROC < 0.5) · 11 ranking survives but the threshold doesn't. `Phase 0/11`
- **Transfer depends on the model family, before compression is applied.** The directions that work
  under trees are not the ones that work under a neural network. `PHASE0_TEAM_REFERENCE.md` §6
- **Cross-network behaviour is ~6× less stable than same-network** (NN seed std 0.0082 vs 0.0522).
  Same architecture, same data, different seed → different generalization.

### Phase 1 — the population shrank, and two of the reasons are findings

- **RandomForest does not reproduce on sklearn 1.9.0; DecisionTree and the MLP do.** 171 fields past
  tolerance, all RF. No verdict changed. Phase 0's RF *figures* are historical, not regenerable.
  `Phase 0/07_CHANGELOG.md` (7 Sep)
- **D1: NF-BoT-IoT rebuilt to 45,270 rows / 12,084 distinct benign (26.69%)** — and the pool is
  **dedup-limited, not cap-limited**: only 33,186 distinct attack rows exist in 37.6 M raw rows
  (99.91% duplicate rate). Re-sampling cannot produce more. `results_d1_verification.json`
- **Gate 2 PASSED at exactly its floor** — 4 of 7 directions, 3 in Panel 1. Population **6 → 4**.
  One fewer and the gate fails. `results_gate2_verdict.json`
- **`NF-BoT-IoT → NF-CIC2018` dropped because it had been RandomForest-carried.** DecisionTree alone
  scores 0.4819 against a 0.4881 bar; RF scored 0.5047. RF is not a Phase 1 family.
- **`UNSW-NB15 → NF-ToN-IoT` dropped as a model-class failure, not marginality.** DecisionTree passes
  (F1 0.4856, ROC 0.609) while **all three MLP architectures rank backwards** (ROC 0.481 / 0.438 /
  0.424) yet still clear the F1 bar. Rule 6 is what rejected them; calibration cannot fix a backwards
  ranking. **Paired with the row above, these two are direct evidence for model-family dependence:
  one direction only axis-aligned models can do, one only smooth models rank correctly on.**
- **The architecture trade-off is monotonic with no exception.** Bigger ⇒ worse accuracy, less
  seed-stability, *and* more measurable compression. `Phase 1/04_MLP_ARCHITECTURE_DECISION.md`
- **The paired noise floor varies ~33× across directions** (MDE at n=10: 0.0019 → 0.0636), and
  **pairing helps on 2 of 4 directions and shows no measurable benefit on the other 2** — both of
  those sourced from Bot-IoT. `results_mde_pilot.json`
- **int8 has no detectable effect on 2 of the 4 directions** — and the gate check confirms both are
  robust, above-baseline models on every seed, so those are **real nulls, not broken models.**
  `results_gate_check.json`
- **Calibration drift, clean on 1 of 4 directions.** On `Bot-IoT → IoT-23` int8 moves macro-F1 +0.1998
  while ROC-AUC moves +0.0008 — the ranking is intact and only the threshold moved. This is why the
  metric policy now requires three co-primaries.

### Phase 2 — three of the compression assumptions were wrong

- **Pruning yields zero on-disk size reduction — at any level, with or without int8.** 80% sparsity
  gives a file of **exactly the same size** as its unpruned parent (49,096–49,124 B, depending on
  source); quantizing a pruned model gives the same bytes as quantizing an unpruned one. Sparse
  weights are stored densely and dense kernels mean identical compute.
  **In this pipeline pruning is an accuracy intervention, not a size one.**
  *Note the precise claim: same size, **not** the same file — the SHA-256 hashes differ, because the
  pruned weights really are zeroed. Phase 3 measured the accuracy cost that follows. An earlier
  wording here said "byte-identical", which wrongly implied the model was unchanged and contradicted
  Phase 3 on its face.*
- **On logistic regression, int8 quantization makes the artifact BIGGER — +148 B (+9.7%).**
  1,529 B → 1,677 B, consistent on **all 9 source/seed pairs** (+144 to +153 B). On a 7-parameter
  model the stored scale and zero-point plus the int8 array cost more than the original float array.
  This is the limiting case of the over-parameterisation finding: compression overhead is roughly
  fixed, so as the model shrinks the saving goes 57% → 11% → **negative**.

- **Measured int8 saving is 27.45 KB (57%), not the 34.1 KB documented.** `PI_SETUP.md` §3 computed
  `params × bytes` and ignored ~4.7 KB of flatbuffer overhead, which exists in both files.
- **QAT produces the smallest artifact** — 15.93 KB, 67% below fp32, smaller than PTQ's 20.51 KB,
  because learned ranges need fewer auxiliary calibration tensors.
- **DecisionTree `ccp_alpha` is the only family where compression shrinks the artifact** — 19.1 KB →
  4.9 KB at 80% node reduction, with alpha selection landing within 0.4% of every target.
- **The over-parameterisation limitation, now measured not argued:** on MLP(32,16) — the *best*
  transferer in the sweep — int8 saves **591 bytes** (5,546 → 4,955 B, means over the 30-model arm),
  against the 2.5 KB predicted.
  The relative saving collapses from 57% to 11% as the model shrinks, because int8 adds per-tensor
  quantization metadata that offsets most of the weight reduction on a small model. **Any model small
  enough to be optimal for this six-feature task is too small for compression to be measurable.**

### Phase 3 — the headline number says the opposite of the truth, and decomposing it is the result

*Source: `Phase 3/scripts/results_phase3_summary.json` · 116 cells from 964 paired rows · full
write-up in `Phase 3/07_CHANGELOG.md`.*

- **The conversion path is exactly lossless, so every compressed comparison means something.** fp32
  **TFLite** reproduced Phase 1's fp32 **Keras** on `Bot-IoT → IoT-23` seed 0 to **diff
  `+0.000000`** on both macro-F1 and ROC-AUC, and paired `d_gap` reproduced the MDE pilot's
  **−0.2295** to `+0.000000`. Had these differed, Phase 3 would have been measuring conversion error.

- **70 of 116 cells are NULL** — the compression effect sits below that cell's own noise floor.
  Reported as results, not omitted.

- **⚠️ Of 46 detectable cells, 41 "narrowed the gap" — and that reading is false.** `gap = same −
  cross` narrows when the model degrades on its **own** network too. Decomposed: **21 of the 41
  narrowed because the same-network side degraded**, 2 degraded both, and only 18 had cross-network
  F1 genuinely rise. Of those 18, ROC-AUC showed **6 calibration artifacts** (ROC flat), **6 genuine
  ranking gains**, and **6 where ROC actively *worsened* while fixed-threshold F1 climbed**.
  **So 6 of 46 detectable cells show a real cross-network improvement, not 41.** Reporting
  fixed-0.5 macro-F1 alone would have produced a false headline — which is precisely what the
  three-co-primary metric policy (Rule 6) exists to prevent. Phase 0's tally of five false positives
  counts lucky-threshold *directions*; this is a different catch — 12 of 18 apparent gains were
  threshold movement, not discrimination — so it is recorded as its own case, not as a sixth on that
  counter.

- **The hypothesis IS confirmed — in 4 cells, and it is a DecisionTree result.** Signature
  `d_same ≈ 0`, `d_cross < 0`, `ΔROC < 0` — the model holds its own network, loses the unseen one,
  and loses genuine ranking quality doing it, so it is not a threshold artifact. **All 4 surviving
  cells are DecisionTree `ccp_alpha`**, and 3 of 4 are `NF-BoT-IoT → NF-ToN-IoT` — the direction
  whose source pool is dedup-limited at 3.89 samples per parameter.
  **There is no surviving MLP evidence for the effect**, which matters because the MLP is the
  compression subject for Phases 2 and 4.

- **⚠️ Effect size and statistical security run in opposite directions — do not rank `d_gap` by
  magnitude.** A fifth cell, `NF-BoT-IoT → NF-ToN-IoT` MLP(128,64,32) `prune_then_int8` 0.2, has the
  **largest** `d_gap` in the study at **+0.0608** and is the **weakest** result in it: it clears its
  primary floor by only 1.06× and fails a conservative floor (0.1054) outright. The primary floor
  uses an `sd` estimated from the cell's own paired differences, and that estimate is itself
  uncertain — 6.3× at n=3, 1.83× at n=10 (chi-square, 95%). Substituting the upper bound takes
  detectable cells **46 → 27** and widened cells **5 → 4**; genuine cross-network ranking gains hold
  up best, 6 → 5. Table: `results_phase3_summary.md` § Robustness.

- **The effect is architecture-specific, which corroborates Phase 2.** The same technique at the same
  level on the same direction gives `d_gap` **+0.0608 (detectable)** on MLP(128,64,32) but
  **−0.0089 (NULL)** on MLP(32,16). The cross-network cost of compression appears on the
  **over-parameterised** model and vanishes on the right-sized one — consistent with Phase 2's
  finding that there is no scale at which this task's best architecture also compresses usefully.

- **Pruning is a strictly bad trade on this pipeline.** **32 cells lost Rule 6 passes** under
  compression, worst case **10/10 → 5/10 seeds** (MLP pruning at 80% sparsity on
  `NF-BoT-IoT → NF-ToN-IoT`); 7 cells gained, all on one direction going 9/10 → 10/10, which given
  the above should be read as threshold movement until checked. Combined with Phase 2's result that
  pruning yields **zero** on-disk reduction: it costs accuracy and buys nothing.

- **Logistic regression is unmeasurable on this design — 0 of 46 detectable cells.** It is fully
  deterministic across the model seed (identical macro-F1 on all 3 seeds in every direction), so
  `sd(d_gap)` is exactly 0 and no noise floor exists. Its int8 weight-quantization effects are
  real but tiny (|`d_gap`| ≤ 0.0032). One of the three model families therefore contributes no
  usable evidence, which the paper must state rather than leave as an apparent null.

- **int8 deployment artifacts are accuracy-identical to the float-I/O siblings Phase 3 evaluated.**
  Checked directly on 3 directions: quantizing the input with the graph's own scale/zero-point and
  dequantizing the output reproduces the float-I/O macro-F1 and ROC-AUC exactly at reported
  precision (max |ΔF1| = 0.000000, max |ΔROC| = 0.000000). **This validates Phase 3's exclusion of
  `ptq_int8_io` and licenses Phase 4 to pair int8-I/O latency with float-I/O accuracy** — without it,
  Phase 4 would report a latency and an accuracy measured on two different artifacts.

- **Quantization roughly halves the same-vs-cross instability ratio** — **4.01× → 2.26×** on
  MLP(128,64,32), almost entirely by reducing *cross-network* seed variance (0.0472 → 0.0238).
  Plausible mechanism: quantization coarsens the decision function, so seed-to-seed variation in
  exact boundary placement matters less. fp32's 4.01× is the same order as Phase 0's ~6×
  sklearn-probe reference. Seed sd is computed **within** each direction then averaged — pooling
  across directions folds in between-direction variance and inflates it ~11× (logged as a caught
  bug in `Phase 3/07_CHANGELOG.md`).

### Phase 4 — measured. Compression buys bytes and a little time; it buys no memory at all

*Source: `Phase 4/scripts/results_pi_cost_table.md` · 216 artifacts, 24 cells, **0 discarded** ·
full write-up in `Phase 4/07_CHANGELOG.md`.*

- **Acceptance PASSED under the amended §6a criteria** — 10 min, single core, real int8 artifact:
  **zero live throttle bits, max 50.5 °C (bar 60), clock nominal, 24.4M inferences.** The old
  all-core FAILs stay on the record as the evidence that **multi-threaded benchmarking is out of
  scope on this board.**

- **Phase 2's pruning prediction holds on hardware — 8 of 8 cells.** Pruned artifacts are the same
  size as their fp32 parent and measure within **0.12–0.43%** on per-flow latency. Combined with
  Phase 3's 32 lost Rule 6 passes: **pruning buys nothing on size, latency or memory and costs
  accuracy. On this pipeline it is strictly a bad trade** — a clean negative result.

- **int8 does help latency, but only on the big architecture.** MLP(128,64,32): **0.835× per-flow,
  0.726× invoke-only.** MLP(32,16): **0.994×** — nothing. This is the same scale threshold as the
  Phase 2 size finding, now in the time domain, and it refutes the as-built prediction that
  fp32-vs-int8 latency differences would be negligible.

- **Memory cannot separate the variants at all.** All 24 cells sit in **42,767–43,682 kB**, a 2.14%
  spread: the Python + numpy + LiteRT baseline is **~892× the largest model in the study**. The
  interpreter dwarfs the thing it interprets, so weight compression cannot move resident footprint.
  This refutes the as-built prediction that memory would be a separating metric. *(The small
  residual differences are confounded by fork inheritance and are not model-attributable — stated
  in `Phase 4/07_CHANGELOG.md` rather than interpreted.)*

- **⚠️ The int8 artifact built for deployment is the worst per-flow choice — and int8 is not why.**
  `ptq_int8_io` measured **4.9× (128,64,32)** and **7.1× (32,16)** slower per flow than its
  float-I/O sibling, yet its `invoke()` is *faster* and its batched throughput is the *best of any
  variant*. Isolated: the client-side quantize/dequantize costs **4.0× the inference itself**
  (78.91 + 26.93 µs against 26.20 µs), while the **float-I/O graph does the same conversion
  internally for 0.68 µs** — doing it in Python costs **156× more**.
  **Deployment rule: ship float-I/O int8 for per-flow inference; int8-I/O only when batched.**

- **The runtime dominates the model — 102× between the fastest and slowest variant, split entirely
  by runtime.** On the same board, same protocol: MLP int8 **27.2 µs**, DecisionTree **908.6 µs**,
  LogisticRegression **2,182.9 µs** per flow. Every LiteRT (compiled C++) variant beats every
  scikit-learn (Python dispatch) variant. **Artifact size does not predict latency — it inverts:**
  LogisticRegression is the *smallest* artifact in the study (1,529 B) and the *slowest* thing
  measured. Reasoning from file size to deployment cost is wrong on this platform.

- **But the ranking inverts under batching.** At batch 1024 DecisionTree reaches **828,307 flows/s
  against the quantized MLP's 320,502 — 2.6× faster**, having been 33× slower per flow, because
  scikit-learn amortises its dispatch over the batch. **An IDS that scores flows one at a time and
  one that scores them in windows want different models from the same zoo.**

- **`ccp_alpha` shrinks the artifact 3.9× and buys nothing at run time.** 19,600 → 5,055 B, while a
  **28.7× node-count range (13 → 373) produces a 1.027× latency range** (corr +0.31). The one
  technique in this study that genuinely shrinks an artifact is still free of any run-time benefit —
  and Phase 3 measured it costing cross-network ranking quality in 4 cells.

- **Cross-network traffic costs no extra TIME — and the apparent effect was measurement order.**
  Tree traversal is data-dependent, so unfamiliar flows could have cost more. First run said yes for
  DecisionTree (−1.54 µs against a 1.20 µs MDE, formally detectable); re-running with the
  measurement order reversed **flipped the sign** (+0.57 µs), exposing it as cache warming. Worst
  effect either way is **0.169% of a call**. **The cross-network penalty this project measures is an
  accuracy penalty, not a latency one.**

- **numpy is 3.4× slower than plain Python arithmetic at this size** — 78.91 µs vs 23.49 µs to
  quantize 6 features, because numpy's ~20 µs per-call overhead dominates a 6-element array.
  The same smallness that makes compression unmeasurable also inverts the usual numpy advice.

- **What the toolchain established earlier still stands:** conversion path PC → Pi proven, power
  supply cleared (no undervoltage bit at any point), and `get_throttled` carries a sticky
  "since boot" bit that §6a scores separately from live bits.

### Phase 4 (earlier) — the toolchain and the thermal envelope

- **Conversion path proven end to end:** PC/laptop TF 2.21.0 → Pi `ai-edge-litert` 2.2.0, no
  op-version errors. The failure most likely to surface late is closed.
- **The power supply is cleared.** No undervoltage bit at any point across a 10-minute all-core load.
- **All-core load throttles hard.** Soft limit at 59.6 °C within 30 s; **ARM clock 1.4 → 1.2 GHz
  (−14.3%)**; plateau 65 °C bare, ~70 °C with heatsinks fitted. Passive heatsinks bought ~15 s of
  delay and no plateau improvement.
- **But single-core *real inference* runs thermally clean** — plateau **51.5 °C at full 1400 MHz**,
  no live throttle bit, ~8.5 °C of headroom. **Phase 4's actual workload is single-threaded TFLite
  inference**, so it is not blocked: it needs a `taskset`-pinned single-core protocol, not a fan.
  `Phase 4/scripts/results_thermal_1core.json`
- **`get_throttled` carries a sticky "has occurred since boot" bit** that only clears on reboot — so
  the formal acceptance check must reboot first, and live bits must be read separately from history.

---

### Security axis — compression destroys evasion-robustness, but not in a cross-network-specific way

*Source: `Security/scripts/results_margin_summary.json` · 354 variants, 5,192 per-flow records,
704 cells · full write-up in `Security/07_CHANGELOG.md`.*

- **The threat model is fixed by the feature schema, and that is a gift.** Only **3 of the 6
  features are attacker-controllable, and only upward**: `duration`, `src_bytes`, `src_pkts`.
  `dst_bytes` and `dst_pkts` are the victim's responses; `proto` is the attack's own transport. The
  manipulation space is therefore a 3-dimensional upward cone — **small enough to enumerate
  exhaustively and defend line by line**, which is exactly what the realistic-attack literature
  demands and what most feature-space attack papers cannot offer. The project's central limitation
  since Phase 0 does useful work here.

- **The measurement reproduces Phase 3 exactly at ε=0** — `+0.000000` on macro-F1 and ROC-AUC. So
  the chain Phase 1 Keras → Phase 3 TFLite → the margin driver is exact end to end, and every
  perturbed result is measured against a validated baseline.

- **`ccp_alpha` destroys DecisionTree evasion-robustness.** On `Bot-IoT` cross-network the fraction
  of attack flows that **no in-cone budget can flip** falls from **99.6% to 0.0%** — `d_unreach`
  −0.996, **66× its conservative floor**. An essentially un-evadable model becomes a fully evadable
  one at a median budget of ε ≈ 2.9, i.e. roughly tripling duration/bytes/packets plus about 3 s,
  300 B and 3 packets. **11 of 84 primary cells are established: 10 weakenings (8 DecisionTree,
  2 MLP) and 1 strengthening.**

- **⚠️ But the gap runs the WRONG way for this project's hypothesis.** All **3** established
  `d_unreach_gap` cells are **positive**, meaning compression weakened these models **more on their
  own network than on the unseen one**. **The cross-network pattern that defines this project does
  not reproduce in the evasion domain.** Phase 3's penalty is about **discrimination on natural
  traffic**; this is about **adversarial reachability**. They are separate failure modes and
  compression affects them differently — which the paper should state plainly rather than blur.

- **The family you would deploy is the least evasion-robust, before any compression.** Mean fp32
  unreachable fraction: LogisticRegression **71.5%**, DecisionTree **52.8%**, MLP **28.3–28.5%** —
  so roughly 72% of attack flows against the MLP are reachable inside the cone. Phase 4 measured
  that same MLP as ~33× faster per flow and the only family whose artifact compresses usefully.
  **Speed, compressibility and evasion-robustness do not point at the same model.**

- **Compression changes *which* flows are evadable, not just how far they sit from the boundary.**
  1,047 of the paired comparisons had to be excluded as non-comparable because the compressed and
  fp32 models are reachable on materially different sets of flows. That exclusion count is a
  result, not a gap in the data.

- **A methodological note worth carrying into the paper.** The pre-registered paired quantity was
  the *median* margin, and it was the wrong one: when an fp32 model is 99.6% unreachable its median
  is undefined, so the median-based comparison found only 7 of 446 established cells while the
  reachability-based one found 42 of 528. The extension was made and logged **before** it was used
  to draw a conclusion.

## 8. Where to read more

| Question | File |
|---|---|
| **Every decision, why, and what came of it** | `00_PROJECT_RECORD.md` |
| What Phase 0 established, with a glossary | `PHASE0_TEAM_REFERENCE.md` |
| The binding preprocessing rules | `Phase 0/06_PREPROCESSING_CONTRACT.md` |
| Why the population is 4, and which directions | `Phase 1/scripts/results_gate2_table.md` |
| Why MLP(128,64,32) despite being the weakest transferer | `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` |
| The measured noise floor per direction | `Phase 1/scripts/results_mde_pilot.json` |
| The compression grid and its acceptance criteria | `Phase 2/01_COMPRESSION_SWEEP_SPEC.md` |
| **Every cross-eval cell, with its own noise floor and verdict** | `Phase 3/scripts/results_phase3_summary.md` |
| **Why a narrowing gap is not an improvement** | `Phase 3/07_CHANGELOG.md` (decomposition) |
| The Pi as actually built | `Phase 4/01_PI_AS_BUILT.md` |
| **The Pi cost table, and cost against accuracy** | `Phase 4/scripts/results_pi_cost_table.md` |
| **All three families compared on the Pi, and the batching inversion** | `Phase 4/scripts/results_pi_cost_table_pass2.md` |
| **Why int8-I/O is slow per flow (and why that is not int8)** | `Phase 4/scripts/results_int8io_overhead.json` |
| The binding Pi acceptance criteria | `PI_SETUP.md` §6a |
| **The adversary, and what each phase does not guarantee** | `Security/01_THREAT_MODEL.md` |
| **Every margin cell, and the frozen evasion budget grid** | `Security/scripts/results_margin_summary.md` |
| **Where the security axis stands / what not to re-litigate** | `Security/CONTINUE_HERE.md` |
| Phase/metric policy of record | `implementation_plan.md` §5 |
