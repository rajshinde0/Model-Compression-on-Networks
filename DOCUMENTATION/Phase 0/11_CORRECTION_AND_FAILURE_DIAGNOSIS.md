# 11 — Correction to the frozen dataset, and a diagnosis of every failure

**Date:** 23 Aug 2026
**Status:** ⚠️ **Supersedes the figures in `10_GATE2_PROBE.md`.** All TON_IoT numbers changed.
**Trigger:** a direct question — "is Phase 0 complete, and why did 4 of the 9 fail?" — which forced a
provenance check that should have happened before the freeze.

---

## 1. The correction — I broke my own rules

**I reported Phase 0 complete on 23 Aug. It was not.** The frozen TON_IoT dataset was built from
**2 of its 23 shards** (`Network_dataset_1` and `_12`) plus the Kaggle `train_test_network.csv`
derivative. That violates two rules in `06`, both of which I wrote:

- **Rule 2** — sample randomly across all 23 shards; they are time-ordered captures, not random
  partitions. It also says the Kaggle file is a derivative of the same capture and is for prototyping
  only.
- **Rule 8** — verify attack-type coverage before trusting any transfer number.

### What the old pool actually was

| Component | Rows | Benign % |
|---|---|---|
| `Network_dataset_1.csv` | 999,825 | **20.85%** |
| `Network_dataset_12.csv` | 1,000,000 | 3.28% |
| Kaggle derivative | 211,043 | 23.69% |
| **Old pool total** | **2,210,868** | **13.18%** |
| **Corrected: all 23 shards, 1-in-12 systematic** | **1,861,600** | **3.55%** |

**The old pool overstated TON_IoT's benign traffic by 3.7×.** Shard 1 is a 20.85%-benign outlier and
made up 45% of the pool; the Kaggle file is a pre-balanced train/test split and added more.

**The attack-type alarm was a false alarm** — the Kaggle derivative happens to contain all 10 `type`
values, so the old pool had full taxonomy coverage. The real damage was to **class balance**, which
moves the trivial baseline, which moves every verdict that involves TON_IoT.

### What changed as a result

TON_IoT's target baseline moved from **0.4649 → 0.4910**, and every TON_IoT figure moved with it:

| Direction | Old tree F1 | New tree F1 | Old baseline | New baseline |
|---|---|---|---|---|
| **Bot-IoT → TON_IoT** | 0.7097 | **0.6462** | 0.4649 | 0.4910 |
| TON_IoT → NF-CIC2018 | 0.5937 | 0.5294 | 0.4681 | 0.4681 |
| TON_IoT → IoT-23 | 0.2157 | 0.3789 | 0.4690 | 0.4690 |
| IoT-23 → TON_IoT | 0.4031 | 0.2799 | 0.4649 | 0.4910 |
| NF-BoT-IoT → TON_IoT | 0.3254 | 0.2687 | 0.4649 | 0.4910 |

`Bot-IoT → TON_IoT` still passes, but its margin fell from **+0.2448 to +0.1552**. Every verdict that
did not involve TON_IoT is unchanged — the rest of the matrix was rebuilt from identical inputs and
reproduced exactly.

**Frozen dataset is now `frozen/` v2.0-2026-08-23.** v1.0 must not be used.

---

## 2. Is Phase 0 complete?

**Yes — now.** It was not when I said so this morning.

| Item | Status |
|---|---|
| Guide sign-off on scope | ✅ Option B, 23 Aug |
| Versioned aligned dataset | ✅ `frozen/` **v2.0** — Rule 2 compliant, all 23 shards, Kaggle excluded |
| Transfer matrix, 3 model families | ✅ 50 valid directions re-measured |
| Failure taxonomy | ✅ this document |

**Two residual items remain open, neither blocking Phase 1:**

1. **Rule 9 has a known false negative.** It detects *inverted* features but not *dead* ones, so it
   clears pairs that fail by the "signal dead in target" mechanism. Test 1 below shows a second
   weakness: it reports **0 opposite features** for `TON_IoT → NF-CIC2018`, which fails, and
   **2 opposite** for `NF-BoT-IoT → NF-CIC2018`, which passes. The screen's monotonic relationship to
   outcome does not survive the expanded evidence. It should be described as a cheap warning flag, not
   a predictor, until it is reworked.
2. **`04_RESULTS.md` and `05_VERDICT_AND_DECISION.md` still cite pre-correction TON_IoT figures.**
   They are historical records and are superseded by this document, but any *draft of the paper*
   must cite v2.0 numbers.

---

## 3. What test was run

Identical data, splits and seeds across all three model families, so every row compares like-for-like.

| | |
|---|---|
| **Directions** | All 56 source→target pairs; 6 excluded as same-underlying-capture → **50 valid** |
| **Data** | `frozen/` v2.0. Source pools deduplicated (Rule 3a); target pools **natural**, untouched (Rule 3b) |
| **Features** | The 6 aligned features. Trees take `proto` as an ordinal code; the NN and LR take it one-hot with `log1p` on the numerics |
| **Scaling** | `StandardScaler` **fit on the source only** (Rule 11) |
| **Class balance** | Trees use `class_weight='balanced'`; the MLP has no such option, so the minority class is oversampled to parity |
| **Models** | RandomForest (60 trees, `min_samples_leaf=5`) · DecisionTree (`max_depth=8`) · MLP (32,16) |
| **Seeds** | 0, 1, 2 (model). Sampling seed 7, split seed 11 |
| **PASS rule** | `macro-F1 > baseline + 0.02` **AND** `ROC-AUC > 0.55` |

**Why both conditions.** macro-F1 above the baseline with ROC-AUC near or below 0.5 means the model's
*ranking* is wrong and a lucky threshold produced the margin. `06` Rule 6 exists because of this; it
has now caught five false positives in Phase 0.

---

## 4. Corrected result — the population is 6, not 5

| | Old (v1.0 freeze) | **Corrected (v2.0)** |
|---|---|---|
| Pass under trees | 9 | **9** |
| Pass under the NN | 6 | **7** |
| **Pass under BOTH — the study population** | 5 | **6** |
| Tree-only (the "losses") | 4 | **3** |
| NN-only | 1 | **1** |

**`Bot-IoT → TON_IoT` came back.** On the corrected TON_IoT it passes under the NN as well
(0.5383, ROC 0.5627, baseline 0.4910). Its NN margin is thin and its ROC is barely over the 0.55 bar —
treat it as the most fragile member of the panel.

### The six that pass under both

| Source → Target | Tree F1 / ROC | NN F1 / ROC | Baseline |
|---|---|---|---|
| Bot-IoT → IoT-23 | 0.7302 / 0.668 | 0.5142 / 0.760 | 0.4690 |
| NF-ToN-IoT → NF-CIC2018 | 0.6556 / 0.877 | 0.6463 / 0.807 | 0.4681 |
| Bot-IoT → TON_IoT | 0.6462 / 0.773 | 0.5383 / 0.563 ⚠️ | 0.4910 |
| NF-BoT-IoT → NF-ToN-IoT | 0.6118 / 0.729 | 0.5450 / 0.631 | 0.3903 |
| NF-BoT-IoT → NF-CIC2018 | 0.5201 / 0.782 | 0.5534 / 0.769 | 0.4681 |
| UNSW-NB15 → NF-ToN-IoT | 0.4764 / 0.693 | 0.4563 / 0.557 ⚠️ | 0.3903 |

### The three that pass under trees and fail under the NN

| Source → Target | Tree F1 / ROC | NN F1 / ROC | Baseline |
|---|---|---|---|
| UNSW-NB15 → NF-CIC2018 | 0.7579 / 0.840 | 0.4023 / 0.531 | 0.4681 |
| IoT-23 → NF-CIC2018 | 0.7044 / 0.894 | 0.4699 / **0.132** | 0.4681 |
| TON_IoT → NF-CIC2018 | 0.5294 / 0.747 | 0.3669 / 0.450 | 0.4681 |

**All three target NF-CIC2018.** That pattern is the thing to explain.

---

## 5. Why the three failed — four diagnostic tests

### Test 1 — Rule 9 concept-shift screen (per-feature AUC within source vs within target)

| | Direction | Opposite features | Which |
|---|---|---|---|
| L | UNSW-NB15 → NF-CIC2018 | **4** | src_bytes 0.41→0.67 · dst_bytes 0.38→0.70 · src_pkts 0.40→0.68 · dst_pkts 0.38→0.67 |
| L | IoT-23 → NF-CIC2018 | 1 | dst_pkts 0.44→0.67 |
| L | TON_IoT → NF-CIC2018 | **0** | — |
| K | NF-ToN-IoT → NF-CIC2018 | 0 | — |
| K | NF-BoT-IoT → NF-CIC2018 | **2** | dst_bytes 0.27→0.70 · dst_pkts 0.30→0.67 |
| K | Bot-IoT → IoT-23 | 0 | — |
| K | NF-BoT-IoT → NF-ToN-IoT | **2** | dst_bytes 0.27→0.72 · dst_pkts 0.30→0.70 |

**The screen does not separate the groups.** A direction with 0 opposite features fails; two with
2 opposite features pass. Rule 9's claimed monotonic relationship to outcome does not hold on the
expanded evidence — see §2 item 1.

### Test 2 — is the NN collapsing to one class, or confidently backwards?

Target attack rate on NF-CIC2018 is 12.0%.

| | Direction | Tree predicts attack | NN predicts attack | NN ROC | Read |
|---|---|---|---|---|---|
| L | UNSW-NB15 → NF-CIC2018 | 16.4% | **46.2%** | 0.531 | near-random, over-predicts attack 4× |
| L | IoT-23 → NF-CIC2018 | 0.2% | 8.0% | **0.132** | **confidently backwards** |
| L | TON_IoT → NF-CIC2018 | 43.3% | 38.0% | 0.450 | backwards |
| K | NF-ToN-IoT → NF-CIC2018 | 27.6% | 23.8% | 0.807 | fine |
| K | NF-BoT-IoT → NF-CIC2018 | 47.1% | 33.7% | 0.769 | fine |

Not collapse — the NN is making confident, wrong-way predictions.

### Test 3 — the discriminator: logistic regression, a purely monotone model

If a smooth monotone model inverts where a tree does not, the mechanism is monotone-trend reversal
(a tree can isolate axis-aligned regions; a smooth global function cannot).

| | Direction | Tree ROC | NN ROC | **LR ROC** |
|---|---|---|---|---|
| L | UNSW-NB15 → NF-CIC2018 | 0.840 | 0.531 | **0.918** |
| L | IoT-23 → NF-CIC2018 | 0.894 | 0.132 | **0.235** |
| L | TON_IoT → NF-CIC2018 | 0.747 | 0.450 | **0.911** |
| K | NF-ToN-IoT → NF-CIC2018 | 0.877 | 0.807 | 0.840 |
| K | NF-BoT-IoT → NF-CIC2018 | 0.782 | 0.769 | **0.305** |
| K | Bot-IoT → IoT-23 | 0.668 | 0.760 | 0.603 |
| K | NF-BoT-IoT → NF-ToN-IoT | 0.729 | 0.631 | **0.357** |

**This splits the three losses into two completely different things.**

### Test 4 — the recipe check: does a better-trained MLP recover them?

Same data, 30,000-row training subsample (directional test, not final figures), 2 seeds.

| Direction | Probe (32,16) ROC | Wider (128,64,32) ROC | Effect |
|---|---|---|---|
| TON_IoT → NF-CIC2018 | 0.664 | **0.815** | recovers strongly |
| Bot-IoT → TON_IoT | 0.668 (F1 0.3922 ± **0.2125**) | 0.673 (F1 **0.5496** ± 0.0108) | **PASS**, variance collapses |
| Bot-IoT → IoT-23 | 0.572 (F1 0.4227 ± **0.3146**) | 0.665 (F1 **0.5059** ± 0.0005) | **PASS**, variance collapses |
| UNSW-NB15 → NF-CIC2018 | 0.220 | 0.140 | **gets worse** |
| IoT-23 → NF-CIC2018 | 0.538 | 0.183 | **gets worse** |

---

## 6. The answer: the three failures are two different phenomena

### (a) One is a real, model-class-dependent failure — `IoT-23 → NF-CIC2018`

Tree ROC 0.894. LR ROC 0.235. NN ROC 0.132. **Both smooth models rank backwards; only the tree
survives.** Widening the network makes it worse, not better.

IoT-23's attacks are separable by narrow, axis-aligned regions of the feature space that a depth-8
tree can carve out directly. There is no smooth global function of these six features that maps
IoT-23's notion of "attack" onto NF-CIC2018's — and when a smooth model is forced to find one, it
finds the reverse. **This is a genuine finding**: whether a transfer works at all depends on the model
class, and it is not a matter of tuning.

### (b) Two are not transfer failures at all — the MLP is simply failing to find the solution

`UNSW-NB15 → NF-CIC2018` and `TON_IoT → NF-CIC2018`.

**Logistic regression scores ROC 0.918 and 0.911 — better than the trees.** The signal transfers, and
it transfers *linearly*. A model with less capacity than the MLP, trained on identical data, finds it
easily. So the MLP's failure is the MLP's, not the dataset pair's.

Test 4 confirms this is partly fixable: widening the network lifts `TON_IoT → NF-CIC2018` from ROC
0.664 to **0.815**. (Its macro-F1 sits at the baseline even so — but that is a *threshold* problem on
an 88%-benign target, not a ranking problem, and it is fixable by threshold selection on a source
validation split.) `UNSW-NB15 → NF-CIC2018` does not recover with width, so the fix there is
optimisation, not capacity.

**Consequence: "the neural network loses 3 directions" is not a safe claim.** The defensible statement
today is *"an untuned MLP(32,16) loses 3 directions; one of those is a genuine model-class effect and
two are artifacts of that specific network."* Gate 2's architecture sweep is what settles it.

---

## 7. Recommendation — add logistic regression as a third model family

Not a hedge. It earns its place on four independent grounds:

1. **It is the best transferer on two directions** (ROC 0.918 and 0.911, beating both trees and the NN).
2. **It is a legitimate edge model** — a few dozen weights, microsecond inference, trivially quantised.
   It is a *better* fit for a Pi 3 than either of the other families.
3. **It gives the which-survives map a third, structurally different point.** Right now the map has
   "axis-aligned partition" and "smooth non-linear". Adding "smooth linear" makes the comparison
   interpretable: Test 3 already shows LR and the tree disagreeing in *both* directions
   (LR wins on two, inverts on three), which is exactly the kind of structure the map should capture.
4. **It costs almost nothing** — seconds to train, no architecture search, no QAT complexity.

**Cost:** roughly half a day in Phase 1. **Add it to the Gate 2 sweep**, not after.

---

## 8. Artifacts

| File | Contents |
|---|---|
| `frozen/` **v2.0-2026-08-23** | Corrected datasets — 8 source pools, 8 target pools, manifest with hashes |
| `scripts/rebuild_ton23.py` | Rebuilds TON_IoT from all 23 shards per Rule 2, prints Rule 8 coverage |
| `scripts/rerun_matrix_v2.py` | Re-freeze + full 50-direction matrix, RF / DT / NN |
| `scripts/diagnose_failures.py` | The four diagnostic tests in §5 |
| `scripts/nn_recipe_test.py` | Test 4 — architecture and early-stopping sensitivity |
| `scripts/results_matrix_v2.json` · `results_diagnosis.json` · `results_nnfix.json` | Raw numbers |
| `evidence/failure_diagnosis.html` | This document as a browsable page |

---

## 9. Action items

| # | Action | Owner | When |
|---|---|---|---|
| 1 | Plan against **6** directions, not 5 or 9 | B, C | now |
| 2 | **Add logistic regression** as a third model family in Phase 1 | B | week 2 |
| 3 | Gate 2: Keras MLP + architecture sweep + ≥5 seeds + LR; freeze the population | B | end week 3 |
| 4 | Treat `Bot-IoT → TON_IoT` and `UNSW-NB15 → NF-ToN-IoT` as fragile (NN ROC 0.563 / 0.557) — watch them at Gate 2 | B | week 3 |
| 5 | Downgrade Rule 9 in `06` from "predictor" to "cheap warning flag" pending rework | A | week 1 |
| 6 | Any paper draft must cite v2.0 figures; `04` and `05` are historical | all | ongoing |
