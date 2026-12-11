**Subject: EDI Phase 1 starts today — read before writing any code**

---

Team,

Phase 0 is closed and the guide has signed off on the scope. Phase 1 starts today, Monday 24 August.
This email is long on purpose — read it once properly and you will not have to guess at anything for
the next three weeks.

---

## 1. Where we are

**The guide approved Option B** — a transfer-panel study — and has been briefed on everything below,
including the two corrections we made to our own work.

**Phase 0 is complete.** Its deliverable is a frozen, versioned dataset at
`DOCUMENTATION\Phase 0\frozen\`. Every preprocessing rule is already applied to those files. That is
what you train on.

**Phase 1 runs weeks 1–3 (24 Aug – 13 Sep) and ends at Gate 2.** Deadline for the whole project is the
first week of December — 14 working weeks, against a 10-week plan. We have buffer, but only if we do
not waste it.

---

## 2. What Phase 0 actually found — the short version

You need this to understand why the design looks the way it does.

The project asks: **when you shrink a model to fit on a Raspberry Pi, does it lose more accuracy on a
network it has never seen than on the one it was trained on?** That gap — same-network minus
cross-network — is the thing we measure.

Before building any of that, we had to check the gap exists at all. We tested **8 public IDS datasets**
across **50 valid transfer directions** (train on A, test on B).

**Four findings that shape everything you will do:**

1. **No dataset pair transfers in both directions. Zero of 25.** The original plan assumed a symmetric
   A→B / B→A table. It does not exist, and not by bad luck: a dataset is a good *source* by being
   attack-rich, which is exactly what makes it a useless *target* (nothing benign left to score
   against), and vice versa. The roles are mutually exclusive. **This is a publishable finding**, not a
   setback — most published work reports one direction without saying which.

2. **6 directions work.** Nine pass under tree models, seven under a neural network, six under both.
   Those six are the study.

3. **Every failure reduces to three mechanisms** — target has no benign traffic (12 directions),
   concept inversion where the same feature means the opposite thing (18), and the ranking works but
   the threshold is wrong (11).

4. **Which transfers work depends on the model family — before compression is even applied.** That is
   why Phase 1 trains three families instead of one, and why the which-family-passes-which-direction
   table is itself a result.

**We also made two mistakes and corrected them**, both logged in full. One was a dataset built from 2
of its 23 source files, which overstated a benign class by 3.7× and moved every result touching it.
It was caught internally and everything was re-measured. That correction is *why* you are being pointed
at `frozen\` rather than told to load the raw data yourself.

---

## 3. Read these two, in this order — about 40 minutes

| # | File | Why |
|---|---|---|
| 1 | `DOCUMENTATION\PHASE0_TEAM_REFERENCE.md` | Everything above, in proper detail, self-contained, with a glossary. If you read one thing, this. |
| 2 | `DOCUMENTATION\TEAMMATE_INSTRUCTIONS.md` | Folder map, your role's section, and how we document. |

Then skim `implementation_plan.md` (v2.2) §5 for your phase, and open
`DOCUMENTATION\PROJECT_STATUS.html` in a browser for the one-page picture.

**You may upload `PHASE0_TEAM_REFERENCE.md` to any AI assistant and ask it questions** — it was written
to be self-contained for exactly that. Two conditions:

- If the answer is not in the document, the assistant is guessing. It has no access to our data.
- **If its advice contradicts `Phase 0\06_PREPROCESSING_CONTRACT.md`, the contract wins.** Then tell me.

---

## 4. The data — and the one rule that matters most

> **Read `DOCUMENTATION\Phase 0\frozen\` directly. Do not build your own loader.**

Four workstreams start this week. If each of us loads the data our own way, our numbers stop being
comparable and nobody will be able to tell which one is wrong. This is not hypothetical — it is
exactly how the 3.7× error above happened.

`frozen\` holds 8 source pools and 8 target pools as parquet files, plus `MANIFEST.json` with row
counts, benign counts, baselines, seeds and content hashes. Load a parquet, train, evaluate.

**Note:** the frozen set moves from **v2.0 to v2.1 this week** — we are rebuilding one source pool that
is too thin to train the architecture we need. Details in §6 under Member B. **Do not start anything
that depends on final numbers until v2.1 lands.**

---

## 5. Five rules that will bite you first

All eleven are in `06_PREPROCESSING_CONTRACT.md` and all eleven are binding. These are the ones people
break:

| Rule | What it says | Why it exists |
|---|---|---|
| **3b** | **Never deduplicate the target set.** | Source and target are different datasets — there is no leakage to prevent, and deduplicating destroys the target's class balance. This bug distorted early results by up to 0.31, in an unpredictable direction. |
| **6** | **Always report macro-F1 *and* the trivial baseline *and* ROC-AUC.** | Accuracy is meaningless here — on one dataset, answering "attack" to everything scores 99.94%. ROC-AUC below 0.5 means the model ranks backwards; without checking it you will report transfers that do not exist. This has caught five false positives. |
| **10** | **Record three seeds separately** — sampling, split, model. | Ours: sample 7, split 11, model 0–9. Every table names which script and which seeds produced it. |
| **11** | **Fit every scaler and encoder on the SOURCE only**, then apply to the target. | Fitting on the target leaks its distribution and quietly turns a cross-network test into a partially-adapted one. **Amended 24 Aug:** on Keras, use `class_weight` in `fit()` — do **not** oversample rows. |
| **9** | The concept-shift screen is a **warning flag, not a predictor.** | Downgraded on 23 Aug — it no longer tracks outcome. Do not accept or reject anything on it. |

---

## 6. Your job this week

### Member B — Modelling. You are the critical path.

Everything downstream is blocked on you. Full spec: `implementation_plan.md` §5 Phase 1 and
`DOCUMENTATION\Phase 1\00_INDEX.md`.

**Order matters. Do these in sequence:**

1. **Verify the frozen parquet hashes** against `MANIFEST.json`. Thirty minutes, and it is how we know
   we are all on the same data.
2. **Re-sample NF-BoT-IoT and freeze v2.1.** Its current source pool is **12,806 rows** against an
   11,649-parameter candidate architecture — **1.1 training samples per parameter**. The raw 6 GB file
   is held on disk for exactly this. Then re-run the 50-direction matrix to confirm nothing else moved.
3. **Only then, build the evaluation harness.** It has to be validated against final data.

**The harness is the single most reused piece of code in the project** — Phase 3 uses it unchanged. Its
output contract is non-negotiable:

- Emit **per-seed metrics, unaggregated.** Aggregation happens in the analysis layer, never inside the
  harness. Pairing cannot be retrofitted later.
- Emit the seed triple, a base-model identifier, the raw score vector, the target's attack-type
  distribution, and the data version tag.
- **Report ROC-AUC gap as a co-headline** alongside macro-F1 gap. ROC-AUC is threshold-free, so the
  divergence between the two curves is the calibration signal — measured for free.
- Headline threshold stays at **0.5**, stated explicitly. Emit a source-validation-calibrated threshold
  as a secondary column.

**Then: three model families on each of the 4 sources** — DecisionTree, a small **Keras** MLP, and
logistic regression. Architecture sweep on the MLP, at least 3 sizes, chosen on **two** criteria:
transfer accuracy *and* compressibility range. **10 seeds** on the NN, and report the spread, never the
mean alone.

**Gate 2, end of week 3.** ≥4 directions clearing `macro-F1 > baseline + 0.02` **and** `ROC-AUC > 0.55`,
with ≥2 in Panel 1. Record which family passes which direction — that table is a result. Below 4, stop
and escalate; do not proceed quietly.

### Member C — Compression. Blocked until Gate 2 (13 Sep). Use the time.

Do **not** scope the model zoo yet — the population may change at Gate 2.

**Worth doing now:**
- Get the TensorFlow / TFLite toolchain working locally. **Confirm you can run quantization-aware
  training and export a `.tflite` file.** Do this before week 4, not during it.
- Read `implementation_plan.md` §5 Phase 2 and `DOCUMENTATION\PI_SETUP.md` §3.
- **Understand the trap in `PI_SETUP.md` §3.** Our models are tiny — an MLP(32,16) is 865 parameters,
  and quantizing it saves 2.5 KB, which no instrument on any hardware can measure. If the architecture
  is chosen badly, Phases 2–4 measure nothing. This is why the sweep selects on compressibility.
- Note that **logistic regression compresses asymmetrically** — weight quantization only, no pruning
  grid, no QAT. Record the asymmetry; do not force an equivalent grid.

### Member D — Deployment and paper. Start now, in parallel.

**This week: the 6-point Pi acceptance test**, `DOCUMENTATION\PI_SETUP.md` §6. Hard deadline 18 October,
and it is the only task with a dependency none of us controls. Do it while it is cheap.

- Flash **Raspberry Pi OS Lite, 64-bit, Bookworm**. Lite is not optional on 1 GB.
- `pip install tflite-runtime` — needs glibc ≥ 2.34. **Bookworm works, Bullseye fails.**
- Get a real **5 V / 2.5 A** supply and fit a **heatsink**.
- Verify `vcgencmd get_throttled` reads `0x0` after a 10-minute stress loop; log `vcgencmd measure_temp`.

**Why the last two matter more than they look:** under-voltage and thermal throttling both make later
measurements look slower — which is *exactly* the pattern we are trying to detect. An untracked throttle
would read as a real compression effect and we would publish it.

**From week 2:** start drafting the related-work section. Hooker (2019) on compression and disparate
impact under distribution shift is our framing anchor. Phase 5 is the most schedule-exposed phase and
this is the cheapest way to de-risk it.

---

## 7. How we document — non-negotiable

Phase 0 was saved twice by having done this properly.

- **`DOCUMENTATION\Phase 1\` is scaffolded.** Numbered documents, `evidence\`, `scripts\`, `models\`.
  Put things where they belong from the first file.
- **The changelog is append-only.** Newest entry at the top. **Never rewrite history.** If a number
  turns out to be wrong, add a new entry saying so — do not silently edit the old one.
- **Every table names its script, its seeds, and its data version.** A number with no provenance is not
  a result.
- **Every script writes a `results_*.json` next to itself.** Charts and tables are *generated from*
  those files, never typed by hand. When a figure is questioned — and one will be — you need to
  regenerate it, not defend it from memory.
- **Log your mistakes with the same detail as your successes.** Phase 0 has eight logged errors and
  that list is going into the paper's limitations section. It is a strength: it is what makes the
  surviving numbers credible. Nobody here is judged for catching an error. People are judged for
  hiding one.

---

## 8. Known-bad — do not trip over these

| Item | Status |
|---|---|
| `scripts\edi_data.py` | ⚠️ Labelled "the shared loader, import this" in an older doc. **It predates the current loading path. Do not import it.** Read `frozen\` directly. |
| `04_RESULTS.md` | ⚠️ Contains pre-correction figures. Not deleted, because a reviewer will look for a file called RESULTS — but **do not cite it.** Current numbers: `Phase 0\11_...` and `evidence\transfer_matrix_v2.html`. |
| `Phase 0\10_GATE2_PROBE.md` | Superseded figures. Its method section is still accurate; its numbers are not. |
| `TON_IOT[Kaggle]\train_test_network.csv` | **Never use as data** — it is a derivative of the same capture. Kept as evidence for a logged error. |
| `implementation_plan_v1_superseded.md` | Assumes a design that does not exist. Ignore. |
| Anything under `_archive\` (once cleanup runs) | Nothing inside is current. |

---

## 9. When something does not add up

**Stop and ask. Do not work around it.**

If a number you get disagrees with a documented one, that is worth an hour of everyone's time. Both of
Phase 0's worst bugs were found exactly that way — by someone noticing a figure that looked off and
checking instead of assuming.

Order: check `06` → check whether you are reading an archived or v1 file → then message me.

And **ask the awkward question.** The 3.7× dataset error was found only because somebody asked *"is
Phase 0 actually complete?"* instead of accepting that it was.

---

## 10. Dates

| Week | Dates | What |
|---|---|---|
| 1–3 | 24 Aug – 13 Sep | Phase 1 + **Gate 2** (B) · Pi acceptance test (D) |
| 4–6 | 14 Sep – 4 Oct | Phase 2 — compression sweep (C) |
| 7–8 | 5–18 Oct | Phase 3 — cross-evaluation, the core result (B + C) |
| 9–10 | 19 Oct – 1 Nov | Phase 4 — Pi measurement + dashboard (D) |
| 11–13 | 2–22 Nov | Phase 5 — decision rule, paper, demo (all) |
| 14 | 23–29 Nov | Buffer and submission prep |

One thing worth knowing: **the project already has a publishable contribution secured.** The
zero-two-way result, the three-mechanism failure taxonomy and the model-family dependence all stand
independently of anything Phases 2–5 produce. We are building upside from here, not gambling.

Questions to me.

— Rajwardhan
