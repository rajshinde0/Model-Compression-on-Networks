# What survives the two duration tests?

**Withdraw the four-case claim and the unanimous security claim.** Both reviews reproduce the original four tree widenings. Both retain only one after removing duration and a different one after subtraction. Neither finds a single widening that clears the conservative floor under both treatments. Both find 4/6 and 6/7 relative disadvantages at home under the paper’s original security selection. The four shared directions remain the defensible set after a ten-seed check of the disputed fifth. These are descriptive results from one split. They do not show that compression is safe on a new network.

**The raw NF duration field is unsuitable as elapsed time.** The eight frozen pools from four NF datasets contain 495,893 positive values, all in 4,188.285–4,294.967 seconds. Zero versus positive still carries predictive information. A counter problem is plausible. The stored values cannot establish the cause or the true intervals. I would use REMOVED to describe performance without that field and show REPAIRED as a sensitivity check. Neither identifies the causal effect of duration. Removal also changes source composition through deduplication and reduces the number of adjustable features in the benchmark.

## Headline comparison

Each pair is **REMOVED / REPAIRED**. The verdict compares Claude with the frozen local run in that order, using differences in fractions of at most 0.001 for trees and logistic regression, 0.02 for neural networks and 0.04 for margins. Counts, direction membership and floor decisions must agree exactly. The mixed curve share misses even the wider 0.02 tolerance. Displayed values are rounded. A larger fraction of curves with a drop means more curves with at least one decrease between adjacent budgets.

| Measure | Published | Claude | Local Step 3 | Verdict |
|---|---:|---:|---:|---|
| Original fixed-threshold tree/LR control | 84 records | 84/84 | 84/84 | Match |
| Gate 2 transfers | 4 | 4 / 4 | 4 / 5 | Match / mismatch¹ |
| Established clean widenings, all families | 4 | 1 / 2 | 1 / 1 | Match / mismatch |
| Of which trees | 4 | 1 / 1 | 1 / 1 | Match / match |
| Of which neural networks | 0 | 0 / 1 | 0 / 0 | Match / mismatch |
| Original four persisting under both | 4 starting cases | 0 | 0 | Match |
| Relative home disadvantage among qualifying security contrasts | 7/7 | 4/6 / 6/7 | 4/6 / 6/7 | Match / match |
| FP32 logistic evadability | 28.4% | 4.9% / 29.0% | 4.874% / 28.955% | Match / match |
| FP32 tree evadability | 47.8% | 56.8% / 56.2% | 56.800% / 56.210% | Match / match |
| FP32 large MLP evadability | 69.5% | 90.0% / 74.5% | 83.523% / 67.508% | Mismatch / mismatch |
| FP32 small MLP evadability | 65.8% | Not reported | 76.275% / 65.202% | Cannot compare |
| Curves with a drop | 39.9% | 40.0% / 30.1% | 28.132% / 23.121% | Mismatch / mismatch |
| Bot-IoT → IoT-23 tree, parent to 60% or 80% | 0.4% → 100% | Same record | 0.374530% → 100% | Match, reused |

¹ The additional Gate 2 check below **rejects the fifth transfer** and uses all ten seeds for the disputed model only. It was done after freezing the local files.

### Clean macro-F1 gap changes

B means NF-BoT-IoT → NF-ToN-IoT. T means NF-ToN-IoT → NF-CIC2018. Percentages in the case names are target node reductions. A star marks an absolute change above a positive conservative floor. Negative starred changes are narrowings. The paper comparison uses the recorded four-decimal seed scores.

| Case | Published | Claude removed | Local removed | Claude repaired | Local repaired | Values |
|---|---:|---:|---:|---:|---:|---|
| B 20% | -0.000500 | -0.000300 | -0.000300 | -0.000600 | -0.000600 | Match both |
| B 40% | +0.019400 ★ | +0.009000 ★ | +0.009000 ★ | -0.000800 | -0.000833 | Match both |
| B 60% | +0.027467 ★ | +0.004900 | +0.004900 | +0.008100 | +0.008100 | Match both |
| B 80% | +0.022833 ★ | -0.005200 | -0.005200 | -0.001900 | -0.001867 | Match both |
| B LR | +0.000500 | +0.000500 | +0.000500 | -0.000600 | -0.000600 | Match both |
| T 20% | -0.000267 | -0.001500 ★ | -0.001467 ★ | +0.000300 | +0.000267 | Match both |
| T 40% | -0.016167 ★ | -0.007100 ★ | -0.007067 ★ | -0.011100 ★ | -0.011133 ★ | Match both |
| T 60% | -0.020133 ★ | -0.010700 ★ | -0.010733 ★ | -0.017100 ★ | -0.017133 ★ | Match both |
| T 80% | +0.011133 ★ | -0.019500 ★ | -0.019533 ★ | +0.012400 ★ | +0.012367 ★ | Match both |
| T LR | +0.003200 | -0.000400 | -0.000400 | -0.000400 | -0.000400 | Match both |
| T small MLP PTQ | +0.007400 | -0.001500 | +0.008867 | +0.056200 ★ | +0.041700 | Match both |

At the displayed precision the small MLP’s REPAIRED means differ by 0.0145, within tolerance, yet the **floor verdict differs**. Local seed gaps were +0.0022, +0.0712 and +0.0517. Their conservative floor is 0.361115. Claude records a crossing but supplies neither the seed scores nor the accuracy floor. The larger run is preferable for a mean if it used the full seed set. I cannot verify that specific floor from the supplied table. Treat the repaired neural result as unresolved. The two T tree narrowings at 40% and 60% are reproducible in every version.

### Fixed-threshold tree security gaps

Both measures use change away minus change at home. Negative evasion or positive margin unreachability indicates a relative disadvantage at home. A star has the same floor meaning as above. Claude’s rounded zero at B 40% conceals a small positive value in the local run. None of these comparisons needs calibrated thresholds.

| Measure and case | Published | Claude removed | Local removed | Claude repaired | Local repaired | Values |
|---|---:|---:|---:|---:|---:|---|
| Evasion B 40% | -0.010754 | +0.000200 | +0.000226 | +0.000000 ★ | +0.000038 ★ | Match both |
| Evasion B 60% | -0.042018 | -0.000200 | -0.000230 | -0.006400 ★ | -0.006435 ★ | Match both |
| Evasion B 80% | -0.484339 ★ | -0.009400 ★ | -0.009355 ★ | -0.005600 ★ | -0.005591 ★ | Match both |
| Evasion T 40% | -0.015871 ★ | -0.000100 ★ | -0.000131 ★ | -0.013800 ★ | -0.013752 ★ | Match both |
| Evasion T 60% | -0.060416 | -0.003700 | -0.003703 | -0.008300 | -0.008322 | Match both |
| Evasion T 80% | -0.177620 ★ | +0.225600 ★ | +0.225578 ★ | -0.149000 ★ | -0.148974 ★ | Match both |
| Unreachability B 40% | +0.014811 | -0.000100 | -0.000123 | -0.001500 | +0.000651 | Match both |
| Unreachability B 60% | +0.024251 | -0.000200 | -0.000154 | +0.017700 | +0.015462 | Match both |
| Unreachability B 80% | +0.492188 ★ | +0.010100 | +0.010068 | +0.013500 | +0.013184 | Match both |
| Unreachability T 40% | +0.012533 | +0.004900 | -0.000163 | +0.007300 | -0.003255 | Match both |
| Unreachability T 60% | +0.053223 | +0.003600 | -0.005046 | -0.004700 | -0.015951 | Match both |
| Unreachability T 80% | +0.172201 ★ | -0.246300 ★ | -0.253743 ★ | +0.131000 | +0.122721 | Match both |

Restoring the omitted Bot-IoT → TON_IoT comparison for each metric changes the relative tally from 7/7 to 9/9 originally, from 4/6 to 6/8 with removal and from 6/7 to 8/9 with subtraction. These are related observations of the same models. A home disadvantage **and an actual deterioration at home** occurs in only 5/7 of the paper’s original contrasts. The NF-BoT-IoT 80% parent-to-child comparison improved on both sides on both metrics. The revised counts select qualifying contrasts anew. Of the exact original seven, six and five still qualify respectively.

## Why the results differ

### 1. The disputed transfer

The same four pass for both reviewers in both treatments. They are Bot-IoT → IoT-23, Bot-IoT → TON_IoT, B and T. My three-seed REPAIRED run adds UNSW-NB15 → NF-ToN-IoT. Its tree passes with F1 0.5626 and AUC 0.6604. LR fails. Large MLP AUC values 0.5278, 0.5487 and 0.6012 give a mean of 0.559233. The decision is sensitive to seed 2.

**The fifth direction fails with ten seeds.** I ran the seven remaining model seeds for this REPAIRED gate check only. Across seeds 0–9 the large MLP has mean F1 0.470900 against baseline 0.3903, but mean AUC **0.516140**, below 0.55. Only 3/10 seeds individually pass. I trust the extended result over my three-seed crossing and agree with Claude on excluding this direction. Seed selection is sufficient to explain the discrepancy locally. The other new neural cells still use three seeds. This focused check does not establish that any other borderline decision would survive ten seeds.

### 2. Neural models, evadability and curve denominators

Claude’s security analysis requires 236 distinct NF variants per treatment. That is consistent with 36 tree/LR artifacts and 200 neural artifacts at ten seeds across the two sources, two sizes and five selected neural variants. My comparable subset has 36 plus 60 at three seeds. The cloud files supply cell means and flags, without individual model scores, seed lists or raw curves. I cannot assign every numerical difference to one cause. Different trained models, seed coverage, and TensorFlow build or execution differences are plausible. The local and cloud implementations also differ in how the sweeps and scoring were invoked.

**Large MLP rates.** Both methods average seven pool means at fixed 0.5. The local REPAIRED T rates are 32.096% at home and 11.017% away, versus 99.720% and 99.364% under removal. The changes cannot come from the calibrated fallback. I give the broader cloud sample more weight for the family mean, conditional on its seed coverage. I trust the local CSV for the specific three seeds. The precise rates are unsettled. The large MLP has the highest local mean in both versions. Claude did not publish the small MLP rate, so the full ranking cannot be checked there.

**Curves.** My full counts are 247/878 and 203/878. The unchanged Bot-IoT portion contributes only 90 decreases among 590 curves. The NF portions contribute 157/288 and 113/288. Giving Bot-IoT ten neural seeds and NF three changes their relative weights. Restricting all sources to seeds 0–2 yields 227/528 originally, 230/528 after removal and 186/528 after subtraction. These matched figures are more informative about sensitivity than my raw mixed-seed percentages. Claude’s full results are preferable for reproducing the original seed mix, subject to the calibration issue below. The matched rates use local checkpoints and recorded Bot-IoT data.

I substituted the fixed tree/LR curves for their calibrated counterparts in the local reruns. The removal count moves from 247 to 244 of 878, and the subtraction count stays at 203 of 878. The threshold fallback alone cannot explain either discrepancy. The raw cloud curves needed for an exact decomposition are unavailable.

### 3. Cell-by-cell checks and confidence

[All 750 comparisons](03_cell_checks.csv) cover every row of both supplied CSVs, for the original and both treatments. Across the reruns, 162/250 values match for removal and 114/250 for subtraction. The published columns match on all 250 values, all 192 available security floors and every crossing flag. These share recorded inputs and are checks of interpretation. The table below counts **value matches** on the reruns. It includes same, cross and paired security contrasts, both thresholds where recorded, and the uncompressed accuracy reference rows. In the CSV, floor agreement uses the corresponding metric tolerance. Crossing flags are checked separately because a tiny difference can flip a decision.

| Measure | REMOVED trees and LR | REPAIRED trees and LR | REMOVED neural | REPAIRED neural |
|---|---:|---:|---:|---:|
| Accuracy gap | 14/14 | 14/14 | 33/44 | 21/44 |
| Evasion changes and gaps | 28/32 | 29/32 | 21/64 | 5/64 |
| Unreachability changes and gaps | 31/32 | 32/32 | 35/64 | 13/64 |

Every row with a disagreement in its value, available floor or crossing decision has one or more explanations in the CSV. These are likely causes, with confidence varying by category.

- **C — Calibration. High confidence.** All eight tree/LR value mismatches across both treatments are on calibrated cross evaluations. Claude’s script writes Phase 2 accounting to the loader. The tree/LR entries omit the threshold and the loader defaults to 0.5. All 16 applicable calibrated evasion changes exactly repeat the fixed changes at the supplied precision. On B after removal, LR’s calibrated change is 0.0000 in Claude and +0.175857 locally. Its unreachability change is +0.0036 versus −0.182129. I trust the local recalibration for the requested analysis. The original fallback is relevant when reproducing historical outputs. All 48 fixed tree and LR security values agree in each treatment. Some margin floors differ.
- **N — Neural fits and sample size. Moderate confidence.** The different seed coverage and execution environments above affect even the FP32 parents. Quantization, fine-tuning and the shared pruning sequence propagate differences. A changed clean detector also changes who enters the security denominator. For descriptive means I favor wider coverage when the protocol agrees. For the specified three seeds I favor the traceable local values. Without common per-seed outputs, neither run can establish the other’s arithmetic is wrong.
- **M — Margin samples. High confidence for simple fixed models, lower for neural models.** The local generator advances in a single order within each copy. Claude’s runner supports sharding. Sample identities are unavailable. Side means can agree within 0.04 while the spread and combined floor disagree. For example, T at 80% after removal gives −0.2463 versus −0.253743 for the unreachability gap. I trust the common sign and verdict in that case. I have no basis to prefer either draw for a precise margin. C or N may also apply.
- **F — Floor verdict.** The two samples can give similar means but different seed dispersion. The conservative multiplier is 6.28 at three seeds versus 1.83 at ten, in addition to the change in standard error. Tiny positive floors can pass even when a rounded display says zero. I use the local unrounded comparison for local claims and retain Claude’s supplied flag for the cloud run. A mismatch is evidence against a robust conclusion.

### 4. Omissions and limits on both sides

**Claude.** Correctly challenged the original four positives and the interpretation of the seven security contrasts. The analysis passed through the project’s aggregation functions, which key cross comparisons without retaining every target. It did not disclose this loss, the tree/LR threshold fallback, or how many neural seeds support each claim. “Only large effect left” needs a magnitude cutoff and scope. For example, T at 80% has substantial evasion gaps in both repairs with opposite signs. A claim about the same large, directionally consistent effect is more defensible. A timer wrap remains a hypothesis.

**Local.** My frozen Step 3 uses three NF neural seeds to limit heat. It overweights Bot-IoT in the full curve share, has little power for neural floor decisions, and counts a fragile fifth direction. The separate check above addresses that gate only. I used optimized tree pruning and threshold calculations, and the independent security check reused saved perturbed decisions. That verifies scoring and denominators, leaving the input generation shared. Both reviewers inherit the original fixed split, calibration holdout reuse, sequential pruning and a budget grid chosen with the suspect data. Neither treatment validates elapsed time or demonstrates packet-level feasibility.

**Data checks.** The source-pool percentages in Claude’s anomaly table agree with my records at the stated precision. These figures refer to the observed band from 4,188.285 to 4,294.967 seconds. Using “above 4000” as a general corruption test outside the specified pools would also flag 4 TON_IoT and 21 IoT-23 source rows, all outside that band. I left those files untouched.

| Source | Claude overall / benign / attack | Local overall / benign / attack | Verdict |
|---|---|---|---|
| NF-BoT-IoT | 89.1% / 96.2% / 86.6% | 89.1275% / 96.2016% / 86.5516% | Match |
| NF-ToN-IoT | 63.3% / 56.0% / 65.2% | 63.2825% / 56.0110% / 65.2100% | Match |
| NF-CIC2018 | 46.2% / 28.9% / 94.6% | 46.2066% / 28.8766% / 94.6489% | Match |
| NF-UNSW | 34.0% / 39.5% / 23.4% | 34.0429% / 39.5393% / 23.4106% | Match |
| Each other source | 0% / 0% / 0% | 0% / 0% / 0% | Match |

The reported 63% and 36% duplicate shares after removal agree at whole-percent precision with 28,639/45,270 and 32,307/88,846 surplus rows respectively. These are independent data checks, not numbers published in the paper.

## What to change in the paper

These decisions cover the conclusions and the main supporting claims. Hardware and earlier screening statements use the [record audit](01_audit.md). New hardware measurements and the entire historical direction screen were **not run** because this rerun targets the six specified pools and Gate 2.

| Paper claim | Decision | Reason |
|---|---|---|
| No reciprocal transfer | Reword | State that none passed the original screen. General impossibility and the proposed cause are untested. |
| Four valid directions | Reword | Name the four reproducible transfers and disclose sensitivity to the gate’s seed set. |
| All eight datasets, design and rules were frozen from the outset | Remove | The dataset list, later rule changes and different screening versions preclude this description. |
| 783 compressed models measured on all axes | Remove | There are 705 non-reference IDs. Coverage differs across accuracy, security and hardware. |
| A real clean penalty in four of 116, trees only | Remove | The four original observations reproduce, but none survives both interventions. Sixteen entries are self-comparisons. |
| Compression damage concentrates like the class-level result in prior work | Reword | Describe heterogeneous observed effects. This study did not test the same mechanism. |
| No neural effect | Remove | A missing crossing cannot establish equivalence, and the small PTQ result is disputed. |
| Clean gap narrowing and its causes | Reword | The two T narrowings persist. The original 41-case breakdown describes one freeze. Stable AUC alone does not identify calibration. |
| Largest effect +0.0608 and 32 pruning cells lost passes | Reword | This was the largest positive change. The 32 include other techniques and partial seed losses. |
| Severe loss of robustness on some trees | Keep | The recorded Bot-IoT → IoT-23 tree goes from 0.374530% to 100% at 60% and 80%. |
| Compression hurts home more in all seven and reverses the clean pattern | Remove | Both reruns have counterexamples. Relative and absolute changes disagree even on the original data. |
| Evasion may fall between tested budget settings | Keep | Both runs show decreases. The reported frequency depends on threshold and weighting. |
| Grid union or a sampled margin proves real-world feasibility | Remove | Each measures behavior on a finite set of feature-space tests conditional on detection. |
| The large MLP is easiest and LR hardest to evade | Reword | This ranks fixed-threshold precompression means over seven pools, including some weak clean detectors. |
| Family choice outweighs every compression effect | Remove | The retained Bot-IoT tree change exceeds the family spread. |
| Stronger-query figures of +0.391 mean and +0.743 maximum | Reword | Label these as historical exploratory figures. A matched comparison was **not run** because Claude skipped this arm. |
| Runtime dominates cost by 102× | Reword | The recorded pair differs by 102.476×. Model, runtime and inputs changed together. |
| Cost ordering can change with batch size | Keep | The specific pruned tree and large PTQ MLP switch order between single-flow and batch throughput. |
| Dense pruning has no practical benefit | Reword | No material size or speed gain was measured for these dense exports on the tested Pi. |
| Only trees shrink, int8 I/O saves most, and memory improves | Remove | PTQ and QAT also shrink files. QAT saved more bytes. Peak process memory did not demonstrate a benefit. |
| Use int8 and stop, never prune or compress LR | Reword | Large-MLP PTQ is a measured option. QAT also saved space, and the LR export was not a packed-int8 runtime test. |
| Every number was verified from one freeze | Remove | Earlier screens, unequal coverage, note-only checks and the export discrepancy require provenance by result. |

## Reproduction and independence

My first access to the other review was [RESULTS.md](../claude/RESULTS.md) after saving and hashing both Step 3 outputs. I then read the two CSVs and reviewer scripts. Neither excluded conversation was opened. The two frozen local files remain unchanged. No new results from this comparison have been inserted into them.

[Comparison code](03_scripts/compare.py) joins on source, target, family, architecture, compression method, level, measure and threshold. [Diagnostics](03_scripts/diagnostics.py) use the external checkpoints. [Gate follow-up](03_scripts/gate_check.py) uses the same external directory as the [rerun scripts](02_scripts/README.md). Copy the Step 4 scripts there, then run compare.py from EDI, then run gate_check.py with seed arguments 3 4 5 6 7 8 9 in that external script folder with the project interpreter, legacy Keras, one CPU and GPU disabled. Finish with diagnostics.py. [Ten-seed measurements](03_gate.csv) include the original three local rows.

The cloud reviewer’s broader original-data controls report FP32 and PTQ within 0.01 F1, QAT differences up to 0.11 per seed, 2,111/2,112 evasion rates identical with the remaining difference 0.00004, and margin differences within 0.04. Independent replication of those extra control runs was **not run** because the requested original-data control covered tree and LR accuracy only and the raw cloud controls were not supplied. Matching the published CSV columns is a separate check.

