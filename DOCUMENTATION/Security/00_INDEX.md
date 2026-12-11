# Security addition — Index

**Origin:** October 2026 mid-sem review — "add some sort of security part to the project in its
entirety." Recorded as `CLAUDE.md` Task G.
**Opened:** 5 November 2026 · **Data version:** `v2.1-2026-09-06`
**Inputs:** the existing Phase 2 zoo and the **unchanged** Phase 1 harness. **No new data, no retraining.**

> **This is not a new phase.** It is one extra evaluation axis that folds into the Phase 5 write-up.
> It lives here rather than under a phase directory because the threat model spans Phases 0–4 and
> belongs to none of them.

---

## Status

| Step | Task | Status |
|---|---|---|
| 0 | **Threat model** spanning Phases 0–4 | ✅ `01_THREAT_MODEL.md` |
| 1a | **Margin spec**, pre-registered | ✅ `02_MARGIN_SPEC.md` |
| 2 | Margin measurement + the ε=0 reproduction gate | ✅ **354/354 variants, 5,192 records, 6/6 acceptance criteria** |
| 3 | Evasion sweep | ✅ **354/354 variants, 19,234 records, 6/6 criteria.** Criterion 2 amended **twice** — see below |
| 1b | **Evasion spec**, pre-registered with predicted outcomes | ✅ `03_EVASION_SPEC.md` |
| — | **⏸ AWAITING REVIEW before step 4** | ⏸ **stop point** |
| 4 | Fold into the Phase 5 write-up | ⬜ next |

Continuation state for a fresh session: `CONTINUE_HERE.md`.

### ⚠️ The pre-registered evasion budget grid — FROZEN

**`[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`**

Derived by §6's rule from 372,736 pooled fp32 flows (36.2% unreachable, so the real rule applied
rather than the fallback). **This must not be re-derived after seeing evasion results.**

### Step 2 headlines — `scripts/results_margin_summary.md`

- **`ccp_alpha` destroys DecisionTree evasion-robustness.** On `Bot-IoT` cross-network the
  unreachable fraction falls **99.6% → 0.0%** (`d_unreach` −0.996, **66× its conservative floor**).
  An essentially un-evadable model becomes fully evadable at a median budget of ε ≈ 2.9. **This is
  the pre-registered primary hypothesis, confirmed.**
- **11 of 84 primary cells established** under the conservative floor: 10 weakenings (8
  DecisionTree, 2 MLP), 1 strengthening.
- **⚠️ But the gap runs the WRONG way.** All 3 established `d_unreach_gap` cells are **positive** —
  compression weakened these models **more on their own network** than on the unseen one. **The
  project's cross-network pattern does not reproduce in the evasion domain.** Phase 3's penalty is
  about discrimination on natural traffic; this is about adversarial reachability. Different failure
  modes.
- **The family you would deploy is the least robust.** fp32 unreachable by family:
  LogisticRegression **71.5%**, DecisionTree 52.8%, MLP **28.3–28.5%** — the MLP is the most evadable
  before any compression, and Phase 4 measured it ~33× faster per flow.
- **A spec extension was required and logged:** §5.3 paired on `median_eps`, which is undefined
  exactly where the effect is largest (7 of 446 established). `d_unreach` pairs on
  `frac_unreachable` instead — **42 of 528 established.**

---

### Step 3 headlines — `scripts/results_evasion_summary.md`

- **`ccp_alpha` makes a DecisionTree totally evadable.** On `Bot-IoT` cross-network the
  attacker-optimal evasion rate goes **0.4% → 100.0%** (`d_evade` +0.996, ~**2000×** its
  conservative floor). **12 of 84 paired cells established: 9 easier to evade, 3 harder; 11 of 12
  are DecisionTree.**
- **Compression does not uniformly weaken robustness.** Three established cells go the other way —
  `ccp` 0.8 on `NF-BoT-IoT` cross-network drops evasion **75.9% → 15.6%**. Compression reshapes the
  decision boundary; which direction that helps is direction-dependent. Reporting only the
  weakenings would be selective.
- **The two independent measurements AGREE.** `d_evade_gap`: 4 of 36 established, **all negative**;
  margin `d_unreach_gap`: 3 of 36, **all positive**. Opposite sign conventions, same conclusion —
  **7 of 7 established gap cells say compression weakened the model more on its OWN network.**
  **The project's cross-network pattern does not reproduce adversarially; it reverses.**
- **⚠️ Criterion 2 is unsatisfiable in any bound form, and that is itself a finding.** The two
  budget grids are **disjoint** and flipping is **non-monotonic (39.9% of curves)**, so each finite
  grid yields an **incomparable lower bound**. Two reasonable grids disagree by up to **0.60** on
  the same cell. **Any single-grid evasion rate on a non-monotonic model is a grid-dependent lower
  bound** — a methodology contribution for the paper.
- **Adaptivity matters far more than predicted.** The 16-query stronger attacker (which *exceeds*
  the threat model, and is labelled as such) gains **+0.391 mean, +0.743 max** — roughly doubling
  evasion success. The no-feedback headline is therefore a genuinely conservative floor.
- **A pre-registered prediction was wrong on sign.** §7 predicted `d_evade_gap` positive; it is
  negative. The substance was right, but the margin convention was carried across to a metric with
  the opposite one — the exact trap `03_EVASION_SPEC.md` §4.3 warns about. Recorded as
  wrong-on-sign, right-on-substance, not quietly reinterpreted.

---

## The ordering, and why it is 1 → 3 → 2

Options offered were (1) threat model, (2) evasion experiment, (3) decision-margin analysis,
(4) Pi artifact/extraction security. **Scope agreed: 1, 3, 2** — option 4 is acknowledged in
`01_THREAT_MODEL.md` §6 as out of scope with a stated reason, not omitted.

The margin analysis runs **before** the evasion experiment because:

1. **It calibrates the evasion budget grid.** Sweeping a budget ε *is* measuring distance to the
   boundary — the evasion curve is the cumulative distribution of margins. Measuring margins first
   makes the later grid derived rather than guessed.
2. **It front-loads the defensible deliverable.** Margin analysis simulates no attack, so it is
   immune to the "your attack is unrealistic" criticism. Threat model + margins is a complete
   security contribution on its own if the sweep is not reached.
3. **Precedent in this project.** Exactly what the Phase 1 MDE pilot did for Phase 3 — measure the
   resolution first, design the experiment against it.

**The safeguard that makes it legitimate:** `02_MARGIN_SPEC.md` §6 pre-registers the **rule** for
deriving the budget grid, not the numbers, and requires the full margin distribution to be published
regardless of outcome.

---

## The one-paragraph version

Three of the project's six features — `duration`, `src_bytes`, `src_pkts` — are controllable by an
attacker, and **only upward**; the other three are the victim's responses or the attack's own
transport. That makes the manipulation space a 3-dimensional upward cone, small enough to enumerate
and defend. The margin analysis measures how far into that cone a flow must travel before the model
calls it benign, and asks whether compression shortens that distance — and whether it shortens it
more on a network the model has never seen.

---

## Non-negotiables

1. **Black-box, no feedback, as the primary setting.** Perturbations come from the cone, never from
   the model. (The margin *search* queries the model, but that is us measuring geometry, not the
   adversary acting — `02_MARGIN_SPEC.md` §4.4.)
2. **Attack rows only**, inside the cone, with the consistency constraints **asserted in code**.
3. **Rule 6 unchanged** — macro-F1, trivial baseline and ROC-AUC together. A threshold-only effect is
   a calibration effect and is labelled as one.
4. **Per-cell floors, primary and conservative.** With n=3 the true sd can be 6.3× the estimate; this
   correction overturned a Phase 3 headline on 4 Nov and must not be regressed.
5. **Nothing written into `frozen/`.** Perturbed rows are derived and in-memory. **Rule 3b holds —
   target pools are never deduplicated.**
6. **`harness.py` stays byte-identical**, as in Phases 2 and 3.
7. **Figures are generated** from `results_*.json`, never typed.
8. **A null is a pre-registered outcome**, not a failure.

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `CONTINUE_HERE.md` | Session-continuation state. Working scaffolding, not a project record |
| `01_THREAT_MODEL.md` | **Binding.** Adversary, the feasible cone, what each phase does and does not guarantee |
| `02_MARGIN_SPEC.md` | **Binding, pre-registered.** Design, metrics, acceptance criteria, and the budget-grid rule |
| `03_EVASION_SPEC.md` | **Binding, pre-registered.** The attack, the frozen grid, metrics, acceptance criteria and predicted evasion rates |
| `07_CHANGELOG.md` | Append-only. Newest at the top. Never rewrite |
| `scripts/` | Perturbation module, driver, analysis, verification, and every `results_*.json` beside them |
| `evidence/` | HTML pages for anything shown to the guide |
