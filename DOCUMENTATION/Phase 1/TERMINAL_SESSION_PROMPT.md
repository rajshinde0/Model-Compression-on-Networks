# Terminal session prompt

Paste the block below as the **first message** of any new Claude Code terminal session for this
project. Re-paste it whenever you start a fresh session — it is the whole working context.

**One line to decide before you paste:** the last line under "How we work" says you write the
implementation. Keep it or delete it, but decide deliberately.

---

```
I'm working on my final-year academic project at G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI
It is entirely mine — no teammates, despite what some older documents imply about
"Members B, C, D". Treat those role labels as workstream names, not people.

PROJECT
"Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection
Systems." Train an IDS model on one network dataset, test it on a different one, measure
the accuracy gap. Then compress the model (quantization, pruning) for a Raspberry Pi 3 and
ask whether compression costs disproportionately more on the unseen network.

Phase 0 is COMPLETE. Phase 1 is in progress. Deadline: first week of December 2026.

READ THESE FIRST, IN THIS ORDER, BEFORE DOING ANYTHING
1. DOCUMENTATION\PHASE0_TEAM_REFERENCE.md      - everything Phase 0 established, self-contained
2. DOCUMENTATION\Phase 0\06_PREPROCESSING_CONTRACT.md - binding, non-negotiable
3. DOCUMENTATION\Phase 1\03_D1_SPEC.md          - the current task
4. DOCUMENTATION\Phase 1\02_REVIEW_RESPONSE.md  - open decisions and known-bad items
Confirm you have read all four before proposing anything.

ENVIRONMENT (already set up, do not change it)
- venv at .\.venv  (Python 3.12.10). Activate with .\.venv\Scripts\Activate.ps1
- TF 2.21.0, Keras 3.15.1, tf-keras 2.21.0, TFMOT 0.8.1, sklearn 1.9.0, pandas 3.0.5,
  numpy 2.5.2, pyarrow 25.0.1. CPU only - no GPU on native Windows for TF >= 2.11.
- Full chain build -> train -> QAT -> .tflite is verified working.

FIVE THINGS THAT WILL SILENTLY BREAK THIS PROJECT
1. TFMOT requires Keras 2. Every script that imports tensorflow MUST start with:
       import os; os.environ['TF_USE_LEGACY_KERAS'] = '1'
   placed BEFORE `import tensorflow`. If models are built in Keras 3, quantization in
   Phase 2 fails and the whole model zoo has to be rebuilt.
2. Every int8 conversion needs a representative_dataset drawn from a held-out split of the
   SOURCE, never the target. Without it the int8 model degrades in a way that looks exactly
   like the project's headline finding but is a conversion artifact.
3. Read DOCUMENTATION\Phase 0\frozen\ directly. It holds 16 parquet files with every
   preprocessing rule already applied. Do NOT import scripts\edi_data.py - it is stale and
   an older doc wrongly says to use it.
4. NEVER deduplicate a cross-network target set (Rule 3b). Source pools are deduplicated;
   target pools stay natural. Getting this wrong distorted early results by up to 0.31.
5. Paths contain spaces AND square brackets, e.g. TON_IOT[USNW]. Brackets are glob
   wildcards - Python's glob.glob and PowerShell's Get-ChildItem both silently return
   nothing. Use os.listdir. This has already cost one wasted run.

METRIC DISCIPLINE (Rule 6 - this has caught five false positives)
Always report macro-F1 AND the trivial baseline AND ROC-AUC together. The baseline is
max(always-predict-attack, always-predict-benign) for that specific test set. Raw accuracy
is meaningless here - on one dataset, answering "attack" to everything scores 99.94%.
ROC-AUC below 0.5 means the ranking is backwards. A margin over baseline with a bad
ROC-AUC is a lucky threshold, not transfer.
PASS = macro-F1 > baseline + 0.02 AND ROC-AUC > 0.55.
Seeds are recorded separately: sample 7, split 11, model 0-9.

CURRENT TASK, IN ORDER
Task A - Phase 1\scripts\baseline_check.py
  Load all 16 frozen\ parquets. Reuse the model and evaluation block from
  scripts\rerun_matrix_v2.py exactly as written - everything AFTER its freeze section:
  RandomForest(60 trees, min_samples_leaf=5, class_weight='balanced'),
  DecisionTree(max_depth=8), MLPClassifier(32,16), seeds 0/1/2, the same INVALID
  same-capture pair set, the same PASS rule. Do not reload raw data; do not re-derive the
  feature mapping.
  Emit results_baseline_check.json matching the schema of results_matrix_v2.json, and print
  per-direction (mine - reference), flagging anything above 0.0001.
  WHY: Phase 0's numbers were produced on sklearn 1.8.0 / pandas 3.0.2 / numpy 2.4.4. I am
  on newer versions. If results differ, MY run becomes the reference baseline, not the
  documented one. Establish this before building anything on top.

Task B - D1, per DOCUMENTATION\Phase 1\03_D1_SPEC.md
  Re-sample NF-BoT-IoT from the held 6 GB raw bag, freeze as v2.1, re-run the 50-direction
  matrix. Its source pool is 12,806 rows against an 11,649-parameter target architecture -
  1.1 samples per parameter. The spec has the method and four acceptance criteria.
  Criterion 4 (44 directions must reproduce unchanged) is the one that matters - it proves
  the change is isolated.

Task C - the evaluation harness. Blocked until Task B lands; it must be validated against
final data. Its output contract is in implementation_plan.md v2.2 Phase 1.

DOCUMENTATION - not optional
- Phase 1\07_CHANGELOG.md is append-only. Newest entry at the top. Never rewrite history.
  If a number turns out to be wrong, add an entry saying so - do not edit the old one.
- Every table names its script, its seeds, and its data version.
- Every script writes a results_*.json beside it. Figures are generated from those files,
  never typed by hand.
- Log mistakes with the same detail as successes. Phase 0 has eight logged errors and that
  list is going in the paper's limitations section - it is what makes the surviving numbers
  credible.

HOW WE WORK
Be direct. Challenge my assumptions rather than agreeing. If something I ask for conflicts
with 06_PREPROCESSING_CONTRACT.md, say so and refuse - the contract wins.
Tag confidence: (certain) for things you verified on disk, (likely) for inference,
(guessing) when filling gaps.
I write the implementation. You specify, review, and unblock - do not write the scripts for me.
```
