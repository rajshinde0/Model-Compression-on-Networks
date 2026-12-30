# Were the MLPs, the summary numbers and the plots redone with duration fixed?

29 December 2026. The paper, its figures and the repository are unchanged.

| Item | Rerun with duration fixed? | Result |
|---|---|---|
| MLP(128,64,32) and MLP(32,16), clean traffic | Yes, 10 seeds each, both fixes | The +0.0608 candidate disappears |
| MLP(128,64,32) and MLP(32,16), evasion sweep | Yes, 10 seeds each, both fixes | Baselines change, see section 2 |
| 28.4%, 47.8%, 69.5% and 39.9% | Yes | See section 2 |
| Figures | Not until today | Fig. 2, Fig. 3 and Fig. 4 all change |

The two fixes:

- **Removed**: duration is set to 0 everywhere, so no model can use it. Use this as the main result.
- **Repaired**: the value is recovered by assuming a 32-bit overflow (4294.967296 minus the value). This is a guess about the cause, so use it as a sensitivity check.

Only the NF-* networks have the fault. All Bot-IoT, IoT-23 and TON_IoT results stay as published.

## 1. Clean traffic

### The +0.0608 candidate

**The paper gives this result the wrong network pair.** The text and Table III say Bot-IoT to IoT-23. The recorded data says NF-BoT-IoT to NF-ToN-IoT. The same model and setting on Bot-IoT to IoT-23 is -0.2122, which is a narrowing. The wrong label hides that this result depends on the faulty feature.

MLP(128,64,32), pruned then int8 at 0.2, NF-BoT-IoT to NF-ToN-IoT:

| | Change in gap | Primary floor | Conservative floor | BH q |
|---|---|---|---|---|
| Published | +0.0608 | 0.0576 | 0.1054 | 0.186 |
| Duration removed | -0.0111 | 0.0098 | 0.0179 | 1.0 |
| Duration repaired | +0.0014 | 0.0125 | 0.0229 | 1.0 |

### Table II counts (116 cells)

| | Published | Removed | Repaired |
|---|---|---|---|
| Null | 70 | 60 | 73 |
| Detectable | 46 | 56 | 43 |
| Narrowed | 41 | 54 | 39 |
| Widened | 5 | 2 | 4 |
| Established (conservative floor) | 27 | 30 | 26 |
| Established and widened | 4 | 1 | 2 |

### Table III cells

Each entry is the change in gap, the BH q value, and whether it passes the conservative floor.

| Cell | Published | Removed | Repaired |
|---|---|---|---|
| NF-BoT-IoT to NF-ToN-IoT, tree 0.4 | +0.0194, 0.00154, yes | +0.0090, 0.117, yes | -0.0008, 1.0, no |
| NF-BoT-IoT to NF-ToN-IoT, tree 0.6 | +0.0275, 0.00285, yes | +0.0049, 0.195, no | +0.0081, 0.176, no |
| NF-BoT-IoT to NF-ToN-IoT, tree 0.8 | +0.0228, 0.00374, yes | -0.0052, 1.0, no | -0.0019, 1.0, no |
| NF-ToN-IoT to NF-CIC2018, tree 0.8 | +0.0111, 0.00285, yes | -0.0195, 1.0, no | +0.0124, 0.0059, yes |
| NF-ToN-IoT to NF-CIC2018, MLP(32,16) PTQ int8 | not a candidate | -0.0015, not a candidate | +0.0562, 0.0008, yes |

"No" means it does not pass as a widening. With duration removed, no widened cell passes the paper's own correction for multiple tests (q at or below 0.05). With duration repaired, two do: the tree at 0.8 and MLP(32,16) with PTQ int8.

These counts come from the paper's single train/test split. RERUN_RESULTS.md, section 4, repeats the tree cells over 20 splits and is the stronger evidence: a small widening of about 1 F1 point at 0.4 and 0.6 on NF-BoT-IoT to NF-ToN-IoT is likely real. For the neural networks it found no clear widening over 5 splits, so treat the +0.0562 as a one-split result.

## 2. Evasion

Baseline evadability before compression, using the paper's definition (best attack over the budget grid, averaged over the 7 test pools):

| | Published | Removed | Repaired |
|---|---|---|---|
| Logistic regression | 28.4% | 4.9% | 29.0% |
| Decision tree | 47.8% | 56.8% | 56.2% |
| MLP(128,64,32) | 69.5% | 90.0% | 74.5% |
| MLP(32,16) | 65.8% | 78.9% | 60.6% |
| Curves that fall at least once (of 1,298) | 39.9% | 40.0% | 30.1% |

All of these use one train/test split. Over 20 splits on the original data the decision tree averages 65.4%, not 47.8%, so "the MLP is the easiest to evade" is not safe under either fix. See RERUN_RESULTS.md, section 2.

## 3. Figures

| Paper figure | Original file name | What changes |
|---|---|---|
| Fig. 2 | F1_gap_vs_level.png | Both NF panels. The two Bot-IoT panels are identical. |
| Fig. 3 | F2_evasion_vs_budget.png | The NF curves, the percentage in the title, and the named examples. |
| Fig. 4 | F3_tradeoff_scatter.png | Verdict colours, see below. Positions are the same because size and speed were not remeasured. |

Verdicts that change in Fig. 4 (the other 23 of 27 stay the same):

| Model and setting | Published | Removed | Repaired |
|---|---|---|---|
| MLP(128,64,32) PTQ int8 | FREE | TRADE-OFF (robustness) | FREE |
| MLP(32,16) PTQ int8 | FREE | FREE | TRADE-OFF (accuracy) |
| MLP(32,16) pruned then int8, 0.8 | FREE | FREE | TRADE-OFF (robustness) |
| MLP(32,16) QAT int8 | TRADE-OFF | FREE | FREE |

The first one is tiny: evadability rises by 0.0014 from 99.6%, just above its 0.0011 floor. Even so, "PTQ int8 on MLPs is FREE" no longer holds for both networks under either fix. Several small-model points overlap near zero in Fig. 4, so read their verdicts from this table.

### Differences from the original drawing

- The data rules and model colours are those of make_figures.py.
- **Fig. 3, right panel, uses a different selection.** The original takes the six largest falls, which includes repeats of the same model. The new one takes the six largest from different models at threshold 0.5.
- The text is larger, each model has its own marker, and the internal "F1/F2/F3" titles are gone because they clash with the paper's numbering.
- To use them in the LaTeX file, change the file name in \includegraphics, and change 39.9% in the text and caption.
- make_figures.py itself stops on the repaired data. It asserts that no point technique widens the gap, and MLP(32,16) PTQ int8 now does. That affects a figure that is not in the paper.

## 4. How this was checked

- The three complete result sets have the same number of records as the published one (1,687 accuracy, 19,234 evasion, 5,192 margin).
- Bot-IoT, IoT-23 and TON_IoT records are the published ones. NF-* records are from the rerun.
- The project's own analysis scripts, run on the original data, give all 27 published verdicts, all four published percentages and 39.9%.
- The q values recomputed on the original data match the paper.
- plotted_values_*.json holds every plotted number for Fig. 2 and the named curves of Fig. 3.
