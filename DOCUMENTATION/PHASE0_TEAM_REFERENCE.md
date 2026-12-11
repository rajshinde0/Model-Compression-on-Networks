# Phase 0 — Team Reference

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Institution:** VIT · TY Sem 5 · EDI
**Phase 0 status:** ✅ Complete, 23 August 2026
**Data version:** `frozen/` **v2.0-2026-08-23**
**This document version:** 1.0

---

## 0. How to use this document

**For teammates:** this is the single self-contained summary of Phase 0. Read §1–§4 to understand what
the project is and what we found. Read §7 before you write any code — it is binding.

**For asking an AI assistant:** upload this whole file, then ask your question. It is written to be
self-contained: every number, definition and decision you need is inside it, so an assistant will not
have to guess.

**Three warnings if you do that:**

1. **If the answer is not in this document, the assistant is guessing.** It has no access to our data,
   our scripts, or the other Phase 0 documents. Treat any specific number it produces that is not
   written here as invented until you check.
2. **§7 is non-negotiable.** An assistant will happily suggest a "better" preprocessing approach that
   breaks one of these rules. Every rule exists because breaking it already produced a wrong result in
   this project. If an AI's advice conflicts with §7, §7 wins — then tell Member A.
3. **Ask it to show its reasoning against this document.** "Which section supports that?" is the
   fastest way to catch a fabricated answer.

**Good questions to ask an AI with this file:** *"Explain why deduplicating the target set is wrong."*
· *"Why can't Bot-IoT be used as a test set?"* · *"What does macro-F1 measure and why not accuracy?"*
· *"Explain the difference between concept shift and covariate shift using our results."* ·
*"I want to add dataset X — what would I have to check first?"*

---

## 1. What the project is trying to do

An **intrusion detection system (IDS)** watches network traffic and flags attacks. We use machine
learning: show a model lots of labelled traffic, it learns to separate normal from attack.

Two things make this project a research project rather than a coursework exercise:

**Cross-network generalization.** A model trained on network A is deployed on network B, which it has
never seen. Performance drops. The size of that drop is the **generalization gap** — our core object
of study.

**Model compression.** To run on a Raspberry Pi you must shrink the model — quantization (store
numbers in 8 bits instead of 32), pruning (delete unimportant weights). Compression costs some
accuracy on the network you trained on. **Our question: does compression cost disproportionately more
on a network the model has never seen?** If yes, every paper reporting only same-network compression
results is understating the real-world cost.

**Deployment target:** Raspberry Pi 3 (1 GB), acting as an edge gateway. It runs inference only;
training happens off-device.

**Phase 0's only job** was to check whether cross-network transfer works at all with public IoT
datasets — before anyone built a compression pipeline on top of it.

---

## 2. The datasets

Eight public network-intrusion datasets. Each row is one network **flow** (a connection), labelled
benign or attack.

| Dataset | Origin | Extractor | Rows used | Benign % |
|---|---|---|---|---|
| **Bot-IoT** | UNSW Canberra, IoT testbed | Argus | 3,668,522 | **0.013%** |
| **TON_IoT** | UNSW Canberra, IoT testbed | Zeek | 1,861,600 | **3.55%** |
| **IoT-23** | Stratosphere Lab (Czech), IoT malware | Zeek | 2,426,970 | 11.73% |
| **UNSW-NB15** | UNSW Canberra, *enterprise* | Argus | 257,673 | 36.09% |
| **NF-BoT-IoT-v2** | NetFlow re-extraction of Bot-IoT | NetFlow | 993,777 | 0.36% |
| **NF-ToN-IoT-v2** | NetFlow re-extraction of TON_IoT | NetFlow | 996,500 | 36.03% |
| **NF-UNSW-NB15-v2** | NetFlow re-extraction of UNSW-NB15 | NetFlow | 1,195,138 | **96.02%** |
| **NF-CSE-CIC-IDS2018-v2** | NetFlow, *enterprise* (Canadian Institute) | NetFlow | 944,686 | **88.02%** |

**"Extractor"** means the tool that turned raw packets into rows of numbers. Zeek, Argus and NetFlow
name and compute their fields differently — which is why we could only align six features.

**The NF-* datasets** are the *same underlying captures* as their non-NF counterparts, re-processed by
a different research group with a different tool. So `Bot-IoT → NF-BoT-IoT` is **not** a cross-network
test — it is the same network twice. Those 6 pairs are excluded as invalid.

### The six aligned features

The only fields that mean the same thing in all three extractors:

| Feature | Meaning |
|---|---|
| `proto` | protocol — tcp / udp / icmp / other |
| `duration` | how long the flow lasted, seconds |
| `src_bytes` | bytes sent by the initiator |
| `dst_bytes` | bytes sent back |
| `src_pkts` | packets sent by the initiator |
| `dst_pkts` | packets sent back |

Label: `y`, where **0 = benign, 1 = attack**.

Six features is few, and that is a stated limitation. Anything richer (connection state, service,
per-IP aggregates) either does not exist in all three extractors or leaks the answer — see §7 Rule 4.

---

## 3. What Phase 0 actually did

### 3.1 The transfer matrix

For every ordered pair of datasets: **train on the source, test on the target, never showing the model
a single row of the target during training.**

- 8 datasets → 56 ordered pairs
- 6 excluded as same-underlying-capture
- **50 valid transfer directions**

Each direction was measured with three model families, three random seeds each:

| Family | Model | What it can express |
|---|---|---|
| Tree ensemble | RandomForest, 60 trees | axis-aligned boxes in feature space |
| Single tree | DecisionTree, depth 8 | same, simpler |
| Neural network | MLP (32, 16) | smooth non-linear function |

A fourth, **logistic regression** (smooth *linear*), was added during diagnosis and turned out to
matter — see §6.

### 3.2 How we decide a direction "works"

Two conditions, **both** required:

```
PASS  ⟺  macro-F1 > trivial_baseline + 0.02   AND   ROC-AUC > 0.55
```

**Trivial baseline** = the score of the best do-nothing model on that exact test set:
`max(always-say-attack, always-say-benign)`. This is the bar to beat. It differs per target.

**Why not accuracy?** On Bot-IoT, a model that says "attack" to everything is **99.94% accurate**,
because 99.987% of the rows are attacks. Accuracy is meaningless here. **macro-F1** averages the
F1-score of each class separately, so ignoring the rare class is punished.

**Why ROC-AUC as well?** macro-F1 depends on where you put the decision threshold. ROC-AUC measures
whether the model *ranks* attacks above benign at all, independent of threshold. A model can beat the
baseline on macro-F1 by luck while ranking backwards. **ROC-AUC below 0.5 means systematically
backwards.** This check caught five false positives during Phase 0 — without it we would have
reported transfers that do not exist.

### 3.3 The other checks that were run

| Check | What it does |
|---|---|
| **Bootstrap confidence intervals** | 1,000 resamples of the target — tells us the measurement noise. Widths came out 0.004–0.006, so a compression effect above ~0.01 macro-F1 is detectable. |
| **Oracle-threshold check** | Cheat: give the model the best possible threshold *using the target labels*. If the honest model can't get near it, the threshold is the problem. |
| **Oracle-inverted check** | Cheat harder: let the model flip its predictions. If flipping beats the honest model, the "transfer" was a backwards ranking. Rejected three candidates. |
| **Same-network reference** | Train and test on the same dataset (proper held-out split). Gives the ceiling the cross-network number is compared against. |
| **Concept-shift screen** | For each feature, is "high value" associated with attack in both datasets, or opposite? See §7 Rule 9 — **it did not work as advertised.** |

---

## 4. The headline results

### 4.1 No dataset pair transfers in both directions. None.

**50 directions. 25 valid pairs. Zero pairs work both ways.**

This killed the project's original design, which assumed a symmetric 2×2 table (A→B and B→A).

**It is not bad luck — it is structural.** Look at what makes a dataset good in each role:

| Dataset | Benign % | Works as SOURCE | Works as TARGET |
|---|---|---|---|
| Bot-IoT | 0.013% | ✅ | ❌ never |
| NF-BoT-IoT | 0.36% | ✅ | ❌ never |
| NF-CIC2018 | 88.02% | ❌ never | ✅ |
| NF-UNSW | 96.02% | ❌ never | ❌ never |

A dataset makes a good **source** by being attack-rich with strong, learnable attack signal — which is
exactly what makes it useless as a **target** (no benign traffic left to score against). A dataset
makes a good **target** by being benign-heavy and realistic — which starves it as a **source**. The
two roles pull in opposite directions. *We did not run out of datasets; we hit a property of how IDS
datasets are built.*

**This is a publishable finding, not a failure.** Most published cross-network IDS work reports one
direction without saying which.

### 4.2 Which directions work

| | Count |
|---|---|
| Pass under tree models | 9 |
| Pass under the neural network | 7 |
| **Pass under BOTH — the study population** | **6** |
| Pass under trees only | 3 |
| Pass under the NN only | 1 |
| Fail under everything | 40 |

**The six we will build on:**

| # | Source → Target | Tree F1 | NN F1 | Baseline | Type |
|---|---|---|---|---|---|
| 1 | Bot-IoT → IoT-23 | 0.7302 | 0.5142 | 0.4690 | **IoT → IoT** |
| 2 | NF-ToN-IoT → NF-CIC2018 | 0.6556 | 0.6463 | 0.4681 | IoT → enterprise |
| 3 | Bot-IoT → TON_IoT ⚠️ | 0.6462 | 0.5383 | 0.4910 | **IoT → IoT** |
| 4 | NF-BoT-IoT → NF-ToN-IoT | 0.6118 | 0.5450 | 0.3903 | **IoT → IoT** |
| 5 | NF-BoT-IoT → NF-CIC2018 | 0.5201 | 0.5534 | 0.4681 | IoT → enterprise |
| 6 | UNSW-NB15 → NF-ToN-IoT ⚠️ | 0.4764 | 0.4563 | 0.3903 | enterprise → IoT |

⚠️ **Fragile** — #3 and #6 clear the ROC-AUC bar by less than 0.02. They may drop at Gate 2.

**Candidate:** `NF-BoT-IoT → NF-UNSW` — passes under the neural network (0.5917), *inverts* under
trees. Decision deferred to Gate 2.

**Only 3 of the 6 are IoT → IoT.** For a paper with "IoT" in the title, the plan is to lead with those
three and present the enterprise ones as evidence the effect is not IoT-specific.

**Same-network ceilings** (what the models score on their own network — the cross number is compared
to this):

| Dataset | RandomForest | Neural net |
|---|---|---|
| TON_IoT | 0.9805 | 0.8747 |
| Bot-IoT | 0.8773 | 0.7712 |
| IoT-23 | 0.9375 | 0.9292 |
| NF-CIC2018 | 0.9831 | 0.9717 |

So a cross-network score of ~0.65 against a same-network ~0.94 is a **gap of roughly 0.25–0.30**.
That gap is what Phases 2–5 will study under compression.

---

## 5. Why the other 41 directions failed

Every failure falls into exactly three buckets.

### Mechanism 1 — the target has no benign traffic (12 directions)

Bot-IoT is 0.013% benign — 477 normal rows in 3.67 million. NF-BoT-IoT is 0.36%. With almost no benign
class, macro-F1 is **arithmetically capped below the trivial baseline** no matter how good the model
is. Confirmed with oracle threshold tuning: even a cheating model handed the perfect threshold cannot
clear the bar.

**Practical consequence:** these two datasets can only ever be sources. Both are widely used as
cross-network *targets* in published work, which is a mistake.

### Mechanism 2 — concept inversion (18 directions)

The same feature value means the opposite thing in the other network.

Concrete example: the Zeek connection state `SF` (normal completed connection) is **94% attack** in
TON_IoT and **62% benign** in IoT-23. `REJ` is 100% attack vs 32%. Or flow volume: TON_IoT's attacks
are high-volume (packet count ranks attacks above benign, AUC 0.74) while UNSW-NB15's are low-volume
(AUC 0.24). A detector trained on one is systematically wrong on the other — ROC-AUC below 0.5.

Two things this proves, both worth stating in the paper:

- **Schema compatibility ≠ label compatibility.** IoT-23 and TON_IoT share an *identical* Zeek feature
  space, code for code, and still invert.
- **Shared provenance doesn't help either.** UNSW-NB15 is from the *same lab* as both TON_IoT and
  Bot-IoT and still inverts.

### Mechanism 3 — the ranking works but the threshold doesn't (11 directions)

**This one was initially mislabelled and the correction matters.**

For these 11, the model's *ranking* of the target is genuinely usable — ROC-AUC **0.63 to 0.73** — and
macro-F1 fails anyway:

| Direction | ROC-AUC | macro-F1 | baseline |
|---|---|---|---|
| NF-BoT-IoT → TON_IoT | 0.725 | 0.2687 | 0.4910 |
| NF-CIC2018 → TON_IoT | 0.703 | 0.1177 | 0.4910 |
| NF-ToN-IoT → IoT-23 | 0.700 | 0.1082 | 0.4690 |

The model *can* tell attack from benign. It puts the cut in the wrong place, because it inherited a
decision threshold from a source whose benign/attack ratio is completely different.

**These are calibration failures, not transfer failures** — a materially different claim. Some may be
recoverable, which would grow the study population beyond 6.

**⚠️ UNTESTED. Do not act on this yet.** The only legitimate fix is a threshold chosen on a **held-out
split of the source**, or an explicit prior-shift correction — **never on the target.** Tuning the
threshold on the target is the oracle cheat we used to *reject* three candidates; re-admitting it
would invalidate the whole gate. Scheduled as a Gate 2 sub-experiment.

---

## 6. The finding nobody expected: transfer depends on the model family

The nine directions that pass under trees are **not** the seven that pass under a neural network.
Six overlap; three are tree-only; one is NN-only. So *whether a transfer works at all* depends on
which model you use — **before compression is applied.**

**Is the neural network just weak?** No. On its *own* network it trails the forest by a mean of only
**0.047** macro-F1, with ROC-AUC between 0.943 and 1.000 on all eight datasets. It learns fine. It
just doesn't travel.

**It is also much less stable across networks:**

| Neural net seed-to-seed variation | |
|---|---|
| Same-network | 0.0082 |
| Cross-network | 0.0522 |
| | **≈ 6×** |

On some directions it reaches 0.29. That means: same architecture, same data, different random
starting seed → completely different generalization. Worth reporting on its own.

### The diagnosis — the three tree-only failures are two different things

We added **logistic regression** (a deliberately simpler, purely linear model) as a probe:

| Direction | Tree ROC | Neural net ROC | **Logistic regression ROC** |
|---|---|---|---|
| UNSW-NB15 → NF-CIC2018 | 0.8395 | 0.5310 | **0.9182** |
| TON_IoT → NF-CIC2018 | 0.7469 | 0.4498 | **0.9105** |
| IoT-23 → NF-CIC2018 | 0.8943 | 0.1321 | **0.2346** |

**`IoT-23 → NF-CIC2018` is a real failure.** Both smooth models rank backwards while the tree scores
0.894. Making the network bigger makes it *worse*. IoT-23's attacks sit in narrow axis-aligned regions
a tree can carve directly; there is no smooth global function of these six features that maps its
notion of "attack" onto NF-CIC2018's.

**The other two are not transfer failures at all.** Logistic regression — *less* capable than the
neural network, identical data — beats every other model. The signal transfers, and transfers
linearly. The neural network simply failed to find it.

**So logistic regression is now a third model family in Phase 1.** Not a hedge: it wins on two
directions, it is the best of the three for a Pi 3 (a few dozen weights, trivially quantised), and it
gives the "which model survives compression" comparison a third structurally distinct point.

---

## 7. The preprocessing contract — BINDING

Eleven rules. Each exists because breaking it already produced a wrong result in this project.
**Implement these once, in the shared module. Do not write your own loader.**

| # | Rule | Why |
|---|---|---|
| **1** | Load Bot-IoT as one shuffled whole across all four files | The four files are sequential slices. **All 477 benign rows are in file 4.** Training on files 1–3 means training with zero benign examples. |
| **2** | Load TON_IoT by **header name**, sampled across **all 23 shards**. Never use the Kaggle `train_test_network.csv` as a second network | Shard 6 has an extra column — positional reads silently misalign every field in 1,000,000 rows. Shards are time-ordered captures, not random partitions. **We broke this rule ourselves — see §8.** |
| **3a** | Deduplicate the **training** set *before* splitting | Duplicate rates are 82% (Bot-IoT), 63% (TON_IoT). Split first and identical rows land on both sides, inflating the same-network score. |
| **3b** | **NEVER deduplicate the cross-network target.** Test on the natural distribution | Source and target are disjoint, so there is no leakage to prevent — and deduplicating destroys the target's class balance. This bug distorted early results by up to **0.31**, in an unpredictable direction. |
| **4** | Drop all identifiers, redundant encodings, and per-IP aggregates. Drop `conn_state`/`state` | Bot-IoT's 14 per-IP aggregate columns encode "is this IP an attacker" — pure label leakage. Zeek and Argus state vocabularies do not overlap. |
| **5** | Use exactly the six features in §2. `proto` → `{tcp:0, udp:1, icmp:2}`, else 3 | Do **not** pair TON_IoT's `*_ip_bytes` with Bot-IoT's `sbytes` — the TON_IoT variants include IP headers. |
| **6** | Report **macro-F1 + trivial baseline + ROC-AUC**, always together. Baseline = `max(always-attack, always-benign)` | See §3.2. Raw accuracy may never be a headline. Has caught five false positives. |
| **7** | Multiclass work is limited to {Normal, DoS, DDoS, Scanning} | Other attack types have no counterpart across datasets. Bot-IoT's Theft has 79 rows total. |
| **8** | Print the target's attack-type distribution and confirm coverage before trusting any number | An early run scored 0.8520 on four IoT-23 captures that happened to be ~99% one attack type. With the full taxonomy the same measurement gave **0.1839**. |
| **9** | Concept-shift screen — **⚠️ warning flag only, NOT a predictor** | **Downgraded 23 Aug.** It no longer tracks outcome: one direction with 0 opposite features fails, two with 2 opposite features pass. It also misses "dead signal" cases entirely. Run it, investigate a high count, but never accept or reject a pair on it. |
| **10** | Fix and record three seeds separately: sampling, split, model. Every table states which script and seeds produced it | Ours: sample 7, split 11, model 0/1/2. |
| **11** | Fit **every** preprocessing transform on the **source only** | Scalers, encoders, imputers. Fitting on the target — or on both pooled — leaks the target distribution and silently turns a cross-network test into a partially adapted one. Trees are scale-invariant so this never mattered until the neural network arrived. |

**Neural-network specifics (part of Rule 11):** `proto` must be **one-hot**, not the ordinal code
(0–3 asserts a false ordering a network will believe). Apply `log1p` to the five numeric features —
they are heavy-tailed byte and packet counts. `MLPClassifier` has no `class_weight`, so oversample the
minority class to parity, or the comparison against the trees is not like-for-like.

---

## 8. Mistakes we made and caught

All were caught internally, before any result left the team. **This list belongs in the paper's
limitations section** — showing you found your own errors is a strength, not an admission.

| # | What went wrong | Impact | Fix |
|---|---|---|---|
| 1 | Used small Bot-IoT "Ground Truth" files as a stand-in — 98.9% TCP vs the real 54% UDP | Reversed the verdict once real data arrived | Downloaded the real 5% subset |
| 2 | Deduplicated the cross-network **target** | Distorted every figure by up to −0.311, direction unpredictable | Rule 3b |
| 3 | Computed the baseline as always-predict-attack only | Understated the bar on benign-heavy targets; one verdict flipped PASS → INVERTED | Rule 6 |
| 4 | Trusted four IoT-23 captures that were ~99% one attack type | Scored 0.8520; full taxonomy gave 0.1839 | Rule 8 |
| 5 | Documented an unmeasured claim ("0 of 6 opposite features") | Actual measurement was 1 of 6 | Corrected everywhere |
| 6 | **Froze TON_IoT from 2 of its 23 shards** plus the Kaggle derivative — a violation of Rule 2, which we wrote | One shard is a 20.85%-benign outlier and made up 45% of the pool. **Benign traffic overstated 3.7×** (13.18% vs the true 3.55%). Every TON_IoT verdict was measured against the wrong bar. `Bot-IoT → TON_IoT` margin fell from +0.2448 to +0.1552 | Rebuilt from all 23 shards as **v2.0**; all 50 directions re-measured |
| 7 | Described Mechanism 3 as "signal dead in target" | Wrong — the rankings are usable (ROC 0.63–0.73); it is a threshold problem | §5 corrected; counts revised 12/22/7 → **12/18/11** |

**Lesson worth internalising:** error #6 was found only because someone asked "is Phase 0 *actually*
complete?" Ask that question about your own work.

---

## 9. Where the project stands

### Decided

- **Scope: Option B** — a transfer-panel study across the working directions, approved by the guide
  on 23 Aug. The original symmetric 2×2 design is dead and cannot be revived.
- **Study population: 6 directions**, pending Gate 2 confirmation.
- **Three model families:** DecisionTree, small Keras neural network, logistic regression.
- **Pre-registered analysis split** (fixed *before* any compression result exists):
  **Panel 1** = 4 directions with IoT targets (3.6–36.0% benign) — carries the headline claim.
  **Panel 2** = 2 directions targeting NF-CIC2018 (88% benign) — robustness check.
  Compression makes models more conservative, and a conservative model is over-rewarded on a
  benign-heavy target. Separate panels stop that artifact from contaminating the headline.
  **If the panels disagree, that disagreement is a primary result.**
- **Hardware:** Raspberry Pi 3 (1 GB), borrowed and in hand.

### Open — and blocking

**GATE 2** — end of week 3 (13 Sep), owner Member B. Re-run the matrix with the model families the
plan actually specifies (Keras, not scikit-learn — scikit-learn cannot do quantization-aware training
or export to TFLite), with an architecture sweep and ≥5 seeds. Whatever survives is the frozen study
population.

> **Pass:** ≥4 directions clear `macro-F1 > baseline + 0.02` AND `ROC-AUC > 0.55` under at least two
> of the three families, with ≥2 in Panel 1.
> **Below 4:** stop and escalate — fall back to the 2 strongest directions plus a same-network study.
> **Nothing in Phase 2 starts until this reports.**

**Other open items:**

- **Source-calibrated threshold experiment** (§5 Mechanism 3) — could grow the population. Untested.
- **Rule 9 needs reworking** or removing from the methodology.
- **A model-size problem for Phase 4.** An MLP(32,16) is 865 parameters; quantizing it saves 2.5 KB,
  against ~20–100 µs of interpreter overhead per call. That is unmeasurable on *any* hardware. The
  architecture sweep must select on **compressibility range** as well as accuracy, and Phase 4 must
  report **throughput (flows/sec)** rather than per-inference latency.
- **Paper framing:** decide whether to lead with the three IoT→IoT directions (recommended, keeps the
  title) or retitle to include edge/enterprise networks.

---

## 10. Glossary

| Term | Meaning |
|---|---|
| **Flow** | One network connection, summarised as a row of numbers. Not a single packet. |
| **Source / target** | Source = the dataset you train on. Target = the different dataset you test on. |
| **Trivial baseline** | The score of the best do-nothing model on that test set: `max(always-attack, always-benign)`. The bar to beat. |
| **macro-F1** | Average of each class's F1-score, computed separately. Unlike accuracy, it punishes ignoring the rare class. |
| **ROC-AUC** | Probability the model ranks a random attack above a random benign flow. 0.5 = coin flip. **Below 0.5 = systematically backwards.** Threshold-independent. |
| **Generalization gap** | same-network score − cross-network score. The project's core measurement. |
| **Concept shift** | P(label \| features) differs between networks — the same input means a different thing. This is what kills transfer. |
| **Covariate shift** | P(features) differs — the inputs look different. **Does not predict transferability**: our working pairs are ~99.9% separable on the features and transfer anyway. |
| **Quantization** | Storing weights in 8-bit integers instead of 32-bit floats. ~4× smaller. |
| **QAT** | Quantization-aware training — training the model knowing it will be quantized. Usually beats quantizing afterwards. |
| **Pruning** | Deleting the least important weights, e.g. 20/40/60/80% of them. |
| **Oracle check** | Deliberately cheating (using target labels to pick a threshold, or flipping predictions) to establish an upper bound. If the honest model can't approach it, something is wrong. |
| **TFLite / LiteRT** | Google's runtime for running compressed models on small devices like a Pi. |

---

## 11. What this document does not cover

Ask Member A, or read the full Phase 0 documentation set, for:

- Per-direction numbers for all 50 directions (`04_RESULTS.md`, `evidence/`)
- The full pair-by-pair failure diagnosis (`11_CORRECTION_AND_FAILURE_DIAGNOSIS.md`)
- Exact file paths, row counts and download provenance (`01_DATA_INVENTORY.md`)
- Full schemas of all five extractor formats (`02_SCHEMAS_AND_ALIGNMENT.md`)
- The complete change history including every superseded figure (`07_CHANGELOG.md`)
- Raspberry Pi setup and measurement protocol (`PI_SETUP.md`)
- The full plan with calendar and risk register (`implementation_plan.md` v2.1)

**If an AI gives you a specific number about this project that does not appear in this document,
it made it up.**
