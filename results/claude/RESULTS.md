# Claude results: recheck of the EDI study without the broken duration values

Run on 28 Dec 2026 in a cloud copy of the public GitHub repo (commit c5fcb84, frozen data v2.1).
Your paper, recorded results and repo were not changed.

**Working on the ChatGPT double check? Do not open this folder until your own numbers are written down.**

## Short version

| Finding | Status |
|---|---|
| `duration` in the NF-* data is broken | Found. Every value in the two NF source pools is 0 or about 4,294 s |
| The study uses 4 valid transfer directions | Holds |
| The compression penalty is narrow, not broad | Holds. No widening on NF data, tree or neural network, is established under both repairs |
| 4 decision tree cases where pruning widened the gap | Fails. None is established under both repairs |
| Pruning takes Bot-IoT trees from 0.4% to 100% evadable | Holds. It uses no NF data |
| Logistic regression is hardest to evade, MLP (128,64,32) easiest | Order holds, numbers change |
| Evasion does not always rise with the attack budget | Holds |
| "7 of 7" cells show compression hurt the model's own network more | Fails as written |

Not rechecked: the Raspberry Pi measurements, the 16-query "stronger attacker" figures (+0.391 mean, +0.743 maximum),
and the Bot-IoT directions, which contain no NF data.

## 1. The fault

The ceiling is 4294.967 s, which is 2^32 microseconds. It looks like a 32-bit timer wrapping round. That cause is
inferred, not confirmed by the dataset authors.

| Source pool | Rows near 4,294 s | Benign | Attack |
|---|---|---|---|
| NF-BoT-IoT | 89.1% | 96.2% | 86.6% |
| NF-ToN-IoT | 63.3% | 56.0% | 65.2% |
| NF-CIC2018 | 46.2% | 28.9% | 94.6% |
| NF-UNSW | 34.0% | 39.5% | 23.4% |
| Bot-IoT, TON_IoT, IoT-23, UNSW-NB15 | 0% | 0% | 0% |

Without duration, 63% of NF-BoT-IoT source rows and 36% of NF-ToN-IoT source rows are exact duplicates.

## 2. Method

Two repairs, each followed by retraining and recompressing the NF models:
- **Removed:** duration set to 0 in the NF directions, then source pools deduplicated again. I trust this one more.
- **Repaired:** values above 4,000 s replaced by 4294.967296 minus the value, then source pools deduplicated again. This rests on a guess.

`*` means the effect clears the project's conservative noise floor.

**Control on the original data**
- All 84 decision tree and logistic regression accuracy records matched exactly.
- Retrained fp32 and PTQ networks were within 0.01 macro-F1. QAT differed by up to 0.11 per seed.
- 2,111 of 2,112 evasion rates matched exactly. The other differed by 0.00004.
- Margin results were within 0.04, because the random subsamples differ.

## 3. Accuracy

**Gate 2.** The same 4 directions pass under both repairs.

**The four "established as widened" cases** (positive = pruning widened the gap)

| Decision tree case | Published | Removed | Repaired |
|---|---|---|---|
| NF-BoT-IoT to NF-ToN-IoT, ccp 0.4 | +0.0194* | +0.0090* | -0.0008 |
| NF-BoT-IoT to NF-ToN-IoT, ccp 0.6 | +0.0275* | +0.0049 | +0.0081 |
| NF-BoT-IoT to NF-ToN-IoT, ccp 0.8 | +0.0228* | -0.0052 | -0.0019 |
| NF-ToN-IoT to NF-CIC2018, ccp 0.8 | +0.0111* | -0.0195* | +0.0124* |

**Cases that hold every time.** Here pruning narrowed the gap, on NF-ToN-IoT to NF-CIC2018.

| Case | Published | Removed | Repaired |
|---|---|---|---|
| ccp 0.4 | -0.0162* | -0.0071* | -0.0111* |
| ccp 0.6 | -0.0201* | -0.0107* | -0.0171* |

**Neural networks.** No established widening is published on the NF directions, and none appears with duration removed. One appears
with it repaired: MLP (32,16) PTQ int8 on NF-ToN-IoT to NF-CIC2018, +0.0562. It is -0.0015 with duration removed.

## 4. Security

| Measure | Published | Removed | Repaired |
|---|---|---|---|
| Evadable before compression: logistic regression | 28.4% | 4.9% | 29.0% |
| Evadable before compression: decision tree | 47.8% | 56.8% | 56.2% |
| Evadable before compression: MLP (128,64,32) | 69.5% | 90.0% | 74.5% |
| Curves where evasion does not steadily rise | 39.9% | 40.0% | 30.1% |
| Established gap cells where the own network was hurt more | 7 of 7 | 4 of 6 | 6 of 7 |

These rows combine the recorded Bot-IoT results with the rerun NF results.

**Evasion gap on NF data** (negative = own network hurt more)

| Tree case | Published | Removed | Repaired |
|---|---|---|---|
| NF-BoT-IoT to NF-ToN-IoT, ccp 0.8 | -0.4843* | -0.0094* | -0.0056* |
| NF-ToN-IoT to NF-CIC2018, ccp 0.8 | -0.1776* | +0.2256* | -0.1490* |
| NF-ToN-IoT to NF-CIC2018, ccp 0.4 | -0.0159* | -0.0001* | -0.0138* |

The only large effect left under both repairs is Bot-IoT to IoT-23 at ccp 0.4.

There is also a wording problem that the fault did not cause. In the published NF-BoT-IoT ccp 0.8 cells, pruning made the tree
harder to evade on both networks. Those cells cannot show that compression damaged its own network more.

## 5. Where I could be wrong

- Both repairs are choices. Removing duration also removes any real signal it carried, and the other repair is a guess.
- Trees use 3 seeds that barely change the model, so their noise floor is near 0 and tiny effects can count as "established".
- I used the project's own scripts, so a bug in them would also be in my numbers.
- The attack budget grid was originally set partly from the faulty NF data. I kept it so the results stay comparable.
- With duration removed, the attacker controls 2 features instead of 3, so those evasion rates measure a different attack.

## Files
- `accuracy_cells.csv`: all 58 NF accuracy cells
- `security_cells.csv`: all NF security cells
- `scripts/`: the scripts I ran. Their paths point at my cloud machine, so they need editing before they run elsewhere.
