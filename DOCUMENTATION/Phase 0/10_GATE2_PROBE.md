# 10 — Gate 2 Probe: does the neural network hold the nine directions?

**Date:** 23 Aug 2026
**Status:** ⚠️ **FIGURES SUPERSEDED BY `11_CORRECTION_AND_FAILURE_DIAGNOSIS.md`.**
> Built on `frozen/` **v1.0**, whose TON_IoT pool violated Rule 2 (2 of 23 shards + the Kaggle
> derivative; benign fraction overstated 3.7×). Every TON_IoT number below is wrong. On the corrected
> v2.0 data the population is **6, not 5** — `Bot-IoT → TON_IoT` passes under the NN after all — and
> the three remaining failures split into two distinct mechanisms. **Read `11` instead.** This file is
> retained for the audit trail; its *method* section (§5) is still accurate.

**Original status:** ⚠️ **PROBE RESULT — the risk flagged in `09` §2 Condition 1 is real and material.**
**This is not Gate 2 itself.** It is a cheap early read using sklearn's MLPClassifier. Gate 2 proper
must be run in Phase 1 with the Keras → TFLite model that actually deploys to the Pi. See §6.

---

## 1. Headline

**Only 5 of the 9 transfer directions survive both model families.**

| | Count |
|---|---|
| Directions passing under RandomForest / DecisionTree | 9 |
| Directions passing under the small neural network | 6 |
| **Passing under BOTH — the intersection** | **5** |
| Lost: passed under trees, fails under NN | 4 |
| New: failed under trees, passes under NN | 1 |

**The single most important loss is `Bot-IoT → TON_IoT`** — the direction that was the entire
recommendation in `05` and half of Option A. Under the NN it scores macro-F1 0.5950 against a 0.4649
baseline, which looks like a pass, but its ROC-AUC is **0.5326** — the ranking is essentially random
and the margin is a threshold artifact. `06` Rule 6 catches it. Without the ROC-AUC requirement it
would have been reported as a pass.

Had the guide chosen Option A, this probe would have removed one of its two targets.

---

## 2. The three groups

### Survive Gate 2 — pass under trees AND the neural network (5)

| Source → Target | Tree macro-F1 | NN macro-F1 | NN margin | NN ROC-AUC | NN seed std |
|---|---|---|---|---|---|
| NF-ToN-IoT → NF-CIC2018 | 0.6556 | 0.6463 | +0.1782 | 0.807 | 0.0237 |
| NF-BoT-IoT → NF-ToN-IoT | 0.6118 | 0.5450 | +0.1547 | 0.631 | 0.0123 |
| NF-BoT-IoT → NF-CIC2018 | 0.5201 | 0.5534 | +0.0852 | 0.769 | 0.0073 |
| UNSW-NB15 → NF-ToN-IoT | 0.4764 | 0.4563 | +0.0661 | 0.557 | 0.0186 |
| Bot-IoT → IoT-23 | 0.7302 | 0.5142 | +0.0452 | 0.760 | 0.0001 |

### Lost — passed under trees, fails under the neural network (4)

| Source → Target | Tree result | NN macro-F1 | NN ROC-AUC | NN verdict |
|---|---|---|---|---|
| **Bot-IoT → TON_IoT** | 0.7097 PASS(both) | 0.5950 | **0.533** | FAIL — margin without ranking |
| UNSW-NB15 → NF-CIC2018 | 0.7579 PASS(rf) | 0.4023 | 0.531 | FAIL |
| IoT-23 → NF-CIC2018 | 0.7044 PASS(dt) | 0.4699 | **0.132** | INVERTED |
| TON_IoT → NF-CIC2018 | 0.5937 PASS(rf) | 0.4388 | **0.323** | INVERTED |

Three of the four were already single-family passes under trees (RF-only or DT-only). Only
`Bot-IoT → TON_IoT` passed with both tree families and still fails the NN — which is why it is the
notable one.

### New — failed under trees, passes under the neural network (1)

| Source → Target | Tree result | NN macro-F1 | NN margin | NN ROC-AUC |
|---|---|---|---|---|
| NF-BoT-IoT → NF-UNSW | 0.3608 INVERTED | 0.5917 | +0.1019 | 0.723 |

Under trees this direction inverts. Under the NN it transfers. Transferability is not a property of
the dataset pair alone — it is a property of the (pair, model family) combination. This single row is
worth a paragraph in the paper.

---

## 3. The disambiguating check — is the NN just a weaker model?

This was the obvious objection to the result above, so it was tested directly. If the NN simply
underfits this six-feature space, its transfer failures would say nothing about transfer.

**Same-network held-out performance, identical splits (Rule 3a: dedup then split, 80/20, seed 11):**

| Dataset | RF macro-F1 | NN macro-F1 | NN ROC-AUC | RF − NN |
|---|---|---|---|---|
| TON_IoT | 0.9831 | 0.9076 | 0.9944 | +0.0755 |
| Bot-IoT | 0.8773 | 0.7712 | 1.0000 | +0.1060 |
| IoT-23 | 0.9375 | 0.9292 | 0.9731 | +0.0082 |
| UNSW-NB15 | 0.8894 | 0.8508 | 0.9430 | +0.0386 |
| NF-ToN-IoT | 0.9071 | 0.8565 | 0.9564 | +0.0506 |
| NF-BoT-IoT | 0.9444 | 0.9292 | 0.9960 | +0.0152 |
| NF-UNSW | 0.9071 | 0.8695 | 0.9535 | +0.0376 |
| NF-CIC2018 | 0.9831 | 0.9717 | 0.9914 | +0.0114 |
| **Mean** | | | | **+0.0429** |

**The neural network is not weak.** It trails the forest by a mean of 0.043 macro-F1 on its own
network, with ROC-AUC at or above 0.943 everywhere. It learns the source distribution nearly as well
as the forest does. What it does not do is carry that solution to another network.

**The stability contrast is sharper than the accuracy contrast:**

| | NN seed-to-seed std |
|---|---|
| Same-network | **0.0034** |
| Cross-network | **0.0467** |
| **Ratio** | **14×** |

Same-network, the NN is essentially deterministic across seeds. Cross-network, individual directions
reach std 0.20–0.29 (e.g. UNSW-NB15 → IoT-23 at 0.2278, NF-CIC2018 → IoT-23 at 0.2928) — different
random initialisations of the same architecture on the same data land on solutions that generalize
completely differently.

**This is a finding, and it arrives before compression is applied at all.** Two models that are
equally good on their own network are not equally good off it, and the neural network's
cross-network behaviour is not even stable with respect to its own initialisation.

---

## 4. What this does to Option B's study population

| | Directions | Panel 1 (IoT targets) | Panel 2 (NF-CIC2018) |
|---|---|---|---|
| As scoped in `09` | 9 | 4 | 5 |
| **After this probe** | **5** | **3** | **2** |
| If the new NN-only direction is admitted | 6 | 4 | 2 |

The panel split from `09` §2 Condition 2 survives and gets *healthier* — the NF-CIC2018 concentration
drops from 5-of-9 to 2-of-5. The concern that motivated the split is materially reduced, though the
split should still be kept: it costs nothing and it is already pre-registered.

**Five directions is still a panel study.** It is thinner than nine, but it is five directions across
four distinct sources and three distinct targets, and every one of them is now verified under two
genuinely different function classes rather than two flavours of tree. That is a stronger foundation
than nine directions where a third were single-family artifacts.

---

## 5. Method — exactly what was run

Identical data, splits and seeds to `scripts/full8_matrix.py`, so the two matrices are directly
comparable row by row.

- **Data:** the frozen v1.0 aligned datasets (`frozen/`, see `MANIFEST.json`). Source pools
  deduplicated (Rule 3a), target pools natural and untouched (Rule 3b).
- **Features:** the same six. For the NN, `proto` is **one-hot** (4 dims) rather than ordinal — an
  ordinal code 0–3 is meaningless to an MLP, though trees handle it fine — and the five numeric
  features get `log1p` (they are heavy-tailed byte and packet counts).
- **Scaling:** `StandardScaler` **fit on the source training pool only**, then applied unchanged to
  the target. Fitting the scaler on the target would leak the target distribution into the model and
  is not a legitimate cross-network evaluation. *(This is a new rule — see §7.)*
- **Class balance:** `MLPClassifier` has no `class_weight`, so the minority class is oversampled with
  replacement to parity, mirroring the `class_weight='balanced'` the trees used.
- **Architecture:** MLP, hidden layers (32, 16), ReLU, Adam, `max_iter=120`, early stopping with
  `n_iter_no_change=8`. Deliberately small — it has to fit on a Raspberry Pi.
- **Seeds:** 0, 1, 2 (model). Sampling seed 7, split seed 11.
- **Verdict rule:** PASS requires macro-F1 > baseline + 0.02 **and** ROC-AUC > 0.55. Same rule as the
  tree matrix.
- **Efficiency:** one model trained per *source*, evaluated against every target. 8 sources × 3 seeds
  = 24 fits covers all 50 valid directions. Whole run: 339 s.

**Artifacts:** `scripts/gate2_probe.py`, `scripts/samenet_check.py`,
`scripts/results_nn_probe.json`, `scripts/results_samenet.json`,
`evidence/gate2_probe.html`, `frozen/` (16 parquet + manifest).

---

## 6. Why this is a probe and not Gate 2

Four reasons this must be re-run in Phase 1 before the study population is frozen:

1. **Wrong toolchain.** This used sklearn's `MLPClassifier`. The Pi path is Keras → TFLite, and
   Phase 2 needs QAT, which sklearn cannot do at all. Different optimiser defaults, different
   initialisation, different regularisation.
2. **No architecture search.** (32, 16) was chosen, not tuned. A wider or deeper net, or different
   regularisation, may recover some of the four lost directions. **Do not report "the NN loses four
   directions" as a finding until an architecture sweep has been run** — right now it is
   "*this* NN loses four directions," which is a weaker claim.
3. **Three seeds is too few given the instability.** Cross-network std reaches 0.29. With variance
   that large, three seeds cannot separate a real failure from an unlucky draw. Use 5 minimum, and
   report the seed spread, not just the mean.
4. **Early stopping may under-train.** `n_iter_no_change=8` on an oversampled set stops quickly;
   worth confirming against a fixed-epoch run.

**None of these reasons make the direction of the result likely to reverse.** The same-network
evidence in §3 shows the network is competent, and a 14× stability gap between same- and
cross-network is not an artifact of a slightly undersized hidden layer. Treat 5 as the planning
number and confirm it in Phase 1.

---

## 7. New preprocessing rule to add to `06`

**Rule 11 — fit every preprocessing transform on the SOURCE only.**

```python
sc = StandardScaler().fit(X_source_train)   # correct
X_target_scaled = sc.transform(X_target)     # apply, never re-fit
```

Scalers, encoders, imputers, discretisers — all of them. Fitting on the target, or on source and
target pooled, leaks the target's distribution into the model and turns a cross-network evaluation
into a partially-adapted one. Trees were scale-invariant so Phase 0 never had to state this; the
moment a neural network enters, it becomes load-bearing. This is the same class of error as Rule 3b
(deduplicating the target) and equally silent.

---

## 8. Action items

| # | Action | Owner | When |
|---|---|---|---|
| 1 | Add Rule 11 to `06_PREPROCESSING_CONTRACT.md` | A | done in this pass |
| 2 | Plan Phases 2–5 against **5 directions**, not 9 | B, C | now |
| 3 | Gate 2 proper: Keras MLP + architecture sweep + 5 seeds; freeze the population | B | end week 3 |
| 4 | Decide whether `NF-BoT-IoT → NF-UNSW` (NN-only) joins the panel | B + guide | at Gate 2 |
| 5 | Do not scope the compression zoo until item 3 reports | C | blocked |
| 6 | Report the same-network stability contrast (§3) as a standalone result | D | Phase 5 |
