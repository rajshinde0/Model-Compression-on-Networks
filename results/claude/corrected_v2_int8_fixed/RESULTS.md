# Corrected study, version 2: int8 fixed, pruning updated

31 December 2026. Everything was done in the separate copy. Your paper, repo and recorded results were not changed.
Start with **`CLAIMS_RECORD.md`**: it lists every claim and whether it held. This file has the results behind it.

Tags: **(certain)** measured here, **(likely)** strong inference, **(guessing)** filling a gap.

## Short version

1. **The int8 fix works.** The converted Bot-IoT networks no longer break on any of the 20 splits (12 before), and pruning followed by int8 is repaired too. **(certain)**
2. **I chose this fix after seeing the failure.** The paper has to say so. **(certain)**
3. **int8 looks like it improves detection on IoT-23, and it does not.** F1 rises from 0.55 to 0.73, but the ranking (ROC-AUC) stays at 0.68. A block of flows moves across the 0.5 threshold. **(certain)**
4. **Pruning a network still saves nothing, and most of its gap effects do not survive a fairer test.** Your code prunes the same network again and again. With every level started fresh, 8 of the 11 narrowed NF gaps disappear. The advice stays the same: do not prune networks. **(certain)**
5. **Everything else from version 1 stands.** Tree pruning still makes evasion easy, and none of the four tree penalties holds in both versions of the data. **(certain)**

## What changed since version 1

| | Version 1 | Version 2 |
|---|---|---|
| int8 calibration sample | 200 random flows | The same 200, with at least 5 of each class. Missing ones come from the training rows |
| Bot-IoT networks | 40 jobs | Run again with the new sample. All 12,120 records that should not change are identical |
| Accuracy comparisons established | 44 of 100 (side check 29) | 43 of 100 (side check 28) |
| Narrowed gaps on Bot-IoT | 24 of 27 mainly from own-network loss | 5 of 26. The other 21 come from a higher unseen score |
| Own-network F1 drops, all methods | 21 of 75 (25) | 9 of 75 (13) |
| Verdict rule | The project's rule | The same rule, plus a second column that counts own-network accuracy |

"Main result" means `duration` removed from the NF data, "side check" means `duration` repaired. Bot-IoT is the same in both.
Ranges in brackets are the lowest and highest split. "Established" is defined in `PLAN.md`.

## 1. int8 with the new recipe

| Bot-IoT, average of 20 splits | Uncompressed | int8, paper's recipe | int8, new recipe |
|---|---|---|---|
| Large network (128,64,32): F1 on own network | 0.756 | 0.588 | **0.754** |
| Small network (32,16): F1 on own network | 0.753 | 0.586 | **0.745** |
| Splits where every benign flow is called an attack | 0 | 12 and 12 | **0 and 0** |
| Large: F1 / ROC-AUC on IoT-23 | 0.547 / 0.677 | 0.576 / 0.678 | 0.725 / 0.675 |
| Small: F1 / ROC-AUC on IoT-23 | 0.537 / 0.691 | 0.577 / 0.679 | 0.738 / 0.675 |
| Large: evadable, own network | 90.5% | 22.6% | 90.0% |
| Small: evadable, own network | 95.7% | 22.8% | 91.7% |

![int8](figures/New_int8_old_and_new_recipe_Bot-IoT.png)

**How many benign flows are needed?** I converted each network with different samples, five random draws per split (200 conversions per row, 40 for none).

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

- **5 flows stop the breakdown, but 10 are safer.** I kept 5 because I had fixed that number before this check. I would recommend at least 10 in the paper. **(certain)** for the counts.
- **A bigger random sample does not solve it.** Even 1,000 random flows still break 28 of 200 conversions. **(certain)**
- The NF networks already had 36 or more benign flows in every sample, so nothing changes there. Converted files compared byte by byte are identical.

## 2. Pruning

| Bot-IoT, F1 on own network | Pruned only | Then int8, paper's recipe | Then int8, new recipe | Broken splits, before and now |
|---|---|---|---|---|
| Large, 0.2 | 0.725 | 0.589 | **0.720** | 11, 0 |
| Large, 0.4 | 0.736 | 0.580 | **0.728** | 12, 0 |
| Large, 0.6 | 0.739 | 0.577 | **0.723** | 12, 0 |
| Large, 0.8 | 0.752 | 0.585 | **0.741** | 12, 0 |
| Small, 0.2 | 0.755 | 0.587 | **0.744** | 12, 0 |
| Small, 0.4 | 0.754 | 0.592 | **0.742** | 12, 0 |
| Small, 0.6 | 0.746 | 0.586 | **0.736** | 12, 0 |
| Small, 0.8 | 0.727 | 0.581 | **0.716** | 11, 0 |

- **int8 after pruning costs at most 0.017 F1 on the own network, and none of these drops is established.** **(certain)**
- **Pruning first adds nothing.** The int8 file is exactly as large as without pruning (28,120 bytes saved on the large network, 600 on the small one). **(certain)**

**Does it matter that each level continues from the one before?** Your code prunes the same network again and again, so the 0.8 network has had 60 extra training epochs and the uncompressed one none. The paper does not say this. I ran every level again from the uncompressed network, plus one network with the extra training and no pruning (120 jobs, `duration` removed, rules written beforehand).

| F1 on own network, average of 20 splits | Uncompressed | Extra training only | 0.8, paper's way | 0.8, fresh start |
|---|---|---|---|---|
| Bot-IoT, large | 0.756 | 0.712 | 0.752 | 0.742 |
| Bot-IoT, small | 0.753 | 0.742 | 0.727 | 0.698 |
| NF-BoT-IoT, large | 0.979 | 0.980 | 0.977 | 0.976* |
| NF-BoT-IoT, small | 0.976 | 0.977 | 0.934 | 0.905 |
| NF-ToN-IoT, large | 0.849 | 0.841 | 0.840 | 0.824* |
| NF-ToN-IoT, small | 0.819 | 0.816 | 0.777* | 0.762* |

\* established drop against the uncompressed network.

- **The advice does not change.** Pruning a network still saves 0 bytes. The small network still loses F1 on NF-ToN-IoT at 0.6 and 0.8 both ways. **(certain)**
- **The paper's way flatters the 0.8 level a little.** A fresh start scores lower in all six cases, and three small losses of the large network become established (up to 0.024). The difference between the two ways is not established for any single score. **(certain)**
- **The narrowed NF gaps do not hold up.** 11 of 32 narrowed the paper's way, 3 of 32 with a fresh start. Compared with the network that only had extra training, 0 of all 64 gap changes is established. **(certain)** This last comparison was added after the run, and it shows missing evidence, not proof of no effect. Evasion does change there: on Bot-IoT the large network pruned at 0.8 is harder to evade on both unseen networks than the one with extra training only.
- **On Bot-IoT the narrowing comes from int8.** Pruning alone narrows 0 of 16 there (1 of 16 with a fresh start). Pruning then int8 narrows 15 of 16 both ways, and int8 on the network with extra training only narrows 3 of 4. **(likely)**
- **"Pruned at 0.8 is harder to evade" on NF-BoT-IoT does not hold either.** All four of those results disappear with a fresh start. **(certain)**

![Pruning](figures/New_pruning_fresh_start_own_network.png)

## 3. Accuracy gap

- **Main result:** 43 of 100 comparisons are established. 41 narrowed the gap and 2 widened it (trees pruned at 0.4 and 0.6, about +0.01).
- **Side check:** 28 of 100. 27 narrowed and 1 widened.
- **The narrowings are mostly not real improvements.** In the main result 8 come mainly from a loss on the own network. In the other 33 the unseen score rose, but ROC-AUC rose with it in only 11.
- **The two IoT-23 values are telling.** The uncompressed networks score about 0.51 on most splits and 0.74 on the rest (3 of 20 for the large network, 2 for the small one). After int8 it is about 0.74 on 19 and 20 splits. The paper's split 11 already gave 0.74 for the large network without compression.
- The tree and QAT values are the same as in version 1.

![Figure 2](figures/Fig2_gap_vs_level_20_splits_duration_removed.png)

## 4. Evasion

- **Trees and logistic regression are unchanged.** The Bot-IoT tree pruned at 0.6 or 0.8 goes from 18% to 85% evadable on IoT-23, and above 95% on 17 of 20 splits.
- **int8 no longer looks safer.** The low evasion rates in version 1 came from broken networks. With the new recipe int8 after training changes evasion by at most 6 points on any network trained on Bot-IoT, and nothing there is established.
- **Side check only:** int8 makes the small NF-ToN-IoT network easier to evade, 34% to 72% on its own network. This is why it is a trade-off there. **(certain)** for the number, but it disappears with `duration` removed.
- Curves that fall when the budget grows: 44.2% [36.9, 50.6], side check 34.9% [29.2, 43.8].
- An attacker with 16 queries gains 13.1 points on average (8.4 to 18.3), side check 16.9.

![Figure 3](figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png)

## 5. Verdict table

The second verdict also counts an established drop in own-network F1. I added it after seeing the results, because the project's rule cannot see a network that breaks at home.

| Model and method | Paper | Main result | Side check | Bytes saved (main) |
|---|---|---|---|---|
| Tree, pruned 0.2 | Unresolved | Unresolved | Unresolved | 2,946 |
| Tree, pruned 0.4 | Trade-off | Trade-off | Free | 5,920 |
| Tree, pruned 0.6 | Trade-off | Trade-off | Trade-off | 8,938 |
| Tree, pruned 0.8 | Trade-off | Trade-off | Trade-off | 11,998 |
| Large network, pruned 0.2 | Not worth it | Not worth it | Not worth it | 0 |
| Large network, pruned 0.4 | Not worth it | Not worth it | Not worth it | 0 |
| Large network, pruned 0.6 | Not worth it | Not worth it | Not worth it | 0 |
| Large network, pruned 0.8 | Not worth it | Not worth it | Not worth it | 0 |
| Large network, pruned 0.2, then int8 | Unresolved | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.4, then int8 | Unresolved | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.6, then int8 | Unresolved | Unresolved | Unresolved | 28,120 |
| Large network, pruned 0.8, then int8 | Free | Free | Trade-off | 28,120 |
| Large network, int8 after training | Free | Free | Free | 28,120 |
| Large network, int8 with int8 input and output | Trade-off | Trade-off | Trade-off | 28,464 |
| Large network, QAT int8 | Free | Free | Free, **Trade-off** with own accuracy | 32,840 |
| Small network, pruned 0.2 | Not worth it | Not worth it | Not worth it | 0 |
| Small network, pruned 0.4 | Not worth it | Not worth it | Not worth it | 0 |
| Small network, pruned 0.6 | Not worth it | Not worth it, **Bad trade** with own accuracy | Not worth it, **Bad trade** with own accuracy | 0 |
| Small network, pruned 0.8 | Not worth it | Not worth it, **Bad trade** with own accuracy | Bad trade | 0 |
| Small network, pruned 0.2, then int8 | Unresolved | Unresolved | Unresolved | 600 |
| Small network, pruned 0.4, then int8 | Unresolved | Unresolved | Unresolved | 600 |
| Small network, pruned 0.6, then int8 | Unresolved | Unresolved, **Trade-off** with own accuracy | Unresolved, **Trade-off** with own accuracy | 600 |
| Small network, pruned 0.8, then int8 | Free | Free, **Trade-off** with own accuracy | Trade-off | 600 |
| Small network, int8 after training | Free | Free | Trade-off | 600 |
| Small network, int8 with int8 input and output | Trade-off | Trade-off | Trade-off | 944 |
| Small network, QAT int8 | Trade-off | Free | Free, **Trade-off** with own accuracy | 1,216 |
| Logistic regression, int8 weights | Not worth it | Not worth it | Not worth it | -146 |

![Figure 4](figures/Fig4_tradeoff_20_splits_duration_removed.png)

## 6. Checks

- 40 of 40 new jobs finished without an error. All 12,120 records of uncompressed, pruned and QAT networks are identical to version 1.
- The headline numbers were recomputed from the raw files with a second script. They agree.
- A source with no benign flows at all now stops the conversion with an error, so this fault cannot come back silently.
- 120 of 120 pruning jobs with a fresh start finished. Their uncompressed scores are identical to the main run on all 280 values.

## 7. Limits

- **Bot-IoT's own-network F1 rests on 10 benign flows per split.** Fresh Bot-IoT data with more benign flows would help more than any further rerun. **(likely)**
- The other calibration flows still come from the rows that give the own-network score, as in the paper. No labels or scores are used, but a separate sample would be cleaner.
- The Raspberry Pi was not used. Speed and memory are your recorded measurements.
- The first screening of the raw datasets was not repeated, because the raw files are gone.
- Changing some int8 results moves the correction for multiple comparisons, so a few borderline results elsewhere flip. Example: the small network pruned at 0.6 on NF-BoT-IoT was an established drop of 0.003 and is not any more.

## Files

- `CLAIMS_RECORD.md` and `.csv`: every claim, what was tested, and the outcome.
- `PLAN.md` and two addenda: the rules, each written before its run.
- `tables/`, `figures/`: all values, for both versions of the data.
- `code/`: `corrections.patch` holds every change to your scripts. The other scripts use paths from my workspace and need editing before they run elsewhere.
- `raw/`: raw results of the new runs. The unchanged ones are in version 1 (`corrected_2026-12-30`).
