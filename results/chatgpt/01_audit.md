# Independent audit of the EDI data, method and paper

## Findings in order of severity

**The four clean decision-tree effects reproduce. The paper overstates what they establish.** All four arise on two NetFlow transfers with a severe duration anomaly. The security analysis drops one of two targets per Bot-IoT comparison, and the neural pruning sweep shares weights across levels. I would retain the observed tree differences as conditional results and revise the central claims before submission.

### 1. Every positive NetFlow duration is in a narrow, implausible band

**Certain about the values and model exposure. Likely a measurement or encoding artifact. Cause unknown.** Across 1,301,768 rows in the eight NF source and target files, all 495,893 positive durations lie between **4,188.285 and 4,294.967 seconds**. There are no positive sub-hour flows. NF-UNSW's target starts at 4,294.342. The upper endpoint is close to 2³² microseconds expressed in seconds (4,294.967296). That is a reason to investigate timestamp arithmetic, not proof of a specific overflow. `rerun_matrix_v2.py` and `d1_resample_nf_botiot.py` divide a field named `FLOW_DURATION_MILLISECONDS` by 1,000. A unit conversion alone cannot explain the empty interval.

This affects **all four** clean positives, both neural and tree comparisons on those transfers, and the physical interpretation of security budgets. For seed 0 the unpruned trees consult duration on 154,320 of 250,000 NF-ToN-IoT target rows and 159,120 of 250,000 NF-CIC2018 rows. On NF-CIC2018, duration is zero for 211,179/220,054 benign rows and 5,255/29,946 attacks. The feature is strongly associated with the label.

I rescored the saved trees on the original test sets and separately inspected target subgroups. The following are **exploratory** differences of macro-F1 changes, keeping the same-network side fixed. Every target row retains its original multiplicity. Subgroup prevalence differs and macro-F1 is nonlinear. These are sensitivity checks, not an estimate of the effect of correcting duration.

| Transfer and target node reduction | Full Δgap | Zero duration | Positive duration | No exact training feature match |
|---|---:|---:|---:|---:|
| NF-BoT-IoT → NF-ToN-IoT 40% | +0.019423 | +0.026422 | −0.000047 | +0.019013 |
| Same 60% | +0.027427 | +0.039674 | −0.004819 | +0.016277 |
| Same 80% | +0.022847 | +0.030101 | +0.002913 | −0.003812 |
| NF-ToN-IoT → NF-CIC2018 80% | +0.011079 | −0.035860 | +0.099206 | +0.009157 |

The last row changes sign between duration groups. The third changes sign on previously unseen vectors. Neither observation proves what a retrained model would do. Verify original timestamps and the extractors before treating these as effects of network novelty. Evidence in [tree_gaps.csv](tree_gaps.csv), [tree_metrics.csv](tree_metrics.csv) and [features.csv](features.csv).

### 2. The MLP pruning levels do not start independently

**Certain about weight sharing in the installed environment. High confidence about carry-over in the recorded sweep.** `Phase 2/scripts/compression_sweep.py` loads a parent once at line 269, passes it through the ordered pruning loop at 307, and wraps and fits that same model in `do_prune` at 229. There is no reload or weight reset in the loop. The configuration specifies 15 fine-tuning epochs at each level. With the saved large Bot-IoT seed-0 MLP and the project's TensorFlow 2.21.0 / TFMOT 0.8.1 environment, both the 20% and 40% wrappers shared **8/8 trainable variables** with the loaded parent, including after stripping the wrappers. [Identity check](identity.txt) used no training or weight assignment.

Consequently later levels can inherit earlier fine-tuning and pruning. Unchanged parent files on disk do not protect the in-memory weights. The measured artifacts remain valid observations of that sequence. The effect of a particular sparsity alone cannot be separated from its training history. This affects pruning, prune-then-int8, their security comparisons and the deployment rule. PTQ is exported before this loop. The tree arm is separate. The paper also overgeneralizes the representative-data rule. PTQ uses it, while QAT explicitly uses learned ranges in the conversion code. An independent-level experiment would reload the same parent for each level and include an equally fine-tuned unpruned control.

### 3. Security aggregation silently drops one target per group and confuses relative change with damage

**Certain.** `Security/scripts/evasion_analyse.py` line 223 and `margin_analyse.py` lines 207 and 308 index each source group by `same` or `cross`. Bot-IoT has two cross pools. One overwrites the other, and which survives depends on row order. Of 12 possible primary evasion comparisons per Bot-IoT target, only 6 survive for each. For unreachability the saved counts are 7 for IoT-23 and 5 for TON_IoT. Pairing by target in Phase 3 avoids this bug. I restored the full target key, checked every retained primary and auxiliary gap against the summaries, and used the project's combined floor. The numbers below use fixed 0.5 and the primary joint direction (`all`).

| Metric | Saved gap comparisons | All directions | Saved above floor | Corrected above floor | Restored Bot-IoT → TON_IoT 40% gap |
|---|---:|---:|---:|---:|---:|
| Evadability | 36 | 48 | 4 negative | 5 negative | −0.449207 |
| Unreachable fraction | 36 | 48 | 3 positive | 4 positive | +0.839193 |

The relative sign survives. **Nine metric results describe five distinct direction/level combinations.** They are correlated. At NF-BoT-IoT → NF-ToN-IoT 80%, evadability **fell** by 0.119377 at home and 0.603716 away. Unreachability **rose** by 0.115723 and 0.607910. Robustness improved on both sides by these measures. The paper counts this as damage at home. Also, among the auxiliary directions, the retained duration-only NF-ToN-IoT → NF-CIC2018 80% unreachability gap is −0.146322, opposite to the primary sign.

Security uses the square root of the sum of squared side floors, ignoring within-seed covariance. Computing the floor on the paired cross-minus-same differences instead gives 7 evasion and 4 unreachability primary crossings, including two more MLP comparisons. This is a sensitivity analysis. The corrected comparison above keeps the published rule. See [security_gaps.csv](security_gaps.csv) and [security_pairs.csv](security_pairs.csv).

### 4. The accuracy denominator counts models compared with themselves

**Certain.** Of 116 cells, **16 compare an uncompressed reference to itself**. These supply 104 of 964 paired rows. The actual compression comparison is **4 positive conservative crossings in 100 cells**, with 860 seed pairs. Of the reported 70 nulls, 16 are identities, 7 more have zero measured spread (4 logistic, 3 tree), and 47 have a positive floor they do not clear. Zero spread is not evidence of no change. At Bot-IoT → IoT-23 40% tree reduction the stored Δgap is −0.0181 with zero spread. The code requires the floor to be strictly positive.

The four positive results span **two directions**, three levels of one transfer in Panel 1 and one level in Panel 2. Model seeds alone vary. There is one sample and split, no independent network replication at each level, no multiplicity control and no Rule 6 bootstrap intervals for the central comparisons. The χ² calculation assumes independent normal seed effects, a strong assumption for three tied or near-tied tree fits. A detectability rule applied to the same observed spread does not supply a confidence interval for performance on new networks. Treat the counts as descriptive. [Clean reductions](clean.csv)

### 5. Testing reuses calibration data and depends on highly repetitive inputs

**Certain about overlap. Direction of bias unknown.** `Phase 1/scripts/harness.py` lines 162 and 244 recreate exactly the same stratified 10% for calibration and testing. Phase 1's calibrated same-network score reuses labels. Phase 3 correctly suppresses that score and uses fixed 0.5, which avoids threshold selection bias there. However, `compression_sweep.py` line 175 draws **200 of those test rows per source** for PTQ range calibration, including prune-then-int8. The deterministic draw contains **0 benign Bot-IoT**, 55 benign NF-BoT-IoT and 38 benign NF-ToN-IoT rows. This is unlabeled exposure to test inputs on the compressed side. It does not explain the four tree findings. I found source-only scaling and no target-based weight fitting in the reviewed pipeline.

Bot-IoT has just **10 benign test rows**. Of its 15,000 held-out rows, 14,109 differ from a training row by at most 1 ms in duration with the other five encoded features identical. For the two NF transfers, **99,787** and **61,547** target rows respectively have exact training feature matches. Many also match an opposite label. This is compatible with unrelated flows collapsing to the same six values. It does not establish shared raw packets. The study contrasts a deduplicated same-network distribution with frequency-weighted external traffic. That follows Rule 3, yet the resulting gap also reflects class prevalence and repetition. Gate selection on these same targets further limits claims about future unseen networks.

### 6. The conversion check misses a material change in ranking

**Certain about the recorded mismatch. Cause unresolved.** All 80 paired cross-network MLP parents agree on fixed-threshold macro-F1 at stored four-decimal precision. **32 differ in ROC-AUC**. For Bot-IoT → IoT-23, MLP(32,16), seed 7, both report macro-F1 0.5143 against baseline 0.4690. Keras ROC-AUC is **0.5228**, TFLite **0.6734**. This changes one seed's Rule 6 verdict. That architecture did not decide Gate 2. The comparison cannot establish exact score equivalence or exclude conversion, precision or provenance issues. Phase 3 still compares siblings within its own runtime. See [exports.csv](exports.csv).

For trees and logistic regression all 84 Phase 3 cross records label 0.5 as the source-calibrated threshold. Phase 2 omits their thresholds and Phase 3 defaults to 0.5. All 24 corresponding Phase 1 parent records have a different fitted threshold. The security loader has the same fallback. This affects secondary metrics and counts of distinct curves, not fixed-0.5 results.

### 7. The security rates describe a narrower experiment than the paper claims

**Certain about the calculations, high confidence about their limits.**

- The reported per-flow union credits a success if any of six settings worked on that flow. A fixed policy with no feedback cannot generally know which one worked. The union measures observed record-level reachability. It is neither an achieved no-feedback rate nor a proven bound on real attacks. The code samples a finite set of directions and budgets. It rounds packet counts, permits fractional byte values, and enforces a lower bound on added bytes. It does not establish packet feasibility or exhaustive coverage. No attack replay was required for this audit.
- The comparison is conditional on each model's own detections. At NF-BoT-IoT → NF-ToN-IoT 80%, seed 0, the denominator changes from 67,417 to 58,026. A change in which attacks are caught can change the rate. Margins also subsample up to 2,048 eligible rows per measurement. The sweep and margin are related measurements, with different grids and samples.
- `Security/03_EVASION_SPEC.md` criterion 2 still requires a maximum one-sided discrepancy of 0.03. **20 of 1,298** exceed it, with maximum 0.305566. The verification script instead checks a diagnostic after the inequality failed. The changelog records the revision. Six green checks under the revised verifier do not mean all original preregistered tests passed. The maximum absolute discrepancy of 0.597283 combines grid and sample differences.
- Criterion 5 requires excluding failed fp32 cells. `verify_evasion.py` lines 205–213 counts failures but tests field presence. The published 28.4% logistic result is the unfiltered mean. Two fixed-threshold cells fail, Bot-IoT → TON_IoT (F1 0.483829, baseline 0.491043, AUC 0.535818) and NF-BoT-IoT → NF-ToN-IoT (0.401562, 0.390253, 0.217565). Excluding them gives **19.23%**. On the five common passing pool comparisons, the tree gives 50.30%, small MLP 70.93%, large MLP 74.02%. The ranking survives. [Family comparison](family.csv)
- The adaptive comparison in `evasion_analyse.py` lines 516–536 takes a **maximum** on one side and a **mean** on the other. Its lookup also omits architecture and source. The 22 stored group differences average +0.390788 with maximum +0.743455. These do not identify a matched effect of feedback.

## Independent data and split checks

[Pool totals](pools.csv) · [All six features by label](features.csv) · [Label diagnostics](labels.csv) · [Frequent vectors and opposite labels](frequent.csv) · [Splits](splits.csv) · [Overlap](overlap.csv)

The manifest and all 16 active files match the full SHA-256 checksums in `Phase 0/FROZEN_HASHES_PRE_PURGE.json`. Row counts, benign counts and target baselines agree with the live manifest. I examined **2,846,361 rows**, including every active source and target. The archived v2.0 backup is outside this population. Its schema appeared in the initial parquet metadata listing. No backup rows were used. Labels are 0 benign and 1 attack. The 192 feature summaries include type, distinct and repeated counts, modes and frequencies, every protocol count, numeric ranges, minimum positive, zeros, and lower order statistics at 1%, 50% and 99%. Empty CSV fields mean inapplicable or no positive value.

| Dataset | Source benign / rows | Source conflicting vectors | Target benign / 250,000 | Target extra copies | Target conflicting vectors | Rows in conflicts | Minimum errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bot-IoT | 101 / 150,000 | 0 | 35 | 83,448 | 1 | 261 | 1 |
| TON_IoT | 6,078 / 150,000 | 3 | 8,799 | 144,312 | 19 | 69,138 | 2,061 |
| IoT-23 | 34,818 / 120,225 | 4,258 | 29,228 | 223,349 | 344 | 168,017 | 9,834 |
| UNSW-NB15 | 68,034 / 124,368 | 538 | 90,223 | 129,061 | 514 | 11,425 | 3,311 |
| NF-BoT-IoT | 12,084 / 45,270 | 321 | 880 | 241,031 | 13 | 12,023 | 181 |
| NF-ToN-IoT | 18,616 / 88,846 | 827 | 89,994 | 218,075 | 292 | 151,063 | 10,090 |
| NF-UNSW | 32,952 / 49,987 | 372 | 240,021 | 233,216 | 60 | 1,614 | 78 |
| NF-CIC2018 | 86,662 / 117,665 | 809 | 220,054 | 208,320 | 398 | 94,410 | 1,222 |

Extra copies are repeats beyond the first identical six-feature-plus-label row. **Every source has zero** before encoding. Conflict counts use just the six raw features. Minimum target errors sum the smaller label count per vector, a lower bound for deterministic classifiers restricted to those inputs. For example, TCP with duration and both byte counts zero, one source packet and no destination packet appears in IoT-23 with 110,592 attack and 9,307 benign labels. In TON_IoT it occurs with 59,850 attack and 1,453 benign labels. This is ambiguity, not necessarily mislabeling.

**Units and plausibility**

- Protocol is categorical. The harness preserves TCP, UDP and ICMP and pools the rest. UNSW-NB15 source attacks alone have 129 raw protocol values. Encoding creates 580 extra labeled source copies on that dataset. No blank protocol, missing value, nonfinite number, negative numeric value, fractional packet count or fractional byte count was found in the frozen files.
- Duration is nominally seconds. NF values are on the millisecond grid, whereas the two Bot-IoT target labels have minimum positive durations of 0.000216 and 0.000001 seconds. A zero duration can reflect resolution. Source and destination volumes are nominally bytes and counts are packets. Zeek `orig_bytes/resp_bytes`, Argus `sbytes/dbytes` and NF `IN_BYTES/OUT_BYTES` map to the same column names. The mapping does not prove identical header coverage, orientation or counter semantics. Bot-IoT source has no zero source bytes. IoT-23 target has 247,241/250,000 (98.8964%) zeros. **99.5% applies to attacks only** (219,645/220,772).
- No positive bytes with zero packets in that direction were found. Both packet counts are zero for 23,133 attack and 12 benign IoT-23 target rows, and 1,291 benign TON_IoT target rows. These cannot describe a fully observed nonempty exchange if the counters are literal. Payload-free packets are possible. For example, 196,511 IoT-23 target attacks have outgoing packets with zero outgoing bytes. The same target has 127 attacks above 65,535 source bytes per recorded source packet. This is a plausibility flag, not a universal hard bound on flow counters. [Label diagnostics](labels.csv) gives both directions by class.
- **Rule 5 discrepancy, certain in code.** `Phase 0/scripts/rerun_matrix_v2.py` (`clean`), `rebuild_ton23.py` line 25 and `Phase 1/scripts/d1_resample_nf_botiot.py` lines 85–89 fill invalid numerics with zero and drop missing labels. The contract says to drop rows with missing features. `load_iot23.py` converts dashes to missing first. Missingness and measured zero cannot be separated afterward. Raw missingness counts, original units and attack-type coverage checks are **not run** because the raw captures were purged per `PURGED_DATASETS_INVENTORY.json` and the frozen schema lacks attack subtypes and identifiers.

**Split diagnostics** use the source row order, stratification by label, 10% holdout and split seed 11. There is no shared source row index and no exact raw same-label training match in any of the eight reconstructions. The four Phase 1 sources are marked with an asterisk. Other source splits are diagnostic reconstructions only. Near means identical encoded protocol, byte and packet counts, with nonzero nearest absolute duration difference ≤1 ms. Exact matches take precedence. [Overlap](overlap.csv) adds 10 ms, unrestricted duration, tree float32, opposite-label and class-specific results, including all seven Gate 2 candidates.

| Source | Test rows | Raw exact six | Encoded exact six | Encoded same label | Near |
|---|---:|---:|---:|---:|---:|
| Bot-IoT* | 15,000 | 0 | 0 | 0 | 14,109 |
| TON_IoT | 15,000 | 1 | 1 | 0 | 9,521 |
| IoT-23 | 12,023 | 751 | 751 | 0 | 9,783 |
| UNSW-NB15* | 12,437 | 95 | 145 | 49 | 5,106 |
| NF-BoT-IoT* | 4,527 | 49 | 49 | 0 | 1,736 |
| NF-ToN-IoT* | 8,885 | 139 | 139 | 0 | 1,060 |
| NF-UNSW | 4,999 | 71 | 71 | 0 | 404 |
| NF-CIC2018 | 11,767 | 149 | 149 | 0 | 1,019 |

| Final cross test | Exact six | Same label | Opposite label | Near |
|---|---:|---:|---:|---:|
| Bot-IoT → IoT-23 | 0 | 0 | 0 | 0 |
| Bot-IoT → TON_IoT | 0 | 0 | 0 | 0 |
| NF-BoT-IoT → NF-ToN-IoT | 99,787 | 44,285 | 87,575 | 116 |
| NF-ToN-IoT → NF-CIC2018 | 61,547 | 51,820 | 30,887 | 17 |

A target row may match both labels in training. Shared sessions, hosts, time windows and capture identity checks are **not run** because those keys were removed. The MLP source training side includes its internal validation slice. Its scaler is fit before the internal validation split. MLP training uses class weights in place of Rule 11's literal oversampling recipe. Those procedures need not give identical optimization. I found no basis to treat near matches as proven identity leakage or to deduplicate the external targets.

## Ten published numbers independently recomputed

Published values come from `SUBMISSION/paper/main.tex`, Results and Noise Floors. I used Phase 3 per-seed records and independently rescored the 45 saved tree artifacts. All **105** full-pool evaluations matched the stored macro-F1, baseline and ROC-AUC to four decimals. Security uses per-seed counts from `results_evasion_records.json` and non-null entry counts from `results_margin_records.json`. No security model inference was repeated.

| # | Quantity | Published | Recomputed from records or formula | From saved trees |
|---|---|---:|---:|---:|
| 1 | NF-BoT-IoT → NF-ToN-IoT, tree 40%, Δgap | +0.0194 | +0.019400 | +0.019423 |
| 2 | Same, 60% | +0.0275 | +0.027467 | +0.027427 |
| 3 | Same, 80% | +0.0228 | +0.022833 | +0.022847 |
| 4 | NF-ToN-IoT → NF-CIC2018, tree 80%, Δgap | +0.0111 | +0.011133 | +0.011079 |
| 5 | Bot-IoT → IoT-23, parent tree evadability | 0.4% | 0.374530% | not run¹ |
| 6 | Same at 60% reduction | 100.0% | 100.000000% | not run¹ |
| 7 | Bot-IoT same-network, 40% tree evadability | 64.9% | 64.942836% | not run¹ |
| 8 | Bot-IoT → IoT-23, parent tree unreachable | 99.6% | 99.576823% | not run¹ |
| 9 | SD multiplier at n=3 | 6.28× | 6.284735× | formula only |
| 10 | SD multiplier at n=10 | 1.83× | 1.825610× | formula only |

¹ The security records contain the required numerators and denominators. I used these for rows 5–8. A new attack experiment is outside this data and method audit. The 372,736 pooled baseline margin entries also reproduce. These are model-flow observations, not necessarily unique flows. The stored union counts are sufficient for the rates, but per-flow intersections cannot be reconstructed from per-budget totals.

**All ten match at published precision using the recorded inputs.** Row 2 rounds to +0.0274 from full-precision predictions. The harness rounds individual F1 scores before subtraction. This changes the last displayed digit and some floors, without removing any of the four positive crossings. Levels are requested fractions of nodes removed, not the actual `ccp_alpha` values. For example, NF-BoT-IoT seed 0 uses alpha 0.00013567930370307412 at the 60% level, reducing 249 nodes to 101.

**Calculation.** For seed i, take `dᵢ = (F1_same_child − F1_same_parent) − (F1_cross_child − F1_cross_parent)` at threshold 0.5. With sample standard deviation s of these differences, the primary floor is `2.8 s / √n`. The conservative floor multiplies it by `√[(n−1) / χ²_quantile(0.025, n−1)]`. This is the upper endpoint of a two-sided 95% interval for SD under the normal model. The implementation uses rounded multipliers and tests `|mean(d)| > floor > 0`. Exact quantiles leave the recorded conservative count unchanged. For row 1, the stored-score SD is 0.000173205, primary floor 0.000280, rounded-factor conservative floor 0.0017584 and saved-prediction conservative floor 0.002170 using the exact factor.

For the primary security comparisons I first divide the recorded union successes by that variant's clean detections per seed, then average across seeds. Unreachable fraction is the null count divided by eligible margin entries. I compare children with their own parent, then subtract same from cross. The primary joint direction and fixed 0.5 are essential to reproducing the counts. The `all` direction is one joint setting, not a union of directions.

## Claim-by-claim verdicts

| Claim in abstract, results or conclusion | Verdict and evidence |
|---|---|
| No bidirectional transfer. Four directions from three sources. | **Supported within the screens.** The historical Phase 0 `results_matrix_v2.json` gives 50 valid directions, 10 with any model passing, 6 with both a tree-family and NN pass, and zero reciprocal pairs even under the any-model test. Phase 1 evaluated seven candidates and four passed DT plus LR or the large MLP. These are different screens. The claim that always predicting attack scores 99.94% on Bot-IoT needs a denominator. It scores 249,965/250,000 (99.986%) on the frozen target and 14,990/15,000 on the source holdout. The first precedes the v2.1 NF-BoT-IoT rebuild. A full v2.1 rescreen was **not run** because it requires training. The proposed structural explanation about attack-rich sources and benign-heavy targets is untested. |
| Eight datasets and an entirely prefrozen design | **Incorrect as written.** The live eight-dataset list includes NF-UNSW, not a separate raw CSE-CIC-IDS2018 alongside NF-CIC2018. Rule 12 was added after Phase 0. `train_phase1.py` and `gate2.py` document the smaller second screen. Panel 2 contributes one of the four headline positives despite the text promising separate treatment. |
| 783 compressed variants evaluated on every axis | **Incorrect.** 783 distinct accounting IDs include 78 reference models, leaving 705 non-reference IDs. There are 723 accuracy IDs after excluding 60 int8-I/O variants, 354 security IDs and 279 hardware IDs. The trade-off table has only 12 of 27 technique/level rows with all three axes. |
| Clean penalty is narrow and confined to trees | **Supported as a fixed-split observation.** All four positives reproduce, with three in Panel 1 and one in Panel 2. The 46 primary and 27 conservative crossings include narrowing as well as widening. No MLP widening clears the conservative floor. This is not evidence of MLP equivalence or of a general causal effect. Concentration is a descriptive analogy to Hooker, with no test of memorization. |
| 41 narrowings and their decomposition | **Counts supported.** The 21 same-side losses, 2 both-side losses and 18 cross gains reproduce using the 0.005 dead band. The latter split 6/6/6 by the 0.01 AUC cutoff. A nearly flat aggregate AUC cannot establish a pure calibration mechanism. Two positive tree cells themselves have mean cross AUC changes of −0.006267 and −0.009500 inside that band. |
| The largest effect was +0.0608 and missed the conservative floor | **Largest positive only.** +0.060830 divided by 0.057598 gives 1.06×. The largest absolute change is −0.239110 for the large Bot-IoT → IoT-23 MLP, prune-then-int8 40%. |
| 32 pruning cells lost passes | **Incorrect.** Fewer passing seeds occur in 17 plain pruning, 11 prune-then-int8, 3 QAT and 1 PTQ cell. Losing some seed passes also does not imply the entire cell failed. |
| Pi evidence, pruning size, speed and memory | **Supported for these files and runtimes.** 342 runs, 279 IDs, zero rejected. Eight dense pruning cells have unchanged mean size and absolute latency changes of 0.1221–0.4273%. The 24 MLP mean peak RSS values span 42,767–43,682 kB. The cited 892× compares process RSS with model size, not isolated interpreter allocation. Memory and energy benefits were not demonstrated. |
| Runtime dominates by 102× and ranking reverses | **Observed range and specific inversion supported, attribution overstated.** The selected LR versus small PTQ MLP ratio is 102.476×. Across all mean cells the extreme ratio is 102.783×. Model, library and inputs change together. `pi_benchmark.py` uses synthetic normal inputs and the sklearn benchmark uses prepared rows. The 80%-reduced tree takes 33.37× the large PTQ MLP's single-flow time and handles 2.58× its batch-1024 throughput. The small MLP still beats that tree in batch throughput. |
| PTQ benefits the large MLP. Only tree compression shrinks files. Int8 I/O saves most. | **First supported, last two false.** Large and small PTQ per-flow ratios are 0.8352 and 0.9937. Large PTQ saves 28,105 bytes, large QAT 32,799 and large int8 I/O 28,465, rounded from means. Int8 I/O is 4.90× and 7.14× slower in the tested client. The QAT artifact is smaller. |
| Tree pruning severely damages security, with the opposite cross-network effect | **Supported in specific cells only.** The Bot-IoT → IoT-23 60% and 80% examples reproduce. The 0.995768 unreachable loss divided by 0.015144 is 65.75×. At 40%, home evadability rises from 9.3370% to 64.9428%. Away it moves by +0.000110, hidden by rounding. Seed 0 has 24 controllable splits out of 33 in a 67-node parent. Counts do not prove a causal mechanism. Findings 3 and 7 qualify the reversal and scope. |
| Non-monotonicity and union ratios | **Partly supported.** 518/1,298 complete stored curves decrease at least once (39.9%). Counts include repeated threshold settings. The reported 1.53× is reproducible for Bot-IoT → TON_IoT 40%, seed 0. Against its last budget the ratio is 14.85×. These are examples, not overall factors. A decrease at a particular setting does not mean extra optional budget hurts the best achievable result. |
| The deployable MLP is the easiest to evade | **Supported as a mean under this measurement.** Fixed-threshold fp32 rates across the three same and four cross pools are 28.4% LR, 47.8% tree, 65.8% small MLP and 69.5% large MLP before exclusions. The ordering survives common-pool filtering. The assertion that the family spread exceeds any compression effect contradicts the 0.374530% to 100% example. This is not a comparison on a common set of detected attacks. |
| Stop at PTQ, never prune, only shrink trees for storage, never compress LR | **A conditional recommendation.** The saved classifications tally 9 not worth it, 7 unresolved, 6 trade-offs and 5 free. The large PTQ choice has measured benefits. Large QAT is also classified free, with bigger savings. Plain pruning has no measured material benefit here. LR's +148 bytes reflect saving dequantized float64 weights plus metadata and an integer list. It was not a packed-int8 runtime test. A universal rule or a security guarantee does not follow. |
| Every number is machine-checked and all results derive from the current freeze | **Incorrect.** `Phase 5/scripts/verify_paper.py` uses note-only entries for several security and hardware statements. The earlier screen, revised criteria, denominator errors and export discrepancy preclude this wording. |

## Evidence and reproducibility

All tables above use the following provenance unless the text identifies the historical screen. Active data version `v2.1-2026-09-06`, sample seed 7, split 11, tree and logistic model seeds 0–2, MLP seeds 0–9, Pi model seeds 0–2. PTQ representative sampling uses generator seed 0. Source priors are given as exact counts in the pool table. The historical screen uses the v2.0 matrix, sample 7, split 11, model 0–2. No new random model fits were made.

- [pools.py](pools.py) reads only manifest-listed pools and reconstructs the stratified split. It writes per-pool and per-comparison JSON checkpoints and the six data CSVs.
- [trees.py](trees.py) uses saved local tree files for inference, recomputes confusion matrices, macro-F1, trivial baseline and tie-aware ROC-AUC, and checkpoints each source/test pair. Use trusted joblib files only.
- [records.py](records.py) reduces the Phase 0 matrix, Phase 1 matrix, both Phase 2 accounting files, Phase 3 records, both Security record files, three Pi benchmark files and the Phase 5 trade-off rows. [Paired seed inputs](security_seed.csv) · [Curves](curves.csv) · [Hardware](pi.csv). The security gap output includes indicators for original coverage and both choices of floor.
- [checks.py](checks.py) compares exports, reconstructs [Gate 2](gate.csv) and checks family inclusion. [identity.py](identity.py) separately verifies shared variables on the project environment. None of these scripts imports or runs the project's implementation.
- To reproduce, copy the five Python files to a **new external folder** and run them from EDI in the order above with `python -B` and the external script path. For the identity check use `.venv\Scripts\python.exe -B`. Resume with the same external folder and unchanged inputs. Use a fresh folder after input changes. Audit analysis used Python 3.14.7, pandas 3.0.5, NumPy 2.5.1, PyArrow 25.0.1, SciPy 1.18.1 and sklearn 1.9.0. The identity check used Python 3.12.10. Work ran sequentially on CPU with thread limits and external checkpoints.
- Retraining, re-export, new Pi runs, packet-level tests and new attack runs were **not run** because this was an audit of saved evidence. Fresh bootstrap intervals were **not run** because row-level resampling cannot supply the missing capture or split variation and the requested audit uses measured results. Independent preregistration verification was **not run** because local files alone cannot establish chronology. No raw-source causal diagnosis or corrected-model performance is claimed.
- I saw no content from `results/claude`, `claude-convo.txt` or `part2.txt`. The only project writes were new deliverables under `results/chatgpt`. No prior files were edited, moved or deleted. No commits or pushes.
