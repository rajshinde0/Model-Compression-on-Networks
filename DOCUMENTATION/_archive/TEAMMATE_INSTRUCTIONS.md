# EDI — Teammate Instructions

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Written:** 24 August 2026 · **For:** Members B, C and D · **Maintainer:** Member A
**Root folder:** `G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI`

Read §1–§5. Then read **your** section in §6. Then §7 before you write a single result down.

---

## 1. The one thing that matters most

> ### Do not build your own data loader. Read `DOCUMENTATION\Phase 0\frozen\` directly.

Four workstreams are about to run in parallel. If each of us loads the data our own way, our numbers
will not be comparable and nobody will be able to tell which one is wrong.

This is not hypothetical. On 23 August, Member A froze a dataset built from **2 of its 23 source
files** instead of all 23. It overstated one dataset's benign traffic by **3.7×** and moved every
result that touched it. It was caught, everything was re-measured, and the fix is the `frozen\`
folder you are being pointed at.

`frozen\` already has every preprocessing rule applied. Load a parquet, train, evaluate. That's it.

---

## 2. Day one — read these four, in this order (≈40 minutes)

| # | File | Why |
|---|---|---|
| 1 | `DOCUMENTATION\PHASE0_TEAM_REFERENCE.md` | **Start here.** Everything Phase 0 established, self-contained, with a glossary. If you read only one thing, this. |
| 2 | `DOCUMENTATION\Phase 0\06_PREPROCESSING_CONTRACT.md` | Binding. **Nobody may skip this.** Every rule exists because breaking it already produced a wrong number in this project. |
| 3 | `implementation_plan.md` | The plan of record — phases, calendar, gates, risks. Your job is in §5. Version lives in that file's own header. |
| 4 | `DOCUMENTATION\PROJECT_STATUS.html` | Open in a browser. One-page picture of where everything stands. |

**You may also upload `PHASE0_TEAM_REFERENCE.md` to an AI assistant and ask it questions** — it was
written to be self-contained for exactly that. Three cautions, which are also written inside it:

- If the answer isn't in the document, the assistant is guessing. It has no access to our data.
- **Rule 06 beats any AI suggestion.** An assistant will happily propose a "better" preprocessing
  approach that breaks one of our rules. If its advice conflicts with `06`, `06` wins — then tell A.
- Ask it *"which section supports that?"* — fastest way to catch an invented answer.

---

## 3. Folder map

```
EDI\
├── implementation_plan.md              ← THE PLAN OF RECORD
├── implementation_plan_v1_superseded.md  ← ignore. do not build from it.
├── cleanup_phase0.ps1                  ← Member A only
│
├── Datasets\                           ← raw source data. YOU PROBABLY DO NOT NEED THIS.
│   ├── TON_IOT[USNW]\                    23 shards — DO NOT DELETE (Rule 2)
│   ├── BOT_IOT\__Dataset\5%\             the 5% subset
│   ├── IOT_23\sampled\                   the sampled captures we used
│   ├── NF_sampled\                       the 4 NetFlow CSVs we used
│   ├── NF-BoT-IoT-v2\                    held raw — may be re-sampled at Gate 2
│   ├── UNSW_NB15\
│   └── TON_IOT[Kaggle]\                  ⚠ NEVER use as data (Rule 2). Kept as evidence only.
│
└── DOCUMENTATION\
    ├── PHASE0_TEAM_REFERENCE.md        ← READ FIRST
    ├── PROJECT_STATUS.html             ← live status, open in a browser
    ├── PI_SETUP.md                     ← Member D
    ├── CLEANUP_PLAN.md                 ← what was deleted and why
    └── Phase 0\
        ├── 00_INDEX.md                 ← map of Phase 0
        ├── 01_DATA_INVENTORY.md        what is on disk, row counts, provenance
        ├── 02_SCHEMAS_AND_ALIGNMENT.md the 5 schemas, the 6 aligned features
        ├── 03_METHODOLOGY.md           why each test was chosen
        ├── 04_RESULTS.md               ⚠ contains pre-correction figures. See §8.
        ├── 06_PREPROCESSING_CONTRACT.md ← BINDING.
        ├── 07_CHANGELOG.md             append-only history. Never rewrite.
        ├── 08_GUIDE_BRIEFING.md        what was presented to the guide
        ├── 09_OPTION_B_SCOPE.md        the approved study design
        ├── 11_CORRECTION_AND_FAILURE_DIAGNOSIS.md  ← CURRENT results + why things failed
        ├── frozen\                     ← **THE DATA. USE THIS.** See MANIFEST.json + README.md
        ├── evidence\                   result pages — open in a browser
        │   ├── transfer_matrix_v2.html    all 50 directions, current
        │   ├── failure_diagnosis.html     why each failure happened, current
        │   └── guide_briefing.html        the guide-facing one-pager
        ├── scripts\                    current scripts + results JSON
        └── _archive\                   ⚠ NOTHING HERE IS CURRENT. Do not cite it.
```

**Rule of thumb:** if a file is in `_archive\`, or is `04_RESULTS.md`, or has "superseded" or "v1" in
its name — do not take a number from it without asking A.

---

## 4. What Phase 0 established, in six lines

Full detail in `PHASE0_TEAM_REFERENCE.md`. The short version, so you understand what you are building on:

1. We tested **8 datasets** across **50 valid transfer directions** (train on A, test on B).
2. **No dataset pair works in both directions. Zero of 25.** The project's original symmetric design
   is dead — this is structural, not bad luck, and it is a publishable finding in its own right.
3. **9 directions work under tree models, 7 under a neural network, 6 under both.** Those **6** are
   the study population.
4. Every failure reduces to three mechanisms: target has no benign traffic (12), concept inversion
   (18), or the ranking works but the threshold doesn't (11).
5. **Which transfers work depends on the model family** — before compression is even applied. That
   is why Phase 1 trains three families, not one.
6. Phase 0 is **complete**. The deliverable is `frozen\` v2.0.

**The six working directions** (train → test):

| # | Source → Target | Panel |
|---|---|---|
| 1 | Bot-IoT → IoT-23 | 1 |
| 2 | NF-ToN-IoT → NF-CIC2018 | 2 |
| 3 | Bot-IoT → TON_IoT ⚠ fragile | 1 |
| 4 | NF-BoT-IoT → NF-ToN-IoT | 1 |
| 5 | NF-BoT-IoT → NF-CIC2018 | 2 |
| 6 | UNSW-NB15 → NF-ToN-IoT ⚠ fragile | 1 |

Four sources cover six directions — **you train 4 models, not 6.** Sources are shared and evaluation
is inference-only.

---

## 5. The five rules that will bite you first

All 11 are in `06`. These are the ones people break:

| Rule | Short version |
|---|---|
| **3b** | **Never deduplicate the target set.** Source and target are different datasets, so there is no leakage to prevent — and deduplicating destroys the target's class balance. This bug distorted early results by up to 0.31, in an unpredictable direction. |
| **6** | **Always report macro-F1 *and* the trivial baseline *and* ROC-AUC.** Accuracy is meaningless here — on one dataset, answering "attack" to everything scores 99.94%. ROC-AUC below 0.5 means the model is ranking backwards; without it you will report transfers that don't exist. This has caught five false positives. |
| **10** | **Record three seeds separately** — sampling, split, model. Every table you produce states which script and which seeds made it. Ours: sample 7, split 11, model 0/1/2. |
| **11** | **Fit every scaler/encoder on the SOURCE only**, then apply to the target. Fitting on the target leaks its distribution and quietly turns a cross-network test into a cheat. |
| **9** | The concept-shift screen is a **warning flag, not a predictor.** It was downgraded on 23 Aug. Do not accept or reject anything based on it. |

---

## 6. Your job

### 👤 Member B — Modelling. **You are the critical path. Weeks 1–3 (24 Aug – 13 Sep).**

Everything downstream is blocked on you. Read `implementation_plan.md` §5 Phase 1 in full.

**Deliverables:**

1. **The evaluation harness.** Model + test set in → macro-F1, balanced accuracy, precision, recall,
   trivial baseline, ROC-AUC, per-seed spread out. **Phase 3 reuses this unchanged**, so write it
   once and write it properly. This is the single most reused piece of code in the project.
2. **Three model families, trained on each of the 4 sources:**
   - DecisionTree
   - Small **Keras** MLP — ⚠ **Keras, not scikit-learn.** Phase 2 needs quantization-aware training
     and Phase 4 needs TFLite; scikit-learn supports neither. Choosing sklearn in week 1 silently
     breaks Phases 2 and 4.
   - Logistic regression
3. **Architecture sweep on the MLP**, ≥3 sizes, chosen on **two** criteria: transfer accuracy *and*
   compressibility range. MLP(32,16) is 865 parameters — quantizing it saves 2.5 KB, which no
   instrument can measure. **MLP(128,64,32) must be one of the candidates.**
4. **≥5 seeds** for the NN, and report the spread, not just the mean.
5. **Same-network and cross-network numbers** for every candidate direction.

**Then Gate 2, end of week 3.** Pass = **≥4 directions** clear `macro-F1 > baseline + 0.02` **and**
`ROC-AUC > 0.55` under **at least two of the three families**, with **≥2 in Panel 1**.
**Record which family passes which direction — that table is a result in itself.**
Below 4 → stop and escalate to A and the guide. Do not proceed quietly.

**Start with:** `frozen\MANIFEST.json`, then load `frozen\source_Bot-IoT.parquet` and
`frozen\target_IoT-23.parquet` and reproduce direction #1. If your number is far from 0.7302, stop
and talk to A before building anything else.

---

### 👤 Member C — Compression. **Weeks 4–6. BLOCKED until Gate 2 reports.**

Do **not** scope the model zoo yet — the study population could change at Gate 2.

**Useful now:**
- Read `implementation_plan.md` §5 Phase 2 and `DOCUMENTATION\PI_SETUP.md` §3.
- Get the TensorFlow / TFLite toolchain working locally. Confirm you can run **QAT** and export a
  `.tflite` file. Do this before week 4, not during it.
- Understand the accounting you owe: per variant → model size (KB), parameter count, FLOPs/MACs.
- **Know the trap:** these models are tiny. Compression must produce a *measurable* difference. Read
  `PI_SETUP.md` §3 — it explains why an 865-parameter model makes Phases 2–4 vacuous.
- **Logistic regression compresses asymmetrically** — weight quantization only, no pruning grid, no
  QAT. Record that asymmetry; do not force an equivalent grid.

---

### 👤 Member D — Deployment + paper. **Start week 1, in parallel. Hardware is secured.**

**This week:** the 6-point Pi acceptance test in `DOCUMENTATION\PI_SETUP.md` §6. Do it now while it is
cheap — hard deadline is 18 October and it is the only task with a dependency you don't control.

- Flash **Raspberry Pi OS Lite, 64-bit, Bookworm**. Lite is not optional on 1 GB.
- `pip install tflite-runtime` — needs glibc ≥ 2.34. **Bookworm works, Bullseye fails.**
- Get a real **5 V / 2.5 A** supply and fit a **heatsink**.
- Verify `vcgencmd get_throttled` reports `0x0` after a 10-minute stress loop, and log
  `vcgencmd measure_temp`.

**Why the last two matter:** under-voltage and thermal throttling both make later measurements look
slower — which is *exactly* the pattern we are trying to detect. An untracked throttle would read as a
real compression effect.

**Also yours, later:** Phase 4 measures **throughput (flows/sec)** as the headline, not per-inference
latency. `PI_SETUP.md` §3 explains why.

---

## 7. How to document your work

**Non-negotiable, because Phase 0 was saved twice by having done this.**

### 7.1 Where things go

Create `DOCUMENTATION\Phase 1\` mirroring Phase 0:

```
Phase 1\
├── 00_INDEX.md          status board + map of this phase
├── 01_...md             numbered documents, one topic each
├── evidence\            HTML pages for anything shown to the guide
├── scripts\             every script + its results JSON alongside it
└── models\              trained artifacts, versioned
```

**Numbered documents, never renamed.** If a document is superseded, add a banner at the top saying so
and pointing at its successor — do not delete it, do not rewrite it.

### 7.2 The changelog is append-only

`Phase 0\07_CHANGELOG.md` is the model. Phase 1 gets its own. **Newest entry at the top. Never rewrite
history.** If a number turns out to be wrong, add a new entry saying so — do not silently edit the old
one.

Every entry answers: *what was done · what changed versus before · what it affects.*

### 7.3 Every table states its provenance

A number with no provenance is not a result. Every table you produce names:

- the **script** that produced it
- the **seeds** (sample / split / model)
- the **data version** (read it from `frozen\MANIFEST.json`, do not restate it from memory)

### 7.4 Save the raw output

Every script writes a `results_*.json` next to itself. Charts and tables are *generated from* those
JSONs, never typed by hand. When a figure is questioned — and one will be — you need to be able to
regenerate it, not defend it from memory.

### 7.5 Write down your mistakes

Phase 0 logged **seven** errors it made and corrected. That list is going into the paper's limitations
section, and it is a **strength**: it is what makes the surviving numbers credible. When you get
something wrong, log it with the same detail as a success. Nobody here is judged for catching an error.
People are judged for hiding one.

---

## 8. Known-bad things — don't trip over these

| Item | Status |
|---|---|
| `04_RESULTS.md` | ⚠ Still contains **pre-correction** figures for one dataset. Not archived because a reviewer will look for a file called RESULTS, but **do not cite it**. Current numbers: `11` and `evidence\transfer_matrix_v2.html`. |
| `scripts\edi_data.py` | ⚠ Labelled "the shared loader" but **predates** the 8-dataset, 23-shard path. **Do not import it.** Read `frozen\` directly. |
| `_archive\` | Nothing inside is current. |
| `TON_IOT[Kaggle]\train_test_network.csv` | Never use as data — it is a derivative of the same capture (Rule 2). Kept as evidence for a logged error. |
| `implementation_plan_v1_superseded.md` | Assumes a design that does not exist. Ignore. |

---

## 9. When something doesn't add up

**Stop and ask.** Do not work around it.

If your number disagrees with a documented one, that is worth an hour of everyone's time — Phase 0's
two worst bugs were both found exactly this way, by someone noticing a figure that looked off and
checking instead of assuming.

Order: check `06` first → check whether you are reading a `_archive\` or v1 file → then ask Member A.

**And ask the awkward question.** The 3.7× dataset error described in §1 was found only because
somebody asked *"is Phase 0 actually complete?"* rather than accepting that it was.

---

## 10. What "done" looks like for Phase 1

- [ ] Evaluation harness written, reusable, and used by every result
- [ ] Three model families trained on all 4 sources
- [ ] MLP architecture sweep run — ≥3 sizes, selected on accuracy **and** compressibility
- [ ] ≥5 seeds for the NN, spread reported
- [ ] Uncompressed transfer table + same-network references
- [ ] **Which-family-passes-which-direction table produced** (this is a result, not bookkeeping)
- [ ] **Gate 2 reported** — population frozen, or escalated
- [ ] `Phase 1\` documented to the standard in §7
- [ ] Pi acceptance test passed (Member D, independent of the above)
