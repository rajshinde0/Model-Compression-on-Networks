# 03 — Gate 1 Methodology

**Last updated:** 16 Aug 2026

Why each test was run, and what a pass/fail on it means. The numbers themselves are in `04`.

---

## The question Gate 1 has to answer

From `implementation_plan.md`:

> **Pass** if the aligned feature set is meaningful (not a handful of trivial columns) and the
> cross-network result is degraded-but-real.
> **Fail** if the intersection is thin/incoherent or the cross result is random (~50%).

The original Phase 0 plan proposed one test for this: "train a quick throwaway model on one dataset,
test on the other." That is necessary but not sufficient — a transfer score in isolation cannot
distinguish *"the model learned transferable attack structure"* from *"the model applied a lucky
threshold to two non-overlapping distributions."* Five tests were run instead.

---

## Test 1 — Per-feature distribution comparison

**What:** two-sample Kolmogorov–Smirnov statistic and quantile comparison for each of the five
numeric shared features, plus protocol share.

**Why:** the cheapest possible check on whether the "shared feature space" is shared in any
meaningful sense. If the value ranges do not overlap, no model can transfer a threshold learned on
one to the other.

**Reading it:** KS runs 0 (identical distributions) to 1 (no overlap at all).

---

## Test 2 — Domain classifier ⭐

**What:** train a random forest to predict *which dataset a row came from*, using only the six shared
features. Report 5-fold cross-validated ROC-AUC. Balanced by subsampling to equal n per side.

**Why:** this is the decisive test and it is not in the original plan. If a model can identify the
source dataset perfectly, the six features encode the testbed, not the traffic — and any transfer
result is a statement about covariate shift, not about generalization.

**Reading it:** AUC 0.5 = the datasets are indistinguishable (ideal). AUC 1.0 = perfectly separable
(the features are a fingerprint).

### Controls

A high AUC on the full datasets is uninformative on its own — it could simply reflect different
attack mixes. Three controls isolate the testbed effect:

| Control | Holds constant |
|---|---|
| TON_IoT `ddos` only vs Bot-IoT `DDoS` only | attack type |
| TON_IoT `scanning` only vs Bot-IoT `Reconnaissance` only | attack type |
| benign only vs benign only | label |

If AUC stays near 1.0 under these, the separation is the testbed.

### Per-feature variant

The same test using one feature at a time, to identify which column carries the fingerprint.

---

## Test 3 — Trivial baselines ⭐

**What:** score three do-nothing predictors on each test set — always predict attack, coin flip,
stratified random.

**Why:** "better than random" is ambiguous when the classes are 99.9% / 0.1%. A coin flip is not the
right reference; the majority-class predictor is, because it is what a lazy model actually converges
to. **Every cross-network score in `04` is reported against this baseline.** Without it, a macro-F1
of 0.49 looks like "poor but working" when it is in fact worse than useless.

---

## Test 4 — Cross-network transfer probe

**What:** two model families (decision tree depth 8; random forest, 120 trees, min_samples_leaf 5),
`class_weight='balanced'`, 3 seeds each. Four evaluations per model:

1. Train TON_IoT → test held-out TON_IoT (same-network reference)
2. Train TON_IoT → test Bot-IoT (cross)
3. Train Bot-IoT → test held-out Bot-IoT (same-network reference)
4. Train Bot-IoT → test TON_IoT (cross)

Headline metric: **macro-F1**. Reported mean ± std.

**Why two families:** the plan calls for a decision tree and a small neural network. Random forest
was substituted for the NN at this stage as a cheap stand-in with similar capacity characteristics —
Gate 1 does not need the real NN, and using two families guards against a result that is an artifact
of one model's inductive bias. (It turned out to matter: see `04` §5.)

**Why deduplicate first:** both datasets are heavily duplicated (Bot-IoT 81.9%, TON_IoT 61%). If
identical rows land on both sides of a split, the same-network score is inflated by leakage — which
inflates the reported gap, which is the project's headline number. All results deduplicate on the six
features + label **before** splitting.

---

## Test 5 — Is failure a threshold problem? ⭐

**What:** for each cross-network direction, report ROC-AUC (threshold-independent) alongside
macro-F1, then sweep the decision threshold using the **target's own labels** and report the best
macro-F1 achievable.

**Why:** a low macro-F1 can mean two very different things — (a) the model ranks flows correctly but
picked a bad cut-off for the target's class balance, which is a calibration problem and fixable, or
(b) the model cannot rank flows at all, which is not. Distinguishing them decides whether the gate
failure is repairable.

**Important:** oracle threshold tuning is *cheating*. It uses information no deployed system has. It
is reported only as an **upper bound**. If a direction fails even with oracle tuning, no honest method
can rescue it.

---

## Test 6 — Bootstrap confidence intervals

**What:** 1,000–2,000 bootstrap resamples of each cross-network test set; report the 95% percentile
interval on macro-F1.

**Why:** Phase 3 plans to plot gap-versus-compression curves. If the CI width exceeds the effect size
that compression produces (typically < 0.04 macro-F1 for int8 PTQ and moderate pruning), those curves
are noise. This test establishes the measurement floor before anyone spends weeks generating points
that cannot be resolved.

---

## Reproducibility

Scripts in `scripts/`. Seeds 0–2 for the transfer probe; `random_state=42` for distribution sampling
and the domain classifier; `random_state=7` for the TON_IoT subsample. Every number in `04` comes
from one of these scripts.

| Script | Produces |
|---|---|
| `load2.py` | TON_IoT staging + alignment → `ton.parquet`, `kag.parquet` |
| `load_real.py` | Bot-IoT 5% staging + alignment → `bot_real.parquet` |
| `analyze_real.py` | **Tests 1–4 and 6 on the real Bot-IoT — the v2 results** |
| `analyze.py`, `baselines.py`, `boot.py` | v1 versions, run against the Ground Truth sample. **Superseded.** Kept for the audit trail. |
