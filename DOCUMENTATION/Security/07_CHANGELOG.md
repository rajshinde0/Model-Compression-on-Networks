# Security addition — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

Every entry answers: **what was done · what changed versus before · what it affects.**

---

## 2026-11-05 (step 3 COMPLETE) — 354/354 variants, 19,234 records, 6/6 criteria. `ccp_alpha` takes a DecisionTree from 0.4% to 100% evasion. Criterion 2 had to be amended TWICE, and I got my own pre-registered sign wrong.

Evasion sweep complete and verified. `results_evasion_records.json`,
`results_evasion_summary.{json,md}`, `results_evasion_verification.json`.

### All six criteria PASS

| # | Criterion | Result |
|---|---|---|
| 1 | ε=0 reproduces Phase 3 | **+0.000002 / −0.000009** (Phase 3 stores 4 dp; this computes 6) |
| 2 | Grid-sensitivity diagnostic | **1,298 cells**, self-consistent, both bounds + disagreement reported |
| 3 | Cone assertions hold and fire | **84,000 rows** across 4 directions × 7 budgets; **7/7 injected violations caught** |
| 4 | Shared code + `frozen/` untouched | 3 hashes recorded, 0 of 20 frozen files modified |
| 5 | Rule 6 at every budget, labelled | **7,788 per-budget rows**, all labelled |
| 6 | Both floors + stronger-attacker labelled | 132 paired cells; 4,956 search rows, **0 unlabelled** |

### ⚠️ Criterion 2 was amended TWICE, and the second amendment is a finding

**First amendment** (logged earlier): the original *equality* — `evasion_rate(ε)` must equal
`frac(ε* ≤ ε)` — assumed monotonic flipping. **39.9% of curves are non-monotonic**, so it compared
two different quantities and reported a 0.996 discrepancy on cells where both measurements were
correct.

**Second amendment:** the replacement *inequality* on the per-flow union **also fails** — 20
violations, max 0.306 — and the reason is structural. **The two budget grids are disjoint:**

| | budgets tested |
|---|---|
| margin search | `0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 25, 50, 100` |
| evasion sweep | `0.12, 0.45, 1.6, 5.6, 20.0, 69.0` |
| **overlap** | **none** |

The margin search bisects only *inside* a bracket that already flipped, so a flow none of its twelve
points flips is recorded **unreachable** and never revisited — even though it flips at ε=0.12.

**Under non-monotonic flipping, a finite grid measures a LOWER BOUND on evadability, and two
different grids give two INCOMPARABLE lower bounds. Neither can bound the other.** Criterion 2 is
therefore not satisfiable in *any* bound form, and is now reported as a **grid-sensitivity
diagnostic**:

| | |
|---|---|
| Cells compared | 1,298 |
| Sweep grid found more | 497 cells |
| Margin grid found more | 680 cells |
| Mean lower bound — sweep / margin / **combined** | 0.5646 / 0.5667 / **0.5700** |
| Disagreement — median / **max** | 0.0022 / **0.5973** |

**The methodological consequence generalises beyond this project: any single-grid evasion rate on a
non-monotonic model is a grid-dependent lower bound.** Two reasonable grids disagree by up to
**0.60** on the same model and pool. A published evasion number without its grid is not
reproducible, and the honest reporting unit is the combined bound plus the disagreement. That is a
contribution in its own right and belongs in the paper's methodology section.

### The headline: `ccp_alpha` makes a DecisionTree totally evadable

**12 of 84 paired cells established** under the conservative floor — **9 easier to evade, 3
harder**. **11 of 12 are DecisionTree.**

| Family | Technique | Level | Source | Kind | fp32 → variant | d_evade | conservative floor |
|---|---|---|---|---|---|---|---|
| decision_tree | ccp | 0.6 | Bot-IoT | **cross** | **0.4% → 100.0%** | **+0.996** | 0.0005 (**~2000×**) |
| decision_tree | ccp | 0.8 | Bot-IoT | **cross** | **0.4% → 100.0%** | **+0.996** | 0.0005 (**~2000×**) |
| decision_tree | ccp | 0.6 | Bot-IoT | cross | 6.8% → 100.0% | +0.932 | 0.0304 |
| decision_tree | ccp | 0.4 | Bot-IoT | same | 9.3% → 64.9% | +0.556 | 0.0006 |
| decision_tree | ccp | 0.8 | NF-BoT-IoT | cross | **75.9% → 15.6%** | **−0.604** | 0.1295 |
| keras_mlp | prune_then_int8 | 0.8 | Bot-IoT | cross | 84.3% → 37.4% | −0.469 | 0.4401 |

**An uncompressed tree that was essentially un-evadable (0.4%) becomes 100% evadable after
`ccp_alpha` pruning.** That is the pre-registered primary hypothesis, confirmed at roughly 2000× its
conservative floor.

**But three cells run the other way** — compression made the model *harder* to evade, most strongly
`ccp` 0.8 on `NF-BoT-IoT` cross-network (75.9% → 15.6%). **So compression does not uniformly weaken
evasion-robustness; it reshapes the decision boundary, and which direction that helps depends on the
direction.** Reporting only the weakenings would be selective.

### The two independent measurements AGREE — and I got my own pre-registered sign wrong

`d_evade_gap`: **4 of 36 established, and all four NEGATIVE.** Given the sign conventions, negative
`d_evade_gap` means **compression weakened the model more on its OWN network than on the unseen
one** — the same conclusion the margin analysis reached, from a different metric on a different
grid:

| measurement | established gap cells | direction |
|---|---|---|
| margin (`d_unreach_gap`, positive = same weakened more) | 3 of 36 | **3/3 positive** |
| evasion (`d_evade_gap`, negative = same weakened more) | 4 of 36 | **4/4 negative** |

**7 of 7 established gap cells across two independent measurements agree: the project's
cross-network pattern does not reproduce in the adversarial domain — it reverses.**

**My own mistake, recorded because the spec warns about exactly it.** `03_EVASION_SPEC.md` §7
pre-registered *"`d_evade_gap` is predicted POSITIVE-or-null, not negative."* The **substance** was
right — the cross-network pattern is absent — but the **sign was wrong**: I carried the margin
convention (`d_unreach` negative = weaker) across to a metric with the opposite convention
(`d_evade` positive = weaker). §4.3 of the same document warns that *"a silent sign flip between two
tables in the same study is a trap"*, and I walked into it while writing the prediction. The
prediction is counted as **wrong on sign, right on substance**, and not quietly reinterpreted.

### Baseline evadability — the two measurements agree here too

| Family | fp32 attacker-optimal evasion | margin: fp32 unreachable | agree? |
|---|---|---|---|
| logistic_regression | **28.4%** (most robust) | 71.5% (most robust) | ✔ |
| decision_tree | 47.8% | 52.8% | ✔ |
| keras_mlp (32,16) | 65.8% | 28.5% | ✔ |
| keras_mlp (128,64,32) | **69.5%** (most evadable) | 28.3% (most evadable) | ✔ |

**The MLP is the least evasion-robust family before any compression, on both metrics** — and Phase 4
measured it ~33× faster per flow than DecisionTree and the only family whose artifact compresses
usefully. **Speed, compressibility and evasion-robustness do not point at the same model.**

### A prediction that was wrong by a lot: adaptivity matters

§7 expectation 7 predicted the 16-query stronger attacker would exceed the no-feedback attack
**"modestly, not dramatically"**, reasoning that a 3-dimensional monotonic cone leaves little room
for direction search.

**Measured mean gain +0.391, max +0.743** across 22 groups. **Direction search roughly doubles
evasion success.** So the cone's three dimensions are far from equivalent, and an adaptive adversary
gains a great deal even inside a small manipulation space. **This arm exceeds the threat model and is
an upper bound** — but the size of the gap is itself the finding: the no-feedback result is a
genuinely conservative floor, not a near-tight estimate.

### Label distribution across 7,788 per-budget rows

`CAPACITY effect` 4,125 · `ATTACK BACKFIRED` 1,902 · `CALIBRATION effect` 1,361 · `no change` 152 ·
`INVESTIGATE (ROC rose while F1 fell)` 248.

**1,902 rows where the attack made the model better** is the non-monotonicity showing up in
aggregate. And **1,361 calibration-only effects** mean a sixth of measurable attack impact is
threshold movement rather than discrimination loss — the same distinction Phase 3 was built around,
reappearing in the adversarial setting.

**Affects:** `Security/scripts/{evasion_driver.py, evasion_analyse.py, verify_evasion.py}` and their
results; `03_EVASION_SPEC.md` §6/§6.1 (criterion 2, amended twice). **No frozen data touched;
`harness.py`, `mde_pilot.py`, `compression_sweep.py` byte-identical, verified by criterion 4.**

### Next

Step 4 — fold into the Phase 5 write-up. The security axis now has **two mutually-confirming
measurements** and must be reported as a **third finding that does not follow the project's
cross-network pattern**, not as an extension of Phase 3.

---

## 2026-11-05 (step 3, in progress) — SPEC DEFECT FOUND BY MEASUREMENT: evasion is non-monotonic in the budget, which invalidated criterion 2 and changed the headline metric.

Evasion driver and analyser written; the sweep is running. **This entry records a pre-registered
criterion that turned out to be unsatisfiable, and the metric change that follows from it.** Both were
found by measurement, before any result was accepted.

### The discovery

A smoke run showed evasion rate **falling** as the budget rose — 5.6% at eps=0.12 down to 1.2% at
eps=69 on one cell. Scoring individual flows across the grid explains it:

| eps | 0 | 0.12 | 0.45 | **1.6** | 5.6 | 20.0 | 69.0 |
|---|---|---|---|---|---|---|---|
| p(attack) for one flow | 0.966 | 0.956 | 0.935 | **0.101** | 0.567 | 0.961 | 0.997 |
| evaded? | · | · | · | **YES** | · | · | · |

**The cone is upward-only, but decision regions are bounded.** Push a flow far enough and it crosses
back *into* the attack region. So **evasion is not monotonic in eps** — measured on **45% of
(cell, seed) curves**.

### Consequence 1 — criterion 2 as pre-registered was unsatisfiable

`03_EVASION_SPEC.md` §6 criterion 2 required `evasion_rate(eps)` to **equal** the margin-measured
fraction with `eps* <= eps`. That silently assumes monotonic flipping. It does not hold:
`eps* <= 69` means *"flipped somewhere below 69"*, not *"flipped at 69"*.

The first analysis run duly reported a **0.996 discrepancy** on a cell where **both measurements
were correct**. Verified by re-measuring the same 2,048-flow subsample directly: at eps=69, 0 of
2,048 flows are evading, while `find_margins` correctly reports 2,039 of 2,048 as having flipped at
*some* budget below 69, median eps* 0.917. **Neither number is wrong; the criterion compared two
different quantities.**

**Amended (§6.1):** the per-flow union over the grid must satisfy `union <= frac(eps* <= max grid)`
— an **inequality**, because the margin search bisects continuously and finds flips between grid
points the sweep never tests. The gap measures **grid sparsity**, which is information rather than
error. Original text preserved in §6.1.

### Consequence 2 — the headline metric changed, and this one matters more

If flipping is non-monotonic, **the attacker-optimal figure is the per-flow UNION across the grid,
not the max of per-budget rates.** Each attacker controls their own flow and picks their own padding,
so one flow evading at eps=1.6 and another at eps=0.12 are **both** successes; attributing them to a
single budget counts neither. Measured understatement of max-of-rates versus the union:

| cell | max-of-rates | **per-flow union** | understatement |
|---|---|---|---|
| DT ccp 0.4, Bot-IoT, same | 49.4% | **55.8%** | 1.13x |
| DT ccp 0.4, Bot-IoT -> TON_IoT, cross | 11.3% | **17.3%** | **1.53x** |

And against the rate at the **largest** budget (1.2%), the union is **14x** larger. Reporting either
naive figure would have understated the adversary substantially. The driver now accumulates the
union per cell per threshold and it is the headline; the per-budget curve is retained because its
*shape* is what demonstrates the non-monotonicity.

### A label corrected at the same time

"F1 rose under attack" was initially labelled *investigate*. Given non-monotonicity it is an
**expected** outcome — the perturbation pushed flows deeper into the attack region and helped the
detector. Relabelled **ATTACK BACKFIRED**, because crying wolf on a normal result is its own kind of
reporting error.

### An operational mistake worth recording

The first sweep was relaunched without killing the original background process, so **two writers
were appending to the same checkpoint file** for a short period. Caught by noticing the progress
counter jump to 111/354 within 30 seconds of a `--fresh` start. All Python processes were killed,
the checkpoint deleted, and a **single** clean run started. No corrupted data entered any analysis —
the suspect file was discarded, not repaired.

**Affects:** new `Security/scripts/{evasion_driver.py, evasion_analyse.py}`;
`03_EVASION_SPEC.md` §6 criterion 2 amended with §6.1 added. **Sweep in progress; no evasion result
accepted yet.** `perturb.py`, `harness.py`, `mde_pilot.py` untouched.

---

## 2026-11-05 (step 1b) — Evasion spec PRE-REGISTERED, with predicted outcomes. No measurement taken.

`03_EVASION_SPEC.md` written. **No evasion code and no evasion measurement yet** — the next session
must not start step 3 until this spec has been reviewed.

### The honest thing the spec had to say up front

The margin analysis already measured, per flow, the smallest in-cone budget that flips it. **So the
no-feedback evasion rate at budget e is arithmetically the fraction of flows with eps* <= e** — a
restatement of the margin distribution, not independent evidence. Pretending otherwise would be
double-counting one measurement as two findings.

§1 therefore states plainly what the sweep *does* add, which is four things margins cannot give:

1. **Rule 6 under attack, on the full pool** — macro-F1, trivial baseline and ROC-AUC with attack
   rows perturbed and benign rows untouched. **This is the only way to separate a capacity effect
   from a calibration effect under attack**, which is the distinction Phase 3 was built around and
   which a per-flow flip count cannot see.
2. **A consistency check that must pass** — because the evasion rate is derivable from eps*, the two
   must agree. That is acceptance criterion 2 and it is free evidence.
3. **A stronger-attacker bound** — a 16-query random search within the cone, which *exceeds* the
   threat model and is labelled as an upper bound wherever it appears, never as the headline.
4. **An operational number** a deployer can act on, rather than a margin percentile.

### Predictions registered as exact numbers, not hand-waves

Computed from the actual pooled eps* distribution over **372,736 fp32 flows** before any evasion run:

| eps | 0.12 | 0.45 | 1.6 | 5.6 | 20.0 | 69.0 |
|---|---|---|---|---|---|---|
| predicted pooled evasion rate | **2.8%** | **8.4%** | **26.0%** | **37.8%** | **48.7%** | **60.7%** |

Criterion 2 can be checked directly against these. A flat curve would indicate a pipeline fault
rather than anything interesting about the models.

Seven specific expectations are registered in §7, including two that are predictions *against* the
project's own thesis:

- **`d_evade_gap` is predicted POSITIVE-or-null, not negative.** The margin analysis found all three
  established `d_unreach_gap` cells pointing the "wrong" way. **The project's cross-network pattern
  is predicted NOT to appear in the evasion domain**, recorded now so that confirming it later is a
  result rather than a retreat.
- **Pruning is predicted to show nothing**, consistent with Phase 2 (no size change), Phase 3 (cost
  without benefit), Phase 4 (8/8 cells latency-identical) and the margin analysis (28.7% unreachable
  versus fp32's 28.3%).

### Cost control declared in advance rather than improvised

Rule 6 needs the **full pool**, because the trivial baseline depends on class balance — so the
primary arm is full-pool, all 6 budgets, `all` direction only. Single-axis directions get one budget;
the stronger-attacker arm gets a subsample. **If the run exceeds 120 minutes, the stronger-attacker
arm is dropped first — the variant grid is never trimmed**, because that would break comparability
with the margin analysis.

### A sign convention that is a trap, so it is stated everywhere

**Positive `d_evade` means weaker** (more evasion succeeds), whereas **negative `d_unreach` meant
weaker** (more flows became reachable). The conventions are opposite because one counts successes
and the other counts failures. Both are restated wherever the numbers appear; a silent sign flip
between two tables in the same study is exactly the kind of error that survives review.

### What the step is pre-committed NOT to claim

§9 fixes the limits before the write-up can drift into them: this is not a problem-space attack
(records are perturbed, not packets transmitted); it says nothing about features outside the six;
it evaluates no defence; and it is **not** a claim that these attacks are practical in the field —
it measures *relative* robustness between compressed and uncompressed models.

**Figures verified:** 9 of 9 cited numbers checked against `results_margin_summary.json` and the raw
records, including recomputing all six predicted evasion rates from the pooled distribution.

**Affects:** new `Security/03_EVASION_SPEC.md`. `perturb.py` is reused unchanged. **No code written,
no measurement taken, nothing else modified.**

### Next

Step 3 — `evasion_driver.py`, `evasion_analyse.py`, `verify_evasion.py`.
**Checkpoint after every variant from the start**: the margin run was killed twice by the
environment and the first attempt lost all its work. **Stop for review before running.**

---

## 2026-11-05 (later still) — STEP 2 COMPLETE. 354/354 variants, 5,192 records, 6/6 acceptance criteria. Compression takes a DecisionTree from 99.6% un-evadable to 0%. But the gap runs the WRONG way for the project hypothesis.

Margin measurement complete and verified. `results_margin_records.json`,
`results_margin_summary.{json,md}`, `results_margin_verification.json`.
**The pre-registered evasion budget grid is derived and frozen (see below).**

### All six acceptance criteria PASS

| # | Criterion | Result |
|---|---|---|
| 1 | ε=0 reproduces Phase 3 to 4 dp | **`+0.000000`** on macro-F1 **and** ROC-AUC (0.5148 / 0.6749) |
| 2 | Cone assertions hold, and fire | **256,000 generated rows** across 4 directions × 8 budgets, scalar and vector ε; **9 of 9 injected violations caught** |
| 3 | Shared code untouched | `harness.py`, `mde_pilot.py`, `compression_sweep.py` — hashes recorded, mtimes all predate this work |
| 4 | Nothing written into `frozen/` | 0 of 20 files modified since the work began |
| 5 | Rule 6 per cell | 704 cells all carry macro-F1 + baseline + ROC-AUC; **16 fp32 cells fail the bar and are listed but excluded from margin conclusions** |
| 6 | Both floors + non-comparability rule | 974 paired cells all carry `mde_cell` and `mde_conservative`; 1,637 pairs excluded, **1,047 as non-comparable** |

Criterion 1 is the one that matters most: the chain **Phase 1 Keras → Phase 3 TFLite → this driver**
is exact end to end. Criterion 2 was written adversarially on purpose — a happy-path check only
proves the code runs; what matters is that the guard **fires**, so nine violations were injected and
all nine were caught.

### ⚠️ THE PRE-REGISTERED EVASION BUDGET GRID — derived and frozen

Spec §6's rule executed on the complete run, with no judgement applied:

| | |
|---|---|
| Pooled flows (fp32 · `all` · fixed-0.5) | 372,736 |
| Pooled fraction unreachable | **36.2%** — below 50%, so the **real rule applies**, not the fallback |
| **Derived grid** | **`[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`** |

The full pooled ε\* distribution is published in `results_margin_summary.{json,md}` regardless of
outcome, as §6 requires, so the derivation is checkable and no slice was selected. **This grid now
governs the evasion sweep and must not be re-derived after seeing evasion results.**

### A spec extension, forced by the data and logged before use

§5.3 defined the paired comparison on `median_eps` alone. **That was the wrong primary quantity for
this data.** When an fp32 model is 99.6% unreachable its median is suppressed by §5.4, so `d_margin`
is undefined for exactly the cells where the effect is largest — it found only **7 of 446** cells
established.

The effect lives in **reachability**, not in the median among reachable flows. So `d_unreach` and
`d_unreach_gap` were added, applying §5.3's pairing logic to `frac_unreachable` — already a §5.2
primary quantity, so this is not fishing. It needs no median and is therefore defined for **every**
pair: **42 of 528 cells established.**

**The 1,047 non-comparable exclusions are themselves the result.** They say compression does not
merely shift margins — it changes **which flows are evadable at all**.

### The finding: `ccp_alpha` destroys DecisionTree evasion-robustness

Restricting to the primary `all` direction at the fixed 0.5 threshold — **11 of 84 cells established
under the conservative floor: 10 weakenings, 1 strengthening.** 8 of the 10 weakenings are
DecisionTree, 2 are `keras_mlp`.

| Family | Technique | Level | Source | Kind | unreachable fp32 → variant | d_unreach | conservative floor |
|---|---|---|---|---|---|---|---|
| decision_tree | ccp | 0.6 | Bot-IoT | **cross** | **99.6% → 0.0%** | **−0.996** | 0.0151 (**66×**) |
| decision_tree | ccp | 0.8 | Bot-IoT | **cross** | **99.6% → 0.0%** | **−0.996** | 0.0151 (**66×**) |
| decision_tree | ccp | 0.6 | Bot-IoT | same | 95.9% → 0.0% | −0.959 | 0.6854 (1.4×) |
| decision_tree | ccp | 0.8 | Bot-IoT | same | 95.9% → 0.0% | −0.959 | 0.6854 (1.4×) |
| decision_tree | ccp | 0.6 | Bot-IoT | cross | 92.1% → 0.0% | −0.921 | 0.1333 (6.9×) |
| decision_tree | ccp | 0.4 | Bot-IoT | same | 95.9% → 8.9% | −0.869 | 0.6666 (1.3×) |
| keras_mlp | qat_int8 | — | NF-BoT-IoT | same | 69.1% → 34.9% | −0.341 | 0.2516 (1.4×) |

**An essentially un-evadable model becomes a fully evadable one**, at a median budget of ε ≈ 2.9 —
roughly tripling duration/bytes/packets plus about 3 s, 300 B and 3 packets. **This is §8's
pre-registered primary hypothesis, confirmed far more strongly than "shortens margins."**

**Note which cells are solid and which are marginal.** The two cross-network cells clear their
conservative floor by **66×**. The same-network cells clear theirs by only **1.3–1.4×**, because
n=3 and the three fp32 seeds disagree substantially (unreachable spans 88–99.8%). So the
**cross-network DecisionTree result is rock solid and the same-network one is marginal** — a
distinction the conservative floor exists to expose and which a point-estimate floor would have
hidden.

### ⚠️ But the GAP runs the wrong way for the project hypothesis

`d_unreach_gap = d_unreach(cross) − d_unreach(same)`. Negative would mean compression weakened the
model **disproportionately on the unseen network** — the security analogue of the project's headline
question. **3 of 36 gap cells are established, and all three are POSITIVE:**

| Family | Technique | Level | Direction | d_same | d_cross | **gap** |
|---|---|---|---|---|---|---|
| decision_tree | ccp | 0.8 | NF-ToN-IoT → NF-CIC2018 | −0.180 | −0.008 | **+0.172** |
| decision_tree | ccp | 0.8 | NF-BoT-IoT → NF-ToN-IoT | +0.116 | +0.608 | **+0.492** |
| decision_tree | ccp | 0.4 | Bot-IoT → IoT-23 | −0.869 | −0.000 | **+0.869** |

**Compression weakened these models MORE on their own network than on the unseen one.** So the
project's central pattern — compression costs disproportionately more cross-network — **does not
reproduce in the evasion domain.** Compression does create a large evasion weakness, but it is not a
*cross-network-specific* weakness.

This is a clean negative result on the project's own hypothesis, and it is reported as such. It also
sharpens what the accuracy finding does and does not mean: Phase 3's cross-network compression
penalty is about **discrimination on natural traffic**, not about **adversarial reachability**. The
two are separate failure modes and compression affects them differently.

### A second finding, unprompted: the family you would deploy is the least robust

Mean fp32 unreachable fraction by family (`all` direction, fixed 0.5) — higher is more robust:

| Family | mean unreachable | reading |
|---|---|---|
| logistic_regression | **71.5%** | most robust to in-cone evasion |
| decision_tree | 52.8% | |
| keras_mlp (128,64,32) | **28.3%** | ~72% of flows evadable |
| keras_mlp (32,16) | **28.5%** | ~72% of flows evadable |

**The MLP is the least evasion-robust family before any compression is applied** — and Phase 4
measured it as **~33× faster per flow** than DecisionTree and the only family whose artifact
compresses usefully. So the deployment-preferred family is also the most evadable, independently of
compression. That belongs in the Phase 5 trade-off alongside the latency and size numbers.

### Measurement notes worth keeping

- **A pattern I flagged mid-run and then had to withdraw.** Early partial data suggested
  cross-network traffic was *harder* to evade than same-network. On the complete data that was an
  artifact of looking at one architecture: `keras_mlp(32,16)` fp32 shows **0.0%** unreachable
  cross-network where the `128,64,32` arm showed 88.9%. The claim was never recorded as a finding.
- **The run was killed twice by the environment**, at variant 28 and at 254. The first attempt wrote
  results only at the end and lost everything; checkpoint-and-resume was added immediately
  afterwards and the second and third kills cost **zero** work. Final run: 354/354, 5,192 records.
- **A driver-local `CachedTFLiteAdapter`** was added because `mde_pilot.TFLiteAdapter` constructs a
  fresh interpreter per call and the margin search makes ~500 calls per variant. Verified
  **bit-identical (0.000e+00)** to the original across six shapes including a repeat resize.
  `mde_pilot.py` stays byte-identical, per criterion 3.

**Affects:** new `Security/scripts/{margin_driver.py, margin_analyse.py, verify_margin.py,
results_margin_records.json, results_margin_summary.json, results_margin_summary.md,
results_margin_verification.json}`; `margin_analyse.py` carries the `d_unreach` extension.
**No measurement outside this phase changed. No frozen data touched. `harness.py`, `mde_pilot.py`
and `compression_sweep.py` byte-identical, verified by criterion 3.**

### Next

Step 1b — write `03_EVASION_SPEC.md` using the frozen grid `[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`.
**Stop for review before Step 3 runs.**

---

## 2026-11-05 (later) — Step 2 started. SPEC AMENDED before any measurement: the budget is hybrid, not purely relative. Cone implemented and unit-tested.

Wrote `scripts/perturb.py` (the feasible cone, no model code) and tested it. **No margin measured
yet** — this entry records an amendment made *before* any result existed, which is the only kind of
amendment a pre-registered spec permits.

### The amendment, and the pre-run check that forced it

`02_MARGIN_SPEC.md` §2 originally specified a purely **relative** budget, `x -> x * (1 + eps)`, so
that budgets would be comparable across four datasets whose byte and packet scales differ by orders
of magnitude. That reasoning was sound but incomplete: **a multiplicative budget cannot move a
feature that is zero**, and a check of the frozen pools showed zeros dominate the cross-network
targets.

| pool | `src_bytes` = 0 | `duration` = 0 | all three = 0 |
|---|---|---|---|
| `IoT-23` (target) | **99.5%** | 60.6% | 10.5% |
| `TON_IoT` (target) | 75.6% | 25.7% | 0.9% |
| `NF-ToN-IoT` (target) | 0.0% | **75.8%** | 0.0% |
| `Bot-IoT` (source) | 0.0% | 0.0% | 0.0% |

Under the original spec the `byt` direction would have been a **near-total no-op on IoT-23**, and
`frac_unreachable` would have been inflated by a **parameterisation limit reported as model
robustness.** That is the same class of false finding as the Phase 4 clock-tolerance bug and the
pass-2 measurement-order artifact: a measurement choice producing an effect that looks like physics.

**Amended to a hybrid budget:** `x -> x * (1 + eps) + eps * SCALE[x]`, with
`SCALE = {duration: 1.0 s, src_bytes: 100 B, src_pkts: 1 packet}`. Proportional for large flows,
additive floor so zeros can move. **eps = 0 remains an exact no-op**, which acceptance criterion 1
depends on.

**Why the scale constants are universal and not data-derived.** `01_THREAT_MODEL.md` §3.2 denies the
adversary any knowledge of the target distribution. A scale taken from pool statistics would hand
them exactly that. Natural attacker units — "delay a second, pad 100 bytes, add a packet" — require
no distributional knowledge and are the attacker's real cost.

**What this changes in interpretation, stated rather than buried:** eps is now comparable in
**attacker effort** rather than in proportion. That the same absolute budget evades on one network
and not another becomes a **finding** instead of a confound. The original §2 text is preserved inside
§2.1 as superseded, not deleted.

### The cone, implemented and tested

`scripts/perturb.py`. Three controllable columns (`duration`, `src_bytes`, `src_pkts`), upward only;
`dst_bytes`, `dst_pkts` and `proto` never move. Four fixed directions (`dur`, `byt`, `pkt`, `all`),
with `all` primary.

Two implementation decisions worth recording:

1. **Perturbation acts on RAW flow quantities, before preprocessing.** An attacker controls seconds
   and bytes, not log1p-transformed scaled features. So the dataframe columns are perturbed and
   `harness.treeprep` / `harness.smoothfeat` run afterwards, exactly as they would on real captured
   traffic. Perturbing the preprocessed matrix would permit feature vectors no real flow could
   generate.
2. **eps is a per-row VECTOR, not a scalar.** `mde_pilot.TFLiteAdapter` constructs a fresh
   `tf.lite.Interpreter` on every `predict` call, so a per-flow scalar loop would mean ~25,000
   interpreter constructions per variant. A vector lets the whole bisection run as ~22 **batched**
   predictions instead. This is a 1000x difference in run time, not a micro-optimisation.

**Constraints are assertions, not comments.** `assert_in_cone()` checks monotonicity,
packets-carry-bytes, integrality and non-negativity, and that no column outside the cone moved — on
every generated row, at the point of generation. `MIN_FRAME_PAYLOAD = 1 byte` is deliberately the
**weakest** defensible value so the constraint cannot be accused of being tuned to suppress the
attack; a larger, more physically realistic value would only make the adversary weaker.

**Tested: 12 checks pass**, including that the assertion layer actually *catches* an injected
monotonicity violation, an injected change to a fixed column, and packets-added-without-bytes. A
constraint that cannot be shown to fire is not a constraint.

**Affects:** new `Security/scripts/perturb.py`; `02_MARGIN_SPEC.md` §2.1 (amendment, with the
original rationale preserved as superseded). **No measurement taken. No model loaded. No frozen data
modified** — the pool reads were read-only checks of zero-inflation.

---

## 2026-11-05 — Security addition opened. Threat model and the pre-registered margin spec written. No code, no measurement.

Scaffolded `DOCUMENTATION/Security/` and completed **Steps 0 and 1a only**, by explicit instruction.
**Nothing is implemented and nothing is measured.** The next session must not start Step 2 until the
two binding documents have been reviewed.

### Scope agreed, and the ordering changed from the original recommendation

Four options were researched and offered: (1) threat model, (2) evasion experiment, (3)
decision-margin analysis, (4) Pi artifact/extraction security. **Agreed: 1, 3 and 2.** Option 4 is
recorded in `01_THREAT_MODEL.md` §6 as out of scope **with a reason** — the `.tflite` and `.joblib`
artifacts on the Pi are unencrypted, unsigned and world-readable, which is a real exposure, but it is
orthogonal to the compression-vs-generalization question and would read as a second paper.

**The assistant recommended 1 → 2 → 3. Anas proposed 1 → 3 → 2 and that was adopted** — it is the
better ordering, for three reasons:

1. **The margin analysis calibrates the evasion budget grid.** Sweeping a budget ε *is* measuring
   distance to the decision boundary; the evasion curve is the cumulative distribution of margins.
   Running margins first makes the later grid **derived from data instead of guessed**, which the
   original ordering could not do.
2. **It front-loads the defensible deliverable.** Margin analysis simulates no attack, so it is
   immune to the "your attack is unrealistic" criticism the evasion experiment has to answer. If
   December gets tight, threat model + margins is already a complete security contribution. The
   original ordering put the contestable piece first and the safe piece last.
3. **Precedent inside this project.** Exactly what the Phase 1 MDE pilot did for Phase 3 — measure
   the resolution first, then design the experiment against it.

**The safeguard the reordering requires.** Choosing the budget grid after seeing margins is a
data-dependent choice. It is legitimate only because `02_MARGIN_SPEC.md` §6 pre-registers the
**rule** rather than the numbers — 6 log-spaced points across the 5th–95th percentile of pooled ε\*
over **fp32 cells only**, with a fixed fallback if the majority of flows are unreachable, and the
full distribution published regardless of outcome. That rule must not be changed once margins are
known.

### The finding that shaped the whole threat model

The six aligned features are `proto, duration, src_bytes, dst_bytes, src_pkts, dst_pkts`. Split by
actual attacker control:

| controllable, **upward only** | not controllable |
|---|---|
| `duration` (insert delays) | `dst_bytes` — the **victim's** response |
| `src_bytes` (pad own packets) | `dst_pkts` — the **victim's** response |
| `src_pkts` (fragment / add packets) | `proto` — fixed by the attack itself |

**So the manipulation space is a 3-dimensional upward cone — 3 of 6 features, monotonic increase
only.** This matches the literature, which places perturbations on forward-direction counts, sizes
and timing while noting that flow aggregates depend on the victim's responses.

**The project's central limitation becomes a methodological advantage here.** The six-feature schema
has constrained this work since Phase 0; for the security axis it means the manipulation space is
small enough to **enumerate exhaustively and defend line by line**, which is precisely what the
realism literature demands and what most feature-space attack papers cannot offer.

### Why the security axis is a continuation, not a bolt-on

Phase 3's central result was that **12 of 18 apparent cross-network gains were threshold movement,
not improved discrimination.** A model whose fixed-threshold F1 moved while ROC-AUC held is
geometrically operating nearer its decision boundary. **Phase 3 identified that and stopped there.**
Whether a shifted operating point is *reachable by an adversary inside the feasible cone* is the
unanswered follow-on, and it is exactly what the margin analysis measures. `01_THREAT_MODEL.md` §5
tabulates this per phase: what each of Phases 0–4 establishes, and what it does not.

### Pre-registered expectations, recorded before any measurement

So neither outcome can later be presented as a surprise:

- **Primary hypothesis:** DecisionTree `ccp_alpha` shortens margins. `ccp` removes decision nodes,
  coarsening the partition — and those are the **only 4 cells whose Phase 3 compression penalty
  survived a conservative floor**.
- **Most likely overall:** no measurable margin change on the MLP, consistent with Phase 3 finding no
  conservatively-established MLP penalty and with reports that quantization causes gradient masking.
- **Pruning expected to show nothing**, consistent with Phase 2 (no size change), Phase 3 (cost
  without benefit) and Phase 4 (8/8 cells latency-identical).
- **A majority-unreachable outcome is plausible** and is handled by §6's fallback rather than being
  discovered as a problem.

### Two design traps written into the spec before they could be hit

- **`ε* = ∞` breaks a median.** Unreachable flows are recorded, not dropped; medians are computed
  over reachable flows **with `frac_unreachable` always reported beside them**; a cell more than half
  unreachable has its median **suppressed**; and `d_margin` between cells with different
  `frac_unreachable` is **flagged non-comparable and excluded**, because the two medians would be
  over different sub-populations.
- **Measuring geometry is not the same as adversary capability.** The margin search queries the
  model, which would contradict the no-feedback threat model if it were an attack. It is not — it is
  us measuring a property of the model. `02_MARGIN_SPEC.md` §4.4 states the distinction explicitly,
  and it must be restated wherever margins are reported.

### Carried forward unchanged from earlier phases

Rule 6 (macro-F1 + trivial baseline + ROC-AUC together); per-cell primary **and** conservative noise
floors (the chi-square correction that overturned a Phase 3 headline on 4 Nov — n=3 → 6.28×);
`harness.py` byte-identical with only a driver-local `lru_cache`; generated figures only; and
**nothing written into `frozen/`**, with Rule 3b intact — target pools read as-is, never
deduplicated.

**Affects:** new `DOCUMENTATION/Security/{00_INDEX.md, CONTINUE_HERE.md, 01_THREAT_MODEL.md,
02_MARGIN_SPEC.md, 07_CHANGELOG.md, scripts/, evidence/}`. **No code written. No measurement taken.
No existing file in any phase modified. No frozen data touched.**
