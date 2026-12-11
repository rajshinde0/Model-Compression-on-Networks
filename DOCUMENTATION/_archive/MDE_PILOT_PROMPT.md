# MDE pilot — measure the paired noise floor before Phase 2 spends compute

```
@DOCUMENTATION/MDE_PILOT_PROMPT.md  run this
```

---

```
Measure the real minimum detectable difference for the PAIRED design, using the
fp32 base models that already exist. No retraining. Target runtime ~15 minutes.

WHY THIS EXISTS
implementation_plan.md and Phase 1\00_INDEX.md state the MDE as "~0.019 at 5 seeds,
~0.013 at 10". That was computed from Phase 0's sklearn-probe seed variance over a
6-direction population that no longer exists. You correctly found the real raw seed
sd is 0.0448, which would give an unpaired MDE of ~0.056.

BOTH figures answer the wrong question. The plan mandates a PAIRED design - every
compression variant derives from the same base model per seed, and Phase 3 reports
per-seed differences. In a paired test the relevant variance is the sd of the
DIFFERENCES, not of the raw values, because the seed's contribution appears in both
terms and cancels. How much it cancels is empirical and nobody has measured it.

0.056 is the pessimistic bound - what you face if pairing buys nothing.
This pilot measures the real number.

DO NOT edit the MDE figure in any document during this task. Measure first.

=========================================================================
DESIGN
=========================================================================

Script: Phase 1\scripts\mde_pilot.py
Results: Phase 1\scripts\results_mde_pilot.json + results_mde_pilot.md

Architecture: keras_mlp(128,64,32) ONLY - it is gate2.py's PREFERRED_MLP and the
designated compression subject.

Two directions, chosen to bracket the variance range (verify these sds against
results_phase1_summary.json before starting):
  Bot-IoT -> IoT-23              raw seed sd ~0.0668  (highest)
  NF-ToN-IoT -> NF-CIC2018       raw seed sd ~0.0356  (typical)

Seeds: all 10 that already exist per source in Phase 1\models\.
NO RETRAINING. Load the existing .keras files.

Compression: post-training int8 quantization only. QAT needs retraining and is not
required to measure paired variance.

=========================================================================
METHOD
=========================================================================

 1. os.environ['TF_USE_LEGACY_KERAS']='1' BEFORE import tensorflow. Non-negotiable.

 2. For each direction, for each seed s in 0..9:
      a. Load the existing fp32 model for that source and seed.
      b. Convert to int8 with tf.lite.TFLiteConverter, optimizations=[DEFAULT].
         The representative_dataset MUST be drawn from a held-out split of the
         SOURCE pool - never the target. Rule 11. ~200 samples is enough.
         State in the output which split you used and confirm it is source-side.
      c. Evaluate BOTH the fp32 model and the int8 model on:
           - the SOURCE's held-out same-network split
           - the TARGET pool (natural, never deduplicated - Rule 3b)
      d. Use the EXISTING evaluation code from harness.py. Do not rewrite the
         metrics. Same threshold policy, same macro-F1 / baseline / ROC-AUC.

 3. Per seed compute:
      d_same[s]  = same_F1(int8,s)  - same_F1(fp32,s)
      d_cross[s] = cross_F1(int8,s) - cross_F1(fp32,s)
      d_gap[s]   = d_same[s] - d_cross[s]
    d_gap is the quantity Phase 3 actually reports. The other two tell you which
    term drives its variance.

=========================================================================
REPORT
=========================================================================

For each direction:
  - mean and sd of d_same, d_cross, d_gap across the 10 seeds
  - the RAW seed sd of cross-network F1 for that direction, for comparison
  - the VARIANCE REDUCTION RATIO: raw sd / sd(d_gap). This is the number that says
    whether pairing works.
  - paired MDE at n=5 and n=10, computed as 2.8 * sd(d_gap) * sqrt(1/n)
    (paired, one sample of differences - note this is sqrt(1/n), NOT sqrt(2/n))
  - the unpaired MDE for the same direction, for contrast

Then state plainly:
  - the recommended MDE figure to put in the documents
  - whether 10 seeds is sufficient, or more are needed
  - whether pairing works. If sd(d_gap) is close to the raw sd, pairing is
    cancelling nothing and Phase 2's design needs rethinking BEFORE 150 runs.

=========================================================================
A SECOND QUESTION THIS ANSWERS - REPORT IT EXPLICITLY
=========================================================================

Does int8 quantization change this model's behaviour AT ALL?

If d_cross is ~0 across all seeds and both directions, then quantizing
MLP(128,64,32) does essentially nothing to predictions - and the entire premise of
Phases 2-4 (that compression has a measurable cost worth studying) is in question.
PI_SETUP.md §3 predicted this risk on parameter-count grounds; this is the first
chance to answer it with data instead of arithmetic.

Report: the mean absolute d_cross, the largest single-seed |d_cross|, and whether
any of it exceeds the paired MDE you just computed. Say plainly whether
compression produces a measurable effect on this architecture.

If it does not, STOP and tell me before doing anything else. That finding outranks
everything else in Phase 2.

=========================================================================
FINALLY
=========================================================================

Append a Phase 1 changelog entry: the method, the numbers, the variance-reduction
ratio, the recommended MDE, and the answer to the measurability question.

Only AFTER the numbers exist, update the MDE figure in implementation_plan.md and
Phase 1\00_INDEX.md - replacing the stale value with the measured paired figure and
a pointer to results_mde_pilot.json rather than a restated number where possible.
```
