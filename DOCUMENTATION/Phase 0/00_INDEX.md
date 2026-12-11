# Phase 0 — Documentation Index

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Phase:** 0 — Feasibility gate (feature + label alignment)
**Owner:** Member A, all hands
**Last updated:** 24 Aug 2026 (teammate instructions added)

---

## Current status

**Phase 0 is COMPLETE.** Its deliverable — `frozen/` **v2.0-2026-08-23**, 8 source pools
(deduplicated, Rule 3a) + 8 target pools (natural, Rule 3b) + manifest with content hashes — is
preserved as `frozen/source_NF-BoT-IoT.v2.0.bak.parquet` + `frozen/MANIFEST.v2.0.bak.json`.

✅ **`frozen/` is now at v2.1-2026-09-06, verified.** Phase 1 Task B (D1) re-sampled NF-BoT-IoT
with a corrected full-population dedup (an earlier same-day attempt used a buggy presample-before-dedup
version that undercounted distinct attack rows at 9,657 against the true 33,186 — that run was never
logged as final and is superseded). The corrected run passed all 4 acceptance criteria in
`Phase 1/03_D1_SPEC.md`: NF-BoT-IoT's source pool is now 45,270 rows (12,084 benign, 26.69%), the
other 7 source pools and all 8 targets are byte-identical to v2.0, and all 44 non-NF-BoT-IoT-source
directions reproduce this machine's baseline exactly. Both NF-BoT-IoT-source study-population
directions (`→ NF-ToN-IoT`, `→ NF-CIC2018`) remain full passes under the corrected data — the
6-direction study population is unchanged. See `Phase 1/07_CHANGELOG.md`, 6 Sep, for the full
before/after diff.

| Fact | Value |
|---|---|
| Datasets tested | **8** |
| Valid transfer directions measured | **50** (56 ordered pairs − 6 same-capture) |
| Pairs transferring in **both** directions | **0 of 25** — structural, see `08` §2.4 |
| Pass under tree models | 9 |
| Pass under the neural network | 7 |
| **Study population — pass under both** | **6** |
| Failure mechanisms | **12 / 18 / 11** (no benign class · concept inversion · calibration) |
| Approved scope | **Option B** — transfer-panel study · scope + revised population signed off **24 Aug** |
| Model families in Phase 1 | **3** — DecisionTree, Keras MLP, logistic regression |

⚠️ **Next gate: GATE 2**, end of week 3 (13 Sep), owner Member B. Re-runs the matrix with the model
families the plan actually specifies. **Nothing in Phase 2 starts until it reports.**

✅ **Guide signed off 24 Aug** on the 6-direction population, the dataset correction, the IoT→IoT
framing, and the third model family. Scope is settled.

### Open corrections in flight

| Item | Status |
|---|---|
| NF-BoT-IoT source pool is only 12,806 rows / 777 benign | ✅ **RESOLVED 6 Sep** — re-sampled to 45,270 rows / 12,084 benign (26.69%), all 4 acceptance criteria pass. See `Phase 1/07_CHANGELOG.md`. |
| Bot-IoT source pool has **101** distinct benign rows | pre-register a source-adequacy threshold before Gate 2 |
| `04_RESULTS.md` carries pre-correction figures | refresh to v2.0; **do not cite it meanwhile** |
| 65 GB cleanup written but **not yet executed** | run only *after* the v2.1 re-sample |

---

## Document map

| File | Contents |
|---|---|
| `00_INDEX.md` | This file — status board and map |
| `01_DATA_INVENTORY.md` | What is on disk, what downloaded, what did not, exact row counts |
| `02_SCHEMAS_AND_ALIGNMENT.md` | Full schemas of every file family, the aligned feature space, exclusion lists |
| `03_METHODOLOGY.md` | What tests were run for Gate 1 and why each one was chosen |
| `04_RESULTS.md` | Every number produced, v1 and v2 |
| `05_VERDICT_AND_DECISION.md` | Gate 1 verdict, the three options, the recommendation, alternate datasets |
| `06_PREPROCESSING_CONTRACT.md` | The rules every later phase must follow. Binding. |
| `07_CHANGELOG.md` | Running log of what changed when. Append, never rewrite. |
| `../PROJECT_STATUS.html` | **Live project status — phases, gates, population, risks, this week. Open this first.** |
| `../../implementation_plan.md` | **Plan of record.** Version lives in that file's own header. v1.0 is archived and must not be built from. |
| `11_CORRECTION_AND_FAILURE_DIAGNOSIS.md` | **CURRENT. Dataset correction (v2.0), population = 6, and why each failure happened.** |
| `_archive/` | Superseded material — old evidence pages, dead docs, exploratory scripts. **Nothing here is current.** See `../CLEANUP_PLAN.md`. |
| `10_GATE2_PROBE.md` | **Gate 2 probe: only 5 of 9 directions survive both model families. Read with `09`.** |
| `09_OPTION_B_SCOPE.md` | **The approved design. Binding scope for Phases 1–5. READ BEFORE PHASE 1.** |
| `08_GUIDE_BRIEFING.md` | **Plain-language brief for the guide meeting: 3 options, datasets to use, why each failed. START HERE for a review meeting.** |
| `evidence/transfer_matrix_v2.html` | **All 50 directions on v2.0 data, RF / DT / NN. The full matrix.** |
| `evidence/failure_diagnosis.html` | **Current evidence page — corrected matrix + the four diagnostic tests.** |
| `frozen/MANIFEST.json` | **v2.1-2026-09-06, verified** — the versioned aligned dataset deliverable, updated by Phase 1 Task B (D1)'s NF-BoT-IoT resample. The original Phase 0 deliverable, v2.0-2026-08-23, is preserved at `MANIFEST.v2.0.bak.json`. v1.0 is withdrawn. |
| `evidence/guide_briefing.html` | **Printable one-pager of `08`. Open in a browser for the meeting.** |
| `scripts/edi_data.py` | ⚠️ **DO NOT IMPORT.** Predates the 8-dataset / 23-shard path and the v2.0 freeze. **Read `frozen/` directly instead** — it already has every rule applied. Scheduled for rename to `edi_data_v1_superseded.py`. |
| `scripts/` | The Python that produced every number in `04` |

---

## New to the project?

Read `../../CLAUDE.md` first — reading order, the binding rules, and the documentation conventions.
Then `../PHASE0_TEAM_REFERENCE.md` for what Phase 0 established (self-contained, with a glossary),
and `../PROJECT_STATUS.html` for where everything currently stands. Then come back here.

*(`TEAMMATE_INSTRUCTIONS.md` was retired 7 Sep 2026 — written for a team that does not exist, and its
content is now owned by the files above. See `../_archive/README.md`.)*

---

## Reading order for someone new to the project

0. `09` — the approved scope; this is what the project is now
0a. `11` — the dataset correction and the failure diagnosis (supersedes `10`'s figures)
0b. `08` — if you are the guide or a reviewer, read this alone; it is self-contained
1. `01` — understand what data actually exists
2. `05` — the verdict and what it means (read this before `04`)
3. `04` — the numbers behind the verdict
4. `06` — the rules to follow when you write code

Members B, C and D can skip `03` on a first pass. **Nobody may skip `06`.**

---

## Warnings for anyone building on this

- **Cite v3 figures only.** v1 used an unrepresentative 21,601-row Bot-IoT stand-in; v2 deduplicated
  the cross-network target, which distorts every figure in proportion to the target's duplicate rate
  (up to −0.31). Both are retained for the audit trail in `04`'s appendix and `07`.
- **Never deduplicate a cross-network target.** See `06` Rule 3b. This is the single easiest way to
  produce numbers that look better than reality.
- **Domain AUC ≈ 1.0 is not disqualifying.** Both dataset pairs sit at ≈ 0.999; one transfers usefully
  and one inverts. It measures covariate shift, not transferability.
- Raw accuracy is meaningless on both datasets. A model that always predicts "attack" scores 99.94%
  accuracy on Bot-IoT. Report macro-F1 or balanced accuracy **alongside the trivial baseline**, always.
- Do not split Bot-IoT by file. Do not split TON_IoT by shard. See `06`.
- **Screen any new dataset pair with `06` Rule 9 before committing to it.** A per-feature AUC
  comparison costs minutes and correctly predicted all three pairing outcomes.

---

## History of this status board

Preserved for the audit trail. **Every statement in this section is superseded** — the current
position is at the top of this document. Full detail in `07_CHANGELOG.md`.

- **16 Aug — Gate 1, v3:** "PARTIAL PASS. One transfer direction works out of eight tested."
  Superseded: the matrix grew to 8 datasets and 50 directions.
- **18 Aug — two-way closed:** "Eight datasets, 15 pairings, 50 valid directions. Zero two-way pairs.
  Nine one-way passes." The zero-two-way result still stands; the pairing count was later stated
  correctly as 25 valid pairs of 28.
- **23 Aug — Option B approved:** scoped as a study "over all **nine** working directions."
  Superseded by the Gate 2 probe.
- **23 Aug — Gate 2 probe:** "only **5** of the 9 directions survive both model families."
  Superseded within the day by the dataset correction.
- **23 Aug — dataset correction:** the v1.0 TON_IoT freeze violated Rule 2 (2 of 23 shards + the
  Kaggle derivative; benign fraction overstated 3.7×). Rebuilt as v2.0, matrix re-measured,
  **population 6**. Superseded by the 6 Sep entry below re: what is live in `frozen/` today.
- **6 Sep — status board corrected:** `frozen/` had already moved to a live v2.1-2026-09-06 (Phase 1
  Task B / D1's NF-BoT-IoT resample) while this file still claimed v2.0. The live v2.1 was itself
  from a buggy intermediate script run (attack rows pre-sampled before dedup, undercounting distinct
  rows at 9,657 against the true full-population figure of 33,186) and was never logged as complete.
  Status board rewritten to state this; v2.0 backup files exist and nothing is lost. Superseded
  within hours by the entry below.
- **6 Sep — D1 verified:** the corrected full-population-dedup script was re-run and passed all 4
  acceptance criteria. `frozen/` is genuinely v2.1-2026-09-06 now: NF-BoT-IoT's source pool is
  45,270 rows (12,084 benign, 26.69%), the other 7 sources and all 8 targets are untouched, and the
  6-direction study population is unchanged under the corrected data. This is the current position.
  See `Phase 1/07_CHANGELOG.md`.
