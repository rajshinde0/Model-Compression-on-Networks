# Plan for the corrected rerun

Written on 30 December 2026, before any 20-split result was looked at.

## What is run

- 20 train/test splits (split seeds 0 to 19). The paper used one, seed 11, which is one of these 20.
- Every model, compression method and level from the paper: decision tree, logistic regression, MLP(128,64,32), MLP(32,16).
- Per split: 3 model seeds for trees, averaged. 1 for logistic regression, which has no randomness. 1 for each network, equal to the split number.
- The paper's 4 directions, its evasion budgets, its 16-query attacker and its margin search, unchanged.
- **Main result:** duration removed from the NF-* data. **Side check:** duration repaired. Bot-IoT, IoT-23 and TON_IoT have good duration values, so models trained on Bot-IoT keep it and are run once.

## Corrections to the code

1. Gap tables keep one row per unseen network. Before, Bot-IoT's second unseen network overwrote the first.
2. Trees and logistic regression get a stored calibrated threshold. A missing one now stops the run instead of becoming 0.5.
3. Where duration is removed, it is also held at 0 when a flow is scored, so an attack on duration cannot reach the model.

## How a result is judged

- One value per split: compressed model minus its own uncompressed version, on the same split.
- Reported: average, lowest, highest, and how many of 20 splits have the same sign.
- Test: paired t-test over the 20 splits, two-sided, with the Nadeau-Bengio correction for overlapping training sets (variance times 1/20 + 1/9).
- Benjamini-Hochberg correction over all comparisons of the same kind. **Established** means q at or below 0.05.
- An uncompressed model compared with itself is not counted.
- "Accuracy gap widened" means own-network F1 minus unseen-network F1 grew.
- Headline evasion uses threshold 0.5, as in the paper. Results at the calibrated threshold are reported beside it for unseen networks only, because it is fitted on the own-network test rows.

## Not rerun

- Raspberry Pi speed and memory. They need the Pi. File sizes are measured again.
- The first screening of the raw datasets, and the directions that it rejected.
