# EDI — Project Context

Auto-loaded every session. This is the standing context for this project.

---

## At the start of every session — do this without being asked

1. Confirm you have loaded this file and say so.
2. **Verify Phase 0 is complete rather than assuming it.** Check `DOCUMENTATION/Phase 0/00_INDEX.md`,
   and confirm `DOCUMENTATION/Phase 0/frozen/` exists with a `MANIFEST.json`. Report the version it
   states and how many parquet files are present (expect **16**).
3. Read the four documents listed below.
4. Check `DOCUMENTATION/Phase 1/07_CHANGELOG.md` and `DOCUMENTATION/Phase 1/scripts/` to see what has
   already been done — **the previous session may have been killed by a power cut mid-task.** Do not
   assume a task is unstarted; look.
5. Report where the project actually stands, then propose the next step from "Current tasks" below.
6. **State your plan before writing anything.** Do not create files until I say go.

If I type only "begin", "continue", or similar, run this protocol.

---

## The project

**"Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems."**
Final-year academic project, deadline **first week of December 2026**.

Train an intrusion-detection model on one network dataset, test it on a *different* one, measure the
accuracy gap. Then compress the model (quantization, pruning) to run on a Raspberry Pi 3, and ask
whether compression costs disproportionately more on the network the model has never seen.

**Phase 0 is COMPLETE. Phase 1 is in progress.**

**This project is mine alone.** Older documents refer to "Member A / B / C / D" — treat those as
workstream labels (Data, Modelling, Compression, Deployment), not people.

---

## Read these before proposing anything

| # | File | Why |
|---|---|---|
| 0 | `DOCUMENTATION/00_PROJECT_RECORD.md` | **Every decision, why it was taken, and what came of it.** The narrative spine — read this first after any gap. |
| 1 | `DOCUMENTATION/PHASE0_TEAM_REFERENCE.md` | Everything Phase 0 established. Self-contained, with a glossary. |
| 2 | `DOCUMENTATION/Phase 0/06_PREPROCESSING_CONTRACT.md` | **Binding. Non-negotiable.** |
| 3 | `DOCUMENTATION/EXPERIMENTAL_DESIGN.md` | **What is actually being compared** — the 2×2 (compressed/uncompressed × same/cross-network), the worked example, and which machine runs what. Start here after any gap. |
| 4 | `DOCUMENTATION/Phase 2/01_COMPRESSION_SWEEP_SPEC.md` | The current task and its acceptance criteria. |
| 5 | `DOCUMENTATION/Phase 1/02_REVIEW_RESPONSE.md` | Open decisions and known-bad items. |
| 6 | `DOCUMENTATION/Security/CONTINUE_HERE.md` | **The security axis — where it stands and what not to re-litigate.** Read if touching Task G. |

Say so explicitly once you have read them.

---

## Environment — already set up, do not change it

- **venv:** `.\.venv` (Python 3.12.10). Activate: `.\.venv\Scripts\Activate.ps1`
- TF **2.21.0** · Keras 3.15.1 · **tf-keras 2.21.0** · TFMOT 0.8.1 · sklearn 1.9.0 · pandas 3.0.5 ·
  numpy 2.5.2 · pyarrow 25.0.1
- **CPU only** — no GPU on native Windows for TF ≥ 2.11.
- The chain build → train → QAT → `.tflite` is verified working.

---

## Five things that silently break this project

**1. TFMOT requires Keras 2.** Every script importing TensorFlow must begin:

```python
import os
os.environ['TF_USE_LEGACY_KERAS'] = '1'
import tensorflow as tf
```

before the import. Models built in Keras 3 cannot be quantized in Phase 2 — the failure appears weeks
later with the model zoo already trained.

**2. Every int8 conversion needs a `representative_dataset`**, drawn from a held-out split of the
**source**, never the target. Without it the int8 model degrades in a way that looks exactly like the
project's headline finding but is a conversion artifact.

**3. Read `DOCUMENTATION/Phase 0/frozen/` directly.** 16 parquet files with every preprocessing rule
already applied. **Do not import `scripts/edi_data.py`** — it is stale, and an older document wrongly
says to use it.

**4. Never deduplicate a cross-network target** (Rule 3b). Source pools are deduplicated; target
pools stay natural. Getting this wrong distorted early results by up to 0.31, unpredictably.

**5. Paths contain spaces and square brackets** — e.g. `TON_IOT[USNW]`. Brackets are glob wildcards;
Python's `glob.glob` and PowerShell's `Get-ChildItem` both return nothing silently. **Use
`os.listdir`.** This has already cost one wasted run.

---

## Metric discipline — Rule 6, has caught five false positives

Always report **macro-F1 AND the trivial baseline AND ROC-AUC** together.

- Trivial baseline = `max(always-predict-attack, always-predict-benign)` for that specific test set.
- **Raw accuracy is meaningless here** — on Bot-IoT, answering "attack" to everything scores 99.94%.
- **ROC-AUC below 0.5 means the ranking is backwards.** A margin over baseline with a bad ROC-AUC is
  a lucky threshold, not transfer.

```
PASS = macro-F1 > baseline + 0.02  AND  ROC-AUC > 0.55
```

Seeds recorded separately: **sample 7, split 11, model 0–9.**

---

## Current tasks, in order

*Updated 5 Nov 2026. **Phases 0, 1, 2, 3 and 4 are COMPLETE** (Phase 4 except power). Tasks A, B
and C landed 6 Sep; D, E and F landed 4–5 Nov. All are logged in their phase `07_CHANGELOG.md`.
**Do not redo any of them.** Gate 2 passed 6 Sep: the study population is **4 directions**, frozen.
**Task G (security) is COMPLETE — all 5 steps.** Phase 5's trade-off table, decision rule, paper
skeleton and limitations section are built and verified. **What remains: two items — the author's
paper edit (with teammates for review) and the demo rehearsal. Pi power was CLOSED as a
deliberate scope decision on 10 Nov — see Phase 4's changelog; do not reopen it.***

**Deadline is the first week of December and the week-14 buffer is gone** — see
`implementation_plan.md` §6 for the re-anchored calendar.

### Tasks D, E, F — Phases 2, 3 and 4 · ✅ ALL COMPLETE. Do not redo them.

*Completed 4–5 Nov 2026. Each phase's `07_CHANGELOG.md` is the record; read it before touching
anything downstream.*

| Task | Phase | Outcome |
|---|---|---|
| **D** | 2 — compression sweep | **783 variants, 6/6 acceptance criteria.** Pruning yields **zero** size reduction; int8 saving measured at 27.45 KB (not the 34.1 KB previously documented); QAT is the smallest artifact; DT `ccp_alpha` is the only family where compression shrinks anything; on LogisticRegression int8 makes the file **bigger** |
| **E** | 3 — cross-evaluation | **1,687 records → 116 cells.** fp32 TFLite reproduced Phase 1 Keras at `+0.000000`. **70 of 116 cells NULL.** Of 46 detectable cells, 41 "narrowed the gap" — **and that reading is false**: 21 narrowed because the *same-network* side degraded, and 12 of 18 apparent gains were threshold movement. **Only 4 cells survive a conservative floor, all DecisionTree `ccp_alpha`. There is no surviving MLP evidence** for the compression penalty |
| **F** | 4 — the Pi | **279 artifact-runs across two passes, 0 discarded.** Acceptance PASSES on a clean register. Pruning confirmed to buy nothing on hardware (8/8 cells). int8 helps latency **only** on the big MLP. Memory cannot separate variants — the framework is ~892× the model. **The runtime matters 102× more than the model**, and the per-flow ranking **inverts** under batching. **Power was scoped out by decision on 10 Nov** (never measured; stated as a limitation) |

**The tension Phase 5 must reconcile:** the family carrying the only surviving accuracy finding
(DecisionTree) is **~33× slower per flow** than the MLP you would actually deploy, its compression
buys no latency and no memory, and the MLP shows **no conservatively-established** compression
penalty at all.

### Task G — the security addition · ✅ COMPLETE (from the October mid-sem review)

**`DOCUMENTATION/Security/` — start at `CONTINUE_HERE.md`.** Not a new phase; one extra evaluation
axis that folds into the Phase 5 write-up.

Agreed scope and ordering: **threat model → margin analysis → evasion sweep.** (Margins run *before*
the evasion experiment because they calibrate its budget grid from data rather than guesswork — the
same role the Phase 1 MDE pilot played for Phase 3.)

| Step | Status |
|---|---|
| 0 · threat model spanning Phases 0–4 | ✅ `01_THREAT_MODEL.md` |
| 1a · pre-registered margin spec | ✅ `02_MARGIN_SPEC.md` |
| 2 · margin measurement | ✅ **354/354 variants, 5,192 records, 6/6 criteria** |
| 1b · evasion spec | ✅ `03_EVASION_SPEC.md` — criterion 2 amended twice, both before results were accepted |
| 3 · evasion sweep | ✅ **354/354 variants, 19,234 records, 6/6 criteria** |
| 4 · fold into Phase 5 | ✅ closed by the trade-off join — the axis is folded in by being in the frame |

**Three of the six features are attacker-controllable, and only upward:** `duration`, `src_bytes`,
`src_pkts`. The other three are the victim's responses or the attack's own transport. The
manipulation space is therefore a 3-dimensional upward cone — small enough to enumerate and defend,
which is what the realism literature demands. **The project's central limitation is an asset here.**

**⚠️ The evasion budget grid is FROZEN at `[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`**, derived by the
spec's pre-registered rule from 372,736 pooled fp32 flows. **Do not re-derive it after seeing evasion
results** — that is the one act that would invalidate the pre-registration.

**Step 2's two results, which point in opposite directions:**
- **`ccp_alpha` destroys DecisionTree evasion-robustness** — unreachable falls **99.6% → 0.0%** on
  `Bot-IoT` cross-network, **66× its conservative floor.** Pre-registered primary hypothesis,
  confirmed.
- **But the gap runs the wrong way.** All 3 established `d_unreach_gap` cells are **positive**:
  compression weakened these models **more on their own network** than on the unseen one. **The
  project's cross-network pattern does not reproduce in the evasion domain.** Phase 3's penalty is
  about discrimination on natural traffic; this is about adversarial reachability. Say so plainly
  rather than blurring them.
- Also: **the MLP is the least evasion-robust family before any compression** (28.3% unreachable vs
  DT 52.8%, LR 71.5%) — and it is the one you would deploy.

### Task H — Phase 5, analysis and the paper · ◐ IN PROGRESS — 3 of 5 done

| Step | Status |
|---|---|
| The three-way trade-off per compression level | ✅ `Phase 5/scripts/results_tradeoff.md` — **27 rows, 12 with all three axes** |
| **Derive the decision rule** | ✅ derived **from the rows**, not asserted. 9 NOT WORTH IT · 7 UNRESOLVED · 6 TRADE-OFF · 5 FREE |
| Limitations section | ✅ `Phase 5/02_LIMITATIONS.md` — **9 limitations in 5 groups**, each stating its direction of bias |
| The paper, folding in **Hooker (2019)** | ◐ **scoped, not written** — `Phase 5/01_PAPER_SKELETON.md` has all 9 sections with their evidence files |
| Finalise the dashboard; rehearse the demo twice | ⬜ **next** |

**The rule, as derived:** *compress the MLP with int8 PTQ and stop there; never prune; compress a
DecisionTree only if artifact size genuinely matters; never compress LogisticRegression.* It is
**correct on the resource axes and silent on a risk the project measured** — the MLP it recommends
is the least evasion-robust family before any compression (69.5% evadable vs LR's 28.4%). That is
the contribution, not a flaw in the rule.

**Before typing any figure into the paper, run `Phase 5/scripts/verify_phase5_docs.py`** — it
recomputes every figure in the prose documents from the JSON that owns it (**38/38** as of 5 Nov).
Two of the project's twelve logged errors were hand-typed figures in prose.

---

## Documentation — not optional

- `DOCUMENTATION/Phase 1/07_CHANGELOG.md` is **append-only**. Newest entry at the top. **Never
  rewrite history.** If a number turns out to be wrong, add an entry saying so — do not edit the old
  one.
- Every table names its **script, its seeds, and its data version**.
- Every script writes a `results_*.json` beside it. Figures are **generated from** those files, never
  typed by hand.
- **Log mistakes with the same detail as successes.** Phase 0 has eight logged errors and that list is
  going into the paper's limitations section — it is what makes the surviving numbers credible.

---

## How to work with me

- **Be direct. Challenge my assumptions rather than agreeing.** Lead with the uncomfortable answer.
- If something I ask for conflicts with `06_PREPROCESSING_CONTRACT.md`, **say so and refuse.** The
  contract wins.
- Tag confidence: **(certain)** for what you verified on disk, **(likely)** for inference,
  **(guessing)** when filling gaps.
- If a number disagrees with a documented one, **stop and flag it.** Both of this project's worst
  bugs were found that way.
- **I write the implementation. You specify, review and unblock — do not write the scripts for me.**
