# 09 — Option B Scope (approved design)

> **⚠️ Amended 23 Aug (late).** The 9-direction population scoped in this document is **6** after the
> dataset correction and model-family check in `11_CORRECTION_AND_FAILURE_DIAGNOSIS.md`. A third model
> family — **logistic regression** — is added to Phase 1 on the evidence in `11` §7. Both conditions in
> §2 stand unchanged; Condition 1 (Gate 2) is what produced the revision.

**Decision date:** 23 Aug 2026
**Decided by:** project guide
**Decision:** **Option B — the transfer-panel study.** Options A and C are closed.
**Runway:** 23 Aug → first week of December 2026 ≈ **14 weeks**. The plan's Phases 1–5 occupy
10 weeks, leaving ~4 weeks of buffer. Timeline is not the binding constraint.

---

## 1. What Option B is, precisely

Study **all nine working transfer directions** and ask not just *"does compression widen the
generalization gap"* but *"does it widen the gap differently depending on why the transfer worked in
the first place."* That second question is the reason this is a stronger research contribution than
Option A, and it is the question the paper must be built around.

**Nine directions, but only six training runs.** Directions share sources, and evaluation is
inference-only. This is what makes B affordable.

| Source (train here) | Targets it is evaluated on |
|---|---|
| **Bot-IoT** | IoT-23, TON_IoT |
| **UNSW-NB15** | NF-CIC2018, NF-ToN-IoT |
| **NF-BoT-IoT** | NF-ToN-IoT, NF-CIC2018 |
| **IoT-23** | NF-CIC2018 |
| **NF-ToN-IoT** | NF-CIC2018 |
| **TON_IoT** | NF-CIC2018 |

**6 sources · 4 distinct targets · 9 directions.** Each source also needs its own same-network
held-out split, since the generalization gap is `same − cross`.

---

## 2. Two conditions Option B must satisfy

Neither is about the timeline. Both must be resolved before Phase 2 is scoped.

### Condition 1 — the nine directions were established with RandomForest and DecisionTree. The plan's model families are DecisionTree and a small neural network.

**Nobody has verified that a neural network passes the same nine directions.** Phase 0 used RF as the
"strong learner" throwaway; `implementation_plan.md` Phase 1 specifies "a decision tree and a small
neural network." These are different function classes with different inductive biases, and four of the
nine passes are already model-family-specific under RF/DT alone:

| Direction | Passes with |
|---|---|
| UNSW-NB15 → NF-CIC2018 | RF only |
| TON_IoT → NF-CIC2018 | RF only |
| IoT-23 → NF-CIC2018 | DT only |
| The other six | both |

If three of nine already split on RF-vs-DT, an MLP will not silently reproduce all nine.

**Required: a Phase 1 revalidation gate (Gate 2).** Re-run the 9-direction matrix with the actual
Phase 1 model families — DT and the small NN, 5 seeds, same trivial-baseline and ROC-AUC discipline
from `06` Rule 6 — **before** the compression zoo is scoped. Whatever set of directions survives
*that* is the study population.

- **Cost:** ~3 days. Training code is already written; only the model constructor changes.
- **Why it matters:** if the NN passes only five directions, you learn it in week 3 with time to
  adapt, instead of in week 8 with a compression zoo built for a matrix that does not exist.
- **This is itself a result.** "Which transfers survive depends on model family, before any
  compression is applied" is a finding worth a paragraph regardless of the outcome.

### Condition 2 — five of the nine directions target NF-CSE-CIC-IDS2018, which is 88% benign.

A cautious model that predicts "benign" almost everywhere scores 0.4681 macro-F1 on that target for
free. Real transfer clears it, and all five were verified genuine against an oracle-inverted upper
bound — **but the concentration is the problem, not the individual results.** If compression makes
models more conservative (it generally does), performance on an 88%-benign target could *improve*
under compression for reasons that have nothing to do with generalization. Five of nine directions
moving together for a shared artifactual reason would corrupt the headline curve.

**Required: stratified reporting, pre-registered before Phase 3 runs.** Split the nine directions into
two panels and report the gap-vs-compression curve for each separately:

| Panel | Directions | Targets | Benign % |
|---|---|---|---|
| **Panel 1 — IoT targets** | 4 | IoT-23, TON_IoT, NF-ToN-IoT | 11.7 – 36.0% |
| **Panel 2 — benign-heavy target** | 5 | NF-CIC2018 | 88.0% |

Panel 1 carries the headline claim. Panel 2 is the robustness check. If the two panels agree, the
finding is strong and the concern is answered on the page. If they disagree, *that divergence is the
most interesting result in the project* — it would show that measured compression robustness depends
on target class balance, which is a genuine methodological contribution.

**Decide the panel split now, in writing, before seeing the compression results.** Choosing it
afterwards is not a defensible analysis.

---

## 3. Scale — what Option B actually costs in compute

| Quantity | Count |
|---|---|
| Sources to train on | 6 |
| Model families | 2 (DT, small NN) |
| Seeds | 5 for the NN, 3 for DT |
| Compression variants per base model | ~8 (fp32, int8 PTQ, QAT-int8, pruning 20/40/60/80%) |
| **Trained artifacts (NN, incl. QAT + pruning retraining)** | ≈ 6 × 5 × 5 ≈ **150 training runs** |
| **Evaluation passes** | ≈ 6 × 2 × 8 × (1 same + 1–2 cross) ≈ **300**, inference-only, cheap |

**Roughly 6× Option A, not 9×** — because directions share sources and evaluation is free.
Dominated by QAT and pruning *retraining*, not by the transfer evaluation. On a laptop with the small
NN and ~250k-row training sets this is an overnight job, not a multi-week one. **Automate the sweep as
a single script driven by a config file.** Do not run 150 training runs by hand.

---

## 4. Consequences for `implementation_plan.md`

The plan was written assuming a symmetric two-dataset design. These clauses are now wrong and must be
amended, not quietly ignored:

| Plan text | Status | Replacement |
|---|---|---|
| Phase 1: "both directions (TON_IoT→Bot-IoT and Bot-IoT→TON_IoT)" | ❌ dead | 9 one-way directions from 6 sources |
| Phase 1 deliverable: "the uncompressed 2×2 result tables" | ❌ dead | 9-row uncompressed transfer table + 6 same-network references |
| Phase 3: "the generalization gap ... both directions" | ❌ dead | gap per direction, reported in two panels (§2) |
| Guiding principle 3: "in both transfer directions" | ❌ dead | "across all directions in the panel" |
| Phase 0 scope: "TON_IoT and Bot-IoT" | ⚠️ expanded | 8 datasets acquired; 6 used as sources, 4 as targets |
| Everything in Phases 2, 4, 5 | ✅ unaffected | — |

**Phase 4 (Pi) note:** deploying every variant from a 6-source zoo is more than the plan assumed.
The plan's own risk register already covers this — deploy the endpoint models (fp32 and
most-compressed) for all 6 sources, plus the full sweep for the 2–3 directions carrying the headline
claim. That secures real hardware numbers without a 150-model deployment.

---

## 5. Calendar — 23 Aug to 1 Dec

| Weeks | Dates | Phase | Owner |
|---|---|---|---|
| 1 | 25–31 Aug | Close Phase 0: run `edi_data.py` over all 23 TON_IoT shards + 4 Bot-IoT files; emit versioned aligned datasets for all 6 sources and 4 targets | A |
| 2–3 | 1–14 Sep | **Phase 1 + Gate 2** — DT and small NN; revalidate the 9-direction matrix; fix the study population | B |
| 4–6 | 15 Sep – 5 Oct | Phase 2 — compression sweep, model zoo, size/FLOPs accounting | C |
| 7–8 | 6–19 Oct | Phase 3 — cross-eval of every variant; gap-vs-compression curves, **both panels**; which-survives map | B + C |
| 9–10 | 20 Oct – 2 Nov | Phase 4 — Pi deployment, latency/memory/power, dashboard on the Pi | D |
| 11–13 | 3–23 Nov | Phase 5 — decision rule, paper draft, demo rehearsal | D lead, all |
| 14 | 24 Nov – 1 Dec | Buffer + submission | all |

**Member D starts Pi procurement and imaging in week 1, in parallel.** It must be working before
week 9 and it is the single item with an external dependency (hardware delivery).

---

## 6. What the paper claims under Option B

Option A would have claimed: *compression widens the cross-network generalization gap.*
Option B claims that **and**:

1. **The effect is not uniform across transfer types.** Some transfers survive compression; others
   collapse. (The "which-survives" map, now with nine directions instead of one.)
2. **Which transfers work at all is model-family dependent, before compression enters the picture**
   (from Gate 2, §2 Condition 1).
3. **Measured compression robustness may depend on the target's class balance** (from the two-panel
   split, §2 Condition 2) — a methodological warning for how the field benchmarks this.
4. All five Phase 0 findings in `08` §5 carry over unchanged, including the exhaustive
   zero-two-way result over 50 directions.

Claims 2 and 3 do not exist in Option A. They are the return on the guide's decision.

---

## 7. Immediate action items

| # | Action | Owner | Due |
|---|---|---|---|
| 1 | Amend `implementation_plan.md` per §4 — do not leave "both directions" in the plan of record | A | week 1 |
| 2 | Produce versioned aligned datasets for all 6 sources + 4 targets via `edi_data.py` | A | week 1 |
| 3 | Write the panel split (§2 Condition 2) into the plan **before** any compression result exists | B | week 1 |
| 4 | Build Phase 1 harness for 9 one-way directions; add the NN family | B | week 2 |
| 5 | **Gate 2:** revalidate the matrix with DT + NN; freeze the study population | B | end week 3 |
| 6 | Do not scope the compression zoo until Gate 2 reports | C | blocked on 5 |
| 7 | Pi procurement and imaging | D | week 1 start, ready by week 9 |
