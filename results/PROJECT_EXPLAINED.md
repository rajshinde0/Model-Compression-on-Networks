# The whole project, explained from Phase 0 to Phase 5

31 December 2026. **Source material for writing the research paper.** Everything the project did, why, what came out, what survived the corrections and what did not.

**Three things to know before you use this file**

1. **Your paper draft can't be patched, it has to be rewritten.** Most of its headline results failed when they were tested on 20 train/test splits instead of one. The facts are strong enough for a paper, but it is a different paper. Section 14 recommends which one. **You have not decided that yet, so treat it as a recommendation.**
2. **Six references in the draft are wrong, including the numbers in your introduction.** The "95.63%" and "30.45%" credited to Cantone et al. are not their results. Section 3.4 has the corrections.
3. **At least one project with almost the same title as half of your study exists on GitHub.** I could not open it. Read it before you claim to be first (section 3.3).

**How to read the numbers**

| Mark | Meaning |
|---|---|
| **Main result** | `duration` removed from the four NF datasets. This is the version to report |
| **Side check** | `duration` repaired in the NF datasets. Report it beside the main result. Models trained on Bot-IoT are the same in both |
| **Established**, or \* | The change is unlikely to be chance: q at or below 0.05 over 20 splits |
| [low, high] | Lowest and highest of the 20 splits |
| **RECORDED** | Measured once in November with the original models and not measured again |
| **OLD** | From the original single-split study. History only, don't quote it as a finding |
| (certain), (likely), (guessing) | How sure I am. Measured numbers are certain. Explanations usually are not |

Paths that begin with `new results/` or `old results/` are next to this file, in the `results` folder. Paths that begin with `DOCUMENTATION/` are in the project folder.

"Own network" is the network a model was trained on. "Unseen network" is a different one. "Large network" and "small network" mean the two neural networks (128, 64, 32 units and 32, 16 units). "Tree" is the decision tree.

## Contents

1. The project in one page
2. The problem, the question and the gap
3. Related work, checked
4. System architecture
5. The data
6. The project phase by phase
7. Methods, ready for the paper
8. All current results
9. What the results mean
10. Strengths, weaknesses, pros and cons
11. Limitations
12. What the paper must disclose
13. Old claims you must not use
14. Which paper to write (recommendation)
15. Section-by-section plan for the paper
16. Questions a reviewer will ask
17. Reproducibility
18. Ethics and safety
19. Future work
20. Timeline
21. The project's own mistakes
22. Glossary
23. References and their status

Appendices: A. every gap comparison, B. every evasion comparison, C. the 31 statements you can write, D. the original screening gate

---

## 1. The project in one page

**Working title:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection.

**The idea.** Small IoT gateways need small models, so intrusion detectors get compressed: weights are stored as 8-bit integers, connections are removed, trees are cut back. People then check the compressed model on the same kind of traffic it was trained on. This project asks what that check misses. It trains a detector on one network, compresses it, and tests both versions on the same network, on a different network, and against an attacker who changes the traffic. It also measures the real cost on a Raspberry Pi 3 B+.

**What was built**

| | |
|---|---|
| Datasets screened | 8, with 6 features that all of them share |
| Train/test directions tried | 50 valid ones. 4 kept |
| Model types | Decision tree, logistic regression, two small neural networks |
| Compression methods | int8 after training, int8 with int8 input and output, quantization-aware training (QAT), pruning, pruning then int8, tree pruning, int8 weights for logistic regression |
| Original study (OLD) | 144 base models, 705 compressed models, one train/test split |
| Corrected study (current) | 20 splits, 300 jobs, plus 120 jobs that restart pruning from the original network |
| Raspberry Pi (RECORDED) | 342 runs on 279 models, none thrown away |
| Live capture | 891 real flows scored on the Pi. No attack labels, so it only shows that the pipeline works |

**What came out, in six lines**

1. **int8 conversion can silently break a detector.** On Bot-IoT, where only 101 of 150,000 training flows are benign, the usual recipe of 200 random calibration flows broke the network on 12 of 20 splits. It then called every benign flow an attack. At least 5 benign calibration flows prevent that, and 10 are safer.
2. **Pruning a decision tree makes its detections easy to evade.** For Bot-IoT to IoT-23, the share of detected attacks that can be hidden rises from 18.0% to 85.0%, while F1 on normal traffic does not move (+0.002).
3. **The original headline did not survive.** The four "compression hurts unseen networks more" results came from one split. Over 20 splits none of them is established in both versions of the data.
4. **Most compression effects on the gap can't be told apart from chance** (57 of 100), and most of the rest are threshold effects and not better detection.
5. **Pruning a neural network saves 0 bytes** in a normal TFLite file. int8 makes the large network 2.3 times smaller and QAT 3.0 times.
6. **The NF datasets have a broken `duration` field.** Every value is 0 or between 4,188 and 4,295 seconds.

---

## 2. The problem, the question and the gap

### 2.1 Why it matters

- IoT devices rarely run security software, so detection moves to a gateway: a cheap box with little memory and no accelerator.
- A detector on such a box is usually compressed. It is also usually trained somewhere else, on someone else's network.
- So the model that runs is **compressed and away from home at the same time**. Most papers test one of these, not both.
- A wrong result is quiet. The file loads, the accuracy report looks fine, and the detector misses attacks or raises an alarm on everything.

### 2.2 The research questions

| | Question | Short answer today |
|---|---|---|
| RQ1 | Do detectors transfer to another network at all? | Rarely. 10 of 50 directions pass with at least one model, 4 pass the stricter rule, and 0 of 25 pairs work both ways |
| RQ2 | Does compression widen the gap between own and unseen network? | Not established in general. 57 of 100 comparisons show nothing, 41 narrowed, 2 widened slightly, and those 2 disappear in the side check |
| RQ3 | What does compression save on real hardware? | int8 and QAT save space on the large network. Network pruning saves nothing. int8 makes only the large network faster |
| RQ4 | Does compression change how easily an attacker can hide? | For trees trained on Bot-IoT, yes and strongly. For int8 networks, not established in the main result |
| RQ5 (added in December) | How far do the usual checks mislead: one split, one threshold, one calibration sample? | A lot. Each of the three produced a wrong conclusion in this project |

RQ5 was not planned. It came out of the corrections, and it is now the best-supported part. **(likely)**

### 2.3 The gap in the literature

- Cross-network papers show that detectors fail elsewhere, but they don't compress them.
- Compression papers report small files and high accuracy, but on the network they trained on.
- Robustness papers on compressed models mostly use images and gradient attacks.

Three claims of novelty that the evidence supports, with how sure I am:

| Claim | Status |
|---|---|
| The same trained detector, before and after compression, tested on its own and on an unseen network, with 20 splits and a corrected test | I found no paper that does all of this **(likely)** |
| int8 conversion of a detector collapses to "everything is an attack" when the calibration sample has almost no benign flows | The general idea that calibration data matters is known (section 3.2). I found no report of this collapse in intrusion detection **(likely)** |
| `duration` in the NF-v2 datasets is unusable | I found no report of it **(likely)**. Check it on a fresh download before you publish it (section 5.4) |

---

## 3. Related work, checked

Papers marked "read" were opened on 30 December, or checked against their PDFs in September. That means the relevant parts and not every page. "Found" means that the title and listing exist, but I did not read the content.

### 3.1 Cross-network detection without compression

| Paper | What it does | Main number | Status |
|---|---|---|---|
| Cantone et al., IEEE Access 2024 | Four CIC and LycoS datasets, four classic models, trained on one and tested on another | Average **MCC 94.63% within a dataset, 29.35% across** | read |
| Ismail et al., IEEE Access 2025 | TON_IoT to WUSTL-IIoT-2021, 7 shared features, one direction | Accuracy 80 to 96%, no trivial baseline | read in September |
| Hossain et al., arXiv 2605.04407, 2026 | UNSW-NB15 and TON_IoT in both directions, 7 shared features | Random forest accuracy 0.38 and 0.40 across, against 95.08% and 99.79% within. One split | read |
| Hakim et al., arXiv 2607.00553, 2026 | **Lightweight** models trained on Edge-IIoTset, tested on Gotham 2025 and WUSTL-IIoT-2021, plus a black-box attack | F1 falls from about 0.97 to between 0.09 and 0.28 | read |
| Campos, arXiv 2611.36399, 2026 | How the choice of validation misleads in intrusion detection | CIC-IDS2017 F1 0.997 with a random split, 0.596 when whole attack campaigns are held out | read |
| Bertoli et al., arXiv 2209.00721, 2022 | Federated learning over four NetFlow datasets | Uses "naive cross-evaluation" as the baseline | read in September |

### 3.2 Compression, calibration and small detectors

| Paper | What it does | Main number | Status |
|---|---|---|---|
| Misrak and Melaku, Discover IoT 2025 | DNN-BiLSTM with QAT and dynamic quantization | 99.73% at 25.6 KB on CIC-IDS2017, 93.95% at 31.3 KB on CIC-IoT2023. **Says QAT helps generalization but never tests another dataset** | read in September |
| Devika S et al., FAST-IDS, arXiv 2512.24391, 2025 | Two-stage detector for vehicles, pruning and static quantization | Size -77.2%, time -50.05%, accuracy 97.822% | read in September |
| **Ullah et al., Computers, Materials and Continua, 2026** | **int8 after training for an IoT detector, plus FGSM, PGD and C&W attacks.** 200 calibration samples, one seed, CICIoT2023 with 2.3% benign | 99.10% before and after, 97.50% under PGD. Hardware cost is estimated, not measured. No other dataset tested | read |
| Broggi et al., arXiv 2505.14592, 2025 | Adaptive pruning for embedded detection | F1 0.945 at 329k parameters, 0.944 at 98k. One dataset, no edge device | read |
| Agbor et al., Computers 2025 | CNN-BiLSTM-DNN hybrid | not read | found |
| Huang et al., LightKD, 2026 | Distillation, structured pruning, dynamic quantization | not read | found |
| Yuan et al., arXiv 2303.13003, 2023 | How reliable int8 after training is, on images | Class-biased calibration barely moves the average but changes single classes | read |
| Rahaman et al., arXiv 2507.09687, 2025 | Calibration and class balance for LSTM text classifiers | At 3 bits the loss is under 4% with equal classes and over 7 to 8% without | read |
| Williams and Aletras, arXiv 2311.09755 | Calibration data for language models | Large differences between calibration sets | read |
| Hooker et al., arXiv 1911.05248 | Pruned image models keep their average accuracy and fail on unusual examples | The background idea of the whole project | abstract read |

### 3.3 Attacks, and the study you must read first

| Paper | Why it matters here | Status |
|---|---|---|
| **"Compressed but Not Robust? Model Compression and Feasible Evasion in NetFlow-Based IoT Intrusion Detection"**, code on GitHub under the name EdgeRobust-IDS | **Its title covers half of your study: compression, feasible evasion, NetFlow, IoT.** I could not open the page and found no published paper. Read it first. If it covers trees and pruning, finding 2 needs different wording | title only |
| Apruzzese et al., Digital Threats 2022 | Defines a realistic attacker by five things: training data, feature set, detection model, oracle, and how deep the manipulation goes | read |
| Hashemi et al., Big-DAMA 2019 | Attackers can only change their own direction of the traffic | found |
| elShehaby and Matrawy, arXiv 2306.05494 | Argues that evasion attacks stay impractical against real systems | read |
| Debicha et al., arXiv 2104.09852, 2021 | Gradient attacks on NSL-KDD: accuracy falls from 99.61% to 14.13% (FGSM) and 8.85% (BIM, PGD) | read |
| Lin et al., ICLR 2019, and Vora et al., 2023 | Quantization and pruning against robustness, on images | found |
| Arp et al., USENIX Security 2022 | Typical mistakes in security papers that use machine learning | found |

**What makes your study different from the closest ones:** Ullah et al. test int8 and attacks on one dataset with one seed. Hakim et al. test small models across networks without compressing them. Neither has 20 splits, neither compresses and changes the network at once, and neither measures on a real device. That combination is yours. **(likely)**

**A useful detail:** Ullah et al. use 200 calibration samples on data with 2.3% benign flows. That is about 5 benign flows on average, right at the edge that this project found. It supports the point that nobody reports the class mix of the calibration sample. **(guessing)**

### 3.4 Corrections to the reference list of the current draft

| In the draft | Problem | Correct |
|---|---|---|
| [1] Cantone et al., "95.63% F1 within a dataset" and "ROC-AUC dropping by 30.45%" | Both numbers appear in that paper only as **results of two other studies** in its related work | Use their own numbers: average MCC 94.63% within, 29.35% across |
| [1] in Table I, "12 cross-pairs" | They report 16 cross-dataset values from 4 models, which makes 4 pairs. The LycoS datasets are missing from the row **(likely)** | 4 datasets, 4 cross-dataset pairs. Check their Table 3 |
| [3] Sarhan et al. 2021 for the NF datasets | That paper made version 1. The project uses **version 2** (43 features, NetFlow v9, made with nProbe) | Cite "Towards a Standard Feature Set for Network Intrusion Detection System Datasets" by Sarhan, Layeghy and Portmann |
| [4] "U. Kumar et al." for CyberDetect-MLP | Wrong authors, and Table I lists the wrong datasets | T. Upender, M. Neelakantappa, C. P. Rao, J. Gera, V. L. Reddy, N. Yamsani, Scientific Reports 15, 40865, 2025. Its dataset is TON_IoT |
| [6] "A. Alzahrani et al." | Wrong authors | B. A. Agbor, B. U.-A. Stephen, P. Asuquo, U. O. Luke, V. Anaga, Computers 14(2), 58, 2025 |
| [8] "V. Hari et al." | First author missing | Devika S, V. Hari, P. Narang, T. Alladi, V. Chamola |
| [14] "M. elShehaby" | Second author missing | M. elShehaby and A. Matrawy |
| "These reach accuracy above 99% with footprints under 26 KB" | Only one result fits. The same paper reports 93.95% at 31.3 KB on its other dataset, and FAST-IDS reaches 97.822% | Give each number with its dataset |

---

## 4. System architecture

There are three parts: the study pipeline on a PC, the deployment on a gateway, and the live capture test.

### 4.1 The study pipeline

```mermaid
flowchart TD
  A["8 public datasets<br/>3 flow extractors: Argus, Zeek, NetFlow"] --> B["Preprocessing contract<br/>6 shared features, label 0 or 1"]
  B --> C["Frozen data pools v2.1<br/>checked by hash"]
  C --> D["Screening gate<br/>50 directions, 4 kept"]
  D --> E["Training on the PC<br/>tree, logistic regression,<br/>large and small network"]
  E --> F["Compression<br/>int8, QAT, pruning,<br/>pruning then int8, tree pruning"]
  E --> G
  F --> G["Paired evaluation<br/>same split, before and after"]
  G --> H["Accuracy<br/>own and unseen network"]
  G --> I["Evasion<br/>6 budgets, attacker raises 3 features"]
  F --> J["Raspberry Pi 3 B+<br/>speed, memory, file size"]
  E --> J
  H --> K["Statistics over 20 splits<br/>corrected t-test, BH"]
  I --> K
  K --> L["Decision rule<br/>Free, Trade-off, Not worth it,<br/>Bad trade, Unresolved"]
  J --> L
```

The same in words: eight datasets go in, six features come out, four train/test directions are kept. Each model is trained once and compressed several ways. Every compressed model is compared only with **its own** uncompressed version. Accuracy and evasion are measured on the PC, cost on the Pi, and a fixed rule turns the three into a verdict.

### 4.2 The detector on the gateway

```mermaid
flowchart LR
  P["Packets on the interface"] --> F["Flow meter<br/>groups packets into flows"]
  F --> X["6 features<br/>protocol, duration, bytes and packets<br/>in both directions"]
  X --> S["log(1+x) and scaling<br/>values fixed at training time"]
  S --> M["TFLite model, int8<br/>float input and output"]
  M --> T["Score at or above 0.5?"]
  T -->|yes| Y["Alarm"]
  T -->|no| N["Log only"]
```

- **It scores finished flows and blocks nothing.** A flow is only known once it has ended, so detection comes after the fact.
- **Runtime:** `ai-edge-litert` 2.2.0, one thread, one CPU core. Trees and logistic regression run in scikit-learn 1.9.0.
- **Memory:** about 43 MB for a network, about 96 MB for a tree, on a board with 1 GB. Almost all of it is the library.
- **Attack surface that is not covered:** the model files on the Pi are not encrypted and not signed. Anyone with access could copy or replace them.

### 4.3 Components

| Part | What it does | Where |
|---|---|---|
| Preprocessing contract | 12 written rules for loading, cleaning and splitting | `DOCUMENTATION/Phase 0/06_PREPROCESSING_CONTRACT.md` |
| Frozen data | One file per source and target, with hashes | `DOCUMENTATION/Phase 0/frozen/` |
| Harness | The only code that prepares features and scores models. Unchanged from Phase 1 on | `DOCUMENTATION/Phase 1/scripts/harness.py` |
| Compression sweep | Builds every compressed model from one settings file | `DOCUMENTATION/Phase 2/scripts/` |
| Cross-evaluation | Own and unseen scores for each model | `DOCUMENTATION/Phase 3/scripts/` |
| Pi benchmark | Speed, memory, temperature, clock | `DOCUMENTATION/Phase 4/scripts/` |
| Evasion and margin tests | The attacker | `DOCUMENTATION/Security/scripts/` |
| Trade-off rule | Joins the three parts | `DOCUMENTATION/Phase 5/scripts/tradeoff.py` |
| Corrected study | 20 splits, fixes, tables, figures | `results/new results/` |

### 4.4 Machines

| Machine | Used for | Not used for |
|---|---|---|
| Desktop PC, CPU only | All training, compression and accuracy tests of the original study. 144 models took 69 minutes | |
| Raspberry Pi 3 B+ (four Cortex-A53 cores at 1.4 GHz, 1 GB) | Speed, memory, live capture | Training. Accuracy |
| Cloud machine, CPU only | The corrected 20-split study | |
| GPU | nothing | No model here needs one: the largest network has 11,649 parameters |

---

## 5. The data

### 5.1 The eight datasets

| Dataset | Flow extractor | Rows used in screening | Benign | Role in the final study |
|---|---|---|---|---|
| Bot-IoT (5% subset) | Argus | 3,668,522 | 0.013% | Training, two directions |
| TON_IoT | Zeek | 1,861,600 | 3.55% | Unseen network |
| IoT-23 | Zeek | 2,426,970 | 11.73% | Unseen network |
| UNSW-NB15 | Argus | 257,673 | 36.09% | Screened, dropped at the gate |
| NF-BoT-IoT-v2 | NetFlow (nProbe) | 993,777 | 0.36% | Training |
| NF-ToN-IoT-v2 | NetFlow (nProbe) | 996,500 | 36.03% | Training and unseen network |
| NF-UNSW-NB15-v2 | NetFlow (nProbe) | 1,195,138 | 96.02% | Screened, dropped |
| NF-CSE-CIC-IDS2018-v2 | NetFlow (nProbe) | 944,686 | 88.02% | Unseen network |

- **Write "NF-CIC2018" for the last one.** The original CSE-CIC-IDS2018 was not used. The draft lists it as the eighth dataset by mistake. The eighth is NF-UNSW-NB15-v2.
- The NF datasets are the same recordings as the originals, processed again with another tool. So a transfer from Bot-IoT to NF-BoT-IoT would not be a transfer. That rules out 6 of the 56 directions and leaves 50.

### 5.2 The six features

| Feature | Meaning | Can the attacker change it? |
|---|---|---|
| `proto` | TCP, UDP, ICMP or other | No, that would be another attack |
| `duration` | Seconds from first to last packet | Yes, longer |
| `src_bytes` | Bytes sent by the source | Yes, more |
| `src_pkts` | Packets sent by the source | Yes, more |
| `dst_bytes` | Bytes sent back | No, the victim sends them |
| `dst_pkts` | Packets sent back | No |

**Why only six:** the three extractors share exactly these names. More features would tie a model to one tool, and then it could not be tested on another network. In the NF data only five are usable, because `duration` is broken.

### 5.3 Preprocessing rules that matter for the paper

1. **Bot-IoT is loaded whole and shuffled.** All 477 benign rows sit in the last of its four files. A split by file would give a model without a benign class.
2. **TON_IoT is read by column name from all 23 files.** One file has an extra column that shifts everything if you read by position.
3. **Duplicates are removed from training data before the split.** Under these six features 81.89% of Bot-IoT rows are duplicates.
4. **Duplicates are never removed from the unseen test data.** Doing so changed scores by up to 0.31 in an early run (OLD, can't be repeated).
5. **Left out on purpose:** IP addresses, ports, timestamps, the 14 per-IP totals in Bot-IoT (they give away the attacker), and connection state (its meaning differs between tools).
6. **Scaling is fitted on the training network only.**
7. **Three numbers are always reported together:** macro-F1, the score of always guessing one class, and ROC-AUC. On Bot-IoT a model that always says "attack" has 99.94% accuracy.

### 5.4 The broken `duration` field

- **What it looks like:** in the project's NF files (1,301,768 rows) 495,893 values are above zero, and every one of them lies between 4,188.3 and 4,295.0 seconds. All the others are 0. A real flow of 0.2 seconds never appears.
- **Probable cause:** 2^32 microseconds are 4,294.967 seconds. A 32-bit counter that went slightly below zero would show exactly this. **(likely)**
- **Effect:** models on NF data learned from noise in one of six features, and the attacker model could "increase" a meaningless number.
- **What was done:** the main result sets `duration` to 0 everywhere in the NF data, for training, testing and attack. The side check replaces each broken value by its distance from 4,294.967 seconds.
- **How much it matters:** 17 of 50 NF comparisons are established with it removed, 2 of 50 with it repaired, and only 1 is established in the same direction in both.
- **Before you publish this as a fault of the datasets:** the raw files were deleted on 7 November. Download one NF-v2 file again and look at `FLOW_DURATION_MILLISECONDS`. It takes one download and makes the claim safe.
- Bot-IoT, IoT-23 and TON_IoT have normal durations.

### 5.5 What each model trains and tests on

| Training data | Rows | Benign | Unseen network | Rows | Benign |
|---|---|---|---|---|---|
| Bot-IoT | 150,000 | 101 | IoT-23 | 250,000 | 29,228 |
| | | | TON_IoT | 250,000 | 8,799 |
| NF-BoT-IoT, main | 16,631 | 8,624 | NF-ToN-IoT | 250,000 | 89,994 |
| NF-BoT-IoT, side check | 45,270 | 12,084 | same | | |
| NF-ToN-IoT, main | 56,539 | 12,802 | NF-CIC2018 | 250,000 | 220,054 |
| NF-ToN-IoT, side check | 88,846 | 18,616 | same | | |

The main version has fewer NF rows because more rows become duplicates once `duration` is gone.

---

## 6. The project phase by phase

Each phase has the same four parts: the goal, what was done and why, what came out at the time, and **what stands today**.

### Phase 0: does the study exist at all? (16 to 24 August 2026)

**Goal.** Find out whether any detector trained on one network works on another. Without that there is nothing to compress.

**What was done and why**

- Collected eight datasets from three flow extractors and found the six features they share.
- Wrote the preprocessing contract (section 5.3), because several of its rules were broken at first and each break changed the results.
- Tested 50 directions with a random forest, a decision tree and a small neural network, three seeds each.
- **Pass rule:** macro-F1 more than 0.02 above always guessing one class, and ROC-AUC above 0.55. Both are needed, because a model that ranks backwards can still get a lucky F1.
- Looked for the reason behind every failure.

**What came out**

- **No pair works in both directions (0 of 25).** The original plan was a two-way study. It was impossible, so the study became one-way. The project guide approved that on 23 August.
- **All 41 failures fall into three groups (RECORDED):**

| Reason | Count | What happens |
|---|---|---|
| The unseen data has no real benign class | 12 | Always guessing "attack" wins, so nothing can beat it |
| The meaning flips | 18 | What signals an attack on one network is normal on the other. Example: the Zeek state SF is 94% attack in TON_IoT and 62% benign in IoT-23 |
| The threshold is wrong | 11 | The ranking is usable (ROC-AUC 0.63 to 0.73) but 0.5 is the wrong cut |

- **Whether a transfer works depends on the model type.** IoT-23 to NF-CIC2018 has ROC-AUC 0.894 with a tree, 0.235 with logistic regression and 0.132 with a network.
- **Scores on unseen networks vary about 6 times more between training seeds** (0.0522 against 0.0082). This number was not retested.
- **The first run was on the wrong Bot-IoT files, and its verdict turned around** when the right ones were used. A second mistake built TON_IoT from 2 of 23 files and overstated its benign share 3.7 times. Both were found and fixed inside the project.

**What stands today.** The one-way result and the pass rule hold. The screening can't be repeated because the raw data is gone, so it is reported as recorded. The random forest was dropped after Phase 1: its results did not repeat on scikit-learn 1.9.0.

### Phase 1: honest baselines (24 August to 7 September 2026)

**Goal.** Train the uncompressed models and freeze the directions before any compression result exists.

**What was done and why**

- Trained 144 models: tree, logistic regression and three network sizes, on four training sets. Three seeds for the first two, ten for networks.
- **Rebuilt NF-BoT-IoT.** It had 777 benign rows in 12,806, about one training row per network parameter. The new version has 12,084 in 45,270. It can't grow further, because the whole release holds only 33,186 different attack rows under these six features.
- **Chose the large network (128, 64, 32) as the main compression subject although it transferred worst.** int8 saves too little on a small network to be measured on a Pi. The small network is reported beside it.
- **Froze four directions** under a stricter rule: the tree must pass, and so must logistic regression or the large network.
- Kept NF-ToN-IoT to NF-CIC2018 apart as "Panel 2", because its unseen data is 88% benign and could reward a model that simply says "benign" more often.
- Measured how large a change has to be before it is more than noise.

**What came out**

| Direction | Frozen? | Why |
|---|---|---|
| Bot-IoT to IoT-23 | Yes | |
| Bot-IoT to TON_IoT | Yes | |
| NF-BoT-IoT to NF-ToN-IoT | Yes | |
| NF-ToN-IoT to NF-CIC2018 | Yes, Panel 2 | |
| NF-BoT-IoT to NF-CIC2018 | No | Only the random forest had carried it |
| UNSW-NB15 to NF-ToN-IoT | No | Networks rank backwards (ROC-AUC 0.42 to 0.48) |
| NF-BoT-IoT to NF-UNSW-NB15 | No | All fail |

- **An early warning sign:** int8 raised F1 on IoT-23 by 0.1998 while ROC-AUC did not move. The project made it a rule to call that a threshold effect and not an improvement. That rule still holds.

**What stands today.** All four directions still pass on most of the 20 splits: trees on 18 to 20, the large network on 14 to 20. One old claim fell: "the smaller network always transfers better". The large one has the higher average in 3 of 4 directions.

### Phase 2: building the compressed models (4 November 2026)

**Goal.** Compress every model with every method that suits it.

**What was done and why**

| Method | Used on | How |
|---|---|---|
| int8 after training (PTQ) | Networks | TFLite converter, 200 calibration flows from the training network |
| The same with int8 input and output | Networks | For the Pi speed test |
| QAT | Networks | 10 more epochs with simulated int8 |
| Pruning at 0.2, 0.4, 0.6, 0.8 | Networks | Smallest weights set to zero, 15 epochs per level |
| Pruning, then int8 | Networks | Both, one after the other |
| Tree pruning at 0.2, 0.4, 0.6, 0.8 | Tree | Cost-complexity pruning, chosen as the closest match to network pruning |
| int8 weights | Logistic regression | Weights only |

- 783 model files in total: **705 compressed and 78 uncompressed**. The draft calls all 783 compressed, which is wrong.
- Every compressed model remembers which original it came from. That is what makes the paired comparison possible.
- Six written checks had to pass, for example that the originals were unchanged and that the pruning levels were really reached.

**What came out**

- **Pruning a network saves 0 bytes.** TFLite stores a zero like any other number.
- int8 saves 57% on the large network and 11% on the small one. QAT saves 67% on the large one.
- int8 makes the logistic regression file **larger**.
- A tree pruned at 0.8 is 3.9 times smaller.

**What stands today.** All of these savings were measured again on 20 splits and hold. **Two hidden faults were found in December:** the calibration sample could contain no benign flow at all, and each pruning level continues from the one before, so the 0.8 network has had 60 extra training epochs. Section 8.2 and 8.3 show what they did.

### Phase 3: own network against unseen network (4 November 2026)

**Goal.** The core question: does compression widen the gap?

**What was done and why**

- Scored every model on its own network and on the unseen one, always paired with its uncompressed original.
- `gap = F1 on the own network - F1 on the unseen network`. A change above zero means that compression hurt the unseen network more.
- Judged each result against a noise floor made from the training seeds, first a normal one and then a stricter one for few seeds.

**What came out at the time (OLD)**

- 116 cells: 70 no effect, 41 narrowed, 5 widened. Sixteen of the 116 compare a model with itself, so there are 100 real comparisons.
- Four widened cells passed the stricter floor, all pruned trees. **This became the headline of the draft.**
- Most of the 41 narrowed gaps were not real improvements.

**What stands today**

- **The four tree results are gone.** None is established in both versions of the data. All checks had used the same single split, so none of them could notice a lucky split.
- The largest one, +0.0608, is -0.0158 today. It was also given the wrong direction in the draft.
- **The other half holds:** most effects can't be told apart from chance, and most narrowed gaps are not better detection.

### Phase 4: the Raspberry Pi (built 26 September, measured 4 and 5 November 2026)

**Goal.** Measure what compression buys on the real device.

**What was done and why**

- **A Pi 3 B+ on purpose.** It is what a cheap gateway looks like, and on a faster board the differences would vanish in the noise.
- Text mode only, one core, one thread. With all four cores the board got hot (65.5 °C) and slowed down from 1.4 to 1.2 GHz. With one core it stayed at 51.5 °C and full speed.
- Temperature, throttling and clock were logged for every run. A run counted only if the clock stayed at 99% or more.
- 216 runs for networks, then 63 for trees and logistic regression, and those 63 again in reverse order.
- Checked that the Pi gives the same answers as the PC before trusting any speed number.

**What came out (RECORDED)**

- int8 makes the large network faster (32.6 to 27.2 microseconds per flow) and does nothing for the small one.
- int8 input and output is 4.9 to 7.1 times **slower** per flow, because Python has to convert the input.
- Trees are 33 times slower than the large int8 network for single flows, and 2.5 times faster in batches of 1,024.
- Memory depends on the library and not on the model.
- **Reversing the order caught a false result:** trees seemed to need a different time for unseen traffic, and the sign flipped when the order was reversed.
- Power was not measured. That was decided on 10 November.

**What stands today.** The numbers stand as recorded, but four sentences about them in the draft are wrong (section 13): "about 4 times smaller", "every model needs 42.8 to 43.7 MB", "runtime dominates model size 102 times", and "trees are faster than networks in batches" (not faster than the small one).

### The security part (5 November 2026)

**Goal.** Added after the October review: does compression make it easier to hide an attack?

**What was done and why**

- **The attacker** sees neither the model nor its answers, and can only make the own traffic bigger: longer, more bytes, more packets.
- The six budgets came from a rule fixed in advance on 372,736 flows. They were not changed later.
- A budget that only multiplies can't change a zero, and `src_bytes` is 0 in 99.5% of the attack flows of IoT-23. So a small fixed amount is added: 1 second, 100 bytes, 1 packet.
- Two measurements: how far a flow must move before it is missed (margin), and how many attacks get through at each budget (evasion).
- A stronger attacker with 16 tries per flow was measured separately.

**What came out at the time (OLD).** Tree pruning took evasion on IoT-23 from 0.4% to 100%. In 7 of 7 cases the own network was hurt more. Logistic regression was hardest to evade, networks easiest.

**What stands today**

- **The tree result holds, with honest numbers:** 18.0% to 85.0% on average, above 95% on 17 of 20 splits.
- **"7 of 7" is gone:** 45 of 48 comparisons are not established. The code had also dropped one of the two unseen networks of Bot-IoT.
- The ranking holds in part: logistic regression is hardest on 20 of 20 splits, networks are "usually" easiest.

### Phase 5: putting it together (from 5 November 2026)

**Goal.** One table with all three results per model, a rule for what is worth using, and the paper.

**The rule**

| Verdict | Meaning |
|---|---|
| Free | Saves bytes or at least 3% time, and no established harm |
| Trade-off | The same gain, but with established harm to accuracy or evasion, or more than 10% slower per flow |
| Not worth it | No gain |
| Bad trade | No gain, and established harm |
| Unresolved | A gain, but accuracy or evasion was never measured for it |

The limits (3% and 10%) are a judgement and sit in one place in the code, so anyone can change them.

- The first version of the advice was: use int8 on networks, never prune networks, prune trees only if you must, never compress logistic regression.
- The paper draft, a dashboard and the slides were written and the project was presented. **The paper has not been submitted.**
- The raw datasets (88.64 GB) were deleted on 7 November. The frozen files remain.

**What stands today.** The advice survives with one condition: int8 on networks is safe **only with enough benign calibration flows**. The table in section 8.6 has the new verdicts.

### After Phase 5: the corrections (28 to 31 December 2026)

| Date | What happened |
|---|---|
| 28 December | While planning a live capture, the broken `duration` was found. First recheck: the four tree results and "7 of 7" don't hold |
| 29 December | 20 splits for the Bot-IoT tree showed that split 11 was an unusual one. A second, independent check with another AI model agreed on the four trees and found two code faults |
| 30 December | Full corrected run, 20 splits, 300 jobs. int8 broke Bot-IoT networks on 12 of 20 splits |
| 30 to 31 December | Calibration fixed, pruning restarted from the original network (120 jobs), every old claim checked: 73 claims, of which 15 hold, 12 hold with new numbers, 4 depend on `duration`, 12 failed, 15 were wrong as written and 15 were not retested |

**The faults that were fixed**

| Fault | What it did | Now |
|---|---|---|
| One train/test split | Made lucky results look solid | 20 splits and a corrected test |
| Broken `duration` | Affected every NF result | Removed. Repaired as a side check |
| Calibration without benign flows | Broke int8 networks | At least 5 flows of each class |
| Own-against-unseen tables dropped one network | "7 of 7" would have been 9 of 9 on that split | Both kept |
| Trees and logistic regression had no stored threshold | 0.5 was used without saying so | Stored. A missing one stops the run |
| Pruning levels continue from each other | Mixed pruning with extra training | Checked with fresh starts, both reported |

### The live capture test (30 December 2026)

**Goal.** Show that the whole chain runs on a real Pi with real traffic.

- NFStream groups packets into flows, the six features go to 12 models (int8 and uncompressed, trained on Bot-IoT and NF-ToN-IoT, three seeds each).
- 30 minutes, **891 flows**. No addresses, ports or contents are stored.

| | Result |
|---|---|
| int8 and original disagree | 3 of 5,346 decisions |
| int8 is faster per flow | 13 to 17% in five of six pairs (about 85 against 100 microseconds) |
| Alarms, Bot-IoT models | 11 to 15% of flows |
| Alarms, NF-ToN-IoT models | 0 to 0.1% of flows |
| Temperature | 43 to 49 °C, no throttling |

**What you can write:** the pipeline runs on the device, and int8 and uncompressed models almost always decide the same on this traffic.

**What you can't write:** anything about accuracy. The flows have no labels, about a third of them are the same web page, and the NF-ToN-IoT models were trained on the broken `duration`. The times are not comparable with section 8.7, because live flows arrive one by one and the benchmark runs in a tight loop.

An 11 to 15% alarm rate on ordinary traffic would make a detector useless in practice. That may be the most useful hint in this test, but without labels it stays a hint. **(likely)**

---

## 7. Methods, ready for the paper

### 7.1 Models

| Model | Settings |
|---|---|
| Tree | Depth up to 8, balanced class weights, 3 seeds per split, averaged |
| Logistic regression | Balanced class weights, up to 500 iterations, 1 run per split because it has no randomness |
| Large network | Layers of 128, 64 and 32 units, 11,649 parameters, 1 seed per split |
| Small network | Layers of 32 and 16 units, 865 parameters, 1 seed per split |

Networks train for up to 120 epochs in batches of 256 with class weights, and stop after 8 epochs without progress on 10% of the training rows. The protocol becomes four yes/no inputs, so a network has 9 inputs. Numbers go through log(1+x) and are scaled with values from the training data only.

### 7.2 Splits

90% of the training network for training, 10% for testing, with the same class shares, for split seeds 0 to 19. The unseen test rows are the same for every split. Data sampling uses seed 7.

### 7.3 Compression

| Method | Exact recipe |
|---|---|
| int8 after training | 200 calibration flows, at least 5 of each class. Missing ones come from the training rows of the same network |
| QAT | 10 epochs with simulated int8. It learns its ranges and needs no calibration sample |
| Network pruning | Smallest weights to zero, 15 epochs per level, each level continues from the one before. Checked with fresh starts |
| Tree pruning | Cost-complexity pruning (`ccp_alpha`), with the value chosen so that 20, 40, 60 or 80% of the nodes go |
| Logistic regression | int8 weights only |

**Why calibration matters.** int8 stores a number as `(stored value - zero point) * scale`. For the values inside the network, scale and zero point come from the calibration flows. If those flows hold only attacks, the range fits attacks, and benign flows fall outside it and get cut off. **(likely)**

### 7.4 Measures

```
macro-F1        = average of F1 for "attack" and F1 for "benign"
trivial score   = the better of "always attack" and "always benign", as macro-F1
gap             = F1 on own network - F1 on unseen network
change in gap   = gap after compression - gap before      (above 0: the unseen network lost more)
evasion rate    = detected attacks that go unnoticed after the change / detected attacks before
cannot be hidden = share of detected attacks that no allowed change can hide
```

- F1 uses a threshold of 0.5. A threshold calibrated on the own network is reported beside it for unseen networks only.
- **ROC-AUC decides whether an F1 change is real.** If F1 moves and ROC-AUC does not (0.01 or less), it is a threshold effect.

### 7.5 The attacker

- Allowed: make a flow longer, add bytes, add packets. Not allowed: anything smaller, the victim's side, the protocol. Added packets must carry bytes, and counts stay whole numbers.
- `new value = x * (1 + e) + e * step`, with a step of 1 second, 100 bytes or 1 packet, and e of 0.12, 0.45, 1.6, 5.6, 20 or 69.
- An attack counts as hidden if **any** of the six budgets hides it. More change does not always help, so looking at one budget can miss it.
- The main attacker gets no answers from the detector. The stronger one tries 16 random directions per flow and budget on up to 8,192 flows and keeps the best.
- "Cannot be hidden" is measured on up to 2,048 detected attacks per test set.
- With `duration` removed, the attacker can't use it either.

### 7.6 Statistics

- One value per split: compressed minus its own uncompressed version.
- Paired two-sided t-test over the 20 splits with the Nadeau-Bengio correction, because the splits share training data:

```
t = mean / sqrt( (1/20 + 1/9) * variance )       with 19 degrees of freedom
```

- 1/9 is the size of the test part divided by the training part (10% and 90%).
- Benjamini-Hochberg correction over all comparisons of the same kind. **Established means q at or below 0.05.**
- **Not established does not mean "no effect".** It means this study can't tell.

### 7.7 Raspberry Pi

Pi 3 B+, 64-bit Raspberry Pi OS (Debian 13) in text mode, Python 3.13.5, `ai-edge-litert` 2.2.0 with its default XNNPACK support, scikit-learn 1.9.0. One pinned core, one thread. Each time is the median of 2,000 single calls for networks and 1,000 for trees and logistic regression, after a warm-up. Reported: file size, time for one flow including input and output, flows per second in batches of 1,024, and peak memory.

---

## 8. All current results

**These are the only numbers to use in the paper.** Tables 8.1 to 8.7 are copied from `new results/NEW_RESULTS.md`. Every value is an average over 20 splits unless it says otherwise, brackets hold the lowest and highest split, and \* marks an established change.

**The whole study in one table**

| Question | Main result | Side check |
|---|---|---|
| Splits where int8 with a random sample broke the Bot-IoT networks | 12 of 20 | same |
| The same with at least 5 benign calibration flows | 0 of 20 | same |
| Evasion of the Bot-IoT tree on IoT-23, before and after pruning at 0.6 | 18.0% to 85.0%\* | same |
| Evasion of the Bot-IoT tree on TON_IoT, before and after pruning at 0.6 | 34.1% to 88.6%\* | same |
| Gap comparisons: narrowed, widened, not established | 41, 2, 57 of 100 | 27, 1, 72 of 100 |
| Evasion comparisons: easier, harder, not established | 5, 8, 71 of 84 | 15, 0, 69 of 84 |
| Own network against unseen in evasion: own worse, unseen worse, not established | 2, 1, 45 of 48 | 5, 0, 43 of 48 |
| Bytes saved on the large network: pruning, int8, QAT | 0, 28,120 and 32,840 | same |

### 8.1 Uncompressed models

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

**Read this table before any other.** These detectors are strong at home and weak away. ROC-AUC on unseen networks is between 0.47 and 0.79, where 0.5 is guessing. Everything else in this file is about what compression does to detectors of this quality.

### 8.2 int8 after training

| Bot-IoT, average of 20 splits | Uncompressed | int8, random sample | int8, at least 5 benign |
|---|---|---|---|
| Large network (128,64,32): F1 on own network | 0.756 | 0.588 | **0.754** |
| Small network (32,16): F1 on own network | 0.753 | 0.586 | **0.745** |
| Splits where every benign flow is called an attack | 0 | 12 and 12 | **0 and 0** |
| Large: F1 / ROC-AUC on IoT-23 | 0.547 / 0.677 | 0.576 / 0.678 | 0.725 / 0.675 |
| Small: F1 / ROC-AUC on IoT-23 | 0.537 / 0.691 | 0.577 / 0.679 | 0.738 / 0.675 |
| Large: evadable, own network | 90.5% | 22.6% | 90.0% |
| Small: evadable, own network | 95.7% | 22.8% | 91.7% |

![int8](new%20results/figures/New_int8_old_and_new_recipe_Bot-IoT.png)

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

- **5 flows stop the breakdown, but 10 are safer.** 5 was fixed before this check and is used here. Recommend at least 10 in the paper.
- **A bigger random sample does not solve it.** Even 1,000 random flows still break 28 of 200 conversions.
- The NF networks already had 36 or more benign flows in every sample, so nothing changes there. Converted files compared byte by byte are identical.

"Random sample" is the original recipe of 200 random flows. It is shown here and in section 8.3 only because the failure is a finding. Every other result uses the recipe with at least 5 benign flows.

**int8 and QAT in all four directions, main result.** Each cell holds F1 on the own network / F1 on the unseen network / ROC-AUC on the unseen network.

| Network | Direction | Uncompressed | int8, at least 5 benign | QAT int8 |
|---|---|---|---|---|
| Large | Bot-IoT to IoT-23 | 0.756 / 0.547 / 0.677 | 0.754 / 0.725 / 0.675 | 0.741 / 0.736 / 0.674 |
| Large | Bot-IoT to TON_IoT | 0.756 / 0.554 / 0.621 | 0.754 / 0.595 / 0.656 | 0.741 / 0.584 / 0.653 |
| Large | NF-BoT-IoT to NF-ToN-IoT | 0.979 / 0.429 / 0.606 | 0.977 / 0.430 / 0.590 | 0.977 / 0.427 / 0.573 |
| Large | NF-ToN-IoT to NF-CIC2018 | 0.849 / 0.570 / 0.786 | 0.846 / 0.568 / 0.783 | 0.836 / 0.615 / 0.765 |
| Small | Bot-IoT to IoT-23 | 0.753 / 0.537 / 0.691 | 0.745 / 0.738 / 0.675 | 0.751 / 0.736 / 0.675 |
| Small | Bot-IoT to TON_IoT | 0.753 / 0.550 / 0.626 | 0.745 / 0.596 / 0.661 | 0.751 / 0.597 / 0.662 |
| Small | NF-BoT-IoT to NF-ToN-IoT | 0.976 / 0.439 / 0.606 | 0.974 / 0.453 / 0.606 | 0.973 / 0.450 / 0.596 |
| Small | NF-ToN-IoT to NF-CIC2018 | 0.819 / 0.546 / 0.771 | 0.822 / 0.550 / 0.775 | 0.813 / 0.567 / 0.769 |

- **No established F1 loss on the own network** for int8 or QAT (0 of 6 each). In the side check QAT has 2 of 6, both on NF-BoT-IoT and both tiny (0.005 and 0.006).
- The large F1 gains on IoT-23 come without a gain in ROC-AUC.
- On TON_IoT ROC-AUC does rise after int8, by about 0.035. Part of that gain may be real, but the study did not test ROC-AUC changes for significance.

### 8.3 Pruning networks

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

![Pruning](new%20results/figures/New_pruning_fresh_start_own_network.png)

### 8.4 The gap between own and unseen network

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

![Gap](new%20results/figures/Fig2_gap_vs_level_20_splits_duration_removed.png)

**Pruned trees, main result.** F1 on the own network / F1 on the unseen network / ROC-AUC on the unseen network.

| Pruned | Bot-IoT to IoT-23 | Bot-IoT to TON_IoT | NF-BoT-IoT to NF-ToN-IoT | NF-ToN-IoT to NF-CIC2018 |
|---|---|---|---|---|
| None | 0.936 / 0.715 / 0.657 | 0.936 / 0.620 / 0.610 | 0.978 / 0.422 / 0.603 | 0.825 / 0.571 / 0.755 |
| 0.2 | 0.936 / 0.715 / 0.657 | 0.936 / 0.620 / 0.610 | 0.979 / 0.418 / 0.591 | 0.825 / 0.572 / 0.757 |
| 0.4 | 0.922 / 0.715 / 0.658 | 0.922 / 0.623 / 0.614 | 0.979 / 0.414 / 0.574 | 0.826 / 0.586 / 0.769 |
| 0.6 | 0.852 / 0.717 / 0.660 | 0.852 / 0.629 / 0.630 | 0.976 / 0.409 / 0.575 | 0.825 / 0.597 / 0.784 |
| 0.8 | 0.664 / 0.746 / 0.682 | 0.664 / 0.594 / 0.661 | 0.964 / 0.496 / 0.616 | 0.797 / 0.569 / 0.756 |

Pruning costs the Bot-IoT tree a lot at home (0.936 to 0.852 at 0.6 and 0.664 at 0.8) and nothing on IoT-23. A gap that narrows for this reason is not good news.

### 8.5 Evasion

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

![Evasion](new%20results/figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png)

### 8.6 What is worth using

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

![Trade-off](new%20results/figures/Fig4_tradeoff_20_splits_duration_removed.png)

### 8.7 Raspberry Pi 3 B+ (RECORDED)

342 runs on 279 models, none thrown away. Pruned networks run at the same speed as unpruned ones and are left out here. All rows are in `new results/tables/recorded_pi_measurements.csv`.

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

**In words**

- **int8 speeds up the large network only:** 0.835 times the time per flow, against 0.994 times for the small one.
- **int8 input and output** costs 4.9 times the time on the large network and 7.1 times on the small one, for a few hundred bytes. The conversion in Python takes the time, not the model.
- **Single flows:** a tree takes 33.4 times as long as the large int8 network and 42.7 times as long as the small one.
- **Batches of 1,024:** the tree is 2.5 times faster than the large int8 network. The small int8 network is 3.2 times faster than the tree.
- **Compare software honestly.** Networks run in TFLite, trees and logistic regression in scikit-learn. This says as much about the libraries as about the models.

### 8.8 Checks

- All 300 jobs finished: 15 combinations of data and model, 20 splits each.
- The headline numbers were computed again from the raw files with a second script, and they agree.
- The 120 fresh-start pruning jobs give the same uncompressed scores as the main run on all 280 values.
- A calibration sample without one of the classes, or a missing alarm threshold, now stops the run with an error.
- The live capture test is in section 6. It has no labels and is not an accuracy result.

---

## 9. What the results mean

Explanations are marked. Only the numbers are certain.

**1. Why int8 broke the Bot-IoT networks.** With 101 benign flows in 150,000, a random sample of 200 has none at all most of the time. The number ranges inside the network are then set by attack traffic only. Benign flows look different, fall outside those ranges and get cut off to the same score as an attack. **(likely)** Two facts support this: adding a handful of benign flows fixes it, and the NF networks, whose samples always held 36 or more, never broke.

**2. Why nobody would notice.** The converter gives no warning, the file has the right size, and accuracy stays at 99.9% because nearly all flows are attacks. F1 even **rose** a little on the unseen network (0.547 to 0.576). Only macro-F1 on the own network and the share of benign flows called attacks show it.

**3. Why a broken detector looks robust.** The broken networks were also "harder to evade": 90.5% fell to 22.6%. A model that calls everything an attack is hard to evade and useless. Always report evasion beside F1. **(certain for the numbers, likely for the reason)**

**4. Why F1 on the unseen network jumps.** On IoT-23 the network scores sit at about 0.51 or about 0.74, depending on which side of the threshold one large group of similar flows falls. int8 rounds the scores and moves that group. ROC-AUC does not change, so the model has not learned anything new. **(likely)**

**5. Why pruning a tree helps the attacker.** An attacker can only move flows upwards in three features. A full tree has several tests in the way. The pruned Bot-IoT tree has about 6 tests left at 0.8 instead of 32, and a single step beyond one limit is enough. **(likely)** The old explanation, that pruning removes "protective" tests more than others, is wrong: the share of tests that the attacker controls stays about the same (70% before, 64 and 65% after).

**6. Why accuracy doesn't warn you.** Accuracy asks where normal traffic falls. Evasion asks how close it lies to the border. Pruning at 0.6 moved F1 on IoT-23 by +0.002 and evasion from 18% to 85%.

**7. Why one split fooled the project.** The original noise check repeated training with different seeds on the same split. Trees hardly change between seeds, so tiny differences looked extremely certain (q of 0.0015). Over 20 splits none of the four holds in both versions of the data. The seeds measured the wrong kind of chance.

**8. Why the narrowed gaps are not good news.** A gap also narrows when the own network gets worse, when the threshold moves, or when pruning adds training epochs. All three happened here.

### Practical advice that follows

1. Use int8 after training on the large network, with normal float input and output.
2. Put at least 10 benign flows into the calibration sample and count them. Never trust a random sample when one class is rare.
3. After conversion, check the share of benign flows that raise an alarm. One number catches the breakdown.
4. Don't prune networks for a TFLite deployment without sparse storage.
5. Don't prune a tree without testing evasion. If memory is not the problem, keep it whole.
6. Don't quantize logistic regression.
7. Use a network for single flows. For batches, the small int8 network is also the fastest.
8. Test on several splits before you claim a difference.

---

## 10. Strengths, weaknesses, pros and cons

### 10.1 Strengths of the study

- **Every comparison is paired.** A compressed model is judged only against its own original on the same split.
- **20 splits and a test that corrects for shared data.** Many papers in section 3 use one split.
- **Two versions of the damaged data**, both reported.
- **Rules were written down before the runs**, and everything decided later is listed as such.
- **Real hardware.** Speed and memory come from a Pi and not from parameter counts.
- **The attacker is modest and defensible.** Three features, upwards only, no queries, every allowed move checked.
- **Failures are reported.** 73 old claims, each with what became of it.
- **Two separate rechecks**, done with two different AI models, agree on the main corrections.
- **Everything regenerates** from frozen files that are checked by hash.

### 10.2 Weaknesses of the study

- **The detectors are weak on unseen networks.** ROC-AUC is between 0.57 and 0.79 for the models that pass. This is compression of mediocre detectors, and a reviewer will say so.
- **The int8 breakdown is shown on one dataset.**
- **Bot-IoT has 10 benign test flows per split.** Its F1 moves in jumps.
- **Six features, five of them usable in the NF data.**
- **Four directions from three training networks.**
- **Attacks happen in the table, not on the wire.** Nobody checked that a padded attack still works.
- **The key fixes were chosen after seeing the failures.**
- **Pi numbers belong to the original models**, and power was not measured.

### 10.3 Pros and cons of each compression method

| Method | Pros | Cons | Verdict (main result) |
|---|---|---|---|
| int8 after training | 2.3 times smaller and 17% faster on the large network, no new training, 0 of 6 established F1 losses | Can break silently without benign calibration flows. Little gain on the small network (1.1 times smaller, same speed) | Free on both |
| int8 input and output | Slightly smaller still, best batch speed among the large networks | 4.9 to 7.1 times slower for single flows in Python | Trade-off |
| QAT int8 | Smallest file (3.0 times smaller), needs no calibration sample, 0 of 6 established F1 losses | Needs training data and more training. Two tiny losses in the side check | Free on both |
| Network pruning | None in a normal TFLite file | 0 bytes saved, no speed gain, the small network loses F1 on NF-ToN-IoT at 0.6 and 0.8 | Not worth it. Bad trade for the small network at 0.6 and 0.8 if own F1 counts |
| Pruning, then int8 | Same size as int8 alone | More work and no smaller file | Free at 0.8 by the rule, unresolved below that. No reason to prefer it to int8 alone |
| Tree pruning | Up to 3.9 times smaller (recorded trees) | Same speed, much easier to evade on Bot-IoT, own F1 0.936 to 0.664 at 0.8 | Trade-off at 0.4, 0.6 and 0.8. Unresolved at 0.2 |
| int8 weights, logistic regression | None | File grows by 146 bytes | Not worth it |

### 10.4 Pros and cons of each model type

| Model | Pros | Cons |
|---|---|---|
| Large network | Fast for single flows, gains most from int8 | Easiest to evade on average (86.3%), passes on only 14 of 20 splits from NF-BoT-IoT to NF-ToN-IoT |
| Small network | Fastest in every setting, 5.5 KB, similar F1 on unseen networks | Nothing left to compress, loses F1 when pruned |
| Tree | Best F1 on Bot-IoT, readable | 33 times slower for single flows, 96 MB with its library, pruning makes it easy to evade |
| Logistic regression | Hardest to evade without queries (5.0%), 1.5 KB file | Weakest detector (F1 0.534 on Bot-IoT), slowest per flow in scikit-learn, much weaker once the attacker can query (53.1%) |

### 10.5 Advantages over the closest papers

| | Cantone 2024 | Ullah 2026 | Hakim 2026 | This study |
|---|---|---|---|---|
| Unseen network | yes | no | yes | yes |
| Compression | no | int8, FP16 | no | int8, QAT, pruning, tree pruning |
| Same model before and after, on own and unseen network | no | own only | no | **yes** |
| Attack test | no | gradient attacks | black-box attack, 100 flows | allowed changes only, with and without queries |
| Real edge device | no | estimated | not stated | **Raspberry Pi 3 B+** |
| Splits | one, as far as stated | one | one, 5 seeds | **20** |

---

## 11. Limitations

Each one says in which direction it could bend the result.

| | Limitation | Effect on the results |
|---|---|---|
| 1 | Only 10 benign flows per Bot-IoT test split | F1 there is coarse. One wrong flow moves it by several points. The breakdown itself is not in doubt, because it affects all benign flows at once |
| 2 | int8 breakdown shown on one dataset | Don't generalize beyond "very few benign flows" |
| 3 | Six features | Unknown direction. More features could widen or narrow the gap |
| 4 | Four directions, three training networks | Limits how general the claims are. Doesn't inflate them |
| 5 | Unseen test rows are fixed | The ranges show the effect of the training split only, so they are too narrow for "any network" |
| 6 | Splits overlap | Corrected approximately |
| 7 | One network seed per split | Seed and split effects can't be separated |
| 8 | Main result ignores `duration` in the NF data | Makes the attacker weaker there, and the detector too |
| 9 | The side check rests on a guess about the cause | Use it as a check and never alone |
| 10 | Most calibration flows also belong to the own-network test part | Labels are used only to count classes. A small advantage for int8 on the own network is possible |
| 11 | Attacks are simulated in the table | The attacker is somewhat too strong, because a real one must keep the attack working. Without queries the attacker is also weaker than some real ones |
| 12 | Six fixed budgets | Evasion is a lower limit. Another set of budgets can give another number |
| 13 | The unpruned TFLite files don't always rank like the Keras models | F1 agrees in 80 of 80 recorded pairs, ROC-AUC differs in 32, by up to 0.151 |
| 14 | Pi results come from the original models | Size and operations of a network don't depend on the split, so I expect them to hold **(likely)** |
| 15 | No power measurement | Nothing can be said about battery life or energy |
| 16 | Zero bytes from pruning is a fact about dense TFLite files | Sparse storage could change it |
| 17 | Memory is dominated by Python and its libraries | A C++ runtime would give a different picture |
| 18 | Yes/no labels | A loss on one rare attack type would stay hidden |
| 19 | Four large pruned results on NF-BoT-IoT vanished with a fresh start | Pruning results depend on the procedure. Name yours |
| 20 | Old datasets (2015 to 2020) | Real traffic today looks different. More encryption, other devices |

---

## 12. What the paper must disclose

1. The recipe with at least 5 benign calibration flows was chosen **after** 12 of 20 splits had failed.
2. The number 5 was fixed before the check on how many flows are needed. That check then showed that 10 are safer, and the number was not changed.
3. `duration` is broken in the NF data. Results are given with it removed and with it repaired.
4. Bot-IoT has only 10 benign flows per test split.
5. Pruning levels continue from each other. The 0.8 network had 60 extra epochs. The check with fresh starts is reported beside it.
6. Three things were added after seeing results: testing own and unseen F1 separately, the second verdict column, and the comparison with a network that only had extra training.
7. The Pi measurements come from the original models, and the first screening was not repeated.
8. An earlier version of the study used one split and reached other conclusions. **This is worth a paragraph in the paper and not a footnote.** It is your best evidence for the main argument.
9. If your venue asks for it: AI tools were used for the rechecks and for this document. Read its rule on this before you submit.

---

## 13. Old claims you must not use

These 31 claims from the draft and the notes failed, are wrong as written, or are true in one version of the data only.

| Row in `OLD_CLAIMS.md` | Old claim | Old number | Status | What we know now |
|---|---|---|---|---|
| 1 | Eight datasets were screened, including CSE-CIC-IDS2018 | 8 datasets | **WRONG AS WRITTEN** | The eighth is NF-UNSW. CSE-CIC-IDS2018 is there only as NF-CIC2018 |
| 6 | 783 compressed variants, each evaluated on all three axes | 783 | **WRONG AS WRITTEN** | 705 compressed models plus 78 uncompressed ones. 723 scored for accuracy, 354 for evasion, 279 on the Pi |
| 7 | 116 paired cells | 116 | **WRONG AS WRITTEN** | 16 of the 116 compare an uncompressed model with itself. There are 100 real comparisons |
| 10 | Every int8 step sets its ranges from a held-out sample | all int8 | **WRONG AS WRITTEN** | Only int8 after training does. QAT learns its ranges. The sample is taken from the same rows that give the own-network score (no labels used) |
| 11 | Networks are pruned to 20, 40, 60 and 80% | 20, 40, 60, 80% | **WRONG AS WRITTEN** | Each level continues from the one before. The 80% network has had 60 extra training epochs, the 20% one 15 |
| 12 | TFLite exports reproduce the Keras scores exactly | +0.000000 | **WRONG AS WRITTEN** | Macro-F1 yes, 80 of 80. ROC-AUC differs in 32 of 80, by up to 0.151, and one gate result flips |
| 18 | Four tree cells are established as widened, and BH correction isolates the same four | 4 cells, q from 0.0015 to 0.0037 | **FAILED** | None of the four is established in both versions of the data. The tiny q-values came from trees that hardly change between training seeds on one split |
| 19 | Tree pruned 0.4 widens the gap, NF-BoT-IoT to NF-ToN-IoT | +0.0194 | **DEPENDS ON DURATION** | +0.0084 [-0.008, +0.017], established. Side check: +0.0058 [-0.058, +0.033], no |
| 20 | Same, pruned 0.6 | +0.0275 | **DEPENDS ON DURATION** | +0.0100 [-0.003, +0.023], established. Side check: +0.0082 [-0.062, +0.035], no |
| 21 | Same, pruned 0.8 | +0.0228 | **FAILED** | -0.0878 [-0.203, +0.007], no. Side check: -0.0027 [-0.071, +0.028], no |
| 22 | Tree pruned 0.8 widens the gap, NF-ToN-IoT to NF-CIC2018 | +0.0111 | **DEPENDS ON DURATION** | -0.0260 [-0.057, +0.006], established the other way. Side check: +0.0276 [-0.022, +0.058], established |
| 23 | Three independent checks single out the same four trees | 3 of 3 | **FAILED** | All three checks use the same single split, so none of them can notice a lucky split. 20 splits removed the result |
| 24 | +0.0608 for the large network, pruned 0.2 then int8, Bot-IoT to IoT-23 | +0.0608, not established | **FAILED** | -0.0158 [-0.123, +0.016], no. Side check: -0.0157 [-0.191, +0.123], no |
| 25 | +0.0608 is the largest shift in the sweep | +0.0608 | **WRONG AS WRITTEN** | It is the largest widening. The largest shift is -0.2391 (large network, pruned 0.4 then int8, Bot-IoT to IoT-23) |
| 26 | Pruning degrades clean accuracy in 32 cells | 32 | **WRONG AS WRITTEN** | The 32 cells cover all methods: 17 plain pruning, 11 pruning then int8, 3 QAT, 1 int8 |
| 27 | int8 after training has no established accuracy penalty in any cell | 0 of 116 | **FAILED** | With the paper's recipe, own-network F1 on Bot-IoT falls 0.756 to 0.588 and 12 of 20 splits break. With the new recipe 0.754, and 0 of 20 break. Side check: Same (Bot-IoT does not change) |
| 30 | int8 makes files about 4 times smaller | about 4x | **WRONG AS WRITTEN** | 2.3 times on the large network (49,111 to 21,005 bytes), 1.1 times on the small one (5,539 to 4,946) |
| 31 | int8 input and output saves the most disk space | most | **WRONG AS WRITTEN** | It saves 28,465 bytes. QAT saves 32,799. On the small network 948 against 1,188 |
| 34 | Every model needs 42.8 to 43.7 MB of memory | 42.8 to 43.7 MB | **WRONG AS WRITTEN** | True for networks. Trees need 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB |
| 37 | Runtime dominates model size by 102 times | 102x | **WRONG AS WRITTEN** | The slowest model takes 102.5 times as long per flow as the fastest. That compares two libraries and says nothing about size |
| 40 | Trees are 2.6 times faster than networks in batches | 2.6x | **WRONG AS WRITTEN** | Only against the large network: 2.5 times unpruned, 2.6 pruned at 0.8. The small int8 network is 3.2 times faster than the unpruned tree |
| 45 | Pruning removes the tests that protect benign traffic disproportionately | 24 of 33 tests in one tree | **FAILED** | Share of tests the attacker controls on Bot-IoT: 70% unpruned, 64% at 0.6, 65% at 0.8. On NF-ToN-IoT it rises, 44% to 52% |
| 48 | Compression hurts the own network more than the unseen one | 7 of 7 | **FAILED** | 2 own worse, 1 unseen worse, 45 of 48 not established. Side check: 5 own worse, 0 unseen worse, 43 not established. In the old results the 7 also included 2 cells (one tree, both measures) where pruning made evasion harder on both networks |
| 49 | Robustness behaves the opposite way to accuracy | stated | **FAILED** | This rests on "7 of 7", which does not hold |
| 51 | Example at pruning 0.4: own network 9.3% to 64.9%, unseen stays 0.4% | as stated | **FAILED** | Own 77% to 85%, unseen 18% to 27%, neither established |
| 53 | Counting one budget understates the attacker by 1.53 times, and 14 times at the largest | 1.53x and 14x | **WRONG AS WRITTEN** | Both come from one tree setting. Over all your recorded results 1.02 and 1.09 times. Here 1.03 and 1.10. Side check: 1.03 and 1.12 |
| 56 | Use networks for single flows and trees for batches | 33x and 2.6x | **WRONG AS WRITTEN** | The tree is faster in batches only against the large network. The small int8 network is 3.2 times faster than the unpruned tree |
| 61 | QAT int8 on the small network is a trade-off | TRADE-OFF (large: FREE) | **FAILED** | Free on both networks. Side check: Free on both. Own-network F1 drops 0.005 to 0.006 on NF-BoT-IoT, established but tiny |
| 65 | An attacker with 16 queries gains 0.391 on average | +0.391, at most +0.743 | **FAILED** | +13.1 points on average, 8.4 to 18.3 over splits. Side check: +16.9 points, 11.6 to 26.7 |
| 68 | Pruning can also make evasion harder | 75.9% to 15.6% (tree 0.8, NF-BoT-IoT to NF-ToN-IoT) | **DEPENDS ON DURATION** | That example is gone, evasion stays near 100%. Elsewhere 8 of 84 comparisons get harder, none in the side check |
| 69 | The smaller network transfers better, without exception | no exception | **FAILED** | The large network has the higher unseen F1 in 3 of 4 directions. Side check: 3 of 4. I compared averages only, without a test |

**What can stay from the draft**

| Part of the draft | Keep it? |
|---|---|
| Title | Only if you choose option B in section 14 |
| Abstract | Rewrite |
| Introduction | Keep the motivation. Replace the Cantone numbers and all five contributions |
| Related work | Keep the structure. Fix six references and Table I, add the 2026 papers |
| Architecture and preprocessing | Keep, with 705 compressed models, NF-UNSW-NB15-v2 as the eighth dataset and the `duration` fault |
| Statistics | Rewrite for 20 splits. The chi-square floor goes |
| Accuracy results, Tables II and III | Rewrite completely |
| Hardware, Table IV | Keep the measurements, fix four sentences |
| Evasion | Rewrite with averages and ranges |
| Advice | Keep "int8 yes, pruning no", add the calibration condition |
| Limitations | Use section 11 |
| Conclusion | Rewrite |

---

## 14. Which paper to write (recommendation)

**This is your decision, and you have not made it yet.** Here is what I would do and what speaks against it.

### Option A, recommended: how checks on compressed detectors go wrong

> A check on a compressed intrusion detector can fail quietly when it rests on one calibration sample, one split or one threshold. We show each failure on real data, and what prevents it.

| Check that goes wrong | What it hid here | What prevents it |
|---|---|---|
| **One random calibration sample** | Networks broken on 12 of 20 splits | At least 10 benign flows, and a look at false alarms after conversion |
| **One train/test split** | Four "established" penalties, none of which holds in both versions of the data | 20 splits and a corrected test |
| **One threshold** | F1 up from 0.547 to 0.725 with unchanged ROC-AUC | ROC-AUC beside F1 |
| **Accuracy alone** | A tree with the same F1 and evasion of 85% instead of 18% | An evasion test after pruning |
| **Parameter counts** | Pruning that saves 0 bytes | Measuring the file on the device |

- **For it:** every row has a number that held over 20 splits. Your own failed study is part of the evidence. It helps readers whatever detector they use.
- **Against it:** it is a paper about method. Some venues want a new detector. The int8 row rests on one dataset.
- **Risk:** a reviewer may say "everyone knows you need several splits". The answer is that the closest papers of 2026 still use one (section 10.5).

### Option B: the original question with an honest answer

> Compression does not clearly widen the gap between own and unseen networks.

- **For it:** it keeps the title and the design.
- **Against it:** "not established" is a weak message, and 20 splits can't prove that there is no effect.

### Option C: security first

> Pruning a tree makes its detections easy to evade, and accuracy does not show it.

- **For it:** the largest effect in the study.
- **Against it:** it holds for the tree trained on Bot-IoT only, and the EdgeRobust-IDS project may already cover it.

### Option D: a short paper on the broken `duration`

- **For it:** many people use the NF-v2 datasets, and I found no report of it **(likely)**.
- **Against it:** it needs the raw files again, and it is a note and not a full paper. It could go next to option A.

**What I would do first:** open the EdgeRobust-IDS project and download one NF-v2 file. Both take less than a day, and both can change this choice.

### Titles for option A

1. Silent Failures: How Compressed IoT Intrusion Detectors Pass the Usual Checks
2. One Split, One Threshold, One Calibration Sample: Why Compressed Intrusion Detectors Look Better Than They Are
3. Testing Compressed Intrusion Detectors for IoT Gateways Beyond the Training Network

### What the abstract should contain, in this order

1. Detectors on IoT gateways are compressed and run on networks they were not trained on.
2. What was tested: three model types, seven compression methods, four one-way transfers, 20 splits, an attacker limited to realistic changes, and a Raspberry Pi 3 B+.
3. int8 with a random calibration sample broke the detector on 12 of 20 splits. At least 5 benign flows prevented it, 10 are safer.
4. Tree pruning raised evasion from 18.0% to 85.0% while F1 moved by 0.002.
5. The F1 gain from int8 on an unseen network was a threshold effect.
6. Four penalties that looked established on one split were not established over 20.
7. What to do: count the benign calibration flows, use several splits, report ROC-AUC, test evasion after pruning.

### Contributions for option A

1. A paired test of compressed detectors on their own and on unseen networks over 20 splits, with accuracy, evasion and file size.
2. The int8 breakdown under extreme class imbalance, its cause, and how many benign flows prevent it.
3. Evidence that tree pruning opens a detector to a modest attacker without changing its accuracy.
4. A record of which conclusions from a single split did not survive, and why the usual noise check missed them.
5. Measured cost on a Raspberry Pi 3 B+, including what does not help.

---

## 15. Section-by-section plan for the paper

For option A. An IEEE conference paper has about 6 to 8 pages, so most of this file must stay out.

| Section | Say this | Take it from | Length |
|---|---|---|---|
| Introduction | Compressed and away from home at once. Three quiet failures. Contributions | 1, 2, 14 | 1 page |
| Related work | Cross-network, compression, calibration, evasion. One table | 3, 10.5 | 0.75 page |
| Data and models | Table of training and test data, six features, broken `duration`, models | 5.5, 5.4, 7.1 | 1 page |
| Method | Compression, attacker, measures, statistics. Architecture figure | 4.1, 7.3 to 7.7 | 1 page |
| Result 1: calibration | Table and figure on int8 | 8.2 | 1 page |
| Result 2: splits and thresholds | What one split said and what 20 say | 8.4, 13 | 0.75 page |
| Result 3: evasion | Tree table, F1 against evasion | 8.5 | 0.75 page |
| Result 4: cost | Short Pi table, pruning saves 0 bytes | 8.7 | 0.5 page |
| Advice and limits | The list in section 9, the limits that matter | 9, 11 | 0.75 page |
| Conclusion | Three sentences | 14 | 0.25 page |

**Figures and tables to use**

| | Content | File or section |
|---|---|---|
| Fig. 1 | Architecture | Section 4.1, redraw it for print |
| Fig. 2 | int8 before and after the fix | `new results/figures/New_int8_old_and_new_recipe_Bot-IoT.png` |
| Fig. 3 | Evasion against budget | `new results/figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png` |
| Fig. 4 | Gap against compression level | `new results/figures/Fig2_gap_vs_level_20_splits_duration_removed.png` |
| Table 1 | Comparison with the closest papers | Section 10.5 |
| Table 2 | Training and test data | Section 5.5 |
| Table 3 | How many benign flows are needed | Section 8.2 |
| Table 4 | One split against 20 splits | Section 13, rows 18 to 24 |
| Table 5 | Pruned tree, evasion with ranges | Section 8.5 |
| Table 6 | Cost on the Pi | Section 8.7 |

**Sentences that are safe to build on**

- "On 12 of 20 splits the converted network labelled every benign flow as an attack."
- "With 5 benign flows none of 200 conversions broke, but F1 still fell by more than 0.05 in 18."
- "Averaged over 20 splits, evasion on IoT-23 rose from 18.0% to 85.0% [0, 100]."
- "F1 rose from 0.547 to 0.725 while ROC-AUC stayed at 0.68, so we count this as a threshold effect."
- "None of the four penalties found on a single split was established in both versions of the data."

**Words to avoid:** "proves", "no effect" (write "not established"), "robust" without saying against what, "real-time" (the detector scores finished flows), "significant" without the test, "state of the art".

---

## 16. Questions a reviewer will ask

| Question | Answer |
|---|---|
| Your detectors barely work on unseen networks. Why should I care what compression does to them? | That is the normal state of the field: Cantone et al. report an average MCC of 29.35%. We only kept directions that beat a trivial guess and rank better than chance. And the main failures (int8, evasion) are also there on the own network or show up with the detections that do work |
| Isn't it obvious that calibration needs all classes? | Obvious once said. The common recipe is a random sample, the converter doesn't warn, and even 1,000 random flows broke 28 of 200 conversions |
| You chose the fix after seeing the failure | Yes, and the paper says so. The check on how many flows are needed was fixed first and run on 1,440 separate conversions |
| Only one dataset shows the breakdown | Yes. It is the only training set with almost no benign flows. The NF sets act as the opposite case: 36 or more benign flows, no breakdown |
| Ten benign test flows? | That limits F1 on Bot-IoT, and we report ranges. The breakdown flips all of them at once |
| Why not a random forest or XGBoost? | The random forest did not repeat across library versions. XGBoost was not tested. Both are fair future work |
| Why not accuracy? | On Bot-IoT, always saying "attack" gives 99.94% |
| Are the attacks realistic? | Only the attacker's own direction, only upwards, no queries. But they happen in the table and not on a network, and we say so |
| Why remove a feature? | Its values are impossible. Results with a repaired version are beside it |
| Why are the 20 splits not independent? | They share data. The test corrects for that |
| Is 0 of 64 proof that pruning has no effect? | No. It means that no effect could be shown |
| Why a Pi 3 and not a newer board? | It is a typical cheap gateway, and small differences are still measurable |
| Did you tune the attack to the result? | No. The budgets were fixed before the evasion tests |
| How is this different from Ullah et al. 2026? | They test one dataset, one seed, and estimated hardware cost. We add unseen networks, 20 splits, trees and a real device |

---

## 17. Reproducibility

| | Original study | Corrected study |
|---|---|---|
| Python | 3.12.10 | 3.13 |
| TensorFlow and tf_keras | 2.21.0 | 2.21.0 |
| TensorFlow Model Optimization | 0.8.1 | 0.8.1 |
| scikit-learn | 1.9.0 | 1.9.0 |
| NumPy | 2.5.2 | 2.5.5 |
| pandas | 3.0.5 | 3.1.2 |
| SciPy | in `requirements-lock.txt` | 1.18.1 |
| Hardware | CPU | CPU |

- **Seeds:** data sampling 7. Split 11 in the original study, 0 to 19 in the corrected one. Model seeds 0 to 9 for networks and 0 to 2 for trees in the original study.
- **Data:** the frozen files (22.2 MB) are in `DOCUMENTATION/Phase 0/frozen/` with hashes. The raw datasets are public and must be downloaded again for anything before that step.
- **Code changes of the corrected study:** `new results/code/corrections.patch`.
- **Rules fixed in advance:** `new results/plans/PLAN.md` and its two addenda.
- **All raw results:** `new results/raw/`.
- **Checks that passed:** all 300 jobs finished, the headline numbers were computed again by a second script, the 120 fresh-start jobs give the same uncompressed scores on all 280 values, and the original recorded results reproduce.
- **Three practical traps:** set `TF_USE_LEGACY_KERAS=1` before importing TensorFlow (QAT and pruning need Keras 2), pin scikit-learn, and never load Bot-IoT file by file.

---

## 18. Ethics and safety

- The study uses public datasets. No personal data was collected for it.
- The attack is a change to rows in a table. No attack traffic was sent.
- The live test stored six numbers per flow and no addresses, ports or contents. Capture only on a network where everyone has agreed.
- If you ever send real attack traffic: only between your own devices on a separate hotspot, and never on a home, college or public network.
- The evasion result describes a weakness of pruned trees in general. It doesn't target a product, and the advice (test before you deploy) comes with it.

---

## 19. Future work

In the order I would do it. The first four strengthen the paper, the rest are for later.

1. **Download one NF-v2 file and check `duration`.** Makes section 5.4 safe to publish.
2. **Test the int8 breakdown on a second dataset with almost no benign flows**, or thin out the benign class of an NF set step by step. This turns "one dataset" into a curve. It is the most valuable missing experiment.
3. **Run the fixed int8 models on the Pi again.** Size and speed should stay the same.
4. **Try other calibration methods** and see if they also break.
5. Get more benign Bot-IoT flows from its raw recordings.
6. Real packets: pad and delay a real attack between your own devices and check that it still works.
7. Labelled live traffic, for the accuracy that the live test can't give.
8. Random forest and XGBoost, sparse storage, a C++ runtime, and a power meter.
9. A threshold that adapts to the new network. Eleven of the 41 failed transfers had a usable ranking and a wrong threshold.

---

## 20. Timeline

| Date (2026) | What |
|---|---|
| 16 August | Phase 0 starts, datasets aligned |
| 23 August | One-way design approved. TON_IoT rebuilt, data v2.0 |
| 24 August to 7 September | Phase 1: review, NF-BoT-IoT rebuilt (v2.1), four directions frozen |
| 23 September | Literature checked against the PDFs |
| 26 September | Raspberry Pi set up, first int8 model runs on it |
| October | Mid-semester review asks for a security part |
| 4 November | Phase 2 and 3, Pi heat problem solved |
| 5 November | Phase 4 finished, security part done, Phase 5 starts |
| 7 November | Raw datasets deleted (88.64 GB) |
| 10 November | Power measurement dropped |
| By 28 December | Presentation done |
| 28 December | Broken `duration` found |
| 29 December | First 20-split check and an independent second check |
| 30 to 31 December | Corrected study, int8 fix, pruning check, old and new results separated, live capture test on the Pi |

---

## 21. The project's own mistakes

Reviewers trust a study more when it shows how it caught its errors. Use this as material for one paragraph and not as a list in the paper.

| | Mistake | How it was found |
|---|---|---|
| 1 | First feasibility test on the wrong Bot-IoT files | The right files turned the verdict around |
| 2 | TON_IoT built from 2 of 23 files | Check against the project's own rules |
| 3 | Failure reasons miscounted | Second diagnosis on the corrected data |
| 4 | A log entry for work that was never done | Self-check |
| 5 | A table typed by hand with the wrong network in 5 of 7 rows | Generated again from the results |
| 6 | A failed direction described as "fragile" | ROC-AUC showed that it ranks backwards |
| 7 | "Pairing makes noise worse" | The estimate from 10 values was too rough to say that |
| 8 | Noise pooled over directions, 11 times too high | The number was not believable |
| 9 | Noise floor treated as exact | Chi-square check on 3 seeds |
| 10 | Clock check without tolerance would have thrown away 15% of the Pi runs | A clock above its nominal speed can't be throttling |
| 11 | False speed difference from the order of measurement | Order reversed |
| 12 | A number typed by hand, 591 instead of 600 bytes | Automatic check |
| 13 | A summary said that trees don't vary between seeds | A figure script contradicted it |
| 14 | **One train/test split for the whole study** | 20 splits |
| 15 | **Broken `duration` not noticed for four months** | Preparing the live capture |
| 16 | **Calibration sample without benign flows** | 12 of 20 splits broke |
| 17 | One unseen network dropped from the security tables | Independent second check |
| 18 | Missing thresholds replaced by 0.5 without a warning | Independent second check |
| 19 | Pruning levels that continue from each other | Independent second check |
| 20 | Six wrong references in the draft | Checked on 30 December |

---

## 22. Glossary

| Term | Meaning |
|---|---|
| Benign | Normal traffic, not an attack |
| Bot-IoT 5% | The reduced version of Bot-IoT that its authors publish |
| Calibration sample | The flows used to choose the number ranges for int8 |
| `ccp_alpha` | The setting that decides how much a tree is cut back |
| Established | q at or below 0.05 over 20 splits |
| Evasion rate | Share of detected attacks that go unnoticed after the attacker's change |
| Flow | All packets of one conversation between two devices, summed up in one row |
| fp32 | Normal 32-bit numbers, the uncompressed model |
| Gap | F1 on the own network minus F1 on the unseen one |
| int8 | Weights and values stored as 8-bit whole numbers |
| Macro-F1 | Average of the F1 of both classes. A rare class counts as much as a common one |
| PTQ | Post-training quantization, called "int8 after training" here |
| QAT | Quantization-aware training |
| q | A p-value corrected for many comparisons |
| ROC-AUC | How well a model ranks attacks above normal traffic, whatever the threshold. 0.5 is guessing, below 0.5 is backwards |
| Split | One division of the training network into training and test part |
| TFLite, LiteRT | File format and runtime for small neural networks |
| Zeek, Argus, nProbe | Tools that turn packets into flows |

---

## 23. References and their status

Check every entry against the publisher's page before you submit. "Details not checked" means that I did not confirm volume and pages.

1. M. Cantone, C. Marrocco, A. Bria, "Machine learning in network intrusion detection: A cross-dataset generalization study," IEEE Access, vol. 12, pp. 144489-144508, 2024, doi 10.1109/ACCESS.2024.3472907. **Read** (arXiv 2402.10974).
2. S. Hooker, A. Courville, G. Clark, Y. Dauphin, A. Frome, "What do compressed deep neural networks forget?," arXiv 1911.05248. **Abstract read.**
3. M. Sarhan, S. Layeghy, M. Portmann, "Towards a standard feature set for network intrusion detection system datasets," arXiv 2101.11315, journal version in Mobile Networks and Applications. **Read.** Use this one for NF-v2. Journal details not checked.
4. T. Upender, M. Neelakantappa, C. P. Rao, J. Gera, V. L. Reddy, N. Yamsani, "CyberDetect MLP a big data enabled optimized deep learning framework for scalable cyberattack detection in IoT environments," Scientific Reports, vol. 15, 40865, 2025, doi 10.1038/s41598-025-24459-w. **Read in part.**
5. S. F. Misrak, H. M. Melaku, "Lightweight intrusion detection system for IoT with improved feature engineering and advanced dynamic quantization," Discover Internet of Things, vol. 5, 97, 2025, doi 10.1007/s43926-025-00203-8. **Read in September.**
6. B. A. Agbor, B. U.-A. Stephen, P. Asuquo, U. O. Luke, V. Anaga, "Hybrid CNN-BiLSTM-DNN approach for detecting cybersecurity threats in IoT networks," Computers, vol. 14, no. 2, 58, 2025, doi 10.3390/computers14020058. **Found.**
7. J. Huang et al., "LightKD: A lightweight intrusion detection method for IoT via knowledge distillation and structured pruning with dynamic quantization," 2026, doi 10.1145/3838457.3838555 (copied from your draft, not checked). **Only the title was found.**
8. Devika S, V. Hari, P. Narang, T. Alladi, V. Chamola, "FAST-IDS: A fast two-stage intrusion detection system with hybrid compression for real-time threat detection in connected and autonomous vehicles," arXiv 2512.24391, 2025. **Read in September.**
9. J. Lin, C. Gan, S. Han, "Defensive quantization: When efficiency meets robustness," ICLR 2019, arXiv 1904.08444. **Found.**
10. B. Vora, K. Patwari, S. M. Hafiz, Z. Shafiq, C.-N. Chuah, "Benchmarking adversarial robustness of compressed deep learning models," arXiv 2308.08160, 2023. **Found.**
11. I. Debicha, T. Debatty, J.-M. Dricot, W. Mees, "Adversarial training for deep learning-based intrusion detection systems," arXiv 2104.09852, 2021. **Read.**
12. G. Apruzzese, M. Andreolini, L. Ferretti, M. Marchetti, M. Colajanni, "Modeling realistic adversarial attacks against network intrusion detection systems," Digital Threats: Research and Practice, 2022, doi 10.1145/3469659. **Read in part.** Volume and pages not checked.
13. M. J. Hashemi, G. Cusack, E. Keller, "Towards evaluation of NIDSs in adversarial setting," Big-DAMA 2019. **Found.** Pages not checked.
14. M. elShehaby, A. Matrawy, "Evasion adversarial attacks remain impractical against ML-based network intrusion detection systems, especially dynamic ones," arXiv 2306.05494. **Read in part.**
15. D. Arp et al., "Dos and don'ts of machine learning in computer security," USENIX Security 2022. **Found.**
16. N. Koroniotis, N. Moustafa, E. Sitnikova, B. Turnbull, "Towards the development of realistic botnet dataset in the Internet of Things for network forensic analytics: Bot-IoT dataset," Future Generation Computer Systems, vol. 100, pp. 779-796, 2019. **Found.**
17. N. Moustafa, TON_IoT datasets, Sustainable Cities and Society, vol. 72, 102994, 2021. **Not checked.**
18. S. Garcia, A. Parmisano, M. J. Erquiaga, IoT-23, Stratosphere Laboratory, 2020. **Not checked.**
19. N. Moustafa, J. Slay, UNSW-NB15, MilCIS 2015. **Not checked.**
20. I. Sharafaldin, A. H. Lashkari, A. A. Ghorbani, ICISSP 2018, for the recordings behind NF-CIC2018. **Not checked.**
21. C. Nadeau, Y. Bengio, "Inference for the generalization error," Machine Learning, vol. 52, 2003, first at NIPS 1999. **Found.** For the corrected t-test.
22. Y. Benjamini, Y. Hochberg, "Controlling the false discovery rate," Journal of the Royal Statistical Society B, vol. 57, 1995. **Not checked.** For the BH correction.
23. X. Bouthillier et al., "Accounting for variance in machine learning benchmarks," MLSys 2021, arXiv 2103.03098. **Found.** Supports the point about splits and seeds. Read it before you cite it.
24. S. Ullah, J. Wu, M. M. Kamal, M. K. Alzaylaee, H. G. Mohamed, "Quantized intrusion detection for resource-constrained IoT: A comparative evaluation of efficiency and adversarial robustness," Computers, Materials and Continua, 2026, doi 10.32604/cmc.2026.084409. **Read in part.** Closest published paper.
25. M. A. Hakim, M. S. Uddin, T. I. Anich, "Cross-domain generalization failure in lightweight intrusion detection models for IIoT networks," arXiv 2607.00553, 2026. **Read in part.**
26. J. R. Campos, "An empirical evaluation of validation practices for machine learning-based network intrusion detection," arXiv 2611.36399, 2026. **Read in part.**
27. M. Z. Hossain, M. A. R. Khan, M. R. Islam, S. M. S. Islam, T. Gedeon, "Assessing generalisation capability of machine learning models for intrusion detection," arXiv 2605.04407, 2026. **Read.** Its abstract says "below 40%" but one value in its table is 77.79%, so quote the table.
28. Z. Yuan et al., "Benchmarking the reliability of post-training quantization: A particular focus on worst-case performance," arXiv 2303.13003, 2023. **Read in part.**
29. M. M. Rahaman, E. Chang, T. Haque, S. Das, "Post-training quantization of generative and discriminative LSTM text classifiers: A study of calibration, class balance, and robustness," arXiv 2507.09687, 2025. **Read in part.**
30. M. Williams, N. Aletras, "On the impact of calibration data in post-training quantization and pruning," arXiv 2311.09755. **Read in part.**
31. A. Broggi, N. Bastian, L. Fiondella, G. Kul, "Adaptive pruning of deep neural networks for resource-aware embedded intrusion detection on the edge," arXiv 2505.14592, 2025. **Read.**
32. S. Ismail, S. Dandan, A. Qushou, IEEE Access, vol. 13, pp. 73468-73483, 2025, doi 10.1109/ACCESS.2025.3554083. **Read in September.**
33. G. de C. Bertoli, L. A. Pereira Junior, O. Saotome, A. L. dos Santos, arXiv 2209.00721, 2022. **Read in September.**
34. "Compressed but Not Robust? Model Compression and Feasible Evasion in NetFlow-Based IoT Intrusion Detection," code repository EdgeRobust-IDS on GitHub. **Title only. Read it first.**

---

## Appendix A. Every gap comparison (100)

Change in the gap: above 0 means the unseen network lost more. "Own" and "unseen" are the changes in F1 behind it. ROC-AUC is the change on the unseen network. \* is established.

| Model | Method | Direction | Change in gap, main [low, high] | Own | Unseen | ROC-AUC | q | Change in gap, side check | q, side check |
|---|---|---|---|---|---|---|---|---|---|
| Tree | pruned 0.2 | Bot-IoT to IoT-23 | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 1.000 |
| Tree | pruned 0.2 | Bot-IoT to TON_IoT | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 1.000 |
| Tree | pruned 0.2 | NF-BoT-IoT to NF-ToN-IoT | +0.004 [-0.007, +0.012] | +0.001 | -0.004 | -0.012 | 0.153 | +0.004 | 0.790 |
| Tree | pruned 0.2 | NF-ToN-IoT to NF-CIC2018 | -0.001 [-0.007, +0.001] | 0.000 | +0.001 | +0.002 | 0.396 | -0.001 | 0.425 |
| Tree | pruned 0.4 | Bot-IoT to IoT-23 | -0.015 [-0.084, 0.000] | -0.014 | +0.001 | 0.000 | 0.214 | -0.015 | 0.285 |
| Tree | pruned 0.4 | Bot-IoT to TON_IoT | -0.016 [-0.079, 0.000] | -0.014 | +0.002 | +0.004 | 0.214 | -0.016 | 0.285 |
| Tree | pruned 0.4 | NF-BoT-IoT to NF-ToN-IoT | +0.008\* [-0.007, +0.017] | 0.000 | -0.008 | -0.028 | 0.010 | +0.006 | 0.752 |
| Tree | pruned 0.4 | NF-ToN-IoT to NF-CIC2018 | -0.014\* [-0.034, +0.005] | +0.001 | +0.015 | +0.014 | 0.019 | -0.006 | 0.107 |
| Tree | pruned 0.6 | Bot-IoT to IoT-23 | -0.086\* [-0.158, +0.012] | -0.084 | +0.002 | +0.002 | 0.001 | -0.086\* | 0.001 |
| Tree | pruned 0.6 | Bot-IoT to TON_IoT | -0.093\* [-0.162, +0.012] | -0.084 | +0.009 | +0.020 | 0.000 | -0.093\* | 0.000 |
| Tree | pruned 0.6 | NF-BoT-IoT to NF-ToN-IoT | +0.010\* [-0.003, +0.023] | -0.003 | -0.013 | -0.028 | 0.011 | +0.008 | 0.636 |
| Tree | pruned 0.6 | NF-ToN-IoT to NF-CIC2018 | -0.026\* [-0.043, -0.002] | 0.000 | +0.027 | +0.029 | 0.000 | -0.013\* | 0.003 |
| Tree | pruned 0.8 | Bot-IoT to IoT-23 | -0.303\* [-0.398, -0.155] | -0.272 | +0.031 | +0.025 | 0.000 | -0.303\* | 0.000 |
| Tree | pruned 0.8 | Bot-IoT to TON_IoT | -0.245\* [-0.314, -0.101] | -0.272 | -0.027 | +0.052 | 0.000 | -0.245\* | 0.000 |
| Tree | pruned 0.8 | NF-BoT-IoT to NF-ToN-IoT | -0.088 [-0.203, +0.007] | -0.014 | +0.074 | +0.013 | 0.080 | -0.003 | 0.924 |
| Tree | pruned 0.8 | NF-ToN-IoT to NF-CIC2018 | -0.026\* [-0.057, +0.006] | -0.028 | -0.002 | +0.001 | 0.007 | +0.028\* | 0.009 |
| Large network | pruned 0.2 | Bot-IoT to IoT-23 | -0.068 [-0.279, +0.454] | -0.031 | +0.037 | -0.016 | 0.577 | -0.068 | 0.636 |
| Large network | pruned 0.2 | Bot-IoT to TON_IoT | -0.003 [-0.119, +0.331] | -0.031 | -0.028 | +0.010 | 0.984 | -0.003 | 0.984 |
| Large network | pruned 0.2 | NF-BoT-IoT to NF-ToN-IoT | -0.017 [-0.129, +0.016] | +0.001 | +0.019 | +0.006 | 0.487 | -0.006 | 0.935 |
| Large network | pruned 0.2 | NF-ToN-IoT to NF-CIC2018 | -0.040\* [-0.092, +0.014] | -0.004 | +0.036 | -0.018 | 0.015 | -0.043 | 0.417 |
| Large network | pruned 0.4 | Bot-IoT to IoT-23 | -0.089 [-0.352, +0.621] | -0.020 | +0.069 | -0.016 | 0.470 | -0.089 | 0.514 |
| Large network | pruned 0.4 | Bot-IoT to TON_IoT | -0.007 [-0.160, +0.422] | -0.020 | -0.013 | 0.000 | 0.935 | -0.007 | 0.956 |
| Large network | pruned 0.4 | NF-BoT-IoT to NF-ToN-IoT | -0.005 [-0.109, +0.101] | +0.001 | +0.006 | +0.002 | 0.857 | -0.006 | 0.928 |
| Large network | pruned 0.4 | NF-ToN-IoT to NF-CIC2018 | -0.036\* [-0.111, +0.014] | +0.002 | +0.038 | -0.005 | 0.019 | -0.036 | 0.443 |
| Large network | pruned 0.6 | Bot-IoT to IoT-23 | -0.083 [-0.273, +0.225] | -0.016 | +0.066 | -0.019 | 0.227 | -0.083 | 0.295 |
| Large network | pruned 0.6 | Bot-IoT to TON_IoT | -0.019 [-0.133, +0.281] | -0.016 | +0.003 | -0.004 | 0.708 | -0.019 | 0.757 |
| Large network | pruned 0.6 | NF-BoT-IoT to NF-ToN-IoT | +0.009 [-0.017, +0.102] | +0.001 | -0.008 | -0.009 | 0.670 | -0.017 | 0.791 |
| Large network | pruned 0.6 | NF-ToN-IoT to NF-CIC2018 | -0.032\* [-0.106, +0.008] | +0.004 | +0.036 | +0.007 | 0.015 | -0.042 | 0.285 |
| Large network | pruned 0.8 | Bot-IoT to IoT-23 | -0.105 [-0.323, +0.631] | -0.004 | +0.101 | -0.015 | 0.414 | -0.105 | 0.451 |
| Large network | pruned 0.8 | Bot-IoT to TON_IoT | +0.006 [-0.158, +0.428] | -0.004 | -0.009 | -0.041 | 0.947 | +0.006 | 0.967 |
| Large network | pruned 0.8 | NF-BoT-IoT to NF-ToN-IoT | -0.029 [-0.180, +0.114] | -0.002 | +0.026 | -0.007 | 0.536 | +0.005 | 0.935 |
| Large network | pruned 0.8 | NF-ToN-IoT to NF-CIC2018 | -0.032 [-0.104, +0.046] | -0.009 | +0.023 | -0.013 | 0.113 | -0.065 | 0.053 |
| Large network | pruned 0.2, then int8 | Bot-IoT to IoT-23 | -0.226\* [-0.339, +0.013] | -0.036 | +0.190 | +0.005 | 0.000 | -0.226\* | 0.000 |
| Large network | pruned 0.2, then int8 | Bot-IoT to TON_IoT | -0.067\* [-0.162, +0.021] | -0.036 | +0.032 | +0.039 | 0.011 | -0.067\* | 0.013 |
| Large network | pruned 0.2, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.016 [-0.123, +0.016] | 0.000 | +0.016 | -0.017 | 0.470 | -0.016 | 0.791 |
| Large network | pruned 0.2, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.041\* [-0.105, +0.013] | -0.006 | +0.035 | -0.016 | 0.025 | -0.030 | 0.552 |
| Large network | pruned 0.4, then int8 | Bot-IoT to IoT-23 | -0.218\* [-0.377, +0.004] | -0.028 | +0.190 | -0.002 | 0.000 | -0.218\* | 0.000 |
| Large network | pruned 0.4, then int8 | Bot-IoT to TON_IoT | -0.063\* [-0.185, +0.018] | -0.028 | +0.035 | +0.039 | 0.025 | -0.063\* | 0.035 |
| Large network | pruned 0.4, then int8 | NF-BoT-IoT to NF-ToN-IoT | +0.004 [-0.023, +0.107] | -0.001 | -0.004 | -0.013 | 0.838 | -0.026 | 0.674 |
| Large network | pruned 0.4, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.040\* [-0.121, +0.015] | 0.000 | +0.039 | -0.010 | 0.044 | -0.037 | 0.425 |
| Large network | pruned 0.6, then int8 | Bot-IoT to IoT-23 | -0.223\* [-0.402, +0.010] | -0.033 | +0.190 | -0.001 | 0.001 | -0.223\* | 0.001 |
| Large network | pruned 0.6, then int8 | Bot-IoT to TON_IoT | -0.072\* [-0.211, +0.002] | -0.033 | +0.039 | +0.041 | 0.020 | -0.072\* | 0.029 |
| Large network | pruned 0.6, then int8 | NF-BoT-IoT to NF-ToN-IoT | +0.008 [-0.020, +0.108] | -0.001 | -0.009 | -0.029 | 0.708 | -0.008 | 0.935 |
| Large network | pruned 0.6, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.034\* [-0.096, +0.008] | 0.000 | +0.035 | +0.003 | 0.044 | -0.042 | 0.285 |
| Large network | pruned 0.8, then int8 | Bot-IoT to IoT-23 | -0.205\* [-0.339, +0.009] | -0.015 | +0.190 | 0.000 | 0.000 | -0.205\* | 0.000 |
| Large network | pruned 0.8, then int8 | Bot-IoT to TON_IoT | -0.057\* [-0.165, +0.020] | -0.015 | +0.043 | +0.044 | 0.028 | -0.057\* | 0.040 |
| Large network | pruned 0.8, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.016 [-0.182, +0.113] | -0.003 | +0.012 | -0.013 | 0.722 | +0.021 | 0.636 |
| Large network | pruned 0.8, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.044\* [-0.123, +0.031] | -0.013 | +0.031 | -0.008 | 0.046 | -0.054 | 0.110 |
| Large network | int8 | Bot-IoT to IoT-23 | -0.179\* [-0.234, +0.013] | -0.001 | +0.178 | -0.002 | 0.001 | -0.179\* | 0.001 |
| Large network | int8 | Bot-IoT to TON_IoT | -0.042\* [-0.065, +0.013] | -0.001 | +0.040 | +0.035 | 0.001 | -0.042\* | 0.001 |
| Large network | int8 | NF-BoT-IoT to NF-ToN-IoT | -0.003 [-0.018, +0.008] | -0.002 | +0.001 | -0.016 | 0.321 | +0.020 | 0.690 |
| Large network | int8 | NF-ToN-IoT to NF-CIC2018 | -0.001 [-0.029, +0.028] | -0.003 | -0.002 | -0.004 | 0.878 | +0.013 | 0.358 |
| Large network | QAT int8 | Bot-IoT to IoT-23 | -0.204\* [-0.415, +0.013] | -0.015 | +0.189 | -0.003 | 0.001 | -0.204\* | 0.001 |
| Large network | QAT int8 | Bot-IoT to TON_IoT | -0.045 [-0.223, +0.054] | -0.015 | +0.030 | +0.032 | 0.214 | -0.045 | 0.285 |
| Large network | QAT int8 | NF-BoT-IoT to NF-ToN-IoT | -0.001 [-0.116, +0.104] | -0.003 | -0.002 | -0.033 | 0.984 | +0.032 | 0.451 |
| Large network | QAT int8 | NF-ToN-IoT to NF-CIC2018 | -0.058\* [-0.121, +0.015] | -0.013 | +0.045 | -0.021 | 0.003 | -0.027 | 0.451 |
| Small network | pruned 0.2 | Bot-IoT to IoT-23 | -0.009 [-0.269, +0.222] | +0.001 | +0.010 | -0.002 | 0.917 | -0.009 | 0.939 |
| Small network | pruned 0.2 | Bot-IoT to TON_IoT | -0.005 [-0.110, +0.059] | +0.001 | +0.007 | +0.017 | 0.812 | -0.005 | 0.842 |
| Small network | pruned 0.2 | NF-BoT-IoT to NF-ToN-IoT | +0.010 [-0.006, +0.121] | 0.000 | -0.009 | +0.008 | 0.576 | -0.035 | 0.391 |
| Small network | pruned 0.2 | NF-ToN-IoT to NF-CIC2018 | -0.019 [-0.062, +0.032] | -0.004 | +0.014 | -0.003 | 0.131 | -0.034 | 0.161 |
| Small network | pruned 0.4 | Bot-IoT to IoT-23 | -0.031 [-0.263, +0.223] | +0.001 | +0.032 | -0.011 | 0.708 | -0.031 | 0.760 |
| Small network | pruned 0.4 | Bot-IoT to TON_IoT | -0.007 [-0.094, +0.048] | +0.001 | +0.008 | +0.003 | 0.720 | -0.007 | 0.777 |
| Small network | pruned 0.4 | NF-BoT-IoT to NF-ToN-IoT | -0.008 [-0.169, +0.115] | 0.000 | +0.008 | +0.005 | 0.838 | -0.025 | 0.443 |
| Small network | pruned 0.4 | NF-ToN-IoT to NF-CIC2018 | -0.020 [-0.100, +0.060] | -0.003 | +0.016 | -0.009 | 0.398 | -0.035 | 0.285 |
| Small network | pruned 0.6 | Bot-IoT to IoT-23 | -0.094 [-0.266, +0.180] | -0.007 | +0.088 | +0.008 | 0.178 | -0.094 | 0.253 |
| Small network | pruned 0.6 | Bot-IoT to TON_IoT | -0.016 [-0.078, +0.072] | -0.007 | +0.009 | -0.026 | 0.465 | -0.016 | 0.505 |
| Small network | pruned 0.6 | NF-BoT-IoT to NF-ToN-IoT | -0.028 [-0.221, +0.146] | -0.003 | +0.025 | -0.001 | 0.674 | -0.021 | 0.522 |
| Small network | pruned 0.6 | NF-ToN-IoT to NF-CIC2018 | -0.042\* [-0.099, +0.016] | -0.016 | +0.026 | -0.001 | 0.013 | -0.060 | 0.110 |
| Small network | pruned 0.8 | Bot-IoT to IoT-23 | -0.065 [-0.363, +0.392] | -0.026 | +0.039 | -0.040 | 0.708 | -0.065 | 0.752 |
| Small network | pruned 0.8 | Bot-IoT to TON_IoT | +0.020 [-0.205, +0.349] | -0.026 | -0.046 | -0.038 | 0.847 | +0.020 | 0.908 |
| Small network | pruned 0.8 | NF-BoT-IoT to NF-ToN-IoT | -0.087 [-0.435, +0.124] | -0.043 | +0.045 | -0.018 | 0.193 | -0.001 | 0.984 |
| Small network | pruned 0.8 | NF-ToN-IoT to NF-CIC2018 | -0.058\* [-0.174, -0.010] | -0.043 | +0.016 | -0.028 | 0.003 | -0.008 | 0.939 |
| Small network | pruned 0.2, then int8 | Bot-IoT to IoT-23 | -0.210\* [-0.365, 0.000] | -0.010 | +0.200 | -0.016 | 0.000 | -0.210\* | 0.000 |
| Small network | pruned 0.2, then int8 | Bot-IoT to TON_IoT | -0.058\* [-0.205, 0.000] | -0.010 | +0.049 | +0.036 | 0.011 | -0.058\* | 0.013 |
| Small network | pruned 0.2, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.001 [-0.155, +0.122] | -0.002 | -0.001 | -0.015 | 0.984 | -0.030 | 0.451 |
| Small network | pruned 0.2, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.011 [-0.056, +0.057] | 0.000 | +0.011 | -0.002 | 0.570 | +0.011 | 0.790 |
| Small network | pruned 0.4, then int8 | Bot-IoT to IoT-23 | -0.211\* [-0.366, 0.000] | -0.011 | +0.200 | -0.016 | 0.000 | -0.211\* | 0.000 |
| Small network | pruned 0.4, then int8 | Bot-IoT to TON_IoT | -0.059\* [-0.205, +0.002] | -0.011 | +0.048 | +0.032 | 0.013 | -0.059\* | 0.016 |
| Small network | pruned 0.4, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.016 [-0.163, +0.120] | -0.002 | +0.013 | -0.012 | 0.708 | -0.032 | 0.417 |
| Small network | pruned 0.4, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.021 [-0.085, +0.057] | -0.001 | +0.020 | -0.004 | 0.300 | -0.001 | 0.984 |
| Small network | pruned 0.6, then int8 | Bot-IoT to IoT-23 | -0.217\* [-0.378, +0.001] | -0.017 | +0.200 | -0.014 | 0.000 | -0.217\* | 0.000 |
| Small network | pruned 0.6, then int8 | Bot-IoT to TON_IoT | -0.064\* [-0.185, 0.000] | -0.017 | +0.047 | +0.034 | 0.003 | -0.064\* | 0.004 |
| Small network | pruned 0.6, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.024 [-0.176, +0.147] | -0.005 | +0.019 | +0.001 | 0.708 | -0.023 | 0.451 |
| Small network | pruned 0.6, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.035\* [-0.075, +0.027] | -0.014 | +0.020 | -0.001 | 0.017 | -0.023 | 0.607 |
| Small network | pruned 0.8, then int8 | Bot-IoT to IoT-23 | -0.228\* [-0.363, +0.157] | -0.037 | +0.190 | -0.022 | 0.002 | -0.228\* | 0.003 |
| Small network | pruned 0.8, then int8 | Bot-IoT to TON_IoT | -0.077 [-0.208, +0.167] | -0.037 | +0.040 | +0.041 | 0.110 | -0.077 | 0.145 |
| Small network | pruned 0.8, then int8 | NF-BoT-IoT to NF-ToN-IoT | -0.094 [-0.435, +0.124] | -0.044 | +0.050 | -0.024 | 0.156 | -0.003 | 0.968 |
| Small network | pruned 0.8, then int8 | NF-ToN-IoT to NF-CIC2018 | -0.056\* [-0.138, +0.006] | -0.041 | +0.014 | -0.030 | 0.001 | +0.004 | 0.975 |
| Small network | int8 | Bot-IoT to IoT-23 | -0.208\* [-0.359, 0.000] | -0.008 | +0.200 | -0.016 | 0.000 | -0.208\* | 0.000 |
| Small network | int8 | Bot-IoT to TON_IoT | -0.053\* [-0.196, +0.005] | -0.008 | +0.045 | +0.035 | 0.010 | -0.053\* | 0.012 |
| Small network | int8 | NF-BoT-IoT to NF-ToN-IoT | -0.017 [-0.200, +0.007] | -0.002 | +0.014 | -0.001 | 0.577 | -0.005 | 0.790 |
| Small network | int8 | NF-ToN-IoT to NF-CIC2018 | -0.002 [-0.039, +0.039] | +0.002 | +0.004 | +0.003 | 0.867 | +0.031 | 0.110 |
| Small network | QAT int8 | Bot-IoT to IoT-23 | -0.202\* [-0.264, +0.008] | -0.003 | +0.199 | -0.017 | 0.000 | -0.202\* | 0.000 |
| Small network | QAT int8 | Bot-IoT to TON_IoT | -0.049\* [-0.106, +0.005] | -0.003 | +0.047 | +0.036 | 0.000 | -0.049\* | 0.000 |
| Small network | QAT int8 | NF-BoT-IoT to NF-ToN-IoT | -0.015 [-0.188, +0.124] | -0.004 | +0.011 | -0.011 | 0.802 | +0.007 | 0.699 |
| Small network | QAT int8 | NF-ToN-IoT to NF-CIC2018 | -0.027 [-0.118, +0.011] | -0.006 | +0.021 | -0.003 | 0.119 | -0.012 | 0.699 |
| Logistic regression | int8 weights | Bot-IoT to IoT-23 | +0.001 [-0.001, +0.013] | +0.001 | 0.000 | +0.001 | 0.708 | +0.001 | 0.752 |
| Logistic regression | int8 weights | Bot-IoT to TON_IoT | +0.001 [-0.003, +0.013] | +0.001 | 0.000 | 0.000 | 0.722 | +0.001 | 0.788 |
| Logistic regression | int8 weights | NF-BoT-IoT to NF-ToN-IoT | 0.000 [-0.002, +0.001] | 0.000 | 0.000 | 0.000 | 0.812 | 0.000 | 0.552 |
| Logistic regression | int8 weights | NF-ToN-IoT to NF-CIC2018 | +0.001 [-0.003, +0.006] | 0.000 | -0.001 | 0.000 | 0.708 | 0.000 | 0.935 |

---

## Appendix B. Every evasion comparison (84)

Share of detected attacks that can be hidden, before and after compression, with the threshold at 0.5. \* is established. Bot-IoT rows are the same in the side check, but q can differ because it is corrected over all 84. Some established changes are far too small to matter, so read the size first.

| Model | Method | Trained on | Tested on | Before | After, main | Change [low, high] | q | Before and after, side check | q, side check |
|---|---|---|---|---|---|---|---|---|---|
| Tree | pruned 0.4 | Bot-IoT | IoT-23 | 18.0% | 26.7% | +8.7 [0.0, +99.7] | 0.805 | 18.0% to 26.7% | 0.645 |
| Tree | pruned 0.4 | Bot-IoT | TON_IoT | 34.1% | 42.1% | +8.0 [-0.5, +76.4] | 0.765 | 34.1% to 42.1% | 0.590 |
| Tree | pruned 0.4 | Bot-IoT | Bot-IoT (own) | 77.3% | 84.6% | +7.2 [0.0, +61.7] | 0.772 | 77.3% to 84.6% | 0.613 |
| Tree | pruned 0.4 | NF-BoT-IoT | NF-ToN-IoT | 100.0% | 99.9%\* | 0.0 [-0.1, 0.0] | 0.002 | 100.0% to 100.0% | 0.832 |
| Tree | pruned 0.4 | NF-BoT-IoT | NF-BoT-IoT (own) | 97.9% | 97.9% | 0.0 [-0.1, +0.1] | 0.940 | 95.7% to 95.7% | 0.715 |
| Tree | pruned 0.4 | NF-ToN-IoT | NF-CIC2018 | 99.7% | 100.0% | +0.3 [0.0, +2.2] | 0.765 | 95.3% to 96.2% | 0.227 |
| Tree | pruned 0.4 | NF-ToN-IoT | NF-ToN-IoT (own) | 82.2% | 83.9% | +1.6 [0.0, +10.6] | 0.765 | 73.9% to 76.6% | 0.613 |
| Tree | pruned 0.6 | Bot-IoT | IoT-23 | 18.0% | 85.0%\* | +67.0 [0.0, +99.8] | 0.002 | 18.0% to 85.0%\* | 0.001 |
| Tree | pruned 0.6 | Bot-IoT | TON_IoT | 34.1% | 88.6%\* | +54.5 [+0.1, +93.2] | 0.001 | 34.1% to 88.6%\* | 0.001 |
| Tree | pruned 0.6 | Bot-IoT | Bot-IoT (own) | 77.3% | 98.8% | +21.5 [+2.6, +90.7] | 0.120 | 77.3% to 98.8% | 0.078 |
| Tree | pruned 0.6 | NF-BoT-IoT | NF-ToN-IoT | 100.0% | 99.9%\* | -0.1 [-0.1, 0.0] | 0.000 | 100.0% to 100.0% | 0.072 |
| Tree | pruned 0.6 | NF-BoT-IoT | NF-BoT-IoT (own) | 97.9% | 97.9% | 0.0 [-0.1, +0.1] | 0.769 | 95.7% to 96.3%\* | 0.000 |
| Tree | pruned 0.6 | NF-ToN-IoT | NF-CIC2018 | 99.7% | 100.0% | +0.3 [0.0, +2.2] | 0.765 | 95.3% to 97.6% | 0.072 |
| Tree | pruned 0.6 | NF-ToN-IoT | NF-ToN-IoT (own) | 82.2% | 84.2% | +1.9 [-0.3, +11.0] | 0.676 | 73.9% to 86.6%\* | 0.008 |
| Tree | pruned 0.8 | Bot-IoT | IoT-23 | 18.0% | 85.0%\* | +67.0 [0.0, +99.8] | 0.002 | 18.0% to 85.0%\* | 0.001 |
| Tree | pruned 0.8 | Bot-IoT | TON_IoT | 34.1% | 88.5%\* | +54.4 [-3.8, +93.2] | 0.001 | 34.1% to 88.5%\* | 0.001 |
| Tree | pruned 0.8 | Bot-IoT | Bot-IoT (own) | 77.3% | 99.0% | +21.6 [+2.6, +90.7] | 0.120 | 77.3% to 99.0% | 0.078 |
| Tree | pruned 0.8 | NF-BoT-IoT | NF-ToN-IoT | 100.0% | 99.9% | 0.0 [-0.3, +0.1] | 0.885 | 100.0% to 100.0%\* | 0.000 |
| Tree | pruned 0.8 | NF-BoT-IoT | NF-BoT-IoT (own) | 97.9% | 98.7%\* | +0.8 [0.0, +1.6] | 0.003 | 95.7% to 96.2%\* | 0.000 |
| Tree | pruned 0.8 | NF-ToN-IoT | NF-CIC2018 | 99.7% | 94.9%\* | -4.7 [-5.5, -2.6] | 0.000 | 95.3% to 100.0%\* | 0.001 |
| Tree | pruned 0.8 | NF-ToN-IoT | NF-ToN-IoT (own) | 82.2% | 58.4%\* | -23.8 [-29.5, -12.2] | 0.000 | 73.9% to 100.0%\* | 0.000 |
| Large network | pruned 0.8 | Bot-IoT | IoT-23 | 54.9% | 17.6% | -37.3 [-99.9, +21.3] | 0.328 | 54.9% to 17.6% | 0.215 |
| Large network | pruned 0.8 | Bot-IoT | TON_IoT | 79.6% | 45.6% | -34.0 [-78.0, +35.0] | 0.138 | 79.6% to 45.6% | 0.092 |
| Large network | pruned 0.8 | Bot-IoT | Bot-IoT (own) | 90.5% | 98.5% | +8.0 [-8.1, +98.8] | 0.805 | 90.5% to 98.5% | 0.706 |
| Large network | pruned 0.8 | NF-BoT-IoT | NF-ToN-IoT | 93.8% | 53.5%\* | -40.3 [-91.8, +0.3] | 0.014 | 98.1% to 94.1% | 0.776 |
| Large network | pruned 0.8 | NF-BoT-IoT | NF-BoT-IoT (own) | 91.3% | 43.8%\* | -47.5 [-95.9, -0.3] | 0.050 | 96.5% to 92.9% | 0.716 |
| Large network | pruned 0.8 | NF-ToN-IoT | NF-CIC2018 | 96.4% | 99.4% | +3.0 [-0.1, +16.8] | 0.676 | 39.0% to 75.1% | 0.227 |
| Large network | pruned 0.8 | NF-ToN-IoT | NF-ToN-IoT (own) | 97.7% | 97.9% | +0.2 [-17.8, +20.3] | 0.985 | 49.2% to 82.7% | 0.066 |
| Large network | pruned 0.8, then int8 | Bot-IoT | IoT-23 | 54.9% | 8.6% | -46.3 [-99.8, +71.4] | 0.224 | 54.9% to 8.6% | 0.155 |
| Large network | pruned 0.8, then int8 | Bot-IoT | TON_IoT | 79.6% | 44.2% | -35.4 [-80.2, +61.5] | 0.224 | 79.6% to 44.2% | 0.155 |
| Large network | pruned 0.8, then int8 | Bot-IoT | Bot-IoT (own) | 90.5% | 93.8% | +3.3 [-35.0, +98.8] | 0.919 | 90.5% to 93.8% | 0.850 |
| Large network | pruned 0.8, then int8 | NF-BoT-IoT | NF-ToN-IoT | 93.8% | 54.0%\* | -39.8 [-89.8, +0.3] | 0.014 | 98.1% to 99.7% | 0.796 |
| Large network | pruned 0.8, then int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 91.3% | 43.6%\* | -47.7 [-95.8, -0.3] | 0.049 | 96.5% to 96.2% | 0.841 |
| Large network | pruned 0.8, then int8 | NF-ToN-IoT | NF-CIC2018 | 96.4% | 99.9% | +3.5 [0.0, +16.7] | 0.676 | 39.0% to 83.4% | 0.072 |
| Large network | pruned 0.8, then int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 97.7% | 97.9% | +0.2 [-18.6, +20.3] | 0.985 | 49.2% to 88.7%\* | 0.008 |
| Large network | int8 | Bot-IoT | IoT-23 | 54.9% | 60.9% | +6.1 [0.0, +88.9] | 0.805 | 54.9% to 60.9% | 0.712 |
| Large network | int8 | Bot-IoT | TON_IoT | 79.6% | 80.7% | +1.1 [-7.0, +27.3] | 0.861 | 79.6% to 80.7% | 0.801 |
| Large network | int8 | Bot-IoT | Bot-IoT (own) | 90.5% | 90.0% | -0.5 [-20.8, +11.6] | 0.940 | 90.5% to 90.0% | 0.892 |
| Large network | int8 | NF-BoT-IoT | NF-ToN-IoT | 93.8% | 92.8% | -1.0 [-15.8, +0.3] | 0.805 | 98.1% to 100.0% | 0.776 |
| Large network | int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 91.3% | 90.7% | -0.7 [-19.8, +2.2] | 0.885 | 96.5% to 95.8% | 0.428 |
| Large network | int8 | NF-ToN-IoT | NF-CIC2018 | 96.4% | 96.5% | +0.1 [-15.2, +15.7] | 0.990 | 39.0% to 68.3% | 0.308 |
| Large network | int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 97.7% | 97.7% | 0.0 [-1.0, +0.3] | 0.945 | 49.2% to 73.7% | 0.156 |
| Large network | QAT int8 | Bot-IoT | IoT-23 | 54.9% | 45.3% | -9.5 [-99.6, +99.5] | 0.914 | 54.9% to 45.3% | 0.842 |
| Large network | QAT int8 | Bot-IoT | TON_IoT | 79.6% | 66.3% | -13.3 [-77.2, +36.7] | 0.805 | 79.6% to 66.3% | 0.669 |
| Large network | QAT int8 | Bot-IoT | Bot-IoT (own) | 90.5% | 95.5% | +5.0 [-49.3, +88.8] | 0.856 | 90.5% to 95.5% | 0.796 |
| Large network | QAT int8 | NF-BoT-IoT | NF-ToN-IoT | 93.8% | 94.1% | +0.3 [-9.1, +14.9] | 0.940 | 98.1% to 100.0% | 0.776 |
| Large network | QAT int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 91.3% | 91.9% | +0.6 [-3.5, +18.3] | 0.885 | 96.5% to 96.5% | 0.953 |
| Large network | QAT int8 | NF-ToN-IoT | NF-CIC2018 | 96.4% | 97.2% | +0.8 [-2.4, +16.4] | 0.856 | 39.0% to 65.6% | 0.363 |
| Large network | QAT int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 97.7% | 99.1% | +1.5 [-2.1, +20.1] | 0.805 | 49.2% to 68.7% | 0.172 |
| Small network | pruned 0.8 | Bot-IoT | IoT-23 | 54.8% | 26.6% | -28.3 [-99.7, +75.6] | 0.676 | 54.8% to 26.6% | 0.445 |
| Small network | pruned 0.8 | Bot-IoT | TON_IoT | 76.1% | 55.8% | -20.3 [-99.7, +39.4] | 0.676 | 76.1% to 55.8% | 0.454 |
| Small network | pruned 0.8 | Bot-IoT | Bot-IoT (own) | 95.7% | 91.1% | -4.6 [-99.8, +25.2] | 0.856 | 95.7% to 91.1% | 0.796 |
| Small network | pruned 0.8 | NF-BoT-IoT | NF-ToN-IoT | 83.9% | 58.1% | -25.8 [-85.5, +64.0] | 0.556 | 85.0% to 67.5% | 0.613 |
| Small network | pruned 0.8 | NF-BoT-IoT | NF-BoT-IoT (own) | 79.1% | 62.4% | -16.7 [-95.6, +97.1] | 0.805 | 88.9% to 74.1% | 0.617 |
| Small network | pruned 0.8 | NF-ToN-IoT | NF-CIC2018 | 98.4% | 93.1% | -5.3 [-83.1, +8.2] | 0.805 | 24.3% to 81.9%\* | 0.008 |
| Small network | pruned 0.8 | NF-ToN-IoT | NF-ToN-IoT (own) | 98.8% | 93.5% | -5.3 [-84.3, +3.0] | 0.805 | 33.8% to 80.8%\* | 0.026 |
| Small network | pruned 0.8, then int8 | Bot-IoT | IoT-23 | 54.8% | 30.1% | -24.7 [-99.7, +93.2] | 0.765 | 54.8% to 30.1% | 0.530 |
| Small network | pruned 0.8, then int8 | Bot-IoT | TON_IoT | 76.1% | 60.5% | -15.6 [-99.7, +39.6] | 0.801 | 76.1% to 60.5% | 0.621 |
| Small network | pruned 0.8, then int8 | Bot-IoT | Bot-IoT (own) | 95.7% | 89.8% | -5.9 [-99.8, +23.0] | 0.847 | 95.7% to 89.8% | 0.775 |
| Small network | pruned 0.8, then int8 | NF-BoT-IoT | NF-ToN-IoT | 83.9% | 56.7% | -27.2 [-85.2, +63.3] | 0.469 | 85.0% to 75.3% | 0.776 |
| Small network | pruned 0.8, then int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 79.1% | 61.4% | -17.7 [-95.6, +97.5] | 0.792 | 88.9% to 84.1% | 0.834 |
| Small network | pruned 0.8, then int8 | NF-ToN-IoT | NF-CIC2018 | 98.4% | 92.8% | -5.6 [-83.3, +9.7] | 0.805 | 24.3% to 86.9%\* | 0.001 |
| Small network | pruned 0.8, then int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 98.8% | 93.5% | -5.4 [-85.8, +3.0] | 0.805 | 33.8% to 84.8%\* | 0.006 |
| Small network | int8 | Bot-IoT | IoT-23 | 54.8% | 54.9% | +0.1 [0.0, +0.6] | 0.765 | 54.8% to 54.9% | 0.530 |
| Small network | int8 | Bot-IoT | TON_IoT | 76.1% | 77.9% | +1.8 [-1.0, +37.0] | 0.856 | 76.1% to 77.9% | 0.776 |
| Small network | int8 | Bot-IoT | Bot-IoT (own) | 95.7% | 91.7% | -4.0 [-53.7, +4.6] | 0.805 | 95.7% to 91.7% | 0.712 |
| Small network | int8 | NF-BoT-IoT | NF-ToN-IoT | 83.9% | 82.6% | -1.3 [-22.8, +3.7] | 0.845 | 85.0% to 87.9% | 0.742 |
| Small network | int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 79.1% | 78.6% | -0.5 [-7.5, +1.4] | 0.855 | 88.9% to 93.7% | 0.617 |
| Small network | int8 | NF-ToN-IoT | NF-CIC2018 | 98.4% | 98.4% | 0.0 [-14.0, +13.3] | 0.990 | 24.3% to 70.4% | 0.051 |
| Small network | int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 98.8% | 98.8% | -0.1 [-2.3, +0.3] | 0.919 | 33.8% to 72.3% | 0.051 |
| Small network | QAT int8 | Bot-IoT | IoT-23 | 54.8% | 47.7% | -7.1 [-98.7, +99.5] | 0.861 | 54.8% to 47.7% | 0.801 |
| Small network | QAT int8 | Bot-IoT | TON_IoT | 76.1% | 75.1% | -1.0 [-68.6, +38.1] | 0.978 | 76.1% to 75.1% | 0.954 |
| Small network | QAT int8 | Bot-IoT | Bot-IoT (own) | 95.7% | 89.3% | -6.4 [-70.2, +22.8] | 0.805 | 95.7% to 89.3% | 0.715 |
| Small network | QAT int8 | NF-BoT-IoT | NF-ToN-IoT | 83.9% | 90.6% | +6.7 [-9.0, +43.3] | 0.676 | 85.0% to 97.0% | 0.285 |
| Small network | QAT int8 | NF-BoT-IoT | NF-BoT-IoT (own) | 79.1% | 84.6% | +5.5 [-0.1, +54.4] | 0.765 | 88.9% to 94.8% | 0.401 |
| Small network | QAT int8 | NF-ToN-IoT | NF-CIC2018 | 98.4% | 98.9% | +0.5 [-0.9, +10.4] | 0.856 | 24.3% to 46.4% | 0.316 |
| Small network | QAT int8 | NF-ToN-IoT | NF-ToN-IoT (own) | 98.8% | 99.3% | +0.4 [-3.5, +6.7] | 0.856 | 33.8% to 48.6% | 0.445 |
| Logistic regression | int8 weights | Bot-IoT | IoT-23 | 0.0% | 0.0% | 0.0 [0.0, 0.0] | 0.856 | 0.0% to 0.0% | 0.796 |
| Logistic regression | int8 weights | Bot-IoT | TON_IoT | 3.0% | 3.0% | 0.0 [-0.8, +0.2] | 0.856 | 3.0% to 3.0% | 0.796 |
| Logistic regression | int8 weights | Bot-IoT | Bot-IoT (own) | 0.1% | 0.1% | 0.0 [0.0, 0.0] | 0.940 | 0.1% to 0.1% | 0.892 |
| Logistic regression | int8 weights | NF-BoT-IoT | NF-ToN-IoT | 31.4% | 31.4% | 0.0 [-0.2, +0.1] | 0.955 | 100.0% to 100.0% | 1.000 |
| Logistic regression | int8 weights | NF-BoT-IoT | NF-BoT-IoT (own) | 0.2% | 0.2% | 0.0 [-0.1, +0.3] | 0.805 | 100.0% to 100.0% | 1.000 |
| Logistic regression | int8 weights | NF-ToN-IoT | NF-CIC2018 | 0.0% | 0.0% | 0.0 [0.0, 0.0] | 1.000 | 0.0% to 0.0% | 1.000 |
| Logistic regression | int8 weights | NF-ToN-IoT | NF-ToN-IoT (own) | 0.0% | 0.0% | 0.0 [0.0, 0.0] | 0.856 | 0.0% to 0.0% | 0.842 |

---

## Appendix C. The 31 statements you can write

From `new results/NEW_CLAIMS.md`, with the condition that belongs to each. N8 to N25 support N1 to N7. P1 to P6 are about the Raspberry Pi and file sizes.

| | Statement | Main result | Side check | Condition | Sure |
|---|---|---|---|---|---|
| **N1** | Converting a trained network to int8 can silently break it when the calibration sample contains almost no benign traffic. | Bot-IoT, original recipe (200 random flows, at most 1 of them benign): on 12 of 20 splits every benign flow was called an attack. F1 on the own network fell from 0.756 to 0.588 on the large network and from 0.753 to 0.586 on the small one | Same, Bot-IoT does not change | Shown on Bot-IoT, which has 101 benign flows among 150,000. The NF samples had 36 or more benign flows, and int8 broke nothing there | certain |
| **N2** | At least 5 benign calibration flows prevent the breakdown, 10 are safer, and a larger random sample does not solve it. | With 5 benign flows 0 of 200 conversions broke and F1 fell by more than 0.05 in 18. With 10 it fell in 3. With 1,000 random flows 28 of 200 still broke. The repaired networks score 0.754 and 0.745, with no established loss | Same, Bot-IoT does not change | The recipe was chosen after the failure was seen. The number 5 was fixed before this check | certain |
| **N3** | Pruning a decision tree makes its detections easy to evade. | Bot-IoT to IoT-23: attacks that can be hidden rise from 18.0% to 85.0% at pruning 0.6 and 85.0% at 0.8, above 95% on 17 of 20 splits. On TON_IoT from 34.1% to 88.6% and 88.5%. Attacks that no allowed change can hide fall from 90.7% to 15.0% on IoT-23 | Same, Bot-IoT does not change | Single splits range from 0% to 100%, so give the range. Shown for the tree trained on Bot-IoT. On its own network the rise is not established. The NF trees don't support it: those from NF-BoT-IoT are over 90% evadable from the start, and on NF-ToN-IoT pruning at 0.8 makes evasion harder with duration removed and easier with it repaired | certain |
| **N4** | One train/test split is not enough to claim a compression penalty, however many training seeds are used. | Four pruned trees looked worse on unseen networks on one split, with every check passed. Over 20 splits none of the four is established in both versions of the data | Same conclusion | Say that the 20 splits share their data, and that the test corrects for this | certain |
| **N5** | A higher F1 on an unseen network after compression can be a threshold effect and not better detection. | int8 raises the large network's F1 on IoT-23 from 0.547 to 0.725, while ROC-AUC stays at 0.677 and 0.675 | Same, Bot-IoT does not change | Report ROC-AUC beside F1 everywhere | certain |
| **N6** | Pruning a network does not make its file smaller. Quantization does, and QAT gives the smallest file. | Pruning saves 0 bytes at every level on both networks. int8 after training saves 28,120 bytes on the large network and 600 on the small one. QAT saves 32,840 and 1,216 | Same | TFLite files without sparse storage or extra file compression. That is why the zeros save nothing | certain |
| **N7** | Extra training can look like an effect of pruning. | With pruning levels that continue from each other, 11 of 32 gaps on the NF data narrowed. With every level started from the original network it is 3 of 32, and against a network that only had one round of extra training (15 epochs) it is 0 of 64 over all directions | Not run | 0 of 64 means no evidence for an effect. It does not prove that there is none. The last comparison was added after the run | certain for the counts, likely for the reason |
| **N8** | Detectors rarely transfer to another network, and never in both directions. | 10 of 50 directions pass with at least one model, and 4 pass the stricter rule of the study. 0 of 25 pairs pass both ways | - | From the original screening on one split. It could not be repeated in full, because the raw files are gone. The stricter rule needs the tree and either logistic regression or the large network to pass | certain |
| **N9** | Four one-way transfers work: Bot-IoT to IoT-23, Bot-IoT to TON_IoT, NF-BoT-IoT to NF-ToN-IoT and NF-ToN-IoT to NF-CIC2018. | Splits that pass: trees 18 to 20 of 20, large network 14 to 20 | Trees 19 to 20, large network 18 to 20 | Passing means F1 more than 0.02 above always guessing one class, and ROC-AUC above 0.55. Logistic regression alone fails on two of the four | certain |
| **N10** | Most effects of compression on the gap between networks cannot be told apart from chance. | 57 of 100 comparisons are not established. 41 narrowed and 2 widened | 72 of 100 not established. 27 narrowed and 1 widened | Established means q at or below 0.05 over 20 splits | certain |
| **N11** | A narrower gap is mostly not better generalization. | Of 41 narrowed gaps, 8 come mainly from a loss on the own network. In the other 33 the unseen score rose, but ROC-AUC rose by more than 0.01 in only 11 | 5 and 22 of 27, ROC-AUC rose by more than 0.01 in 9 | "Mainly" means the larger of the two changes. 0.01 is the limit the project already used for a real change in ROC-AUC | certain |
| **N12** | On the NF data, accuracy results depend on how the broken duration field is handled. | 17 of 50 comparisons are established with duration removed | 2 of 50 with duration repaired. Only 1 is established with the same sign in both | Reason enough to report both versions | certain |
| **N13** | The only gaps that widened are small, and they appear in one version of the data only. | Trees from NF-BoT-IoT to NF-ToN-IoT: +0.0084 at 0.4 and +0.0100 at 0.6. The tree pruned at 0.8 from NF-ToN-IoT to NF-CIC2018 narrowed, -0.0260 | +0.0058 and +0.0082, neither established. The other tree widened, +0.0276 | Do not use as a headline | certain |
| **N14** | Accuracy on normal traffic does not warn about evasion. | Pruning the Bot-IoT tree at 0.6 changes F1 on IoT-23 by +0.002, while evasion goes from 18% to 85% | Same, Bot-IoT does not change | On its own network the same tree does lose F1 (0.936 to 0.852) | certain |
| **N15** | The tree result depends on the alarm threshold. | With a threshold calibrated on the own network, only 3 of 20 splits pass 95% at pruning 0.6. At 0.8 it is 17 | Same, Bot-IoT does not change | Report it beside N3 | certain |
| **N16** | Logistic regression is the hardest model to evade, as long as the attacker cannot query it. | 5.0% against 72.7% for trees, hardest on 20 of 20 splits. With 16 queries it rises to 53.1% | 29.0% against 70.6%, 20 of 20. With 16 queries 70.6% | It is also the weakest detector (F1 of 0.53 on Bot-IoT) | certain |
| **N17** | Networks are usually the easiest to evade. | Large network 86.3% [54.1, 99.5] against 72.7% [56.8, 85.6] for trees. A network is easiest on 18 of 20 splits | 72.5% [32.0, 97.6] against 70.6% [56.2, 82.1], 12 of 20 | The ranges overlap, so write "usually" | certain |
| **N18** | A larger change to the traffic does not always help the attacker. | 44.2% [36.9, 50.6] of the evasion curves fall at least once as the budget grows | 34.9% [29.2, 43.8] | This is why the study counts an attack as evaded if any budget works | certain |
| **N19** | An attacker with 16 queries does clearly better. | +13.1 points on average, 8.4 to 18.3 over splits | +16.9 points, 11.6 to 26.7 | Compares the same model on the same data, both attackers at their best budget | certain |
| **N20** | Compression does not systematically hurt the own network more than the unseen one. | 2 own worse, 1 unseen worse, 45 of 48 not established | 5, 0 and 43 of 48 | This is about evasion | certain |
| **N21** | int8 after training has no established accuracy cost on networks once the calibration sample is right. | 0 of 6 established F1 losses on the own network. Evasion on Bot-IoT changes by at most 6 points, none established | 0 of 6. But on the small NF-ToN-IoT network the share of attacks that no allowed change can hide falls from 64% to 25%, established. The evasion rate goes from 34% to 72% and just misses the limit (q = 0.051) | Needs N2. For the small network it is a trade-off in the side check | certain |
| **N22** | QAT costs almost nothing in accuracy. | 0 of 6 established F1 losses on the own network | 2 of 6, both on NF-BoT-IoT and small (0.005 and 0.006) | It is Free by the project's rule on both networks and in both versions. Counting the small side-check losses makes it a trade-off there | certain |
| **N23** | Strong pruning costs accuracy on the own network for some models. | Tree at 0.8 on Bot-IoT 0.936 to 0.664. Small network on NF-ToN-IoT -0.016 at 0.6 and -0.043 at 0.8 | Tree the same. Small network -0.017 and -0.063 | The other losses are in the table | certain |
| **N24** | Pruning before int8 adds nothing. | The file is as small as with int8 alone (28,120 and 600 bytes saved) | Same | Evasion was only scored at 0.8. For 0.2 to 0.6 the verdict stays open | certain |
| **N25** | int8 weights are pointless for logistic regression. | The file grows by 146 bytes | 148 bytes | The whole model is only about 1.5 kB | certain |
| **P1** | On the Raspberry Pi 3 B+ int8 speeds up the large network only. | 32.6 to 27.2 microseconds per flow (0.835 times) on the large network. 21.4 to 21.3 (0.994 times) on the small one | - | Measured with the original models only. A network has the same size and operations on every split, so I expect this to hold | likely |
| **P2** | int8 input and output slows single flows down. | 4.9 times on the large network, 7.1 times on the small one | - | The conversion of the input in Python takes the time, not the model | likely |
| **P3** | Trees are much slower than networks for single flows. | 33.4 times slower than the large int8 network, 42.7 times than the small one | - | Compares scikit-learn with TFLite, so it is about the software as much as the model | likely |
| **P4** | In batches of 1,024 trees beat the large network but not the small one. | 2.5 times faster than the large int8 network. The small int8 network is 3.2 times faster than the tree | - | Measured with the original models only. The tree varies a little in size from split to split | likely |
| **P5** | Memory depends on the library and hardly on the model. | Networks 42.8 to 43.7 MB, trees 96.4 to 96.8 MB, logistic regression 93.9 to 94.1 MB | - | Measured with the original models only. Trees and logistic regression load scikit-learn, networks load the TFLite runtime | likely |
| **P6** | int8 after training makes the large network 2.3 times smaller, QAT 3.0 times. | 49,111 bytes to 21,005 and 16,312. Small network 5,539 to 4,946 and 4,351 | - | File sizes were measured again on all 20 splits and save about the same (N6) | certain |

---

## Appendix D. The original screening gate (RECORDED, one split)

Seven directions that reached Phase 1. The value after ± is the spread over training seeds and not over splits. The four that were frozen: Bot-IoT to IoT-23, Bot-IoT to TON_IoT, NF-BoT-IoT to NF-ToN-IoT, NF-ToN-IoT to NF-CIC2018. **The NF rows were made with the broken `duration`. Use section 8.1 for the paper.**

| Direction | Model | Macro-F1 | Always one class | ROC-AUC | Pass |
|---|---|---|---|---|---|
| Bot-IoT to IoT-23 | Tree | 0.7274±0.0040 | 0.4690 | 0.6656±0.0033 | yes |
| Bot-IoT to IoT-23 | Logistic regression | 0.5117±0.0000 | 0.4690 | 0.5909±0.0000 | yes |
| Bot-IoT to IoT-23 | Network 32, 16 | 0.5365±0.0666 | 0.4690 | 0.6728±0.0578 | yes |
| Bot-IoT to IoT-23 | Network 64, 32 | 0.5360±0.0660 | 0.4690 | 0.6694±0.0524 | yes |
| Bot-IoT to IoT-23 | Network 128, 64, 32 | 0.5366±0.0668 | 0.4690 | 0.6735±0.0058 | yes |
| Bot-IoT to TON_IoT | Tree | 0.6258±0.0221 | 0.4910 | 0.6169±0.0246 | yes |
| Bot-IoT to TON_IoT | Logistic regression | 0.4838±0.0000 | 0.4910 | 0.5358±0.0000 | no |
| Bot-IoT to TON_IoT | Network 32, 16 | 0.5494±0.0158 | 0.4910 | 0.6321±0.0463 | yes |
| Bot-IoT to TON_IoT | Network 64, 32 | 0.5476±0.0175 | 0.4910 | 0.6314±0.0332 | yes |
| Bot-IoT to TON_IoT | Network 128, 64, 32 | 0.5456±0.0192 | 0.4910 | 0.6410±0.0199 | yes |
| NF-BoT-IoT to NF-CIC2018 | Tree | 0.4819±0.0000 | 0.4681 | 0.5743±0.0000 | no |
| NF-BoT-IoT to NF-CIC2018 | Logistic regression | 0.1177±0.0000 | 0.4681 | 0.2889±0.0000 | no |
| NF-BoT-IoT to NF-CIC2018 | Network 32, 16 | 0.4847±0.0131 | 0.4681 | 0.7921±0.0203 | no |
| NF-BoT-IoT to NF-CIC2018 | Network 64, 32 | 0.4788±0.0101 | 0.4681 | 0.7997±0.0146 | no |
| NF-BoT-IoT to NF-CIC2018 | Network 128, 64, 32 | 0.4821±0.0073 | 0.4681 | 0.7989±0.0158 | no |
| NF-BoT-IoT to NF-ToN-IoT | Tree | 0.5920±0.0005 | 0.3903 | 0.6176±0.0006 | yes |
| NF-BoT-IoT to NF-ToN-IoT | Logistic regression | 0.4016±0.0000 | 0.3903 | 0.2176±0.0000 | no |
| NF-BoT-IoT to NF-ToN-IoT | Network 32, 16 | 0.5269±0.0258 | 0.3903 | 0.6018±0.0346 | yes |
| NF-BoT-IoT to NF-ToN-IoT | Network 64, 32 | 0.5022±0.0524 | 0.3903 | 0.6121±0.0435 | yes |
| NF-BoT-IoT to NF-ToN-IoT | Network 128, 64, 32 | 0.4896±0.0576 | 0.3903 | 0.6300±0.0184 | yes |
| NF-BoT-IoT to NF-UNSW | Tree | 0.0932±0.0002 | 0.4898 | 0.2841±0.0008 | no |
| NF-BoT-IoT to NF-UNSW | Logistic regression | 0.3314±0.0000 | 0.4898 | 0.5599±0.0000 | no |
| NF-BoT-IoT to NF-UNSW | Network 32, 16 | 0.2731±0.0099 | 0.4898 | 0.4596±0.0241 | no |
| NF-BoT-IoT to NF-UNSW | Network 64, 32 | 0.2705±0.0143 | 0.4898 | 0.4393±0.0225 | no |
| NF-BoT-IoT to NF-UNSW | Network 128, 64, 32 | 0.2611±0.0056 | 0.4898 | 0.4288±0.0291 | no |
| NF-ToN-IoT to NF-CIC2018 | Tree | 0.5526±0.0001 | 0.4681 | 0.6418±0.0002 | yes |
| NF-ToN-IoT to NF-CIC2018 | Logistic regression | 0.5925±0.0000 | 0.4681 | 0.8405±0.0000 | yes |
| NF-ToN-IoT to NF-CIC2018 | Network 32, 16 | 0.6390±0.0285 | 0.4681 | 0.8617±0.0213 | yes |
| NF-ToN-IoT to NF-CIC2018 | Network 64, 32 | 0.6429±0.0318 | 0.4681 | 0.8690±0.0167 | yes |
| NF-ToN-IoT to NF-CIC2018 | Network 128, 64, 32 | 0.6283±0.0356 | 0.4681 | 0.8219±0.0314 | yes |
| UNSW-NB15 to NF-ToN-IoT | Tree | 0.4856±0.0059 | 0.3903 | 0.6088±0.0004 | yes |
| UNSW-NB15 to NF-ToN-IoT | Logistic regression | 0.3725±0.0000 | 0.3903 | 0.4937±0.0000 | no |
| UNSW-NB15 to NF-ToN-IoT | Network 32, 16 | 0.4631±0.0618 | 0.3903 | 0.4810±0.0724 | no |
| UNSW-NB15 to NF-ToN-IoT | Network 64, 32 | 0.4165±0.0448 | 0.3903 | 0.4381±0.0605 | no |
| UNSW-NB15 to NF-ToN-IoT | Network 128, 64, 32 | 0.4118±0.0705 | 0.3903 | 0.4244±0.0767 | no |
