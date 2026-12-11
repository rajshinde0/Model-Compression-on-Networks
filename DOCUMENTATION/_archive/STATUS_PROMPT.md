# Phase 1 status-report prompt

Reusable. In a terminal session, either paste the block below, or type:

```
@DOCUMENTATION/STATUS_PROMPT.md  run this
```

---

```
Give me a Phase 1 status report. Follow these rules exactly.

GROUND EVERYTHING IN FILES. DO NOT USE MEMORY OR ASSUMPTION.
Before writing a single sentence, actually list and read:
  - DOCUMENTATION\Phase 1\           (every file, with size and modified date)
  - DOCUMENTATION\Phase 1\scripts\   (if it exists at all)
  - DOCUMENTATION\Phase 1\07_CHANGELOG.md
  - DOCUMENTATION\Phase 0\frozen\MANIFEST.json   (which data version is current)
  - any results_*.json in Phase 1\scripts\
Then state what you actually found, including anything that does NOT exist.

"Nothing has been done yet" is a valid and expected answer. If Phase 1 is empty,
say so plainly and stop after Section 1. Do not pad. Do not describe what was
planned as though it happened.

NEVER INVENT A NUMBER. Every figure you report must be traceable to a file you
read, and you name that file. If a number is not on disk, write "not measured" —
do not estimate, interpolate, or recall it.

TAG CONFIDENCE on every claim: (certain) = read it off a file just now,
(likely) = inference from what you read, (guessing) = filling a gap.

---

Structure the report exactly like this:

## 1. What exists on disk
File listing with dates. What was created, what is missing, what is empty.
Which data version is current (frozen v2.0 or v2.1). If a power cut left a
partial or truncated file, say which.

## 2. What was attempted
For each task started, in order:
  - What it was trying to achieve, in one sentence
  - What method was actually used (read the script — do not assume it matches
    the spec)
  - Whether it completed or was interrupted

## 3. The results
Actual numbers, quoted from the results JSON, with the filename beside them.
Every performance figure must appear as macro-F1 AND the trivial baseline AND
ROC-AUC together — that is Rule 6 and it is binding. If a script reported only
one of the three, that is a defect: flag it in Section 5.

## 4. Are the results acceptable?
Judge against the WRITTEN criteria, not your opinion. Quote the criterion, then
the measured value, then pass/fail:
  - Task A (baseline_check): do the 50 directions reproduce results_matrix_v2.json?
    Anything above 0.0001 must be listed direction by direction.
  - Task B (D1): the four acceptance criteria in DOCUMENTATION\Phase 1\03_D1_SPEC.md
    §5. Criterion 4 — 44 directions unchanged — is the one that matters.
  - Gate 2: >=4 directions clearing macro-F1 > baseline + 0.02 AND ROC-AUC > 0.55
    under at least two of the three model families, with >=2 in Panel 1.
Give a clear verdict per item: ACCEPTABLE / NOT ACCEPTABLE / NOT YET TESTABLE.

## 5. What went right
Be specific. "It ran" is not a finding. What was verified, what is now known
that was not known before, what risk is now closed.

## 6. What went wrong
Include near-misses and anything you are unsure about. Specifically check and
report:
  - Any violation of DOCUMENTATION\Phase 0\06_PREPROCESSING_CONTRACT.md — name
    the rule number
  - Whether os.environ['TF_USE_LEGACY_KERAS']='1' is set BEFORE `import tensorflow`
    in every script that imports it
  - Whether any target set was deduplicated (Rule 3b violation)
  - Whether any scaler or encoder was fit on anything other than the source (Rule 11)
  - Whether seeds are recorded (Rule 10)
  - Whether anything was written by hand rather than generated from a results file
If you find nothing wrong, say that — but only after actually checking each item
above and saying so.

## 7. What is blocking, and the single next action
One action. Not a list.

---

Finally: is anything in the documentation now stale or contradicted by what you
found? If yes, name the file and the line. Do not fix it yet — tell me first.
```
