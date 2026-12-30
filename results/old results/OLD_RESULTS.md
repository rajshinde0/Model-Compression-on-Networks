# Old results: the numbers behind the paper

31 December 2026. These are your recorded results as they stood before the corrections, copied from the project's own files.
**Don't draft from this file.** Every number here comes from one train/test split. The current numbers are in the `new results` folder.

## Three faults these results contain

1. **One split.** Everything uses split 11. The noise floors only cover training randomness, so they can't notice a lucky split.
2. **Broken `duration`.** In the NF files it is 0 or between 4,188 and 4,295 seconds. Every NF row below is affected.
3. **Code faults.** The own-against-unseen tables drop one of the two unseen networks for Bot-IoT, trees and logistic regression silently use 0.5 as the calibrated threshold, and the int8 sample can contain no benign flows.

## 1. Uncompressed models

| Model | Direction | F1 on own network | F1 on unseen network | Gap | ROC-AUC on unseen | Seeds passing the gate |
|---|---|---|---|---|---|---|
| Tree | Bot-IoT to IoT-23 | 0.935 | 0.727 | 0.207 | 0.666 | 3 of 3 |
| Tree | Bot-IoT to TON_IoT | 0.935 | 0.626 | 0.309 | 0.617 | 3 of 3 |
| Tree | NF-BoT-IoT to NF-ToN-IoT | 0.970 | 0.592 | 0.378 | 0.618 | 3 of 3 |
| Tree | NF-ToN-IoT to NF-CIC2018 | 0.832 | 0.553 | 0.279 | 0.642 | 3 of 3 |
| Logistic regression | Bot-IoT to IoT-23 | 0.528 | 0.512 | 0.016 | 0.591 | 3 of 3 |
| Logistic regression | Bot-IoT to TON_IoT | 0.528 | 0.484 | 0.044 | 0.536 | 0 of 3 |
| Logistic regression | NF-BoT-IoT to NF-ToN-IoT | 0.889 | 0.402 | 0.488 | 0.218 | 0 of 3 |
| Logistic regression | NF-ToN-IoT to NF-CIC2018 | 0.723 | 0.593 | 0.130 | 0.841 | 3 of 3 |
| Large network | Bot-IoT to IoT-23 | 0.751 | 0.537 | 0.215 | 0.671 | 10 of 10 |
| Large network | Bot-IoT to TON_IoT | 0.751 | 0.546 | 0.206 | 0.636 | 10 of 10 |
| Large network | NF-BoT-IoT to NF-ToN-IoT | 0.970 | 0.490 | 0.480 | 0.630 | 10 of 10 |
| Large network | NF-ToN-IoT to NF-CIC2018 | 0.875 | 0.628 | 0.247 | 0.822 | 10 of 10 |
| Small network | Bot-IoT to IoT-23 | 0.761 | 0.536 | 0.225 | 0.688 | 10 of 10 |
| Small network | Bot-IoT to TON_IoT | 0.761 | 0.549 | 0.212 | 0.630 | 9 of 10 |
| Small network | NF-BoT-IoT to NF-ToN-IoT | 0.969 | 0.527 | 0.442 | 0.602 | 10 of 10 |
| Small network | NF-ToN-IoT to NF-CIC2018 | 0.854 | 0.639 | 0.215 | 0.862 | 10 of 10 |

## 2. Accuracy gap after compression

116 cells, of which 16 compare an uncompressed model with itself. 70 were counted as no effect, 41 narrowed and 5 widened. 27 cleared the conservative floor.
All cells are in `tables/old_accuracy_116_cells.csv`.

**The five that widened**

| Direction | Model and method | Gap change | Cleared the conservative floor | Now |
|---|---|---|---|---|
| NF-BoT-IoT to NF-ToN-IoT | Large network, pruned 0.2, then int8 | +0.0608 | no | failed |
| NF-BoT-IoT to NF-ToN-IoT | Tree, pruned 0.6 | +0.0275 | yes | depends on `duration` |
| NF-BoT-IoT to NF-ToN-IoT | Tree, pruned 0.8 | +0.0228 | yes | failed |
| NF-BoT-IoT to NF-ToN-IoT | Tree, pruned 0.4 | +0.0194 | yes | depends on `duration` |
| NF-ToN-IoT to NF-CIC2018 | Tree, pruned 0.8 | +0.0111 | yes | depends on `duration` |

The paper's text and Table III give +0.0608 for Bot-IoT to IoT-23. The recorded file says NF-BoT-IoT to NF-ToN-IoT.

**Why the 41 narrowed:** own network fell in 21, both fell in 2, the unseen network rose in 18. Of those 18, ROC-AUC stayed flat in 6, rose in 6 and fell in 6.

## 3. Raspberry Pi 3 B+

342 runs on 279 models, none thrown away. These numbers were **not** measured again and are still the ones to use, with the wording fixes in `OLD_CLAIMS.md`.

| Model | Method | File size (bytes) | Microseconds per flow | Flows per second, batch of 1,024 | Peak memory (kB) |
|---|---|---|---|---|---|
| Large network | Uncompressed | 49,111 | 32.58 | 252,440 | 43,273 |
| Large network | Pruned 0.2 | 49,111 | 32.66 | 252,692 | 43,332 |
| Large network | Pruned 0.4 | 49,111 | 32.65 | 252,161 | 43,382 |
| Large network | Pruned 0.6 | 49,111 | 32.72 | 252,109 | 43,435 |
| Large network | Pruned 0.8 | 49,111 | 32.67 | 252,564 | 43,472 |
| Large network | Pruned 0.2, then int8 | 21,005 | 27.25 | 320,567 | 42,952 |
| Large network | Pruned 0.4, then int8 | 21,005 | 27.31 | 320,610 | 42,980 |
| Large network | Pruned 0.6, then int8 | 21,005 | 27.37 | 320,595 | 43,032 |
| Large network | Pruned 0.8, then int8 | 21,005 | 27.19 | 320,427 | 43,073 |
| Large network | int8 after training | 21,005 | 27.21 | 320,502 | 43,081 |
| Large network | int8 with int8 input and output | 20,645 | 159.7 | 324,469 | 43,283 |
| Large network | QAT int8 | 16,312 | 27.18 | 320,135 | 43,028 |
| Small network | Uncompressed | 5,539 | 21.44 | 2,661,391 | 42,767 |
| Small network | Pruned 0.2 | 5,539 | 21.46 | 2,668,886 | 42,855 |
| Small network | Pruned 0.4 | 5,539 | 21.4 | 2,638,580 | 42,935 |
| Small network | Pruned 0.6 | 5,539 | 21.53 | 2,656,841 | 42,999 |
| Small network | Pruned 0.8 | 5,539 | 21.41 | 2,664,130 | 43,031 |
| Small network | Pruned 0.2, then int8 | 4,946 | 21.25 | 2,586,515 | 43,173 |
| Small network | Pruned 0.4, then int8 | 4,946 | 21.28 | 2,564,435 | 43,224 |
| Small network | Pruned 0.6, then int8 | 4,946 | 21.24 | 2,586,925 | 43,261 |
| Small network | Pruned 0.8, then int8 | 4,946 | 21.3 | 2,586,635 | 43,314 |
| Small network | int8 after training | 4,946 | 21.3 | 2,586,099 | 43,361 |
| Small network | int8 with int8 input and output | 4,591 | 152.99 | 2,708,743 | 43,682 |
| Small network | QAT int8 | 4,351 | 21.26 | 2,587,358 | 43,459 |
| Tree | Pruned 0.2 | 16,042 | 910.3 | 802,949 | 96,412 to 96,816 |
| Tree | Pruned 0.4 | 12,398 | 909.45 | 809,174 | 96,412 to 96,816 |
| Tree | Pruned 0.6 | 8,700 | 907.17 | 798,611 | 96,412 to 96,816 |
| Tree | Pruned 0.8 | 5,055 | 908.04 | 828,307 | 96,412 to 96,816 |
| Tree | Uncompressed | 19,600 | 908.6 | 796,330 | 96,412 to 96,816 |
| Logistic regression | Uncompressed | 1,529 | 2,182.94 | 674,045 | 93,908 to 94,072 |
| Logistic regression | int8 weights | 1,677 | 2,181.0 | 689,268 | 93,908 to 94,072 |

## 4. Evasion

**Before compression, average over 7 attack pools:** logistic regression 28.4%, tree 47.8%, small network 65.8%, large network 69.5%. 39.9% of curves fell when the budget grew.

**Changes that cleared the conservative floor (threshold 0.5)**

| Model and method | Trained on | Attacks from | Before | After |
|---|---|---|---|---|
| Tree, pruned 0.6 | Bot-IoT | IoT-23 | 0.4% | 100.0% |
| Tree, pruned 0.8 | Bot-IoT | IoT-23 | 0.4% | 100.0% |
| Tree, pruned 0.6 | Bot-IoT | TON_IoT | 6.8% | 100.0% |
| Tree, pruned 0.8 | Bot-IoT | TON_IoT | 6.8% | 100.0% |
| Tree, pruned 0.4 | Bot-IoT | Bot-IoT | 9.3% | 64.9% |
| Tree, pruned 0.4 | Bot-IoT | TON_IoT | 6.8% | 17.5% |
| Tree, pruned 0.8 | NF-ToN-IoT | NF-CIC2018 | 99.2% | 100.0% |
| Tree, pruned 0.4 | Bot-IoT | IoT-23 | 0.4% | 0.4% |
| Tree, pruned 0.4 | NF-ToN-IoT | NF-CIC2018 | 99.2% | 99.2% |
| Tree, pruned 0.8 | NF-BoT-IoT | NF-BoT-IoT | 61.1% | 49.1% |
| Large network, pruned 0.8, then int8 | Bot-IoT | TON_IoT | 84.3% | 37.4% |
| Tree, pruned 0.8 | NF-BoT-IoT | NF-ToN-IoT | 75.9% | 15.6% |

**The "7 of 7" cells.** Positive evasion change and negative "cannot be evaded" change both mean easier to evade.

| Measure | Model and method | Direction | Change on own network | Change on unseen network |
|---|---|---|---|---|
| Evasion | Tree, pruned 0.4 | NF-ToN-IoT to NF-CIC2018 | +0.0159 | +0.0001 |
| Evasion | Tree, pruned 0.8 | NF-ToN-IoT to NF-CIC2018 | +0.1853 | +0.0077 |
| Evasion | Tree, pruned 0.8 | NF-BoT-IoT to NF-ToN-IoT | -0.1194 | -0.6037 |
| Evasion | Tree, pruned 0.4 | Bot-IoT to IoT-23 | +0.5561 | +0.0001 |
| Cannot be evaded | Tree, pruned 0.8 | NF-ToN-IoT to NF-CIC2018 | -0.1800 | -0.0078 |
| Cannot be evaded | Tree, pruned 0.8 | NF-BoT-IoT to NF-ToN-IoT | +0.1157 | +0.6079 |
| Cannot be evaded | Tree, pruned 0.4 | Bot-IoT to IoT-23 | -0.8695 | -0.0003 |

In the two NF-BoT-IoT rows pruning made evasion **harder** on both networks, so they never showed damage. The table also left out one of Bot-IoT's two unseen networks.

## 5. Verdicts

| Model | Method | Bytes saved | Old verdict |
|---|---|---|---|
| Tree | Pruned 0.2 | 3,558 | UNRESOLVED |
| Tree | Pruned 0.4 | 7,203 | TRADE-OFF |
| Tree | Pruned 0.6 | 10,901 | TRADE-OFF |
| Tree | Pruned 0.8 | 14,545 | TRADE-OFF |
| Large network | Pruned 0.2 | 0 | NOT WORTH IT |
| Large network | Pruned 0.4 | 0 | NOT WORTH IT |
| Large network | Pruned 0.6 | 0 | NOT WORTH IT |
| Large network | Pruned 0.8 | 0 | NOT WORTH IT |
| Large network | Pruned 0.2, then int8 | 28,105 | UNRESOLVED |
| Large network | Pruned 0.4, then int8 | 28,105 | UNRESOLVED |
| Large network | Pruned 0.6, then int8 | 28,105 | UNRESOLVED |
| Large network | Pruned 0.8, then int8 | 28,105 | FREE |
| Large network | int8 after training | 28,105 | FREE |
| Large network | int8 with int8 input and output | 28,465 | TRADE-OFF |
| Large network | QAT int8 | 32,799 | FREE |
| Small network | Pruned 0.2 | 0 | NOT WORTH IT |
| Small network | Pruned 0.4 | 0 | NOT WORTH IT |
| Small network | Pruned 0.6 | 0 | NOT WORTH IT |
| Small network | Pruned 0.8 | 0 | NOT WORTH IT |
| Small network | Pruned 0.2, then int8 | 593 | UNRESOLVED |
| Small network | Pruned 0.4, then int8 | 593 | UNRESOLVED |
| Small network | Pruned 0.6, then int8 | 593 | UNRESOLVED |
| Small network | Pruned 0.8, then int8 | 593 | FREE |
| Small network | int8 after training | 593 | FREE |
| Small network | int8 with int8 input and output | 948 | TRADE-OFF |
| Small network | QAT int8 | 1,188 | TRADE-OFF |
| Logistic regression | int8 weights | -148 | NOT WORTH IT |

## Files

- `tables/`: every old cell as CSV. `recorded summaries/`: unchanged copies of the project's own summary files.
- `figures/`: the paper's original figures. Fig. 2 is `F1_gap_vs_level`, Fig. 3 is `F2_evasion_vs_budget`, Fig. 4 is `F3_tradeoff_scatter`.
- The large raw record files stay in the project's `DOCUMENTATION` folder.
