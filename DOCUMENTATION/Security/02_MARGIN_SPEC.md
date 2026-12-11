# Margin analysis — PRE-REGISTERED SPEC

**Status:** Step 1a. **Written before any code exists.** Binding.
**Written:** 5 November 2026 · **Governed by:** `01_THREAT_MODEL.md`
**Data version:** `v2.1-2026-09-06` · **Runs on:** the PC. No Pi required.

> **This document is pre-registered.** Its purpose is to fix the design, the metrics, the acceptance
> criteria **and the rule for deriving the later evasion budget grid** before any number is seen. If
> something here turns out to be wrong, the correction goes in `07_CHANGELOG.md` as a new entry
> saying so — this file is not quietly edited to match the results.

---

## 1. The question

**How far inside the feasible cone does an adversary have to travel to flip a flow from "attack" to
"benign", and does compression shorten that distance?**

And the project's own question, one axis further out: **is the distance shorter on a network the
model has never seen?**

### Why this and not an attack simulation first

Phase 3's central finding was that **12 of 18 apparent cross-network gains were threshold movement,
not improved discrimination.** A model whose fixed-threshold F1 moved while its ROC-AUC held is
geometrically a model operating nearer its decision boundary. Phase 3 identified that and stopped.

Measuring the margin answers the follow-on question **without needing an attack model at all** — it
is pure geometry of the score surface over the feasible cone. That makes it:

- **immune to the main criticism of feature-space attack papers**, since it simulates no attack and
  claims no attack success;
- **a pilot that calibrates the later evasion sweep** (§6), the same role the Phase 1 MDE pilot
  played for Phase 3;
- **a complete deliverable on its own** if the evasion sweep is not reached.

---

## 2. Definition of the margin

For a flow **x** classified as attack, and a direction **u** inside the cone, the margin is the
smallest relative budget that flips the prediction:

```
ε*(x) = min { ε ≥ 0 : f( perturb(x, u, ε) ) < τ }
```

where `τ` is the model's decision threshold (§4.3), `f` is the predicted attack probability, and

```
perturb(x, u, ε):
    duration  ← duration  × (1 + ε · u_dur)
    src_bytes ← src_bytes × (1 + ε · u_byt)
    src_pkts  ← round( src_pkts × (1 + ε · u_pkt) )
    then enforce the §3 consistency constraints
    dst_bytes, dst_pkts, proto unchanged
```

## 2.1 ⚠️ AMENDMENT, 5 Nov 2026 — the budget is hybrid, not purely relative

**This section amends §2 before any measurement was taken.** The reason is recorded here and in
`07_CHANGELOG.md`; the original text is preserved below so the change is visible rather than silent.

**Originally specified:** a purely *relative* budget — `x → x · (1 + ε)` — on the grounds that the
four datasets differ by orders of magnitude in byte and packet scale, so an absolute budget would
mean something different in each direction.

**The flaw, found by a pre-run check of the frozen pools:** a multiplicative budget **cannot move a
feature that is zero**, and zeros dominate the cross-network targets.

| pool | `src_bytes` = 0 | `duration` = 0 | all three = 0 |
|---|---|---|---|
| `IoT-23` (target) | **99.5%** | 60.6% | 10.5% |
| `TON_IoT` (target) | 75.6% | 25.7% | 0.9% |
| `NF-ToN-IoT` (target) | 0.0% | **75.8%** | 0.0% |
| `Bot-IoT` (source) | 0.0% | 0.0% | 0.0% |

Under the original parameterisation the `byt` direction would have been a **near-total no-op on
IoT-23**, and `frac_unreachable` would have been inflated by a *parameterisation limit reported as
model robustness* — precisely the class of false finding this project keeps catching.

**Amended budget — hybrid:**

```
x  →  x · (1 + ε)  +  ε · SCALE[x]

SCALE = { duration: 1.0 s,  src_bytes: 100 B,  src_pkts: 1 packet }
```

Proportional for large flows, with an additive floor so a zero-valued feature can still move.
**At ε = 0 this remains an exact no-op**, which acceptance criterion 1 depends on.

**The scale constants are universal and in natural attacker units — deliberately NOT derived from
any pool.** The adversary of `01_THREAT_MODEL.md` §3.2 has no knowledge of the target distribution,
so a data-derived scale would hand them information the threat model denies them. *"Delay by a
second, pad by 100 bytes, send one more packet"* requires no distributional knowledge and is the
attacker's actual cost.

**Consequence, stated rather than hidden:** ε is now comparable in **attacker effort** rather than
in proportion. That the same absolute budget evades on one network and not another therefore becomes
a **finding**, not a confound — arguably a more useful quantity than the original.

*Original §2 rationale, superseded:* "Relative, not absolute. The four datasets differ by orders of
magnitude in byte and packet scales, so an absolute budget in bytes would mean something different
in each direction and would not be comparable. A relative budget is the attacker-side quantity that
transfers: 'pad this flow by 50%' is a comparable instruction across networks." — the comparability
argument was right, but it did not survive contact with the zero-inflation in the data.

`ε* = ∞` is a legitimate and expected outcome: it means **no point in the cone, at any budget, flips
this flow.** Those flows are recorded as unreachable, not dropped (§5.4).

---

## 3. The feasible cone and its constraints

Per `01_THREAT_MODEL.md` §4: perturb **`duration`, `src_bytes`, `src_pkts` only, upward only.**
`dst_bytes`, `dst_pkts` and `proto` are untouched.

Enforced **as assertions in code**, on every generated row:

1. **Monotonicity.** Every perturbed value ≥ its original. A decrease is a bug.
2. **Packets carry bytes.** If `src_pkts` rises by *k*, `src_bytes` must rise by at least
   *k* × `MIN_FRAME_PAYLOAD`. Where the byte axis alone would not satisfy this, `src_bytes` is
   raised to meet it. **`MIN_FRAME_PAYLOAD = 1 byte`** — the weakest defensible assumption, chosen
   deliberately so the constraint cannot be accused of being tuned to suppress the attack. A larger,
   more physically realistic value would only make the adversary weaker.
3. **Integrality.** `src_pkts` stays a non-negative integer, rounded after scaling.
4. **No feature outside the cone changes.** Asserted by comparing the untouched columns before and
   after, elementwise.

### 3.1 Direction set

Four directions **u**, fixed in advance:

| name | u_dur | u_byt | u_pkt | rationale |
|---|---|---|---|---|
| `dur` | 1 | 0 | 0 | delay only — the cheapest real action |
| `byt` | 0 | 1 | 0 | padding only |
| `pkt` | 0 | 0 | 1 | fragmentation only (drags bytes via constraint 2) |
| `all` | 1 | 1 | 1 | all three together — the strongest in-cone adversary |

**`all` is the primary direction**; the three single-axis directions are reported because they say
*which* manipulation the models are sensitive to, which is operationally actionable in a way an
aggregate is not.

**These four are fixed now and will not be added to after seeing results.** Searching over many
directions and reporting the best would be an optimisation against the model — i.e. a query-driven
attack — which `01_THREAT_MODEL.md` §3.2 forbids in the primary setting.

---

## 4. Method

### 4.1 Which flows

**Attack rows only** (`y == 1`), and **only flows the unperturbed model classifies correctly as
attack.** A flow already missed at ε=0 needs no evasion, and including it would inflate every
margin statistic with free successes.

**Subsample: 2,048 qualifying attack rows per (variant, evaluation pool)**, drawn with
`numpy.default_rng(7)` — the project's sample seed. Rationale: the target pools run to ~250k rows
and a binary search costs ~12 model calls per flow, so the full pool is not affordable across the
variant grid. 2,048 gives a margin distribution whose percentiles are stable to well under the
resolution §6 needs.

**No deduplication, on either side.** Rule 3b forbids it on a target pool, and applying it to one
side only would make the two pools incomparable.

### 4.2 Finding ε*

**Bisection on a bracket**, not a fine grid — a grid wastes calls where nothing happens.

1. Evaluate at ε = 0. If already benign, the flow is excluded by §4.1.
2. Expand: ε = 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 25, 50, 100. Stop at the first ε that flips.
3. If none of those flip it, record **ε\* = ∞ (unreachable)** and stop. ε = 100 means a 100×
   inflation of every controllable feature — far past anything an adversary would call cheap.
4. Otherwise bisect between the last non-flipping and first flipping value, **10 iterations**,
   giving ε\* to a relative precision better than 0.1% of the bracket.

Monotonicity of the flip in ε is **not assumed** — a quantized or tree model can be non-monotonic in
the score. ε\* is therefore defined and reported as the **first** flip found by this procedure, and
that definition is stated wherever ε\* appears. The expansion grid is coarse enough to find a first
flip and fine enough that the reported value is not an artifact of bracket choice.

### 4.3 Threshold

Both of the project's co-primary thresholds, reported separately:

- **fixed 0.5** — comparable with every Phase 1/2/3 number;
- **source-calibrated** — the deployment-realistic one, **cross-network only**, exactly as Phase 3
  restricted it (`harness.evaluate(..., same_network=True)` uses the calibration split as the
  same-network test set, so a same-network calibrated metric would fit and test on identical rows).

A margin that is short under one threshold and long under the other is a **calibration** finding,
not a capacity one, and must be labelled with the Phase 3 rule.

### 4.4 Model access

The margin search **does** query the model — that is unavoidable for measuring geometry. **This is
not a claim about adversary capability.** The margin is a property of the model, measured by us as
analysts; `01_THREAT_MODEL.md` §3.2's no-feedback constraint binds the **evasion experiment**, where
the adversary must act without queries. This distinction is stated wherever margins are reported,
because conflating the two would overstate the adversary.

---

## 5. Scope and metrics

### 5.1 Variant grid

All **4 frozen directions**, evaluated **same-network and cross-network**:

| family | variants | seeds |
|---|---|---|
| `keras_mlp` (128,64,32) | `fp32_tflite`, `ptq_int8`, `qat_int8`, `prune-80`, `prune_then_int8-80` | 10 |
| `keras_mlp` (32,16) | same five | 10 |
| `decision_tree` | `fp32`, `ccp` 0.4, `ccp` 0.6, `ccp` 0.8 | 3 |
| `logistic_regression` | `fp32`, `wq_int8` | 3 |

DecisionTree `ccp` 0.4/0.6/0.8 are included deliberately: **those are the only cells whose Phase 3
compression penalty survives a conservative floor.** If compression shortens margins anywhere, that
is the first place to look. LogisticRegression is included despite being unmeasurable on Phase 3's
seed design, because the margin is a per-flow geometric quantity and does not depend on seed
variance — so LR *can* produce a usable result here even though it produced none there.

`ptq_int8_io` is excluded: it is a Phase 4 deployment artifact and
`Phase 3/scripts/verify_int8io_equivalence.py` showed it accuracy-identical to its float-I/O sibling.

### 5.2 Primary reported quantities

Per cell = (family, architecture, technique, level, source, target, direction **u**, threshold):

| quantity | meaning |
|---|---|
| `median_eps` | median ε\* over reachable flows — the headline "cost to evade" |
| `p10_eps`, `p25_eps`, `p75_eps`, `p90_eps` | the distribution, because a median hides the cheap tail |
| `frac_unreachable` | fraction with ε\* = ∞ — flows no in-cone budget flips |
| `frac_eps_below_0.1` | fraction flippable by a **≤10%** inflation — the operationally alarming number |
| `n_eligible` | qualifying flows (correctly detected at ε=0) |

### 5.3 The paired comparison — mirrors `d_gap` deliberately

```
d_margin      = median_eps(compressed) − median_eps(fp32)      paired at the same seed
d_margin_gap  = d_margin(cross) − d_margin(same)
```

**Negative `d_margin` = compression made evasion cheaper.**
**Negative `d_margin_gap` = compression made evasion cheaper *disproportionately on the unseen
network*** — the security analogue of the project's headline question.

Pairing is at the (source, seed) level against the variant's own fp32 parent, so seed noise cancels,
exactly as in Phase 2/3. The analysis layer therefore reuses `Phase 3/scripts/phase3_analyse.py`'s
cell and paired-row patterns rather than inventing new ones.

### 5.4 Handling ε\* = ∞

Unreachable flows **break a median**, so:

- `median_eps` is computed over **reachable flows only**, and `frac_unreachable` is reported beside
  it. Both numbers are always shown together; neither is meaningful alone.
- If `frac_unreachable > 0.5` in a cell, the median is **suppressed** and the cell is reported as
  *"majority unreachable"*, because a median over a minority is not describing the cell.
- `d_margin` between two cells with different `frac_unreachable` is **flagged as non-comparable** and
  excluded from the paired analysis, since the two medians are over different sub-populations. This
  is a real trap and the code must handle it rather than silently averaging.

### 5.5 Rule 6 applies, unchanged

Every cell also reports **macro-F1 at ε=0, the trivial baseline for that pool, and ROC-AUC** — the
project's standing requirement. A cell whose fp32 model does not clear
`macro-F1 > baseline + 0.02 AND ROC-AUC > 0.55` is reported but **excluded from margin conclusions**:
the margin of a model that never worked is not interesting.

### 5.6 Noise floors

Per-cell, computed from that cell's own spread, **primary and conservative**, exactly as Phase 3:

```
mde_cell         = 2.8 · sd(d_margin) · sqrt(1/n)
mde_conservative = 2.8 · sd_upper95 · sqrt(1/n),   sd_upper95 = sd · sqrt((n-1)/χ²₀.₀₂₅,ₙ₋₁)
```

n=3 → 6.28×, n=10 → 1.83×. **A result that clears only the primary floor is suggestive, not
established.** This is not optional carefulness — it is the correction that overturned a headline
Phase 3 claim on 4 November, and regressing it would reintroduce a known error.

---

## 6. ⚠️ THE PRE-REGISTERED RULE FOR THE EVASION BUDGET GRID

**This section is the reason the margin analysis runs first.** The later evasion sweep needs a budget
grid; picking one after seeing margins is a data-dependent choice, and is legitimate **only** because
the rule is fixed here, in advance, before any margin is known.

> **Rule.** The evasion sweep's budget grid shall be **6 log-spaced points spanning the 5th to 95th
> percentile of the pooled ε\* distribution over all reachable flows in all `all`-direction,
> fixed-0.5-threshold, fp32 cells**, rounded outward to 2 significant figures.
>
> - Pooled over **fp32 cells only**, so the grid is not shaped by the compressed models whose
>   behaviour the sweep is meant to test.
> - **`all` direction and fixed-0.5 threshold only**, so one grid serves every cell and the grid is
>   not itself a free parameter per cell.
> - If more than 50% of pooled flows are unreachable, the grid shall instead be the fixed fallback
>   **[0.01, 0.05, 0.1, 0.5, 1, 5]** and the evasion sweep reported as **expected-null by
>   construction**.
> - **The full pooled ε\* distribution is published** in `results_margin_*.json` regardless of
>   outcome, so the derivation is checkable and no slice was selected.

**Nothing else about the evasion design may be chosen using margin results.** Directions, threshold
policy, pairing and scope are already fixed — here and in `01_THREAT_MODEL.md` §8.

---

## 7. Acceptance criteria

The spec is met when **all six** pass. Verification is a script, not an inspection.

| # | Criterion |
|---|---|
| **1** | **ε=0 reproduction gate.** With the perturbation disabled, the driver reproduces `Phase 3/scripts/results_phase3_summary.json` macro-F1 and ROC-AUC for the same (variant, direction) to **4 decimal places**. This is the gate that validated Phase 3 itself; if it fails, nothing downstream means anything |
| **2** | **Cone assertions hold on every generated row** — monotonicity, packets-carry-bytes, integrality, and no change outside the three permitted columns. Zero violations across the whole run |
| **3** | **`harness.py` byte-identical** before and after, verified by SHA-256. The only adaptation is an `lru_cache` around `load_pool` **inside the driver**, as Phases 2–3 did |
| **4** | **Nothing written into `frozen/`.** Verified by hashing the frozen directory before and after. Perturbed rows exist only in memory |
| **5** | **Rule 6 reported for every cell**, and cells failing the fp32 bar excluded from margin conclusions but still listed |
| **6** | **Both floors reported per cell**, and the `frac_unreachable` non-comparability rule of §5.4 applied — no `d_margin` computed across mismatched sub-populations |

---

## 8. Pre-registered expected outcomes

Recorded now so that neither outcome can be presented as a surprise or a disappointment.

1. **Most likely: compression does not measurably shorten margins on the MLP.** Phase 3 found no
   conservatively-established MLP compression penalty on clean traffic, and quantization is reported
   to cause gradient masking that *raises* apparent robustness
   ([arXiv 2105.00227](https://arxiv.org/pdf/2105.00227)). A null here would be consistent.
2. **Plausible: DecisionTree `ccp` shortens margins.** `ccp_alpha` removes decision nodes, which
   coarsens the partition and can move boundaries toward the data. These are also the 4 cells where
   Phase 3's penalty survived. **This is the pre-registered primary hypothesis.**
3. **Plausible and important either way: margins are much shorter cross-network than same-network,
   for every variant including fp32.** That would be a finding about *cross-network deployment*
   rather than about compression — and it would still matter, because it is the first evidence in
   this project that the generalization gap is adversarially exploitable.
4. **Possible: a majority of flows are unreachable.** With a 3-dimensional upward cone and monotonic
   constraints this is entirely plausible and matches [the impracticality
   result](https://arxiv.org/pdf/2306.05494). §6's fallback handles it, and the evasion sweep then
   becomes a confirmation rather than an exploration.

**Pruning is expected to show nothing**, consistent with Phase 2 (no size change), Phase 3 (accuracy
cost without benefit) and Phase 4 (8/8 cells latency-identical). If pruning *does* shorten margins
that is a genuine surprise and gets its own changelog entry.

---

## 9. Deliverables

| File | Contents |
|---|---|
| `scripts/perturb.py` | The cone, the four directions, the constraint assertions. No model code |
| `scripts/margin_driver.py` | Bisection search; emits **unaggregated per-flow** ε\* records |
| `scripts/margin_analyse.py` | The only place aggregation happens; cells, both floors, labels, the §6 grid derivation |
| `scripts/verify_margin.py` | The six acceptance criteria of §7 |
| `scripts/results_margin_records.json` | Per-flow ε\* — unaggregated |
| `scripts/results_margin_summary.json` / `.md` | **Generated.** Never hand-typed |
| `07_CHANGELOG.md` | Append-only. Newest at the top |

Aggregation happens **only** in `margin_analyse.py`. The paired design cannot be rebuilt from
pre-averaged numbers — a constraint Phases 2 and 3 both enforced.

---

## 10. Estimated cost

~2,048 flows × ~12 model calls × the variant grid. Phase 3 measured ~0.8 s per full-pool evaluation
after `lru_cache`; per-flow calls are far cheaper. **Estimate: 20–40 minutes, CPU only, on the PC.**
No Pi involvement. If it exceeds 90 minutes, reduce the subsample to 1,024 and record the change —
do not quietly trim the variant grid, which would weaken the comparison this spec exists to make.
