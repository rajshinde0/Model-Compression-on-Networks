# 00 — THE PROJECT RECORD

**Every decision taken, why it was taken, and what came of it.**

Written 5 November 2026 by auditing the repository — all six phase changelogs (50 entries), 63
scripts, 909 model artifacts and 60 results files — not from memory. Where a decision was later
reversed or corrected, **both the decision and the correction are here**, because the corrections
are a large part of what makes the surviving numbers credible.

> **How to use this file.** It is the narrative spine. It does not replace anything:
> `EXPERIMENTAL_DESIGN.md` is the design and the findings, each phase's `07_CHANGELOG.md` is the
> append-only primary record, and `implementation_plan.md` is the plan of record. This file explains
> **why the project looks the way it does.**

---

## 1. The project in one page

**Title.** *Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection
Systems.* Final-year project, one person. Deadline **first week of December 2026**.

**The question.** Train an intrusion detector on one network's traffic, test it on a *different*
network, and measure the accuracy you lose. Then compress the model so it fits a Raspberry Pi, and
ask: **does compression cost disproportionately more on the network the model has never seen?**

**Why it matters.** IoT intrusion detection runs on cheap constrained boxes, so models get
compressed. If compression damages generalization unevenly, a model that looks fine in testing
degrades in deployment on traffic unlike its training data — and nobody would see it, because the
headline accuracy metric would not move.

**What exists at the end.** 8 datasets screened → 4 frozen train→test directions · 144 base models
· 783 compressed variants · 116 accuracy cells · 279 hardware runs on a real Pi · two independent
adversarial-robustness measurements · ~10 logged and corrected mistakes.

**The honest headline.** The effect is real but narrow: **4 of 116 cells survive a conservative
statistical floor, all DecisionTree.** There is **no** established neural-network effect. And the
project's three measurement axes — accuracy, hardware cost, adversarial robustness — **do not agree
with each other**, which turned out to be the more interesting result.

---

## 2. Five decisions that shaped everything

Before the chronology, the five choices with the longest reach.

| # | Decision | Why | Consequence |
|---|---|---|---|
| 1 | **Single-direction study, not symmetric** | 0 of 25 valid dataset pairs transferred in *both* directions across 56 screened directions | The original symmetric design was impossible. Scope became "train on A, test on B", approved by the guide as Option B on 23 Aug |
| 2 | **Only 6 features** | Three flow extractors (Zeek, Argus, NetFlow) agree on only six fields | Caps every model's ceiling — but later became the security axis's greatest asset, because it makes the attacker's manipulation space small enough to enumerate |
| 3 | **A Pi 3 B+, deliberately not a Pi 5** | A faster board makes compression savings vanish into timing noise; a Pi 3 *is* the honest edge device | Latency differences stayed resolvable, and memory stayed a real constraint. `PI_SETUP.md` §2 |
| 4 | **Pre-register every spec before measuring** | So a result cannot be tuned after the fact | Cost real pain — three specs had to be publicly amended — but it is why the surviving claims hold up |
| 5 | **Report macro-F1, trivial baseline and ROC-AUC together, always** (Rule 6) | On Bot-IoT, answering "attack" to everything scores 99.94% | Caught six would-be false positives, including the biggest one in Phase 3 |

---

## 3. Phase 0 — does the study exist at all? *(16–24 Aug)*

**Goal:** before building anything, find out whether cross-network transfer happens at all.

### The decisions

**Gate 1 was run, then reversed.** The first feasibility test used a Bot-IoT subset that turned out
to be wrong. When the real 5% subset was recovered the verdict **reversed**. The original run is
preserved as superseded rather than deleted.
→ *Lesson that shaped the rest of the project: verify the data before trusting the measurement.*

**The symmetric design was killed by evidence.** 8 datasets, 56 directions, two model families, with
confidence intervals. **Zero of 25 valid pairs transferred both ways.** UNSW-NB15 and IoT-23 were
each screened specifically as rescue candidates and both rejected.
→ **Result: the planned symmetric study was impossible.** Scope changed to single-direction, and the
guide approved it as *Option B* on 23 Aug.

**All 41 failures were diagnosed, not just counted.** Three mechanisms: 12 cases where the target has
no benign class, 18 concept shift, 11 other. Counts were later revised on v2.0 data from 12/22/7 to
**12/18/11**, and mechanism 3 had been mislabelled.
→ *Diagnosing failures rather than discarding them became the project's habit.*

**A Rule 2 violation in my own data freeze.** The freeze was found to breach the project's own
preprocessing contract. Datasets were rebuilt as **v2.0** and every failure re-diagnosed.
→ **Population went 5 → 6.** Self-inflicted, caught internally, logged.

**A third model family was added.** Logistic regression joined DecisionTree and the MLP.
→ Later proved important in an unexpected way: it is the most adversarially robust family, and also
statistically unmeasurable on this seed design (§8).

**The preprocessing contract was written — 12 binding rules.** The two that mattered most:
- **Rule 3b — never deduplicate a cross-network target.** Getting this wrong had distorted early
  results by up to 0.31, unpredictably.
- **Rule 11 — fit every transform on the SOURCE only.** Fitting on the target leaks the answer.

**ERROR #8 — a changelog entry described work that was never performed.** A cleanup entry was
written in the past tense for work that had not happened.
→ *Fixed, logged, and the reason the project now treats the changelog as evidence rather than
narration.*

**RandomForest's figures were declared non-reproducible (7 Sep).** Phase 0's RF numbers cannot be
reproduced on this machine's sklearn. They **stand as recorded** and are flagged, not quietly
re-run.

### What Phase 0 established

- **Zero two-way transfer** across 50 measured directions
- All 41 failures reduce to **three mechanisms**
- **Transfer depends on the model family** — before compression is involved at all
- **Cross-network behaviour is ~6× less stable than same-network** (seed sd 0.0522 vs 0.0082)

---

## 4. Phase 1 — baselines and the population freeze *(24 Aug – 7 Sep)*

**Goal:** train honest uncompressed baselines, then freeze which directions the study will use.

### The decisions

**Task A — a baseline reproduction check, before anything was built on Phase 0.**
→ **RandomForest does not reproduce on sklearn 1.9.0; DecisionTree and the MLP do.** This is why
RandomForest appears nowhere downstream.

**D1 — NF-BoT-IoT was rebuilt.** Re-sampled to 45,270 rows with 12,084 distinct benign (26.69%),
frozen as verified **v2.1**. The pool is **dedup-limited**: 3.89 samples per parameter.
→ That thin pool later shows up repeatedly as the direction where effects are largest.

**Rule 12 added to the contract**, pre-registering source-pool construction, source-prior
stratification and a source-adequacy threshold.

**GATE 2: PASS — but at exactly its floor.** 4 of 7 directions, 3 in Panel 1.
→ **Population 6 → 4, frozen.** Both drops were diagnosed rather than dismissed:
- `NF-BoT-IoT → NF-CIC2018` had been **RandomForest-carried** — DecisionTree alone does not pass
- `UNSW-NB15 → NF-ToN-IoT` is a **model-class failure**, not marginality: all three MLPs rank
  *backwards* (ROC 0.481 / 0.438 / 0.424)

**Together those two drops are direct evidence for model-family dependence** — a finding, not a
loss.

**Error #1 — a hand-typed Gate 2 table cited the wrong MLP architecture.** Five of seven rows showed
(32,16) figures where the preferred architecture is (128,64,32).
→ Fixed by **generating** the table from JSON. Root cause logged as *"the generated-figures rule was
broken."* Every table since is generated.

**The MLP architecture decision — (128,64,32) chosen despite being the *worst* transferer.**
Deliberate: it is the only swept architecture whose int8 savings are measurable on a Pi 3. The
trade-off is monotonic with no exception — bigger means worse accuracy and more compressibility.
→ Phase 2 later turned this *argument* into a *measurement* (§5).

**Error #2 — `UNSW-NB15 → NF-ToN-IoT` was mischaracterized as "fragile."** It is a model-class
failure. Corrected by a superseding entry, never by editing the original.

**Panel 2 decision.** `NF-ToN-IoT → NF-CIC2018` is reported separately because its target is 88%
benign — an unusual class balance that must not inflate the headline.

**The MDE pilot — the noise floor was measured, not assumed.** Both previously assumed figures were
wrong. The paired floor spans **~33× across directions** (0.0019 → 0.0636 at n=10).
→ And pairing does **not** always help: it helped on 2 of 4 directions and showed no measurable
benefit on 2.

**An overclaim withdrawn the same day.** "Pairing hurts" was retired: with ±40% sampling error on an
sd from n=10, a 0.92–0.93× ratio is indistinguishable from 1.00×. A related source-level claim was
also withdrawn as **confounded** — source identity, benign prior and feature schema are perfectly
collinear across 4 directions, so the claim is untestable here, and is recorded as a hypothesis.

**Calibration drift was promoted to a metric policy.** Found clean on 1 of 4 directions: int8 moved
macro-F1 by +0.1998 while ROC-AUC stayed flat.
→ **Plan v2.5: a flat ROC-AUC with a moving fixed-threshold F1 must be labelled a *calibration*
effect, never a capacity loss.** This single rule is what made Phase 3's headline correct.

---

## 5. Phase 2 — building the compressed zoo *(4 Nov)*

**Goal:** compress every base model by every technique appropriate to it.

### The decisions

**Full scope retained, by explicit instruction.** PTQ *and* QAT *and* pruning at 20/40/60/80%, all
three families, config-driven. No cuts.

**`ccp_alpha` chosen for DecisionTree compression**, which the plan had never specified. It lands
within 0.4% of every target node reduction.

**`prune_then_int8` added mid-sweep on measured evidence** — because pruning alone produced a
byte-identical file, so the combination had to be tested separately.

**Six acceptance criteria, all passing.** Criterion 3 is the important one: the sweep's float-I/O PTQ
variants must reproduce the MDE pilot to 4 decimals — a regression check against a known-good
reference rather than an inspection.

### The results — three compression assumptions were wrong

- **Pruning yields ZERO on-disk size reduction at any level, with or without int8.** 80% sparsity
  gives a file of *identical size* to its parent. Sparse weights are stored densely; a zeroed weight
  still occupies its byte. *(Wording note: an earlier draft said "byte-identical", which wrongly
  implied the model was unchanged — the hashes differ. Corrected.)*
- **The documented int8 saving was wrong.** 34.1 KB had been computed as `params × bytes`, ignoring
  ~4.7 KB of flatbuffer overhead present in both files. **Measured: 27.45 KB (57%).**
- **QAT produces the smallest artifact** — 15.93 KB, 67% below fp32, smaller than PTQ's 20.51 KB.
- **DecisionTree `ccp_alpha` is the only family where compression shrinks anything** — 19.1 KB →
  4.9 KB.
- **On LogisticRegression, int8 makes the file BIGGER** — 1,529 → 1,677 B (+9.7%), consistent across
  all 9 source/seed pairs. The quantization metadata exceeds the weight saving on a 7-parameter
  model.

**The optional MLP(32,16) arm was run**, turning the over-parameterisation *argument* into a
*measurement*: int8 saves **591 B (11%)** on the small model against **57%** on the large one.
→ **There is no scale at which this task's best architecture also compresses usefully.**

**Final zoo: 783 variants, 723 accuracy-relevant.**

---

## 6. Phase 3 — the core result *(4 Nov)*

**Goal:** push every compressed variant back through the *unchanged* Phase 1 harness and measure the
2×2 — compressed/uncompressed × seen/unseen.

### The decisions

**`harness.py` used byte-identical.** The only adaptation is an `lru_cache` wrapped around
`load_pool` *inside the driver*, so 250k-row parquets are not re-read ~900 times. Same discipline in
every later phase.

**A real problem found in the harness, and handled rather than patched.**
`harness.evaluate(..., same_network=True)` uses the *calibration split* as the same-network test
set — the same rows the threshold was fitted on.
→ **The source-calibrated-threshold metric is therefore recorded cross-network only.** Nothing
earlier was invalidated, because Phase 1 and Gate 2 both used the fixed 0.5 threshold.

**Per-cell noise floors, not the pilot's.** The Phase 1 MDE was measured for one family and one
technique and does **not** transfer. Each cell is judged against its own observed spread.

**`ptq_int8_io` excluded from accuracy evaluation** — it is a Phase 4 deployment artifact, and
feeding it float32 features is meaningless. *(Later verified harmless: §7.)*

### The result — and the trap in it

**The gate passed exactly.** fp32 TFLite reproduced Phase 1's fp32 Keras at **diff `+0.000000`**, and
paired `d_gap` reproduced the MDE pilot's **−0.2295** at `+0.000000`.

**70 of 116 cells are NULL** — below their own noise floor. Reported as results.

**Of the 46 detectable cells, 41 "narrowed the gap"** — which reads as *compression improves
generalization*. **That reading is false**, and decomposing it is the real finding:

| Why the gap narrowed | cells | what it means |
|---|---|---|
| **same-network DEGRADED**, cross held | **21** | the model got worse where it was supposed to be good; `gap = same − cross` narrows either way |
| cross improved, same held | 18 | *candidate* real gain — but see below |
| both degraded, same more | 2 | worse everywhere |

And of those 18, ROC-AUC splits them: **6 calibration artifacts, 6 genuine ranking gains, 6 where
ROC *worsened* while F1 rose.**

→ **So 6 of 46, not 41, show a real cross-network improvement.** Reporting fixed-threshold macro-F1
alone would have produced a false headline. This is Rule 6 and the calibration-labelling rule
earning their place.

**A bug in my own analysis, caught before publication.** The first stability computation pooled seed
scores *across* directions, so "seed sd" absorbed between-direction variance. It reported fp32
same-network sd as 0.0924 against Phase 0's 0.0082 — an **~11× overstatement**. Fixed to compute
within-direction then average. **The wrong numbers never left the script.**

**Then a correction to the headline itself.** A pre-Phase-4 audit found the noise floor was being
treated as exact when it is an *estimate*: by chi-square, the true sd can be **6.28× the estimate at
n=3**. Substituting the 95% upper bound:

| | primary floor | conservative floor |
|---|---|---|
| detectable cells | 46 | **27** |
| widened the gap | 5 | **4** |
| genuine ranking gains | 6 | 5 |

→ **The cell with the LARGEST effect was the only one that failed.** `d_gap +0.0608` on
MLP(128,64,32) clears its primary floor by 1.06× and fails the conservative floor outright. The
DecisionTree cells, whose tiny floors had prompted the audit, clear theirs by 3.5–11×.

→ **Corrected claim: confirmed in 4 cells, all DecisionTree `ccp_alpha`. No surviving MLP
evidence.** Effect size and statistical security ran in opposite directions, so `d_gap` must never
be ranked by magnitude.

---

## 7. Phase 4 — the Pi *(4–5 Nov)*

**Goal:** measure what compression actually *buys* on the target hardware.

### The decisions

**Phase 4 ran out of order**, on 26 Sep, while the PC was in repair. That was the right call — it
de-risked the toolchain, which was the failure most likely to surface late.

**Accuracy is never measured on the Pi.** It gives identical answers to the PC, so measuring it there
would just repeat Phase 3 slowly. The Pi measures only what depends on hardware.

**Acceptance checks 5 and 6 were run and both FAILED** — purely thermally. The ARM clock fell
**1.4 → 1.2 GHz (−14.3%)** across a ten-minute all-core load. A benchmark in that state would show
later variants ~14% slower for thermal reasons alone — *an artifact the same size as the effect
Phase 4 exists to measure.*

**Heatsinks were fitted and gave no measurable benefit.** Onset moved 30 s → 45 s; plateau got
*worse*.

**Then the test itself was questioned — and that was the unblock.** The checklist burns **four
cores**; Phase 4's real workload is **single-threaded** inference. Measured with the real artifact,
1 core, 6 min: **51.5 °C plateau, full 1,400 MHz, zero live throttle.**
→ **No fan or heatsink required.** Multi-threaded benchmarking declared out of scope, because its
throttling would masquerade as a compression effect.

**The acceptance criteria were amended (§6a) — and the amendment is a sharpening.** The old all-core
FAILs stay on the record as the evidence that multi-threading is out of scope. The new criteria test
the configuration that actually produces every number, and **add a condition the old ones lacked: an
ARM-clock assertion**, which is the quantity that actually corrupts a timing measurement.

**⚠️ A bug in my own acceptance test, which would have corrupted the whole benchmark.** It asserted
the clock *exactly equalled* 1,400,000,000 Hz. Real readings scatter **±2 kHz and sometimes read
ABOVE nominal** — a clock above nominal cannot be throttling; that is `vcgencmd` quantisation.
→ Replaced with ≥99% of nominal. **`pi_benchmark.py` used the identical check, so it would have
spuriously discarded ~15% of all 216 runs** with no thermal event. Caught because a 2 kHz "throttle"
on a 1.4 GHz clock is not physically meaningful.

**A two-pass design, by explicit choice.** Pass 1 (MLP/TFLite) was measured on the as-built minimal
environment *before* scikit-learn was installed for pass 2, so the MLP numbers can never be
contaminated by that change.

**A version mismatch caught before it contaminated anything.** `pip install scikit-learn` pulled
**1.9.1** against the locked **1.9.0**. Given Phase 1 had already logged RandomForest failing across
an sklearn version, the Pi was pinned to 1.9.0 — and then predictions were verified *directly*:
**DecisionTree bit-identical in 90 of 90 cases; zero threshold flips in 126 cases.**

**An `int8_io` attribution gap found and closed.** Phase 3 excluded `ptq_int8_io` and attributed its
accuracy to the float-I/O sibling, while Phase 4 *benchmarks* the int8-I/O artifact. Tested directly:
**ΔF1 and ΔROC both 0.000000** on three directions. The attribution is valid.

### The results — three predictions refuted

**Phase 2's pruning prediction CONFIRMED on hardware, 8 of 8 cells** — identical size, latency within
**0.12–0.43%**. With Phase 3's 32 lost Rule 6 passes: **pruning buys nothing and costs accuracy. A
strict loss.**

**REFUTED — int8 *does* help latency, but only on the big model.** 0.835× per-flow and 0.726×
invoke-only on MLP(128,64,32); **0.994× — nothing — on MLP(32,16).** The same scale threshold as the
size finding, now in the time domain.

**REFUTED — memory cannot separate the variants at all.** All 24 cells sit in 42,767–43,682 kB, a
2.14% spread. The Python+LiteRT baseline is **~892× the largest model**. And the residual differences
are **not model-attributable** — verified, not assumed: `32,16 ptq_int8` is 0.6 kB *smaller* on disk
yet shows 594 kB *more* peak RSS, a sign a real size effect cannot have. An activation-arena
explanation was tested and **failed**, so it is not claimed.

**REFUTED — the int8 artifact built for the Pi is the WORST per-flow choice, and not because of
int8.** `ptq_int8_io` measured 4.9×/7.1× slower per flow, yet its `invoke()` is *faster* and its
batched throughput the *best*. Isolated: client-side conversion costs **4.0× the inference**, while
the float-I/O graph does the same job internally for **0.68 µs** — doing it in Python costs **156×
more**.
→ **Ship float-I/O int8 for per-flow; int8-I/O only when batched.**
→ Sub-finding: **numpy is 3.4× slower than plain Python arithmetic** at 6 features, because its
~20 µs per-call overhead dominates.

**Pass 2 — and a false finding caught by running the experiment backwards.** Timing same- vs
cross-network input suggested DecisionTree cross was **−1.54 µs against a 1.20 µs MDE** — formally
detectable. But `same` is always measured first, which warms caches. Re-running with
`--reverse-order` **flipped the sign** (+0.57 µs).
→ **Cross-network traffic costs no extra TIME** (≤0.169% of a call). Without the control this would
have entered the record as a real latency penalty.

**And the cross-family comparison:** **102× between fastest and slowest, split entirely by runtime.**
Artifact size *inverts* against latency — LogisticRegression is the smallest artifact (1,529 B) and
the slowest thing measured (2,183 µs). **`ccp_alpha` shrinks the tree 3.9× and buys nothing at run
time** (28.7× node range → 1.027× latency range). **And the ranking inverts under batching** —
DecisionTree is 33× slower per flow but **2.6× faster** at batch 1024.

---

## 8. The security axis *(5 Nov)*

**Origin:** the October mid-sem review instructed that a security component be added "in its
entirety." **Not a new phase** — one extra evaluation axis folding into the Phase 5 write-up.

### The decisions

**Four options were researched; three were taken.** Threat model, decision-margin analysis, evasion
sweep. The fourth — Pi artifact/extraction security — is recorded as **out of scope with a reason**:
the `.tflite` and `.joblib` files sit unencrypted, unsigned and world-readable, which is a real
exposure, but orthogonal to the research question.

**The ordering was changed from my recommendation.** I proposed 1→2→3; **Anas proposed 1→3→2 and
that was adopted**, because (a) the margin analysis *calibrates* the evasion budget grid from data
instead of guesswork, (b) it front-loads the deliverable that needs no attack model and is therefore
immune to the "your attack is unrealistic" objection, and (c) it mirrors what the Phase 1 MDE pilot
did for Phase 3.

**The threat model is fixed by the feature schema, and that is a gift.** Only **3 of the 6 features
are attacker-controllable, and only upward** — `duration`, `src_bytes`, `src_pkts`. The others are
the victim's responses or the attack's own transport.
→ **The project's central limitation became its methodological asset**: the manipulation space is
small enough to enumerate exhaustively and defend, which is exactly what the realism literature
demands and what most feature-space attack papers cannot offer.

**Adversary: black-box, no feedback.** The deployment scores flows offline, so there is no oracle to
query. This is the *weakest* adversary, chosen deliberately so any effect found is a lower bound.

**⚠️ The budget parameterisation was amended before any measurement.** A purely *relative* budget
cannot move a feature that is **zero**, and zeros dominate the targets — `src_bytes` is 0 in
**99.5%** of IoT-23 attack flows, `duration` in 75.8% of NF-ToN-IoT.
→ Without the fix, `frac_unreachable` would have been inflated by **a parameterisation limit
reported as model robustness**. Amended to a hybrid budget with an additive floor in natural
attacker units (1 s, 100 B, 1 packet), **deliberately not derived from any pool**, because the threat
model denies the adversary distributional knowledge.

**The paired metric had to be extended.** §5.3 paired on the *median* margin, which is undefined
exactly where the effect is largest (an fp32 model 99.6% unreachable has no median). It found only
**7 of 446** established cells. `d_unreach`, pairing on *reachability* instead, found **42 of 528**.

**⚠️ Criterion 2 was amended twice, and the second amendment is itself a finding.** The original
equality assumed monotonic flipping — **39.9% of curves are non-monotonic**, because the cone is
upward-only while decision regions are bounded, so pushing a flow far enough carries it back *into*
the attack region. The replacement inequality failed too, structurally: **the two budget grids are
disjoint** and the margin search bisects only inside an already-flipping bracket.
→ **Under non-monotonic flipping a finite grid measures a LOWER BOUND, and two grids give
INCOMPARABLE lower bounds.** Reported as a grid-sensitivity diagnostic. **Any single-grid evasion
rate on a non-monotonic model is a grid-dependent lower bound** — two reasonable grids disagreed by
up to **0.60** on the same cell. This generalises beyond the project and belongs in the methodology
section.

**The headline metric changed as a consequence.** Because each attacker pads their *own* flow, the
attacker-optimal figure is the **per-flow union** across the grid, not the max of per-budget rates.
Measured understatement of the naive version: **1.53×** on one cross-network cell, and **14×**
against the rate at the largest budget alone.

### The results

**Both measurements passed 6/6 acceptance criteria.** 354 variants each; 5,192 and 19,234 records.

**`ccp_alpha` destroys DecisionTree evasion-robustness.** Unreachable falls **99.6% → 0.0%**
(margin, 66× its floor); evasion rises **0.4% → 100.0%** (sweep, ~2000× its floor). An essentially
un-evadable tree becomes totally evadable.
→ **Mechanism, found by inspecting the artifact:** that 67-node tree has 33 split nodes, and **24 of
them test the three features an attacker controls.** `ccp_alpha` deletes nodes; delete enough of
those 24 and almost nothing separates an attack from a "benign" verdict.

**But compression does not uniformly weaken robustness.** 3 of 12 established cells go the *other*
way — `ccp` 0.8 on NF-BoT-IoT cross-network drops evasion 75.9% → 15.6%. Compression *reshapes* the
boundary; which direction that helps is direction-dependent. Reporting only the weakenings would be
selective.

**⚠️ And the cross-network pattern REVERSES.** `d_evade_gap`: 4 of 36 established, **all negative**.
`d_unreach_gap`: 3 of 36, **all positive**. Opposite sign conventions, same conclusion —
**7 of 7 established gap cells say compression weakened the model more on its OWN network.**
→ **So "compression hurts cross-network performance" is too crude.** Compression hurts
*discrimination on natural traffic* cross-network (Phase 3) and *adversarial robustness*
same-network (here). **Two different failure modes.**

**A pre-registered prediction was wrong on sign.** §7 predicted `d_evade_gap` positive; it is
negative. The substance was right, but I carried the margin convention across to a metric with the
opposite one — **the exact trap §4.3 of my own spec warns about.** Logged as wrong-on-sign,
right-on-substance.

**Adaptivity matters far more than predicted.** The 16-query stronger attacker (which *exceeds* the
threat model and is labelled as such everywhere) gains **+0.391 mean, +0.743 max** — roughly doubling
evasion. The no-feedback headline is therefore a genuinely conservative floor.

**The family you would deploy is the least robust.** fp32 evasion: LogisticRegression 28.4%,
DecisionTree 47.8%, **MLP 69.5%** — a 40-point spread *before* any compression, wider than anything
compression then does. And Phase 4 measured that MLP as 33× faster and the only family that
compresses usefully.

---

## 9. The register of mistakes — and why it is an asset

Roughly ten substantive errors were made, caught and logged. **They are listed here deliberately:
Phase 0's logged-error list is going into the paper's limitations section, and it is what makes the
surviving numbers credible.**

| # | Mistake | How it was caught | Cost if missed |
|---|---|---|---|
| 1 | Gate 1 run on the wrong Bot-IoT subset | Real subset recovered | The whole feasibility verdict was reversed |
| 2 | Rule 2 violation in my own data freeze | Internal contract audit | Datasets rebuilt; population 5 → 6 |
| 3 | Failure taxonomy miscounted and mechanism 3 mislabelled | Re-diagnosis on v2.0 | 12/22/7 → 12/18/11 |
| 4 | **ERROR #8** — a changelog entry written for work never performed | Self-audit | The changelog's credibility as evidence |
| 5 | **Error #1** — hand-typed Gate 2 table, wrong architecture in 5 of 7 rows | Regenerating it from JSON | A wrong headline table |
| 6 | **Error #2** — "fragile" vs model-class failure | Re-reading the ROC values | Mischaracterised a finding |
| 7 | "Pairing hurts" overclaim | Sampling-error check on an sd from n=10 | A claim the data cannot support |
| 8 | Stability pooled across directions | 0.0924 vs Phase 0's 0.0082 was implausible | ~11× overstatement; never published |
| 9 | Noise floor treated as exact | Chi-square check on sd from n=3 | **Overturned the Phase 3 headline** — 5 cells → 4, and the largest effect was the one that failed |
| 10 | Clock asserted to equal nominal exactly | A reading *above* nominal cannot be throttling | **~15% of 216 Pi runs spuriously discarded** |
| 11 | Pass-2 measurement-order artifact | Re-running with the order reversed | A false cross-network latency penalty |
| 12 | Hand-typed figure in a changelog (591 B vs 600 B) | Automated figure-vs-JSON check | Same class as Error #1, twice |
| 13 | **§11 of THIS document claimed DecisionTree was deterministic.** It is not — and the claim contradicted the project's own headline, since DT's seed variance is what makes the 4 surviving cells establishable | A figure script asserted its own caption and the assertion failed | A limitations section that **argued the headline finding was impossible** |

**#13 is a new class: a SUMMARISATION error.** The first twelve were mistakes in measuring or
analysing. #13 was a correct measurement **degraded while being summarised** —
`Phase 3/07_CHANGELOG.md` and `EXPERIMENTAL_DESIGN.md` both state it correctly; only this
document's §11 and the limitations section drafted from it were wrong. **The lesson is that a
summary is a place errors are introduced, not just propagated**, and that the phase changelogs
outrank any later summary of them — including this file.

**Pattern worth naming:** of the first twelve, **five were caught by a check that existed because of
an earlier mistake.** The generated-figures rule caught #12. The conservative floor existed because of
#7's sampling-error lesson and then caught #9. Reversing the measurement order caught #11 because
#10 had taught suspicion of one's own instruments.

---

## 10. The standing disciplines

Decisions about *how* to work, each adopted after something went wrong.

1. **Pre-register the spec before measuring.** Amendments are allowed, must be made before results
   are accepted, and must preserve the original text as superseded. Three specs were amended this
   way; none was quietly edited.
2. **Every figure is generated from a `results_*.json`, never typed.** Adopted after Error #1,
   re-learned after #12.
3. **Changelogs are append-only, newest at the top, never rewritten.** A wrong number gets a new
   entry saying so.
4. **Rule 6 — macro-F1, trivial baseline and ROC-AUC together, always.** Raw accuracy may never be a
   headline.
5. **Flat ROC-AUC with moving fixed-threshold F1 is a *calibration* effect, never capacity.**
6. **Two noise floors, primary and conservative.** A result clearing only the point-estimate floor is
   *suggestive*, not established.
7. **Nulls are results.** 70 of 116 Phase 3 cells are NULL and are reported as such.
8. **Shared code is never modified.** `harness.py` is byte-identical from Phase 1 through the
   security work; adaptations live in the driver that needs them.
9. **Nothing is written into `frozen/`.** Verified by hash in every acceptance script.
10. **Log mistakes with the same detail as successes.**

---

## 11. Where the project stands, and what is left

**Complete:** Phases 0, 1, 2, 3; Phase 4 except power; **the security axis entire (steps 0–4)**;
and Phase 5's trade-off table, decision rule, paper skeleton and limitations section — all verified
against source JSON (`Phase 5/scripts/results_tradeoff.md`, `01_PAPER_SKELETON.md`,
`02_LIMITATIONS.md`, `verify_phase5_docs.py` **38/38**).

**Remaining — 3 tasks:**

| Phase | Task | State |
|---|---|---|
| **5** | **Write the paper's prose** | Structured, not written. `01_PAPER_SKELETON.md` gives all 9 sections with their evidence files; §8 lists the claims the data cannot support |
| **5** | Finalise the Streamlit dashboard; rehearse the demo on the Pi twice | Not started. Absorbs the Phase 4 dashboard leftover |
| 4 | Power measurement | **CLOSED 10 Nov — scoped out by decision.** Acceptance passed without it; nothing downstream depends on it; stated as a limitation with its direction of bias. See Phase 4's changelog |

**On the paper: the structure and the receipts exist, the prose does not.** That split is
deliberate — the writing is the author's, and `verify_phase5_docs.py` is what keeps the numbers in
it honest once written.

**Four limitations that cannot be fixed within this project**, and should be stated rather than
apologised for:

1. **LogisticRegression is deterministic** across the only seed that is varied — a convex optimiser
   returns the identical coefficient vector at every seed — so no training-variance estimate exists
   for it. It therefore contributes **0 of 46** detectable Phase 3 cells, not because nothing
   happened but because nothing could be established; all 8 of its cells are
   `noise_floor_interpretable: false`. *A test-set bootstrap was considered and rejected: at
   ~250,000 rows it yields intervals ~100× narrower than the seed-based floor, which would render
   almost every cell significant without supplying the missing training variance.*
   **Corrected 6 Nov 2026 — see mistake #13 in §9.** An earlier version of this line said
   DecisionTree was deterministic too. **It is not:** sklearn permutes features at each split, 13 of
   20 DT cells carry an interpretable floor, and that variance is what licenses the four surviving
   cells. `Phase 3/07_CHANGELOG.md` had this right from the start.
2. **Only 4 directions from 3 sources** survived Gate 2 out of 50 screened. `Bot-IoT` feeds two
   directions, so there are 4 unseen-network measurements but only 3 seen-network ones — which is why
   every comparison is paired against its own fp32 parent rather than averaged across directions.
3. **The raw datasets were deleted on 7 Nov 2026** (88.64 GB) once every phase was complete. `frozen/` (22.2 MB) is retained and hash-verified, so every published result still regenerates — but the preprocessing step itself can no longer be re-derived locally. All 8 datasets are public and re-downloadable. Records: `Phase 0/FROZEN_HASHES_PRE_PURGE.json` and `Phase 0/PURGED_DATASETS_INVENTORY.json`.
4. **Only 6 features align** across three flow extractors. This caps every model and is immovable
   without different data.
5. **The null results are format- and runtime-specific.** Pruning's uselessness is a property of
   dense storage; the 892× memory ratio is a property of the Python stack. Both are fixable with
   different software — and both were deliberately *not* pursued, because scikit-learn models cannot
   run in a C++ runtime, which would have broken the cross-family comparability Phase 4 depends on.

**The tension Phase 5 must reconcile — and it is the paper's real subject:**

- **Phase 3:** the compression penalty survives only on DecisionTree, only on natural traffic
- **Phase 4:** the runtime matters 102× more than the model, and the per-flow ranking *inverts* under
  batching
- **Security:** compression destroys evasion-robustness — but **more on the model's own network**, the
  opposite of the project's thesis

**A decision rule built on the assumption that these agree would be wrong. Built on the tension, it
is a more defensible contribution than a single clean claim would have been.**

---

## 12. Where to read more

| Need | File |
|---|---|
| The design, the 2×2, the 2×2×2, and all findings | `EXPERIMENTAL_DESIGN.md` |
| **What a model actually contains, in plain terms** | `EXPERIMENTAL_DESIGN.md` §1.1 |
| The binding preprocessing rules | `Phase 0/06_PREPROCESSING_CONTRACT.md` |
| Everything Phase 0 established, with a glossary | `PHASE0_TEAM_REFERENCE.md` |
| The plan of record, calendar, risk register | `implementation_plan.md` |
| The adversary, and what each phase does *not* guarantee | `Security/01_THREAT_MODEL.md` |
| Where the security axis stands / what not to re-litigate | `Security/CONTINUE_HERE.md` |
| The Pi as actually built | `Phase 4/01_PI_AS_BUILT.md` |
| Primary record for any phase | `Phase N/07_CHANGELOG.md` — append-only |
