# Claude and ChatGPT compared

Written on 29 Dec 2026, after both reviews were finished. ChatGPT compared itself with my first run only, so this adds my
second run. I changed nothing in the ChatGPT folder.

**In short:** we agree on almost everything that can be compared. ChatGPT found two mistakes that I had missed, and I checked both.
They change some counts but not the verdict. My second run answers two questions ChatGPT left open: other train/test splits,
and the 16-query attacker.

## 1. Where we agree

| Finding | Claude | ChatGPT |
|---|---|---|
| NF `duration` values are unusable | Yes | Yes |
| Trees and logistic regression reproduce exactly | Yes | Yes |
| The same 4 directions are valid | Yes | Yes, after running 10 seeds |
| "7 of 7" becomes 4 of 6 (removed) and 6 of 7 (repaired) | Yes | Yes |
| None of the 4 widened cases is established under both repairs, on your split | Yes | Yes |
| Pruning at 0.4 and 0.6 narrows the gap on NF-ToN-IoT to NF-CIC2018 | Yes | Yes |
| Logistic regression is the hardest to evade | Yes | Yes, as an average |
| The +0.391 for the 16-query attacker compares a maximum with an average | Yes | Yes |

## 2. What ChatGPT found and I missed

**A comparison is dropped (certain).** The security tables store one unseen network per training set. Bot-IoT has two, IoT-23 and TON_IoT,
so one overwrites the other. With nothing dropped:

| Own network hurt more | Published | Duration removed | Duration repaired |
|---|---|---|---|
| As the project counts it | 7 of 7 | 4 of 6 | 6 of 7 |
| With both networks kept | 9 of 9 | 6 of 8 | 8 of 9 |

This does not rescue the claim, because all of these counts use your one split. My 20-split tests kept both networks, so they are not affected.

**A threshold is missing (certain).** Trees and logistic regression have no stored calibrated threshold, so the security code silently uses 0.5.
Every "calibrated" row for those models is a copy of the 0.5 row. Both of my runs had this too. My headline numbers use 0.5, so they stand.
With the correct thresholds, the share of curves that drop goes from 39.9% to 40.4%.

**This led to a new result.** I repeated the Bot-IoT tree test over 20 splits with the correct thresholds:

| Share of 20 splits where the tree is over 95% evadable on IoT-23 | Threshold 0.5 | Calibrated threshold |
|---|---|---|
| Not pruned | 0 | 0 |
| Pruned at 0.6 | 17 | 3 |
| Pruned at 0.8 | 17 | 17 |

So the damage at 0.6 depends on the alarm threshold. The damage at 0.8 does not. A lower threshold also costs more false alarms on IoT-23
(90% of normal traffic instead of 68% at 0.6), and it was calibrated on only 10 benign rows.

**Two more points I confirmed in your code:**
- 16 of the 116 accuracy cells compare an uncompressed model with itself. The fair count is 4 of 100.
- The network pruning levels are not independent. Each level continues training the model from the level before, so 80% has also had the most training.

## 3. Where our numbers differ

| Item | Claude | ChatGPT | Why |
|---|---|---|---|
| Large MLP evadable, removed / repaired | 90.0% / 74.5% | 83.5% / 67.5% | ChatGPT used 3 seeds for the NF networks and I used 10. With 3 seeds I get 87.2% / 75.1%, so part of it is the machine |
| Curves with a drop, removed / repaired | 40.0% / 30.1% | 28.1% / 23.1% | Seed count. Counted ChatGPT's way, I get 27.9% / 21.6% |
| Small MLP, int8, NF-ToN-IoT to NF-CIC2018, repaired | +0.056, established | +0.042, not established | Seed count. All 10 of my seeds widen, but it disappears with duration removed and with other splits |

## 4. Where I disagree with ChatGPT

**Keeping "0.4% to 100%" as written (certain).** ChatGPT says to keep it, and also notes that it only had your split. On 19 other splits,
the unpruned tree is already about 89% evadable in 5, and pruning at 0.6 never breaks it in 3. I would keep the claim, but say "in most splits",
give the range and name the threshold.

**"None survives" (likely).** On your split that is right. Over 20 splits, pruning at 0.4 and 0.6 on NF-BoT-IoT to NF-ToN-IoT still widens the gap by
about 1 F1 point under both repairs. ChatGPT's two versions of the 0.6 case are also positive (+0.005 and +0.008), but below its noise limit.

## 5. What to do first

1. Fix the two code mistakes: keep both unseen networks, and store the tree and logistic regression thresholds.
2. Remove or repair `duration` in the NF data.
3. Rerun the study on about 20 splits and report averages with ranges.
4. Then rewrite the claims. Section 7 of `RERUN_RESULTS.md` and the last table in ChatGPT's `03_comparison.md` mostly agree on the wording.

I read ChatGPT's three reports and checked the points above. I did not rerun its scripts or check every other point in its audit.
