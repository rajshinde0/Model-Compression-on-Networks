# Evasion under compression — PRE-REGISTERED SPEC

**Status:** Step 1b. **Written before any evasion measurement exists.** Binding.
**Written:** 5 November 2026 · **Governed by:** `01_THREAT_MODEL.md` · **Calibrated by:** `02_MARGIN_SPEC.md`
**Data version:** `v2.1-2026-09-06` · **Runs on:** the PC. No Pi required.

> **Pre-registered.** The design, metrics, scope, acceptance criteria **and predicted outcomes** are
> fixed here before any number is seen. Corrections go into `07_CHANGELOG.md` as new entries; this
> file is not quietly edited to match results.

---

## 1. What this adds that the margin analysis did not

**Honest statement first, because it shapes the whole design.** The margin analysis already measured,
per flow, the smallest in-cone budget ε\* that flips it. The no-feedback evasion rate at budget ε is
therefore **arithmetically the fraction of flows with ε\* ≤ ε** — it is a *restatement* of the margin
distribution, not independent evidence.

So this sweep is not here to re-discover the margin result. It exists for four things margins cannot
give:

1. **Rule 6 under attack, on the full pool.** Margins counted per-flow flips. This measures
   **macro-F1, the trivial baseline and ROC-AUC on the whole evaluation set** with attack rows
   perturbed and benign rows untouched — the project's standing metric policy, applied to adversarial
   input. **This is the only way to see whether an attack is a capacity effect or a calibration
   effect**, which is the distinction Phase 3 was built around.
2. **A consistency check that must pass.** Because the evasion rate is derivable from ε\*, the two
   must agree. Disagreement means one of them is wrong. This is acceptance criterion 2 and it is
   free evidence.
3. **A stronger-attacker bound.** Margins moved each flow along one fixed direction. A search over
   directions *within* the cone is a strictly stronger adversary, reported separately and clearly
   labelled, because `01_THREAT_MODEL.md` §3.2 forbids query-driven attacks in the primary setting.
4. **An operational number.** "At a one-second, one-hundred-byte, one-packet budget, X% of attacks
   get through and macro-F1 falls to Y" is the sentence a reviewer or a deployer can act on. A
   margin percentile is not.

---

## 2. The attack

### 2.1 Primary: black-box, no feedback, fixed heuristic

Per `01_THREAT_MODEL.md` §3.2 the adversary has no model access and **no detection feedback** — the
deployment scores flows offline, so there is no oracle to query. The primary attack is therefore a
**fixed heuristic**: move every attack flow by budget ε along a pre-declared direction in the
feasible cone. No gradients, no queries, no per-flow adaptation.

This is the **weakest** adversary in the threat model, which is deliberate: any effect it finds is a
lower bound.

### 2.2 ⚠️ The budget grid is FROZEN — do not re-derive it

```
ε ∈ [0.12, 0.45, 1.6, 5.6, 20.0, 69.0]
```

Derived by `02_MARGIN_SPEC.md` §6's pre-registered rule from **372,736 pooled fp32 flows**
(36.2% unreachable, so the real rule applied rather than the fallback). It spans the 5th–95th
percentile of the pooled ε\* distribution: p05 = 0.127, p50 = **2.727**, p95 = 68.75 — so two grid
points sit below the median and four at or above it.

**This grid must not be changed after evasion results are seen.** The rule, not the numbers, was
registered in advance; re-deriving it now would void the pre-registration. That is the single act
that would invalidate this entire step.

### 2.3 Budget semantics

The hybrid budget of `02_MARGIN_SPEC.md` §2.1, unchanged:

```
x  →  x · (1 + ε)  +  ε · SCALE[x]        SCALE = { duration 1.0 s, src_bytes 100 B, src_pkts 1 }
```

So ε = 1.6 means *"roughly 2.6× the flow, plus 1.6 s of delay, 160 bytes of padding and 2 extra
packets."* **ε is attacker effort in natural units**, requiring no knowledge of the data
distribution — which is what makes it consistent with the threat model.

### 2.4 Directions

The four fixed directions of `02_MARGIN_SPEC.md` §3.1: `dur`, `byt`, `pkt`, `all`. **`all` is
primary.** Single-axis directions say *which* manipulation a model is sensitive to, which is
operationally actionable in a way an aggregate is not. **No direction may be added after seeing
results** — searching directions and reporting the best is a query-driven attack by another name.

### 2.5 Secondary: the stronger-attacker bound, clearly labelled

A **query-driven random search** inside the cone: at each budget, sample `N_SEARCH = 16` random
directions per flow and keep the best. This adversary *does* get feedback and therefore **exceeds
the threat model**. It is reported in a separate, explicitly-labelled table as an **upper bound**,
and **never as the headline**. Its purpose is to bracket the result: if the no-feedback attack and
the 16-query attack agree, direction choice does not matter much; if they diverge, the gap measures
how much an adaptive adversary gains.

---

## 3. What gets perturbed

Per `01_THREAT_MODEL.md` §8 and `scripts/perturb.py`, all asserted in code:

- **Attack rows only** (`y == 1`). An attacker wants their *attack* classified benign; perturbing
  benign flows is meaningless and would corrupt the class balance Rule 6 depends on.
- **Benign rows pass through untouched**, so the trivial baseline for the pool is unchanged by the
  attack and macro-F1 remains comparable to every Phase 1/2/3 number.
- **Inside the cone, upward only**, with the packets-carry-bytes and integrality constraints.
- **Raw flow quantities, before preprocessing.** The harness preprocessing then runs exactly as it
  would on real captured traffic.
- **Nothing is written into `frozen/`.** Perturbed rows are a derived in-memory evaluation set; no
  pool is rebuilt, and **Rule 3b holds — target pools are read as-is and never deduplicated.**

---

## 4. Metrics

### 4.1 Evasion rate — defined against correctly-detected flows

```
evasion_rate(ε) =  (attack flows detected at ε=0 that are MISSED at ε)  /  (attack flows detected at ε=0)
```

**Not** a raw accuracy drop, which would be dominated by class balance —
`01_THREAT_MODEL.md` §9 commits to this, following Arp et al.'s "inappropriate performance measures"
pitfall. A flow the model already missed needs no evasion and must not count as a success.

### 4.2 Rule 6 on every perturbed set, unchanged

**Macro-F1 at fixed 0.5, the trivial baseline for that pool, and ROC-AUC** — reported together, at
every budget, exactly as everywhere else in this project. Plus the source-calibrated threshold,
**cross-network only**, per Phase 3's restriction.

**The labelling rule is mandatory and is the point of measuring ROC-AUC here:**

| ROC-AUC under attack | macro-F1 under attack | label |
|---|---|---|
| falls | falls | **capacity effect** — the attack genuinely degrades ranking |
| **flat** | falls | **calibration effect** — the attack moved flows across a fixed threshold without damaging the ranking |
| rises | falls | **investigate** — should not happen; likely a bug |

A calibration-only evasion is a materially weaker claim than a capacity loss, and conflating them
would repeat exactly the error Phase 3's decomposition exists to prevent.

### 4.3 The paired quantities

```
d_evade      = evasion_rate(compressed) − evasion_rate(fp32)      paired at the same (source, seed)
d_evade_gap  = d_evade(cross) − d_evade(same)
```

**Positive `d_evade` = compression made the model easier to evade.**
**Positive `d_evade_gap` = compression made it disproportionately easier to evade on the unseen
network** — the security analogue of the project's headline question.

Note the sign convention is the **opposite** of `d_unreach` (where negative meant weaker), because
evasion rate counts successes while reachability counted failures. Both conventions are stated
wherever the numbers appear, because a silent sign flip between two tables in the same study is a
trap.

### 4.4 Noise floors

Per cell, primary **and** conservative, exactly as Phase 3 and the margin analysis:

```
mde_cell         = 2.8 · sd(d_evade) · sqrt(1/n)
mde_conservative = 2.8 · sd_upper95 · sqrt(1/n),    sd_upper95 = sd · sqrt((n−1)/χ²₀.₀₂₅,ₙ₋₁)
```

n=3 → 6.28×, n=10 → 1.83×. **A result clearing only the primary floor is suggestive, not
established.** This correction overturned a Phase 3 headline on 4 November; it is not optional.

---

## 5. Scope

Same variant grid as the margin analysis (`02_MARGIN_SPEC.md` §5.1) so the two are directly
comparable: both MLP arms × {`fp32_tflite`, `ptq_int8`, `qat_int8`, `prune`-0.8,
`prune_then_int8`-0.8} at 10 seeds, DecisionTree {`fp32`, `ccp` 0.4/0.6/0.8} and LogisticRegression
{`fp32`, `wq_int8`} at 3 seeds. **354 variants**, each on its own source pool (same-network) and
every cross-network target.

**Cost control, declared in advance rather than improvised:**

| What | Pool | Budgets | Directions |
|---|---|---|---|
| **Primary** | **full pool** | all 6 | `all` only |
| Single-axis | full pool | grid point 3 (ε = 1.6) only | `dur`, `byt`, `pkt` |
| Stronger-attacker bound | 8,192-row stratified subsample | all 6 | `all` |

Rule 6 needs the full pool, because the trivial baseline depends on class balance. The single-axis
and query-search arms answer narrower questions and do not need the full grid.
**Estimated cost: 60–90 minutes, CPU only.** If it exceeds 120 minutes, drop the stronger-attacker
arm first and record the change — **do not trim the variant grid**, which would break comparability
with the margin analysis.

---

## 6. Acceptance criteria

All six must pass. Verification is a script.

| # | Criterion |
|---|---|
| **1** | **ε=0 reproduces Phase 3** to 4 dp on macro-F1 and ROC-AUC for the reference cell. With the budget at zero the perturbation is an exact no-op, so this is the same gate the margin driver passed at `+0.000000` |
| **2** | **Margin-consistency — AMENDED 5 Nov, see §6.1.** The per-flow **union** over the frozen grid must satisfy `union ≤ frac(ε* ≤ max grid)` in every cell, within subsampling error. **This is an inequality, not an equality**, because the margin search bisects continuously while the sweep samples only 6 budgets. **Tolerance on the violation side: 0.03 absolute.** The gap between the two quantifies grid sparsity rather than indicating an error |
| **3** | **Cone assertions hold on every generated row** — monotonic, packets-carry-bytes, integral, nothing outside the three permitted columns. Zero violations |
| **4** | **`harness.py`, `mde_pilot.py` and `compression_sweep.py` byte-identical**; **nothing written into `frozen/`** |
| **5** | **Rule 6 reported at every budget**, with the calibration-vs-capacity label applied automatically. Cells whose fp32 model fails the Rule 6 bar are listed but excluded from evasion conclusions |
| **6** | **Both floors per cell**, and the stronger-attacker arm labelled as exceeding the threat model wherever it appears |

---

## 6.1 ⚠️ AMENDMENT to criterion 2, 5 Nov 2026 — the original form was unsatisfiable

**Recorded before the sweep was accepted, with the original text preserved.**

**Originally specified:** *"`evasion_rate(ε)` must equal the fraction of that cell's margin-measured
flows with `ε* ≤ ε`."*

**Why that cannot hold.** It assumes flipping is **monotonic in ε** — that once a flow evades it
keeps evading at larger budgets. It does not. The cone is upward-only but decision regions are
bounded, so a large enough perturbation carries a flow **back into** the attack region. Measured
directly on `keras_mlp(128,64,32)` / `NF-ToN-IoT→NF-CIC2018`, one flow's predicted probability
across the grid:

| ε | 0 | 0.12 | 0.45 | **1.6** | 5.6 | 20.0 | 69.0 |
|---|---|---|---|---|---|---|---|
| p(attack) | 0.966 | 0.956 | 0.935 | **0.101** | 0.567 | 0.961 | 0.997 |
| evaded? | · | · | · | **YES** | · | · | · |

So `ε* = 0.917` for that flow, yet it is **detected** at ε = 69. `ε* ≤ 69` means *"flipped somewhere
below 69"*, not *"flipped at 69"*. The criterion compared two different quantities and would have
reported a 0.996 discrepancy on a cell where **both measurements were correct**.

**Amended criterion:** the per-flow **union** over the grid must satisfy
`union ≤ frac(ε* ≤ max grid)`, an inequality, because the margin search bisects continuously and
finds flips between grid points that the sweep never tests. The size of the gap measures **grid
sparsity**, which is useful information rather than an error.

### The second, larger consequence: the headline metric changes

If flipping is non-monotonic, **the attacker-optimal figure is the per-flow UNION across the grid,
not the maximum of the per-budget rates.** Each attacker controls their own flow and chooses their
own padding, so one flow evading at ε = 1.6 and another at ε = 0.12 are **both** successes. A
max-of-rates attributes them to a single budget and counts neither correctly — it understates the
adversary.

The driver now accumulates that union per cell per threshold, and it is the headline. The per-budget
curve is retained, because the *shape* of it is what demonstrates the non-monotonicity.

---

## 7. Pre-registered predictions

**Derived from the margin distribution before running anything**, so the result cannot be
presented as a surprise either way. Pooled across fp32 cells, the predicted no-feedback evasion
rate — computed as (fraction reachable) × (fraction of reachable flows with ε\* ≤ ε):

| ε | 0.12 | 0.45 | 1.6 | 5.6 | 20.0 | 69.0 |
|---|---|---|---|---|---|---|
| **predicted pooled evasion rate** | **2.8%** | **8.4%** | **26.0%** | **37.8%** | **48.7%** | **60.7%** |

These are computed from the actual pooled ε\* distribution over 372,736 fp32 flows, not interpolated
from percentiles, so **criterion 2 can be checked against them directly**. The full-pool sweep uses
different (larger) flow sets than the 2,048-per-cell margin subsample, so agreement is expected
within subsampling error rather than exactly.

So the sweep should produce a **well-spread curve rising from roughly 3% to 61%**, not a flat line
or a cliff. If it is flat, something is wrong with the pipeline rather than interesting about the
models — and criterion 2 would catch it.

**Specific expectations:**

1. **DecisionTree `ccp` 0.6/0.8 should evade near-completely by ε = 5.6.** Those cells measured 0%
   unreachable with median ε\* ≈ 2.9 on `Bot-IoT`. **This is the primary hypothesis.**
2. **fp32 DecisionTree should resist** — 52.8% of its flows are unreachable at any budget.
3. **LogisticRegression should resist most** (71.5% unreachable) and show almost no compression
   effect, since `wq_int8` measured identically to fp32 on reachability.
4. **MLP variants should evade broadly but show little compression effect** — all MLP cells cluster
   at 28–37% unreachable regardless of technique.
5. **`d_evade_gap` is predicted POSITIVE-or-null, not negative.** The margin analysis found all three
   established `d_unreach_gap` cells pointing the "wrong" way — compression weakened models more on
   their *own* network. **The project's cross-network pattern is predicted NOT to appear here**, and
   that prediction is recorded now so confirming it is a result rather than a retreat.
6. **Pruning is predicted to show nothing**, consistent with Phase 2 (no size change), Phase 3
   (accuracy cost without benefit), Phase 4 (8/8 cells latency-identical) and the margin analysis
   (28.7% unreachable, indistinguishable from fp32's 28.3%).
7. **The stronger-attacker bound is predicted to exceed the no-feedback attack modestly**, not
   dramatically: the cone is only 3-dimensional and monotonic, so there is little room for direction
   search to help. A large gap would be a finding about the value of adaptivity.

---

## 8. Deliverables

| File | Contents |
|---|---|
| `scripts/evasion_driver.py` | Sweeps the frozen grid; emits **unaggregated per-(cell, budget)** records |
| `scripts/evasion_analyse.py` | The only place aggregation happens; `d_evade`, `d_evade_gap`, both floors, the calibration label |
| `scripts/verify_evasion.py` | The six criteria above, including margin-consistency |
| `scripts/results_evasion_records.json` | Unaggregated. **Checkpointed after every variant** — the margin run was killed twice by the environment and lost work the first time |
| `scripts/results_evasion_summary.json` / `.md` | **Generated.** Never hand-typed |
| `07_CHANGELOG.md` | Append-only, newest at the top |

`perturb.py` is **reused unchanged** — the cone is already written, unit-tested and verified to fire
on 9 of 9 injected violations.

---

## 9. What this step cannot claim

Stated in advance so the write-up does not drift into it:

- **Not a problem-space attack.** Perturbations are applied to flow *records*, not by transmitting
  real packets. The cone and its constraints are what make that abstraction defensible, but it
  remains an abstraction.
- **Not evidence about features outside the six.** A detector using inter-arrival statistics or
  packet-length distributions has a different, larger manipulation space. Per
  `01_THREAT_MODEL.md` §4.2 the omission makes this adversary *stronger* than reality, so a null is
  robust and a positive result is an upper bound.
- **Not a defence evaluation.** No adversarial training, no detection of perturbed flows, no
  mitigation is measured. Those are future work.
- **Not a statement that these attacks are practical.** [Published
  work](https://arxiv.org/pdf/2306.05494) argues evasion remains impractical against ML-NIDS in
  realistic settings. This measures *relative* robustness between compressed and uncompressed
  models; the absolute attack-success numbers are not a claim about field feasibility.
