# Phase 0 + Phase 1 close-out sweep

Reusable. In a terminal session:

```
@DOCUMENTATION/CLOSEOUT_PROMPT.md  run this
```

---

```
Close-out sweep across Phase 0 and Phase 1: documentation, files, and structure.

READ THIS FIRST - WHAT THIS SWEEP IS NOT
Two things block Phase 2 and NEITHER is a cleanup item. Do not let a tidy report
imply the project is ready to proceed:
  BLOCKER 1 - Panel 2 contains one direction (NF-ToN-IoT -> NF-CIC2018). It was
    pre-registered as a 2-direction robustness check. A robustness check with n=1
    cannot function. A DECISION must be recorded before Phase 2 spends compute -
    deciding after seeing compression curves is indefensible.
  BLOCKER 2 - the guide has not been told the population moved 9 -> 6 -> 4, nor
    that Gate 2 passed at exactly its floor.
Report the status of both at the TOP of your output. If neither is resolved, say
so plainly before anything else.

GROUND EVERYTHING IN FILES. Do not rely on memory or on this session's context.
Tag confidence: (certain) = read it just now, (likely) = inference, (guessing) = gap.
Never invent a number - trace it to a file or write "not measured".

---

PART 1 - DOCUMENTATION COMPLETENESS

Known outstanding items. For each: RECORDED / PARTIAL / MISSING, with file and section.
  1. Which Keras actually executed (tf_keras 2.21.0 via TF_USE_LEGACY_KERAS), plus
     Python 3.12.10, TF 2.21.0, TFMOT 0.8.1, sklearn 1.9.0, pandas 3.0.5, numpy
     2.5.2, CPU-only.
  2. Phase 0's RandomForest figures are not reproducible on sklearn 1.9.0 (drift to
     0.147). They appear in Phase 0's 04, 08, 11 and PHASE0_TEAM_REFERENCE.md. This
     is a limitations-section item.
  3. The tree-only / smooth-only pair, recorded as a FINDING not as attrition:
     UNSW-NB15 -> NF-ToN-IoT works only for axis-aligned models; NF-BoT-IoT ->
     NF-CIC2018 works only for smooth models (MLP ROC 0.792/0.800/0.799). Direct
     evidence for the project's central claim about model-family dependence.
  4. That a source-calibrated threshold rescues all three MLPs on NF-BoT-IoT ->
     NF-CIC2018 (0.4847->0.5036, 0.4788->0.4918, 0.4821->0.4937 against a 0.4881
     bar) while the DecisionTree still fails - so Gate 2 fails for a different
     reason than it appears.
  5. D1's samples-per-parameter improvement: 1.1 -> 3.9 (45,270 rows / 11,649 params).
     Still thin - relevant to interpreting NF-BoT-IoT MLP variance.
  6. NF-BoT-IoT's source prior moved 6.07% -> 26.69% benign vs the v2.0 baseline.
     Source class prior is a pre-registered analysis stratum.
  7. That the NF-BoT-IoT pool is DEDUP-LIMITED, not cap-limited - 33,186 distinct
     attack rows is the ceiling under the 6-feature contract. Re-sampling cannot
     produce more. This is why the raw bag has no further use.
  8. The architecture trade-off as a limitation, with its full causal chain: the
     cross-network design forces alignment across three extractors -> only six
     features align -> the task needs almost no capacity -> any model large enough
     for int8 savings to be measurable is already past what the problem requires.
     State it as a cost inherited from the cross-network design, not as a small
     feature set.
  9. Anything else you find missing. Phase 0 and Phase 1 both.

PART 2 - CONSISTENCY AND STALE POINTERS

 10. Find every place one document restates something another document owns - a
     version number, a figure, a mechanism. That pattern has already produced three
     defects. Report each. Propose replacing restatement with a path reference.
 11. Phase 1\00_INDEX.md cites "implementation_plan.md v2.2"; the plan is v2.3.
     Fix by REMOVING the version from the pointer, not by updating it - the file is
     the version, and a versionless pointer cannot go stale.
 12. Any remaining contradiction where two live claims disagree. Check both phases'
     00_INDEX.md, PROJECT_STATUS.html, PHASE0_TEAM_REFERENCE.md, and the plan.
 13. Distinguish LIVE documents (fix in place) from FROZEN artifacts - append-only
     changelogs, superseded files, dated snapshots (correct in place is forbidden;
     supersede instead). State which category each fix falls into before making it.

PART 3 - FILES AND DISK

 14. cleanup_phase0.ps1 has never been executed. ~65 GB of raw data that no script
     reads. Run it in DRY-RUN first and report what it would remove. Do NOT execute
     it without telling me the dry-run output.
     Note: NF-BoT-IoT-v2 raw is on its KEEP list. D1 is complete and the pool is
     dedup-limited, so the raw has no further use - but leave it on KEEP for now.
     6 GB is 10% of the win and keeping it costs nothing.
 15. Stale intermediates in Phase 1\scripts\ - d1_intermediate_presample.parquet
     (from a discarded run) and the other d1_intermediate_* files. List them with
     sizes and say which are still referenced by anything.
 16. Root-level clutter: gate1_evidence.html, gate1_evidence_v2.html,
     gate1_findings.md, qat_smoke.tflite if still present.
 17. Phase 1\evidence\ is empty. Should anything generated so far live there -
     the Gate 2 table, the architecture comparison?

---

OUTPUT

## 0. The two blockers - status
## A. Documentation gaps (items 1-9), each RECORDED / PARTIAL / MISSING
## B. Consistency defects and stale pointers (items 10-13)
## C. Disk and file cleanup (items 14-17), including the dry-run output
## D. The complete ordered fix list
     Ranked by cost-of-losing, not by ease. For each, say whether it is a LIVE fix
     or must be SUPERSEDED.
## E. What you recommend doing in one pass, and what should wait

DO NOT FIX ANYTHING YET. Report first. A session that audits and fixes in one pass
tends to fix what it noticed early and stop looking.
```
