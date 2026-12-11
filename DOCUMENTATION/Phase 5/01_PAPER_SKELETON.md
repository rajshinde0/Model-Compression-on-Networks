# Phase 5 — paper skeleton, with the evidence mapped to every section

**What this is:** a structure in which every section states the claim it makes and names the file
and figures that support it. **It is not prose.** The writing is yours; this exists so that writing
it is slot-filling rather than facing a blank page, and so that any claim you cannot support shows
up now rather than in a viva.

**How to read each block:** *the claim* → *the evidence* → *the trap* (where one exists).

**Rule for every number you type from here on:** it must exist in a `results_*.json`. The project
has logged this error twice (Phase 1 Error #1, and a 591 B typo on 5 Nov). Quote from the generated
`.md` files, not from this skeleton and not from memory.

---

## 0. Title and abstract

**Title:** *Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection
Systems*

**The abstract has to do something unusual: report a narrow positive and a broad negative in the
same breath, without either sounding like an apology.** Suggested load-bearing sentences:

- 8 datasets screened, **zero of 25 valid pairs transfer in both directions** → the study is
  necessarily single-direction
- **783 compressed variants**, 4 frozen directions, measured on accuracy, real hardware, and
  adversarial robustness
- the compression penalty is **established in 4 of 116 cells, all DecisionTree** — and **70 of 116
  cells show no effect at all**
- **the three axes disagree**, and the decision rule has to be built on that

**Do not** write an abstract that promises "compression damages cross-network generalization." The
data does not support it as a general claim, and §5 is where that gets said.

---

## 1. Introduction — why the question exists

**The claim.** IoT intrusion detection runs on constrained hardware, so models get compressed. If
compression damages generalization *unevenly*, a model that tests fine degrades in deployment on
unfamiliar traffic — and nobody sees it, because the headline metric does not move.

**The evidence.**
- Cross-network transfer is hard before compression is involved: **zero two-way transfer across 50
  measured directions**, all 41 failures reducing to **three mechanisms** (12 no-benign-class,
  18 concept shift, 11 other) — `Phase 0/07_CHANGELOG.md`, `PHASE0_TEAM_REFERENCE.md`
- Transfer depends on the **model family**, before compression — `Phase 0`, and confirmed twice in
  Phase 1 (§3 below)
- Edge deployment is real, not hypothetical: measured on a Pi 3 B+ — `Phase 4/01_PI_AS_BUILT.md`

**The gap this fills.** The compression-robustness literature is unsettled: quantization causes
gradient masking that can *raise* apparent robustness (arXiv 2105.00227), pruning's robustness
effect "neither significantly deteriorates nor improves" (arXiv 2308.08160). Nobody has measured
compression against *cross-network* generalization on real edge hardware with an adversarial axis.

---

## 2. Related work — three anchors, and Hooker is the important one

### 2.1 Hooker (2019) — the framing that makes your narrow result expected

**Read this one properly; it is the difference between "we found a small effect" and "we confirmed a
known mechanism in a new domain."**

Hooker et al., *What Do Compressed Deep Neural Networks Forget?* (arXiv 1911.05248), found that
compression damage **is not uniform**. It concentrates on a narrow subset of inputs — "pruning
identified exemplars" — while **top-line accuracy barely moves**. Models with radically different
weight counts have comparable headline metrics and diverge sharply on a small slice of the data.

**The argument to make, and it is yours to own:**

> Hooker measured non-uniform compression damage **across classes**. This study measures it
> **across networks**. The structure of the result is the same: 70 of 116 cells show no effect,
> while the damage concentrates in 4 cells on one model family. A study reporting only aggregate
> accuracy would have concluded compression is harmless here — which is precisely Hooker's point,
> relocated from class imbalance to distribution shift.

**That reframes your 4-of-116 from a weak finding into a predicted one.** Make the argument
explicitly; do not leave the reader to infer it.

**Honest boundary:** Hooker's mechanism is about *memorisation* of rare examples. Yours is about
distribution shift between capture environments. **Say that the analogy is structural, not
mechanistic** — you have not shown the same cause, only the same shape.

### 2.2 Realistic attacks on ML-NIDS — why your threat model is defensible

- Apruzzese et al., *Modeling Realistic Adversarial Attacks against NIDS* (ACM 10.1145/3469659) —
  the three realism criteria: **knowledge restriction, domain constraints, manipulation space**
- Hashemi et al. (NSF 10182659) and the perturb-ability score work
  (ScienceDirect S2214212626000396) — forward-direction features are attacker-controllable; flow
  aggregates depend on the victim
- arXiv 2306.05494 — evasion attacks "remain impractical" against ML-NIDS in realistic settings.
  **Cite this against yourself**, in §5

**Your position:** all three realism criteria are satisfied *by construction*, not by assertion —
black-box with no feedback (the deployment scores offline), and a manipulation space of exactly
three upward-only features. `Security/01_THREAT_MODEL.md` §3–4

### 2.3 Arp et al. — the pitfalls paper, used as a compliance checklist

*Dos and Don'ts of Machine Learning in Computer Security* (USENIX Sec '22). Lab-only evaluation in
92% of surveyed papers, base-rate fallacy in 77%, inappropriate performance measures in 69%.

**Claim three of these explicitly as design decisions, with the receipts:**

| Pitfall | How this study avoids it |
|---|---|
| Base-rate fallacy | **Rule 6** — macro-F1 never reported without the trivial baseline. On Bot-IoT, always-attack scores 99.94% |
| Inappropriate measures | Evasion defined as *missed-at-ε / detected-at-ε=0*, not a raw accuracy drop |
| Lab-only evaluation | Measured on physical hardware; bias directions stated (`Security/01_THREAT_MODEL.md` §4.2) |

---

## 3. Method

**Everything here already exists in `EXPERIMENTAL_DESIGN.md` — do not re-derive it.**

| Sub-section | Source | Key figures |
|---|---|---|
| The 2×2 — one model, four scores | §2 | 1 parent × 2 compression states × 2 test sets |
| Worked example with real numbers | §3 | fp32 gap 0.2627 → int8 gap 0.0332, `d_gap` −0.2295 |
| The 2×2×2 — the adversarial axis | §2.1 | + {clean, attacked} |
| **What a model actually contains** | §1.1 | LR = 10 numbers; tree = 67 nodes; MLP = 11,649 numbers |
| Scale and the population | §4 | 4 directions from **3 sources**; 783 variants; 116 cells |
| What ran where | §5 | PC for accuracy, Pi 3 B+ for cost. **No GPU** — CPU-only, evidenced |

**Three method decisions that need defending in the text, because a reviewer will ask:**

1. **Why a Pi 3 and not a Pi 5.** A faster board makes kilobyte-scale differences vanish into
   timing noise; the Pi 3's 1 GB keeps memory a real constraint; and a cheap old box *is* the honest
   edge device. `PI_SETUP.md` §2 — **present as a design choice, not a limitation.**
2. **Why MLP(128,64,32) despite it being the worst transferer.** It is the only swept architecture
   whose int8 savings are measurable on a Pi 3. The trade-off is monotonic with no exception.
   `Phase 1/04_MLP_ARCHITECTURE_DECISION.md`
3. **Why everything is paired against its own fp32 parent at the same seed.** `Bot-IoT` feeds two
   directions, so there are 4 unseen-network measurements but only **3** seen-network ones.
   Averaging across directions would double-weight it. `EXPERIMENTAL_DESIGN.md` §4

**And state the metric policy as policy, not preference** — `implementation_plan.md` §5:
fixed-0.5 macro-F1, ROC-AUC **and** source-calibrated macro-F1 are co-primary; **flat ROC-AUC with
a moving fixed-threshold F1 is a calibration effect, never capacity.**

---

## 4. Results

### 4.1 Accuracy — and the decomposition is the result

**Source:** `Phase 3/scripts/results_phase3_summary.md` · **116 cells, 964 paired rows**

**The claim.** Compression's effect on the generalization gap is mostly undetectable, and the
obvious reading of the detectable part is wrong.

**The evidence, in the order it should be presented:**

1. **The measurement is exact at ε=0.** fp32 TFLite reproduced Phase 1 Keras at **`+0.000000`** on
   both metrics. Lead with this — it licenses everything after it.
2. **70 of 116 cells are NULL.** Report as a result.
3. **Of 46 detectable cells, 41 "narrowed the gap"** — which reads as compression *helping*.
4. **That reading is false.** `gap = same − cross`, so: **21** narrowed because the same-network side
   *degraded*; 2 degraded both; only 18 had cross genuinely improve. Of those 18, ROC-AUC splits them
   **6 calibration / 6 genuine / 6 ROC-worsened-while-F1-rose**.
   → **6 of 46, not 41.**
5. **Then the conservative floor.** A point-estimate noise floor is an *estimate*: at n=3 the true sd
   can be **6.28×** it. Substituting the 95% upper bound: detectable **46 → 27**, widened **5 → 4**.
6. **The final claim: 4 cells, all DecisionTree `ccp_alpha`** — `NF-BoT-IoT→NF-ToN-IoT` at
   `ccp` 0.4/0.6/0.8 (`d_gap` +0.0194 / +0.0275 / +0.0228) and `NF-ToN-IoT→NF-CIC2018` at
   `ccp` 0.8 (+0.0111). **No surviving MLP evidence.**

**⚠️ The trap, and it is the single most quotable methodological point you have.** The cell with the
**largest** effect is the only one that **failed** the conservative floor: `d_gap +0.0608` on
MLP(128,64,32) `prune_then_int8` 0.2 clears its primary floor by 1.06× and fails the
conservative one outright.
**Effect size and statistical security ran in opposite directions.** Say explicitly that `d_gap`
must never be ranked by magnitude.

### 4.2 Hardware cost — three predictions refuted

**Source:** `Phase 4/scripts/results_pi_cost_table.md` and `..._pass2.md`
**279 distinct artifacts measured across 342 runs** (216 MLP + 63 sklearn, the sklearn set run twice
as an order control), **0 discarded**

| Claim | Figure |
|---|---|
| **Pruning buys nothing, confirmed on hardware** | **8 of 8** cells: identical size, latency within **0.12–0.43%** |
| **int8 helps latency only on the big model** | **0.835×** per-flow on (128,64,32); **0.994×** — nothing — on (32,16) |
| **Memory cannot separate variants** | all 24 cells in 42,767–43,682 kB; framework is **~892×** the model |
| **The runtime matters 102× more than the model** | 21.3 µs to 2,182.9 µs, split entirely by runtime |
| **Artifact size inverts against latency** | LR is the **smallest** artifact (1,529 B) and the **slowest** thing measured |
| **The ranking inverts under batching** | DecisionTree 33× slower per flow, **2.6× faster** at batch 1024 |
| **The int8 deployment artifact is the worst per-flow choice** | `ptq_int8_io` 4.9×/7.1× slower — client-side conversion costs **4.0× the inference**, while the float-I/O graph does it internally for **0.68 µs** |

**Two self-caught errors to report here**, because they are what makes the 0-discarded claim
credible:
- A clock assertion of *exact* equality would have **spuriously discarded ~15% of 216 runs** —
  readings scatter ±2 kHz and sometimes read *above* nominal
- A pass-2 "detectable" cross-network latency penalty **flipped sign** when the measurement order
  was reversed; it was cache warming

**And one honest confound:** the residual memory differences are **not model-attributable** —
`32,16 ptq_int8` is 0.6 kB smaller on disk yet shows 594 kB *more* peak RSS. Only the
baseline-dominance conclusion is claimed.

### 4.3 Adversarial robustness — the axis that reverses

**Source:** `Security/scripts/results_margin_summary.md` and `results_evasion_summary.md`
**354 variants each · 5,192 and 19,234 records · 6/6 acceptance criteria on both**

**The threat model first, because it is the section's foundation.** Only **3 of 6 features are
attacker-controllable, and only upward** — `duration`, `src_bytes`, `src_pkts`. The manipulation
space is a 3-dimensional upward cone, **small enough to enumerate exhaustively and defend**.
**Make the point that the project's central limitation is the security axis's greatest asset.**

| Claim | Figure |
|---|---|
| **`ccp_alpha` destroys DecisionTree evasion-robustness** | unreachable **99.6% → 0.0%** (margin, 66× floor); evasion **0.4% → 100.0%** (sweep, ~2000× floor) |
| **The mechanism, from inspecting the artifact** | that 67-node tree has 33 split nodes, **24 testing attacker-controlled features**. `ccp_alpha` deletes nodes |
| **But not uniformly** | **3 of 12** established cells go the *other* way — `ccp` 0.8 on NF-BoT-IoT drops evasion 75.9% → 15.6% |
| **⚠️ The cross-network pattern REVERSES** | `d_evade_gap` 4/4 negative; `d_unreach_gap` 3/3 positive. Opposite conventions, **7 of 7 agree: the OWN network was hurt more** |
| **The deployable family is the least robust** | fp32 evadable: LR **28.4%**, DT 47.8%, MLP **69.5%** — a 40-point spread *before* compression |
| **Adaptivity matters** | the 16-query attacker (exceeds the threat model; labelled) gains **+0.391 mean, +0.743 max** |

**The methodological contribution — give it its own paragraph.** Evasion is **non-monotonic in the
budget** (39.9% of curves): pushing a flow further can carry it back *into* the attack region. Two
consequences: the attacker-optimal metric is the **per-flow union** across budgets, not the max of
per-budget rates (understated by **1.53×**, and by **14×** against the largest budget alone); and
**any single-grid evasion rate on a non-monotonic model is a grid-dependent lower bound** — two
reasonable grids disagreed by up to **0.60** on the same cell. **A published evasion number without
its grid is not reproducible.** This generalises past your project.

---

## 5. Synthesis — the decision rule, and why the axes disagree

**Source:** `Phase 5/scripts/results_tradeoff.md` · **27 candidate variants, 12 with all three axes**
· verdicts **9 NOT WORTH IT · 7 UNRESOLVED · 6 TRADE-OFF · 5 FREE**

**The rule:**

> Compress the MLP with int8 PTQ and stop there. Never prune. Compress a DecisionTree only if
> artifact size genuinely matters, knowing `ccp_alpha` damages both cross-network accuracy *and*
> adversarial robustness. Never compress LogisticRegression.

**Each clause traces to rows** — 8/8 pruning NOT WORTH IT; 2/2 `ptq_int8` FREE (+28,105 B, 16%
faster, no established penalty); 3/3 fully-measured `ccp` TRADE-OFF; both `ptq_int8_io` TRADE-OFF on
latency; LR's int8 file **148 B larger**.

**State the worth-it rule as a judgement call, in the text.** It lives as an editable dict in
`tradeoff.py` and is printed into the output. A reviewer who disagrees with the thresholds can
recompute, and you should invite that.

### ⚠️ This is the section the paper is actually about

**The rule is correct on the resource axes and silent on a risk the study measured:**

- Phase 3's penalty survives on **DecisionTree only** → "int8 is free" rests partly on **absence of
  evidence**, not evidence of absence. Say so.
- Phase 4 says the **runtime matters 102× more than the model** and the ranking **inverts under
  batching** → a windowed deployment should read a different table than a per-flow one.
- The security axis says compression damages robustness **more on the own network**, reversing the
  thesis — and the MLP the rule recommends is the **least evasion-robust family before any
  compression**.

> **Anyone deploying the recommended MLP+int8 gets a cheap, fast model that is also the easiest of
> the three families to evade.**

**Three axes, three answers, one deployment decision.** That is the contribution. A paper claiming
"compression hurts cross-network generalization, here is the number" invites a reviewer to find the
confound. A paper that measures three axes, shows they disagree, and derives a rule anyway is much
harder to attack — and is what you actually have.

**And separate the two failure modes explicitly**, because merging them misreports both:
compression hurts **discrimination on natural traffic** cross-network, and **adversarial
robustness** same-network.

---

## 6. Limitations

**→ `02_LIMITATIONS.md`**, drafted from `00_PROJECT_RECORD.md` §9 and §11. Drop it in whole.

---

## 7. Conclusion and future work

**Conclusion — the three sentences:**
1. The compression penalty on cross-network generalization is real but **narrow**: 4 of 116 cells,
   DecisionTree only, with no established neural-network effect.
2. On real edge hardware, **what you pay for compression is dominated by the runtime, not the
   model** — and pruning pays nothing at all.
3. Compression **does** damage adversarial robustness substantially, but **not** in a
   cross-network-specific way, so the project's central pattern does not generalise across failure
   modes.

**Future work — with the predicted outcome and the reason it was not done, which is stronger than
silence:**
- **Sparse storage** would likely recover pruning's size saving, though at 11,649 weights index
  overhead may approach break-even and sparse kernels are not expected to help latency at this scale
- **A C++ or TFLite-Micro runtime** would make memory discriminating (~1–2 MB vs ~42 MB). **Not
  pursued because scikit-learn models cannot run in those runtimes, which would have broken the
  cross-family comparability §4.2 depends on**
- **Varying the split seed** would supply the training-variance estimate DecisionTree and
  LogisticRegression lack — a different experiment, not an extension
- **A denser evasion grid** would tighten the lower bounds; the margin analysis already provides the
  continuous-bisection counterpart
- **Problem-space attacks** — transmitting real packets rather than perturbing records
- **Artifact security** — the `.tflite` and `.joblib` files are unencrypted, unsigned and
  world-readable on the Pi (`Security/01_THREAT_MODEL.md` §6)

---

## 8. Claims you CANNOT make — checked against the data

Listed so they do not creep in during writing.

| Tempting claim | Why it fails |
|---|---|
| "Compression damages cross-network generalization" | Only **4 of 116** cells, one family. No MLP evidence |
| "Compression improves generalization" | 41 of 46 cells *look* like this; the decomposition shows 21 are same-network degradation and 12 are threshold movement |
| "Pruning is useless" *(unqualified)* | True **for dense storage and dense kernels**. Scope it |
| "int8 is free" *(unqualified)* | Free on the resource axes; the recommended MLP is the least evasion-robust family |
| "Compression hurts the unseen network more" *(adversarially)* | **Reversed** — 7 of 7 established gap cells say the own network was hurt more |
| "These attacks are practical" | Not claimed. Relative robustness only; cite arXiv 2306.05494 against yourself |
| "Memory savings matter on edge devices" | Measured: the framework is **~892×** the model. Memory cannot separate variants |
| "LogisticRegression is unaffected by compression" | It **is** unaffected — but it is also **statistically unmeasurable** on this seed design. Different statement |
| Any RandomForest figure | **Not reproducible** on this machine's sklearn. Phase 0 figures stand as recorded and are flagged |

---

## 9. Figure and table list — all generated, none typed

| # | Content | Generated from |
|---|---|---|
| T1 | The study population — 4 directions, 3 sources, panels | `Phase 1/scripts/results_gate2_table.md` |
| T2 | Compression accounting — size per technique | `Phase 2/scripts/results_compression_accounting.md` |
| T3 | **The accuracy decomposition** — why 41 "narrowings" are 6 | `Phase 3/scripts/results_phase3_summary.md` |
| T4 | The Pi cost table + cost-vs-accuracy join | `Phase 4/scripts/results_pi_cost_table.md` |
| T5 | All three families on one board; the batching inversion | `Phase 4/scripts/results_pi_cost_table_pass2.md` |
| T6 | Margins and reachability per cell | `Security/scripts/results_margin_summary.md` |
| T7 | Evasion, the 2×2×2, and the grid-sensitivity diagnostic | `Security/scripts/results_evasion_summary.md` |
| **T8** | **The three-way trade-off and the decision rule** | `Phase 5/scripts/results_tradeoff.md` |
| F1 | Gap vs compression level, Panel 1 and Panel 2 separately | `Phase 3` — **still to plot** |
| F2 | Evasion rate vs budget, showing non-monotonicity | `Security` — **still to plot** |

**Two figures remain unplotted.** Both read directly off existing JSON — no new measurement.
