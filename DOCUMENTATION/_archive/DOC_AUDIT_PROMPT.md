# Phase 1 documentation audit prompt

Reusable. In a terminal session type:

```
@DOCUMENTATION/DOC_AUDIT_PROMPT.md  run this audit
```

---

```
Audit whether Phase 1's documentation actually records what happened. Follow these
rules exactly.

THE QUESTION IS NOT "is something written down". It is:
  (a) is every result recorded,
  (b) is what is recorded CORRECT, and
  (c) was it GENERATED from a results file rather than typed by hand.
A wrong number that looks right is worse than a missing one. Hunt for those.

METHOD - do this before writing anything:
  1. List every results_*.json in DOCUMENTATION\Phase 1\scripts\ and read each one.
  2. Read DOCUMENTATION\Phase 1\07_CHANGELOG.md and 00_INDEX.md in full.
  3. For EVERY number that appears in those two documents, find the file it came
     from and confirm it matches to 4 decimals. List any that do not match, with
     both values side by side.
  4. Report how many numbers you could NOT trace to a file. Those are the dangerous ones.

NEVER accept a number because it looks plausible. Trace it or flag it.
Tag confidence: (certain) = compared against a file just now, (likely) = inference,
(guessing) = filling a gap.

---

MUST-HAVE CHECKLIST. For each item below say RECORDED / PARTIAL / MISSING, and
name the file and section where it lives. Do not fix anything yet.

ENVIRONMENT
 1. Python 3.12.10, the .venv path, TF 2.21.0, Keras 3.15.1, tf-keras 2.21.0 in use
    via TF_USE_LEGACY_KERAS, TFMOT 0.8.1, sklearn 1.9.0, pandas 3.0.5, numpy 2.5.2,
    CPU-only. Which Keras actually executed is the detail people forget.

TASK A - baseline_check
 2. That 171 fields exceeded the 0.0001 tolerance, and that the drift is RandomForest-
    only (up to +0.093 / -0.147 on rf_f1) with ZERO nn_* fields flagged.
 3. The consequence: Phase 0's RandomForest figures are NOT reproducible on
    sklearn 1.9.0. They appear in Phase 0's 04, 08, 11 and PHASE0_TEAM_REFERENCE.md.
    This is a limitations-section item. Is it written anywhere?
 4. That criterion 4's reference baseline was formally repointed from
    results_matrix_v2.json to results_baseline_check.json, and why.

TASK B - D1
 5. All four acceptance criteria with their measured values, not just "PASS".
 6. The new pool composition: 45,270 rows, 12,084 distinct benign, 26.69% benign,
    33,186 deduped attacks - and that the pool is dedup-limited, not cap-limited
    (it did not reach the 150,000 cap).
 7. That NF-BoT-IoT's source prior moved 6.07% -> 26.69% benign. This matters because
    source class prior is a pre-registered analysis stratum (D2).
 8. That 45,270 rows against an 11,649-parameter architecture is 3.9 samples per
    parameter - improved from 1.1, still thin.

GATE 2
 9. The verdict: 4 of 7 directions pass, 3 in Panel 1, at the exact floor of the
    criterion. One fewer and the gate fails.
10. The restated criterion actually used (DecisionTree AND >=1 smooth family), and
    that this replaced the earlier "at least two of three" wording.
11. Per-direction, per-family results with macro-F1 AND trivial baseline AND ROC-AUC
    together - Rule 6. Generated from results_phase1_summary.json, NOT typed.
12. That logistic regression passes only 2 of 7 directions, having been added
    because it was the strongest transferer on two Phase 0 directions.

WHY THE TWO DIRECTIONS DROPPED - likely MISSING, check carefully
13. UNSW-NB15 -> NF-ToN-IoT: DecisionTree passes (F1 0.4856, ROC 0.609) but every
    smooth model has ROC-AUC BELOW 0.5 - LR 0.494, MLP(32,16) 0.481, MLP(64,32) 0.438,
    MLP(128,64,32) 0.424. All three MLPs beat the F1 bar while ranking BACKWARDS.
    Rule 6 is what rejected them. Not recoverable by calibration.
14. NF-BoT-IoT -> NF-CIC2018: the opposite case. All three MLPs reach ROC-AUC
    0.792 / 0.800 / 0.799 - second-best ranking quality of all six directions - and
    fail only on threshold placement (source 27% benign, target 88%).
15. That a SOURCE-CALIBRATED threshold rescues all three MLPs on that direction:
    0.4847->0.5036, 0.4788->0.4918, 0.4821->0.4937, against a 0.4881 bar. The
    DecisionTree still fails (0.4739), so Gate 2 still fails - but for a different
    reason than it appears.
16. The framing: one direction only axis-aligned models can perform, one only smooth
    models can perform. This is direct evidence for the project's central claim about
    model-family dependence, and should be recorded as a FINDING, not as attrition.

OPEN PROBLEMS
17. Panel 2 now contains ONE direction (NF-ToN-IoT -> NF-CIC2018). It was
    pre-registered as a 2-direction robustness check. A robustness check with n=1
    cannot function. Is this recorded, and is a decision recorded?
18. The changelog's Gate 2 table cites MLP figures from the wrong architecture -
    self-disclosed. Is that logged as an error entry, and is the table now GENERATED
    from results_phase1_summary.json rather than typed?
19. Stale intermediate files in scripts\ (d1_intermediate_presample.parquet and
    others) - noted anywhere?
20. That the guide has not been told the population moved 9 -> 6 -> 4.

---

OUTPUT

## A. Numbers that do not match their source file
Table: document, stated value, actual value, file. This section first because it
is the most dangerous category.

## B. Untraceable numbers
Anything in the docs you could not tie to a results file.

## C. Checklist results
Items 1-20, each RECORDED / PARTIAL / MISSING, with file and section.

## D. What is missing, ranked by how much it would cost to lose
Assume you will be asked in November to justify a number from today and will not
remember. What is not written down that you would need?

## E. The minimum set of edits to close the gaps
List them. Do not make them yet.
```
