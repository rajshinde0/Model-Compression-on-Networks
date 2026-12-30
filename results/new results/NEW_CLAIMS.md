# New claims and findings

31 December 2026. **These 31 statements replace the old claims. Draft the paper from this file.**

**The hard part first:** none of the old headline accuracy effects survived, so this is a different paper. The strongest story is how compression checks go wrong when they rest on one split, one threshold or one calibration sample. **(likely)** That is my judgement. The numbers are measured.

- **Result** is the main result, with `duration` removed from the NF data. **Side check** has `duration` repaired. Models trained on Bot-IoT are the same in both.
- **Established** means q at or below 0.05 over 20 train/test splits, with a correction for overlapping training data. Square brackets hold the lowest and highest split.
- "Attacks that can be hidden" and "evasion rate" are the share of detected attacks that go unnoticed after the attacker adds time, bytes or packets.
- The same list is in `tables/new_claims.csv`. How everything was measured is in `METHODS_AND_LIMITS.md`.

## Main findings (7)

### N1. Converting a trained network to int8 can silently break it when the calibration sample contains almost no benign traffic.

- **Result:** Bot-IoT, original recipe (200 random flows, at most 1 of them benign): on 12 of 20 splits every benign flow was called an attack. F1 on the own network fell from 0.756 to 0.588 on the large network and from 0.753 to 0.586 on the small one.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** Shown on Bot-IoT, which has 101 benign flows among 150,000. The NF samples had 36 or more benign flows, and int8 broke nothing there.
- **Confidence:** certain. **Evidence:** `tables/int8_old_and_new_recipe_bot_iot.csv`, `figures/New_int8_old_and_new_recipe_Bot-IoT.png`

### N2. At least 5 benign calibration flows prevent the breakdown, 10 are safer, and a larger random sample does not solve it.

- **Result:** With 5 benign flows 0 of 200 conversions broke and F1 fell by more than 0.05 in 18. With 10 it fell in 3. With 1,000 random flows 28 of 200 still broke. The repaired networks score 0.754 and 0.745, with no established loss.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** The recipe was chosen after the failure was seen. The number 5 was fixed before this check.
- **Confidence:** certain. **Evidence:** `tables/int8_benign_flows_needed.csv`

### N3. Pruning a decision tree makes its detections easy to evade.

- **Result:** Bot-IoT to IoT-23: attacks that can be hidden rise from 18.0% to 85.0% at pruning 0.6 and 85.0% at 0.8, above 95% on 17 of 20 splits. On TON_IoT from 34.1% to 88.6% and 88.5%. Attacks that no allowed change can hide fall from 90.7% to 15.0% on IoT-23.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** Single splits range from 0% to 100%, so give the range. Shown for the tree trained on Bot-IoT. On its own network the rise is not established. The NF trees don't support it: those from NF-BoT-IoT are over 90% evadable from the start, and on NF-ToN-IoT pruning at 0.8 makes evasion harder with duration removed and easier with it repaired.
- **Confidence:** certain. **Evidence:** `tables/removed_evasion_change.csv`, `tables/removed_evasion_levels.csv`, `tables/removed_unreachable_change.csv`

### N4. One train/test split is not enough to claim a compression penalty, however many training seeds are used.

- **Result:** Four pruned trees looked worse on unseen networks on one split, with every check passed. Over 20 splits none of the four is established in both versions of the data.
- **Side check:** Same conclusion.
- **Condition:** Say that the 20 splits share their data, and that the test corrects for this.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_change.csv`

### N5. A higher F1 on an unseen network after compression can be a threshold effect and not better detection.

- **Result:** int8 raises the large network's F1 on IoT-23 from 0.547 to 0.725, while ROC-AUC stays at 0.677 and 0.675.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** Report ROC-AUC beside F1 everywhere.
- **Confidence:** certain. **Evidence:** `tables/int8_old_and_new_recipe_bot_iot.csv`, `tables/removed_accuracy_levels.csv`

### N6. Pruning a network does not make its file smaller. Quantization does, and QAT gives the smallest file.

- **Result:** Pruning saves 0 bytes at every level on both networks. int8 after training saves 28,120 bytes on the large network and 600 on the small one. QAT saves 32,840 and 1,216.
- **Side check:** Same.
- **Condition:** TFLite files without sparse storage or extra file compression. That is why the zeros save nothing.
- **Confidence:** certain. **Evidence:** `tables/removed_verdicts.json`, `raw/`

### N7. Extra training can look like an effect of pruning.

- **Result:** With pruning levels that continue from each other, 11 of 32 gaps on the NF data narrowed. With every level started from the original network it is 3 of 32, and against a network that only had one round of extra training (15 epochs) it is 0 of 64 over all directions.
- **Side check:** Not run.
- **Condition:** 0 of 64 means no evidence for an effect. It does not prove that there is none. The last comparison was added after the run.
- **Confidence:** certain for the counts, likely for the reason. **Evidence:** `tables/removed_pruning_fresh_start.csv`, `tables/removed_pruning_against_retraining_only.csv`

## Supporting findings (18)

### N8. Detectors rarely transfer to another network, and never in both directions.

- **Result:** 10 of 50 directions pass with at least one model, and 4 pass the stricter rule of the study. 0 of 25 pairs pass both ways.
- **Condition:** From the original screening on one split. It could not be repeated in full, because the raw files are gone. The stricter rule needs the tree and either logistic regression or the large network to pass.
- **Confidence:** certain. **Evidence:** `raw/paper_statements.txt`, item 10

### N9. Four one-way transfers work: Bot-IoT to IoT-23, Bot-IoT to TON_IoT, NF-BoT-IoT to NF-ToN-IoT and NF-ToN-IoT to NF-CIC2018.

- **Result:** Splits that pass: trees 18 to 20 of 20, large network 14 to 20.
- **Side check:** Trees 19 to 20, large network 18 to 20.
- **Condition:** Passing means F1 more than 0.02 above always guessing one class, and ROC-AUC above 0.55. Logistic regression alone fails on two of the four.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_levels.csv`

### N10. Most effects of compression on the gap between networks cannot be told apart from chance.

- **Result:** 57 of 100 comparisons are not established. 41 narrowed and 2 widened.
- **Side check:** 72 of 100 not established. 27 narrowed and 1 widened.
- **Condition:** Established means q at or below 0.05 over 20 splits.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_change.csv`, `figures/Fig2_gap_vs_level_20_splits_duration_removed.png`

### N11. A narrower gap is mostly not better generalization.

- **Result:** Of 41 narrowed gaps, 8 come mainly from a loss on the own network. In the other 33 the unseen score rose, but ROC-AUC rose by more than 0.01 in only 11.
- **Side check:** 5 and 22 of 27, ROC-AUC rose by more than 0.01 in 9.
- **Condition:** "Mainly" means the larger of the two changes. 0.01 is the limit the project already used for a real change in ROC-AUC.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_change.csv`

### N12. On the NF data, accuracy results depend on how the broken duration field is handled.

- **Result:** 17 of 50 comparisons are established with duration removed.
- **Side check:** 2 of 50 with duration repaired. Only 1 is established with the same sign in both.
- **Condition:** Reason enough to report both versions.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_change.csv`

### N13. The only gaps that widened are small, and they appear in one version of the data only.

- **Result:** Trees from NF-BoT-IoT to NF-ToN-IoT: +0.0084 at 0.4 and +0.0100 at 0.6. The tree pruned at 0.8 from NF-ToN-IoT to NF-CIC2018 narrowed, -0.0260.
- **Side check:** +0.0058 and +0.0082, neither established. The other tree widened, +0.0276.
- **Condition:** Do not use as a headline.
- **Confidence:** certain. **Evidence:** `tables/*_accuracy_change.csv`

### N14. Accuracy on normal traffic does not warn about evasion.

- **Result:** Pruning the Bot-IoT tree at 0.6 changes F1 on IoT-23 by +0.002, while evasion goes from 18% to 85%.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** On its own network the same tree does lose F1 (0.936 to 0.852).
- **Confidence:** certain. **Evidence:** `tables/removed_f1_change_own_and_unseen.csv`, `tables/removed_evasion_change.csv`

### N15. The tree result depends on the alarm threshold.

- **Result:** With a threshold calibrated on the own network, only 3 of 20 splits pass 95% at pruning 0.6. At 0.8 it is 17.
- **Side check:** Same, Bot-IoT does not change.
- **Condition:** Report it beside N3.
- **Confidence:** certain. **Evidence:** `tables/removed_evasion_levels.csv`

### N16. Logistic regression is the hardest model to evade, as long as the attacker cannot query it.

- **Result:** 5.0% against 72.7% for trees, hardest on 20 of 20 splits. With 16 queries it rises to 53.1%.
- **Side check:** 29.0% against 70.6%, 20 of 20. With 16 queries 70.6%.
- **Condition:** It is also the weakest detector (F1 of 0.53 on Bot-IoT).
- **Confidence:** certain. **Evidence:** `tables/*_query_attacker.csv`, `tables/*_accuracy_levels.csv`

### N17. Networks are usually the easiest to evade.

- **Result:** Large network 86.3% [54.1, 99.5] against 72.7% [56.8, 85.6] for trees. A network is easiest on 18 of 20 splits.
- **Side check:** 72.5% [32.0, 97.6] against 70.6% [56.2, 82.1], 12 of 20.
- **Condition:** The ranges overlap, so write "usually".
- **Confidence:** certain. **Evidence:** `tables/*_evasion_levels.csv`

### N18. A larger change to the traffic does not always help the attacker.

- **Result:** 44.2% [36.9, 50.6] of the evasion curves fall at least once as the budget grows.
- **Side check:** 34.9% [29.2, 43.8].
- **Condition:** This is why the study counts an attack as evaded if any budget works.
- **Confidence:** certain. **Evidence:** `figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png`

### N19. An attacker with 16 queries does clearly better.

- **Result:** +13.1 points on average, 8.4 to 18.3 over splits.
- **Side check:** +16.9 points, 11.6 to 26.7.
- **Condition:** Compares the same model on the same data, both attackers at their best budget.
- **Confidence:** certain. **Evidence:** `tables/*_query_attacker.csv`

### N20. Compression does not systematically hurt the own network more than the unseen one.

- **Result:** 2 own worse, 1 unseen worse, 45 of 48 not established.
- **Side check:** 5, 0 and 43 of 48.
- **Condition:** This is about evasion.
- **Confidence:** certain. **Evidence:** `tables/*_evasion_own_vs_unseen.csv`

### N21. int8 after training has no established accuracy cost on networks once the calibration sample is right.

- **Result:** 0 of 6 established F1 losses on the own network. Evasion on Bot-IoT changes by at most 6 points, none established.
- **Side check:** 0 of 6. But on the small NF-ToN-IoT network the share of attacks that no allowed change can hide falls from 64% to 25%, established. The evasion rate goes from 34% to 72% and just misses the limit (q = 0.051).
- **Condition:** Needs N2. For the small network it is a trade-off in the side check.
- **Confidence:** certain. **Evidence:** `tables/*_f1_change_own_and_unseen.csv`, `tables/*_evasion_change.csv`, `tables/repaired_unreachable_change.csv`

### N22. QAT costs almost nothing in accuracy.

- **Result:** 0 of 6 established F1 losses on the own network.
- **Side check:** 2 of 6, both on NF-BoT-IoT and small (0.005 and 0.006).
- **Condition:** It is Free by the project's rule on both networks and in both versions. Counting the small side-check losses makes it a trade-off there.
- **Confidence:** certain. **Evidence:** `tables/*_f1_change_own_and_unseen.csv`, `tables/*_verdicts.json`

### N23. Strong pruning costs accuracy on the own network for some models.

- **Result:** Tree at 0.8 on Bot-IoT 0.936 to 0.664. Small network on NF-ToN-IoT -0.016 at 0.6 and -0.043 at 0.8.
- **Side check:** Tree the same. Small network -0.017 and -0.063.
- **Condition:** The other losses are in the table.
- **Confidence:** certain. **Evidence:** `tables/*_f1_change_own_and_unseen.csv`

### N24. Pruning before int8 adds nothing.

- **Result:** The file is as small as with int8 alone (28,120 and 600 bytes saved).
- **Side check:** Same.
- **Condition:** Evasion was only scored at 0.8. For 0.2 to 0.6 the verdict stays open.
- **Confidence:** certain. **Evidence:** `tables/*_verdicts.json`

### N25. int8 weights are pointless for logistic regression.

- **Result:** The file grows by 146 bytes.
- **Side check:** 148 bytes.
- **Condition:** The whole model is only about 1.5 kB.
- **Confidence:** certain. **Evidence:** `tables/*_verdicts.json`

## Raspberry Pi and file size (6)

These were recorded before the corrections and **not measured again**, except the file sizes. The wording is new, the measurements are not.

### P1. On the Raspberry Pi 3 B+ int8 speeds up the large network only.

- **Result:** 32.6 to 27.2 microseconds per flow (0.835 times) on the large network. 21.4 to 21.3 (0.994 times) on the small one.
- **Condition:** Measured with the original models only. A network has the same size and operations on every split, so I expect this to hold.
- **Confidence:** likely. **Evidence:** `raw/paper_statements.txt`, item 4

### P2. int8 input and output slows single flows down.

- **Result:** 4.9 times on the large network, 7.1 times on the small one.
- **Condition:** The conversion of the input in Python takes the time, not the model.
- **Confidence:** likely. **Evidence:** `raw/paper_statements.txt`, item 4

### P3. Trees are much slower than networks for single flows.

- **Result:** 33.4 times slower than the large int8 network, 42.7 times than the small one.
- **Condition:** Compares scikit-learn with TFLite, so it is about the software as much as the model.
- **Confidence:** likely. **Evidence:** `raw/paper_statements.txt`, item 5

### P4. In batches of 1,024 trees beat the large network but not the small one.

- **Result:** 2.5 times faster than the large int8 network. The small int8 network is 3.2 times faster than the tree.
- **Condition:** Measured with the original models only. The tree varies a little in size from split to split.
- **Confidence:** likely. **Evidence:** `raw/paper_statements.txt`, item 5

### P5. Memory depends on the library and hardly on the model.

- **Result:** Networks 42.8 to 43.7 MB, trees 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB.
- **Condition:** Measured with the original models only. Trees and logistic regression load scikit-learn, networks load the TFLite runtime.
- **Confidence:** likely. **Evidence:** `raw/paper_statements.txt`, item 6

### P6. int8 after training makes the large network 2.3 times smaller, QAT 3.0 times.

- **Result:** 49,111 bytes to 21,005 and 16,312. Small network 5,539 to 4,946 and 4,351.
- **Condition:** File sizes were measured again on all 20 splits and save about the same (N6).
- **Confidence:** certain. **Evidence:** `raw/paper_statements.txt`, item 4

## What the paper has to disclose

1. The int8 recipe with at least 5 benign flows was chosen after 12 of 20 splits had failed.
2. The number 5 was fixed before the check on how many flows are needed. That check then showed that 10 are safer, and the number was not changed afterwards.
3. `duration` is broken in the NF files: every value is 0 or between 4,188 and 4,295 seconds. Results are given with it removed and with it repaired.
4. Bot-IoT has only 10 benign flows in each test split, so F1 on its own network is coarse.
5. Pruning levels continue from each other. The network pruned at 0.8 had 60 extra training epochs. The check with fresh starts is reported beside it.
6. Testing own and unseen scores separately, the second verdict column, and the comparison with the retrained network were added after seeing results.
7. The Raspberry Pi measurements come from the original models, and the first screening was not repeated.

## What not to write any more

The old numbers and the reason for each are in `old results\OLD_CLAIMS.md`.

- That compression hurts the own network more than the unseen one, or that evasion behaves the opposite way to accuracy.
- That three independent checks confirm the four tree penalties.
- That int8 after training never costs accuracy, without naming the calibration condition.
- That int8 makes files about 4 times smaller, or that every model needs the same memory.
- That there are 783 compressed variants, all tested in three ways, or 116 comparisons.
- That pruning a tree mainly removes the tests that protect normal traffic.
