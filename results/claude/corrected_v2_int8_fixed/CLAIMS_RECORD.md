# Record of every claim: what held, what changed, what failed

31 December 2026. Written so the paper can be drafted from it. Your paper, repo and recorded results were not changed.
The same list is in `CLAIMS_RECORD.csv`, with how each claim was tested and where the evidence is.

## The uncomfortable part first

**28 of the 51 claims checked cannot be used as they are written.** 11 failed the test, 3 change with how the broken `duration` field is handled, and 14 do not match your own files or code. The other 23 hold (9 of them with new numbers) or could not be retested (3). Most entries are sentences from the paper. S6 and A12 are assumptions behind it, E3 is something it leaves out, and E12 stands only in the project notes.

What survives is still a paper, but a different one: **a study of how compression checks go wrong when they rest on one split and one network.** **(likely)**

| Status | Meaning | Claims |
|---|---|---|
| **HOLDS** | Stays as it is | S2, S3, S9, S10, H1, H6, H8, E7, V3, V4, V7 (11) |
| **HOLDS, NEW NUMBERS** | True, but the numbers change | A1, A2, E1, E2, E3, E8, E9, V1, V5 (9) |
| **DEPENDS ON DURATION** | True in one version of the NF data only | A3, A4, A6 (3) |
| **FAILED** | Tested and not supported | S6, A5, A7, A8, A11, A12, E4, E5, E6, E12, V2 (11) |
| **WRONG AS WRITTEN** | The sentence does not match your own files or code | S1, S4, S5, S7, S8, S11, A9, A10, H2, H3, H4, H5, H7, E10 (14) |
| **NOT RETESTED** | Kept as recorded | H9, E11, V6 (3) |

**How to read the tables.** Tests on models use 20 train/test splits. The paper used one. "Main result" has `duration` removed from the NF data, "side check" has it repaired. Brackets are the lowest and highest split. "Established" means the change passes the test in `PLAN.md`. Everything in the tables is **(certain)** as a measurement unless the CSV says otherwise.

## Seven results you can build the paper on

1. **int8 after training can silently destroy a detector.** If the calibration sample has no benign flows, the network calls everything an attack. That happened on 12 of 20 Bot-IoT splits. At least 5 benign flows prevent it, and 10 are safer. **(certain)** on these data.
2. **A bigger random sample does not fix it.** 1,000 random flows still broke 28 of 200 conversions. **(certain)**
3. **Pruning a decision tree makes it easy to evade.** On IoT-23 from 18% to 85% on average, above 95% on 17 of 20 splits. **(certain)**
4. **One split is not enough.** The four headline accuracy effects, "7 of 7" and the 9.3% to 64.9% example all looked solid on one split. **(certain)**
5. **An F1 gain on an unseen network can be a threshold effect.** int8 lifts F1 on IoT-23 from 0.55 to 0.73, while ROC-AUC stays at 0.68. **(certain)**
6. **Pruning a network does not make its file smaller, and QAT gives the smallest file.** 0 bytes saved against 32,840. **(certain)**
7. **Extra training can look like an effect of pruning.** With the project's procedure 11 of 32 NF gaps narrowed after pruning a network. With every level started fresh it is 3, and against a network retrained equally long without pruning it is 0. **(certain)** for the counts, **(likely)** for the reason

## Every claim

### Setup

| | Claim in the paper | Paper | Main result | Side check | Status | What to write |
|---|---|---|---|---|---|---|
| S1 | Eight datasets were screened, including CSE-CIC-IDS2018 | 8 datasets | The eighth is NF-UNSW. CSE-CIC-IDS2018 is there only as NF-CIC2018 | - | **WRONG AS WRITTEN** | List NF-UNSW in place of CSE-CIC-IDS2018 |
| S2 | 50 directions, none transfers both ways | 0 of 25 pairs | 10 of 50 pass with any model, 0 pairs pass both ways | - | **HOLDS** | Keep. The raw screening itself was not repeated |
| S3 | Four one-way transfers pass the gate | 4 | All 4 pass with trees on 18 to 20 splits, large network on 14 to 20 | Trees 19 to 20, large network 18 to 20 | **HOLDS** | Keep, and give the pass counts. Logistic regression alone fails on two of them |
| S4 | 783 compressed variants, each evaluated on all three axes | 783 | 705 compressed models plus 78 uncompressed ones. 723 scored for accuracy, 354 for evasion, 279 on the Pi | - | **WRONG AS WRITTEN** | 705 compressed models, with the three real counts |
| S5 | 116 paired cells | 116 | 16 of the 116 compare an uncompressed model with itself. There are 100 real comparisons | - | **WRONG AS WRITTEN** | 100 comparisons |
| S6 | Six usable flow features, duration included | not questioned | In the NF files every duration above zero lies between 4,188 and 4,295 seconds, so the field is broken | - | **FAILED** | State the fault. Report with duration removed, and repaired as a side check |
| S7 | Every int8 step sets its ranges from a held-out sample | all int8 | Only int8 after training does. QAT learns its ranges. The sample is taken from the same rows that give the own-network score (no labels used) | - | **WRONG AS WRITTEN** | Describe both, and say where the sample comes from |
| S8 | Networks are pruned to 20, 40, 60 and 80% | 4 separate levels | Each level continues from the one before. The 80% network has had 60 extra training epochs, the 20% one 15 | - | **WRONG AS WRITTEN** | Say that the levels are cumulative, or use the fresh-start numbers. The advice stays the same, 8 of the 11 narrowed NF gaps do not |
| S9 | src_bytes is zero in 99.5% of IoT-23 flows | 99.5% | 99.5% of attack flows, 98.9% of all flows | - | **HOLDS** | Say "attack flows" |
| S10 | NF-CIC2018 is 88% benign | 88% | 88.0% | - | **HOLDS** | Keep |
| S11 | TFLite exports reproduce the Keras scores exactly | +0.000000 | Macro-F1 yes, 80 of 80. ROC-AUC differs in 32 of 80, by up to 0.151, and one gate result flips | - | **WRONG AS WRITTEN** | Limit the sentence to macro-F1 at threshold 0.5 |

### Accuracy

| | Claim in the paper | Paper | Main result | Side check | Status | What to write |
|---|---|---|---|---|---|---|
| A1 | Most compression effects on the gap are undetectable | 70 of 116 | 57 of 100 not established | 72 of 100 not established | **HOLDS, NEW NUMBERS** | Use 57 of 100. The paper's own count without self-comparisons is 54 of 100 |
| A2 | A narrower gap is not better generalization | 41 narrowed, only 6 real gains | 41 narrowed. 8 mainly from own-network loss. 33 mainly from a higher unseen score, but ranking (ROC-AUC) rose in only 11 of those | 27 narrowed, 5 and 22, ROC-AUC rose in 9 | **HOLDS, NEW NUMBERS** | Keep the argument, with these counts |
| A3 | Tree pruned 0.4 widens the gap, NF-BoT-IoT to NF-ToN-IoT | +0.0194 | +0.0084 [-0.008, +0.017], established | +0.0058 [-0.058, +0.033], no | **DEPENDS ON DURATION** | Do not use as a headline. At most "about 1 F1 point, in one version of the data" |
| A4 | Same, pruned 0.6 | +0.0275 | +0.0100 [-0.003, +0.023], established | +0.0082 [-0.062, +0.035], no | **DEPENDS ON DURATION** | Same |
| A5 | Same, pruned 0.8 | +0.0228 | -0.0878 [-0.203, +0.007], no | -0.0027 [-0.071, +0.028], no | **FAILED** | Drop |
| A6 | Tree pruned 0.8 widens the gap, NF-ToN-IoT to NF-CIC2018 | +0.0111 | -0.0260 [-0.057, +0.006], established the other way | +0.0276 [-0.022, +0.058], established | **DEPENDS ON DURATION** | Drop. The sign depends on how duration is handled |
| A7 | Three independent checks single out the same four trees | 3 of 3 | All three checks use the same single split, so none of them can notice a lucky split. 20 splits removed the result | - | **FAILED** | Drop "independent" |
| A8 | +0.0608 for the large network, pruned 0.2 then int8, Bot-IoT to IoT-23 | +0.0608, not established | -0.0158 [-0.123, +0.016], no | -0.0157 [-0.191, +0.123], no | **FAILED** | Drop. The label is also wrong: it is NF-BoT-IoT to NF-ToN-IoT |
| A9 | +0.0608 is the largest shift in the sweep | +0.0608 | It is the largest widening. The largest shift is -0.2391 (large network, pruned 0.4 then int8, Bot-IoT to IoT-23) | - | **WRONG AS WRITTEN** | Drop, or say "largest widening" |
| A10 | Pruning degrades clean accuracy in 32 cells | 32 | The 32 cells cover all methods: 17 plain pruning, 11 pruning then int8, 3 QAT, 1 int8 | - | **WRONG AS WRITTEN** | 17 for plain pruning, and call it "fewer seeds pass the gate" |
| A11 | int8 after training costs no accuracy | no penalty in any cell | With the paper's recipe, own-network F1 on Bot-IoT falls 0.756 to 0.588 and 12 of 20 splits break. With the new recipe 0.754, and 0 of 20 break | Same (Bot-IoT does not change) | **FAILED** | True only if the calibration sample contains benign flows. Say so |
| A12 | Gap changes after pruning a network come from the pruning | assumed | 11 NF gaps narrowed with the chained levels, 3 with fresh ones. Against a network retrained equally long without pruning, 0 of 64 is established | Not run | **FAILED** | Do not credit network pruning with a gap change. This test cannot separate it from extra training |

### Pi and size

| | Claim in the paper | Paper | Main result | Side check | Status | What to write |
|---|---|---|---|---|---|---|
| H1 | Pruning a network saves zero bytes | 0 bytes, 8 of 8 | 0 bytes in every file | 0 bytes in every file | **HOLDS** | Keep |
| H2 | int8 makes files about 4 times smaller | about 4x | 2.3 times on the large network (49,111 to 21,005 bytes), 1.1 times on the small one (5,539 to 4,946) | Same | **WRONG AS WRITTEN** | 2.3 times. QAT gives 3.0 times |
| H3 | int8 input and output saves the most disk space | most | It saves 28,465 bytes. QAT saves 32,799. On the small network 948 against 1,188 | - | **WRONG AS WRITTEN** | QAT saves the most |
| H4 | Every model needs 42.8 to 43.7 MB of memory | 42.8 to 43.7 MB | True for networks. Trees need 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB | - | **WRONG AS WRITTEN** | Correct the two rows in Table IV |
| H5 | Trees are 2.6 times faster than networks in batches | 2.6x | Only against the large network: 2.5 times unpruned, 2.6 pruned at 0.8. The small int8 network is 3.2 times faster than the unpruned tree | - | **WRONG AS WRITTEN** | Say "than the large network". The advice to use trees for batches falls away if the small network is an option |
| H6 | Trees are 33 times slower for a single flow | 33x | 33.4 times against the large int8 network, 42.7 against the small one | - | **HOLDS** | Keep, naming the network |
| H7 | Runtime dominates model size by 102 times | 102x | The slowest model takes 102.5 times as long per flow as the fastest. That compares two libraries and says nothing about size | - | **WRONG AS WRITTEN** | "Per-flow time differs by 102 times between the slowest and the fastest model" |
| H8 | Memory is 892 times the model size | 892x | 892, for the smallest process against the largest network file | - | **HOLDS** | Keep, and say which two numbers |
| H9 | Other Pi numbers: latency, throughput, 342 runs, 0 rejected | as stated | The tables match the recorded runs. The Pi was not run again | - | **NOT RETESTED** | Keep |

### Evasion

| | Claim in the paper | Paper | Main result | Side check | Status | What to write |
|---|---|---|---|---|---|---|
| E1 | Tree pruning destroys resistance to evasion, Bot-IoT to IoT-23 | 0.4% to 100% | 18% [0, 59] to 85% [0, 100] at 0.6 and 0.8. Above 95% on 17 of 20 splits | Same | **HOLDS, NEW NUMBERS** | Keep as the main security result, with these numbers |
| E2 | Same, attacks that no change can hide | 99.6% to 0.0% | 90.7% to 15.0% | Same | **HOLDS, NEW NUMBERS** | Keep, new numbers |
| E3 | Same, with a calibrated alarm threshold | not reported | At 0.6 only 3 of 20 splits pass 95%. At 0.8 it is 17 of 20 | Same | **HOLDS, NEW NUMBERS** | Report it. The project never stored a threshold for trees, so nobody could see it |
| E4 | Pruning removes the tests that protect benign traffic disproportionately | 24 of 33 tests in one tree | Share of tests the attacker controls on Bot-IoT: 70% unpruned, 64% at 0.6, 65% at 0.8. On NF-ToN-IoT it rises, 44% to 52% | - | **FAILED** | Say that the tree gets smaller. The extra explanation is not shown |
| E5 | Compression hurts the own network more than the unseen one | 7 of 7 | 2 own worse, 1 unseen worse, 45 of 48 not established | 5 own worse, 0 unseen worse, 43 not established | **FAILED** | Drop from abstract, contributions and conclusion |
| E6 | Example at pruning 0.4: own network 9.3% to 64.9%, unseen stays 0.4% | as stated | Own 77% to 85%, unseen 18% to 27%, neither established | Same | **FAILED** | Drop the example |
| E7 | Logistic regression is hardest to evade | 28.4% | 5.0% [4.9, 5.1], hardest on 20 of 20 splits | 29.0% [28.9, 29.2], 20 of 20 | **HOLDS** | Keep, but only for an attacker who cannot query the model. With 16 queries it goes from 5% to 53% |
| E8 | Networks are easiest to evade | 69.5% against 47.8% for trees | 86.3% [54.1, 99.5] against 72.7% [56.8, 85.6]. A network is easiest on 18 of 20 splits | 72.5% [32.0, 97.6] against 70.6% [56.2, 82.1]. 12 of 20 | **HOLDS, NEW NUMBERS** | "Usually", with the ranges |
| E9 | A larger budget can make evasion worse | 39.9% of curves | 44.2% [36.9, 50.6] | 34.9% [29.2, 43.8] | **HOLDS, NEW NUMBERS** | Keep, new numbers |
| E10 | Counting one budget understates the attacker by 1.53 times, and 14 times at the largest | 1.53x and 14x | Both come from one tree setting. Over all your recorded results 1.02 and 1.09 times. Here 1.03 and 1.10 | 1.03 and 1.12 | **WRONG AS WRITTEN** | Use the overall numbers, or name the one setting |
| E11 | Two reasonable budget grids differ by up to 0.60 | 0.60 | - | - | **NOT RETESTED** | Keep as a recorded observation |
| E12 | An attacker with 16 queries gains 0.391 on average (project notes) | +0.391, at most +0.743 | +13.1 points on average, 8.4 to 18.3 over splits | +16.9 points, 11.6 to 26.7 | **FAILED** | The old number compares a maximum with an average |

### Advice

| | Claim in the paper | Paper | Main result | Side check | Status | What to write |
|---|---|---|---|---|---|---|
| V1 | Use int8 after training on networks (FREE) | FREE, both networks | With the new recipe: Free on both, also when own-network accuracy is counted | Free on the large network. Trade-off on the small one, evasion gets easier | **HOLDS, NEW NUMBERS** | Keep for the large network, with the calibration condition |
| V2 | QAT int8 on the small network is a trade-off | TRADE-OFF (large: FREE) | Free on both networks | Free on both. Own-network F1 drops 0.005 to 0.006 on NF-BoT-IoT, established but tiny | **FAILED** | QAT is the smaller file and is Free on both networks |
| V3 | Do not prune networks | NOT WORTH IT | Not worth it at every level, 0 bytes saved. On NF-ToN-IoT the small network also loses own-network F1 at 0.6 and 0.8 (0.016 and 0.043). Starting each level fresh gives the same advice | Same. Small network at 0.8 is a bad trade | **HOLDS** | Keep |
| V4 | Avoid pruning trees | TRADE-OFF | Trade-off at 0.4, 0.6 and 0.8 | Free at 0.4, trade-off at 0.6 and 0.8 | **HOLDS** | Keep for 0.6 and 0.8. The reason is evasion and own-network accuracy (0.94 to 0.66 at 0.8 on Bot-IoT), not the gap |
| V5 | Pruning then int8 | UNRESOLVED, FREE at 0.8 | 0.8 is Free by the rule, but the small network loses 0.042 F1 on NF-ToN-IoT. When started fresh the large one loses 0.023 as well. 0.2 to 0.6 unresolved, evasion was not scored there | 0.8 becomes a trade-off, evasion gets easier. 0.2 to 0.6 unresolved | **HOLDS, NEW NUMBERS** | It saves exactly what int8 alone saves, so there is no reason to prune first |
| V6 | int8 input and output | TRADE-OFF | Still a trade-off, 4.9 to 7.1 times slower per flow on the recorded runs | Same | **NOT RETESTED** | Keep |
| V7 | int8 weights for logistic regression | NOT WORTH IT | Not worth it, the file grows by 146 bytes | Not worth it, 148 bytes | **HOLDS** | Keep |

## Faults found, and what was done about them

| Fault | Where | Found by | Status |
|---|---|---|---|
| `duration` in the NF files is only 0 or 4,188 to 4,295 seconds | Source data | Claude, confirmed by ChatGPT | Two versions of the data: removed and repaired. The true values cannot be recovered |
| Calibration sample without benign flows breaks int8 | `compression_sweep.py` | Claude, 30 December | Fixed. The conversion now stops if a class is missing |
| Security tables drop one of Bot-IoT's two unseen networks | `evasion_analyse.py`, `margin_analyse.py` | ChatGPT | Fixed |
| Trees and logistic regression have no stored alarm threshold, so 0.5 is used silently | `compression_sweep.py` | ChatGPT | Fixed. A missing threshold now stops the run |
| Each pruning level continues from the one before | `compression_sweep.py` | ChatGPT | Not changed in the main numbers, because the paper used it. A second run with fresh levels is reported beside them |
| One split for the whole study | Study design | Claude and ChatGPT | 20 splits |
| The verdict rule ignores own-network accuracy | `tradeoff.py` | Claude | The rule is unchanged. A second verdict is shown beside it |

## Our own mistakes

These are in the older reports in this folder. Do not take numbers from there.

| Mistake | Report | Correct |
|---|---|---|
| "The Bot-IoT pruning result holds", although only one split had been checked | First report, 28 December | It holds on 17 of 20 splits, with a smaller jump |
| "None of the four tree penalties survives", then "two probably do" | 28 and 29 December | None holds in both versions of the data |
| 16 queries, NF only, duration removed: 82.9% to 91.8%. The attack could still move `duration` | 29 December | 78.0% to 87.3%, +9.3 points |
| The dropped Bot-IoT network and the missing thresholds were not noticed | 28 and 29 December | ChatGPT found both. Fixed since 30 December |
| Pruning and int8 were called "Free" on Bot-IoT by the project's rule, with the broken networks inside | Version 1, 30 December | Flagged there, repaired in version 2 |
| "24 of 27 narrowed gaps come from own-network loss" | Version 1, 30 December | 5 of 26. The broken int8 networks caused most of it |
| Low evasion of int8 networks on Bot-IoT | Version 1, 30 December | Caused by the broken networks. int8 after training changes evasion by 6 points at most, none established |
| The size claim ("about 4 times smaller") and the memory of trees were not checked | All reports before this one | Checked now: H2 and H4 |

## Choices made after seeing results

A reviewer will ask about these. Say them in the paper.

- **The int8 recipe with 5 benign flows** was chosen after 12 of 20 splits had failed.
- **The number 5** was fixed before the check on how many flows are needed. That check then showed that 10 are safer. I did not change it afterwards.
- **The second verdict** (own-network accuracy counted) was added after seeing the results.
- **Testing own and unseen scores separately** was added after seeing the results.
- **The check with fresh pruning levels** was planned after ChatGPT's finding, and its rules were written before it ran.
- **Comparing pruned networks with the network that only had extra training** was foreseen in those rules, but the test for it was added after the run.
- The tests themselves, the 20 splits and "duration removed" as main result were fixed before any 20-split result was seen.

## Still open

- **Not retested:** the Raspberry Pi measurements (they need the Pi), and the first screening of the raw datasets (deleted).
- **Not checked at all:** the numbers quoted from other papers, such as 95.63% from Cantone et al.
- **ChatGPT also questions** the words "pre-registered" and "frozen". Rule 12 was added after the first phase, so the paper should say when each rule was written. **(likely)**
- **Bot-IoT has 10 benign flows per test split.** This is the weakest point of the data, and no rerun can fix it.
