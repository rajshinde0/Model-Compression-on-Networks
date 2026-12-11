# 06 — Environment Provenance

**What actually executed Phase 1's training.** Captured 7 September 2026 by
`Phase 1/scripts/capture_environment.py` → `results_environment.json`. **Regenerate that file rather
than editing figures here**; where this page and the JSON disagree, the JSON wins.

This document exists because the single most load-bearing environment fact in the project — *which
Keras actually ran* — was recorded nowhere, and would have been reconstructible in November only by
re-deriving it by hand.

---

## 1. The fact that matters most

**Phase 1's Keras MLPs were trained under Keras 2 (`tf_keras` 2.21.0), not Keras 3.**

`harness.py` sets `os.environ['TF_USE_LEGACY_KERAS'] = '1'` before importing TensorFlow (lines 29–31,
before the `import tensorflow as tf` at line 42). With that shim active, `tf.keras` resolves to
**`tf_keras.api._v2.keras`** — verified live, not assumed.

Both Keras versions are installed in the venv: standalone `keras` **3.15.1** is present but is *not*
what trained these models. Anyone re-running Phase 1 training, or loading
`Phase 1/models/*.keras` for Phase 2, must set the same environment variable before importing
TensorFlow or they will silently get a different Keras.

**Why this is load-bearing:** TFMOT (quantization-aware training, Phase 2) requires Keras 2. A model
built under Keras 3 cannot be quantized, and the failure does not appear at build time — it appears
weeks later, in Phase 2, with the model zoo already trained. This is item #1 in `CLAUDE.md`'s "five
things that silently break this project."

## 2. Full stack, as executed

| Component | Version |
|---|---|
| Python | 3.12.10 |
| Platform | Windows 11 |
| TensorFlow | 2.21.0 |
| `TF_USE_LEGACY_KERAS` | `1` (shim **active**) |
| `tf.keras` resolves to | `tf_keras.api._v2.keras` |
| tf-keras (the Keras 2 package actually used) | 2.21.0 |
| keras (standalone, installed but **not** used) | 3.15.1 |
| TensorFlow Model Optimization (TFMOT) | 0.8.1 |
| scikit-learn | 1.9.0 |
| pandas | 3.0.5 |
| numpy | 2.5.2 |
| pyarrow | 25.0.1 |
| GPU devices visible | none — **CPU only** |

**CPU-only is not a configuration choice**: TensorFlow ≥ 2.11 has no GPU support on native Windows.
All Phase 1 timings (the 4,137 s training sweep, the 464 s MDE pilot) are CPU numbers and should be
read as such.

## 3. Known consequence already recorded elsewhere

This stack differs from the one that produced Phase 0's numbers (sklearn 1.8.0 / pandas 3.0.2 /
numpy 2.4.4). Task A found that **RandomForest does not reproduce across that gap** while
DecisionTree and the MLP do — see `Phase 1/07_CHANGELOG.md` (6 Sep, Task A) and
`Phase 0/07_CHANGELOG.md` (7 Sep, limitations note). That is why
`Phase 1/scripts/results_baseline_check.json`, not `Phase 0/scripts/results_matrix_v2.json`, is this
machine's reference baseline.
