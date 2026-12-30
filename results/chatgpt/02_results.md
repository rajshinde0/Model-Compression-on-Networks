# Duration sensitivity rerun

**None of the four published clean results clears the conservative floor under both duration treatments.** REMOVED retains the 40% tree on NF-BoT-IoT → NF-ToN-IoT. REPAIRED retains the 80% tree on NF-ToN-IoT → NF-CIC2018. The number of positive crossings falls from four to one in each rerun. There is no common surviving case.

The security reversal is also sensitive. Under the paper’s target selection, the relative disadvantage at home changes from **7/7** to **4/6** and **6/7**. The large MLP remains the most evadable family on average. Its rate and the fraction of declining curves depend on how the data and seeds are combined. New neural results use three model seeds, so a null result gives little assurance of equivalence.

## What changed

The frozen data support the claim that raw NF duration is unusable **as elapsed time**. All 495,893 positive values in the eight NF pools lie between 4,188.285 and 4,294.967 seconds. That supports investigating the counter representation. It does not show that any one inverse transformation recovers the original intervals. REPAIRED is a sensitivity test, not a verified reconstruction. I found no better correction supported by the frozen records. A third version was **not run** because the underlying timestamps and raw exports are unavailable.

| Pool | Original rows | Above 4000 | REMOVED rows | REPAIRED rows | REPAIRED max (s) |
|---|---:|---:|---:|---:|---:|
| source NF-BoT-IoT | 45270 | 40348 | 16631 | 45270 | 3.500296 |
| source NF-ToN-IoT | 88846 | 56224 | 56539 | 88846 | 29.459296 |
| source UNSW-NB15 | 124368 | 0 | 36721 | 124368 | 59.999989 |
| target NF-ToN-IoT | 250000 | 46066 | 250000 | 250000 | 2.359296 |
| target NF-CIC2018 | 250000 | 33566 | 250000 | 250000 | 106.682296 |
| target NF-UNSW | 250000 | 15368 | 250000 | 250000 | 0.625296 |

REMOVED sets the six specified files to zero duration. REPAIRED applies max(0, 4294.967296 − duration) only above 4000. Both keep the first row of each distinct source six-feature-plus-label group. Both preserve every target row in order. Source deduplication changes class mix and split membership under REMOVED. Its results measure the joint intervention.

| Source | Original benign / total | REMOVED benign / total | REPAIRED benign / total |
|---|---:|---:|---:|
| NF-BoT-IoT | 12,084/45,270 | 8624/16631 | 12084/45270 |
| NF-ToN-IoT | 18,616/88,846 | 12802/56539 | 18616/88846 |
| UNSW-NB15 | 68,034/124,368 | 7847/36721 | 68034/124368 |

## Original-data control and protocol

The original project environment worked without installations. I used Python 3.12, legacy Keras, CPU only, two single-core workers at most, and per-seed and per-variant checkpoints. Each external copy has its own frozen data, runtime scratch directory and rerun outputs. I checked the active script paths against the copy roots. The original virtual environment supplied the interpreter and packages. I invoked only the selected local training, conversion and scoring routines. Historical scripts with unrelated paths were not launched. The original project files were left intact.

On the original frozen data, 84/84 same and cross evaluations for the two NF sources matched Phase 3 to four decimals on fixed-0.5 macro-F1, baseline and ROC-AUC. This includes both parents, four tree reductions and quantized LR at seeds 0–2. All 42 cross calibrated F1 comparisons changed. The old tree and LR accounting omitted thresholds and the loader substituted 0.5. I identified that mismatch before the interventions and refitted calibration for each child on the source holdout. The published main results use 0.5. Same-network calibrated scores are withheld because the holdout is reused for testing.

## Gate 2

A family passes when mean macro-F1 exceeds the target majority baseline by more than 0.02 and mean ROC-AUC exceeds 0.55. The gate requires the tree and at least one of LR or the large Keras MLP. Each entry gives the verdict followed by the passing families. D is tree, L is logistic regression and M is the large MLP.

| Direction | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| Bot-IoT → IoT-23 | Pass (DLM) | Pass (DLM) | Pass (DLM) |
| Bot-IoT → TON_IoT | Pass (DM) | Pass (DM) | Pass (DM) |
| NF-BoT-IoT → NF-ToN-IoT | Pass (DM) | Pass (DM) | Pass (DM) |
| NF-ToN-IoT → NF-CIC2018 | Pass (DLM) | Pass (DLM) | Pass (DLM) |
| NF-BoT-IoT → NF-CIC2018 | Fail (none) | Fail (M) | Fail (D) |
| NF-BoT-IoT → NF-UNSW | Fail (none) | Fail (none) | Fail (none) |
| UNSW-NB15 → NF-ToN-IoT | Fail (D) | Fail (LM) | Pass (DM) |
| Total | 4 | 4 | 5 |

The additional REPAIRED pass is fragile. On UNSW-NB15 → NF-ToN-IoT the large MLP averages F1 0.497733 against baseline 0.3903 and ROC-AUC 0.559233. Only seed 2 exceeds the 0.55 AUC cutoff individually. Counting the mean follows the gate, but this is weak evidence of a new transfer.

Gate 2 uses the seven Phase 1 candidates. The rest of the analysis keeps the four paper directions fixed even if gate membership changes. A newly eligible transfer has no published sweep in this comparison. The two Bot-IoT directions reuse recorded values. Repeating the earlier 50-direction screen is **not run** because the requested intervention concerns the specified six pools and Gate 2.

## Clean traffic

Each entry is mean Δgap / conservative floor. Bold means a positive widening above a strictly positive floor. Δgap is the child-minus-parent change in same-network fixed-threshold macro-F1 minus that change on the cross target. I used stored four-decimal per-seed scores to match Phase 3, paired at identical seeds. Levels are desired fractions of nodes removed, not literal pruning alpha values.

| Tree source and level | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| NF-BoT-IoT 0.2 | -0.000500 / 0.003517 | -0.000300 / 0.003660 | -0.000600 / 0.003046 |
| NF-BoT-IoT 0.4 | **+0.019400 / 0.001758** | **+0.009000 / 0.007106** | -0.000833 / 0.002931 |
| NF-BoT-IoT 0.6 | **+0.027467 / 0.005861** | +0.004900 / 0.007106 | +0.008100 / 0.015858 |
| NF-BoT-IoT 0.8 | **+0.022833 / 0.006447** | -0.005200 / 0.007106 | -0.001867 / 0.013519 |
| NF-ToN-IoT 0.2 | -0.000267 / 0.002345 | -0.001467 / 0.000586 | +0.000267 / 0.003102 |
| NF-ToN-IoT 0.4 | -0.016167 / 0.002345 | -0.007067 / 0.000586 | -0.011133 / 0.003102 |
| NF-ToN-IoT 0.6 | -0.020133 / 0.006447 | -0.010733 / 0.000586 | -0.017133 / 0.003102 |
| NF-ToN-IoT 0.8 | **+0.011133 / 0.002345** | -0.019533 / 0.000586 | **+0.012367 / 0.003102** |

| Across the four fixed transfers | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| Above primary floor, either sign | 46 | 50 | 42 |
| Above conservative floor, either sign | 27 | 26 | 24 |
| Established as widened | 4 | 1 | 1 |
| Of these, still in Gate 2 | 4 | 1 | 1 |
| MLP widenings | 0 | 0 | 0 |

The loss of three positives in each version is not a consequence of dropping a direction. Both original NF transfers clear Gate 2 each time. On NF-BoT-IoT → NF-ToN-IoT, 60% pruning still widens the gap in both reruns, but by less than the floor. At 80%, that gap narrows in both reruns. On NF-ToN-IoT → NF-CIC2018, the 80% sign reverses only after removal. Repeating the tree screen with unrounded predictions yields the same qualifying cases.

The paper counts 116 cells including 16 uncompressed self-comparisons. There are 100 compressed comparisons. The primary floor is 2.8 × sample SD of the paired changes / √n. The conservative floor multiplies this by 6.28 for three seeds or 1.83 for ten. A zero floor is uninformative under the project rule. These are conditional seed-spread screens on one fixed sample and split, not confidence guarantees on new networks.

## Security

I kept the recorded grid [0.12, 0.45, 1.6, 5.6, 20, 69]. For REMOVED I froze duration throughout, including joint and auxiliary evaluations. The duration-only arm becomes a no-op. The primary joint comparison uses the per-flow union over six settings, conditional on each model’s own clean detections, and margin unreachability on up to 2,048 such records per cell. The margin search uses the existing expansion grid and ten bisections. The random stream starts at 7 in each NF copy. The samples need not coincide with the historical run.

The paper reports four negative evadability contrasts and three positive unreachability contrasts. Both are cross change minus same change. The published aggregator retained only one Bot-IoT target for a given technique. I show both its original retained keys and all targets. Conservative side floors combine by root sum of squares. An own-side relative disadvantage can also arise from a larger improvement away.

| Fixed 0.5, joint direction | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| Published keys • evade / unreach crossings | 4 / 3 | 4 / 2 | 6 / 1 |
| Published keys • relatively worse at home | 7/7 | 4/6 | 6/7 |
| Published keys • relatively worse and home deteriorated | 5/7 | 4/6 | 6/7 |
| All targets • evade / unreach crossings | 5 / 4 | 5 / 3 | 7 / 2 |
| All targets • relatively worse at home | 9/9 | 6/8 | 8/9 |
| All targets • relatively worse and home deteriorated | 7/9 | 6/8 | 8/9 |

**The unanimous wording fails both tests.** Under REMOVED, the NF-ToN-IoT → NF-CIC2018 80% tree improves robustness on both sides, more at home. Both metrics therefore point against the published relative pattern. Under REPAIRED the contrary evasion contrast is just +0.000038 at NF-BoT-IoT → NF-ToN-IoT 40%. It passes because its floor is tiny. Giving all crossings equal weight hides this difference in magnitude. The original seven also include two measurements of improvement on both networks. A sign comparison alone cannot show absolute damage.

All qualifying primary contrasts in these runs are trees. The next table shows changes in fractions. Positive evadability means worse, while positive unreachability means better. The old-key column indicates inclusion in the original aggregator’s retained comparisons.

| Version | Metric | Direction | Level | Δsame | Δcross | Gap | Floor | Old key |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| published | evade | Bot-IoT → IoT-23 | 0.4 | +0.5560585 | +0.0001102448 | -0.5559483 | 0.0005871568 | yes |
| published | evade | Bot-IoT → TON_IoT | 0.4 | +0.5560585 | +0.1068518 | -0.4492068 | 0.005314201 | no |
| published | evade | NF-BoT-IoT → NF-ToN-IoT | 0.8 | -0.1193769 | -0.603716 | -0.4843391 | 0.1419269 | yes |
| published | evade | NF-ToN-IoT → NF-CIC2018 | 0.4 | +0.01593495 | +6.378498e-05 | -0.01587116 | 5.243299e-06 | yes |
| published | evade | NF-ToN-IoT → NF-CIC2018 | 0.8 | +0.185304 | +0.007683949 | -0.1776201 | 5.243299e-06 | yes |
| published | unreach | Bot-IoT → IoT-23 | 0.4 | -0.8694661 | -0.0003255208 | +0.8691406 | 0.6673998 | yes |
| published | unreach | Bot-IoT → TON_IoT | 0.4 | -0.8694661 | -0.03027344 | +0.8391927 | 0.6741343 | no |
| published | unreach | NF-BoT-IoT → NF-ToN-IoT | 0.8 | +0.1157227 | +0.6079102 | +0.4921875 | 0.1705701 | yes |
| published | unreach | NF-ToN-IoT → NF-CIC2018 | 0.8 | -0.180013 | -0.0078125 | +0.1722005 | 0.1417186 | yes |
| REMOVED | evade | Bot-IoT → IoT-23 | 0.4 | +0.5560585 | +0.0001102448 | -0.5559483 | 0.0005871568 | yes |
| REMOVED | evade | Bot-IoT → TON_IoT | 0.4 | +0.5560585 | +0.1068518 | -0.4492068 | 0.005314201 | no |
| REMOVED | evade | NF-BoT-IoT → NF-ToN-IoT | 0.8 | +0.01006838 | +0.0007134897 | -0.009354887 | 0.0004343211 | yes |
| REMOVED | evade | NF-ToN-IoT → NF-CIC2018 | 0.4 | +0.0001302745 | -7.406216e-07 | -0.0001310152 | 2.554518e-05 | yes |
| REMOVED | evade | NF-ToN-IoT → NF-CIC2018 | 0.8 | -0.2809226 | -0.05534451 | +0.2255781 | 0.03320873 | yes |
| REMOVED | unreach | Bot-IoT → IoT-23 | 0.4 | -0.8694661 | -0.0003255208 | +0.8691406 | 0.6673998 | yes |
| REMOVED | unreach | Bot-IoT → TON_IoT | 0.4 | -0.8694661 | -0.03027344 | +0.8391927 | 0.6741343 | no |
| REMOVED | unreach | NF-ToN-IoT → NF-CIC2018 | 0.8 | +0.3076172 | +0.0538737 | -0.2537435 | 0.02342631 | yes |
| REPAIRED | evade | Bot-IoT → IoT-23 | 0.4 | +0.5560585 | +0.0001102448 | -0.5559483 | 0.0005871568 | yes |
| REPAIRED | evade | Bot-IoT → TON_IoT | 0.4 | +0.5560585 | +0.1068518 | -0.4492068 | 0.005314201 | no |
| REPAIRED | evade | NF-BoT-IoT → NF-ToN-IoT | 0.4 | -3.827995e-05 | -1.948357e-08 | +3.826047e-05 | 3.334084e-07 | yes |
| REPAIRED | evade | NF-BoT-IoT → NF-ToN-IoT | 0.6 | +0.006451377 | +1.620325e-05 | -0.006435174 | 6.309872e-05 | yes |
| REPAIRED | evade | NF-BoT-IoT → NF-ToN-IoT | 0.8 | +0.005607048 | +1.620325e-05 | -0.005590845 | 5.616606e-08 | yes |
| REPAIRED | evade | NF-ToN-IoT → NF-CIC2018 | 0.4 | +0.01363491 | -0.0001170938 | -0.013752 | 1.441573e-05 | yes |
| REPAIRED | evade | NF-ToN-IoT → NF-CIC2018 | 0.8 | +0.1691798 | +0.02020612 | -0.1489736 | 0.03478815 | yes |
| REPAIRED | unreach | Bot-IoT → IoT-23 | 0.4 | -0.8694661 | -0.0003255208 | +0.8691406 | 0.6673998 | yes |
| REPAIRED | unreach | Bot-IoT → TON_IoT | 0.4 | -0.8694661 | -0.03027344 | +0.8391927 | 0.6741343 | no |

Only the original security subset enters the headline statistics. Extra tested levels are flagged separately in the CSV. The precompression averages give equal weight to the seven source/pool comparisons after averaging within seed groups. This recovers the publication’s convention, including failed baselines. The alternative family-specific pass filter below can change pool composition.

| FP32 union rate | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| decision_tree default | 47.751% | 56.800% | 56.210% |
| keras_mlp 128,64,32 | 69.527% | 83.523% | 67.508% |
| keras_mlp 32,16 | 65.830% | 76.275% | 65.202% |
| logistic_regression default | 28.395% | 4.874% | 28.955% |
| decision_tree default • passing only | 47.751% | 56.800% | 56.210% |
| keras_mlp 128,64,32 • passing only | 69.527% | 83.523% | 67.508% |
| keras_mlp 32,16 • passing only | 65.830% | 76.275% | 61.776% |
| logistic_regression default • passing only | 19.232% | 0.016% | 20.016% |

| At least one decrease over six budgets | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| All complete curves | 518/1298 (39.908%) | 247/878 (28.132%) | 203/878 (23.121%) |
| Fixed only | 312/826 (37.772%) | 140/546 (25.641%) | 116/546 (21.245%) |
| Calibrated only | 206/472 (43.644%) | 107/332 (32.229%) | 87/332 (26.205%) |
| Only model seeds 0–2 | 227/528 (42.992%) | 230/528 (43.561%) | 186/528 (35.227%) |

The large MLP ranks highest in all three versions. The fall in LR’s REMOVED rate deserves caution. Its same-network NF-BoT-IoT evadability changes from 96.009% to zero. On the corresponding external target its fixed-threshold F1 is 0.419046, baseline 0.390253 and AUC 0.469649, which fails Rule 6. A low conditional rate can coexist with poor clean ranking.

The headline pools complete primary-direction curves over both thresholds as recorded. A decrease means a drop larger than 1e−12 between adjacent grid settings. The full percentage mixes ten Bot-IoT neural seeds with three NF neural seeds in each rerun. The matched row equalizes seed counts. In particular REMOVED changes from 28.132% to 43.561% when matched, versus 42.992% in the matched original. The apparent aggregate drop under removal cannot be attributed solely to duration. Grid unions measure whether a recorded setting worked, not whether a no-feedback user can pick it or a packet-level action is feasible.

## Fate of the exact seven originally selected contrasts

These rows follow the same seven keys regardless of which new cells qualify. Values are signed gaps. Of the original seven, six clear the floor after removal and five do after subtraction. Evasion and margin contrasts on the same tree are related. A star denotes a positive floor cleared in absolute value. New crossings elsewhere cannot rescue a lost one here.

| Contrast | Published | REMOVED | REPAIRED |
|---|---:|---:|---:|
| evade • Bot-IoT → IoT-23 • 0.4 | -0.5559483 ★ | -0.5559483 ★ | -0.5559483 ★ |
| evade • NF-BoT-IoT → NF-ToN-IoT • 0.8 | -0.48433914 ★ | -0.0093548868 ★ | -0.0055908446 ★ |
| evade • NF-ToN-IoT → NF-CIC2018 • 0.4 | -0.015871162 ★ | -0.00013101516 ★ | -0.013751999 ★ |
| evade • NF-ToN-IoT → NF-CIC2018 • 0.8 | -0.17762008 ★ | +0.22557814 ★ | -0.14897365 ★ |
| unreach • Bot-IoT → IoT-23 • 0.4 | +0.86914062 ★ | +0.86914062 ★ | +0.86914062 ★ |
| unreach • NF-BoT-IoT → NF-ToN-IoT • 0.8 | +0.4921875 ★ | +0.010068376 | +0.013183594 |
| unreach • NF-ToN-IoT → NF-CIC2018 • 0.8 | +0.17220052 ★ | -0.25374349 ★ | +0.12272135 |

## Independent check

I separately reconstructed the stratified split, refit the tree and its 60% child at the selected alphas, and computed the NF-BoT-IoT → NF-ToN-IoT gap without importing the project. I also recomputed the cross-network security cell from the six saved per-row Boolean outcome vectors by set intersection and independent clean detections. This tests the numerator, denominator and aggregation, not independent generation of the perturbed inputs.

| Variant | Pipeline Δgap | Independent Δgap¹ | Full precision Δgap | Pipeline cross union | Independent cross union |
|---|---:|---:|---:|---:|---:|
| REMOVED | 0.00490000 | 0.00490000 | 0.00488583 | 0.99888738 | 0.99888738 |
| REPAIRED | 0.00810000 | 0.00810000 | 0.00807724 | 1.00000000 | 1.00000000 |

¹ Same four-decimal input precision as Phase 3. Full precision is shown to distinguish rounding from a replication failure.

## Scope and file guide

Each rerun includes 174 model/seed artifacts scored for clean accuracy on each of two sides across the NF transfers, and the same 174 in the joint and single-axis security runs. The paper’s security subset covers 96 of those artifacts per version, with the stronger-search diagnostic kept separate. The other 78 extend coverage to lighter pruning levels. The original Bot-IoT records contribute 590 complete curves. Each NF rerun contributes 288 under the paper’s subset. Margin and evasion counts are related observations, not independent replications.

[Control rows](02_scripts/control.csv) include both recalibrated and original secondary scores. The control used the same depth-8 balanced tree and logistic settings. For speed, I applied scikit-learn’s pruning operation to copies of the unpruned fit at the positive alphas on its cost-complexity path, choosing the nearest requested reduction. The original-data control and the independent direct refit check this optimization. Source thresholds used the same rounded candidate grid and a sorted-count implementation. The rerun comparison changes both the data and the calibration fallback for calibrated tree and LR curves. Fixed-0.5 curves avoid this additional change.

[Rerun scripts and instructions](02_scripts/README.md) describe how to regenerate the measurements. Audit inputs came from the copied Phase 1 matrix, Phase 3 records, Security margin seed summaries and evasion records. All tables use the settings below.

The starting freeze is v2.1-2026-09-06. Sampling seed 7 and split seed 11 are fixed. Tree and LR use 0–2. New MLP results use seeds 0–2 for both compressed architectures. Neural seeds 3–9 were **not run** to limit sustained CPU time and heat. The large MLP is the Gate 2 neural family. The 64,32 exploratory architecture was **not run** because it is neither a gate input nor a compression arm. The project’s training, early stopping, source scaling, pruning order, QAT and 200-row PTQ draw were retained. In particular, the original calibration/test overlap and cumulative fine-tuning across pruning levels remain. These results replicate that procedure and cannot isolate sparsity alone. Deployment-only int8-I/O artifacts were converted. Accuracy and security on those artifacts were **not run** because the project evaluates the float-I/O sibling. Pi measurements were **not run** because this is a data sensitivity test.

[02_all_cells.csv](02_all_cells.csv) places the three versions beside each other by metric. Published columns use the underlying recorded results, including a reconstruction of missing Bot-IoT contrasts flagged by legacy=False. The gate and accuracy rows include ROC-AUC and majority baseline. Accuracy seed rows cover the two NF transfers. In security rows the target column names the evaluated pool. The value column gives evasion rate, unreachable fraction, or mean of per-seed medians among reachable rows. Suppressed medians are diagnostic only. A missing paired median comparison indicates absent reachable observations or a reachability difference above 0.10. The separate gap rows are for the two headline security metrics. Blanks are inapplicable, undefined denotes unavailable statistics, and not run denotes an unmeasured version, seed or arm. The pre-existing Bot-IoT outcomes were reused unchanged.

The comparison directory and both excluded root conversations remained closed through completion of this report and CSV. No project source files or original evidence were changed.
