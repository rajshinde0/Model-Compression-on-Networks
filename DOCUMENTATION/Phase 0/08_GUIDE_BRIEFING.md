# 08 — Guide Briefing

**For:** project guide meeting, 19 Aug 2026
**Prepared by:** Member A
**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Purpose:** report Phase 0 findings and obtain a scope decision.

> ### ✅ OUTCOME — 23 Aug 2026: the guide selected **Option B**.
> Options A and C are closed. This document is retained as the record of what was presented and the
> evidence behind it. **The binding scope is now `09_OPTION_B_SCOPE.md`** — including two conditions
> that were not resolved in this meeting: revalidating the nine directions with the neural-network
> model family (Gate 2), and the pre-registered two-panel split that controls for the 88%-benign
> target. Read `09` before starting Phase 1.

---

## 1. The headline, in one paragraph

The project plan assumed a symmetric design: train on network A, test on network B, *and* train on B,
test on A — a 2×2 table. **That design is not achievable with public IoT intrusion-detection
datasets.** We tested it exhaustively: 8 datasets, 28 pairings, 50 valid transfer directions, 2 model
families, 3 seeds each, with bootstrap confidence intervals. **Nine directions work. Zero pairs work
in both directions.** The project is still viable — one-way transfer is measured, stable and wide
enough to study compression against — but the table in the plan becomes a row, not a square.

**This is not a negative result to hide. It is publishable in its own right** (§6).

---

## 2. How many datasets we tried, and why each one failed

### 2.1 What we started with

| | Datasets | Notes |
|---|---|---|
| **In the original plan** | **2** | TON_IoT + Bot-IoT |
| **Actually downloaded and tested** | **8** | The 2 above, plus 6 added when the pair failed symmetrically |
| **Considered and rejected without downloading** | **3** | CICIoT2023, CIC-IDS2017/2018 raw, Edge-IIoTset — less schema overlap than IoT-23 already had, and less benign traffic than UNSW-NB15 already had |

### 2.2 The eight datasets we tested

| # | Dataset | Source / extractor | Benign % | Works as SOURCE | Works as TARGET |
|---|---|---|---|---|---|
| 1 | **Bot-IoT** | UNSW Canberra, Argus | 0.013% | ✅ 2 of 6 | ❌ 0 of 6 |
| 2 | **TON_IoT** | UNSW Canberra, Zeek | 13.18% | ⚠️ 1 of 6 | ⚠️ 1 of 6 |
| 3 | **IoT-23** | Stratosphere Lab, Zeek | 11.73% | ⚠️ 1 of 7 | ⚠️ 1 of 7 |
| 4 | **UNSW-NB15** | UNSW Canberra, Argus | 36.09% | ✅ 2 of 6 | ❌ 0 of 6 |
| 5 | **NF-BoT-IoT-v2** | NetFlow re-extraction | 0.36% | ✅ 2 of 6 | ❌ 0 of 6 |
| 6 | **NF-ToN-IoT-v2** | NetFlow re-extraction | 36.03% | ⚠️ 1 of 6 | ⚠️ 2 of 6 |
| 7 | **NF-UNSW-NB15-v2** | NetFlow re-extraction | 96.02% | ❌ 0 of 6 | ❌ 0 of 6 |
| 8 | **NF-CSE-CIC-IDS2018-v2** | NetFlow re-extraction | 88.02% | ❌ 0 of 7 | ✅ 5 of 7 |

*(Datasets 5–8 are NetFlow re-extractions of the same underlying captures by a different research
group. Pairs sharing a capture — e.g. Bot-IoT ↔ NF-BoT-IoT — are excluded as invalid, which is why
28 pairings give 50 valid directions rather than 56.)*

### 2.3 Why they failed — three mechanisms, and only three

Every one of the 41 failing directions falls into one of three buckets. This is the core Phase 0
finding.

**Mechanism 1 — the target has no benign traffic to find.**

Bot-IoT is 0.013% benign (477 rows in 3.67 million). NF-BoT-IoT is 0.36%. Macro-F1 is
*arithmetically* capped below the trivial baseline on such a target no matter how good the model is.
We verified this with oracle threshold tuning — even a cheating model that is handed the best
possible decision threshold cannot clear the bar. **This kills every direction *into* Bot-IoT and
NF-BoT-IoT: 12 directions.** Both datasets are widely used as cross-network targets in published work;
they should not be.

**Mechanism 2 — the same feature means the opposite thing in the other network (concept inversion).**

Example: the Zeek connection state `SF` is 94% attack traffic in TON_IoT and 62% *benign* traffic in
IoT-23. `REJ` is 100% attack vs 32%. A detector trained on one is systematically wrong on the other —
ROC-AUC below 0.5, meaning its ranking is backwards. Same for flow volume: TON_IoT's attacks are
high-volume (packet-count AUC 0.74), UNSW-NB15's are low-volume (0.24). **22 directions invert this
way.** Schema compatibility does not imply label compatibility, and neither does shared provenance —
UNSW-NB15 is from the *same lab* as both TON_IoT and Bot-IoT and still inverts.

**Mechanism 3 — the ranking survives but the decision threshold does not.**

> **⚠️ Revised 23 Aug on corrected v2.0 data.** Originally described as "the signal is dead in the
> target" with 7 directions. Re-measurement shows something different and more interesting.

For **11 directions** the tree's *ranking* of the target is genuinely usable — ROC-AUC 0.63 to 0.73 —
but macro-F1 still fails to clear the trivial baseline. Examples: `NF-BoT-IoT → TON_IoT` (ROC 0.725,
F1 0.2687 vs baseline 0.4910); `NF-CIC2018 → TON_IoT` (ROC 0.703, F1 0.1177); `NF-ToN-IoT → IoT-23`
(ROC 0.700, F1 0.1082). The model can tell attack from benign — it just puts the cut in the wrong
place, because the source and target have very different class priors and the default 0.5 threshold
is inherited from the source.

**These are calibration failures, not transfer failures, and some may be recoverable.** The legitimate
fix is to select the threshold on a **held-out source validation split** (or correct it for the prior
shift), never on the target — tuning on the target is the oracle-threshold cheat that Phase 0 already
rejected three candidates for. **Untested as of 23 Aug. Do not count these directions as available
until a source-calibrated threshold has been shown to work.**

**Corrected mechanism counts on v2.0 data: 12 / 18 / 11** (was 12 / 22 / 7 on the withdrawn v1.0
freeze). The shift is almost entirely TON_IoT rows, whose baseline moved 0.4649 → 0.4910.

### 2.4 Why "two-way" is structurally impossible, not just unlucky

Reading §2.2 down the columns: the datasets **specialise into roles that are mutually exclusive.**
A dataset makes a good *source* by being attack-rich and having strong, learnable attack signal —
which is exactly what makes it a useless *target* (nothing benign left to score against). A dataset
makes a good *target* by being benign-heavy and realistic — which is exactly what starves it as a
*source*. Bot-IoT is 0.013% benign: superb source, impossible target. NF-CIC2018 is 88% benign:
5 of 7 as a target, 0 of 7 as a source. The two roles pull in opposite directions.

**We did not run out of datasets. We ran into a property of how IDS datasets are built.**

---

## 3. What DOES work — nine directions

All measured on 6 semantically aligned features, natural (non-deduplicated) targets, RandomForest and
DecisionTree, 3 seeds, with the trivial baseline computed per target.

| # | Source → Target | macro-F1 | Trivial baseline | Margin | ROC-AUC | Both models? |
|---|---|---|---|---|---|---|
| 1 | UNSW-NB15 → NF-CIC2018 | 0.7579 | 0.4681 | **+0.2898** | 0.840 | RF only |
| 2 | **Bot-IoT → IoT-23** | **0.7302** | 0.4690 | **+0.2612** | 0.668 | ✅ both |
| 3 | **Bot-IoT → TON_IoT** | **0.7097** | 0.4649 | **+0.2448** | 0.804 | ✅ both |
| 4 | IoT-23 → NF-CIC2018 | 0.7044 | 0.4681 | +0.2363 | 0.894 | DT only |
| 5 | **NF-BoT-IoT → NF-ToN-IoT** | **0.6118** | 0.3903 | **+0.2215** | 0.729 | ✅ both |
| 6 | NF-ToN-IoT → NF-CIC2018 | 0.6556 | 0.4681 | +0.1875 | 0.877 | ✅ both |
| 7 | TON_IoT → NF-CIC2018 | 0.5937 | 0.4681 | +0.1256 | 0.799 | RF only |
| 8 | UNSW-NB15 → NF-ToN-IoT | 0.4764 | 0.3903 | +0.0861 | 0.693 | ✅ both |
| 9 | NF-BoT-IoT → NF-CIC2018 | 0.5201 | 0.4681 | +0.0520 | 0.782 | ✅ both |

**Caveat we must state:** five of the nine target NF-CIC2018, which is 88% benign. A cautious model is
rewarded there for doing very little. The three highlighted in **bold** do not have this problem —
their targets are 11.7%, 13.2% and 36.0% benign.

**Verified genuine, not threshold artifacts.** The five strongest were bootstrapped (1,000 resamples).
CI widths 0.0041–0.0060, so a compression effect above ~0.01 macro-F1 is resolvable. Each was also
checked against an "oracle-inverted" upper bound — a cheating model allowed to flip its predictions.
In all five, the honest model beats the inverted oracle, confirming the transfer is real and correctly
oriented rather than a lucky threshold on a backwards ranking. (Three earlier candidates were rejected
by exactly this check.)

---

## 4. The three options

### Option A — one source, two targets. **RECOMMENDED.**

| | |
|---|---|
| Design | Train on **Bot-IoT**. Test on **TON_IoT** and on **IoT-23**. |
| Extra data cost | **0 weeks** — everything is downloaded and preprocessed |
| Cross macro-F1 | 0.7097 (TON_IoT) / 0.7302 (IoT-23) |
| Same-network reference | 0.9603 |
| **Generalization gap to study** | **≈ 0.25** |
| Resolution | CI width ≤ 0.006 — compression effects above 0.01 measurable |
| Both model families pass? | ✅ Yes, on both targets |
| IoT framing intact? | ✅ All three are IoT testbeds |

Phases 2–5 (compression, Pi deployment, evaluation) are entirely unaffected. Phase 1's 2×2 table
becomes a 1×2. **We gain something for it:** two independent gap-vs-compression curves instead of one,
so any claim about compression widening the generalization gap is replicated rather than single-shot.

**Optional strengthener, ~2 days:** also report **NF-BoT-IoT → NF-ToN-IoT** (0.6118 vs 0.3903). Same
conclusion under a completely different feature extractor — evidence the result is not an artifact of
our feature choices.

### Option B — the transfer-panel study. **More ambitious.**

Treat all 9 working directions as the study population and ask which *kinds* of transfer survive
compression. Turns a compression paper into a compression-under-distribution-shift paper.

- **Cost:** ~3 additional weeks (9 directions × compression grid × 2 model families)
- **Risk:** 5 of the 9 depend on the 88%-benign NF-CIC2018 target, which is a reviewer's first
  question; and the Pi deployment work (Member D) has to wait on a larger training matrix
- **Upside:** a genuinely stronger contribution if Phase 3 finishes on time

### Option C — drop cross-network entirely. **Fallback only.**

Same-network compression study on TON_IoT alone. Safe, deliverable, and considerably less interesting —
it abandons the part of the title that makes the project novel. **We do not need this.** Option A works.
Recorded here only so the guide can see we considered it.

### And the option that is now closed

**The original symmetric 2×2 design.** 25 valid pairs, 50 directions, 0 two-way. Not a modelling
failure and not fixable with more datasets — see §2.4.

---

## 5. Datasets to use, concretely

| Role | Dataset | Why |
|---|---|---|
| **SOURCE** | Bot-IoT (5% subset, all 4 files, shuffled) | Only dataset that transfers to more than one IoT target with both model families |
| **TARGET 1** | TON_IoT (23 shards, sampled across all) | 13.18% benign, IoT testbed, 0.7097 |
| **TARGET 2** | IoT-23 (full attack taxonomy) | 11.73% benign, independent lab (Stratosphere, not UNSW), 0.7302 |
| *Optional replication* | NF-BoT-IoT → NF-ToN-IoT | Different feature extractor, same conclusion |

**Do not use, and why:**

- **Anything as a target into Bot-IoT / NF-BoT-IoT** — 0.013% / 0.36% benign; arithmetically impossible
- **UNSW-NB15 and NF-UNSW-NB15** — enterprise traffic, not IoT; using them weakens the title's claim.
  NF-UNSW additionally works in *neither* role (0 of 12 directions)
- **TON_IoT as a source** — 1 of 6; it teaches "large flow = attack", which is wrong in every other testbed
- **The five NF-CIC2018-target results as headline numbers** — usable as supporting evidence only, with
  the 88%-benign caveat stated

---

## 6. What to claim in the paper

Five findings Phase 0 supports, all measured:

1. **Cross-network IDS transfer is asymmetric.** Direction matters, and most published work reports
   one direction without saying which.
2. **A dataset below ~1% benign cannot serve as a cross-network target at all**, regardless of model
   quality. Bot-IoT is widely used this way. Verified by oracle threshold tuning.
3. **Schema compatibility does not imply label compatibility.** IoT-23 and TON_IoT share an identical
   Zeek feature space, code for code, and still invert.
4. **Neither does shared provenance.** UNSW-NB15 is from the same lab as both TON_IoT and Bot-IoT and
   still inverts.
5. **A per-feature AUC screen predicts transfer outcome before any model is trained** (`06` Rule 9).
   Costs minutes. Correctly predicted the UNSW-NB15 failure in advance.

Also worth stating: **domain-classifier AUC does not predict transferability.** Both of our working
pairs sit at ≈0.999 domain AUC — near-perfectly separable — and transfer usefully anyway. It measures
covariate shift, which is the wrong thing to measure.

---

## 7. Methodological corrections made during Phase 0

Recorded in `07_CHANGELOG.md` rather than erased. All were caught internally, before any result left
the team.

| # | Error | Impact | Fix |
|---|---|---|---|
| 1 | Used 21,601-row Bot-IoT "Ground Truth" files as a stand-in — 98.9% TCP vs the real 54% UDP | Reversed the Gate 1 verdict once real data arrived | Downloaded the real 5% subset |
| 2 | Deduplicated the cross-network **target** | Distorted every figure in proportion to target duplicate rate (up to −0.311) | `06` Rule 3b — never dedup a target |
| 3 | Trivial baseline computed as always-predict-attack only | Understated the bar on benign-heavy targets; one verdict flipped PASS → INVERTED | `06` Rule 6 — baseline is max(always-attack, always-benign) |
| 4 | Trusted a 4-capture IoT-23 sample that was ~99% C&C traffic | Scored 0.8520; full taxonomy gave 0.1839 | `06` Rule 8 — verify attack-type coverage first |
| 5 | Documented an unmeasured claim ("0 of 6 opposite features") | Actual measurement is 1 of 6 | Corrected in `04`, `05`, `06`, `07` |

**Known open issue:** the Rule 9 concept-shift screen has a false negative. It detects *inverted*
features but not *dead* ones, so it passes pairs that fail by Mechanism 3. A second condition
("informative in source, flat in target") is drafted but not yet validated across all 28 pairs.

---

## 8. What we need from this meeting

| # | Ask | Blocking? |
|---|---|---|
| 1 | **Approve Option A** (or direct us to B / C) | ✅ Phase 0 cannot close without it; Member B cannot build the Phase 1 harness |
| 2 | Confirm the two-way negative result should be written up as a contribution, not dropped | Affects paper structure |
| 3 | Confirm the NF-CIC2018 results may be included as supporting evidence with the caveat stated | Minor |

**Everything else in Phase 0 is done.** All measurement is complete; the shared preprocessing module
(`scripts/edi_data.py`) is written and smoke-tested; the only remaining engineering task is running it
over all 23 TON_IoT shards and 4 Bot-IoT files to emit the final versioned aligned dataset, which is
mechanical and takes under a day.

---

## 9. Backing documents

| Question the guide may ask | Document |
|---|---|
| "Show me the raw numbers" | `04_RESULTS.md`, `evidence/transfer_matrix_8datasets.html` |
| "Why did each pair fail?" | `evidence/pair_diagnosis.html` (all 28 pairs, per-direction) |
| "How do you know it isn't a threshold artifact?" | `04_RESULTS.md` §CI/oracle, `scripts/passes_ci.json` |
| "What exactly is on disk?" | `01_DATA_INVENTORY.md` |
| "How will four people stay consistent?" | `06_PREPROCESSING_CONTRACT.md` (binding, 10 rules) |
| "What went wrong along the way?" | `07_CHANGELOG.md` |
