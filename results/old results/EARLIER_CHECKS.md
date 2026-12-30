# Earlier checks, 28 to 30 December 2026

These are the checks made between the paper and the new results. They are kept as history. **Don't take numbers from them.** The full reports stay in `results\claude` and `results\chatgpt`.

| Date | What was done | What it found | What was wrong or missing |
|---|---|---|---|
| 28 December | First check, NF models retrained without the broken `duration` | `duration` in the NF files is broken. The four tree penalties and "7 of 7" don't hold | Still one split. It said the Bot-IoT pruning result simply holds |
| 29 December | Second check, 20 splits for the Bot-IoT tree and 10 for some networks | One split carries the security story. The 9.3% to 64.9% example is an accident of that split | It said two tree penalties probably survive. Its 82.9% to 91.8% for the 16-query attacker is wrong, 78.0% to 87.3% is right. It missed two code faults |
| 29 December | ChatGPT's independent check | Agrees on the four tree penalties. Found the dropped Bot-IoT network, the missing alarm thresholds and that each pruning level continues from the last | One split. Some of its network numbers differ from mine, probably because it used fewer training seeds |
| 30 December | First corrected run, 20 splits for everything, both code faults fixed | int8 breaks both Bot-IoT networks on 12 of 20 splits | Its int8 results for Bot-IoT contain that fault. "24 of 27 narrowed gaps come from own-network loss" is 5 of 26 once it is fixed. It didn't check the size claim or the pruning chain |
| 31 December | int8 fixed, pruning checked from a fresh start, every claim recorded | This is what the `new results` folder contains | One sentence in its first report (`results\claude\corrected_v2_int8_fixed\RESULTS.md`, section 4) names the wrong measure. It says the 34% to 72% rise in evasion makes int8 a trade-off on the small NF-ToN-IoT network. That rise just misses the limit (q = 0.051). What is established is that attacks no change can hide fall from 64% to 25%. The verdict stays the same, and `new results` has it right |

## Faults found on the way

| Fault | Effect on the old results | Now |
|---|---|---|
| `duration` in the NF files is 0 or between 4,188 and 4,295 seconds | Every NF result | Removed for the main result, repaired as a side check |
| One train/test split | Every result | 20 splits |
| The int8 sample can contain no benign flows | int8 on Bot-IoT looks fine on split 11 and breaks on 12 of 20 splits | At least 5 flows of each class |
| The security tables drop one of Bot-IoT's two unseen networks | "7 of 7" would have been 9 of 9 on that split | Both are kept |
| Trees and logistic regression have no stored alarm threshold | 0.5 was used without saying so | Stored. A missing one stops the run |
| Each pruning level continues from the one before | The 0.8 network had 60 extra training epochs | Checked with fresh starts, both are reported |
