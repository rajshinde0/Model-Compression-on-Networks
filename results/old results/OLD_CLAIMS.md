# Old claims: what the paper and the notes said, and what happened to each

31 December 2026. **Nothing in this file is safe to copy into the new paper without reading its last column.**

This lists 73 claims from the paper and the project notes, as they were first written, with the old number and where it stands.
31 of them can't be used as written: 12 failed the test, 15 don't match your own files or code, and 4 depend on how the broken `duration` is handled.

| Status | Meaning | Count |
|---|---|---|
| **HOLDS** | Still true | 15 |
| **HOLDS, NEW NUMBERS** | True, but the number changed | 12 |
| **DEPENDS ON DURATION** | True in one version of the NF data only | 4 |
| **FAILED** | Tested again and not supported | 12 |
| **WRONG AS WRITTEN** | Doesn't match your own files or code | 15 |
| **NOT RETESTED** | Kept as recorded | 15 |

- "What we know now" uses 20 train/test splits. The old numbers use one (split 11).
- The first result has `duration` removed from the NF data, the side check has it repaired. Square brackets hold the lowest and highest split.
- The last column is the number in `CLAIMS_RECORD.csv`, which says how each claim was tested and where the evidence is.

## Setup and data

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 1 | Eight datasets were screened, including CSE-CIC-IDS2018 | 8 datasets | Abstract, III-B | **WRONG AS WRITTEN** | The eighth is NF-UNSW. CSE-CIC-IDS2018 is there only as NF-CIC2018 | S1 |
| 2 | The three flow extractors share exactly six fields | 6 fields | I, III-B | **NOT RETESTED** | The names match, but in the NF files `duration` is broken. Every value is 0 or between 4,188 and 4,295 seconds. That leaves five usable fields there | S6 |
| 3 | 50 directions, none transfers both ways | 0 of 25 pairs | Abstract, III-C | **HOLDS** | 10 of 50 pass with any model, 0 pairs pass both ways | S2 |
| 4 | Four one-way transfers pass the gate | 4 | III-C | **HOLDS** | All 4 pass with trees on 18 to 20 splits, large network on 14 to 20. Side check: Trees 19 to 20, large network 18 to 20 | S3 |
| 5 | Removing duplicates from a target shifts macro-F1 by up to 0.31 | 0.31 | III-B | **NOT RETESTED** | Cannot be repeated, the raw files are deleted |  |
| 6 | 783 compressed variants, each evaluated on all three axes | 783 | Abstract, I, III-A, III-D, VII | **WRONG AS WRITTEN** | 705 compressed models plus 78 uncompressed ones. 723 scored for accuracy, 354 for evasion, 279 on the Pi | S4 |
| 7 | 116 paired cells | 116 | Abstract, I, IV-A | **WRONG AS WRITTEN** | 16 of the 116 compare an uncompressed model with itself. There are 100 real comparisons | S5 |
| 8 | src_bytes is zero in 99.5% of IoT-23 flows | 99.5% | III-F | **HOLDS** | 99.5% of attack flows, 98.9% of all flows | S9 |
| 9 | NF-CIC2018 is 88% benign | 88% | III-C | **HOLDS** | 88.0% | S10 |
| 10 | Every int8 step sets its ranges from a held-out sample | all int8 | III-D | **WRONG AS WRITTEN** | Only int8 after training does. QAT learns its ranges. The sample is taken from the same rows that give the own-network score (no labels used) | S7 |
| 11 | Networks are pruned to 20, 40, 60 and 80% | 20, 40, 60, 80% | III-D | **WRONG AS WRITTEN** | Each level continues from the one before. The 80% network has had 60 extra training epochs, the 20% one 15 | S8 |
| 12 | TFLite exports reproduce the Keras scores exactly | +0.000000 | IV-A | **WRONG AS WRITTEN** | Macro-F1 yes, 80 of 80. ROC-AUC differs in 32 of 80, by up to 0.151, and one gate result flips | S11 |

## Accuracy on normal traffic

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 13 | Most compression effects on the gap are undetectable | 70 of 116 | Abstract, IV-A, VII | **HOLDS, NEW NUMBERS** | 57 of 100 not established. Side check: 72 of 100 not established | A1 |
| 14 | 46 cells are detectable: 41 narrowed the gap, 5 widened it | 41 and 5 | IV-A, Table II | **HOLDS, NEW NUMBERS** | 43 of 100 comparisons are established: 41 narrowed, 2 widened. Side check: 28, of which 27 narrowed and 1 widened | A2 |
| 15 | Why the 41 narrowed: 21 own network fell, 2 both fell, 18 unseen network rose | 21, 2, 18 | IV-A, Table II | **HOLDS, NEW NUMBERS** | 8 come mainly from a loss on the own network, 33 mainly from a higher unseen score. Side check: 5 and 22 | A2 |
| 16 | Only 6 of the narrowed cells are real ranking gains | 6, with 6 threshold effects and 6 where ROC-AUC fell | IV-A, Table II | **HOLDS, NEW NUMBERS** | Ranking (ROC-AUC) rose by more than 0.01 in 11 of the 33 cases where the unseen score rose. Side check: 9 of 22 | A2 |
| 17 | 27 cells clear the conservative noise floor | 27 of 116 | IV-A, Table II | **HOLDS, NEW NUMBERS** | The floor only covers training randomness on one split. Tested over 20 splits, 43 of 100 are established | A1 |
| 18 | Four tree cells are established as widened, and BH correction isolates the same four | 4 cells, q from 0.0015 to 0.0037 | I, IV-A, Tables II and III | **FAILED** | None of the four is established in both versions of the data. The tiny q-values came from trees that hardly change between training seeds on one split | A3 to A6 |
| 19 | Tree pruned 0.4 widens the gap, NF-BoT-IoT to NF-ToN-IoT | +0.0194 | IV-A, Table III | **DEPENDS ON DURATION** | +0.0084 [-0.008, +0.017], established. Side check: +0.0058 [-0.058, +0.033], no | A3 |
| 20 | Same, pruned 0.6 | +0.0275 | IV-A, Table III | **DEPENDS ON DURATION** | +0.0100 [-0.003, +0.023], established. Side check: +0.0082 [-0.062, +0.035], no | A4 |
| 21 | Same, pruned 0.8 | +0.0228 | IV-A, Table III | **FAILED** | -0.0878 [-0.203, +0.007], no. Side check: -0.0027 [-0.071, +0.028], no | A5 |
| 22 | Tree pruned 0.8 widens the gap, NF-ToN-IoT to NF-CIC2018 | +0.0111 | IV-A, Table III | **DEPENDS ON DURATION** | -0.0260 [-0.057, +0.006], established the other way. Side check: +0.0276 [-0.022, +0.058], established | A6 |
| 23 | Three independent checks single out the same four trees | 3 of 3 | Abstract, IV-A, VII | **FAILED** | All three checks use the same single split, so none of them can notice a lucky split. 20 splits removed the result | A7 |
| 24 | +0.0608 for the large network, pruned 0.2 then int8, Bot-IoT to IoT-23 | +0.0608, not established | IV-A, Table III, V | **FAILED** | -0.0158 [-0.123, +0.016], no. Side check: -0.0157 [-0.191, +0.123], no | A8 |
| 25 | +0.0608 is the largest shift in the sweep | +0.0608 | IV-A | **WRONG AS WRITTEN** | It is the largest widening. The largest shift is -0.2391 (large network, pruned 0.4 then int8, Bot-IoT to IoT-23) | A9 |
| 26 | Pruning degrades clean accuracy in 32 cells | 32 | IV-B, V | **WRONG AS WRITTEN** | The 32 cells cover all methods: 17 plain pruning, 11 pruning then int8, 3 QAT, 1 int8 | A10 |
| 27 | int8 after training has no established accuracy penalty in any cell | 0 of 116 | V | **FAILED** | With the paper's recipe, own-network F1 on Bot-IoT falls 0.756 to 0.588 and 12 of 20 splits break. With the new recipe 0.754, and 0 of 20 break. Side check: Same (Bot-IoT does not change) | A11 |

## Raspberry Pi and file size

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 28 | Pruning a network saves zero bytes | 0 bytes, 8 of 8 | Abstract, IV-B, V, VII | **HOLDS** | 0 bytes in every file. Side check: 0 bytes in every file | H1 |
| 29 | Pruned networks run at the same speed | 0.12 to 0.43% difference | IV-B | **NOT RETESTED** | Matches the recorded runs. The Pi was not run again |  |
| 30 | int8 makes files about 4 times smaller | about 4x | V, Table IV | **WRONG AS WRITTEN** | 2.3 times on the large network (49,111 to 21,005 bytes), 1.1 times on the small one (5,539 to 4,946) | H2 |
| 31 | int8 input and output saves the most disk space | most | IV-B | **WRONG AS WRITTEN** | It saves 28,465 bytes. QAT saves 32,799. On the small network 948 against 1,188 | H3 |
| 32 | int8 speeds up only the large network | 0.835 and 0.994 times | IV-B, V | **NOT RETESTED** | Matches the recorded runs. The Pi was not run again |  |
| 33 | int8 input and output is much slower per flow | 4.9 to 7.1 times | IV-B, V | **NOT RETESTED** | Matches the recorded runs. Converting the input in Python costs 4.0 times the inference | V6 |
| 34 | Every model needs 42.8 to 43.7 MB of memory | 42.8 to 43.7 MB | IV-B, Table IV, VII | **WRONG AS WRITTEN** | True for networks. Trees need 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB | H4 |
| 35 | Memory is 892 times the model size | 892x | IV-B, VII | **HOLDS** | 892, for the smallest process against the largest network file | H8 |
| 36 | A model 0.6 kB smaller used 594 kB more memory, so memory says nothing about the model | 594 kB | IV-B | **NOT RETESTED** | Matches the recorded runs |  |
| 37 | Runtime dominates model size by 102 times | 102x | Abstract, IV-B, VII | **WRONG AS WRITTEN** | The slowest model takes 102.5 times as long per flow as the fastest. That compares two libraries and says nothing about size | H7 |
| 38 | The smallest model is the slowest | 1,529 bytes, 2,183 microseconds | IV-B | **NOT RETESTED** | Matches the recorded runs. It is logistic regression in scikit-learn |  |
| 39 | Trees are 33 times slower for a single flow | 33x | IV-B, V | **HOLDS** | 33.4 times against the large int8 network, 42.7 against the small one | H6 |
| 40 | Trees are 2.6 times faster than networks in batches | 2.6x | IV-B, V | **WRONG AS WRITTEN** | Only against the large network: 2.5 times unpruned, 2.6 pruned at 0.8. The small int8 network is 3.2 times faster than the unpruned tree | H5 |
| 41 | 342 runs on 279 models, none thrown away | 342, 279, 0 | III-E, IV-B | **NOT RETESTED** | Matches the recorded runs | H9 |

## Evasion

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 42 | The attack tests cover 354 models | 354 models, 5,192 and 19,234 records | IV-C | **NOT RETESTED** | Matches the recorded files. The rerun repeats the same tests on 20 splits | S4 |
| 43 | Tree pruning destroys resistance to evasion, Bot-IoT to IoT-23 | 0.4% to 100% | Abstract, IV-C, V, VII | **HOLDS, NEW NUMBERS** | 18% [0, 59] to 85% [0, 100] at 0.6 and 0.8. Above 95% on 17 of 20 splits | E1 |
| 44 | Same, attacks that no change can hide | 99.6% to 0.0% | IV-C | **HOLDS, NEW NUMBERS** | 90.7% to 15.0% | E2 |
| 45 | Pruning removes the tests that protect benign traffic disproportionately | 24 of 33 tests in one tree | IV-C | **FAILED** | Share of tests the attacker controls on Bot-IoT: 70% unpruned, 64% at 0.6, 65% at 0.8. On NF-ToN-IoT it rises, 44% to 52% | E4 |
| 46 | Logistic regression is hardest to evade | 28.4% | IV-C | **HOLDS** | 5.0% [4.9, 5.1], hardest on 20 of 20 splits. Side check: 29.0% [28.9, 29.2], 20 of 20 | E7 |
| 47 | Networks are easiest to evade | 69.5% against 47.8% for trees | IV-C, V | **HOLDS, NEW NUMBERS** | 86.3% [54.1, 99.5] against 72.7% [56.8, 85.6]. A network is easiest on 18 of 20 splits. Side check: 72.5% [32.0, 97.6] against 70.6% [56.2, 82.1]. 12 of 20 | E8 |
| 48 | Compression hurts the own network more than the unseen one | 7 of 7 | I, IV-C, VII | **FAILED** | 2 own worse, 1 unseen worse, 45 of 48 not established. Side check: 5 own worse, 0 unseen worse, 43 not established. In the old results the 7 also included 2 cells (one tree, both measures) where pruning made evasion harder on both networks | E5 |
| 49 | Robustness behaves the opposite way to accuracy | stated | IV-C, VII | **FAILED** | This rests on "7 of 7", which does not hold | E5 |
| 50 | Good accuracy says nothing about evasion, the two fail separately | stated | IV-C | **HOLDS** | Pruning the Bot-IoT tree at 0.6 leaves F1 on IoT-23 unchanged (+0.002), while evasion rises from 18% to 85% | E1 |
| 51 | Example at pruning 0.4: own network 9.3% to 64.9%, unseen stays 0.4% | as stated | IV-C | **FAILED** | Own 77% to 85%, unseen 18% to 27%, neither established | E6 |
| 52 | A larger budget can make evasion worse | 39.9% of curves | IV-C, Fig. 3 | **HOLDS, NEW NUMBERS** | 44.2% [36.9, 50.6]. Side check: 34.9% [29.2, 43.8] | E9 |
| 53 | Counting one budget understates the attacker by 1.53 times, and 14 times at the largest | 1.53x and 14x | IV-C | **WRONG AS WRITTEN** | Both come from one tree setting. Over all your recorded results 1.02 and 1.09 times. Here 1.03 and 1.10. Side check: 1.03 and 1.12 | E10 |
| 54 | Two reasonable budget grids differ by up to 0.60 | 0.60 | IV-C | **NOT RETESTED** |  | E11 |

## Advice

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 55 | Use int8 after training on networks (FREE) | FREE, both networks | V, VII, Fig. 4 | **HOLDS, NEW NUMBERS** | With the new recipe: Free on both, also when own-network accuracy is counted. Side check: Free on the large network. Trade-off on the small one: on NF-ToN-IoT the attacks that no change can hide fall from 64% to 25% | V1 |
| 56 | Use networks for single flows and trees for batches | 33x and 2.6x | V | **WRONG AS WRITTEN** | The tree is faster in batches only against the large network. The small int8 network is 3.2 times faster than the unpruned tree | H5 |
| 57 | Do not prune networks | NOT WORTH IT | V | **HOLDS** | Not worth it at every level, 0 bytes saved. On NF-ToN-IoT the small network also loses own-network F1 at 0.6 and 0.8 (0.016 and 0.043). Starting each level fresh gives the same advice. Side check: Same. Small network at 0.8 is a bad trade | V3 |
| 58 | Avoid pruning trees | TRADE-OFF | V | **HOLDS** | Trade-off at 0.4, 0.6 and 0.8. Side check: Free at 0.4, trade-off at 0.6 and 0.8 | V4 |
| 59 | Pruning then int8 stays unresolved for the large network | UNRESOLVED (FREE at 0.8 in the recorded table) | V | **HOLDS, NEW NUMBERS** | 0.8 is Free by the rule, but the small network loses 0.042 F1 on NF-ToN-IoT. When started fresh the large one loses 0.023 as well. 0.2 to 0.6 unresolved, evasion was not scored there. Side check: 0.8 becomes a trade-off, evasion gets easier. 0.2 to 0.6 unresolved | V5 |
| 60 | int8 input and output | TRADE-OFF | V | **NOT RETESTED** | Still a trade-off, 4.9 to 7.1 times slower per flow on the recorded runs | V6 |
| 61 | QAT int8 on the small network is a trade-off | TRADE-OFF (large: FREE) | Fig. 4 | **FAILED** | Free on both networks. Side check: Free on both. Own-network F1 drops 0.005 to 0.006 on NF-BoT-IoT, established but tiny | V2 |
| 62 | int8 weights for logistic regression | NOT WORTH IT | Fig. 4 | **HOLDS** | Not worth it, the file grows by 146 bytes. Side check: Not worth it, 148 bytes | V7 |

## Limitations the paper already stated

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 63 | Changing the split would widen the noise and probably remove borderline effects | stated | VI-B | **HOLDS** | This is what happened. It removed all four tree penalties | A3 to A6 |
| 64 | Logistic regression gives the same model for every seed, so no noise floor exists for it | stated | VI-B | **HOLDS** | True for training seeds. Over 20 splits it does vary, so it can now be tested |  |

## In the project notes, not in the paper

| | Old claim | Old number | Where | Status | What we know now | Record |
|---|---|---|---|---|---|---|
| 65 | An attacker with 16 queries gains 0.391 on average | +0.391, at most +0.743 | Project record, section 8 | **FAILED** | +13.1 points on average, 8.4 to 18.3 over splits. Side check: +16.9 points, 11.6 to 26.7 | E12 |
| 66 | int8 raises F1 on IoT-23 while ROC-AUC stays flat | +0.1998 | Project record, section 4 | **HOLDS, NEW NUMBERS** | +0.178 for the large network (0.547 to 0.725), ROC-AUC 0.677 to 0.675 | A11 |
| 67 | int8 saves 57% on the large network and 11% on the small one. QAT saves 67% on the large one | 57%, 11%, 67% | Project record, section 5 | **HOLDS** | Same savings measured again. This contradicts the "about 4x" in the paper | H2 |
| 68 | Pruning can also make evasion harder | 75.9% to 15.6% (tree 0.8, NF-BoT-IoT to NF-ToN-IoT) | Project record, section 8 | **DEPENDS ON DURATION** | That example is gone, evasion stays near 100%. Elsewhere 8 of 84 comparisons get harder, none in the side check | V3 |
| 69 | The smaller network transfers better, without exception | no exception | Project record, section 4 | **FAILED** | The large network has the higher unseen F1 in 3 of 4 directions. Side check: 3 of 4. I compared averages only, without a test |  |
| 70 | Models vary about 6 times more on the unseen network than on their own | 0.0522 against 0.0082 | Project record, section 3 | **NOT RETESTED** | Not repeated |  |
| 71 | All 41 failed directions come down to three causes | 41, 3 causes | Project record, section 3 | **NOT RETESTED** | Cannot be repeated, the raw files are deleted |  |
| 72 | Traffic from another network costs no extra time on the Pi | at most 0.169% of a call | Project record, section 7 | **NOT RETESTED** | Not repeated |  |
| 73 | A smaller tree does not run faster | 3.9 times smaller, same speed | Project record, section 7 | **NOT RETESTED** | The speed was not measured again |  |
