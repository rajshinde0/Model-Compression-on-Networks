# Phase 3 — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

Every entry answers: **what was done · what changed versus before · what it affects.**

---

## 2026-11-04 (pre-Phase-4 audit) — CORRECTION: the hypothesis is confirmed in 4 cells, not 5, and it is a DecisionTree result. One Phase 4 defect cleared.

Audited Phase 3 before opening Phase 4. **This entry supersedes the "confirmed in 5 cells" claim in
the entry below. That entry is left intact — the numbers in it are arithmetically correct; what was
wrong was treating all 5 cells as equally secure.**

### The defect: the noise floor was treated as exact when it is an estimate

`mde_cell = 2.8 · sd(d_gap) · sqrt(1/n)` uses an `sd` estimated from the cell's own `n` paired
differences. **That estimate is itself uncertain, and for small `n` it is very uncertain** — by
chi-square, the true sd can be **6.28× the estimate at n=3** and **1.83× at n=10** (95%). The
primary floor ignores this, so a cell that barely clears it has not been shown to clear anything.

Added `sd_upper_95`, `mde_conservative` and `detectable_conservative` per cell, plus a full second
decomposition under the conservative floor, emitted into both the JSON and the generated `.md`.
**`detectable_at_n` is unchanged and remains primary** — it is what `implementation_plan.md` §5
pre-registered and what the MDE pilot used. The conservative floor is a robustness check, not a
replacement. **No stored measurement changed; 116 cells / 964 rows / 46 detectable all reproduce.**

### What it changes — and it inverts the ranking

| Cell | n | d_gap | primary floor | conservative floor | survives |
|---|---|---|---|---|---|
| `NF-BoT-IoT→NF-ToN-IoT` keras_mlp(128,64,32) prune_then_int8 0.2 | 10 | **+0.0608** | 0.0576 (1.06×) | 0.1054 | **NO** |
| `NF-BoT-IoT→NF-ToN-IoT` decision_tree ccp 0.6 | 3 | +0.0275 | 0.0009 | 0.0059 (4.7×) | yes |
| `NF-BoT-IoT→NF-ToN-IoT` decision_tree ccp 0.8 | 3 | +0.0228 | 0.0010 | 0.0064 (3.5×) | yes |
| `NF-BoT-IoT→NF-ToN-IoT` decision_tree ccp 0.4 | 3 | +0.0194 | 0.0003 | 0.0018 (11.0×) | yes |
| `NF-ToN-IoT→NF-CIC2018` decision_tree ccp 0.8 | 3 | +0.0111 | 0.0004 | 0.0023 (4.8×) | yes |

**The cell with the largest effect is the only one that fails.** I had led with it in the entry
below and in `EXPERIMENTAL_DESIGN.md` §7 precisely because it was largest. Effect size and
statistical security run in opposite directions here. The DecisionTree cells, whose floors looked
suspiciously tiny and were what prompted this audit, are the robust ones — they clear a 6.3×-inflated
floor by 3.5–11×.

**Corrected claim: the hypothesis is confirmed in 4 cells, all DecisionTree `ccp_alpha`. There is no
surviving MLP evidence for the effect** — which matters, because MLP(128,64,32) is the compression
subject for Phases 2 and 4. Phase 0 and Phase 1 both found transfer to be model-family dependent;
compression-sensitivity now appears to be as well. That is a Phase 5 question.

Robustness of the rest of the story: detectable **46 → 27**, widened **5 → 4**, narrowed **41 → 23**,
narrowed-via-same-network-degrading **21 → 8**, genuine ranking gains **6 → 5**. **The qualitative
conclusion survives**: most apparent gap-narrowing is not a cross-network improvement, and genuine
ranking gains stay a small minority either way.

### Logistic regression is unmeasurable on this design, and that needs saying

LR is **fully deterministic across the model seed** — identical macro-F1 on all 3 seeds in all 7
source/target groups. So `sd(d_gap)` is exactly 0, no floor exists, and the `mde_cell > 0` guard
yields **0 of 46 detectable cells** for the whole family. Its int8 effects are real but tiny
(|`d_gap`| ≤ 0.0032). DecisionTree *does* vary across the model seed (sklearn tie-breaking), so it is
not in the same position — but with n=3 its floors are weak, which is what the conservative check
now exposes. Added `model_seed_varies` and `noise_floor_interpretable` per cell to make this legible.

**Root cause, worth stating for the limitations section:** the model seed is the *only* seed varied
within a cell — sample 7 and split 11 are fixed by `CLAUDE.md`. For families whose fit does not
depend on initialisation, that design has no replication at all. Varying the split seed would fix it
but changes the data partition, so it is a different experiment and **not** something to retrofit
into Phase 3. Recorded as a limitation.

### Phase 4 defect found and CLEARED: int8-I/O accuracy attribution

Phase 3 excluded `ptq_int8_io` and attributed its accuracy to the float-I/O sibling `ptq_int8`.
**Phase 4 benchmarks the int8-I/O artifact**, so if the two disagreed, Phase 4 would publish a
latency measured on one artifact beside an accuracy measured on another.

Tested directly: an int8-I/O-aware adapter quantizing input with the graph's own scale/zero-point and
dequantizing the output, against the float-I/O sibling, on `Bot-IoT→IoT-23` s0, `Bot-IoT→TON_IoT` s0,
`NF-BoT-IoT→NF-ToN-IoT` s3.

| Direction | float-I/O F1 | int8-I/O F1 | ΔF1 | ΔROC |
|---|---|---|---|---|
| Bot-IoT→IoT-23 | 0.736800 | 0.736800 | +0.000000 | +0.000000 |
| Bot-IoT→TON_IoT | 0.598200 | 0.598200 | +0.000000 | +0.000000 |
| NF-BoT-IoT→NF-ToN-IoT | 0.537000 | 0.537000 | +0.000000 | +0.000000 |

**Identical at reported precision. The attribution is valid and Phase 4 may proceed on it.** Expected
— same weights, same scales, the conversion merely moved inside the graph — but it was an untested
assumption underneath a Phase 4 headline table, and it is now tested.

### A wording error that contradicted this phase

`Phase 2/00_INDEX.md` and `EXPERIMENTAL_DESIGN.md` §7 both described pruning as producing a
**"byte-identical file."** Measured: pruned artifacts have **identical size** (49,096–49,124 B by
source) but **different SHA-256** from their fp32 parent. "Byte-identical" implies the model is
unchanged, which would contradict Phase 3's finding that pruning costs 32 cells their Rule 6 passes.
Corrected in both places to "identical file size, different file." The size claim — and so the
Phase 4 expectation that pruned variants measure identically on size and latency — is unaffected.

**Affects:** `phase3_analyse.py` (conservative floor, dual decomposition, determinism flags,
`same_f1_fp32` on paired rows); `results_phase3_summary.{json,md}` regenerated;
`EXPERIMENTAL_DESIGN.md` §7 (corrected confirming-cells claim, 2 findings added, pruning wording);
`Phase 2/00_INDEX.md` (pruning wording). **No measurement re-run; no frozen data touched.**

---

## 2026-11-04 (later still) — Phase 3 written into EXPERIMENTAL_DESIGN.md; two reporting defects found and fixed, one of them mine

`EXPERIMENTAL_DESIGN.md` is the "read first after any gap" document (`CLAUDE.md` read-list row 3).
Its §7 "Findings so far" carried Phases 0, 1, 2 and 4 but **no Phase 3** — it was written earlier the
same day, *before* the Phase 3 run finished, and was never revisited. Added a Phase 3 subsection;
all 26 figures in it machine-checked against `results_phase3_summary.json` (26/26). Also marked §6's
Phase 3 task block complete and corrected §4's zoo count (423 → **783**, 723 accuracy-relevant),
both stale for the same reason.

### Defect 1 — the generated-figures rule was broken again, by me

§7's Phase 2 bullet stated the MLP(32,16) int8 saving as **600 B (5,464 → 4,864 B)**. Those are the
numbers from the **pre-flight single-model smoke test**, not the 30-model arm. The generated
accounting gives **591 B (5,546 → 4,955 B)** as arm means. Corrected in place.

**This is the same defect class as Phase 1's logged Error #1** — a figure typed from memory into
prose instead of read from a `results_*.json`. The percentages quoted alongside it (11% vs 57%) were
unaffected, and `Phase 2/00_INDEX.md` had the correct 591 B all along, so nothing downstream was
built on the wrong number. Recording it anyway: the rule exists because this keeps happening, and
twice in one project is the evidence that prose figures need the same generation discipline as tables.

### Defect 2 — the generated Panel tables could not distinguish the two MLP arms

`results_phase3_summary.md` rendered cells keyed on (direction, family, technique, level) but **not
architecture**, so the MLP(128,64,32) and MLP(32,16) arms appeared as duplicate rows separable only
by their gap values — e.g. two `Bot-IoT->IoT-23 | keras_mlp | fp32_tflite` rows at 0.2146 and 0.2248.
The `architecture` field was present in the JSON cells throughout; only the Markdown emitter dropped
it. **No stored number was wrong — this was a presentation defect**, but an unreadable table is a
table that gets misquoted.

Added an `Arch` column to the Panel, which-survives and widened-cells tables in `phase3_analyse.py`,
and added `architecture` to the sort keys so the two arms sit adjacent, and to the `widened_cells`
records. Regenerated: **116 cells / 964 rows unchanged, decomposition unchanged (46 detectable,
5 widened, 41 narrowed)** — confirming the change was presentational only.

### What the disambiguation immediately revealed — a real finding that was hidden

With architecture visible, the top widened cell is specifically **MLP(128,64,32)**, and its
MLP(32,16) sibling at the same direction/technique/level is a **NULL**:

| Arch | d_gap | mde_cell | detectable |
|---|---|---|---|
| 128,64,32 | **+0.0608** | 0.0576 | **yes** |
| 32,16 | −0.0089 | 0.0239 | no |

**The cross-network cost of compression appears on the over-parameterised model and vanishes on the
right-sized one.** That corroborates Phase 2's measurability finding from the accuracy side rather
than the file-size side, and it is a Phase 5 lead. It was sitting in the JSON the whole time and was
invisible in the table.

**Affects:** `EXPERIMENTAL_DESIGN.md` §4, §6 (Phase 3 block), §7 (new Phase 3 subsection, Phase 2
figure correction), §8 (two new rows); `phase3_analyse.py` (Arch column, sort keys, widened_cells);
`results_phase3_summary.{json,md}` regenerated. **No measurement changed.**

---

## 2026-11-04 (later) — Phase 3 RUN. 1,687 records, 0 skipped. The headline number is a trap, and decomposing it is the result.

Full cross-evaluation complete: **723 accuracy-relevant variants → 1,687 records in 386 s**, zero
skipped. Analysis produced **116 cells from 964 paired rows**.
`results_phase3_records.json`, `results_phase3_summary.json` / `.md`.

### Both verification checks passed exactly

| Check | Result |
|---|---|
| fp32 **TFLite** reproduces Phase 1's fp32 **Keras** (`Bot-IoT → IoT-23` seed 0) | F1 0.5148, ROC 0.6749 — **diff `+0.000000`** |
| Paired `d_gap` reproduces the MDE pilot (same cell, `ptq_int8`) | **−0.2295 — diff `+0.000000`** |
| Rule 6 by hand (`Bot-IoT → IoT-23`, `ptq_int8`) | F1 0.7364 > bar 0.4890 ✓, ROC 0.6744 > 0.55 ✓, 10/10 seeds |

The first matters most: had fp32 TFLite differed from fp32 Keras, every compressed comparison would
have been measuring conversion error rather than compression.

### 70 of 116 cells are NULL

The compression effect sits below that cell's **own** noise floor. Reported as results, not omitted —
consistent with Phase 1, where 2 of 4 directions already showed no detectable int8 effect on robust,
above-baseline models.

### ⚠️ The headline `d_gap` number is misleading, and the decomposition is the real finding

Of 46 detectable cells: **5 widened the gap, 41 narrowed it.** Taken at face value that reads as
*"compression improves cross-network generalization"* — **and that reading is wrong.**

`gap = same − cross`, so it also narrows when the model degrades on its **own** network. Decomposed:

| Why the gap narrowed | Cells | What it actually means |
|---|---|---|
| **same-network DEGRADED**, cross held | **21** | compression hurt the model where it was supposed to be good; the gap narrowed for the wrong reason |
| cross improved, same held | 18 | *candidate* real gain — but see below |
| both degraded, same more | 2 | worse everywhere |

And of the 18 where cross-network F1 genuinely rose, **ROC-AUC tells a different story**:

| ROC-AUC behaviour | Cells | Verdict |
|---|---|---|
| flat (\|ΔROC\| < 0.01) | **6** | **calibration artifact** — the threshold moved, discrimination did not |
| improved | **6** | genuine ranking gain |
| **worsened** | **6** | **the model ranks *worse* yet fixed-threshold F1 rose** |

**So of 46 detectable cells, only 6 show a genuine cross-network ranking improvement.** Twelve of the
eighteen apparent gains are threshold effects — and six of those have the ranking actively
deteriorating while F1 climbs.

**This vindicates the three-co-primary metric policy completely.** Reporting fixed-0.5 macro-F1 alone
would have produced the headline "compression improves cross-network generalization on 41 of 46
cells," which is false. `implementation_plan.md` §5's labelling rule and the ROC-AUC co-headline are
what prevent it.

### The hypothesis IS confirmed — in 5 cells, with a clean signature

| Direction | Family | Technique | Level | d_gap | d_same | d_cross | ΔROC |
|---|---|---|---|---|---|---|---|
| NF-BoT-IoT → NF-ToN-IoT | keras_mlp | prune_then_int8 | 0.2 | **+0.0608** | −0.0008 | −0.0616 | −0.0424 |
| NF-BoT-IoT → NF-ToN-IoT | decision_tree | ccp | 0.6 | **+0.0275** | −0.0017 | −0.0292 | −0.0115 |
| NF-BoT-IoT → NF-ToN-IoT | decision_tree | ccp | 0.8 | **+0.0228** | −0.0067 | −0.0295 | −0.0063 |
| NF-BoT-IoT → NF-ToN-IoT | decision_tree | ccp | 0.4 | **+0.0194** | +0.0003 | −0.0191 | −0.0230 |
| NF-ToN-IoT → NF-CIC2018 | decision_tree | ccp | 0.8 | **+0.0111** | −0.0101 | −0.0212 | −0.0095 |

**In every one: `d_same ≈ 0`, `d_cross < 0`, and `ΔROC < 0`.** The model held its own network, lost
the unseen one, and lost genuine ranking quality doing it — not a threshold artifact. **That is the
project's research question answered in the affirmative, with the mechanism verified.**

Note the concentration: **4 of 5 are DecisionTree `ccp_alpha`**, and 4 of 5 are
`NF-BoT-IoT → NF-ToN-IoT` — the direction whose source pool is dedup-limited at 3.89 samples per
parameter. Both are leads for Phase 5, not conclusions yet.

### Which-survives map

**32 cells lost Rule 6 passes under compression**, concentrated in **MLP pruning** on
`NF-BoT-IoT → NF-ToN-IoT` and `Bot-IoT → TON_IoT` — worst case 10/10 → 5/10 seeds at 80% sparsity.
7 cells gained passes, all `Bot-IoT → TON_IoT` going 9/10 → 10/10, which given the above should be
read as threshold movement rather than improvement until checked.

This is also the practical counterweight to Phase 2's finding that pruning yields no size reduction:
**pruning costs accuracy while buying nothing on disk** — on this pipeline it is strictly a bad trade.

### Stability question answered: compression NARROWS the instability ratio

The plan asked whether compression widens or narrows the same-vs-cross seed instability
(`implementation_plan.md` §5 Phase 3). Measured on `keras_mlp(128,64,32)`, seed sd computed **within**
each direction then averaged:

| Technique | same-network seed sd | cross-network seed sd | ratio |
|---|---|---|---|
| fp32 | 0.0118 | 0.0472 | **4.01×** |
| ptq_int8 | 0.0105 | 0.0238 | **2.26×** |
| qat_int8 | 0.0145 | 0.0372 | 2.56× |
| prune 20–80% | 0.011–0.031 | 0.044–0.069 | 2.00–4.04× |
| prune_then_int8 20–80% | 0.011–0.030 | 0.021–0.030 | **0.99–1.97×** |

**Quantization roughly halves the instability ratio** (4.01× → 2.26×), almost entirely by reducing
*cross-network* seed variance (0.0472 → 0.0238). Plausible mechanism: quantization coarsens the
decision function, so seed-to-seed variation in exact boundary placement matters less. fp32's 4.01×
is the same order as Phase 0's ~6× sklearn-probe reference, which is reassuring given the different
model and toolchain.

### A bug in my own analysis, found and fixed before publishing numbers

The first version of the stability computation **pooled seed scores across sources and targets**, so
"seed sd" absorbed between-direction variance — which dominates. It reported fp32 same-network sd as
**0.0924** against Phase 0's 0.0082, a ~11× overstatement, and the ratios were meaningless (0.76×
for fp32). Fixed to compute sd **within** each direction and then average; the table above is the
corrected version. The wrong numbers never left the script.

### Decisions recorded in code, not just prose

- The **gap decomposition** and the **which-survives map** are now computed in
  `phase3_analyse.py` and emitted into both the JSON and the generated `.md`, so the "a narrowing gap
  is not an improvement" caveat travels with the data rather than living in a changelog entry.
- `detectable` is judged against each cell's **own** `mde_cell`, not the pilot's per-direction MDE —
  that figure was measured for `keras_mlp(128,64,32)` + PTQ and does not transfer to DecisionTree, LR
  or pruning. It is carried as `mde_pilot_ref` for continuity only.

**Affects:** new `Phase 3/scripts/{results_phase3_records.json, results_phase3_summary.json,
results_phase3_summary.md, phase3_crosseval_run.log}`; `phase3_analyse.py` (decomposition,
which-survives, stability fix); `Phase 3/00_INDEX.md`. No frozen data touched; no Phase 1 or Phase 2
artifact modified.

---

## 2026-11-04 — Phase 3 opened. Driver and analysis layer written; the fp32 sanity check passes exactly; one harness issue found and handled.

Scaffolded `Phase 3/` and wrote both halves of the phase: `scripts/phase3_crosseval.py` (driver,
emits unaggregated per-seed records) and `scripts/phase3_analyse.py` (the only place aggregation
happens).

### The sanity check that had to pass first, and did

Before any compressed result can mean anything, the **fp32 TFLite export must reproduce Phase 1's
Keras numbers** — otherwise the conversion path or the reconstructed scaler is wrong and every
downstream comparison is built on sand.

`keras_mlp_128-64-32_Bot-IoT_s7-11-0__fp32` evaluated on `IoT-23`:

| | macro-F1 @0.5 | ROC-AUC |
|---|---|---|
| Phase 3, fp32 **TFLite** | 0.5148 | 0.6749 |
| Phase 1, fp32 **Keras** (`results_mde_pilot.json`) | 0.5148 | 0.6749 |
| **difference** | **+0.000000** | **0.000000** |

Exact to six decimals. This validates the TFLite conversion as lossless for fp32, the
`TFLiteAdapter`, and the deterministic reconstruction of each parent's scaler from its split seed.

### A real problem found in the harness, and how it is handled

**`harness.evaluate(..., same_network=True)` uses the *calibration split* as the same-network test
set** — the same rows each variant's source-calibrated threshold was fitted on. So the
calibrated-threshold macro-F1 would be *fitted and tested on identical data*, and any `gap` built
from it would be optimistic by construction.

**Nothing earlier is invalidated** — Phase 1 and Gate 2 both used the fixed 0.5 threshold, so no
recorded number is affected. **Resolution:** the calibrated-threshold metric is recorded
**cross-network only**, which is also where it belongs conceptually — a threshold fitted on the
source exists to be applied to the *target*. Same-network reports fixed-0.5 macro-F1 and ROC-AUC
only, and each same-network record carries an explicit `_note` saying why the third metric is absent.

### Two scope decisions

- **`ptq_int8_io` excluded from accuracy evaluation.** int8-input/output exports are Phase 4
  *deployment* artifacts; feeding them float32 features is meaningless. Their accuracy is represented
  by the float-I/O sibling `ptq_int8` — the artifact the MDE pilot validated and Phase 2's criterion 3
  regression-checked. Drops ~30 variants from the accuracy set.
- **Per-cell noise floors, not a project-wide threshold.** `detectable` is judged against `mde_cell`
  = `2.8 · sd(d_gap) · sqrt(1/n)` computed from that cell's **own** observed spread. The Phase 1
  pilot's per-direction MDE is carried as `mde_pilot_ref` for continuity but **does not transfer** —
  it was measured for `keras_mlp(128,64,32)` + PTQ, and other families and techniques have different
  seed variance. Cells below their own floor are reported as **NULLs**, not omitted.

### Harness reuse

`harness.py` is used **unchanged**, as in Phase 2 and the MDE pilot. The sole adaptation is an
`lru_cache` wrapped around `h.load_pool` **inside the driver**, so the four 250k-row target parquets
aren't re-read ~900 times; the file on disk stays byte-identical. Measured cost after caching:
**~0.8 s per evaluation**, so the full run is ~12 min rather than the ~45 min first estimated.

**Affects:** new `Phase 3/{00_INDEX.md, 07_CHANGELOG.md, scripts/phase3_crosseval.py,
scripts/phase3_analyse.py, evidence/}`. No measurement recorded yet — the full run waits on the
Phase 2 MLP(32,16) arm so both architectures are evaluated in one pass.
