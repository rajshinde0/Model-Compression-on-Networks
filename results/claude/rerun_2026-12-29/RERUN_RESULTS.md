# Claude results, second run: everything tested again

Run on 28 and 29 Dec 2026, from a fresh copy of the public GitHub repo (commit c5fcb84, frozen data v2.1).
Your paper, recorded results, repo and my first set of results were not changed.
Updated later on 29 Dec with two points found by comparing with ChatGPT. See `COMPARISON_WITH_CHATGPT.md`.

**Working on the ChatGPT double check? Do not open this folder until your own numbers are written down.**

## Short version

Your recorded numbers are real. I could reproduce them. The weak spot is that **the whole study uses one train/test split
(seed 11)**, and that split turned out to be unusual for the decision trees trained on Bot-IoT. Your paper already lists
"varying the data split seed" as future work. I did that here, and it changes the security conclusions.

| Finding | After the second run | Confidence |
|---|---|---|
| Your recorded results can be reproduced | Yes. All tree and logistic regression accuracy records match exactly. Networks differ slightly, with the same conclusions | certain |
| Broken `duration` values in the NF data | Confirmed again | certain |
| 4 valid transfer directions | Holds | certain |
| The compression penalty on accuracy is narrow | Holds. The widening that survives is about 1 F1 point, and only in trees | likely |
| Pruning takes Bot-IoT trees from 0.4% to 100% evadable | Often, not always. See section 1 | certain |
| Compression hurts the model's own network more ("7 of 7") | Does not hold as a general rule | certain |
| MLP is easier to evade than the decision tree | Not shown. It depends on the split | likely |
| Logistic regression is the hardest to evade | Holds in every split tested | certain |
| 16-query attacker gains +0.391 on average, +0.743 at most | Overstated. A fair comparison gives +0.156 on average | certain |

## 1. One split carried the security story

I kept your training, pruning and attack code and changed only the split seed (seeds 0 to 19). The table shows how many
detected attacks can be made to evade the tree trained on Bot-IoT.

| Bot-IoT decision tree | Your split (11) | Average of the 19 other splits | Lowest to highest |
|---|---|---|---|
| Own network, not pruned | 0.1% (9.3% in the paper, over 3 model seeds) | 84.4% | 33.5% to 95.1% |
| IoT-23, not pruned | 0.4% | 23.6% | 0.1% to 88.8% |
| Own network, pruned at 0.6 | 100% | 98.9% | 87.2% to 100% |
| IoT-23, pruned at 0.6 | 100% | 84.2% | 0.1% to 100% |

- **What survives:** pruning usually removes the tree's protection. In 16 of the 19 other splits the pruned tree is 100% evadable on IoT-23.
- **What does not:** the clean jump from under 1% to 100% happens in 11 of those 19. In 5 the tree was already about 89% evadable before pruning, and in 3 pruning never breaks it.
- **The "starkest example" in the paper** (own network 9.3% to 64.9%, IoT-23 stays at 0.4%) appears in only 1 of the 19 other splits. In 15 of all 20 splits, pruning at 0.4 leaves the own network's figure unchanged.
- **It also depends on the alarm threshold.** These figures use 0.5. With a calibrated threshold, pruning at 0.6 makes the tree over 95% evadable on IoT-23 in only 3 of 20 splits. At 0.8 it is 17 of 20 with either threshold.
- **"Own network hurt more" reverses here.** Averaged over 20 splits, pruning at 0.6 raises evasion by 19 points on the own network and 63 points on IoT-23.

A second program that I wrote from scratch, with its own random splits, shows the same pattern. The unpruned tree averages 89%
evadable on its own network, and pruning at 0.6 reaches 100% on IoT-23 in 17 of 20 splits.

## 2. Which model is easiest to evade?

Share of detected attacks that can evade, before compression, averaged over the 7 test pools:

| Model | Paper | Original data | Duration removed | Duration repaired |
|---|---|---|---|---|
| Logistic regression (20 splits) | 28.4% | 28.4% | 5.0% | 29.0% |
| Decision tree (20 splits) | 47.8% | 65.4% (46 to 86) | 74.3% (56 to 94) | 72.7% (55 to 91) |
| MLP (128,64,32) (10 splits) | 69.5% | 68.5% (37 to 95) | 85.8% (54 to 99.5) | 68.3% (32 to 95) |

Your split gives the lowest tree figure of all 20. On the original data the tree is easier to evade than the MLP in 5 of 10 splits.
The paper's central result relies on its recommended model being the easiest to evade. That is not supported as written.

## 3. The 16-query attacker

The published +0.391 compares the **highest** 16-query result across all pools and seeds with the **average** result without queries.
That makes the gain look bigger. Comparing the same model on the same pool, with both attackers at their best budget:

| Data | Without queries | With 16 queries | Fair average gain | Paper's formula |
|---|---|---|---|---|
| Your recorded results | 63.7% | 79.4% | +0.156 | +0.391 |
| My rerun, original data | 63.7% | 79.4% | +0.156 | +0.393 |
| NF only, duration removed | 82.9% | 91.8% | +0.090 | +0.212 |
| NF only, duration repaired | 72.7% | 95.8% | +0.232 | +0.261 |

The attacker still gains, so the warning in the paper is right. The size is not. The largest average gain in any of the 22 groups is +0.309, not +0.743.

## 4. Accuracy: did pruning widen the gap?

Positive means pruning widened the gap between the own network and the unseen one. `*` means the effect is clear of noise.
The brackets show how many of 20 splits widened.

| Decision tree case | Data | One split (first run) | Your code, 20 splits | My own code, 20 splits |
|---|---|---|---|---|
| NF-BoT-IoT to NF-ToN-IoT, 0.4 | original | +0.019* | +0.013 (18) | +0.017* (20) |
| | removed | +0.009* | +0.008* (17) | +0.008* (18) |
| | repaired | -0.001 | +0.006 (13) | +0.011* (15) |
| NF-BoT-IoT to NF-ToN-IoT, 0.6 | original | +0.028* | +0.014 (18) | +0.023* (19) |
| | removed | +0.005 | +0.010* (18) | +0.011* (18) |
| | repaired | +0.008 | +0.008 (17) | +0.014* (18) |
| NF-BoT-IoT to NF-ToN-IoT, 0.8 | original | +0.023* | +0.006 (17) | +0.016* (18) |
| | removed | -0.005 | -0.088* (3) | -0.057 (7) |
| | repaired | -0.002 | -0.002 (8) | +0.010 (13) |
| NF-ToN-IoT to NF-CIC2018, 0.8 | original | +0.011* | +0.019* (18) | +0.026 (17) |
| | removed | -0.020* | -0.026* (3) | -0.030* (0) |
| | repaired | +0.012* | +0.028* (18) | +0.033* (18) |

- **0.4 and 0.6 on NF-BoT-IoT to NF-ToN-IoT:** a small widening of about 1 F1 point is likely real under both repairs. That is roughly half of what the paper reports.
- **The two 0.8 cases:** the direction depends on which repair you use, so they should not be claimed.
- **NF-ToN-IoT to NF-CIC2018 at 0.4 and 0.6:** pruning narrowed the gap in all three versions of the data, by 0.6 to 2.6 points with your code, where it is clear every time. With mine it is clear only with duration removed.
- **Bot-IoT at 0.6 and 0.8:** pruning narrowed the gap clearly. This is not good news, because it happens when own-network F1 falls (0.94 to 0.66 at 0.8).
- **Neural networks:** no clear widening in 5 splits with my own code on either repair. One case clearly narrowed.

## 5. Corrections to my first run

I got two things wrong or too strong in `RESULTS.md`:

1. I said the Bot-IoT pruning result **holds**, because it uses no NF data. I had not checked other splits. It holds only as "often", as section 1 shows.
2. I said **none** of the 4 widened cases survives. Two of them probably do, at about half the size.

I also said that the only large "own network hurt more" effect left was Bot-IoT to IoT-23 at 0.4. That one was mostly a product of the split.

## 6. What was repeated, and how well it matched

| Check | Result |
|---|---|
| Rebuilding both repaired datasets | Identical to my first run |
| Retraining on both repaired datasets | 2,304 of 2,304 records identical to my first run |
| Original data, trees and logistic regression | 147 of 147 accuracy records and 66 of 66 baseline rows identical to yours |
| Original data, neural networks | Not identical. Average difference 0.002 to 0.041 F1 by technique, and up to 0.64 for one pruned model. All 27 published established effects appear again |
| Smaller comparison networks (skipped last time) | 130 of 130 rows trained again. The averages match within 0.02 F1 |
| Evasion without queries | 14,277 of 14,278 rates identical. The other differs by 0.00004 |
| Evasion with 16 queries | Averages match. Single records differ, because the random draws differ |
| Margin results | 4,103 of 5,192 identical, and the rest are within 0.04 |
| Numbers typed in the paper | Your own checker passes 37 of 37. It does not cover 11 others |

The neural network differences probably come from a different processor and operating system.

## 7. What I would change in the paper

These are suggestions only. I changed nothing.

1. Report averages over many splits. This is the most important fix.
2. Say pruning **often** removes a tree's protection, and give the range.
3. Remove "the cross-network direction reverses", "7 of 7" and the 9.3% to 64.9% example.
4. Keep "logistic regression is hardest to evade". Remove the claim that the MLP is the easiest.
5. Replace +0.391 and +0.743 with +0.156 and +0.309.
6. Repair or remove `duration` in the NF data, and say so.

## 8. Where I could be wrong

- Both duration repairs are choices. Removing it makes many rows identical, and deleting those changes the attack share (NF-BoT-IoT goes from 73% to 48%). Some differences may come from that.
- Own-network F1 on Bot-IoT rests on only 10 benign rows out of 15,000, so it is fragile.
- For the networks, the split and model seeds changed together, and I ran 10 splits instead of 20.
- The project's security tables drop one of the two unseen networks for Bot-IoT. With both kept, "7 of 7" becomes 9 of 9 on your split, 6 of 8 with duration removed and 8 of 9 with it repaired. My split tests kept both.
- The calibrated rows for trees and logistic regression in `rerun_security_cells.csv` really use 0.5, because the project never stored their thresholds.
- Random splits overlap, so I widened the noise estimate (Nadeau-Bengio correction). It is still an approximation.
- My own code still uses scikit-learn to grow the trees, and the same frozen data.

**Not repeated:** the Raspberry Pi measurements, which need the Pi, and the first screening of the raw datasets, which were deleted.

## Files

- `rerun_accuracy_cells.csv`: all 116 accuracy cells, published and rerun
- `rerun_security_cells.csv`: NF security cells ("drop" is duration removed, "mag" is duration repaired). Identical to the first run
- `rerun_splits_summary.csv`, `rerun_splits_every_split.csv`, `rerun_splits_family_ranking.csv`: the split tests with your code
- `rerun_independent_check.csv`: the results from my own code
- `rerun_query_gain.csv`: the 16-query comparison
- `rerun_comparison_networks.csv`: the smaller networks
- `rerun_gap_all_targets.csv`: the security gaps with both Bot-IoT networks kept
- `rerun_calibrated_threshold_bot_iot.csv`: the Bot-IoT tree at both thresholds, for 20 splits
- `COMPARISON_WITH_CHATGPT.md`: how the two reviews compare
- `logs/` and `scripts/`: raw output and the scripts. Their paths point at my cloud machine, so they need editing before they run elsewhere
