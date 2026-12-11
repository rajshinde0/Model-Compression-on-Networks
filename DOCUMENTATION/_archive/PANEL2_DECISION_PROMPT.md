# Panel 2 decision — Option A

```
@DOCUMENTATION/PANEL2_DECISION_PROMPT.md  run this
```

---

```
Panel 2 decision: OPTION A. Confirmed 6 Sep 2026, before any Phase 2 compression
run has been executed. Record it, then retire the claim it invalidates.

THE DECISION
  Keep the pre-registered Panel 1 / Panel 2 split exactly as registered.
  DEMOTE Panel 2 from "robustness check" to "a single benign-heavy-target
  observation, reported descriptively."
  Do NOT re-admit NF-BoT-IoT -> NF-CIC2018 to restore n=2. It failed Gate 2 under
  all three model families; re-admitting it would mean relaxing a bar after seeing
  results, which is exactly what the pre-registration exists to prevent.
  Do NOT merge the panels. Removing a pre-registered control after the fact is
  worse than demoting it, and the class-balance concern it guards against is real.

=========================================================================
STEP 1 - Write the decision record
=========================================================================

New Phase 1 document, numbered to follow the current sequence (check what exists
after the renumbering - do not assume a number):
  05_PANEL2_DECISION.md   (or whatever the next free number is)

It must state:
 1. WHAT WAS PRE-REGISTERED, quoted from implementation_plan.md and Phase 0\09:
    Panel 1 = directions with IoT targets, carries the headline claim.
    Panel 2 = directions targeting NF-CSE-CIC-IDS2018 at 88.02% benign, acting as
    a robustness check against compression-induced conservatism being rewarded by
    target class imbalance.
 2. WHAT SURVIVED GATE 2. Read results_gate2_verdict.json - do not rely on memory.
    Report the panel membership of each of the 4 surviving directions and confirm
    the 3 / 1 split.
 3. WHY n=1 BREAKS IT. A robustness check compares the shape of one panel's
    gap-vs-compression behaviour against another's. With a single direction there
    is no spread, so a real pattern cannot be distinguished from that direction's
    own idiosyncrasy.
 4. THE DECISION as stated above, with all three rejected alternatives and the
    reason each was rejected.
 5. THE DATE, and an explicit statement that this was decided BEFORE any Phase 2
    compression variant was trained. Verify that claim against the filesystem -
    confirm Phase 1\models\ contains no compressed variants and no Phase 2 outputs
    exist. Report the check. If you find any, stop and tell me.
 6. WHAT IS GIVEN UP: the plan's claim that panel divergence would constitute a
    primary result is withdrawn. State it plainly as a lost contribution, not as
    an omission.

=========================================================================
STEP 2 - Retire the claim wherever it is asserted
=========================================================================

The live documents currently assert a claim that this decision makes unavailable.
Leaving them would contradict the record you just wrote - the same defect class
this project has hit four times.

 1. Grep every LIVE file for: "diverge", "divergence", "primary result",
    "primary contribution", "best available outcome", "robustness check".
    Report every hit with file and line, classified LIVE or FROZEN.
 2. Known locations to check specifically:
    - implementation_plan.md section 2, the pre-registered split table and the
      sentence about divergence being a primary result
    - implementation_plan.md section 9 risk register, the row treating panel
      divergence as "NOT A RISK / best available outcome"
    - Phase 1\00_INDEX.md
    - PROJECT_STATUS.html (already known stale - fix this line only, leave the
      rest for its own pass)
 3. Update each LIVE assertion to reflect the demotion, and point at the new
    decision record rather than restating its reasoning (Rule 14).
 4. Leave FROZEN documents alone. Phase 0\09_OPTION_B_SCOPE.md recorded the
    original design correctly for its date.
 5. Bump implementation_plan.md to the next version with a one-line note.
 6. Verify: re-grep. Every remaining assertion that divergence is a primary result
    must be inside a frozen document.

=========================================================================
STEP 3 - Changelog
=========================================================================

Append one Phase 1 entry: the decision, the alternatives rejected and why, the
verification that no Phase 2 output exists yet, every live document updated, and
which frozen documents deliberately still carry the original framing.

Then tell me: with this decided, is anything else blocking Phase 2 on the
METHODOLOGY side? List it. I know the guide conversation is still outstanding -
that is separate and not yours to solve.
```
