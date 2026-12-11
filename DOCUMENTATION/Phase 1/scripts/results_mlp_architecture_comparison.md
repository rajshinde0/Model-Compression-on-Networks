# MLP architecture comparison — generated from results_phase1_summary.json

## Per-direction F1 by architecture

| Source | Target | MLP(32,16) F1 | MLP(64,32) F1 | MLP(128,64,32) F1 | Best |
|---|---|---|---|---|---|
| Bot-IoT | IoT-23 | 0.5365 | 0.5360 | 0.5366 | keras_mlp(128,64,32) |
| Bot-IoT | TON_IoT | 0.5494 | 0.5476 | 0.5456 | keras_mlp(32,16) |
| NF-BoT-IoT | NF-ToN-IoT | 0.5269 | 0.5022 | 0.4896 | keras_mlp(32,16) |
| NF-ToN-IoT | NF-CIC2018 | 0.6390 | 0.6429 | 0.6283 | keras_mlp(64,32) |
| NF-BoT-IoT | NF-CIC2018 | 0.4847 | 0.4788 | 0.4821 | keras_mlp(32,16) |
| UNSW-NB15 | NF-ToN-IoT | 0.4631 | 0.4165 | 0.4118 | keras_mlp(32,16) |

## Aggregate over the 6 study-population candidate directions

| Architecture | n_params | int8 size (savings vs fp32) | Mean F1 | Mean seed std | Mean ROC-AUC | Directions won (of 6) |
|---|---|---|---|---|---|---|
| keras_mlp(32,16) | 865 | 2.5 KB | 0.5333 | 0.0353 | 0.6736 | 4 |
| keras_mlp(64,32) | 2,753 | 8.1 KB | 0.5207 | 0.0371 | 0.6700 | 1 |
| keras_mlp(128,64,32) | 11,649 | 34.1 KB | 0.5157 | 0.0428 | 0.6650 | 1 |