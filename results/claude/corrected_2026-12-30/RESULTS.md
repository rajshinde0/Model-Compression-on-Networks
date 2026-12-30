# Corrected study: 20 splits, both code bugs fixed

30 December 2026. Work done in a separate copy. Your paper, repo and recorded results were not changed.
Tags: **(certain)** measured here, **(likely)** strong inference, **(guessing)** filling a gap.

## Short version

**The accuracy penalties the paper reports do not survive 20 splits, and its main recommendation has a fault. The fault is small to fix.**

1. **The recommended int8 conversion breaks the Bot-IoT networks on 12 of 20 splits.** It then calls every benign flow an attack. The paper's split is one of the 8 where it works, so you could not have seen this. Adding 5 benign flows to the calibration sample repairs it on all 20 splits, and int8 then costs nothing. **(certain)**
2. **None of the four "established" tree penalties holds in both versions of the data.** The +0.0608 network result also disappears (now -0.016). **(certain)**
3. **"Compression hurts the own network more, 7 of 7" does not hold.** It is 2 against 1 in the main result, out of 48 comparisons. **(certain)**
4. **The strongest result holds.** Pruning the Bot-IoT decision tree at 0.6 or 0.8 raises evasion on IoT-23 from 18% to 85% on average, and above 95% on 17 of 20 splits. The size of the jump is smaller than the paper's 0.4% to 100%, because the unpruned tree is usually weaker than it looked. **(certain)**
5. **Results on the NF networks depend on how `duration` is handled.** Of 50 accuracy comparisons there, 17 are established with duration removed, 2 with it repaired, and only 1 agrees in both. I would not build a claim on them. **(certain)** for the counts, **(likely)** for the advice.

## What was run

- 20 train/test splits (0 to 19). The paper used one, split 11, which is among them. All models, methods and levels.
- **Main result:** `duration` removed from the NF data. **Side check:** `duration` repaired. Bot-IoT, IoT-23 and TON_IoT have good values, so models trained on Bot-IoT are the same in both.
- "Established" means the change passes a paired test over 20 splits after correcting for the number of comparisons. The rules were written in `PLAN.md` before any result was seen.
- Ranges in brackets are the lowest and highest split.

## Paper claims against 20 splits

| Claim in the paper | Paper | Main result (duration removed) | Side check (duration repaired) | My advice |
|---|---|---|---|---|
| Most compression effects on accuracy are undetectable | 70 of 116 | 56 of 100 not established | 71 of 100 not established | Keep, new numbers |
| Tree penalty, NF-BoT-IoT to NF-ToN-IoT, pruned 0.4 | +0.0194 | **+0.0084** [-0.008, +0.017], established | +0.0058 [-0.058, +0.033], no | Drop as a headline |
| Same, pruned 0.6 | +0.0275 | **+0.0100** [-0.003, +0.023], established | +0.0082 [-0.062, +0.035], no | Drop as a headline |
| Same, pruned 0.8 | +0.0228 | -0.0878 [-0.203, +0.007], no | -0.0027 [-0.071, +0.028], no | Drop |
| Tree penalty, NF-ToN-IoT to NF-CIC2018, pruned 0.8 | +0.0111 | **-0.0260** [-0.057, +0.006], established the other way | **+0.0276** [-0.022, +0.058], established | Drop, sign depends on `duration` |
| MLP(128,64,32), prune 0.2 then int8 | +0.0608 | -0.0158 [-0.123, +0.016], no | -0.0157 [-0.191, +0.123], no | Drop |
| int8 (PTQ) on networks is "FREE" | FREE | Own-network F1 on Bot-IoT 0.756 to 0.588, broken on 12 of 20 splits | Same | Change the recipe, then keep |
| Tree pruning destroys robustness, Bot-IoT to IoT-23 | 0.4% to 100% | **18% to 85%** at 0.6 and 0.8, above 95% on 17 of 20 | Same | Keep, new numbers |
| Example at pruning 0.4: own 9.3% to 64.9%, unseen stays 0.4% | as stated | Own 77% to 85%, unseen 18% to 27%, neither established | Same | Drop the example |
| Own network hurt more | 7 of 7 | 2 own, 1 unseen, of 48 | 5 own, 0 unseen, of 48 | Drop as a general claim |
| Uncompressed evadability: logistic regression | 28.4% | 5.0% [4.9, 5.1] | 29.0% [28.9, 29.2] | Keep "hardest", 20 of 20 splits both ways |
| Uncompressed evadability: decision tree | 47.8% | 72.7% [56.8, 85.6] | 70.6% [56.2, 82.1] | Replace the number |
| Uncompressed evadability: MLP(128,64,32) | 69.5% | 86.3% [54.1, 99.5] | 72.5% [32.0, 97.6] | Replace the number |
| Networks are the easiest family to evade | yes | A network is easiest on 18 of 20 splits | On 12 of 20 splits, the tree on 8 | Soften to "usually" |
| Evasion can fall when the budget grows | 39.9% of curves | 44.0% [37.5, 51.7] | 34.7% [29.5, 42.0] | Keep, new numbers |
| Network pruning saves 0 bytes | 0 bytes | 0 bytes in every file | Same | Keep |

## 1. The int8 fault

The conversion looks at 200 sample flows to decide which number range int8 must cover. Bot-IoT's test part has 10 benign flows in 15,000, so the sample had none on 16 of 20 splits. On 12 of those 16, the range left out benign traffic.

| Bot-IoT, average of 20 splits | Uncompressed | int8, paper's recipe | int8, 5 benign flows added |
|---|---|---|---|
| MLP(128,64,32): F1 on own network | 0.756 | 0.588 | 0.759 |
| MLP(32,16): F1 on own network | 0.753 | 0.586 | 0.742 |
| MLP(128,64,32): F1 on IoT-23 | 0.547 | 0.576 | 0.725 |
| MLP(32,16): F1 on IoT-23 | 0.537 | 0.577 | 0.738 |
| MLP(128,64,32): evadable, own network | 90.5% | 22.6% | 87.1% |
| MLP(32,16): evadable, own network | 95.7% | 22.8% | 87.5% |
| Splits where it calls everything an attack | 0 | 12 | 0 |

![int8 failure](figures/New_int8_failure_on_Bot-IoT.png)

- **I confirmed the cause directly on the same trained networks.** Adding 5 benign flows repairs all 12 failed splits. On the 4 splits where the sample did contain a benign flow, taking it out breaks the network too. **(certain)**
- **The drop in evasion is not better security.** A model that calls everything an attack cannot be evaded, and it is useless. **(certain)**
- **The paper's verdict rule cannot see this.** It checks whether the gap widened and whether evasion got easier. Here the gap shrinks because the own-network score falls. I suggest adding own-network accuracy to the rule.
- Pruning followed by int8 uses the same recipe and fails on 11 or 12 splits. I did not rerun that one with the fix, but it should respond the same way. **(likely)**
- Quantization during training (QAT) does not use this sample and never broke. It also saves slightly more space (32,840 bytes against 28,120 on the larger network).
- The 5 benign flows came from the training rows, not the test rows. This check was added after I saw the failure, so it is not in `PLAN.md`.

## 2. Accuracy gap

- **Main result:** 44 of 100 comparisons are established. 42 narrowed the gap and 2 widened it (the two at about +0.01 above).
- **Side check:** 29 of 100. 28 narrowed and 1 widened.
- **A narrower gap is usually not good news.** Of the 27 established narrowings on Bot-IoT, 24 happen mainly because the own-network score falls, not because the unseen network improves.
- Plain network pruning rarely hurts. Of 24 own-network comparisons, 3 are established drops (4 in the side check), all on the small network.

![Figure 2](figures/Fig2_gap_vs_level_20_splits_duration_removed.png)

## 3. Evasion

| Decision tree trained on Bot-IoT | Unpruned | Pruned 0.4 | Pruned 0.6 | Pruned 0.8 |
|---|---|---|---|---|
| Evadable on own network | 77% [9, 92] | 85% [61, 100] | 99% [87, 100] | 99% [87, 100] |
| Evadable on IoT-23 | 18% [0, 59] | 27% [0, 100] | 85% [0, 100] | 85% [0, 100] |
| Evadable on TON_IoT | 34% [7, 68] | 42% [18, 100] | 89% [19, 100] | 88% [15, 100] |
| IoT-23, calibrated threshold | 18% [0, 59] | 15% [0, 59] | 15% [0, 100] | 85% [0, 100] |

- **At 0.6 the damage depends on the threshold.** With a calibrated threshold, only 3 of 20 splits pass 95%. At 0.8 it is 17 of 20 either way. This was hidden because trees never had a calibrated threshold.
- **On the NF networks the direction flips with `duration`.** For example, the NF-ToN-IoT tree pruned at 0.8 goes from 82% to 58% evadable on its own network with duration removed, and from 74% to 100% with it repaired.
- **An attacker with 16 queries gains 12.5 points on average** (8.0 to 17.6 over splits), or 16.3 points in the side check. The project notes say 39.1, which compares a maximum with an average.
- **Logistic regression loses most of its protection against that attacker:** 5% to 53% on average, and 0.1% to 97.5% on its own Bot-IoT network. "Hardest to evade" is only fair without queries.

![Figure 3](figures/Fig3_evasion_vs_budget_20_splits_duration_removed.png)

## 4. Verdict table

The project's own rule, fed with the 20-split results. A red ring in the figure marks an established own-network accuracy drop, which the rule ignores.

| Model and method | Paper | Main result | Side check | Own-network accuracy |
|---|---|---|---|---|
| Tree, pruned 0.2 | Unresolved | Unresolved | Unresolved | no drop |
| Tree, pruned 0.4 | Trade-off | Trade-off | Free | no drop |
| Tree, pruned 0.6 | Trade-off | Trade-off | Trade-off | falls on Bot-IoT by 0.08 |
| Tree, pruned 0.8 | Trade-off | Trade-off | Trade-off | falls on Bot-IoT by 0.27 |
| Large network, int8 (PTQ) | Free | Free | Free | **falls on Bot-IoT by 0.17, so not free as written** |
| Small network, int8 (PTQ) | Free | Free | Trade-off | **falls on Bot-IoT by 0.17** |
| Large network, QAT int8 | Free | **Free** | **Free** | no established drop (average -0.015 on Bot-IoT; 0.006 in the side check) |
| Small network, QAT int8 | Trade-off | **Free** | **Free** | no established drop (side check: 0.005) |
| Large network, prune 0.8 then int8 | Free | Free | Trade-off | **falls on Bot-IoT by 0.17** |
| Small network, prune 0.8 then int8 | Free | Free | Trade-off | **falls on Bot-IoT by 0.17** |
| Networks, prune 0.2 to 0.6 then int8 | Unresolved | Unresolved | Unresolved | falls on Bot-IoT by 0.16 to 0.18 |
| Networks, pruned only | Not worth it | Not worth it | Not worth it (0.8: Bad trade) | small network only, up to 0.06 |
| int8 input and output | Trade-off | Trade-off | Trade-off | not measured |
| Logistic regression, int8 | Not worth it | Not worth it | Not worth it | no drop |

![Figure 4](figures/Fig4_tradeoff_20_splits_duration_removed.png)

QAT int8 is the only method that is "Free" on both networks, in both versions of the data, and without a meaningful own-network drop. **(certain)** on these datasets.

## 5. What I would change in the paper

I have not touched it. In order of importance:

1. **Lead with three results that hold:** int8 is safe only if the calibration sample contains benign traffic, tree pruning makes evasion much easier, and larger attack budgets can backfire.
2. **Recommendation:** use QAT int8, or PTQ with benign flows in the calibration sample.
3. **Drop** the four established tree penalties, the +0.0608 result and "7 of 7".
4. **State the `duration` fault** and that NF results change with how it is handled.
5. **Fix three sentences that do not match your own recorded data:**
   - The +0.0608 result is labelled Bot-IoT to IoT-23. The data says NF-BoT-IoT to NF-ToN-IoT.
   - "Pruning degrades clean accuracy in 32 cells". The 32 cells cover all methods. 17 of them are plain pruning.
   - "Understates an attacker by 1.53x overall and 14x at the largest budget". Both numbers come from one tree setting. Over all your recorded results they are 1.02x and 1.09x (1.03x and 1.11x here).

## 6. Corrected number from my last report

In my 29 December report, the row "NF only, duration removed" for the 16-query attacker is wrong. The attacker could still move `duration`, and the networks reacted. The correct values are **78.0% to 87.3%, a gain of 9.3 points**, not 82.9% to 91.8%. Fixed here and covered by a test.

## 7. Checks

- 300 of 300 jobs finished without an error.
- All 1,320 evasion values and 1,320 F1 values that overlap with my separate 29 December runs are identical.
- On split 11 with your original data, all 51 Bot-IoT tree and logistic regression accuracy records match your recorded ones, and so do 462 evasion records (largest difference 0.000005).
- Networks do not reproduce exactly from the same seed on a different computer, so I compare conclusions there, not single values.
- The headline numbers were recomputed from the raw files with a second script. They agree.
- Gap tables now keep both Bot-IoT targets, and a missing threshold stops the run.

## 8. Limits

- **The Raspberry Pi was not used.** Speed and memory are your recorded measurements. File sizes were measured again.
- The first screening of the raw datasets was not repeated, because the raw files are gone.
- **Bot-IoT's own-network F1 rests on 10 benign flows per split.** One flow more or less moves it by several points. A new Bot-IoT sample with more benign flows would be the most useful next step. **(likely)**
- The unseen test sets are the same on all splits, and the splits share training rows. The test corrects for the second point.
- Trees use 3 model seeds per split, averaged. Networks use 1 per split.
- The two halves of the accuracy gap were tested separately after I saw the results. The main tables follow `PLAN.md`.

## Files

- `tables/`: every average, range and test. `removed_` is the main result, `repaired_` the side check.
- `figures/`: Figures 2, 3 and 4 for both versions, and the new int8 figure.
- `code/`: the changes to your scripts as `corrections.patch`, plus the scripts for this run. Those use folder paths from my workspace, so they need editing before they run elsewhere.
- `raw/`: the raw results of all 300 jobs.
- `PLAN.md`: the rules, written first.
