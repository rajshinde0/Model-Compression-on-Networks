# 01 — Phase 2 Specification: compression sweep → model zoo → accounting table

**Date:** 4 November 2026 · **Blocks:** Phase 3 (cross-eval), Phase 4 (Pi), Phase 5 (decision rule)
**Scope decision:** full, as written in `implementation_plan.md` §5 Phase 2 — PTQ **and** QAT **and**
pruning. Nothing cut.

---

## 1. What Phase 2 produces

Per the plan: *"Post-training int8 quantization, quantization-aware training, and pruning at
20/40/60/80% sparsity. Model zoo: every (source × family(3) × technique × level) variant, saved and
versioned. Per variant: model size (KB), parameter count, FLOPs/MACs. Drive the whole sweep from one
config file."*

**Deliverable:** compressed model zoo + compression accounting table. Phase 3 then pushes every
variant back through the **unchanged** Phase 1 harness.

---

## 2. Scope corrections forced by Gate 2 — read before building the grid

**The zoo covers 3 sources, not 4.** The plan says "4 sources / 4 training runs cover 6 directions."
That predates Gate 2, which froze the population at 4 directions drawn from only **3** sources:

| Frozen direction | Source | Panel |
|---|---|---|
| Bot-IoT → IoT-23 | Bot-IoT | 1 |
| Bot-IoT → TON_IoT | Bot-IoT | 1 |
| NF-BoT-IoT → NF-ToN-IoT | NF-BoT-IoT | 1 |
| NF-ToN-IoT → NF-CIC2018 | NF-ToN-IoT | 2 |

**`UNSW-NB15` is not the source of any surviving direction** — its only one
(`UNSW-NB15 → NF-ToN-IoT`) was dropped at Gate 2 for smooth-model ROC inversion. Compressing
UNSW-NB15 models would produce variants no Phase 3 direction consumes. Its fp32 models stay on disk
untouched; they are simply not compression subjects. **This is not a scope cut — it is what the
frozen population is.** Verified against `Phase 1/scripts/results_gate2_verdict.json`.

**Architecture: MLP(128,64,32) is the compression subject**, per
`Phase 1/04_MLP_ARCHITECTURE_DECISION.md` — the only swept architecture where int8 savings (34.1 KB)
are measurable on a Pi 3. MLP(32,16) remains the accuracy reference and is handled in §7 as an
explicitly optional addendum.

---

## 3. The grid

### 3a — Keras MLP(128,64,32) · 3 sources × 10 seeds = 30 base models

| Technique | Levels | Retraining? | Variants |
|---|---|---|---|
| fp32 baseline | — | no (already exist) | 30 |
| **PTQ int8** | — | no | 30 |
| **QAT** → int8 | — | **yes** | 30 |
| **Magnitude pruning + fine-tune** | 20 / 40 / 60 / 80% | **yes** | 120 |

**Pruning is prune-then-fine-tune**, not one-shot weight zeroing. Use
`tfmot.sparsity.keras.prune_low_magnitude` with `ConstantSparsity` at the exact target level, then
fine-tune, then `strip_pruning` before export. One-shot zeroing without fine-tuning would make
pruning look artificially destructive and would not be the technique the literature means.

**QAT uses `tfmot.quantization.keras.quantize_model`**, fine-tuned from the fp32 parent's weights —
not trained from scratch — so the paired design survives (§5 criterion 1).

**NN retraining runs: 30 (QAT) + 120 (pruning) = 150**, which matches the plan's own "~150 NN
training runs" estimate exactly.

### ⚠️ Two int8 conversion configs exist and they are not interchangeable

Discovered 4 Nov when merging the Pi as-built log. The two validated conversions in this project
differ in their input/output dtype:

| Path | Converter config | I/O dtype | Validated by |
|---|---|---|---|
| **Accuracy path** | `Optimize.DEFAULT` + `representative_dataset` | **float32 in/out** | `Phase 1/scripts/mde_pilot.py` — has reference numbers for 4 directions × 10 seeds |
| **Deployment path** | same + `inference_input_type`/`inference_output_type = int8` | **int8 in/out** | Pi smoke test, 26 Sep — ran on-device under `ai-edge-litert` 2.2.0 |

**These produce different numerics** (the int8-I/O path quantizes the input tensor too) and **must
not be conflated.** Conflating them would break acceptance criterion 3 and silently change every
accuracy figure.

**Decision for Phase 2: export both, labelled, from the same parent.**
- **`__ptq-int8`** — float32 I/O. **This is the accuracy artifact**; Phase 3 consumes it, and
  criterion 3 checks it against the MDE pilot.
- **`__ptq-int8-io`** — int8 I/O. **This is the deployment artifact**; Phase 4 ships it to the Pi,
  because it removes the Python-side float→int conversion that the smoke test found dominates
  per-flow latency on a model this small.
- **Cross-check on the Pi:** both variants of the same parent must agree on predicted class for a
  fixed input batch. Disagreement means the input quantization is lossy enough to change decisions —
  which would itself be a Phase 4 finding worth reporting, not a bug to hide.

Cost: 30 extra conversions, no retraining, ~5 s each.

### 3b — Logistic regression · 3 sources × 3 seeds = 9 base models

Per the plan: *"LR compresses differently — weight quantization only; no pruning sparsity grid, no
QAT. Record that asymmetry rather than forcing an equivalent grid."*

| Technique | Levels | Variants |
|---|---|---|
| fp32 baseline | — | 9 |
| int8 weight quantization | — | 9 |

LR has 10 parameters. Quantizing them saves ~30 bytes. **That is expected to be unmeasurable and
that is the point** — record it as the asymmetry the plan asks for, not as a failed measurement.

### 3c — DecisionTree · 3 sources × 3 seeds = 9 base models

⚠️ **The plan does not define how DecisionTree compresses.** All three named techniques are
neural-network techniques, yet DT is the family Gate 2's pass criterion is built around and the
strongest performer on 3 of the 4 frozen directions. Leaving it out would put a hole in Phase 3's
which-survives map.

**Recommended (default in this spec): cost-complexity pruning via `ccp_alpha`.**

| Technique | Levels | Variants |
|---|---|---|
| fp32 baseline (`max_depth=8`) | — | 9 |
| `ccp_alpha` sweep | 4 levels, chosen per-source from `cost_complexity_pruning_path` | 36 |

Why `ccp_alpha` rather than depth reduction:
- It is the **true analogue of magnitude pruning** — train the full model, then remove the
  lowest-value subtrees, rather than constraining capacity before training.
- It gives a **continuous compression axis**, so DT gets a real curve rather than 4 unrelated models.
- Levels are chosen from sklearn's own `cost_complexity_pruning_path`, picking alphas that land
  nearest 20/40/60/80% **node-count reduction**, so DT's axis is comparable to the MLP's sparsity axis.
- Size reports naturally as **node count + serialized bytes**, replacing params/FLOPs.

*Alternative if preferred:* `max_depth` 8 → 6 → 4 → 2. Simpler to explain, but it is capacity
reduction before training, not compression of a trained model — a different intervention.
**This is the one open decision in this spec.**

### 3d — Zoo total

| Family | fp32 | compressed | total |
|---|---|---|---|
| MLP(128,64,32) | 30 | 180 | 210 |
| Logistic regression | 9 | 9 | 18 |
| DecisionTree | 9 | 36 | 45 |
| **Total** | **48** | **225** | **273** |

**Runtime estimate: 1–2 hours of compute.** Phase 1 fitted 120 MLPs in ~69 min; QAT and pruning
fine-tune from existing weights with fewer epochs than training from scratch, and PTQ needs no
training at all (~5 s per conversion, measured in the MDE pilot). Phase 2 is a 1–2 day job including
verification, not a 3-week job.

---

## 4. Non-negotiables carried in

1. **`os.environ['TF_USE_LEGACY_KERAS'] = '1'` before `import tensorflow`** in every script. TFMOT
   requires Keras 2. `Phase 1/06_ENVIRONMENT_PROVENANCE.md` records that all 144 base models were
   trained under `tf_keras` 2.21.0 — compressing them under Keras 3 is not possible and the failure
   would surface late.
2. **Every int8 conversion needs a `representative_dataset` drawn from a held-out split of the
   SOURCE, never the target** (Rule 11, and `CLAUDE.md` item 2). Without it the int8 model degrades
   in a way that looks exactly like the project's headline finding but is a conversion artifact.
   Reuse `harness.py`'s existing source calibration split — do not invent a second one.
3. **Paired design.** Every variant records the `base_model_id` of its exact fp32 parent and the full
   seed triple. Phase 3 reports per-seed differences against that parent; this cannot be retrofitted.
4. **Phase 2 must not mutate Phase 1's output.** The 144 fp32 `.keras`/`.joblib` files are inputs,
   read-only.
5. **One config file drives the sweep** (plan requirement). 273 artifacts is not a manual job.

---

## 5. Acceptance criteria — all six, before Phase 3 consumes the zoo

| # | Check | Pass condition |
|---|---|---|
| 1 | **Paired-design integrity** | Every variant in the accounting table names an existing `base_model_id` + seed triple. Zero orphans, zero variants whose parent is missing. |
| 2 | **Base models untouched** | All 144 Phase 1 model files byte-identical (SHA-256) before vs. after the sweep. |
| 3 | **int8 PTQ regression check** | For MLP(128,64,32) on the 4 frozen directions × 10 seeds, new PTQ variants reproduce `Phase 1/scripts/results_mde_pilot.json`'s int8 cross-network macro-F1 **to 4 decimals**. |
| 4 | **Sparsity actually achieved** | Each pruned variant's measured zero-fraction is within ±2% of its nominal level, computed from the exported weights. |
| 5 | **Accounting table complete** | Every one of the 273 variants has param count, nonzero-param count, on-disk size in bytes, and FLOPs/MACs (or node count + bytes, for DT). No nulls. |
| 6 | **Rule 11 compliance asserted in code** | The conversion path asserts the representative dataset came from the source calibration split, and the manifest records which split was used. |

**Criterion 3 is the important one.** The MDE pilot already ran this exact PTQ conversion on these
exact models and recorded the results — so the sweep's conversion path can be checked against a
known-good reference rather than merely inspected. If it fails, the sweep's conversion differs from
the validated one and nothing downstream should be trusted. This is the same style of isolation check
as D1's criterion 4, which is what caught the v1.0 freeze error.

---

## 6. Pre-registered expectations — fixed before any result exists

Recording these now so outcomes are not read post-hoc:

- **int8 PTQ will show no detectable effect on 2 of the 4 directions.** The MDE pilot already measured
  this: `NF-ToN-IoT → NF-CIC2018` (|d_gap|/MDE = 0.79) and `NF-BoT-IoT → NF-ToN-IoT` (0.64) sit below
  their own paired noise floors, and the gate check confirmed both are robust, well-above-baseline
  models on every seed. **These are real nulls, not floor artifacts, and they are expected.** A null
  at the mildest compression level is a result.
- **Pruning at 80% is where an effect should appear**, if anywhere. If 80% sparsity *also* produces no
  measurable degradation, that is itself a finding — it would empirically confirm
  `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` §6's claim that this architecture is over-parameterised
  for a six-feature task, rather than leaving it as an argument.
- **QAT should matter only where PTQ bites.** QAT exists to recover accuracy quantization destroys;
  on directions where int8 destroys nothing measurable it has nothing to recover. Expect QAT ≈ PTQ on
  those two directions.
- **Per-direction noise floors differ by ~33×** (paired MDE 0.0019 → 0.0636,
  `Phase 1/scripts/results_mde_pilot.json`). **Every Phase 2/3 result must be read against its own
  direction's MDE, never a single project-wide threshold.**

---

## 7. Optional addendum — compressing MLP(32,16) to prove the measurability limit

Not required by the plan; listed so it can be added or dropped without touching the primary result.

`04_MLP_ARCHITECTURE_DECISION.md` §6 argues that MLP(32,16) — the *best* transferer in the sweep — is
too small for compression to be measurable (int8 saves 2.5 KB against 20–100 µs of interpreter
overhead). Running the same grid on MLP(32,16) would turn that argument into a measurement, which is
a stronger limitations section. Cost: ~another 150 retraining runs, ~1 hour. **Secondary: do it only
once the primary zoo passes §5.**

---

## 8. Outputs

| Path | Contents |
|---|---|
| `Phase 2/scripts/compression_sweep.py` | the sweep driver |
| `Phase 2/scripts/sweep_config.yaml` (or `.json`) | the single config file the plan requires |
| `Phase 2/models/` | the zoo, 273 artifacts, named by extended `base_model_id` |
| `Phase 2/scripts/results_compression_accounting.json` | the accounting table (criterion 5) |
| `Phase 2/scripts/results_phase2_verification.json` | the six acceptance-criteria results |
| `Phase 2/07_CHANGELOG.md` | append-only, per project convention |

**Naming convention**, extending Phase 1's `base_model_id`:

```
keras_mlp_128-64-32_Bot-IoT_s7-11-3__ptq-int8
keras_mlp_128-64-32_Bot-IoT_s7-11-3__qat-int8
keras_mlp_128-64-32_Bot-IoT_s7-11-3__prune-60
decision_tree_default_NF-ToN-IoT_s7-11-1__ccp-40
logistic_regression_default_Bot-IoT_s7-11-0__wq-int8
```

The parent id is the prefix before `__`, so the paired link is readable from the filename and
machine-recoverable without a lookup table.

---

## 9. Then, and only then

1. Log the run in `Phase 2/07_CHANGELOG.md` — the six criteria results, the zoo size, what moved.
2. Report the accounting table as generated output, never hand-typed (this project has already logged
   one error from a hand-typed table — `Phase 1/07_CHANGELOG.md`, Error #1).
3. **Phase 3** — every variant back through the unchanged harness, with the metric policy from
   `implementation_plan.md` §5 (fixed-0.5 macro-F1 **and** ROC-AUC **and** source-calibrated-threshold
   macro-F1 as co-primaries, plus the calibration-vs-capacity labelling rule).
