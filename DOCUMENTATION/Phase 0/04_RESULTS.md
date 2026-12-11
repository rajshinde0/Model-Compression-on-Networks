# 04 — Gate 1 Results

**Last updated:** 16 Aug 2026
**Version:** v3 — FINAL. Corrected evaluation protocol, three dataset pairs.
Supersedes v1 (Ground Truth stand-in) and v2 (deduplicated test sets).

Charts: `evidence/gate1_evidence_v3.html`

---

## 0. Headline

**One transfer direction works, out of six tested.**

| Source → Target | Model | Cross macro-F1 | Trivial baseline | ROC-AUC | Verdict |
|---|---|---|---|---|---|
| **Bot-IoT → TON_IoT** | RandomForest | **0.6568 ± 0.0028** | 0.4649 | 0.8097 | ✅ **PASS (+0.19)** |
| **Bot-IoT → TON_IoT** | DecisionTree | **0.6351 ± 0.0004** | 0.4649 | 0.6122 | ✅ **PASS (+0.17)** |
| TON_IoT → Bot-IoT | RandomForest | 0.3099 ± 0.0016 | 0.5000 | 0.5078 | ❌ below baseline |
| TON_IoT → Bot-IoT | DecisionTree | 0.3103 ± 0.0000 | 0.5000 | 0.6676 | ❌ below baseline |
| TON_IoT → IoT-23 | RandomForest | 0.1839 | 0.4691 | **0.2417** | ❌ inverted |
| IoT-23 → TON_IoT | RandomForest | 0.1457 | 0.4648 | 0.7801 | ❌ below baseline |
| TON_IoT → UNSW-NB15 | RandomForest | 0.3659 | 0.3899 | **0.3174** | ❌ inverted |
| UNSW-NB15 → TON_IoT | RandomForest | 0.2209 | 0.4648 | **0.2686** | ❌ inverted |

Every figure uses the **natural (non-deduplicated) target distribution** — see §1.

### The pattern across all three pairings

| | Bot-IoT | IoT-23 | UNSW-NB15 |
|---|---|---|---|
| **TON_IoT as source** | 0.3099 ❌ | 0.1839 ❌ | 0.3659 ❌ |
| **TON_IoT as target** | **0.6568 ✅** | 0.1457 ❌ | 0.2209 ❌ |

**TON_IoT has never transferred as a source — zero of three pairings, six model runs.** The mechanism
is consistent across all three: TON_IoT's attacks are high-volume (packet-count AUC 0.74) while every
other dataset's attacks are low-volume (AUC 0.24–0.30). A TON_IoT-trained detector learns "large flow
= attack", which is wrong in every other testbed. Three failures, three distinct mechanisms:

1. **Bot-IoT** — benign class absent (477 rows, 0.013%). §3.
2. **IoT-23** — connection-state semantics inverted. §4.
3. **UNSW-NB15** — flow-volume direction inverted. §4b.

---

## 1. Protocol correction (v2 → v3)

v2 deduplicated the *target* test set as well as the training set. That was wrong.
Deduplication prevents leakage across a **same-network** train/test split. In cross-network
evaluation the two datasets are disjoint, so there is no leakage to prevent — and deduplicating the
target destroys its class balance and massively upweights rare flows.

The effect is proportional to each dataset's duplicate rate:

| Dataset | Duplicate rate | v2 (dedup target) | v3 (natural target) | Change |
|---|---|---|---|---|
| Bot-IoT → TON_IoT (RF) | TON_IoT 61% | 0.7201 | **0.6568** | −0.063 |
| Bot-IoT → TON_IoT (DT) | TON_IoT 61% | 0.4885 | **0.6351** | +0.147 |
| TON_IoT → Bot-IoT (RF) | Bot-IoT 82% | 0.4007 | **0.3099** | −0.091 |
| TON_IoT → IoT-23 (RF) | IoT-23 95% | 0.4950 | **0.1839** | **−0.311** |

**Rule going forward:** deduplicate the training set; never the cross-network target. Recorded in `06`.

Note the DecisionTree in the surviving direction *improved* under the correction and now clears the
baseline comfortably, where under v2 it was marginal (+0.011). **Both model families now pass.**

---

## 2. The surviving result in detail

**Bot-IoT → TON_IoT, RandomForest, natural target (300,000 TON_IoT rows, 39,388 benign)**

```
              precision    recall  f1-score   support
   benign         0.672     0.264     0.380     39,388
   attack         0.898     0.981     0.938    260,612
   macro avg      0.785     0.622     0.659    300,000
```

Confusion matrix (rows = true 0/1, cols = predicted 0/1): `[[10415, 28973], [5079, 255533]]`

| Quantity | Value |
|---|---|
| macro-F1 | **0.6585** |
| 95% bootstrap CI (1,000 resamples) | [0.6558, 0.6613] |
| **CI width** | **0.0055** |
| ROC-AUC | 0.8097 |
| Trivial baseline | 0.4649 |
| Oracle-tuned threshold (cheating ceiling) | 0.7345 |
| Oracle-tuned **inverted** | 0.4595 |
| Same-network Bot-IoT reference | 0.9603 |
| **Generalization gap** | **0.3035** |

Three things make this usable for Phase 3:

1. **CI width 0.0055.** Compression effects above ~0.01 macro-F1 are resolvable. The v1 resolution
   worry is fully closed.
2. **Oracle-inverted (0.4595) is *below* the honest score (0.6585).** The model's ranking is
   correctly oriented — genuine transferred signal, not a coin flip. Contrast IoT-23 in §4.
3. **Gap 0.3035** with same-network at 0.9603 — a wide, stable margin for compression to erode.

---

## 3. Why TON_IoT → Bot-IoT fails

Bot-IoT's benign class is 477 rows in 3,668,522 (0.013%). In a natural 300,000-row test sample that
is **41 benign rows**. macro-F1 averages benign-F1 and attack-F1; benign-F1 cannot rise meaningfully
when the class is 0.014% of the data, so macro-F1 is pinned below the trivial baseline regardless of
model quality. ROC-AUC 0.5078 confirms there is essentially no ranking signal either.

Verified in v2 by oracle threshold tuning (0.4031, still below the 0.4998 baseline). This is a
property of the dataset, not of the model, features, or compression level. Adding rows does not help
— the full ~73M-row Bot-IoT release is 0.013% benign too.

---

## 4. Why IoT-23 fails — concept shift

IoT-23 was evaluated because it shares TON_IoT's exact Zeek `conn.log` schema, giving **11 aligned
features** instead of 6, with `conn_state` matching code-for-code (all 13 Zeek states present in
both, no crosswalk needed). It should have been the better pair. It is worse.

**TON_IoT → IoT-23: macro-F1 0.1839, ROC-AUC 0.2417.**

ROC-AUC below 0.5 means the ranking is *inverted* — the model systematically scores IoT-23's attacks
as more benign than IoT-23's benign traffic. Confirmed directly: oracle-tuning with **inverted**
predictions reaches **0.6972**, versus 0.5057 with correct orientation.

The mechanism is visible in the label distribution per connection state:

| `conn_state` | TON_IoT % attack | IoT-23 % attack | |
|---|---|---|---|
| `S0` (no reply) | 86.1 | 87.6 | agrees |
| `OTH` | 32.6 | **97.7** | **inverted** |
| `SF` (completed) | 93.7 | **38.4** | **inverted** |
| `REJ` (rejected) | **100.0** | **32.2** | **inverted** |
| `S3` | 99.9 | 63.8 | partial |

TON_IoT's attacks are password brute-force, injection and XSS — they complete TCP handshakes, so a
completed connection (`SF`) is 94% attack. IoT-23's attacks are horizontal port scans that never
complete, so `SF` is 62% *benign* — it is a device working normally. `REJ` inverts even harder.

This is **concept shift** (P(y│x) differs between datasets), not covariate shift (P(x) differs).
Feature alignment, more data and better models address covariate shift. None of them address this.

**A cautionary note for the write-up:** an earlier run using only 4 IoT-23 malware captures gave
0.8520 for this direction. Those captures were ~99% C&C traffic, which behaves like TON_IoT's
backdoor/injection. Once the full taxonomy entered (1.33M `PartOfAHorizontalPortScan`, 298k `DDoS`,
479k `Okiru`), the conflict surfaced and the score collapsed. **Attack-type coverage must be checked
before any transfer number is trusted.**

---

## 4b. Why UNSW-NB15 fails — volume-direction inversion

UNSW-NB15 (Moustafa & Slay, UNSW Canberra Cyber Range — **the same lab as both other datasets**) was
screened as the last two-way candidate: 87% normal in the full release, 7 aligned features, one more
than Bot-IoT. The concept-shift screen (`06` Rule 9) flagged it before any model was trained — 3 of 7
features opposite, against 1 of 6 for the Bot-IoT pair that does transfer:

| Feature | TON_IoT AUC | UNSW-NB15 AUC | |
|---|---|---|---|
| `duration` | 0.6253 | 0.3458 | **OPPOSITE** |
| `src_pkts` | 0.7374 | 0.2989 | **OPPOSITE** |
| `dst_pkts` | 0.7106 | 0.2350 | **OPPOSITE** |
| `src_bytes` | 0.5056 | 0.2971 | weak |
| `dst_bytes` | 0.5474 | 0.2331 | weak |
| `proto` | 0.7216 | 0.7452 | same |
| `service` | 0.6933 | 0.6571 | same |

Three of seven point opposite ways. TON_IoT's attacks are floods and scans — high packet counts.
UNSW-NB15's are Exploits, Generic and Fuzzers — short single-shot probes against a background of
large legitimate transfers. Transfer: 0.3659 / 0.2209, both ROC-AUCs below 0.5. Same-network is
healthy (0.98 / 0.89), so both datasets are individually fine. Domain AUC 1.0000.

**Caveat:** the curated split files were used (257,673 rows, 36% normal) rather than the natural
2.54M-row release (87% normal). This does not change the conclusion — ROC-AUC is prevalence-
independent, and an inverted AUC cannot be corrected by rebalancing.

## 4c. Evaluation designs tested and rejected on existing data

Before rejecting two-way, four alternative designs were tried with no new downloads:

| Design | Result | Why rejected |
|---|---|---|
| TON→Bot on a **class-balanced** Bot-IoT test set (477 benign + 477 attacks) | macro-F1 **0.7001** vs 0.3333 baseline | ROC-AUC only **0.5275**; attack recall 0.47. Score distribution is bimodal — ~half of Bot-IoT's attacks rank *below* its benign traffic. A threshold artifact on a near-random ranking. |
| Same at 1:2 and 1:5 | 0.6426 / 0.5231 | Same AUC problem; n = 1,431 / 2,862 |
| TON→Bot on **matched concepts** {Normal, DoS, DDoS, Scanning} | 0.2209 natural / 0.5411 balanced | ROC-AUC 0.4543 — below chance |
| TON↔IoT-23 at 6, 8, 10 and 11 features | all fail both directions | Dropping `conn_state` does not remove the inversion |

The balanced-set design is worth knowing about: it *technically* clears the baseline, and a less
careful analysis would report 0.70 as a working second direction. Always report ROC-AUC alongside
macro-F1 so a threshold artifact cannot masquerade as transfer.

## 5. Domain separability is not the diagnostic

| Pair | Domain AUC (all vs all) | Benign-only control | Cross macro-F1 |
|---|---|---|---|
| TON_IoT vs Bot-IoT | 0.9999 | 0.9923 | 0.3099 / 0.6568 |
| TON_IoT vs IoT-23 | 0.9993 | 0.9990 | 0.1839 / 0.1457 |
| TON_IoT vs UNSW-NB15 | 1.0000 | — | 0.3659 / 0.2209 |

Both pairs are essentially perfectly separable by a classifier using only the shared features — yet
one transfers usefully and the other inverts. **Domain AUC measures covariate shift; it does not
predict transferability.** Earlier drafts of this document treated a domain AUC near 1.0 as
disqualifying. That was wrong and has been corrected here and in `05`.

Adding five features (6 → 11) moved domain AUC by 0.001 while changing transfer by 0.14 in the
IoT-23 pair. The two quantities are close to independent.

---

## 6. Sample sizes and provenance

| Dataset | Source | Raw rows | Dedup rows | Benign (dedup) |
|---|---|---|---|---|
| TON_IoT | USNW shards 1+12 + Kaggle split | 2,211,043 | 869,785 (60.7% dup) | 66,976 (7.70%) |
| Bot-IoT | all four `Full5pc_*.csv` | 3,668,522 | 664,192 (81.9% dup) | 406 (0.061%) |
| IoT-23 | 19 malware + 3 benign captures, systematically sampled | 2,426,970 | 120,473 (95.0% dup) | 34,888 (28.96%) |

**IoT-23 sampling:** 160,323,000 source rows reduced to 2,426,970 by keeping every *n*-th data line
per capture, *n* chosen to target ~25 MB each (n = 1 for small captures, up to n = 415 for
`malware-39-1`). Per-capture rates recorded in `Datasets\IOT_23\sampled\_sampling_manifest.csv`.
Sampling is systematic, not random — a stated limitation. Capture `43-1` (67M+ flows) was excluded.

**Limitations.** TON_IoT is drawn from 2 of 23 shards plus the Kaggle split, so its attack mix is not
the full dataset's; the matched-type domain controls hold regardless. IoT-23's per-capture sampling
rates differ, so the combined set over-represents small captures — acceptable for a feasibility test,
not for a final training corpus.

---

## Appendix — superseded results

Kept for the audit trail. **Do not cite.**

| Result | v1 (Ground Truth) | v2 (dedup target) | **v3 (final)** |
|---|---|---|---|
| Bot-IoT → TON_IoT, RF | 0.6688 | 0.7201 | **0.6568** |
| Bot-IoT → TON_IoT, DT | 0.7334 | 0.4885 | **0.6351** |
| TON_IoT → Bot-IoT, RF | 0.7241 | 0.4007 | **0.3099** |
| TON_IoT → IoT-23, RF | — | 0.8520 (4 captures) / 0.4950 | **0.1839** |

Three sources of error, all now closed: an unrepresentative Bot-IoT stand-in (v1), a deduplicated
target (v2), and an unrepresentative IoT-23 capture selection (interim).
