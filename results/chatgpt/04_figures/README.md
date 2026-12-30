# Duration rerun check and refreshed figures

**Both MLPs were already tested on clean traffic and in the evasion sweep under both treatments.** No new fitting or evasion run was needed. I checked the frozen [cell table](../02_all_cells.csv) and recovered the individual curves from the saved local checkpoints. The earlier CSV contains budget means, which cannot tell us how many individual curves declined.

## Coverage

The local reruns used neural seeds 0–2 on the two NF transfers. Seeds 3–9 were **not run** for these sweeps to limit heat and elapsed time. The separate ten-seed Gate 2 check concerns a different transfer. The two unchanged Bot-IoT transfers retain their original measurements. REPAIRED applies the requested subtraction above 4000 seconds. It is a proposed correction, not verified elapsed time. REMOVED sets duration to zero and freezes it throughout the robustness test. Both versions deduplicate the specified sources only.

For each combination of NF source, MLP size and treatment, [coverage.csv](coverage.csv) checks 11 clean arms including the reference, 45 complete joint-direction curves in the paper subset and 54 supplementary curves. Each curve contains all six grid settings. The clean and security checks include the 20% pruning plus int8 candidate. Its security curves are supplementary and excluded from the paper’s headline denominator.

## Clean candidate

MLP (128, 64, 32) on NF-BoT-IoT → NF-ToN-IoT, 20% pruning followed by int8. The change in gap is the change in same-network macro-F1 minus the change on the external target. These values use the project’s four-decimal seed inputs.

| Measure | Original | REMOVED | REPAIRED |
|---|---:|---:|---:|
| Change in gap | +0.060830 | −0.010000 | +0.011233 |
| Primary floor | 0.057598 | 0.013240 | 0.028391 |
| Conservative floor | 0.105405 | 0.083148 | 0.178297 |
| Clears conservative floor | No | No | No |

Only the original result clears the primary floor. The claim that this is a +0.0608 candidate does not carry over to either intervention.

## Evasion

| Measure | Original | REMOVED | REPAIRED |
|---|---:|---:|---:|
| Logistic regression | 28.4% | 4.9% | 29.0% |
| Decision tree | 47.8% | 56.8% | 56.2% |
| MLP (128, 64, 32) | 69.5% | 83.5% | 67.5% |
| MLP (32, 16) | 65.8% | 76.3% | 65.2% |
| Curves with a decrease | 518/1,298 (39.9%) | 247/878 (28.1%) | 203/878 (23.1%) |
| Same comparison restricted to seeds 0–2 | 227/528 (43.0%) | 230/528 (43.6%) | 186/528 (35.2%) |

The first four rows are precompression per-flow union rates among attacks detected at 0.5. They give equal weight to the seven pool means, including weak clean detectors. The curve measure counts a decrease greater than 1e−12 at any adjacent pair of settings on the combined axis, including both recorded thresholds. The full rerun denominator weights Bot-IoT more heavily than the original did. Use the last row to compare equal seed counts. Recalibration also changed for trees and LR. See the [comparison](../03_comparison.md) for the separate review’s differing neural and curve percentages. These figures reproduce the local evidence.

## Plots

The current paper source and Word captions place the 39.9% statistic in **Fig. 2**. Fig. 3 is the hardware scatter. Both formats below use the submission filenames within separate version directories.

| Figure | REPAIRED | REMOVED |
|---|---|---|
| 1 · Clean gap by compression level | [PNG](REPAIRED/F1_gap_vs_level.png) · [PDF](REPAIRED/F1_gap_vs_level.pdf) | [PNG](REMOVED/F1_gap_vs_level.png) · [PDF](REMOVED/F1_gap_vs_level.pdf) |
| 2 · Evasion versus budget | [PNG](REPAIRED/F2_evasion_vs_budget.png) · [PDF](REPAIRED/F2_evasion_vs_budget.pdf) | [PNG](REMOVED/F2_evasion_vs_budget.png) · [PDF](REMOVED/F2_evasion_vs_budget.pdf) |
| 3 · Storage and latency | [PNG](REPAIRED/F3_tradeoff_scatter.png) · [PDF](REPAIRED/F3_tradeoff_scatter.pdf) | [PNG](REMOVED/F3_tradeoff_scatter.png) · [PDF](REMOVED/F3_tradeoff_scatter.pdf) |

Fig. 1 plots the absolute macro-F1 gap. Rings test its change from the FP32 anchor in either direction. Fig. 2 shows all complete curves plus the six largest single-step drops, including repeated seeds. Fig. 3 reuses the original Pi measurements for both coordinates. A new Pi benchmark was **not run** because the duration reruns did not measure hardware. I checked the rule against all 27 recorded verdicts before recomputing the colors under the original security coverage.

The small MLP’s QAT point changes from “trade-off” to “free” in both treatments. The original NF-BoT-IoT home and external unreachability declines cleared their floors. Neither clears the new floors. For example, the REPAIRED home change is −0.160482 against a floor of 2.092817. The three-seed screen has little power here. “Free” cannot establish safety. Other verdicts are unchanged.

## Reproduction

[Summary](summary.csv) · [Clean cells](clean.csv) · [Per-seed curves](curves.csv) · [Trade-off data](tradeoff.csv)

Copy this directory outside EDI. Run the copied [plot.py](plot.py) with the original Python environment, the -B option and an external output directory as its argument. It reads only the adjacent CSVs and renders both versions. [extract.py](extract.py) is only needed to rebuild the CSVs. Run an external copy of it from EDI, one directory below the original external checkpoint root containing ORIGINAL, REMOVED, REPAIRED and freeze.txt. It verifies the frozen hashes and uses saved results only. No submission or existing audit file was edited.
