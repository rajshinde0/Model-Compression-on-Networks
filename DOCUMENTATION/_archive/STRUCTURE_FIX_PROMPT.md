# Structure fixes — .bak files in frozen/, and duplicate 01_ numbering

```
@DOCUMENTATION/STRUCTURE_FIX_PROMPT.md  run this
```

---

```
Two structural fixes. Do them in this order. Fix 2 renames files, so nothing else
should be running while you work.

=========================================================================
FIX 1 - frozen/ contains files that are not the frozen data
=========================================================================

Phase 0\frozen\ holds two superseded files sitting beside their live counterparts
with near-identical names:
    MANIFEST.v2.0.bak.json          beside  MANIFEST.json
    source_NF-BoT-IoT.v2.0.bak.parquet  beside  source_NF-BoT-IoT.parquet

A directory whose purpose is "the one authoritative dataset" must not contain
non-authoritative files with similar names. A glob or a tab-complete loads the
wrong one and nothing errors.

DO NOT DELETE THEM. The v2.0 NF-BoT-IoT pool is the reference that D1's acceptance
criteria 2 and 3 were verified against - it is evidence, not clutter.

Steps:
 1. FIRST, grep every .py, .md and .json in the project for "v2.0.bak" and for
    "MANIFEST.v2.0" - confirm nothing loads them by path. Report what you find.
    If anything does reference them, stop and tell me before moving anything.
 2. Create Phase 0\frozen\_superseded\ and move both files there.
 3. Write Phase 0\frozen\_superseded\README.md stating: what these are, that they
    are the v2.0 pool superseded by v2.1 on 6 Sep, that they are retained because
    D1 criteria 2 and 3 were verified against them, and that NOTHING current should
    load them.
 4. VERIFY: re-read frozen\MANIFEST.json and confirm every source_sha256_16 still
    matches the file that remains in frozen\. This proves you moved the superseded
    copies and not the live ones. Report the check explicitly - do not assume it.
 5. Confirm frozen\ now contains exactly 16 parquet files + MANIFEST.json + the
    _superseded\ folder. Nothing else.

=========================================================================
FIX 2 - two documents numbered 01_ in Phase 1
=========================================================================

    01_IMPROVEMENT_BACKLOG.md
    01_REVIEW_RESPONSE.md      <- collision

The numbering exists to give unambiguous order. Renumber by cascade, preserving
chronological order:

    01_IMPROVEMENT_BACKLOG.md          stays 01
    01_REVIEW_RESPONSE.md           -> 02_REVIEW_RESPONSE.md
    02_D1_SPEC.md                   -> 03_D1_SPEC.md
    03_MLP_ARCHITECTURE_DECISION.md -> 04_MLP_ARCHITECTURE_DECISION.md

DISCOVERY BEFORE RENAMING. Renaming breaks every reference, and this project has
already produced three defects from restated content. So:

 1. Grep the ENTIRE project - every .md, .py, .html, .ps1, and CLAUDE.md - for each
    of these four filenames, with and without the number prefix. Produce a complete
    list of every file and line that references any of them. Report it before
    touching anything.

 2. CLAUDE.md is the critical one. It auto-loads at the start of every terminal
    session and it references Phase 1 documents by path. If it points at a
    filename that no longer exists, every future session starts with dead pointers
    and no D1 spec. Check it explicitly and say what you found.

 3. Also check: start.ps1, the four prompt files (STATUS_PROMPT.md,
    DOC_AUDIT_PROMPT.md, CLOSEOUT_PROMPT.md, TERMINAL_SESSION_PROMPT.md),
    implementation_plan.md, both 00_INDEX.md files, and both 07_CHANGELOG.md files.

 4. Then rename the three files and update every LIVE reference found in step 1.

 5. FROZEN documents must NOT be edited - append-only changelog entries, and dated
    artifacts (PHASE1_KICKOFF_EMAIL.md, 01_IMPROVEMENT_BACKLOG.md's own body,
    PHASE0_TEAM_REFERENCE.md). If one of them references an old filename, that
    reference was correct when written. Leave it and note it in the new changelog
    entry instead.

 6. VERIFY: grep again for the three old filenames across all LIVE files. The only
    remaining hits should be inside frozen/append-only documents. Report the result
    explicitly - a dangling pointer in CLAUDE.md is worse than the collision was.

=========================================================================
FINALLY
=========================================================================

Append one Phase 1 changelog entry covering both fixes: what moved, what was
renamed, every reference updated, which frozen documents were deliberately left
carrying old names, and the MANIFEST hash verification result.

Report anything else you noticed. Do not fix it.
```
