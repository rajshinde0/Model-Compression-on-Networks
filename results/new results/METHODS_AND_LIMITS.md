# Methods and limits

31 December 2026. Everything the paper's method section needs, and what a reviewer can attack.

## Data

| Training data | Rows | Benign | Unseen network | Rows | Benign |
|---|---|---|---|---|---|
| Bot-IoT | 150,000 | 101 | IoT-23 | 250,000 | 29,228 |
| | | | TON_IoT | 250,000 | 8,799 |
| NF-BoT-IoT, main | 16,631 | 8,624 | NF-ToN-IoT | 250,000 | 89,994 |
| NF-BoT-IoT, side check | 45,270 | 12,084 | same | | |
| NF-ToN-IoT, main | 56,539 | 12,802 | NF-CIC2018 | 250,000 | 220,054 |
| NF-ToN-IoT, side check | 88,846 | 18,616 | same | | |

- **Six features:** protocol, duration, bytes and packets sent by the source, bytes and packets sent by the destination.
- **`duration` in the NF files is broken:** 0 or between 4,188 and 4,295 seconds. The true values can't be recovered. The main result sets it to 0 in every NF file, so models can't use it and the attacker can't change it. The side check replaces each broken value by its distance from 4,294.967 seconds, the point where a 32-bit counter of microseconds starts again. That rests on a guess about the cause.
- **Duplicates are dropped from the training data after that step,** and never from the unseen test data. This is why the main version has fewer rows.
- **Which transfers are studied:** a direction counts if the tree and either logistic regression or the large network pass. Passing means macro-F1 more than 0.02 above always guessing one class, and ROC-AUC above 0.55. Four of 50 directions did in the original screening.
- **Splits:** 90% training and 10% testing, with the same class shares, split seeds 0 to 19. The unseen test rows are the same in every split.

## Models

| Model | Settings |
|---|---|
| Tree | Depth up to 8, balanced class weights, 3 seeds per split, averaged |
| Logistic regression | Balanced class weights, up to 500 iterations, 1 run per split because it has no randomness |
| Large network | Layers of 128, 64 and 32, 11,649 parameters, 1 seed per split |
| Small network | Layers of 32 and 16, 865 parameters, 1 seed per split |

Networks train for up to 120 epochs in batches of 256 with class weights, and stop after 8 epochs without progress on 10% of the training rows. Numbers go through log(1+x) and are scaled with values from the training data only.

## Compression

| Method | How |
|---|---|
| Tree pruning | Cost-complexity pruning at 0.2, 0.4, 0.6 and 0.8 |
| Network pruning | Smallest weights set to zero at 0.2, 0.4, 0.6 and 0.8, 15 epochs per level, each level continues from the one before |
| int8 after training | 200 calibration flows, **at least 5 of each class**. Missing ones come from the training rows of the same network |
| QAT | 10 epochs with simulated int8. It learns its ranges and needs no calibration sample |
| int8 weights | Logistic regression only |

## Attack

- **What the attacker can do:** make a flow longer, add bytes, add packets. Never less, and never the destination's side or the protocol.
- **How much:** new value = x(1+e) + e times 1 second, 100 bytes or 1 packet, for e of 0.12, 0.45, 1.6, 5.6, 20 and 69.
- **Evasion rate:** detected attacks that go unnoticed after the change, divided by all attacks that were detected before. An attack counts if any of the six budgets works.
- **No queries** in the main results. The stronger attacker tries 16 random directions per flow and budget and keeps the best, on up to 8,192 flows.
- **Attacks that nothing can hide** are measured on up to 2,048 detected attacks per test set.
- **Alarm threshold** is 0.5. A threshold calibrated on the own network is reported for unseen networks only.

## Statistics

- One value per split: the compressed model minus its own uncompressed version.
- Paired two-sided t-test over 20 splits, with the Nadeau-Bengio correction for overlapping training data (variance times 1/20 + 1/9).
- Benjamini-Hochberg correction over all comparisons of the same kind. **Established** means q at or below 0.05.
- The gap is F1 on the own network minus F1 on the unseen one. F1 is macro-F1.

## Decided before any 20-split result was seen

The 20 splits, the tests above, `duration` removed as the main result, and the two code fixes (both unseen networks of Bot-IoT are kept, and trees and logistic regression store an alarm threshold). The rules are in `plans/`.

## Decided after seeing results

- The int8 recipe with at least 5 flows of each class.
- The second verdict that counts own-network F1.
- Testing own and unseen F1 separately.
- The comparison of pruned networks with the one that only had extra training. The fresh-start runs themselves were planned in writing before they ran.

## Limits

1. **Bot-IoT has 10 benign flows per test split.** One wrong flow moves F1 by several points. No rerun fixes this, only new data does.
2. **The int8 failure is shown on one dataset.** Bot-IoT is extremely one-sided. I expect the same on other data with almost no benign flows, but it was not tested. **(likely)**
3. **The unseen test rows are fixed.** The ranges show how much the training split matters, and not how much the unseen sample matters.
4. **Splits share data.** The correction handles this approximately.
5. **One network seed per split.** Seed and split effects can't be separated.
6. **Most calibration flows come from the rows that give the own-network score.** No labels or scores are used to set the ranges, but labels are used to count the classes.
7. **The Raspberry Pi was not used again.** Its numbers belong to the original models. The first screening of the raw data can't be repeated.
8. **Uncompressed TFLite files don't always rank like the Keras models.** F1 agrees in 80 of 80 recorded pairs, ROC-AUC differs in 32, by up to 0.151.
9. **At the calibrated threshold some evasion rates rest on very few detected attacks.** At 0.5 this is rare.
10. **Numbers quoted from other papers were not checked.**

## Software

Python 3.13, TensorFlow 2.21.0 with tf_keras 2.21.0, scikit-learn 1.9.0, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1. Networks were trained on the CPU.
