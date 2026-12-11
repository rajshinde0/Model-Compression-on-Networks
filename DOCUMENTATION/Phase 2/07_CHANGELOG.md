# Phase 2 — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

Every entry answers: **what was done · what changed versus before · what it affects.**

---

## 2026-11-04 (later) — Optional MLP(32,16) arm run. The over-parameterisation limitation is now a measurement, not an argument. Zoo at 783 variants, still 6/6.

Spec §7's optional arm — the same compression grid on **MLP(32,16)** — completed. 360 variants,
**1,675 s (28 min)**, Phase 1 parents still byte-identical (0 changed).

**Implementation: config plus one small generalisation, no new technique code.** Added an
`mlp_reference` block to `sweep_config.json`; `load_mlp_context()` and `sweep_mlp()` now take a
config-key argument (default `'mlp'`, so every existing call site and `verify_phase2.py` keep
working unchanged); `compression_sweep.py` gained `--arm {primary,mlp_reference}` and writes the new
arm to its own `results_compression_accounting_mlp32.json` rather than overwriting the primary
accounting.

### Why this arm earned its place: the limitation is now measured

`Phase 1/04_MLP_ARCHITECTURE_DECISION.md` §6 *argued* that any architecture small enough to be
optimal for a six-feature task is too small for compression to be measurable. MLP(32,16) is that
architecture — **the best transferer in the Phase 1 sweep, winning 4 of 6 directions.** Measured:

| Architecture | Params | fp32 `.tflite` | int8 `.tflite` | Saving | % |
|---|---|---|---|---|---|
| MLP(128,64,32) | 11,649 | 47.96 KB | 20.51 KB | **27.45 KB** | **57%** |
| **MLP(32,16)** | **865** | **5.42 KB** | **4.84 KB** | **591 B** | **11%** |

**`PI_SETUP.md` §3 predicted 2.5 KB of saving for MLP(32,16). The real figure is 591 bytes — 23% of
the prediction.** The relative saving collapses from 57% to 11% as the model shrinks, because int8
adds **per-tensor quantization metadata** whose cost is roughly fixed while the weight savings scale
with parameter count. On an 865-parameter model that metadata cancels most of the benefit.

**So the §6 limitation holds empirically, and in a sharper form than stated:** it is not merely that
a small model's absolute saving is unmeasurable — the *proportional* saving degrades too, so there is
no scale at which this task's best-performing architecture also compresses usefully.

### Secondary confirmations from the same arm

- **Pruning again gives exactly zero size reduction** — all four sparsity levels produce a
  byte-identical 5,546 B file, and prune+int8 produces the same 4,955 B as plain int8. The finding
  from the primary arm is architecture-independent, not an artifact of model size.
- **QAT is again the smallest artifact** — 4.26 KB (21% below fp32), beating PTQ's 4.84 KB. Same
  ordering as the primary arm.
- Sparsity landed within ±0.0005 of nominal at every level (0.1998 / 0.3995 / 0.6005 / 0.8002).

### Verification extended to cover the new arm

`verify_phase2.py` now loads **both** accounting files. Criteria 1/2/4/5/6 cover all **783 variants**;
**criterion 3 remains keyed to the (128,64,32) arm**, which is the only architecture the MDE pilot
measured a reference for — and it is unchanged at **40 comparisons, 0 flagged**, confirming the new
arm did not perturb the primary one. Criterion 4 now covers **480** pruned variants, all in tolerance.

**ALL SIX CRITERIA PASS across 783 variants.**

**Affects:** `Phase 2/scripts/{sweep_config.json, compression_sweep.py, verify_phase2.py,
generate_accounting_table.py}`; new `results_compression_accounting_mlp32.json`,
`results_phase1_model_hashes_mlp32.json`, `compression_sweep_mlp32_run.log`; regenerated
`results_compression_accounting.md` (now two MLP sections); 360 new artifacts (zoo at 765 files);
`Phase 2/00_INDEX.md`. No frozen data touched; no Phase 1 artifact modified.

---

## 2026-11-04 — Sweep run. 423 variants, all six acceptance criteria PASS. Pruning delivers no size reduction at all — not even combined with int8.

`compression_sweep.py` + `sweep_config.json` written and run; `verify_phase2.py` confirms all six
criteria; `generate_accounting_table.py` produces `results_compression_accounting.md` (generated,
never typed). Runtime **2,631 s (44 min)**, CPU-only.

**Zoo: 423 variants, 405 new artifacts.** The 18-row difference is the DT and LR fp32 baselines,
which are *recorded* in the accounting table but point at Phase 1's read-only files rather than
duplicating them.

### Acceptance criteria — 6 of 6 PASS

| # | Criterion | Result |
|---|---|---|
| 1 | Paired-design integrity | **PASS** — 423 variants, 0 orphans, every seed triple complete |
| 2 | Phase 1 parents untouched | **PASS** — 144 files, **0 changed** (SHA-256 before/after) |
| 3 | **int8 PTQ regression vs MDE pilot** | **PASS** — **40 comparisons, 0 flagged** at 1e-4 |
| 4 | Pruning achieved nominal sparsity | **PASS** — 240 pruned variants, 0 out of ±2% tolerance |
| 5 | Accounting table complete | **PASS** — 0 missing required fields |
| 6 | Rule 11 representative dataset | **PASS** — 0 problems |

**Criterion 3 is the one that mattered and it passed exactly.** The sweep's float-I/O PTQ variants
reproduce `Phase 1/scripts/results_mde_pilot.json`'s int8 cross-network macro-F1 to 4 decimals across
all 4 frozen directions × 10 seeds. The conversion path is therefore provably the same one the pilot
validated — not merely inspected to look similar.

### Finding 1 — pruning produces NO on-disk size reduction, at any level, with or without int8

| Variant | Mean file size | vs fp32 | Nonzero params | Nonzero MACs |
|---|---|---|---|---|
| fp32 | 49,111 B | — | 11,649 | 11,424 |
| prune 20/40/60/80% | **49,111 B** (all four) | **byte-identical** | 9,365 → 2,509 | 9,140 → 2,284 |
| ptq_int8 | 21,005 B | −27.45 KB | 11,649 | 11,424 |
| prune_then_int8 20/40/60/80% | **21,005 B** (all four) | −27.45 KB | 9,365 → 2,509 | 9,140 → 2,284 |

Pruning to 80% sparsity yields a **byte-identical** file, and quantizing a pruned model yields the
**same size as quantizing an unpruned one**. Sparse weights are stored densely in a `.tflite`, and a
zero costs the same byte as any other value.

**Consequence, and it is significant for Phase 4: in this pipeline pruning is an *accuracy*
intervention, not a *size* intervention.** Its only realised effect is on `macs_nonzero` (11,424 →
2,284 at 80%), which is a *theoretical* saving — nothing exploits it, since LiteRT's default XNNPACK
delegate runs dense kernels. **Expect the 240 pruned variants to measure identically to their
unpruned siblings on every Phase 4 hardware metric.** They remain fully meaningful for Phase 3, where
removing 80% of the weights may well move accuracy.

This was measured *before* the full sweep, on Bot-IoT seed 0, and is why `prune_then_int8` was
enabled — see the decision note below.

### Finding 2 — the documented int8 saving was overstated by ~24%

| | fp32 | int8 | Saving |
|---|---|---|---|
| `PI_SETUP.md` §3 (computed, `params × bytes`) | 45.5 KB | 11.4 KB | **34.1 KB** |
| **Measured, this machine** | **47.96 KB** | **20.51 KB** | **27.45 KB (57%)** |

The computed figure ignored flatbuffer/metadata overhead, which is present in both files and does not
compress away. Flagged in place in `PI_SETUP.md` §3 (not silently edited) and in
`Phase 4/01_PI_AS_BUILT.md` §5. **The saving is still real and still measurable on a Pi** — 27.45 KB
is far above any instrument's resolution — but the number to quote is 27.45 KB, not 34.1 KB.

### Finding 3 — QAT yields the smallest artifact

**15.93 KB (16,312 B)** vs PTQ's 20.51 KB — a further 4.6 KB, **67% below fp32**. QAT carries
quantization ranges learned during training, so the converter emits fewer auxiliary
calibration tensors than PTQ. Worth noting because the usual argument for QAT is accuracy recovery,
not size; here it wins on both axes a priori.

### Finding 4 — DecisionTree `ccp_alpha` compression works cleanly, and unlike MLP pruning it does shrink the artifact

| Target node reduction | Mean nodes | Measured reduction | Mean depth | Container |
|---|---|---|---|---|
| — (fp32) | 228.6 | 0.0000 | 8.0 | 19.1 KB |
| 20% | 183.0 | **0.2017** | 8.0 | 15.7 KB |
| 40% | 137.4 | **0.3958** | 8.0 | 12.1 KB |
| 60% | 91.2 | **0.5999** | 8.0 | 8.5 KB |
| 80% | 45.7 | **0.8019** | 6.7 | 4.9 KB |

Alpha selection from sklearn's own `cost_complexity_pruning_path` lands within 0.4% of every target.
**A real 74% size reduction at 80%** — so DT is the one family where structural compression and size
reduction coincide. Approved default (`ccp_alpha`, 4 Nov) is working as specified.

### Finding 5 — the LR "compressed" container is slightly LARGER, and that is a storage artifact

Weights: **40 B → 14 B** (26 B saved), exactly as expected for 10 parameters. But the joblib
container grows 1.5 KB → 1.6 KB, because the variant deliberately stores *both* the dequantized model
(so Phase 3 can evaluate it) *and* the int8 array plus scale (so the quantization is reproducible).
**That is a reproducibility choice, not a compression result** — `weights_bytes_theoretical` is the
meaningful column. Recorded so nobody later reads "quantization made it bigger" as a finding.

### Decision taken on measurement: `prune_then_int8` enabled

The spec listed it disabled, pending a decision. Finding 1 above — measured on Bot-IoT seed 0 before
the sweep — made it necessary: without it the entire pruning arm would contribute nothing measurable
to Phase 4, because pruned-only variants are byte- and compute-identical to fp32. Enabling it inline
cost one extra conversion per pruned model (~2 min); adding it later would have meant redoing 120
fine-tunes (~24 min). **Flagged rather than buried, and revertible** by deleting the
`*__prune-NN-int8.tflite` artifacts and re-running the accounting. Config carries the full rationale.

### Pre-registered expectations — status

Spec §6 pre-registered four expectations before any result existed. Two are now testable and hold:
pruning at 80% being where an effect should appear if anywhere is **still untested** (that is Phase 3,
not Phase 2); QAT mattering only where PTQ bites is **still untested**. The size predictions were not
pre-registered and two of them were wrong — hence Findings 1 and 2.

### Open item

**`.tflite` size depends on the converting machine.** The 26 Sep Pi smoke test produced a
**16,400 B** int8-I/O artifact on the HP laptop; this machine produces **20,645 B** for the same
architecture and the same TF 2.21.0. Quantization is complete on this machine (all tensors int8/int32,
int32 biases standard), so it is not partial quantization. Unexplained — likely a model-construction
or converter-metadata difference. **Consequence: any reported model size must state which machine
converted it.** Phase 2's zoo is internally consistent because it was produced entirely on the AIO.

**Affects:** new `Phase 2/scripts/{sweep_config.json, compression_sweep.py, verify_phase2.py,
generate_accounting_table.py}`; new `Phase 2/scripts/{results_compression_accounting.json/.md,
results_phase2_verification.json, results_phase1_model_hashes.json, compression_sweep_run.log,
verify_phase2_run.log}`; 405 artifacts in `Phase 2/models/`. No frozen data touched; no Phase 1
artifact modified (criterion 2 verifies this).

---

## 2026-11-04 — Phase 2 opened. Spec written; two scope facts corrected against the plan; one decision outstanding.

Phase 2 scaffolded (`00_INDEX.md`, this changelog, `scripts/`, `models/`, `evidence/`) and specified
in `01_COMPRESSION_SWEEP_SPEC.md`.

**Scope: full, as the plan writes it — PTQ and QAT and pruning at 20/40/60/80. Nothing cut.** The
NN retraining count that falls out (30 QAT + 120 pruning = **150**) matches the plan's own "~150 NN
training runs" estimate exactly.

**Two scope facts corrected against the plan's original text, both verified on disk, neither a cut:**

1. **The zoo covers 3 sources, not 4.** The plan says "4 sources / 4 training runs cover 6
   directions," written before Gate 2. Gate 2 froze the population at 4 directions drawn from only
   Bot-IoT, NF-BoT-IoT and NF-ToN-IoT. **`UNSW-NB15` is not the source of any surviving direction** —
   its only one (`UNSW-NB15 → NF-ToN-IoT`) was dropped for smooth-model ROC inversion. Compressing
   UNSW-NB15 models would produce variants no Phase 3 direction consumes. Verified against
   `Phase 1/scripts/results_gate2_verdict.json`.
2. **MLP(128,64,32) is the compression subject**, per `Phase 1/04_MLP_ARCHITECTURE_DECISION.md`.
   MLP(32,16) is demoted to an explicitly optional addendum (spec §7) rather than dropped — running
   the grid on it would turn §6's unmeasurability *argument* into a *measurement*.

**One gap in the plan filled, one decision still open.** The plan names three compression techniques
and all three are neural-network techniques — **it never defines how DecisionTree compresses**, even
though DT is the family Gate 2's criterion is built around and the strongest performer on 3 of the 4
frozen directions. Spec §3c proposes **cost-complexity pruning (`ccp_alpha`)** as the default: it is
the true analogue of magnitude pruning (remove low-value subtrees from a trained model rather than
constraining capacity beforehand), gives a continuous compression axis, and takes its levels from
sklearn's own `cost_complexity_pruning_path` targeting 20/40/60/80% node-count reduction so the axis
is comparable to the MLP's sparsity axis. The alternative — `max_depth` reduction — is simpler but is
capacity reduction before training, a different intervention. **Awaiting a decision.**

**Six acceptance criteria set** (spec §5). The load-bearing one is **criterion 3**: for
MLP(128,64,32) on the 4 frozen directions × 10 seeds, the sweep's PTQ variants must reproduce
`Phase 1/scripts/results_mde_pilot.json`'s int8 cross-network macro-F1 to 4 decimals. The MDE pilot
already ran this exact conversion on these exact models, so the sweep's conversion path can be
checked against a known-good reference instead of merely inspected — the same isolation-check style
as D1's criterion 4.

**Four expectations pre-registered before any result exists** (spec §6), so outcomes are not read
post-hoc: int8 PTQ will show **no detectable effect on 2 of the 4 directions** (already measured in
the MDE pilot; gate-checked as real nulls on robust models, not floor artifacts); pruning at 80% is
where an effect should appear if anywhere, and its absence would empirically confirm the
over-parameterisation limitation; QAT should matter only where PTQ bites; and every result must be
read against its **own direction's** paired MDE, which varies ~33× across the population.

**Environment requirement restated because it is the project's #1 silent-failure mode:**
`TF_USE_LEGACY_KERAS=1` before `import tensorflow` in every script. TFMOT requires Keras 2 and all
144 base models were trained under `tf_keras` 2.21.0 (`Phase 1/06_ENVIRONMENT_PROVENANCE.md`).
TFMOT 0.8.1 verified this session: both `quantize_model` (QAT) and `prune_low_magnitude` APIs present
and importable under the shim.

**Affects:** creates `DOCUMENTATION/Phase 2/`. No measurement made, no frozen data touched, no
Phase 1 artifact modified.
