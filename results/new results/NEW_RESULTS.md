# New results

31 December 2026. These are the current results and the only ones to use. The claims drawn from them are in `NEW_CLAIMS.md`.

- **Main result:** `duration` removed from the NF data. **Side check:** `duration` repaired. Models trained on Bot-IoT are the same in both.
- Every value is an average over 20 train/test splits. Square brackets hold the lowest and highest split. \* marks an established change.
- The numbers are measured, so **(certain)**. Interpretations carry their own tag.
- The large network has layers of 128, 64 and 32 units, the small one 32 and 16. "Own" is the network a model was trained on.

## 1. Uncompressed models

| Model | Direction | F1 on own network | F1 on unseen network [lowest, highest] | ROC-AUC on unseen | Splits passing | Side check: own, unseen, passing |
|---|---|---|---|---|---|---|
| Tree | Bot-IoT to IoT-23 | 0.936 | 0.715 [0.473, 0.731] | 0.657 | 19 of 20 | same |
| Tree | Bot-IoT to TON_IoT | 0.936 | 0.620 [0.494, 0.644] | 0.610 | 19 of 20 | same |
| Tree | NF-BoT-IoT to NF-ToN-IoT | 0.978 | 0.422 [0.407, 0.430] | 0.603 | 18 of 20 | 0.968, 0.582, 20 |
| Tree | NF-ToN-IoT to NF-CIC2018 | 0.825 | 0.571 [0.541, 0.605] | 0.755 | 20 of 20 | 0.825, 0.590, 20 |
| Large network | Bot-IoT to IoT-23 | 0.756 | 0.547 [0.511, 0.737] | 0.677 | 18 of 20 | same |
| Large network | Bot-IoT to TON_IoT | 0.756 | 0.554 [0.525, 0.605] | 0.621 | 18 of 20 | same |
| Large network | NF-BoT-IoT to NF-ToN-IoT | 0.979 | 0.429 [0.406, 0.528] | 0.606 | 14 of 20 | 0.972, 0.555, 20 |
| Large network | NF-ToN-IoT to NF-CIC2018 | 0.849 | 0.570 [0.531, 0.606] | 0.786 | 20 of 20 | 0.873, 0.657, 20 |
| Small network | Bot-IoT to IoT-23 | 0.753 | 0.537 [0.514, 0.737] | 0.691 | 19 of 20 | same |
| Small network | Bot-IoT to TON_IoT | 0.753 | 0.550 [0.530, 0.599] | 0.626 | 19 of 20 | same |
| Small network | NF-BoT-IoT to NF-ToN-IoT | 0.976 | 0.439 [0.410, 0.553] | 0.606 | 18 of 20 | 0.970, 0.525, 15 |
| Small network | NF-ToN-IoT to NF-CIC2018 | 0.819 | 0.546 [0.490, 0.601] | 0.771 | 20 of 20 | 0.850, 0.690, 20 |
| Logistic regression | Bot-IoT to IoT-23 | 0.534 | 0.502 [0.472, 0.512] | 0.617 | 17 of 20 | same |
| Logistic regression | Bot-IoT to TON_IoT | 0.534 | 0.488 [0.479, 0.512] | 0.566 | 2 of 20 | same |
| Logistic regression | NF-BoT-IoT to NF-ToN-IoT | 0.963 | 0.419 [0.419, 0.421] | 0.469 | 0 of 20 | 0.883, 0.396, 0 |
| Logistic regression | NF-ToN-IoT to NF-CIC2018 | 0.716 | 0.579 [0.575, 0.581] | 0.744 | 20 of 20 | 0.704, 0.554, 20 |

All models lose a lot of F1 on a network they have not seen. A split passes when F1 is more than 0.02 above always guessing one class and ROC-AUC is above 0.55.

## 2. int8 after training

| Bot-IoT, average of 20 splits | Uncompressed | int8, random sample | int8, at least 5 benign |
|---|---|---|---|
| Large network (128,64,32): F1 on own network | 0.756 | 0.588 | **0.754** |
| Small network (32,16): F1 on own network | 0.753 | 0.586 | **0.745** |
| Splits where every benign flow is called an attack | 0 | 12 and 12 | **0 and 0** |
| Large: F1 / ROC-AUC on IoT-23 | 0.547 / 0.677 | 0.576 / 0.678 | 0.725 / 0.675 |
| Small: F1 / ROC-AUC on IoT-23 | 0.537 / 0.691 | 0.577 / 0.679 | 0.738 / 0.675 |
| Large: evadable, own network | 90.5% | 22.6% | 90.0% |
| Small: evadable, own network | 95.7% | 22.8% | 91.7% |

![int8](figures/New_int8_old_and_new_recipe_Bot-IoT.png)

**How many benign flows are needed?** Each network was converted with different samples, five random draws per split (200 conversions per row, 40 for none).

| Benign flows in the sample | Broken conversions | F1 falls by more than 0.05 |
|---|---|---|
| 0 | 32 of 40 | 34 of 40 |
| 1 | 2 of 200 | 37 of 200 |
| 2 | 1 of 200 | 34 of 200 |
| 3 | 0 | 30 of 200 |
| **5 (used here)** | **0** | **18 of 200** |
| 10 | 0 | 3 of 200 |
| 20 | 0 | 3 of 200 |
| Plain random sample of 1,000 flows | 28 of 200 | 36 of 200 |

- **5 flows stop the breakdown, but 10 are safer.** 5 was fixed before this check and is used here. Recommend at least 10 in the paper. for the counts.
- **A bigger random sample does not solve it.** Even 1,000 random flows still break 28 of 200 conversions.
- The NF networks already had 36 or more benign flows in every sample, so nothing changes there. Converted files compared byte by byte are identical.


"Random sample" is the original recipe of 200 random flows. It is shown here and in section 3 only because the failure is a finding. Every other result uses the recipe with at least 5 benign flows.

## 3. Pruning networks

| Bot-IoT, F1 on own network | Pruned only | Then int8, random sample | Then int8, at least 5 benign | Broken splits, random and new |
|---|---|---|---|---|
| Large, 0.2 | 0.725 | 0.589 | **0.720** | 11, 0 |
| Large, 0.4 | 0.736 | 0.580 | **0.728** | 12, 0 |
| Large, 0.6 | 0.739 | 0.577 | **0.723** | 12, 0 |
| Large, 0.8 | 0.752 | 0.585 | **0.741** | 12, 0 |
| Small, 0.2 | 0.755 | 0.587 | **0.744** | 12, 0 |
| Small, 0.4 | 0.754 | 0.592 | **0.742** | 12, 0 |
| Small, 0.6 | 0.746 | 0.586 | **0.736** | 12, 0 |
| Small, 0.8 | 0.727 | 0.581 | **0.716** | 11, 0 |

- **int8 after pruning costs at most 0.017 F1 on the own network, and none of these drops is established.**
- **Pruning first adds nothing.** The int8 file is exactly as large as without pruning (28,120 bytes saved on the large network, 600 on the small one).

**Does it matter that each level continues from the one before?** Yes for the gaps, no for the advice. In the project's procedure the 0.4 network starts from the 0.2 network and so on, so the 0.8 network has had 60 extra training epochs and the uncompressed one none. Every level was therefore run again from the uncompressed network, plus one network with 15 extra epochs and no pruning (120 jobs, `duration` removed).

| F1 on own network, average of 20 splits | Uncompressed | Extra training only | 0.8, chained levels | 0.8, fresh start |
|---|---|---|---|---|
| Bot-IoT, large | 0.756 | 0.712 | 0.752 | 0.742 |
| Bot-IoT, small | 0.753 | 0.742 | 0.727 | 0.698 |
| NF-BoT-IoT, large | 0.979 | 0.980 | 0.977 | 0.976* |
| NF-BoT-IoT, small | 0.976 | 0.977 | 0.934 | 0.905 |
| NF-ToN-IoT, large | 0.849 | 0.841 | 0.840 | 0.824* |
| NF-ToN-IoT, small | 0.819 | 0.816 | 0.777* | 0.762* |

\* established drop against the uncompressed network.

- **The advice does not change.** Pruning a network still saves 0 bytes. The small network still loses F1 on NF-ToN-IoT at 0.6 and 0.8 both ways.
- **Chained levels flatter the 0.8 network a little.** A fresh start scores lower in all six cases, and three small losses of the large network become established (up to 0.024). The difference between the two ways is not established for any single score.
- **The narrowed NF gaps do not hold up.** 11 of 32 narrowed with chained levels, 3 of 32 with a fresh start. Compared with the network that only had extra training, 0 of all 64 gap changes is established. This last comparison was added after the run, and it shows missing evidence, not proof of no effect. Evasion does change there: on Bot-IoT the large network pruned at 0.8 is harder to evade on both unseen networks than the one with extra training only.
- **On Bot-IoT the narrowing comes from int8.** Pruning alone narrows 0 of 16 there (1 of 16 with a fresh start). Pruning then int8 narrows 15 of 16 both ways, and int8 on the network with extra training only narrows 3 of 4. **(likely)**
- **"Pruned at 0.8 is harder to evade" on NF-BoT-IoT does not hold either.** All four of those results disappear with a fresh start.

![Pruning](figures/New_pruning_fresh_start_own_network.png)


## 4. The gap between own and unseen network

| Method | Comparisons | Narrowed | Widened | Side check: narrowed, widened |
|---|---|---|---|---|
| Tree pruning | 16 | 7 | 2 | 5, 1 |
| Network pruning | 32 | 5 | 0 | 0, 0 |
| Network pruning, then int8 | 32 | 21 | 0 | 15, 0 |
| int8 after training | 8 | 4 | 0 | 4, 0 |
| QAT | 8 | 4 | 0 | 3, 0 |
| int8 weights, logistic regression | 4 | 0 | 0 | 0, 0 |
| **All** | 100 | **41** | **2** | 27, 1 |

- **57 of 100 comparisons are not established**, and 72 of 100 in the side check.
- **The narrowings are mostly not real improvements.** 8 of 41 come mainly from a loss on the own network. In the other 33 the unseen score rose, but ROC-AUC rose by more than 0.01 in only 11. Side check: 5, 22 and 9.
- **The two widened gaps are small and don't repeat.** Trees from NF-BoT-IoT to NF-ToN-IoT at 0.4 (+0.0084) and 0.6 (+0.0100). Neither is established in the side check.
- **On IoT-23 the network scores jump between two values.** The uncompressed ones score about 0.51 on most splits and 0.74 on the rest (3 of 20 for the large network, 2 for the small one). After int8 it is about 0.74 on 19 and 20 splits.
- **The NF results depend on `duration`.** 17 of 50 NF comparisons are established with it removed and 2 with it repaired. Only 1 has the same sign in both.

![Gap](figures/Fig2_gap_vs_level_20_splits_duration_removed.png)

## 5. Evasion

**Uncompressed models, share of detected attacks that can be hidden, average over 7 test sets**

| Model | Without queries, main [lowest, highest] | With 16 queries, main | Without queries, side check | With 16 queries, side check |
|---|---|---|---|---|
| Large network | 86.3% [54.1, 99.5] | 90.7% | 72.5% [32.0, 97.6] | 91.8% |
| Small network | 83.8% [55.1, 99.6] | 89.1% | 65.5% [42.1, 89.4] | 91.7% |
| Tree | 72.7% [56.8, 85.6] | 87.3% | 70.6% [56.2, 82.1] | 87.9% |
| Logistic regression | 5.0% [4.9, 5.1] | 53.1% | 29.0% [28.9, 29.2] | 70.6% |

**Pruned tree trained on Bot-IoT**

| Pruned | Tested on | Before | After | Splits above 95% | With calibrated threshold | Splits above 95% there |
|---|---|---|---|---|---|---|
| 0.4 | Bot-IoT (own) | 77.3% | 84.6% | 2 of 20 | not used on the own network | - |
| 0.4 | IoT-23 | 18.0% | 26.7% | 2 of 20 | 15.0% | 0 of 20 |
| 0.4 | TON_IoT | 34.1% | 42.1% | 2 of 20 | 31.4% | 0 of 20 |
| 0.6 | Bot-IoT (own) | 77.3% | 98.8% | 18 of 20 | not used on the own network | - |
| 0.6 | IoT-23 | 18.0% | 85.0%* | 17 of 20 | 15.1% | 3 of 20 |
| 0.6 | TON_IoT | 34.1% | 88.6%* | 17 of 20 | 23.2% | 3 of 20 |
| 0.8 | Bot-IoT (own) | 77.3% | 99.0% | 18 of 20 | not used on the own network | - |
| 0.8 | IoT-23 | 18.0% | 85.0%* | 17 of 20 | 85.0% | 17 of 20 |
| 0.8 | TON_IoT | 34.1% | 88.5%* | 17 of 20 | 87.2% | 17 of 20 |

- **90.7% of the detected attacks on IoT-23 could not be hidden by any allowed change. After pruning at 0.6 it is 15.0%.**
- **Over all methods:** 5 of 84 comparisons became easier to evade and 8 harder. Side check: 15 and 0 of 84.
- **Four of the harder ones come from the large network pruned at 0.8 on NF-BoT-IoT**, for example 91% to 44% on its own network. They disappear when pruning starts fresh.
- **int8 after training changes evasion on Bot-IoT by at most 6 points**, and none of it is established.
- **Side check only:** on the small NF-ToN-IoT network int8 lowers the share of attacks that no change can hide from 64% to 25%\*. The evasion rate goes from 34% to 72%, which just misses the limit (q = 0.051).
- **A larger budget can work worse:** 44.2% [36.9, 50.6] of the curves fall at least once. Side check: 34.9% [29.2, 43.8].
- **Counting one budget only changes little on average:** counting every budget gives 1.03 times the best single budget and 1.10 times the largest one. Side check: 1.03 and 1.12.
- **16 queries add 13.1 points on average** (8.4 to 18.3). Side check: 16.9 (11.6 to 26.7).

![Evasion](figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png)

## 6. What is worth using

This is the project's own rule. The bold second verdict also counts an established loss of F1 on the own network, and was added after seeing the results.

| Model and method | Main result | Side check | Bytes saved (main) |
|---|---|---|---|
| Tree, pruned 0.2 | Unresolved | Unresolved | 2,946 |
| Tree, pruned 0.4 | Trade-off | Free | 5,920 |
| Tree, pruned 0.6 | Trade-off | Trade-off | 8,938 |
| Tree, pruned 0.8 | Trade-off | Trade-off | 11,998 |
| Large network, pruned 0.2 | Not worth it | Not worth it | 0 |
| Large network, pruned 0.4 | Not worth it | Not worth it | 0 |
| Large network, pruned 0.6 | Not worth it | Not worth it | 0 |
| Large network, pruned 0.8 | Not worth it | Not worth it | 0 |
| Large network, pruned 0.2, then int8 | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.4, then int8 | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.6, then int8 | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.8, then int8 | Free | Trade-off | 28,120 |
| Large network, int8 after training | Free | Free | 28,120 |
| Large network, int8 with int8 input and output | Trade-off | Trade-off | 28,464 |
| Large network, QAT int8 | Free | Free, **Trade-off** with own accuracy | 32,840 |
| Small network, pruned 0.2 | Not worth it | Not worth it | 0 |
| Small network, pruned 0.4 | Not worth it | Not worth it | 0 |
| Small network, pruned 0.6 | Not worth it, **Bad trade** with own accuracy | Not worth it, **Bad trade** with own accuracy | 0 |
| Small network, pruned 0.8 | Not worth it, **Bad trade** with own accuracy | Bad trade | 0 |
| Small network, pruned 0.2, then int8 | Unresolved | Unresolved | 600 |
| Small network, pruned 0.4, then int8 | Unresolved | Unresolved | 600 |
| Small network, pruned 0.6, then int8 | Unresolved, **Trade-off** with own accuracy | Unresolved, **Trade-off** with own accuracy | 600 |
| Small network, pruned 0.8, then int8 | Free, **Trade-off** with own accuracy | Trade-off | 600 |
| Small network, int8 after training | Free | Trade-off | 600 |
| Small network, int8 with int8 input and output | Trade-off | Trade-off | 944 |
| Small network, QAT int8 | Free | Free, **Trade-off** with own accuracy | 1,216 |
| Logistic regression, int8 weights | Not worth it | Not worth it | -146 |

"Unresolved" means evasion was not scored for that level. Speed comes from the recorded Pi runs.

![Trade-off](figures/Fig4_tradeoff_20_splits_duration_removed.png)

## 7. Raspberry Pi 3 B+, recorded earlier and not measured again

342 runs on 279 models, none thrown away. Pruned networks run at the same speed as unpruned ones and are left out here. All rows are in `tables/recorded_pi_measurements.csv`.

| Model | Method | File (bytes) | Microseconds per flow | Flows per second, batches of 1,024 | Peak memory (kB) |
|---|---|---|---|---|---|
| Large network | Uncompressed | 49,111 | 32.6 | 252,440 | 43,273 |
| Large network | int8 after training | 21,005 | 27.2 | 320,502 | 43,081 |
| Large network | int8 with int8 input and output | 20,645 | 159.7 | 324,469 | 43,283 |
| Large network | QAT int8 | 16,312 | 27.2 | 320,135 | 43,028 |
| Small network | Uncompressed | 5,539 | 21.4 | 2,661,391 | 42,767 |
| Small network | int8 after training | 4,946 | 21.3 | 2,586,099 | 43,361 |
| Small network | int8 with int8 input and output | 4,591 | 153.0 | 2,708,743 | 43,682 |
| Small network | QAT int8 | 4,351 | 21.3 | 2,587,358 | 43,459 |
| Tree | Pruned 0.2 | 16,042 | 910.3 | 802,949 | 96,412 to 96,816 |
| Tree | Pruned 0.4 | 12,398 | 909.5 | 809,174 | 96,412 to 96,816 |
| Tree | Pruned 0.6 | 8,700 | 907.2 | 798,611 | 96,412 to 96,816 |
| Tree | Pruned 0.8 | 5,055 | 908.0 | 828,307 | 96,412 to 96,816 |
| Tree | Uncompressed | 19,600 | 908.6 | 796,330 | 96,412 to 96,816 |
| Logistic regression | Uncompressed | 1,529 | 2,182.9 | 674,045 | 93,908 to 94,072 |
| Logistic regression | int8 weights | 1,677 | 2,181.0 | 689,268 | 93,908 to 94,072 |

## 8. Checks

- All 300 jobs finished: 15 combinations of data and model, 20 splits each.
- The headline numbers were computed again from the raw files with a second script, and they agree.
- The numbers in `NEW_CLAIMS.md` are read from the tables by `code/new_claims.py`, except the recorded Pi ones, which come from `raw/paper_statements.txt`.
- The 120 fresh-start pruning jobs give the same uncompressed scores as the main run on all 280 values.
- A calibration sample without one of the classes, or a missing alarm threshold, now stops the run with an error.
