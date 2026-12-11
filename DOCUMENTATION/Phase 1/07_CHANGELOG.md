# Phase 1 — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

Every entry answers: **what was done · what changed versus before · what it affects.**

---

## 2026-09-07 — Documentation debt closed: all six outstanding gaps from the 6 Sep audit now recorded

Every figure below was re-verified against its source file before being written down; none was
restated from memory. Items are the six gaps the doc audit and close-out sweep left open.

**1. Which Keras actually executed — was recorded nowhere.** New
`Phase 1/scripts/capture_environment.py` → `results_environment.json` captures it as a *generated*
artifact (regenerate; do not hand-edit), and new `Phase 1/06_ENVIRONMENT_PROVENANCE.md` is the
readable record. **Confirmed live: `tf.keras` resolves to `tf_keras.api._v2.keras` — Phase 1's MLPs
were trained under Keras 2 (tf-keras 2.21.0), not the Keras 3.15.1 also installed in the venv.**
Full stack: Python 3.12.10, TF 2.21.0, TFMOT 0.8.1, sklearn 1.9.0, pandas 3.0.5, numpy 2.5.2,
pyarrow 25.0.1, zero GPU devices (CPU-only — TF ≥ 2.11 has no native-Windows GPU support, so all
Phase 1 timings are CPU numbers). This is `CLAUDE.md`'s #1 silent-failure item and it now has a
durable home.

**2. Phase 0's RandomForest figures are not reproducible on this stack** — recorded in
**`Phase 0/07_CHANGELOG.md`**, not here, because the affected numbers live in Phase 0 documents and
`PHASE0_TEAM_REFERENCE.md` is a frozen dated snapshot that must not be edited. Entry states: 171
fields exceeded tolerance, RF-only (up to ~0.09 `rf_f1`, ~0.16 `rf_pred_pos`), zero `nn_*` flagged,
DT at rounding level; **no verdict changed**; the exposure is confined to Phase 0's historical
reporting because RF is not a Phase 1 family; root cause deliberately not chased. Flagged as a
limitations-section item with per-document guidance (`04`, `08`, `11`, the reference doc).
*Also noted there:* Phase 0's changelog states "newest at the top" but has been maintained
oldest-first — the entry follows actual practice and records the discrepancy rather than reordering
an append-only log.

**3. Samples per parameter, 1.10 → 3.89** (`Phase 0/06_PREPROCESSING_CONTRACT.md` Rule 12c).
Verified: 12,806 / 11,649 = 1.099 (v2.0) → 45,270 / 11,649 = 3.886 (v2.1). Written up honestly as
**a 3.5× improvement that is still thin** — D1 turned a severe problem into an uncomfortable one, and
because the pool is dedup-limited the ratio cannot be improved further without changing the feature
set. Every prior mention on disk still said 1.1.

**4. NF-BoT-IoT's source prior moved 6.07% → 26.69%** (Rule 12b). Verified against
`MANIFEST.v2.0.bak.json` vs live `MANIFEST.json`: 777/12,806 → 12,084/45,270, a 4.4× shift. Recorded
with a warning, because source prior is a **pre-registered analysis stratum**: NF-BoT-IoT sat near
Bot-IoT's degenerate end under v2.0 and now sits mid-range next to NF-ToN-IoT. Any pre-D1 result
quoting 6.07% describes a pool that no longer exists.

**5. The pool is dedup-limited, not cap-limited** (Rule 12a). Verified: 33,186 distinct attack rows
out of 37,628,460 raw (**99.91% duplicate rate**); pool stops at 45,270, **104,730 short of the
150,000 cap**. Written as a standing rule — record which bound a pool hit, because *"we could collect
more"* is true for a cap-limited pool and false for a dedup-limited one. **Consequence now stated
explicitly: re-sampling NF-BoT-IoT again cannot produce a larger pool, and the held 6 GB raw bag has
no further computational use.**

**6. The architecture trade-off as an inherited design cost** — new §6 in
`Phase 1/04_MLP_ARCHITECTURE_DECISION.md`, with the full causal chain: cross-network design → three
incompatible flow extractors → only six features survive alignment → the task needs very little
capacity → but compression is only measurable at a size the task does not need. **Conclusion: any
model large enough for compression to be measurable here is already over-parameterised for the
task.** Includes explicit write-up guidance to frame it as a bound on external validity rather than
as "we only had six features," which would read as a data-collection failure. Notes that this and the
3.89 samples/parameter limitation close on each other — the architecture cannot shrink without losing
measurability, and the pool cannot grow because of the same six-feature contract.

**Affects:** new `Phase 1/06_ENVIRONMENT_PROVENANCE.md`, `Phase 1/scripts/capture_environment.py`,
`Phase 1/scripts/results_environment.json`; `Phase 0/07_CHANGELOG.md` (RF limitations entry);
`Phase 0/06_PREPROCESSING_CONTRACT.md` (Rule 12a dedup-limited, 12b prior shift, 12c
samples/parameter); `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` (new §6);
`Phase 1/00_INDEX.md` (document map completed — it was missing rows for docs 03–06).
No measurement changed; no frozen data touched.

---

## 2026-09-07 — Calibration drift recorded as a Phase 3 metric-policy change (plan → v2.5); `TEAMMATE_INSTRUCTIONS.md` retired

### Calibration-drift finding → plan-level change

The 7 Sep MDE pilot found that where int8 quantization has any measurable effect on this
architecture, its dominant observed mechanism is **calibration drift, not capacity loss** — the model
still ranks attacks above benign as well as it did, and only the position of the fixed 0.5 cut has
moved. This is the same mechanism as Phase 0 failure **Mechanism 3** (`PHASE0_TEAM_REFERENCE.md` §5),
now appearing in *compression* rather than in *transfer* — the third time this project has hit that
pattern in a different part of the pipeline.

**Evidence, classified across all 4 frozen directions before writing anything** (from
`results_mde_pilot.json` + `results_gate_check.json`, `keras_mlp(128,64,32)`, 10 seeds each):

| Direction | ΔF1 (int8−fp32) | ΔROC | Δpred-pos | paired MDE n=10 | Classification |
|---|---|---|---|---|---|
| Bot-IoT → IoT-23 | **+0.1998** | **+0.0008** | −0.0320 | 0.0636 | **CLEAN calibration drift** |
| Bot-IoT → TON_IoT | +0.0480 | +0.0197 | −0.0050 | 0.0186 | **MIXED** — ROC moves too |
| NF-ToN-IoT → NF-CIC2018 | −0.0110 | −0.0017 | +0.0167 | 0.0118 | no detectable effect |
| NF-BoT-IoT → NF-ToN-IoT | −0.0012 | −0.0170 | +0.0006 | 0.0019 | no detectable effect |

**Observed cleanly on 1 of 4 directions — deliberately not generalised beyond that.** One further
direction shows a detectable effect but with ROC-AUC *also* moving (+0.0197), so part of its F1 gain
is a genuine ranking change and it must not be reported as calibration-only. The remaining **2 of 4
show no detectable compression effect at all** at n=10 — and per the gate check, both are robust,
well-above-baseline models on every seed for both fp32 and int8, so those are **real nulls, not
degenerate models agreeing at the floor**. The calibration interpretation applies only to the
directions that actually have an effect to interpret.

**Plan change (`implementation_plan.md` §5, v2.4 → v2.5):**
- **(c) the source-calibrated threshold is raised from a secondary column to CO-PRIMARY.**
  Fixed-0.5 macro-F1 is explicitly stated as *not sufficient on its own* as the Phase 3 headline; all
  three — fixed-0.5 macro-F1, ROC-AUC, source-calibrated-threshold macro-F1 — are reported together
  per variant.
- **(d) new mandatory labelling rule:** any compression result where ROC-AUC is flat but
  fixed-threshold macro-F1 moves **must** be labelled a calibration effect, not a capacity effect,
  with the reason stated (reporting the first as the second overstates compression's cost).
- The evidence block above is recorded inline in §5 with its 1-of-4 / mixed / 2-null breakdown, so
  the policy's basis is visible to anyone reading the plan rather than implied.

**Adopted as policy on 1 clean case plus 1 mixed case, not because the pattern is general** — it is
cheap insurance against misreading a result, and Phase 3 could not recover the distinction after the
fact if it were not recorded per variant from the start.

**Also corrected in the same §5 pass:** the live plan still carried the "pairing *hurts*" wording
withdrawn earlier today as an overclaim (ratios of 0.92–0.93× are not distinguishable from 1.00× at
n=10, ±40% sampling error on an sd). Replaced in place with "**no measurable benefit**", with the
sampling-error caveat stated and the unchanged practical consequence (pairing cannot be assumed to
work; a uniform seed budget is not safe).

### `TEAMMATE_INSTRUCTIONS.md` retired

Moved to `DOCUMENTATION/_archive/` — **archived, not deleted**, matching this project's existing
convention (`cleanup_phase0.ps1` and `Phase 0/_archive`): two frozen changelogs reference it, one as
its creation record and one recording that `Phase 1/` was scaffolded per its §7.1, so a hard delete
would turn those entries into unverifiable assertions. New `DOCUMENTATION/_archive/README.md` states
what it was, why it was retired, and which files now own its content.

Why retired: written 24 Aug for "Members B, C and D" — a team that does not exist — and its content
had been superseded piecewise by `CLAUDE.md` (reading order, conventions), the phase `00_INDEX.md`
files and `PROJECT_STATUS.html` (folder map, status), `06_PREPROCESSING_CONTRACT.md` (rules) and
`PHASE0_TEAM_REFERENCE.md` (what Phase 0 established). At retirement it still stated the study
population as 6.

**One live reference updated:** `Phase 0/00_INDEX.md` §"New to the project?" now points at
`CLAUDE.md` → `PHASE0_TEAM_REFERENCE.md` → `PROJECT_STATUS.html` instead. All other references are in
frozen documents (`Phase 0/07_CHANGELOG.md` ×3, `Phase 1/07_CHANGELOG.md` ×3,
`Phase 1/01_IMPROVEMENT_BACKLOG.md` ×5, `PHASE1_KICKOFF_EMAIL.md` ×1) and were deliberately left
carrying the old path — correct for their date.

**Affects:** `implementation_plan.md` (v2.4 → **v2.5**, §5 threshold policy + new evidence block +
"hurts" correction); `DOCUMENTATION/TEAMMATE_INSTRUCTIONS.md` → `DOCUMENTATION/_archive/`; new
`DOCUMENTATION/_archive/README.md`; `Phase 0/00_INDEX.md`.

---

## 2026-09-07 — `PROJECT_STATUS.html` brought current (it was 4 gates stale), and every plan-version pointer de-versioned

**The problem.** `PROJECT_STATUS.html` is the file `Phase 0/00_INDEX.md`'s document map labels
*"Live project status — open this first"* — and it was frozen at 23 Aug. It stated **"GATE 2 — NOT
YET RUN"** (it passed 6 Sep), **"study population — 6 directions, pending Gate 2"** (frozen at 4),
frozen datasets at **v1.0-2026-08-23** (never even updated to v2.0, let alone v2.1), plan v2.1 (now
v2.4), and a "this week" list covering 24–30 Aug. It is also the artifact a guide or examiner would
open first — directly relevant to the still-open guide conversation, which cannot sensibly happen
while the live status board contradicts the thing being conveyed.

**What was corrected** (all in place — this is a live status board, not an append-only or dated
artifact):
- Header, KPI strip (population 6 → **4**, weeks remaining), and both standing-status boxes. The
  "scope is settled / the guide signed off" box was **inverted into a red open item**: the 24 Aug
  sign-off was on a 6-direction population, and the guide has not been told it is now 4.
- Phase-status table (Phase 1 → complete; Pi row → acceptance test overdue; Phase 2 → no longer
  "BLOCKED on Gate 2").
- Gate 2 box: "NOT YET RUN" → **PASSED at its floor, 4 of 7, 3 in Panel 1**, with the restated
  criterion and a pointer to the generated `results_gate2_table.md`.
- §2 rewritten: the 6-row candidate table replaced with the 4 frozen directions, plus a new
  "dropped at Gate 2" table giving the real mechanism for each drop (RF-carried in Phase 0;
  smooth-model ROC inversion; outright failure), and a box stating the two drops are *a finding,
  not attrition*. Panel split 4/2 → **3/1**.
- Framing box: "3 of 6" → **3 of 4**, reframed from a weakness to a strengthened position.
- §3: mechanism taxonomy corrected **12/22/7 → 12/18/11** (this was the superseded count, still live
  on the page); a Gate 2 confirmation row added; the Phase 0 seed-stability figure left as-is but
  flagged as probe-era with a pointer to the current Phase 1 measurement rather than silently
  substituting a number I could not trace to a results file.
- §4 deliverables: `edi_data.py` row flipped from **"DONE"** to **"DO NOT IMPORT / SUPERSEDED"** —
  it was advertising a loader that `CLAUDE.md` forbids; Phase 1 artifacts added; versions replaced
  with pointers.
- §5 "this week" rewritten for 7–13 Sep, led by the guide conversation.
- §6 risk register: Gate 2-fails risk closed; two new live risks added (**population has no margin**;
  **compression effect below the noise floor on half the population**).
- §7 and the footer: provenance updated to the Phase 1 results files, with an explicit
  "where this page and a `results_*.json` disagree, the results file wins".

**Plan-version pointers de-versioned, not corrected** — per Rule 14, a restated version number goes
stale by construction; a versionless path pointer cannot. Fixed in `Phase 1/00_INDEX.md` (×2, said
v2.2), `TEAMMATE_INSTRUCTIONS.md` (×2 plan + ×2 frozen-data), and `Phase 0/00_INDEX.md` (said
v2.0 — found only by the post-edit verification grep, not the initial survey). Verification grep
after the edits returns no remaining plan-version restatement in any live document.

**Affects:** `DOCUMENTATION/PROJECT_STATUS.html` (substantially rewritten); `Phase 1/00_INDEX.md`;
`DOCUMENTATION/TEAMMATE_INSTRUCTIONS.md`; `Phase 0/00_INDEX.md`.

---

## 2026-09-07 — Correction to the same-day 4-direction MDE entry: gate-checked, overclaim withdrawn, confound named

**Not editing the entry below this one — appending instead, per the append-only rule. Three things in
it were wrong or overclaimed; this entry corrects all three plus a gate check that had to happen
first, since it could have invalidated the headline row.**

### Gate check: is the 26.38× variance reduction a robust model, or two dead models agreeing?

New `Phase 1/scripts/gate_check.py` (reuses `mde_pilot.py`'s model construction — no retraining, no
requantization logic duplicated) computed the diagnostic the pilot never recorded: trivial baseline
and predicted-positive rate, alongside macro-F1 and ROC-AUC, for all 4 directions × 10 seeds × both
fp32 and int8, on the target. Full data: `results_gate_check.json`/`.md`.

| Direction | Baseline | fp32 F1 (mean) | fp32 ROC | fp32 clears bar | int8 F1 (mean) | int8 ROC | int8 clears bar |
|---|---|---|---|---|---|---|---|
| `NF-BoT-IoT → NF-ToN-IoT` | 0.3903 | 0.4896 | 0.6300 | **10/10** | 0.4884 | 0.6131 | **10/10** |
| `NF-ToN-IoT → NF-CIC2018` | 0.4681 | 0.6283 | 0.8219 | **10/10** | 0.6173 | 0.8202 | **10/10** |

**Answer: no, neither is degenerate.** Both directions clear `macro-F1 > baseline + 0.02 AND
ROC-AUC > 0.55` on **every one of the 10 seeds, for both fp32 and int8**, by comfortable margins
(F1 margin 0.078–0.16 above baseline; ROC 0.61–0.82, well clear of 0.55). `NF-ToN-IoT → NF-CIC2018`
in particular is the strongest-ranking direction in the entire pilot (ROC ≈0.82 for both models).
**The 26.38× variance reduction on `NF-BoT-IoT → NF-ToN-IoT` reflects genuine model robustness under
quantization, not an artifact of two dead models agreeing at the floor.** This label is now attached
wherever that number is cited; the entry below this one did not have it and should be read with this
correction attached.

### Correction 1 — the effect-vs-MDE test applied to all four, using the right quantity

The entry below compared mean `|d_cross|` to MDE for one direction only, and conflated it with the
paired quantity. `d_gap` (signed) is what Phase 3 reports; `mean_d_cross` is a different quantity.
Both, against each direction's own paired MDE(n=10):

| Direction | mean d_gap (signed) | MDE n=10 | \|d_gap\|/MDE | mean \|d_cross\| | \|d_cross\|/MDE | Detectable at n=10? |
|---|---|---|---|---|---|---|
| Bot-IoT → IoT-23 | −0.1960 | 0.0636 | **3.08×** | 0.1998 | 3.14× | **YES** |
| Bot-IoT → TON_IoT | −0.0442 | 0.0186 | **2.38×** | 0.0480 | 2.59× | **YES** |
| NF-ToN-IoT → NF-CIC2018 | +0.0093 | 0.0118 | **0.79×** | 0.0111 | 0.94× | **NO** |
| NF-BoT-IoT → NF-ToN-IoT | +0.0012 | 0.0019 | **0.64×** | 0.0015 | 0.78× | **NO** |

**2 of 4 directions are below their own noise floor at n=10: `NF-ToN-IoT → NF-CIC2018` and
`NF-BoT-IoT → NF-ToN-IoT`.** Per the gate check above, this null is not a floor artifact — these are
robust, well-above-baseline models genuinely showing no quantization effect resolvable at this seed
count. **A null is a result, not an embarrassment: on half the frozen population, this architecture's
compression effect (if any exists) is too small to see at n=10.** The other 2 directions — both
Bot-IoT-sourced — show effects 2.4–3.1× their own MDE, unambiguously detectable.

### Correction 2 — "hurts" was an overclaim

The sampling CI on an sd estimated from n=10 is roughly ±40%. Ratios of 0.93× and 0.92× are not
distinguishable from 1.00× at that precision — "hurts" claimed a directional effect the data cannot
support. **Corrected characterization: "no measurable benefit"**, not "hurts," for both `Bot-IoT →
IoT-23` (0.93×) and `Bot-IoT → TON_IoT` (0.92×) wherever cited going forward. Checked
`results_mde_pilot.md` for the word — **it was never there**; the generator (`generate_mde_pilot_md.py`)
only emits the numeric ratio, never a qualitative label, so no edit was needed to that file. The word
appears only in the entry below this one, which is not being edited. **The practical recommendation
is unchanged**: pairing cannot be assumed to work, and a uniform seed budget across directions is not
safe — both conclusions hold regardless of whether the true ratio is 0.93× or 1.00×.

### Correction 3 — the source-level claim is confounded; naming it rather than resolving it

The entry below states plainly that the pairing-benefit pattern "tracks the source, not chance" and
calls it "a source-level pattern." **That overstates what 4 directions can show.** Across the frozen
population, three candidate explanations are **perfectly collinear**: (1) **source identity** —
Bot-IoT vs. NF-ToN-IoT/NF-BoT-IoT; (2) **source benign prior** — Bot-IoT 0.067% vs. NF-ToN-IoT 20.95%
vs. NF-BoT-IoT 26.69%; (3) **feature schema** — Bot-IoT/TON_IoT use the original Argus/Zeek
extractors, NF-ToN-IoT/NF-BoT-IoT use the NetFlow re-extraction. Every direction where pairing shows
no measurable benefit is Bot-IoT-sourced, low-benign-prior, and original-schema simultaneously; every
direction where it helps is NF-*-sourced, higher-benign-prior, and NetFlow-schema simultaneously.
**With only 4 directions and 2 distinct sources on each side of the split, this is not statistically
separable — restated as a hypothesis, not a finding:** pairing's effectiveness *may* depend on source
identity, source benign prior, feature schema, or some combination, and **this population cannot
distinguish between them.** Resolving it would need a direction that breaks the collinearity (e.g. a
low-benign-prior NetFlow source, or a high-benign-prior original-schema source) — none exists in the
current frozen population.

**Affects:** new `Phase 1/scripts/gate_check.py`, `results_gate_check.json`/`.md`. No file from the
entry below was edited. `results_mde_pilot.md` checked, not modified (word never present).

---

## 2026-09-07 — MDE pilot extended to all 4 frozen directions: the range widens, and pairing-hurts is not a one-off

**No retraining** — the two new directions' fp32 base models (`Bot-IoT`, `NF-BoT-IoT`, 10 seeds each,
`keras_mlp(128,64,32)`) already existed in `Phase 1/models/`; verified present before running.
`Phase 1/scripts/mde_pilot.py`'s `DIRECTIONS` list extended to all 4 and re-run in place (same
protocol as the 2-direction pilot); `results_mde_pilot.json`/`.md` regenerated to cover all 4.
Runtime 464s.

| Direction | sd(d_gap), paired | raw sd, unpaired | variance reduction | paired MDE n=10 | mean \|d_cross\| |
|---|---|---|---|---|---|
| Bot-IoT → IoT-23 | 0.0718 | 0.0668 | **0.93× — hurts** | 0.0636 | 0.1998 |
| Bot-IoT → TON_IoT | 0.0210 | 0.0192 | **0.92× — hurts** | 0.0186 | 0.0480 |
| NF-ToN-IoT → NF-CIC2018 | 0.0134 | 0.0356 | 2.66× — helps | 0.0118 | 0.0111 |
| NF-BoT-IoT → NF-ToN-IoT | 0.0022 | 0.0576 | **26.38× — helps enormously** | 0.0019 | 0.0015 |

**The range widens — substantially, at the low end.** The 2-direction pilot's 0.012–0.064 undersold
how tight the best case can be: `NF-BoT-IoT → NF-ToN-IoT`'s paired MDE (0.0019) is **6× tighter**
than the previous low bound. True range across the frozen population: **0.0019–0.0636, a ~33×
spread**, not the ~5× the 2-direction pilot suggested. The high end is unchanged — `Bot-IoT → IoT-23`
remains the worst case.

**Pairing-hurts is not a one-off — it's 2 of 4, and it tracks the source, not chance.**
`Bot-IoT → TON_IoT` also shows variance ratio <1 (0.92×), essentially matching `Bot-IoT → IoT-23`'s
0.93×. **Both directions sourced from Bot-IoT show pairing failing to help; both directions sourced
from NF-ToN-IoT/NF-BoT-IoT show it working very well** (2.66× and 26.38×). This lines up with
Bot-IoT's own known pathology: 101 distinct benign rows, 0.067% benign prior — the most degenerate
source in the study (`06_PREPROCESSING_CONTRACT.md` Rule 12c's own example). A model trained on that
little benign signal is unstable enough across seeds that the "shared additive seed nuisance" pairing
assumes to cancel does not hold. This is now a source-level pattern, not an artifact of one direction.

**Seed budget: a single number is not safe across the population.** At n=10:
- `NF-ToN-IoT → NF-CIC2018` (MDE 0.0118) and `NF-BoT-IoT → NF-ToN-IoT` (MDE 0.0019) are already
  fine-grained — no case for more seeds.
- `Bot-IoT → TON_IoT` (MDE 0.0186) is adequate; doubling to 20 seeds would tighten it to ≈0.013,
  optional, not urgent.
- **`Bot-IoT → IoT-23` (MDE 0.0636) is the real problem, and more seeds barely fix it**: MDE scales
  as 1/√n, so matching the other directions' resolution (~0.02) would need **≈100 seeds** — not
  practical. Doubling to 20 seeds only reaches ≈0.045. **Recommendation: do not chase this direction's
  resolution with seed count.** Its compression curve should be reported with an explicitly wider
  uncertainty band, and the project should rely on the fact that the effect actually observed there
  (0.1998) is more than 3× its n=10 MDE regardless — large effects remain detectable even at coarse
  resolution; only subtle ones would be missed, and subtle is not this project's finding on this
  direction.

**Not collapsed to one MDE figure, per instruction** — the table above is the reportable result; see
also the interpretation entry immediately following this one for what the pattern means for Phase 3's
headline metric.

**Live document pointers checked, not restated.** `implementation_plan.md` §5 and `Phase 1/00_INDEX.md`
non-negotiable #4 both restated the 2-direction pilot's "0.012–0.064" range as a specific figure —
already stale the moment this run finished, the exact failure mode Rule 14 exists to prevent. Fixed
here: both now point at `results_mde_pilot.json` with no numeric range restated at all, and say so
explicitly, rather than repeating a number that will go stale again next time the pilot re-runs.

**Affects:** `Phase 1/scripts/mde_pilot.py` (`DIRECTIONS` extended to 4), `results_mde_pilot.json`/`.md`
(regenerated); `implementation_plan.md` §5; `Phase 1/00_INDEX.md` non-negotiable #4.

---

## 2026-09-07 — MDE pilot: the paired noise floor measured directly, not assumed. Both prior figures were wrong; pairing itself doesn't always work.

**Why this ran.** Two MDE figures were in circulation and both answered the wrong question: the
documented "≈0.019 at 5 seeds, ≈0.013 at 10" was computed from Phase 0's sklearn-probe seed
variance over a 6-direction population that no longer exists; the raw seed sd re-measured on the
real frozen population (mean 0.0448) gives an unpaired MDE of ≈0.056 — but the plan mandates a
**paired** design, where the relevant variance is sd of the per-seed *difference*, not of the raw
values. Neither figure had ever been measured against the actual quantity Phase 3 reports.

**Method** (`Phase 1/scripts/mde_pilot.py`, `results_mde_pilot.json`/`.md`): no retraining. Loaded
the 10 existing fp32 `keras_mlp(128,64,32)` `.keras` files per source (`Phase 1/models/`,
`train_phase1.py`'s output), reconstructed the identical source/calibration split and refit the
scaler (deterministic given the same seed and data, so this reproduces the original exactly),
quantized each to int8 post-training (`tf.lite.TFLiteConverter`, `optimizations=[DEFAULT]`,
representative dataset = 200 samples from the held-out **calibration** slice of the **source**,
never the target — Rule 11). Evaluated fp32 and int8 on same-network and cross-network using
`harness.py`'s `evaluate()` **unchanged** — a `TFLiteAdapter` class gives the TFLite interpreter a
`.predict(X, verbose=0)` interface so the existing `keras_mlp` dispatch handles it with no
modification to `harness.py`. Two directions, bracketing the variance range (sds verified against
`results_phase1_summary.json` before starting: 0.0668 and 0.0356, both exact): `Bot-IoT → IoT-23`
(highest) and `NF-ToN-IoT → NF-CIC2018` (typical). Runtime 273s.

**Results:**

| Direction | sd(d_gap), paired | raw sd, unpaired | variance reduction | paired MDE n=10 | unpaired MDE n=10 |
|---|---|---|---|---|---|
| Bot-IoT → IoT-23 | 0.0718 | 0.0668 | **0.93× — pairing does not help, slightly hurts** | 0.0636 | 0.0836 |
| NF-ToN-IoT → NF-CIC2018 | 0.0134 | 0.0356 | **2.66× — pairing works well** | 0.0118 | 0.0446 |

**Pairing's benefit is direction-dependent, not a fixed correction factor — this is the pilot's
central finding.** For the typical-variance direction, pairing cuts the noise floor by more than
half, as the plan's design assumed. For the highest-variance direction, it does not — `sd(d_gap)`
is marginally *larger* than the raw unpaired sd. Bot-IoT → IoT-23 is already known
(`PHASE0_TEAM_REFERENCE.md` §6) to be wildly seed-unstable in absolute terms (e.g. seed 6's fp32
cross-F1 sits at 0.7370 against every other seed's ≈0.514); pairing assumes the seed's contribution
is a shared additive nuisance that cancels between fp32 and its compressed sibling, and that
assumption breaks down when the base model's cross-network behavior is this erratic to begin with.

**Second question — does int8 quantization change this model's behavior at all? Yes, decisively,
but not the way the fixed-0.5-threshold headline metric suggests.** `Bot-IoT → IoT-23`: mean
`|d_cross|` = 0.1998, max = 0.2226 — far above its own paired MDE (0.0636 at n=10). Checked
ROC-AUC per seed to see whether this is a ranking change or a calibration one: **ROC-AUC is
essentially unchanged across all 10 seeds** (fp32 0.657–0.679, int8 clustered tightly at
0.674–0.675, diffs mostly under 0.001, max 0.017). Inspected raw probabilities directly (seed 0):
predicted-positive rate at 0.5 falls from 99.4% (fp32) to 95.8% (int8) as output confidence
de-saturates (std 0.077 → 0.193) — quantization is shifting **calibration**, not ranking. This is
the Mechanism-3 pattern (`PHASE0_TEAM_REFERENCE.md` §5) applied to compression instead of transfer:
a macro-F1 swing at a fixed threshold that ROC-AUC shows is not a ranking failure. `NF-ToN-IoT →
NF-CIC2018` shows a smaller, more typical effect (mean `|d_cross|` 0.0111, just under its own
paired MDE; max 0.0423, above it).

**The premise of Phases 2–4 is not in question** — quantization visibly changes model behavior on
at least one frozen-population direction, by a wide margin. What changes is the *interpretation*:
Phase 3's headline (fixed 0.5 threshold) will conflate calibration drift with genuine capacity loss
on directions like `Bot-IoT → IoT-23`; the ROC-AUC co-headline (already mandated,
`implementation_plan.md` §5) is what will distinguish them, and this pilot is the first direct
evidence that the distinction matters in practice, not just in principle.

**Recommended MDE figure: report the range, not a single number.** Paired MDE at n=10 spans
**0.012 (typical direction) to 0.064 (highest-variance direction)** — a >5× range from only two
directions. Collapsing this to one figure would misstate the picture in whichever direction it
erred. **10 seeds is sufficient to detect what actually happened** on both piloted directions (the
large Bot-IoT → IoT-23 effect clears its MDE by 3×; the smaller NF-ToN-IoT → NF-CIC2018 mean effect
sits near its own floor but its max single-seed effect clears it). **Recommendation:** extend this
pilot to the other 2 frozen-population directions (`Bot-IoT → TON_IoT`, `NF-BoT-IoT → NF-ToN-IoT`)
before treating either bound as representative of the full population — two directions bracketing
by design does not establish where the other two fall.

**Affects:** new `Phase 1/scripts/{mde_pilot.py, generate_mde_pilot_md.py, results_mde_pilot.json,
results_mde_pilot.md}`; `implementation_plan.md` and `Phase 1/00_INDEX.md` MDE figures updated next
(see the following entries, this session).

---

## 2026-09-07 — Panel 2 decision recorded (Option A); divergence-as-primary-contribution claim retired everywhere it was live

**The decision**, recorded in full as new `Phase 1/05_PANEL2_DECISION.md`: keep the pre-registered
Panel 1 / Panel 2 split exactly as registered; **demote Panel 2** from "robustness check" to "a
single benign-heavy-target observation, reported descriptively." Confirmed against
`results_gate2_verdict.json` (not memory): Panel 1 = 3 directions, Panel 2 = 1
(`NF-ToN-IoT → NF-CIC2018`) — `NF-BoT-IoT → NF-CIC2018` failed Gate 2 under all three model families
and is the direction Panel 2 lost.

**Three alternatives considered and rejected**, all recorded in `05_PANEL2_DECISION.md` §4:
(B) re-admit `NF-BoT-IoT → NF-CIC2018` to restore n=2 — rejected, relaxes a pre-registered bar after
seeing which directions failed it; (C) merge the panels — rejected, removes a real pre-registered
control (the class-imbalance confound Panel 2 guards against didn't stop being real because Panel 2
shrank); (D) leave Panel 2 labeled "robustness check" unchanged — rejected, n=1 cannot support that
inference and doing nothing would misrepresent the evidence.

**Verified before writing the decision: no Phase 2 output exists yet.** `Phase 1/models/` holds 144
files across exactly 5 fp32 base-model family/architecture combinations (`decision_tree_default`,
`logistic_regression_default`, `keras_mlp_32-16`, `keras_mlp_64-32`, `keras_mlp_128-64-32`) — no
filename carries a quantization/pruning/compression suffix. No `.tflite` file and no
`*phase2*`/`*quant*`/`*prune*`/`*int8*`/`*compress*` path exists anywhere in the project. This
decision was made before any compression variant was trained, satisfying the pre-registration timing
it enforces.

**Every LIVE assertion of the now-withdrawn claim updated, pointing at the new decision record
instead of restating its reasoning:**
- `implementation_plan.md` §2 (pre-registered split table role column + the caveat sentence replaced
  with a pointer to the decision) and §9 (risk register row rewritten as CLOSED, mirroring the
  earlier "fragile"/near-miss-ROC closure pattern). Version bumped **v2.3 → v2.4**.
- `PROJECT_STATUS.html` — the divergence paragraph and the matching risk-register row (the two
  specific assertions of this claim; the rest of the page's known staleness is out of scope here).
- `Phase 0/06_PREPROCESSING_CONTRACT.md` Rule 12b — its "if Panel 1 and Panel 2 disagree, that
  disagreement is a primary result" sentence, which restated the same claim by extension, corrected
  to withdraw it while keeping the legitimate point about recording source benign fraction.

**FROZEN documents deliberately left carrying the original framing, and why:** `Phase 0/09_OPTION_B_SCOPE.md`
(recorded the original design correctly for 23 Aug, at the 9-direction population then in scope);
`PHASE0_TEAM_REFERENCE.md` (dated, versioned Phase 0 snapshot); `Phase 1/01_IMPROVEMENT_BACKLOG.md`
(dated 24 Aug review, describes the risk as it stood then — one entry there, item D2, even predicted
the confound this decision partly turns on); both phases' `07_CHANGELOG.md` entries that predate this
one; `Phase 1/PHASE1_KICKOFF_EMAIL.md` (a sent email). None of these were edited.

**Affects:** new `Phase 1/05_PANEL2_DECISION.md`; `implementation_plan.md` (v2.3 → v2.4, §2 and §9);
`PROJECT_STATUS.html`; `Phase 0/06_PREPROCESSING_CONTRACT.md` Rule 12b.

---

## 2026-09-07 — Structure fixes: `frozen/` .bak files (held, not moved) and the 01_/01_ numbering collision (renamed)

Two structural fixes requested together; only one completed.

**Fix 1 — `frozen/` superseded-file relocation: NOT DONE, stopped at discovery.** The plan was to
move `MANIFEST.v2.0.bak.json` and `source_NF-BoT-IoT.v2.0.bak.parquet` out of `Phase 0/frozen/` into
a new `_superseded/` subfolder, since a directory whose purpose is "the one authoritative dataset"
should not hold non-authoritative files under near-identical names. **Grepped every `.py`/`.md`/`.json`
for `v2.0.bak` and `MANIFEST.v2.0` first, per instruction — found a live dependency**:
`Phase 1/scripts/d1_resample_nf_botiot.py` (lines 63–64, 135+) references both paths in executable
logic — `BACKUP_SOURCE.exists()` / `BACKUP_MANIFEST.exists()` guard whether the script creates a
backup before overwriting `frozen/`. If either file were moved and this script ever re-run, the
existence check would find nothing at the expected path and silently create a *new* "backup" by
copying the *current* v2.1 file — capturing the wrong version under a name that looks like a v2.0
backup, with no error raised. `Phase 0/00_INDEX.md:14` also references both paths in prose (would go
stale, not break). **Per instruction, stopped here rather than moving anything** — reported to the
user, awaiting a decision on the script before proceeding.

**Fix 2 — the 01_/01_ numbering collision: DONE.**
`Phase 1/01_REVIEW_RESPONSE.md`, `Phase 1/02_D1_SPEC.md` and `Phase 1/03_MLP_ARCHITECTURE_DECISION.md`
renamed by cascade to `02_REVIEW_RESPONSE.md`, `03_D1_SPEC.md`, `04_MLP_ARCHITECTURE_DECISION.md`
respectively (`01_IMPROVEMENT_BACKLOG.md` unchanged). Discovery grep run first across every
`.md`/`.py`/`.html`/`.ps1` in the project for all four filenames, with and without number prefix,
before any file was touched.

**Every LIVE reference updated** (12 files, 15 occurrences): `CLAUDE.md` (the critical one — it
auto-loads every session and pointed at `02_D1_SPEC.md` and `01_REVIEW_RESPONSE.md` by path, both
fixed), `DOCUMENTATION/STATUS_PROMPT.md`, `Phase 1/TERMINAL_SESSION_PROMPT.md` (3 occurrences — also
a re-pasted-every-session prompt, same class of risk as `CLAUDE.md`), `Phase 1/00_INDEX.md`
(3 occurrences), `Phase 0/00_INDEX.md`, `Phase 0/06_PREPROCESSING_CONTRACT.md` (2 occurrences — one
caught on the first pass, a second missed on the first pass and caught by the mandated
re-verification grep, fixed here), `Phase 1/scripts/gate2.py`,
`Phase 1/scripts/compute_mlp_architecture_comparison.py`, `Phase 1/scripts/build_summary_table.py`,
`Phase 1/scripts/train_phase1.py`, `Phase 1/scripts/d1_resample_nf_botiot.py` (4 occurrences), and
`Phase 1/scripts/baseline_check.py`.

**`implementation_plan.md`, `start.ps1`, `DOC_AUDIT_PROMPT.md`, and `CLOSEOUT_PROMPT.md` checked
explicitly — none reference any of the four filenames.** No change needed.

**FROZEN documents deliberately left carrying old names, not edited:** every reference inside this
changelog's own older entries (both this file and `Phase 0/07_CHANGELOG.md`) — those references were
correct when written, before this rename existed to make them stale. `DOCUMENTATION/STRUCTURE_FIX_PROMPT.md`
also still names the old filenames — it documents this fix as a historical action and is not a
recurring live reference, so it was left alone too.

**Re-verification grep, run after all edits:** all three old filenames still appear in exactly two
categories — this changelog's own older entries (both phases) and `STRUCTURE_FIX_PROMPT.md`. No hits
in any other file. No dangling pointer in `CLAUDE.md` or any other live document.

**Affects:** `Phase 1/{01_REVIEW_RESPONSE.md → 02_REVIEW_RESPONSE.md, 02_D1_SPEC.md → 03_D1_SPEC.md,
03_MLP_ARCHITECTURE_DECISION.md → 04_MLP_ARCHITECTURE_DECISION.md}` (renamed); the 12 live files
listed above (path references updated); `Phase 0/frozen/` unchanged (Fix 1 not executed).

---

## 2026-09-06 — `implementation_plan.md` bumped to v2.3: same "fragile" error corrected where it was live, plus a closed risk-register entry

Unlike this changelog (append-only) and `00_INDEX.md` (status board — corrected in place per its own
convention), `implementation_plan.md` is a versioned living plan: wrong claims in it get corrected in
place and the version bumped, not superseded by a later entry. Two were found here, both instances of
Error #2's "fragile" mischaracterization (see entry below) that had also been written into the plan
itself, not just the changelog.

**Fix 1 — the Gate 2 results table** (§2, `UNSW-NB15 → NF-ToN-IoT` row). Was: "Was already flagged
fragile in Phase 0 (ROC cleared the 0.55 bar by <0.02)." Re-verified against
`results_phase1_summary.json`: DecisionTree passes cleanly (F1 0.4856, ROC 0.609); all three MLP
architectures clear the F1 bar (baseline + 0.02 = 0.4103) while ranking backwards (ROC 0.481 / 0.438
/ 0.424, all below 0.5). Row now states the actual mechanism and points at Error #2 below for full
evidence.

**Fix 2 — the risk register** (§9). "Fragile panel members drop out at Gate 2" is now closed, with
the actual outcome recorded instead of the original hypothesis. Verified: `Bot-IoT → TON_IoT`
survived comfortably (all 3 MLP architectures clear ROC 0.631–0.641, nowhere near the 0.55 bar it was
flagged against); `UNSW-NB15 → NF-ToN-IoT` dropped, but from the unrelated ROC-inversion mechanism
above, not from a marginal ROC creeping under 0.55. **The near-miss-ROC screen was 0 for 2 as a Gate 2
predictor** — right directions flagged, wrong mechanism for both outcomes. Noted alongside Rule 9
(`06_PREPROCESSING_CONTRACT.md`, downgraded 23 Aug for the same reason: a cheap screen that doesn't
track outcome) as the second such screen in this project.

**Checked for the same error elsewhere, per instruction:** `PHASE0_TEAM_REFERENCE.md` line 209 also
says "Fragile... clear the ROC-AUC bar by less than 0.02" — **left untouched.** That line correctly
describes Phase 0's own v2.0/RF-inclusive numbers as they stood on 23 Aug (ROC 0.563/0.557, genuinely
marginal in that family/data combination); it is a frozen, dated, versioned snapshot of Phase 0, not
a live claim about Phase 1's mechanism, so it is not wrong for what it asserts. `Phase 1/00_INDEX.md`
and `01_REVIEW_RESPONSE.md` do not contain the word "fragile" at all — checked directly, no match.

**Affects:** `implementation_plan.md` (v2.2 → **v2.3**, header + §2 results table row +
§9 risk register row).

---

## 2026-09-06 — Error #2 (Phase 1): `UNSW-NB15 → NF-ToN-IoT` mischaracterized as "fragile." It's a model-class failure.

**The error.** The Gate 2 entry below describes this direction's failure as inherited Phase-0-style
"fragility" — barely missing a bar, the framing Phase 0 used for directions that cleared the 0.55
ROC threshold by less than 0.02. That framing does not apply here and was carried over from the
wrong dataset (Phase 0's v2.0/RF-inclusive numbers) without checking it against this direction's
actual Phase 1 numbers.

**Verified against `results_phase1_summary.json` (6 Sep run):**

| Family | Macro-F1 | Trivial baseline | ROC-AUC | Pass |
|---|---|---|---|---|
| DecisionTree | 0.4856 | 0.3903 | **0.6088** | PASS |
| Logistic regression | 0.3725 | 0.3903 | 0.4937 | fail (both bars) |
| Keras MLP (32,16) | 0.4631 | 0.3903 | **0.4810** | fail |
| Keras MLP (64,32) | 0.4165 | 0.3903 | **0.4381** | fail |
| Keras MLP (128,64,32) | 0.4118 | 0.3903 | **0.4244** | fail |

**What actually happens:** DecisionTree passes cleanly (F1 0.4856, ROC 0.609). **All three MLP
architectures clear the F1 bar** (baseline + 0.02 = 0.4103; each of 0.4631/0.4165/0.4118 exceeds it)
**while their ROC-AUC sits below 0.5** — a ranking that is systematically backwards, per Rule 6
(`06_PREPROCESSING_CONTRACT.md`: "ROC-AUC below 0.5 means systematically backwards... a macro-F1
above the baseline with ROC-AUC below 0.5 is an inverted ranking exploited by a lucky threshold, not
transfer"). Logistic regression fails both bars outright rather than exhibiting the same inversion.

**This is not fragility — it is a model-class failure.** Fragility (Phase 0's usage) describes a
direction that works but is close to the bar. Here, the smooth family doesn't work at all in the
direction that matters (ranking); it produces an F1 number that looks like a pass only because the
threshold is fixed at 0.5, exactly the failure mode Rule 6 exists to catch. **It is not recoverable
by calibration** — a source-calibrated threshold cannot fix a backwards ranking, only reposition a
correct one; unlike `NF-BoT-IoT → NF-CIC2018` (the entry below, where ranking is intact and
calibration does rescue the MLPs), there is no threshold that turns an inverted ranking into a
correct one.

**Paired with `NF-BoT-IoT → NF-CIC2018`, this is direct evidence for the project's central claim**
that transfer depends on model family, not just on the direction: one direction here (`UNSW-NB15 →
NF-ToN-IoT`) only the axis-aligned model can do at all; the other (`NF-BoT-IoT → NF-CIC2018`) only
the smooth models rank correctly on. Both belong in the model-family-dependence finding, not as
attrition footnotes.

**Not editing the original entry** (this changelog is append-only) — its characterization is
superseded by this entry.

**Affects:** documentation only. No results file, no verdict, no frozen data changed.

---

## 2026-09-06 — Error #1 (Phase 1): hand-typed Gate 2 table cited the wrong MLP architecture. Fixed by generating it. Architecture decision recorded.

**The error.** The Gate 2 table in the entry below this one ("GATE 2: PASS...") was typed by hand
from `results_phase1_summary.json` rather than generated by a script. In 5 of 7 rows, the "MLP"
figure quoted does not match `keras_mlp(128,64,32)` — the architecture `gate2.py`'s `PREFERRED_MLP`
actually uses to compute the verdict — but a different swept architecture (mostly `keras_mlp(32,16)`)
that looked representative at a glance. Example: `NF-BoT-IoT → NF-ToN-IoT` was written as
"MLP 0.527±0.026" (that's `keras_mlp(32,16)`); the figure the verdict is actually based on is
`keras_mlp(128,64,32)` at 0.4896±0.0576. **No pass/fail verdict is affected** — in every mismatched
row, all three swept architectures agree on pass/fail — but the numbers as written were not
traceable to the mechanism named.

**Root cause.** The rule this project runs on — "figures are generated from results files, never
typed by hand" (`CLAUDE.md`, and the same principle `generate_transfer_matrix_html.py` exists to
enforce for the transfer-matrix evidence page) — was not followed when the Gate 2 table was written.
Nothing else caused it; it was a plain process lapse, caught by a documentation audit, not by any
downstream consequence.

**The fix.** New `Phase 1/scripts/generate_gate2_table.py`, modeled on
`generate_transfer_matrix_html.py`: reads `results_phase1_summary.json`, emits one row per
(direction, family) with **all three MLP architectures named explicitly** (never bare "MLP"),
macro-F1 + trivial baseline + ROC-AUC together (Rule 6) plus seed std and n_seeds, and a
`used_in_gate2` column marking exactly the three families (DecisionTree, logistic regression,
`PREFERRED_MLP`) that feed the verdict. Output: `Phase 1/scripts/results_gate2_table.md`. **This
generated table is now the authoritative reference — the hand-typed table in the entry below is left
as-is (this changelog is append-only; the original entry is not edited) but its numbers are
superseded by `results_gate2_table.md`.** `00_INDEX.md` row 15 now points to the generated file.

**The architecture decision, prompted by the same review.** The architecture sweep (3 sizes, 6 study
directions) was aggregated for the first time to compare architectures head-to-head — this had not
been done before (only per-direction numbers existed). Result, generated by new
`Phase 1/scripts/compute_mlp_architecture_comparison.py` →
`results_mlp_architecture_comparison.md` / `Phase 1/03_MLP_ARCHITECTURE_DECISION.md`:

| Architecture | Mean F1 | Mean seed std | Mean ROC-AUC | Directions won (of 6) | int8 size |
|---|---|---|---|---|---|
| MLP(32,16) | 0.5333 | 0.0353 | 0.6736 | 4 | 2.5 KB |
| MLP(64,32) | 0.5207 | 0.0371 | 0.6700 | 1 | 8.1 KB |
| MLP(128,64,32) | 0.5157 | 0.0428 | 0.6650 | 1 | 34.1 KB |

**Every relationship is monotonic**: the smallest architecture generalizes best and is most stable
across seeds; the largest is the weakest and least stable, and is also the only one with a
compression effect large enough to measure on hardware (34.1 KB vs. an unmeasurable 2.5 KB). The
plan's two stated selection criteria — accuracy and compressibility — point in opposite directions
with no exception in the sweep.

**Decision: MLP(128,64,32) remains the compression subject for Phases 2–4**, chosen for
measurability despite being the weakest performer; MLP(32,16) is reported alongside as the accuracy
reference (already trained, costs nothing further to keep). **Verified safe**: `any_mlp_arch_pass`
equals `mlp_128_64_32_pass` on all 7 directions in `results_gate2_verdict.json` (0 mismatches) — the
architecture choice does not move Gate 2 in either direction, so it carries no suspicion of being
picked to help the gate. Full reasoning in `Phase 1/03_MLP_ARCHITECTURE_DECISION.md`; wired into code
via a comment on `gate2.py`'s `PREFERRED_MLP` constant.

**Affects:** new `Phase 1/scripts/{generate_gate2_table.py, compute_mlp_architecture_comparison.py}`;
new `Phase 1/scripts/{results_gate2_table.md, results_mlp_architecture_comparison.md}`; new
`Phase 1/03_MLP_ARCHITECTURE_DECISION.md`; `Phase 1/scripts/gate2.py` (comment only, no logic
change); `Phase 1/00_INDEX.md` row 15.

---

## 2026-09-06 — GATE 2: PASS, but the study population shrinks from 6 to 4

Built the Task C harness (`Phase 1/scripts/harness.py`) and ran the full Phase 1 training sweep
(`train_phase1.py`): DecisionTree, logistic regression, and a Keras MLP swept over 3 architectures
(32,16 / 64,32 / 128,64,32) with 10 seeds each (DT/LR kept the original 3 seeds — low seed
sensitivity). Trained on the 4 sources `implementation_plan.md` identifies as sufficient (Bot-IoT,
UNSW-NB15, NF-BoT-IoT, NF-ToN-IoT), evaluated against the 7 directions needed to cover the 6
study-population candidates plus the `NF-BoT-IoT → NF-UNSW` candidate. 396 unaggregated per-seed
records, aggregated by `build_summary_table.py`, verdict computed by `gate2.py` under the criterion
restated earlier today (item 1.6): **DecisionTree AND at least one smooth family** (LR or MLP).

**Harness sanity-checked before trusting it on new data**, per the verification plan: DecisionTree
on `Bot-IoT → IoT-23` reproduced Phase 0's documented number exactly (F1 0.7302, ROC 0.668).

**Result: 4 of 7 directions pass, 3 in Panel 1 — GATE 2 PASSES, at the floor.**

| Direction | Tree (DT) | Smooth (LR or MLP) | Gate 2 | Panel |
|---|---|---|---|---|
| Bot-IoT → IoT-23 | PASS (0.727±0.004) | PASS (LR 0.512, MLP 0.537±0.067) | **PASS** | 1 |
| Bot-IoT → TON_IoT | PASS (0.626±0.022) | PASS (MLP 0.546±0.019; LR fails) | **PASS** | 1 |
| NF-BoT-IoT → NF-ToN-IoT | PASS (0.592±0.001) | PASS (MLP 0.527±0.026; LR fails) | **PASS** | 1 |
| NF-ToN-IoT → NF-CIC2018 | PASS (0.553±0.000) | PASS (LR 0.593, MLP 0.639±0.029) | **PASS** | 2 |
| NF-BoT-IoT → NF-CIC2018 | fail (0.482±0.000) | fail (LR 0.118, MLP 0.485±0.013) | fail | — |
| UNSW-NB15 → NF-ToN-IoT | PASS (0.486±0.006) | fail (LR 0.373, MLP 0.463±0.062) | fail | — |
| NF-BoT-IoT → NF-UNSW | fail (0.093±0.000) | fail (LR 0.331, MLP 0.273±0.010) | fail (per item 5.3 rule) | — |

**The frozen Phase 1 study population is 4 directions**, not 6: `Bot-IoT → IoT-23`,
`Bot-IoT → TON_IoT`, `NF-BoT-IoT → NF-ToN-IoT` (all Panel 1), `NF-ToN-IoT → NF-CIC2018` (Panel 2).
`NF-BoT-IoT → NF-CIC2018` and `UNSW-NB15 → NF-ToN-IoT` drop out. `NF-BoT-IoT → NF-UNSW` fails
outright under the corrected v2.1 data (see the D1 entry above) and does not join under item 5.3's
rule either.

**Why `NF-BoT-IoT → NF-CIC2018` dropped out — a real finding, not a harness bug.** This direction
was `BOTH`-pass throughout Phase 0 and in today's D1 verification. Isolated the cause directly:
DecisionTree alone scores F1 0.4819 (matches the D1 run's `dt_f1: 0.4842` exactly, confirming the
harness's DT implementation is correct) — **below** the 0.4881 pass bar. Phase 0's "tree" verdict
for this direction was carried entirely by **RandomForest** (`rf_f1: 0.5047`, comfortably passing)
via `PASS if (RF passes OR DT passes)`. RandomForest is not one of Phase 1's three model families
(`PHASE0_TEAM_REFERENCE.md`: "DecisionTree, Keras MLP, logistic regression") — it was dropped
between phases. So the direction's earlier "population" status was partly an RF artifact; under the
model families Phase 1 actually specifies, it does not clear the tree bar. This is exactly what
Gate 2 exists to catch (`PHASE0_TEAM_REFERENCE.md` §9: "re-run the matrix with the model families
the plan actually specifies... whatever survives is the frozen study population").

**Secondary finding, not binding on the verdict:** `NF-BoT-IoT → NF-CIC2018`'s ranking is intact
(MLP ROC ≈ 0.79–0.80) and the source-calibrated secondary threshold (fit on a held-out slice of the
*source*, never the target) rescues all three MLP architectures past the pass bar (e.g. MLP(32,16):
F1 0.4847 at 0.5 → 0.5036 at the calibrated threshold, vs. a 0.4881 bar). This is the Mechanism-3
signature (ranking survives, the fixed threshold doesn't) that `PHASE0_TEAM_REFERENCE.md` §5 flagged
as "untested... scheduled as a Gate 2 sub-experiment." Per the pre-registered threshold policy, 0.5
is the headline and this does **not** change the Gate 2 verdict — but it's recorded here as a
candidate for a follow-up experiment, not silently dropped.

**Affects:** new `Phase 1/scripts/{harness.py, train_phase1.py, build_summary_table.py, gate2.py}`;
`Phase 1/scripts/results_phase1_matrix.json` (396 records), `results_phase1_summary.json`,
`results_gate2_verdict.json`; trained models saved to `Phase 1/models/`; `implementation_plan.md`
§2 (population table); `Phase 1/00_INDEX.md` row 15.

---

## 2026-09-06 — Task B / D1 complete: NF-BoT-IoT re-sampled, frozen as verified v2.1

Re-ran `Phase 1/scripts/d1_resample_nf_botiot.py` (full-population dedup version — the version
that ran earlier today and produced the buggy, now-superseded v2.1 pre-sampled attack rows before
dedup and undercounted; see the entry below this one for that history). This run streamed and
deduplicated the entire 37,763,497-row `NF-BoT-IoT-v2.csv` against its full population for both
classes, with no presampling. Runtime 873s (~15 min).

**Result:** 12,084 distinct benign rows (unchanged from the buggy run — benign was never
presampled), **33,186 distinct attack rows** (vs. 9,657 in the buggy run — the presample had been
undersampling, not revealing a real ceiling, exactly as the script's own diagnostic predicted).
Final pool: **45,270 rows, 26.69% benign** (vs. the buggy run's 21,741 rows at 55.58% — a
materially different, and now correct, composition). `frozen/source_NF-BoT-IoT.parquet` and
`frozen/MANIFEST.json` overwritten accordingly; `frozen/` is now genuinely at **v2.1-2026-09-06**.

**All four acceptance criteria pass** (`02_D1_SPEC.md`):
1. Distinct benign 12,084 ≥ 500 floor (and ≥ 5,000 target) — PASS
2. `target_NF-BoT-IoT.parquet` byte-identical to v2.0 — PASS
3. Other 7 source pools byte-identical to v2.0 — PASS
4. All 44 non-NF-BoT-IoT-source directions reproduce `results_baseline_check.json` to 4dp, 0
   fields flagged — PASS

**What moved among the 6 NF-BoT-IoT-as-source directions** (allowed under criterion 4; everything
else was required not to move and didn't):

| Direction | Buggy v2.1 verdict | Corrected v2.1 verdict |
|---|---|---|
| NF-BoT-IoT → NF-ToN-IoT | neither | **BOTH** (tree F1 0.5943/ROC 0.619, NN F1 0.5348/ROC 0.618) |
| NF-BoT-IoT → NF-CIC2018 | BOTH | **BOTH** (tree F1 0.5047/ROC 0.781, NN F1 0.5198/ROC 0.809) |
| NF-BoT-IoT → IoT-23 | TREE-ONLY | neither |
| NF-BoT-IoT → NF-UNSW | NN-ONLY | neither |
| NF-BoT-IoT → TON_IoT | neither | neither |
| NF-BoT-IoT → UNSW-NB15 | neither | neither |

**The two directions that matter for the study population are unaffected in outcome**:
`NF-BoT-IoT → NF-ToN-IoT` and `NF-BoT-IoT → NF-CIC2018` are both still `BOTH` passes, so the
6-direction study population from `PHASE0_TEAM_REFERENCE.md` §4.2 is preserved under the corrected
data. (The buggy run had, incorrectly, shown `NF-BoT-IoT → NF-ToN-IoT` failing — that number was
never logged as final and never reached any downstream document.) The previously-flagged
`NF-BoT-IoT → NF-UNSW` "NN-only candidate" no longer passes under any family with the corrected
data — the pre-registered decision rule for it (see the entry below) is now moot in practice, since
it fails the admission bar outright rather than needing the tie-break.

**Regenerated** `Phase 0/evidence/transfer_matrix_v2.html` from this run's `results_d1_verification.json`
via the new `Phase 1/scripts/generate_transfer_matrix_html.py` (all future re-freezes should reuse
this generator rather than hand-editing the HTML).

**Affects:** `Phase 0/frozen/source_NF-BoT-IoT.parquet`, `Phase 0/frozen/MANIFEST.json` (now
genuinely v2.1), `Phase 0/evidence/transfer_matrix_v2.html`, `Phase 1/scripts/results_d1_verification.json`,
new `Phase 1/scripts/generate_transfer_matrix_html.py`.

---

## 2026-09-06 — Gate 2 criterion restated (item 1.6); NF-BoT-IoT → NF-UNSW decision rule pre-registered (item 5.3)

Both resolved before Gate 2 produces any number, per the backlog's own warning that leaving either
open invites a post-hoc call.

**Item 1.6.** Gate 2's pass criterion changes from "≥4 directions under **at least two of the three**
model families" to "≥4 directions under **DecisionTree AND at least one smooth family** (Keras MLP or
logistic regression)." The "2 of 3" wording (adopted 23 Aug alongside logistic regression) was
strictly looser than the 2-of-2 bar it silently replaced — it could pass on MLP+LR agreement alone,
never testing whether transfer survives a change of function class, which is the project's own
headline finding (`PHASE0_TEAM_REFERENCE.md` §6). The restated criterion closes that loophole.

**Item 5.3.** `NF-BoT-IoT → NF-UNSW` is admitted to the study population under the exact same
criterion above — no carve-out for passing under a single family, and its admission is not contingent
on whether it helps reach the count of 4. If it qualifies, it is assigned to **Panel 2**, not Panel 1:
NF-UNSW is 96.02% benign, outside Panel 1's 3.6–36% IoT target-balance range and structurally closer
to NF-CIC2018's 88% benign Panel 2 regime.

**No results changed** — this is a pre-registration step, run before Gate 2, not a re-analysis.

**Affects:** `implementation_plan.md` (§Gate 2 block rewritten), `Phase 1/00_INDEX.md` rows 5–6.

---

## 2026-09-06 — D2/D3 pre-registered as Rule 12 in the Preprocessing Contract

Added **Rule 12** to `Phase 0/06_PREPROCESSING_CONTRACT.md`, ahead of any Gate 2 or compression
number, per `01_REVIEW_RESPONSE.md`'s ACCEPTED verdicts on D1/D2/D3:

- **12a** — writes down the source-pool construction rule D1 already implements (full-population
  dedup, keep all distinct benign, fill to cap with attack rows, never balance) as a standing rule
  rather than leaving it ad hoc.
- **12b (D2)** — source benign fraction added as a second pre-registered stratum alongside the
  existing target-balance split, with the verified Panel 1 source priors (Bot-IoT 0.067% →
  UNSW-NB15 54.70%). NF-BoT-IoT's row is left as a placeholder pending D1's v2.1 verification.
- **12c (D3)** — source-adequacy threshold fixed at **≥500 distinct minority-class rows**, per the
  correction in `01_REVIEW_RESPONSE.md` §3 (not the backlog's original ≥1,000 guess). Bot-IoT (101
  distinct benign) is recorded as the degenerate-source stratum, not excluded.

Two checklist items added to the contract's closing checklist accordingly.

**No results changed.** This is a documentation/pre-registration step — no script was run, no
frozen file touched.

**Affects:** `Phase 0/06_PREPROCESSING_CONTRACT.md` (new Rule 12 + 2 checklist items).

---

## 2026-09-06 — Task A: baseline check run. RandomForest does not reproduce v2.0; DT and NN do.

Ran `Phase 1/scripts/baseline_check.py` — loads the 16 frozen v2.0 parquet files directly (no
raw data, no re-derivation) and reuses `Phase 0/scripts/rerun_matrix_v2.py`'s model/eval block
(everything after its freeze section) verbatim, to check whether this machine's newer library
versions (sklearn 1.9.0 / pandas 3.0.5 / numpy 2.5.2, vs Phase 0's 1.8.0 / 3.0.2 / 2.4.4)
reproduce `results_matrix_v2.json`.

**Preflight passed clean:** all 8 source-pool hashes, target baselines, and row counts match
`MANIFEST.json` v2.0 exactly. The frozen data itself is untouched and correctly loaded.

**The matrix did not reproduce exactly, and the pattern is the opposite of what was expected:**

| Model | Reproduction vs `results_matrix_v2.json` |
|---|---|
| Neural net (MLP) | Exact — zero `nn_f1`/`nn_roc` fields differ by more than 0.0001 across all 44 valid directions |
| DecisionTree | Essentially exact — diffs ~0.0001–0.001 (rounding-level) |
| RandomForest | **Does not reproduce** — `rf_f1`/`rf_roc`/`rf_pred_pos` drift up to ~0.09 macro-F1 and ~0.05–0.16 ROC-AUC/pred_pos on some directions, both directions of sign |

Expected the reverse (trees deterministic, MLP/Adam sensitive to version drift). Since
DecisionTree (same `random_state` pattern, adjacent code path) and the NN both reproduce, this
is not a bug in the loading or evaluation code or a data problem — it points to a
RandomForestClassifier behavior change between sklearn 1.8.0 and 1.9.0 (not yet root-caused;
deferred, see below).

**No verdict changed.** `tree`/`nn`/`verdict` labels are identical for all 50 directions, and
the `BOTH: 6, TREE-ONLY: 3, NN-ONLY: 1, neither: 40` counts match
`PHASE0_TEAM_REFERENCE.md` §4.2 exactly. The 6-direction study population is unaffected.

**Consequence for Task B (D1):** `02_D1_SPEC.md` criterion 4 required the 44 non-NF-BoT-IoT
directions to reproduce v2.0 numbers "exactly, to 4 decimals." That bar is unreachable on this
machine for RF-involving rows regardless of anything D1 does — the drift shown here predates
and is independent of the NF-BoT-IoT resample. Criterion 4's comparison target is being
repointed at `results_baseline_check.json` (this run) instead of `results_matrix_v2.json`, so
D1's isolation check measures against the correct machine-local reference. See `02_D1_SPEC.md`.

**Deferred, not blocking:** the exact sklearn 1.8.0→1.9.0 RandomForest changelog item causing
the drift has not been identified. Worth a limitations-section note if pursued later; not
required to proceed with Task B.

**Affects:** `Phase 1/scripts/baseline_check.py` (new), `Phase 1/scripts/results_baseline_check.json`
(new — this machine's reference going forward), `02_D1_SPEC.md` (criterion 4 comparison target).

---

## 2026-08-24 — Phase 1 opened

Scaffolded `Phase 1/` per `TEAMMATE_INSTRUCTIONS.md` §7.1: `00_INDEX.md`, this changelog, and empty
`evidence/`, `scripts/`, `models/`.

**Phase 1 begins with an external review already accepted into scope.** The backlog
(`00_PHASE1_IMPROVEMENT_BACKLOG.md`) and its per-item response (`01_REVIEW_RESPONSE.md`) are the
starting state, not a mid-phase interruption. Items marked ACCEPTED there are binding.

**Carried in from Phase 0, unresolved and blocking:**

| # | Item | Owner |
|---|---|---|
| D1 | Re-sample NF-BoT-IoT from the held raw → freeze v2.1 → re-run the 50-direction matrix. Its source pool is 12,806 rows against an 11,649-parameter candidate architecture — 1.10 samples per parameter. | B |
| D2 | Add source class prior as a pre-registered stratum, **before any compression number exists** | A + B |
| D3 | Source-adequacy threshold — **≥500 distinct minority-class rows** in the source pool, fixed before Gate 2 sees any result | A + B |
| — | Gate 2 criterion: restate as "DecisionTree **and** ≥1 smooth family", or keep 2-of-3 with an explicit acknowledgement that it was loosened | A |
| — | Tell the guide the population is 6, not 9 | A |

**Sequencing is fixed and must not be reordered:** re-sample → freeze v2.1 → re-run matrix → verify
hashes → build the harness. The harness is validated against final data, not interim data. The 65 GB
cleanup runs **last** — `NF-BoT-IoT-v2` raw is the input to the re-sample.

**Affects:** creates `Phase 1/`.

---

## Template for future entries

```
## YYYY-MM-DD — short title

What was done and why. Numbers if any. What changed versus before.

**Affects:** which documents were updated.
```
