# 01 — Response to the Phase 1 Improvement Backlog

**Date:** 24 August 2026 · Week 1, Day 1
**Responds to:** `01_IMPROVEMENT_BACKLOG.md` (external review pass)
**Author:** Member A
**Status:** binding once the items marked ACCEPTED are reflected in `06` and the plan.

Every checkable claim in the backlog was re-verified against `frozen/MANIFEST.json` v2.0,
`results_matrix_v2.json`, and a live directory listing before this response was written. Verdicts
below are **ACCEPTED**, **ACCEPTED WITH CORRECTION**, **MODIFIED**, or **REJECTED**.

---

## 1. Verdict summary

| § | Item | Verdict |
|---|---|---|
| 1.1 | Source class starvation undocumented | **ACCEPTED** — the most important finding in the review |
| 1.2 | MLP(128,64,32) cannot train on NF-BoT-IoT (1.10 samples/param) | **ACCEPTED** |
| 1.3 | Rule 11 oversampling is an sklearn workaround | **ACCEPTED** |
| 1.4 | Threshold policy unspecified | **ACCEPTED** |
| 1.5 | Scope the calibration sub-experiment | **ACCEPTED** |
| 1.6 | Gate 2 bar quietly loosened 2-of-2 → 2-of-3 | **ACCEPTED** |
| 1.7 | Same-vs-cross compares differently-processed sets | **ACCEPTED** (document only) |
| 2.1 | Build a benign-enriched NF-BoT-IoT source pool | **ACCEPTED** |
| 2.2 | Bot-IoT cannot be fixed the same way | **ACCEPTED** — and do not spend a download attempt |
| 2.3 | Verify frozen hashes | **ACCEPTED** |
| 2.4 | `edi_data.py` contradiction | **ACCEPTED** — fixed today |
| 2.5 | Refresh `04_RESULTS.md` | **ACCEPTED** |
| **3.1** | **Resolution claim wrong by ~9×** | **ACCEPTED WITH CORRECTION — the diagnosis is right, the replacement number is ~5× too pessimistic. See §2.** |
| 3.2 | Harness must emit unaggregated per-seed output | **ACCEPTED** |
| 3.3 | Pre-register the source-prior stratum | **ACCEPTED** — including the criticism of my own panel rationale |
| 3.4 | Declare the analysis descriptive | **ACCEPTED** |
| 3.5 | Per-cell seed spread as a hard column | **ACCEPTED** |
| 4.1 | The 24 Aug cleanup never executed | **ACCEPTED** — confirmed. Logged as error #8. |
| 4.2 | `00_INDEX` contradicts itself | **ACCEPTED** — fixed today |
| 4.3 | Stale lines in plan v2.1 | **ACCEPTED** — all three confirmed, fixed today (v2.2) |
| 4.4 | `Phase 1/` empty | **ACCEPTED** — scaffolded today |
| 4.5 | Root clutter | **ACCEPTED** (already in the cleanup script) |
| 4.6 | Retire Rule 9 rather than rework it | **ACCEPTED** |
| 5.1 | Guide still believes nine | **ACCEPTED** — top of the list, unchanged |
| 5.2 | IoT→IoT framing | **ACCEPTED** |
| 5.3 | Pre-register the `NF-BoT-IoT → NF-UNSW` decision rule | **ACCEPTED** |
| 5.4 | Rule 7 orphaned | **ACCEPTED** — mark dormant |
| 5.5 | Start related work in week 1 | **MODIFIED** — see §4 |
| 6.1–6.4 | Pi items | **ACCEPTED** |
| **D1** | Re-sample NF-BoT-IoT, freeze v2.1 | **ACCEPTED** |
| **D2** | Add source class prior to the pre-registration | **ACCEPTED** |
| **D3** | Source-adequacy threshold as a third stratum | **ACCEPTED WITH CORRECTION** — see §3 |

**Nothing in the backlog is rejected outright.** One headline number is corrected, two items are
modified in scope.

---

## 2. §3.1 — the resolution claim. Both numbers are wrong.

This is the review's most consequential technical claim and it deserves a precise answer.

### 2.1 The diagnosis is correct and I concede it

`PHASE0_TEAM_REFERENCE.md` §3.3 said bootstrap CI widths of 0.004–0.006 mean "a compression effect
above ~0.01 macro-F1 is detectable." **That inference is invalid.** A bootstrap CI resamples the
*target* with the trained model held fixed. It measures target sampling noise and says nothing about
variance across independently trained models — which is the variance a compression comparison is
actually exposed to. The review is right that I conflated two different quantities, and right that
Phase 3 was about to be designed against the wrong one.

### 2.2 The replacement number is inflated by using the wrong population

The review computes its MDE from **sd = 0.0522**, described as "cross-network, mean." That figure is
the mean seed-to-seed standard deviation across **all 50 valid directions** — a set dominated by
directions that fail catastrophically, where the model is unstable precisely *because* it has no
usable signal. Those directions are not in the study.

Measured on the **6 directions Phase 3 will actually run**:

| Direction | NN seed std |
|---|---|
| NF-ToN-IoT → NF-CIC2018 | 0.0237 |
| UNSW-NB15 → NF-ToN-IoT | 0.0186 |
| NF-BoT-IoT → NF-ToN-IoT | 0.0123 |
| NF-BoT-IoT → NF-CIC2018 | 0.0073 |
| Bot-IoT → TON_IoT | 0.0020 |
| Bot-IoT → IoT-23 | 0.0001 |
| **mean** | **0.0107** |
| **worst** | **0.0237** |

Recomputing the review's own MDE formula (unpaired two-sample, 80% power, α = 0.05):

| sd used | n | MDE |
|---|---|---|
| 0.0522 — all 50 directions (**review's figure**) | 5 | **0.0924** |
| **0.0107 — the 6 study directions** | 5 | **0.0189** |
| 0.0107 | 10 | **0.0134** |
| 0.0237 — worst study direction | 5 | 0.0420 |

**The honest number is ≈0.019 at 5 seeds, ≈0.013 at 10, and lower again under a paired design.**
Not 0.01, and not 0.09.

### 2.3 What this changes, and what it does not

**It does not rescue the original claim.** ~0.019 is roughly twice 0.01, so the reference document is
still wrong and still has to be corrected.

**It does change the severity.** The review says "if the real resolution is 0.09, most of that curve is
noise for the MLP" and lists Phase 3 as built on sand. At ~0.019 — falling to ~0.013 with 10 seeds and
lower with pairing — a gap-vs-compression curve over a 0.25–0.30 generalization gap has adequate
resolution. **Phase 3's design is sound; its stated precision was overclaimed.**

**Both remedies are adopted regardless**, because they are correct on their own merits:

1. **NN seeds raised from ≥5 to 10.** Cost is seconds. Accepted.
2. **Paired design** — every compression variant derived from the same base model per seed, reporting
   `gap(compressed_s) − gap(fp32_s)` per seed. Accepted, and it becomes a hard requirement on the
   harness (§3.2).
3. **Correct the reference document** to state ≈0.019 at n=5 and ≈0.013 at n=10, with the
   bootstrap-CI-vs-model-variance distinction spelled out so the error is not repeated.

**Lesson recorded:** the review's arithmetic was right and its input was wrong. Mine was the reverse.
Both failures came from quoting a summary statistic without asking which population it was computed
over. That belongs in `06`.

---

## 3. §3.3 and D3 — source prior. Conceding my own rationale.

The review attacks the stated justification for the Panel 1 / Panel 2 split, and it is right to.

My rationale was: *"compression makes models more conservative, and a conservative model is
over-rewarded on an 88%-benign target."* The review's counter:

> "'conservative' has no fixed direction. It means *drift toward the training prior*. A compressed
> Bot-IoT model (99.93% attack) drifts toward **attack-everywhere** — punished on NF-CIC2018,
> rewarded on TON_IoT. That is the opposite of the assumed mechanism."

**That is correct and it invalidates my stated reason for the split.** Drift is toward the *source*
prior, not toward benign. With source priors in Panel 1 spanning **0.067% to 54.70%** benign, the
direction of drift is not even constant within a single panel.

**Verified source priors:**

| Source | Pool rows | Distinct benign | Benign % |
|---|---|---|---|
| Bot-IoT | 150,000 | **101** | 0.067% |
| NF-BoT-IoT | 12,806 | 777 | 6.07% |
| NF-ToN-IoT | 88,846 | 18,616 | 20.95% |
| UNSW-NB15 | 124,368 | 68,034 | 54.70% |

**Resolution, exactly as the review proposes:**

- **Keep the target-balance split unchanged.** It was pre-registered; removing it after the fact would
  be indefensible regardless of whether its stated rationale was sound. Its *justification* is
  restated: it controls a real confound (target class balance), just not via the mechanism I claimed.
- **Add source benign fraction as a second pre-registered stratum, this week, before any compression
  number exists.**
- **Add a source-adequacy threshold** as D3 proposes, fixed before Gate 2 runs.

**Correction to D3.** The review suggests "≥1,000 distinct minority-class rows," tagged (guessing).
A count alone is the wrong shape — 1,000 benign rows means something different in a 12,806-row pool
than in a 150,000-row one. **Use a two-part rule:** `distinct minority rows ≥ 500` **and**
`distinct minority rows ≥ 10 × model parameters^(1/2)` is over-engineered for a study of six
directions. Simpler and defensible: **≥500 distinct minority-class rows in the source pool**, recorded
with its date and rationale, chosen before results exist. Bot-IoT fails it at 101 and is reported as
the degenerate-source stratum — which is the point.

**This converts the project's largest hidden weakness into a stated research question:** *does
compression damage cross-network transfer more when the source's minority class is thin?* With
Bot-IoT at 101, NF-BoT-IoT at 777, and UNSW-NB15 at 68,034, the study already spans three orders of
magnitude on that axis. It is free.

---

## 4. Modified items

### §5.5 — related work in week 1: MODIFIED

The review proposes Member D drafts the related-work section in the weeks 2–8 gap. **Agreed in
principle, deferred to week 2.** Week 1 for D is the Pi acceptance test, which has a hard external
deadline (18 Oct) and is the only task with a dependency the team does not control. Adding a second
week-1 deliverable risks the one that cannot be recovered. Related work starts week 2.

### D3 — see §3 above.

---

## 5. What was fixed today

| Item | § | Action taken |
|---|---|---|
| `edi_data.py` contradiction | 2.4 | `00_INDEX` doc-map line changed from *"Import this — do not write your own"* to a do-not-import warning pointing at `frozen/`. Rename to `edi_data_v1_superseded.py` added to `cleanup_phase0.ps1`. |
| `00_INDEX` self-contradiction | 4.2 | Status board rewritten to state the current position **once**. Superseded banners moved to a "History of this status board" section at the bottom, preserved. |
| Stale plan lines | 4.3 | All three confirmed and fixed → **plan v2.2**: `v1.0` → `v2.0`; mechanisms `12/22/7` → `12/18/11` with the corrected third-bucket description; week-2 calendar `2 families` → `3 families`. |
| Cleanup never executed | 4.1 | Correction entry appended to `Phase 0/07_CHANGELOG.md` as **error #8**. Cleanup deliberately still not run — see §6. |
| `Phase 1/` empty | 4.4 | Scaffolded: `00_INDEX.md`, `07_CHANGELOG.md`, `evidence/`, `scripts/`, `models/`. |

---

## 6. Sequencing — the one thing the review gets exactly right and must not be lost

> "**Do not delete `NF-BoT-IoT-v2` raw until §2.1 is complete.** It is the input."

The cleanup script deletes 65 GB and was written before the re-sampling decision existed. Running it
now in `-Execute` mode would not destroy the NF-BoT-IoT raw — it is on the KEEP list — but the
ordering must be explicit in the changelog so nobody reasons "the cleanup is overdue" and runs a
modified version.

**Order is fixed:** re-sample NF-BoT-IoT → freeze **v2.1** → re-run the 50-direction matrix → verify →
*then* clean up.

---

## 7. Open decisions requiring Member A + the guide

| # | Decision | Due |
|---|---|---|
| D1 | Re-sample NF-BoT-IoT, freeze v2.1, re-run the matrix | this week |
| D2 | Source class prior added to the pre-registration | this week, before any compression number |
| D3 | Source-adequacy threshold — **≥500 distinct minority rows**, per §3 | this week, before Gate 2 |
| 1.6 | Gate 2 criterion: restate as "DecisionTree **and** at least one smooth family", or keep 2-of-3 with an acknowledgement | this week |
| 5.1 | Guide conversation — population 6, the correction, framing, third family | this week |
| 5.3 | Pre-register the `NF-BoT-IoT → NF-UNSW` decision rule | before Gate 2 |
