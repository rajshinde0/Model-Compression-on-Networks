# Phase 5 — Changelog

Append-only. **Newest entry at the top. Never rewrite history.** If a number turns out to be wrong,
add a new entry saying so — do not silently edit the old one.

---

## 2026-11-06 (later still) — Explorer simplified to button controls, and the third axis added. A 6× join error caught by an assert.

### The dropdown is gone

A single `<select>` with 100 options was unusable live. Replaced with **four rows of buttons** —
Direction / Model / Technique / Level — that filter each other: picking DecisionTree removes the
pruning techniques, picking a point technique hides the Level row entirely. Invalid combinations
cannot be reached, so the grid can never render empty in front of a guide.

### The attacked layer — it is now genuinely a 2×2×2

**{uncompressed, compressed} × {seen, unseen} × {clean, under attack}**, as two stacked grids:

- **Clean** — macro-F1, with ROC-AUC and the trivial baseline beside it (Rule 6), the two gaps,
  Δgap, and the dual-floor bar
- **Under attack** — attacker-optimal evasion rate (the per-flow union over the frozen grid), the
  change in points against the fp32 parent on each side, and `d_evade_gap`

**100 variants carry the clean layer; 48 also carry the attacked one.** The rest say so and name
why — the evasion sweep used a restricted grid by design
(`Security/02_MARGIN_SPEC.md` §5.1): `ccp` 0.4/0.6/0.8, `prune` and `prune_then_int8` at 0.8 only,
plus the point techniques. **The gap is stated, not hidden.**

### ⚠️ A 6× wrong number, caught at build time

The first join keyed the evasion cells on
`(source, pool, family, architecture, technique, level)`. **That key is not unique.** The evasion
summary carries both `fixed_0.5` and `source_calibrated` rows, so a dict silently kept whichever
came last. On `Bot-IoT → IoT-23` MLP(128,64,32) that is **0.110 instead of 0.609 — a 6× error**,
and it would have been displayed as fact in a live demo.

**What caught it:** the build asserts that the joined deltas reproduce the published
`d_evade_same` / `d_evade_cross` / `d_evade_gap` from `gap_cells`. `d_evade_same` matched and
`d_evade_cross` did not, which pointed straight at the cross index.

Fixed by putting **threshold in the key** and filtering to `fixed_0.5` — the threshold the gap
cells use, and the one the clean layer's macro-F1 uses, so the two layers are comparable. The
indexes are now built by a helper that **asserts key uniqueness instead of overwriting**, so a
future duplicate fails loudly rather than silently.

Not added to the §9 register: it never produced output. But it is the strongest argument yet for
asserting a join against a published figure rather than trusting the key.

### What the third axis shows, now that it is clickable

| | |
|---|---|
| Attacked layer established in | **4 cells** |
| Of those, "unseen network hurt more" | **0** |
| Of those, **"own network hurt more"** | **4** |

**The starkest cell, `Bot-IoT → IoT-23` `ccp` 0.4:**

```
seen    9.3%  ->  64.9%  evadable   (+55.6 pts)
unseen  0.4%  ->   0.4%  evadable   ( +0.0 pts)
d_evade_gap  -0.556   ESTABLISHED
```

Compression destroyed evasion-robustness on the network the model was **trained on** and did
nothing at all to the unseen one.

### The disagreement line

Where **both** layers are established the page compares them directly. Three such cells exist:

| Direction | Variant | Clean hurt | Attacked hurt | |
|---|---|---|---|---|
| `NF-BoT-IoT → NF-ToN-IoT` | `ccp` 0.8 | unseen | seen | **OPPOSITE** |
| `NF-ToN-IoT → NF-CIC2018` | `ccp` 0.4 | seen | seen | agree |
| `NF-ToN-IoT → NF-CIC2018` | `ccp` 0.8 | unseen | seen | **OPPOSITE** |

**Two of three point opposite ways**, and the page says so in those words. Where either layer is
unestablished it refuses the comparison rather than drawing one. This is the clearest statement in
the project that *discrimination on natural traffic* and *adversarial reachability* are different
failure modes and must not be blurred.

Dashboard **1.85 MB**, zero external references, verifier passes. Arithmetic re-checked on the
embedded data after the build: **148 grids, 0 failures to close.**

---

## 2026-11-06 (later) — The 2×2 explorer ported from the September prototype, now driven by measured cells.

Reviewed the **Compression Gap Prototype** (artifact `49ff1d28`, 24 Sep — a browser-trained MLP on
**synthetic two-feature traffic**) and ported the ideas it demonstrated that the real dashboard had
never used.

### ⚠️ The dashboard did not contain the 2×2 — the project's central object

The prototype's whole point was the grid: one trained model, **{uncompressed, compressed} × {seen,
unseen}**, four scores, two gaps, one Δgap. The real dashboard had tables, figures and a decision
rule, and **never once showed the 2×2 itself.** That is now the section directly under the
headline cards.

**100 of the 116 cells are selectable** (the 16 fp32 parents are not variants — they are the top
row of every grid).

### Reconstructing all four quadrants, and proving the reconstruction

The Phase 3 summary stores the *cross* side and the deltas, not all four corners:

```
cross_fp32 = mean_cross_f1 - mean_d_cross          (d_cross = variant - fp32)
same_x     = gap_x + cross_x                       (gap = same - cross)
```

**The arithmetic is asserted on every cell at build time, and re-checked on the embedded data
afterwards** — three identities per row, 100 rows, **0 failures**. A grid that silently failed to
close would be a figure that lies, which is exactly the class of error this project logs.

### Four ideas ported, three deliberately refused

| Ported | Why it mattered |
|---|---|
| **The 2×2 grid** | the central object, previously absent |
| **Rule 6 in the display** | macro-F1 never alone — now always beside ROC-AUC and the trivial baseline |
| **A verdict sentence with a dead zone** | the prototype hard-coded ±0.005; this uses **each cell's own conservative floor** |
| **Dark mode + the teal/red/amber palette** | light defines the full token set; dark only redefines, so no colour is defined solely inside a media query |

| Refused | Why |
|---|---|
| IBM Plex via `fonts.googleapis.com` | an **external reference**. `verify_dashboard.py` asserts zero, and the offline guarantee outranks the typography |
| The decision-boundary canvases | they need a 2-feature model. The real models take **6** features, so there is no honest 2-D boundary — drawing one would be a picture of nothing |
| "Predictions changed on unseen network %" | **not stored per cell.** Inventing it is the exact error the register exists for |

### The floor bar — the piece that earns the section

Δgap is drawn against **both** floors on one track, with the conservative floor marked in amber.
A viewer can step from the DecisionTree `ccp` cells to MLP `prune_then_int8` 0.2 on
`NF-BoT-IoT → NF-ToN-IoT` and watch the point the project had to learn the hard way:

```
seen    fp32 0.970  ->  compressed 0.969     (essentially unchanged)
unseen  fp32 0.490  ->  compressed 0.428     (a real drop)
gap          0.4803 ->  0.5411               d_gap +0.0608
primary floor 0.0576  CLEARS
conservative  0.1054  FAILS
```

**The largest Δgap in the entire study is not established.** The grid shows *why* — and that
effect size and statistical security ran in opposite directions.

### One verifier false positive, fixed

`verify_dashboard.py`'s placeholder pattern `\{:[^}]*\}` matched the CSS selector
`{:root:not([data-theme="light"])}` and failed a clean page. Tightened to accept only real format
specs (`[-+ #0-9,._<>^=]*` then an optional type character). **The check that guards the demo must
not cry wolf, or it stops being run.**

Dashboard now **1.84 MB**, still zero external references, verifier passes.

---

## 2026-11-06 — Figures and the demo dashboard built. A WRONG CLAIM about DecisionTree determinism found and corrected (mistake #13).

Four figures and a single self-contained dashboard, all generated from the results JSON. **And a
correction that matters more than the deliverable.**

### ⚠️ Mistake #13 — the limitations section argued the headline finding was impossible

`02_LIMITATIONS.md` L2.1 said: *"DecisionTree and LogisticRegression are deterministic across the
only seed that is varied, so no training-variance estimate exists for them."*

**False for DecisionTree.** `results_phase3_summary.json` records `model_seed_varies: true` and
**13 of 20 DT cells carry a nonzero `sd_d_gap`** (0.0001–0.027). Verified the mechanism directly:
sklearn permutes features at each split, so ties break per seed — **10 model seeds produce 10
distinct trees** on identical data, while LogisticRegression returns **1** identical coefficient
vector.

**The claim contradicted the project's own headline.** All four surviving Phase 3 cells are DT
`ccp` with *interpretable* floors. If DT had no variance estimate, those four cells could never
have been established. The limitations section was arguing that the central finding could not
exist.

**Where it came from, and why that is the interesting part.** `Phase 3/07_CHANGELOG.md:57` and
`EXPERIMENTAL_DESIGN.md` both state it **correctly** — only LR is called deterministic there. The
error was introduced in `00_PROJECT_RECORD.md` §11 while *summarising*, then inherited by the
limitations draft. **This is a new error class: the first twelve were mistakes in measuring or
analysing; #13 was a correct measurement degraded while being summarised.** The lesson is that the
phase changelogs outrank any later summary of them, including the project record.

Corrected in `02_LIMITATIONS.md` L2.1 (now distinguishes the two families and explains why DT's
small variance is what licenses the headline) and in `00_PROJECT_RECORD.md` §11, with #13 added to
the §9 register.

**How it was caught:** a figure script that asserts its own caption. `make_figures.py` claimed "not
one point technique is established" and the assertion failed — 7 are established, all narrowing.
That is the sixth time a check written after an earlier mistake caught a later one.

### Two further errors caught inside the figure work, before anything was published

1. **The non-monotonic fraction disagreed with the published one: 0.4346 vs 0.3991.** The published
   statistic counts one curve per (cell, seed) on the **combined `all` axis only**; the first
   version grouped by every perturbation axis — 4× the population, a different statistic. The
   curve definition now mirrors `evasion_analyse.py::build_seed_rows()` exactly, and the figure
   script **cross-checks itself against the published value on every run** (now agrees to 5.6e-17).
2. **F3 annotated "all 16 pruning variants sit at 0 bytes saved".** Wrong: `prune_then_int8` saves
   28,105 B (big) / 593 B (small). Only the **8** plain `prune` rows sit on the origin, and
   averaging the two groups anchored the arrow at a meaningless x. Corrected, and the script now
   **asserts** every plain-prune row is exactly 0. The sharper point replaced it:
   `prune_then_int8` saves *exactly* what `ptq_int8` alone saves on both architectures — the
   pruning step contributes nothing.

### The figures — `Phase 5/figures/`, provenance in `results_figures.json`

| | Content | Design decision worth defending |
|---|---|---|
| **F1** | gap vs compression level, **one subplot per direction** | Never averaged across directions — `Bot-IoT` feeds two, so averaging double-weights it on the same-network side. Rings mark the conservative-floor survivors |
| **F1b** | the point techniques as bars | **7 of 20 are established and every one is negative.** Established does NOT mean established as a penalty, and the caption now says so |
| **F2** | evasion vs budget | The right panel shows six curves peaking at ε=1.6 then **collapsing to near zero at ε=69** — the clearest statement of non-monotonicity the project has |
| **F3** | bytes saved vs per-flow latency, verdict-coloured | **Log y-axis**: a single 7.1× outlier flattens a linear one, which the first version demonstrated |

### The dashboard — `Phase 5/evidence/dashboard.html`

**One self-contained file, 1.76 MB, zero external references.** Opens in any browser, offline.

**Deliberately not Streamlit**, and the reason is a demo-risk argument rather than a preference: a
viva demo must not depend on a dev server, a free port, a working venv on the machine in the room,
or the network. A static file cannot fail halfway through a presentation. Streamlit is also not
installed and `CLAUDE.md` forbids changing the environment — and `evidence/` was already declared
as the home for "HTML pages for anything shown to the guide", so this is the project's own
convention rather than a new one.

`verify_dashboard.py` checks it before it is shown: self-contained, every image decodes, tags
balanced, no `{}`/`None`/`NaN` leaked into rendered text, figures not newer than the page, and the
five prose figures re-checked against source JSON. **Base64 payloads are stripped before the text
checks** — random base64 contains "None" and "nan" by chance, which produced six false positives on
the first run.

---

## 2026-11-05 (later) — Paper skeleton and limitations section drafted. Every typed figure machine-verified against source JSON.

Two prose documents, plus the verifier that keeps them honest.

| File | What it is |
|---|---|
| `01_PAPER_SKELETON.md` | 9 sections. Each states **the claim**, **the evidence file**, and **the trap** where one exists. Not prose — a structure so that writing is slot-filling, and so an unsupportable claim surfaces now rather than in a viva |
| `02_LIMITATIONS.md` | **9 limitations in 5 groups**, the 12-mistake register, and what the limitations do *not* undermine |
| `scripts/verify_phase5_docs.py` | **38/38 figures matched.** 9 further figures listed as NOT auto-verified with their owning source named |

### The new discipline these documents forced

These are the first Phase 5 artifacts that are **prose rather than generated tables**, so "every
figure is generated, never typed" cannot apply directly. `verify_phase5_docs.py` is the substitute:
each asserted figure is **recomputed from the JSON that owns it**, and the formatted string must
appear verbatim in the document. Errors #5 and #12 were both hand-typed figures in prose; this is
the check that exists because of them.

Two implementation notes worth keeping:
- **Whitespace is collapsed before matching.** The prose is hard-wrapped at 100 columns, so a figure
  straddling a line break would otherwise read as a false mismatch. The first run produced 8 such
  false failures.
- **Figures owned by a changelog rather than a `results_*.json` are listed as unverified with their
  source named, not silently skipped.** 9 of the 47 cited figures are in that category — mostly
  per-cell security headlines and the int8-I/O probe. Honest gap, visible in the output.

### One real defect the verifier caught

The largest-effect Phase 3 cell was written as "`d_gap +0.0608` on MLP(128,64,32)" **without naming
the technique**. It is specifically `prune_then_int8` level 0.2. Left unnamed, a reader would assume
plain pruning or plain int8 — a wrong attribution of the project's single most-quoted
methodological example. Both documents now name it.

### The organising decision in the limitations section

**Every limitation states its direction of bias.** "This study has limitations" tells a reviewer
nothing; "this limitation makes the effect *harder* to detect, so the reported effect is a floor"
tells them which way to adjust. Where the direction is genuinely unknown (L1.1, the six-feature cap)
that is said rather than guessed.

Three limitations are argued as **favourable** rather than apologised for:
- **L1.1** — six features is why the manipulation space could be *derived* rather than *assumed*,
  which is what the realism literature demands. The project's central scope limit is the security
  axis's greatest strength
- **L2.1 / L2.2** — the seed-based floor and the conservative floor both make effects *harder* to
  establish, so every reported effect is a floor
- **L4.1** — record-space perturbation is optimistic for the attacker, so reported robustness is a
  lower bound — the favourable direction for a defensive claim

### The Hooker (2019) framing, written into §2 of the skeleton

Hooker found compression damage **concentrates on a narrow subset** of inputs while top-line
accuracy barely moves. This study's shape is the same, relocated from **across classes** to **across
networks**: 70 of 116 cells show nothing, and the damage lands in 4 cells on one family. **That turns
the 4-of-116 result from a weak finding into a predicted one.**

**Boundary stated explicitly in the skeleton:** Hooker's mechanism is about *memorisation of rare
examples*; this is about *distribution shift between capture environments*. The analogy is
**structural, not mechanistic** — same shape, not demonstrated same cause.

### §8 of the skeleton: nine claims the data CANNOT support

Listed so they cannot creep in during writing — including "compression damages cross-network
generalization" (only 4 of 116 cells, one family), "compression improves generalization" (41 of 46
cells *look* like this; the decomposition kills it), unqualified "pruning is useless" (true only for
dense storage and dense kernels), and any RandomForest figure (not reproducible on sklearn 1.9.0).

**Phase 5 task 3 is now scoped, not written.** The prose is the author's; this is the structure and
the receipts.

---

## 2026-11-05 — Phase 5 opened. The three-way trade-off built; the decision rule DERIVED from it. Security step 4 closed by the same work.

`scripts/tradeoff.py` joins all three measurement axes per (family, architecture, technique, level)
→ `results_tradeoff.{json,md}`. **27 candidate variants, 12 with all three axes measured.**
11 of 11 join checks verified against the source JSONs.

**Security step 4 is closed by this**, because "fold the security axis into Phase 5" and "build the
trade-off" are the same job — the axis is folded in by being in the frame.

### Three design decisions in the joiner

1. **Sign conventions are normalised once, here.** `d_gap` positive = worse, `d_evade` positive =
   worse, `d_unreach` **negative** = worse. Each axis collapses to a single `is_worse` flag so no
   table ever shows two conventions side by side — the exact error that was caught in the evasion
   spec's own pre-registered prediction.
2. **"Established" always means the conservative floor.** Never the point estimate.
3. **The worth-it rule is a declared dict, not an `if`-statement.** It is a judgement call, so it is
   visible, editable, and printed into the generated output. Changing it changes the verdicts and
   shows up in the diff.

### A logic gap found by the first run, and fixed

The rule treated latency **only as a possible gain, never as a penalty**. So `ptq_int8_io` — which
saves the most bytes of any variant but runs **4.9× and 7.1× slower per flow** — was scored as a
pure gain. Added a `latency_regression_pct` clause (10%), and **made a measured penalty outrank an
unmeasured axis**, because the first ordering returned `UNRESOLVED` and buried a penalty that had
actually been measured. Both `ptq_int8_io` rows now read **TRADE-OFF — costs latency**.

### The rule, derived from the rows

| Finding | Evidence |
|---|---|
| **Never prune** | **8 of 8** pruning rows NOT WORTH IT — zero bytes, latency within noise, and Phase 3 measured 32 lost Rule 6 passes |
| **MLP int8 PTQ is free** | **2 of 2** `ptq_int8` rows FREE — +28,105 B and 16% faster on the large arm, no established penalty on any axis |
| **DecisionTree `ccp_alpha` is a real trade-off** | **3 of 3** fully-measured `ccp` rows TRADE-OFF — the only technique that shrinks an artifact (+14,545 B at 0.8) and the only one with established penalties on **both** accuracy and robustness |
| **Never ship int8-I/O per-flow** | both rows TRADE-OFF on latency alone, 4.9×/7.1× slower |
| **Never compress LogisticRegression** | its int8 variant is **148 B LARGER** and changes nothing else |

### ⚠️ The caveat recorded with the rule, not after it

The three axes **do not agree**, and the rule is **correct on the resource axes and silent on a risk
the project measured**:

- Phase 3's accuracy penalty survives on **DecisionTree only** — so "int8 is free" rests partly on
  absence of evidence, not evidence of absence
- Phase 4 found the **runtime matters 102× more than the model** and the per-flow ranking
  **inverts under batching** — a windowed deployment should read a different table
- The security axis found compression damages robustness **more on the own network** than the unseen
  one, reversing the project's thesis; and the MLP this rule recommends is the **least
  evasion-robust family before any compression** (69.5% evadable vs LR's 28.4%)

**Anyone deploying the recommended MLP+int8 gets a cheap, fast model that is also the easiest of the
three families to evade.** That tension is the contribution and must stay in the paper.

**Affects:** new `Phase 5/{00_INDEX.md, 07_CHANGELOG.md, scripts/tradeoff.py,
scripts/results_tradeoff.json, scripts/results_tradeoff.md, evidence/}`. No measurement re-run; no
upstream artifact modified.

---
