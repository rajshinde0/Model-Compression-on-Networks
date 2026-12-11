# Phase 5 — Limitations

**Drafted 5 Nov 2026** from `00_PROJECT_RECORD.md` §9 and §11, `Security/01_THREAT_MODEL.md` §4.2,
and the four phase changelogs. Intended to drop into the paper close to verbatim.

**The organising principle: every limitation states its direction of bias.** "This study has
limitations" is worth nothing to a reviewer. "This limitation makes the headline effect *harder* to
detect, so the reported effect is a floor" is worth a great deal — it tells them which way to adjust
their scepticism. Where the direction is genuinely unknown, that is said instead of guessed.

**Nine limitations in five groups**, then the error register, then what the limitations do *not*
undermine.

---

## L1 — Scope: what the study can speak to

### L1.1 Only six features align across the datasets

The three flow extractors in use (Zeek, Argus, NetFlow) agree on exactly six fields: `proto`,
`duration`, `src_bytes`, `dst_bytes`, `src_pkts`, `dst_pkts`. Every model in the study — including
the 11,649-parameter MLP — sees only these.

**Why not fixed:** immovable without different data. Any larger feature set would be
extractor-specific and so could not be transferred across networks at all, which is the study's
entire subject.

**Direction of bias: unknown, and arguably favourable.** A richer feature set would raise absolute
accuracy on every cell, but it is not established whether it would widen or narrow the
*cross-network gap* — more features means more opportunity for environment-specific artifacts to be
learned, which could enlarge the gap rather than shrink it. **State this as undetermined.**

**One place it is unambiguously an asset.** The security axis needs a defensible manipulation space,
and six features where only three are attacker-controllable is small enough to enumerate
exhaustively. A 40-feature model would have required the manipulation space to be *assumed* rather
than *derived*, which is the exact weakness `Security/01_THREAT_MODEL.md` §2 cites the realism
literature for. **The project's central scope limitation is the security axis's greatest strength.**

### L1.2 Four directions from three sources, out of fifty screened

Gate 2 reduced 50 screened directions to **4**. Those four come from only **3** source datasets —
`Bot-IoT` feeds two of them.

**Consequence for the statistics:** there are 4 unseen-network measurements but only **3**
seen-network ones, because `Bot-IoT`'s own-network figure is the same trained model on the same
held-out split in two directions.

**Why not fixed:** 46 of the 50 directions failed on measurement, not on effort — zero two-way
transfer exists in the screened population, and the failures reduce to three diagnosed mechanisms
(12 no-benign-class, 18 concept shift, 11 other). Adding directions means adding datasets, which is
a different study.

**How it is handled rather than ignored:** every comparison is paired against the variant's own fp32
parent at the same seed. Pairing inside a direction cancels the shared-source structure out;
averaging across directions and then comparing would double-weight `Bot-IoT` on the seen side, and
part of the resulting "effect" would be that weighting.

**Direction of bias: narrows generality, does not inflate the effect.** Four directions cannot
support a claim about IoT intrusion detection in general. They can support a claim about these four,
which is what is made.

### L1.3 One direction only, never two-way

No pair in the screened population transfers in both directions, so every result is
*source → target* and none is reciprocal.

**Direction of bias: limits interpretation, not validity.** An asymmetric result cannot distinguish
"compression damages transfer" from "compression damages transfer *into harder targets*." The Panel
1 / Panel 2 split is the partial control for this: `NF-ToN-IoT → NF-CIC2018` has an 88%-benign
target, unlike the other three, and is reported separately so a class-balance-driven result cannot
inflate the headline.

---

## L2 — Statistics: what could not be established

### L2.1 LogisticRegression is deterministic, so it has no training-variance estimate at all

The seed design varies the **model seed** (0–9, three of them for the sklearn families).
LogisticRegression is a convex optimiser on fixed data: it returns the **identical** coefficient
vector at every seed. So `sd(d_gap)` is exactly 0, no noise floor exists, and the `mde_cell > 0`
guard nulls the whole family.

**The consequence must be stated plainly: LogisticRegression contributes 0 of 46 detectable Phase 3
cells — not because nothing happened to it, but because nothing *could be established*.** All 8 of
its cells are marked `noise_floor_interpretable: false`. That is a statement about the design, not
about the model. **"LogisticRegression is unaffected by compression" is a claim this study cannot
make.** Its int8 weight-quantization effects are real but tiny (|`d_gap`| ≤ 0.0032).

**⚠️ DecisionTree is NOT in the same position, and conflating the two would undercut the headline.**
scikit-learn permutes the features at each split, so ties among equally-good splits break
differently per seed: 10 model seeds give 10 distinct trees on identical data. **13 of 20 DT cells
therefore carry an interpretable floor** (`sd(d_gap)` 0.0001–0.027), and **that variance is precisely
what licenses the four surviving cells.** A study in which DecisionTree had no variance estimate
could not have established its own headline finding.

What *is* true of DecisionTree is weaker and is covered in L2.3: with n=3, chi-square inflation of
6.28× makes its floors fragile — which is what the conservative check exists to expose, and it is
why one DT cell with `sd(d_gap)` = 0.027 carries a floor of 0.27, swamping any plausible effect.

**An option considered and rejected, which belongs in the paper.** A test-set bootstrap would
manufacture confidence intervals for LogisticRegression. It was rejected because at ~250,000 rows it
yields intervals roughly **100× narrower** than the seed-based floor, which would render almost
every cell "significant" while supplying none of the missing *training* variance — it measures
test-set sampling error, a different and much smaller quantity. **Adopting it after seeing that the
seed-based floor nulls most cells would also be post-hoc motivated.** Rejecting it is the more
defensible choice and is recorded as such.

**Direction of bias: makes effects harder to establish.** Every reported effect is a floor on what
exists — and for LogisticRegression specifically, the study is silent rather than negative.

### L2.2 Two noise floors, and the conservative one overturned the headline

Phase 3 reports a primary floor (point-estimate sd) and a **conservative** floor using the 95% upper
bound on sd via the chi-square distribution: at n=3 the true sd can be **6.28×** its point estimate,
at n=10 **1.83×**.

Substituting the conservative floor took detectable cells **46 → 27** and widened cells **5 → 4**.

**⚠️ And the cell with the largest effect is the one that failed.** `d_gap +0.0608` on
MLP(128,64,32) `prune_then_int8` 0.2 clears its primary floor by 1.06× and fails the
conservative floor outright. **Effect
size and statistical security ran in opposite directions.** The paper must state that `d_gap` is
never to be ranked by magnitude — this is the study's most transferable methodological point, and it
cost the headline a cell to learn.

**Direction of bias: conservative by construction.** A result clearing only the primary floor is
reported as *suggestive*, never *established*.

### L2.3 Three seeds for the sklearn families, ten for the MLPs

Unequal n means unequal floors, and the 6.28× chi-square inflation at n=3 falls hardest on exactly
the family carrying the only surviving accuracy finding.

**Direction of bias: the DecisionTree result is held to a stricter standard than the MLP results, and
survives anyway.** Worth saying in those words.

---

## L3 — Measurement: what is specific to this setup

### L3.1 The null results are format- and runtime-specific

Two headline negatives are properties of the software, not of compression:

- **Pruning yields zero size reduction** because the `.tflite` flatbuffer stores dense tensors. A
  sparse format would likely recover much of it — though at 11,649 weights, index overhead may
  approach break-even.
- **The framework is ~892× the model** in peak RSS, so memory cannot separate variants. That is a
  property of the Python + LiteRT stack; a C++ or TFLite-Micro runtime would land around 1–2 MB
  rather than ~42 MB.

**Why not fixed, and this is a deliberate choice rather than an omission:** scikit-learn models
cannot run in a C++ or micro runtime. Switching runtimes to make memory discriminating would have
**broken the cross-family comparability that Phase 4's central findings depend on** — the 102×
runtime result and the batching inversion both require all three families measured under one stack.
**The comparability was judged worth more than the sharper memory number.**

**Direction of bias: scope the claims, do not weaken them.** "Pruning is useless *for dense storage
and dense kernels*" is true and defensible. Unqualified, it is not.

### L3.2 One device, one thermal regime

All hardware results come from a single Raspberry Pi 3 B+ under a `taskset`-pinned single-core
protocol with per-run throttle logging.

**Why this device:** a faster board makes kilobyte-scale differences vanish into timing noise, and
1 GB keeps memory a genuine constraint. **Presented as a design choice.**

**Direction of bias: specific, and the two findings that matter are robust to it.** The 102× runtime
spread and the batching inversion are both large enough that no plausible device would reverse them.
The absolute microsecond figures are device-specific and should never be quoted as general.

**A residual confound, stated rather than hidden:** the leftover memory differences are **not
model-attributable** — `32,16 ptq_int8` is 0.6 kB smaller on disk yet shows **594 kB more** peak RSS.
Only the baseline-dominance conclusion is claimed from the memory data.

### L3.3 Power was never measured

Phase 4's fourth cost axis is absent. It needs an inline USB power meter that was not available.

**Direction of bias: one axis of the trade-off table is simply blank.** It cannot be inferred from
latency, because a model that finishes sooner may draw more while running. **Do not estimate it from
runtime — say it is unmeasured.** Energy per inference is the metric a battery-powered deployment
would actually care about, so this is a real gap and not a cosmetic one.

---

## L4 — The threat model: what the adversarial results do and do not show

### L4.1 Record-space, not problem-space

Perturbations are applied to **feature vectors** under the feasible cone (`duration`, `src_bytes`,
`src_pkts`, upward only, with packets-carry-bytes and integrality enforced). No packets were
transmitted.

**Why not fixed:** generating real traffic that realises a target feature vector is a separate
research problem, and the frozen datasets cannot be regenerated.

**Direction of bias: optimistic for the attacker, therefore conservative for the defender's reported
robustness.** A real attacker must also keep the attack *functional*, which the cone does not check.
So reported evasion rates are **upper bounds on attacker success** and reported robustness is a
lower bound. **This is the favourable direction for a defensive claim** — say so.

### L4.2 Every evasion rate is a grid-dependent lower bound

Evasion is **non-monotonic in the budget** for **39.9%** of curves: pushing a flow further can carry
it back *into* the attack region. Consequences:

- the attacker-optimal metric is the **per-flow union** across budgets, not the max of per-budget
  rates — which understates by **1.53×**, and by **14×** against the largest budget alone
- two reasonable grids disagreed by up to **0.60** on the same cell

**A published evasion number without its grid is not reproducible.** That generalises well beyond
this project and should be stated as a contribution, not buried as a caveat.

**Why not fixed with a denser grid:** the margin analysis already *is* the dense measurement — ε*
by bisection, 12 expansion points and 10 bisection rounds per flow — and the two measurements
bracket the truth from both sides. **Re-deriving the grid after seeing evasion results would also
brush the pre-registration**, which the grid was frozen at `[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`
specifically to prevent.

### L4.3 The headline figures assume a non-adaptive attacker

The threat model is black-box with no feedback: the deployment scores offline, so no query channel
exists. A 16-query adaptive attacker was measured **as a labelled excursion beyond the threat model**
and gains **+0.391 mean, +0.743 max**.

**Direction of bias: the main results understate a feedback-capable adversary by a large margin, and
the magnitude is measured rather than speculated.** Report the excursion; do not fold it into the
headline.

### L4.4 Artifact security was scoped out

The `.tflite` and `.joblib` files on the Pi are unencrypted, unsigned and world-readable. Model
extraction and model substitution are both trivial and both out of scope.

**Direction of bias: the robustness results assume an attacker who cannot simply read the model.**
Stated in `Security/01_THREAT_MODEL.md` §6 and left as future work.

---

## L5 — Reproducibility: one family could not be reproduced

**RandomForest results from Phase 0 are not reproducible** on this machine's scikit-learn 1.9.0.
DecisionTree and the neural models reproduce; RandomForest does not.

**Consequences, both already absorbed into the design:**
- `NF-BoT-IoT → NF-CIC2018` was dropped from the population because its Gate 1 pass had been
  **RF-carried**
- no RandomForest figure appears in any Phase 1–5 result

**Direction of bias: a family is missing from the study, and the Phase 0 figures that mention it are
flagged rather than relied on.** No downstream claim depends on them.

---

## L6 — The register of mistakes

**This section is deliberate, and it is an argument rather than a confession.** Twelve substantive
errors were made, caught and logged. The list is what makes the surviving numbers credible: a study
reporting only successes gives a reviewer no evidence that its checks have teeth.

| # | Mistake | How it was caught | Cost if missed |
|---|---|---|---|
| 1 | Gate 1 run on the wrong Bot-IoT subset | Real subset recovered | The feasibility verdict was reversed |
| 2 | Rule 2 violation in the data freeze | Internal contract audit | Datasets rebuilt; population 5 → 6 |
| 3 | Failure taxonomy miscounted, mechanism 3 mislabelled | Re-diagnosis on v2.0 | 12/22/7 → 12/18/11 |
| 4 | A changelog entry written for work never performed | Self-audit | The changelog's credibility as evidence |
| 5 | Hand-typed Gate 2 table — wrong architecture in 5 of 7 rows | Regenerating it from JSON | A wrong headline table |
| 6 | "Fragile" vs model-class failure | Re-reading the ROC values | A mischaracterised finding |
| 7 | "Pairing hurts" overclaim | Sampling-error check on an sd from n=10 | A claim the data cannot support |
| 8 | Stability pooled across directions | 0.0924 vs Phase 0's 0.0082 was implausible | ~11× overstatement; never published |
| 9 | **Noise floor treated as exact** | Chi-square check on sd from n=3 | **Overturned the Phase 3 headline** — 5 cells → 4, and the largest effect was the one that failed |
| 10 | Clock asserted to equal nominal exactly | A reading *above* nominal cannot be throttling | **~15% of 216 Pi runs spuriously discarded** |
| 11 | Pass-2 measurement-order artifact | Re-running with the order reversed | A false cross-network latency penalty |
| 12 | Hand-typed figure in a changelog (591 B vs 600 B) | Automated figure-vs-JSON check | Same class as #5, twice |

**The pattern is the point. Five of the twelve were caught by a check that existed because of an
earlier mistake:**

- the generated-figures rule, adopted after #5, caught #12
- the conservative noise floor existed because of #7's sampling-error lesson, and then caught #9 —
  **which overturned the project's own headline**
- reversing the measurement order caught #11 because #10 had taught suspicion of one's own
  instruments

**A methodology that catches its own errors at an increasing rate is evidence of a working process,
not of carelessness.** Note also that **#9 and #11 both cost the project a finding it wanted** — the
checks were not applied selectively to results that were already unwelcome.

---

## L7 — What these limitations do *not* undermine

A limitations section that concedes everything is as useless as one that concedes nothing. Four
results are robust to every limitation above:

1. **fp32 TFLite reproduced Phase 1 Keras at `+0.000000`.** The measurement chain is exact. Nothing
   downstream can be blamed on conversion error.
2. **Pruning yields zero size reduction** — confirmed independently on disk (Phase 2) and on hardware
   (Phase 4, 8/8 cells, latency within 0.12–0.43%). Format-scoped, but within that scope it is not in
   doubt.
3. **70 of 116 Phase 3 cells are NULL**, and nulls are reported as results. No limitation makes a
   null into an effect.
4. **`ccp_alpha` destroys DecisionTree evasion-robustness** — 0.4% → 100.0% evadable, roughly 2000×
   its conservative floor, with a mechanism verified by inspecting the artifact (33 split nodes, 24
   testing attacker-controlled features). An effect three orders of magnitude above its floor does
   not depend on the floor's exact value.

**And the limitations do not rescue the comfortable story either.** The cross-network pattern genuinely
**reverses** in the adversarial domain — 7 of 7 established gap cells, across two independent
measurements, say the model's **own** network was hurt more. That is not a limitation to be explained
away. It is a finding that constrains what the study is allowed to claim, and the paper reports it as
such.
