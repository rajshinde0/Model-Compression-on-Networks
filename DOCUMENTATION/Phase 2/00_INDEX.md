# Phase 2 — Index

**Phase:** 2 — Compression sweep + model zoo
**Opened:** 4 November 2026 · **Plan of record:** `../../implementation_plan.md` §5 Phase 2
**Data:** `../Phase 0/frozen/` — version in `MANIFEST.json`; see `frozen/README.md`
**Inputs:** `../Phase 1/models/` — 144 fp32 base models, **read-only**

---

## Status

| # | Task | Status |
|---|---|---|
| 1 | Spec + acceptance criteria written | ✅ 4 Nov — `01_COMPRESSION_SWEEP_SPEC.md` |
| 2 | DecisionTree compression path | ✅ 4 Nov — **`ccp_alpha`** approved; lands within 0.4% of every target node reduction |
| 3 | Sweep driver + single config file | ✅ `compression_sweep.py` + `sweep_config.json` |
| 4 | MLP(128,64,32): fp32 · PTQ · PTQ-int8-io · QAT · pruning ×4 · prune+int8 ×4 | ✅ 360 variants |
| 5 | Logistic regression: int8 weight quantization | ✅ 18 variants |
| 6 | DecisionTree: `ccp_alpha` sweep | ✅ 45 variants |
| 7 | Compression accounting table | ✅ `results_compression_accounting.md` — **generated** |
| 8 | **Six acceptance criteria verified** | ✅ **6 of 6 PASS.** Criterion 3 exact on 40 comparisons |
| 9 | Optional: same grid on MLP(32,16) to prove the measurability limit | ✅ 4 Nov — 360 variants. **The §6 limitation is now measured: int8 saves 591 B (11%) vs 27.45 KB (57%) on the compression subject.** |

**Zoo: 783 variants, 765 artifacts** across 3 sources and 2 architectures. Runtime 2,631 s + 1,675 s
= **72 min**, CPU-only. **All six criteria PASS across all 783.**
*(Larger than the spec's 273 because `ptq_int8_io`, `prune_then_int8` and the optional MLP(32,16) arm
were all added on measured evidence — see `07_CHANGELOG.md`.)*

### Headline results — see `07_CHANGELOG.md` for the full write-up

- **Pruning gives no on-disk size reduction at any level, with or without int8.** 80% sparsity →
  **identical file size, different file** (hashes differ — the weights really are zeroed; only the
  dense storage layout is unchanged). In this pipeline pruning is an **accuracy** intervention, not a
  size one, and the 240 pruned variants should be expected to measure **identically on size and
  latency** in Phase 4 while differing on accuracy — which Phase 3 confirmed they do.
- **On logistic regression int8 quantization INCREASES file size** — 1,529 B → 1,677 B
  (**+148 B, +9.7%**), consistent across all 9 source/seed pairs. The quantization metadata exceeds
  the weight saving on a 7-parameter model. The saving sequence across model scales is
  57% → 11% → **−9.7%**.
- **Measured int8 saving is 27.45 KB (57%)**, not the 34.1 KB `PI_SETUP.md` §3 computed.
- **QAT is the smallest artifact** — 15.93 KB, 67% below fp32.
- **DecisionTree `ccp_alpha` is the one family where compression shrinks the artifact** — 19.1 KB →
  4.9 KB at 80% node reduction.
- **The over-parameterisation limitation, measured:** on MLP(32,16) — the *best* transferer in the
  Phase 1 sweep — int8 saves **591 B (11%)** against **57%** on MLP(128,64,32), because int8's
  per-tensor quantization metadata costs roughly a fixed amount while weight savings scale with
  parameter count. **There is no scale at which this task's best architecture also compresses
  usefully.**

---

## Scope facts that differ from the plan's original text

- **3 sources, not 4.** Gate 2 froze the population at 4 directions from 3 sources; `UNSW-NB15` is no
  longer the source of any surviving direction. Not a cut — see spec §2.
- **MLP(128,64,32) is the compression subject**, per `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` — the
  only swept architecture whose int8 savings are measurable on a Pi 3.
- **DecisionTree compression was never specified by the plan.** Spec §3c fills the gap.

---

## Non-negotiables

1. **`TF_USE_LEGACY_KERAS=1` before `import tensorflow`.** TFMOT needs Keras 2; all 144 base models
   were trained under `tf_keras` 2.21.0 (`Phase 1/06_ENVIRONMENT_PROVENANCE.md`).
2. **Every int8 conversion needs a `representative_dataset` from a held-out split of the SOURCE**,
   never the target (Rule 11 · `CLAUDE.md` item 2).
3. **Paired design** — every variant names its exact fp32 parent and seed triple. Cannot be retrofitted.
4. **Phase 1's models are read-only.** Acceptance criterion 2 verifies this by hash.
5. **Read every result against its own direction's MDE**, not a project-wide threshold — the paired
   noise floor varies ~33× across directions (`Phase 1/scripts/results_mde_pilot.json`).
6. Figures are **generated** from `results_*.json`, never typed. Phase 1 logged an error from a
   hand-typed table; don't repeat it.

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `01_COMPRESSION_SWEEP_SPEC.md` | **The spec and its six acceptance criteria. Binding.** |
| `07_CHANGELOG.md` | Append-only. Newest at the top. Never rewrite. |
| `scripts/` | Sweep driver, config, and every `results_*.json` alongside it |
| `models/` | The compressed zoo |
| `evidence/` | HTML pages for anything shown to the guide |
