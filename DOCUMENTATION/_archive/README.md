# DOCUMENTATION/_archive

Retired documentation. **NOTHING HERE IS CURRENT. Do not cite anything in this folder.**

Same convention as `Phase 0/_archive/` (see `cleanup_phase0.ps1`): superseded material is moved
here, never deleted, because the append-only changelogs reference these files as the record of what
was written and when. Deleting them would turn those entries into unverifiable assertions.

| File | Retired | Why |
|---|---|---|
| `TEAMMATE_INSTRUCTIONS.md` | 7 Sep 2026 | Written 24 Aug 2026 for "Members B, C and D" — a team that does not exist; this project is solo, and `CLAUDE.md` already states that those labels are workstream names, not people. Its content was also duplicated and superseded elsewhere: the reading order and conventions by `CLAUDE.md`, the folder map and status by the phase `00_INDEX.md` files, the binding rules by `Phase 0/06_PREPROCESSING_CONTRACT.md`. By the time it was retired it still stated the study population as 6 (Gate 2 froze it at 4) and pointed at stale document versions. Referenced by `Phase 0/07_CHANGELOG.md` (its creation entry) and `Phase 1/07_CHANGELOG.md` (Phase 1 was scaffolded per its §7.1) — both frozen, both left carrying the old path deliberately. |

**Where its content lives now:** reading order and documentation conventions → `CLAUDE.md`; folder
map and current status → `Phase 0/00_INDEX.md`, `Phase 1/00_INDEX.md`, `PROJECT_STATUS.html`;
preprocessing rules → `Phase 0/06_PREPROCESSING_CONTRACT.md`; what Phase 0 established →
`PHASE0_TEAM_REFERENCE.md`.

## 2026-11-09 — root cleanup

Moved here during the end-of-project tidy: the consumed one-shot session prompts
(`*_PROMPT.md`, `CLEANUP_PLAN.md`), the root-level gate1 evidence strays (canonical copies live
in `Phase 0/evidence/`), `cleanup_phase0.ps1`, the superseded v1 plan, and the September
Compression Gap Prototype reference HTML (its ideas were ported into the dashboard on 6 Nov).
Nothing here is load-bearing; it is history, not working material.
