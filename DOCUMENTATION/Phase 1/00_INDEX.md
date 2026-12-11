# Phase 1 — Index

**Phase:** 1 — Baseline models + Gate 2
**Weeks:** 1–3 (24 Aug – 13 Sep 2026) · **Owner:** Member B
**Plan of record:** `../../implementation_plan.md` §5 *(version lives in that file's own header)*
**Data:** `../Phase 0/frozen/` — **v2.1-2026-09-06, verified** (NF-BoT-IoT resample, D1 complete 6 Sep)

---

## Status

Ordered by dependency, not document order. Sourced from `implementation_plan.md` §5,
`03_D1_SPEC.md`, `02_REVIEW_RESPONSE.md` (D1–D3, items 1.6/5.1/5.3), and `PI_SETUP.md` §6.

| # | Task | Status |
|---|---|---|
| 1 | Task A — baseline check: verify frozen parquets reproduce `results_matrix_v2.json` on this machine | ✅ 6 Sep — `baseline_check.py` / `results_baseline_check.json`; RF drift vs v2.0 found (sklearn version effect), no verdict changed. See `07_CHANGELOG.md`. |
| 2 | Task B / D1 — re-sample NF-BoT-IoT → freeze **v2.1** → re-run the 50-direction matrix | ✅ 6 Sep — all 4 criteria pass. Pool: 45,270 rows, 12,084 benign (26.69%), 33,186 distinct attack. Both NF-BoT-IoT-source study-population directions (→NF-ToN-IoT, →NF-CIC2018) remain `BOTH` passes. See `07_CHANGELOG.md`. |
| 3 | D2 — pre-register source class prior as a stratum, into `06` | ✅ 6 Sep — added as Rule 12b, with verified priors table. See `07_CHANGELOG.md`. |
| 4 | D3 — pre-register source-adequacy threshold (≥500 distinct minority rows), into `06` | ✅ 6 Sep — added as Rule 12c. Bot-IoT fails it at 101 — reported as the degenerate-source stratum by design. |
| 5 | Gate 2 criterion restatement (item 1.6) — "DecisionTree **and** ≥1 smooth family" vs. keep 2-of-3 with acknowledgement | ✅ 6 Sep — restated as "DecisionTree AND ≥1 smooth family," closing the loophole where MLP+LR agreement alone could pass. See `implementation_plan.md` §Gate 2. |
| 6 | Pre-register the `NF-BoT-IoT → NF-UNSW` decision rule (item 5.3) | ✅ 6 Sep — admitted under the exact same criterion as everything else (no exception), assigned to Panel 2 if it qualifies (96% benign, closer to NF-CIC2018's regime than Panel 1's). See `implementation_plan.md` §Gate 2. |
| 7 | Guide briefing (item 5.1) — population is **4**, not 9 (moved 9 → 6 → 4; see row 15 and History below) | 📅 **Scheduled for the October mid-sem review**, where progress is briefed in one sitting — not an overdue item. Prepare the material; do not track this as a blocker. |
| 8 | Pi setup + 6-point acceptance test (`PI_SETUP.md` §6) | ⬜ **behind original week-1 target** (30 Aug); hard deadline 18 Oct, not yet critical |
| 9 | Task C — evaluation harness: unaggregated per-seed output contract, threshold policy (0.5 headline + ROC-AUC co-headline + source-calibrated secondary), paired-design support built in from day one | ✅ 6 Sep — `Phase 1/scripts/harness.py`. Sanity-checked against Task A's Bot-IoT→IoT-23 DT number (exact match). |
| 10 | Three model families × 4 sources (DecisionTree, Keras MLP, Logistic Regression) | ✅ 6 Sep — `train_phase1.py`, 396 unaggregated records in `results_phase1_matrix.json`. |
| 11 | MLP architecture sweep (≥3 sizes, incl. MLP(128,64,32)) — select on accuracy AND compressibility range | ✅ 6 Sep — 3 sizes swept (32,16 / 64,32 / 128,64,32). MLP(128,64,32) used as the smooth-family test model for Gate 2 (only large enough architecture for a measurable compression effect downstream). |
| 12 | 10 seeds for the NN; report spread, never mean alone | ✅ 6 Sep — 10 seeds × 3 architectures × 4 sources; std reported alongside every mean in `results_phase1_summary.json`. |
| 13 | Record same-network and cross-network performance for all candidate directions | ✅ 6 Sep — `harness.evaluate(..., same_network=True/False)`, both recorded per seed. |
| 14 | Which-family-passes-which-direction table (doubles as Gate 2's pre-compression evidence) | ✅ 6 Sep — `build_summary_table.py` → `results_phase1_summary.json`, per-cell seed spread as a hard column. |
| 15 | **GATE 2 — freeze the study population.** Pass: ≥4 directions clear `macro-F1 > baseline + 0.02` AND `ROC-AUC > 0.55` under DecisionTree AND ≥1 smooth family, ≥2 in Panel 1 | ✅ 6 Sep — **PASS, at the floor: 4 of 7 directions, 3 in Panel 1.** Population is now `Bot-IoT→IoT-23`, `Bot-IoT→TON_IoT`, `NF-BoT-IoT→NF-ToN-IoT` (Panel 1), `NF-ToN-IoT→NF-CIC2018` (Panel 2) — down from 6. `NF-BoT-IoT→NF-CIC2018` and `UNSW-NB15→NF-ToN-IoT` dropped; `NF-BoT-IoT→NF-UNSW` fails outright. **Full per-direction, per-family numbers: `Phase 1/scripts/results_gate2_table.md` (generated — this supersedes any hand-typed table).** See `07_CHANGELOG.md`. |

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `01_IMPROVEMENT_BACKLOG.md` | External review pass, 24 Aug |
| `02_REVIEW_RESPONSE.md` | **Per-item verdicts on the backlog. Binding where marked ACCEPTED.** |
| `03_D1_SPEC.md` | D1 spec + the four acceptance criteria. |
| `04_MLP_ARCHITECTURE_DECISION.md` | Why MLP(128,64,32) is the compression subject despite being the weakest transferer — and §6, the limitation that creates. |
| `05_PANEL2_DECISION.md` | Panel 2 demoted to a single descriptive observation (Option A). |
| `06_ENVIRONMENT_PROVENANCE.md` | **Which Keras actually trained these models** (Keras 2 via the shim) and the full executed stack. |
| `07_CHANGELOG.md` | Append-only. Newest at the top. Never rewrite. |
| `evidence/` | HTML pages for anything shown to the guide |
| `scripts/` | Every script + its `results_*.json` alongside it |
| `models/` | Trained artifacts, versioned |

---

## Non-negotiables carried into this phase

1. **Read `../Phase 0/frozen/` directly. Do not import `edi_data.py`** — it predates the current
   loading path.
2. **`../Phase 0/06_PREPROCESSING_CONTRACT.md` is binding.** Rule 11 was amended 24 Aug for
   the Keras path (`class_weight` in `fit()`, **not** row replication).
3. **The harness emits unaggregated per-seed output.** Aggregation happens in the analysis layer.
   Pairing cannot be retrofitted.
4. **Minimum detectable difference — measured, not assumed.** Piloted on real fp32→int8 conversions
   across all 4 frozen directions (7 Sep) — varies too widely by direction to state as one number
   here. Current per-direction figures: `Phase 1/scripts/results_mde_pilot.json`. Neither the old
   "~0.01" bootstrap figure nor the "~0.019/0.013" sklearn-probe figure is current — do not quote
   either, and do not restate the pilot's numbers here — they move when the pilot re-runs.
5. **Every table names its script, its seeds, and its data version.**
6. **Log mistakes with the same detail as successes.**

---

## History of this status board

Preserved for the audit trail. **Every statement in this section is superseded** — the current
position is row 15 above (and `07_CHANGELOG.md`'s Gate 2 entries). Verified 6 Sep against
`Phase 1/scripts/results_gate2_verdict.json`: `n_directions_passing: 4`.

- **24 Aug — row 7 opened as "population is 6, not 9":** carried in from Phase 0's Gate 2 probe
  (23 Aug), which found 6 of the original 9 candidate directions survived a change of model family.
  This was correct at the time it was written.
- **6 Sep — superseded by Gate 2 (row 15):** Phase 1's own Gate 2 run — the model families the plan
  actually specifies (DecisionTree, Keras MLP, logistic regression), on the corrected v2.1 data —
  found only **4** of those candidates clear the restated pass criterion. Row 7's "6, not 9" was left
  unedited after this and briefly stated a superseded number alongside row 15's correct "4" in the
  same document. Fixed here: row 7 now says 4. The guide still needs to hear the full trajectory
  (9 → 6 → 4), not just the final number — that's the point of keeping this history.
