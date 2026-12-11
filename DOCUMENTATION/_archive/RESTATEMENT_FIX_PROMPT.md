# Fix: frozen README, dangling pointer, and the restated-count class

```
@DOCUMENTATION/RESTATEMENT_FIX_PROMPT.md  run this
```

---

```
Four items. Items 1-3 are fixes. Item 4 needs my input before you write anything.
Report what you find before editing where the prompt says so.

REMINDER OF THE LIVE / FROZEN DISTINCTION, which applies throughout:
  LIVE     = fix in place (00_INDEX, implementation_plan, CLAUDE.md, prompts,
             06_PREPROCESSING_CONTRACT, PROJECT_STATUS.html)
  FROZEN   = never edit (append-only changelogs; dated artifacts such as
             PHASE1_KICKOFF_EMAIL.md, 01_IMPROVEMENT_BACKLOG.md's body,
             PHASE0_TEAM_REFERENCE.md, TERMINAL_SESSION_PROMPT.md's historical text)
State which category each file falls into before you touch it.

=========================================================================
ITEM 1 - Document the frozen/ folder instead of moving anything
=========================================================================

REVERSAL OF THE PREVIOUS INSTRUCTION. Do NOT move the .bak files. You were right
that d1_resample_nf_botiot.py checks them by path, and the cost of moving them
(editing a script that already produced a recorded, verified result) is worse than
the risk, which is narrow: nothing globs frozen/*.parquet - the harness loads by
explicit filename.

Instead write Phase 0\frozen\README.md. It must state:
  - The authoritative contents: 16 parquet files (8 source_*, 8 target_*) plus
    MANIFEST.json. List them. Confirm the count by listing the directory, do not
    assume 16.
  - The two files that are NOT authoritative: MANIFEST.v2.0.bak.json and
    source_NF-BoT-IoT.v2.0.bak.parquet. State plainly that nothing current should
    load them.
  - What the .bak convention means and when it was introduced (6 Sep, during D1).
  - WHY they are retained: they are the v2.0 reference that D1 acceptance criteria
    2 and 3 were verified against. They are evidence, not clutter.
  - A warning: d1_resample_nf_botiot.py references both by path in existence-checks
    that decide whether to create a backup. Moving or renaming them without
    updating that script would cause a future re-run to silently write v2.1 data
    under a v2.0 name. Name the script and the line numbers.
  - The current data version, read from MANIFEST.json, not from memory.

=========================================================================
ITEM 2 - A dangling pointer that has been broken since 24 August
=========================================================================

Several live files reference 00_PHASE1_IMPROVEMENT_BACKLOG.md. The file on disk is
01_IMPROVEMENT_BACKLOG.md. It has never existed under the referenced name.

 1. Grep every file for "00_PHASE1_IMPROVEMENT_BACKLOG". Report every hit with its
    file and line, and classify each as LIVE or FROZEN.
 2. Fix the LIVE ones to point at 01_IMPROVEMENT_BACKLOG.md.
 3. Leave the FROZEN ones. Note in the changelog which ones you left and why.
 4. Verify: re-grep. Remaining hits must all be in frozen documents.

=========================================================================
ITEM 3 - The restated-count class. Remove the numbers, do not correct them.
=========================================================================

Four documents state how many rules 06_PREPROCESSING_CONTRACT.md contains, and
they disagree: CLAUDE.md says 13, implementation_plan.md §1 says 12, its own doc
map says 11, Phase 1\00_INDEX.md and TERMINAL_SESSION_PROMPT.md say 11.

This is the FOURTH instance of one document restating something another owns. The
previous three were the hand-typed MLP figures, the copied "fragile" label, and
the plan version pointer.

DO NOT correct 11 and 13 to 12. Rule 14 says a document references another by path,
never by restated content - and a rule count is restated content. **Remove the
number from every restatement.**

 1. First, establish ground truth: open 06_PREPROCESSING_CONTRACT.md and count the
    rules yourself. Report the number and confirm the document's own header agrees
    with its own body. If the contract miscounts itself, that is the one place a
    number is allowed and it must be right.
 2. Grep every live file for rule-count phrasings: "11 rules", "12 rules",
    "13 rules", "11 binding", "12 binding", "13 binding", "eleven", "twelve",
    "thirteen". Report every hit.
 3. Replace each LIVE restatement with an unnumbered reference, e.g.
    "06_PREPROCESSING_CONTRACT.md - binding" or "the preprocessing contract, which
    is binding". No count.
 4. NOW WIDEN THE SEARCH. This class has recurred four times; assume a fifth
    exists. Grep for other restated facts across live documents:
      - version numbers of other documents ("v2.2", "v2.3", "v2.0", "v2.1")
      - counts of directions ("6 directions", "4 directions", "9 directions",
        "50 directions", "8 datasets")
      - the MDE figures ("0.019", "0.013", "0.0107")
      - dataset row counts and benign percentages restated outside the manifest
    For each, identify which file OWNS the fact and which merely restate it.
    REPORT THIS LIST. Do not fix them in this pass - I want to see the scale
    before deciding what to convert to references.

=========================================================================
ITEM 4 - Panel 2 decision record. DO NOT WRITE THIS YET.
=========================================================================

Panel 2 contains one direction (NF-ToN-IoT -> NF-CIC2018). It was pre-registered as
a 2-direction robustness check and a robustness check with n=1 cannot function.
This blocks Phase 2 - the decision must be recorded BEFORE any compression curve
exists, because deciding after seeing one is indefensible.

Draft - do not save - a short decision record stating:
  - What was pre-registered (Panel 1: 4 directions, IoT targets, headline;
    Panel 2: 2 directions, NF-CIC2018 at 88% benign, robustness check)
  - What survived Gate 2 (Panel 1: 3, Panel 2: 1)
  - The decision: keep the split; DEMOTE Panel 2 from "robustness check" to "a
    single benign-heavy-target observation, reported descriptively"; do NOT
    re-admit a failed direction to restore n=2, because relaxing a bar after seeing
    results is what the pre-registration exists to prevent
  - The consequence for the paper: the plan's claim that panel divergence would be
    "a primary result" is no longer available and must be withdrawn
  - The date, and that it was decided before any Phase 2 compression run

Show me the draft. I will confirm or change the decision before it is saved.

=========================================================================
FINALLY
=========================================================================

Append one Phase 1 changelog entry covering items 1-3: what was written, what was
fixed, which frozen files were deliberately left with stale references, and the
verification greps. Item 4 gets its own entry only after I confirm it.
```
