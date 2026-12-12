# How to Read Your Own Dashboard

A field guide to `SUBMISSION/demo/dashboard.html` — every section, every figure, every headline
number, and the vocabulary you need to talk about any of it without looking it up.

---

## 1. The project, in one page

**The question:** IoT intrusion-detection models get compressed to fit cheap edge hardware (a
Raspberry Pi, say). Compressed models also get deployed on networks they weren't trained on — every
home and office network looks different. Nobody had measured whether compression makes that second
problem *worse*. This project did.

1. **Screen for transfer.** Across 8 public IoT datasets and 50 valid train→test directions, zero
   pairs transfer in both directions — a dataset that's a good source (attack-rich) is structurally a
   bad target (no benign traffic left to score against), and vice versa. Four directions survived a
   pre-registered feasibility gate and became the study population.
2. **Compress everything, three ways.** 783 compressed variants across three model families
   (DecisionTree, LogisticRegression, Keras MLP) using int8 quantization (post-training and
   quantization-aware), magnitude pruning, and DecisionTree-specific cost-complexity pruning.
3. **Measure three axes, not one.** *Accuracy* — does the same-vs-unseen-network gap widen after
   compression? *Hardware* — what does compression actually cost on a real Raspberry Pi 3 B+?
   *Security* — does compression make the model easier to fool with a realistic adversarial attack?
4. **Join the three axes into one decision rule** — and show, explicitly, where that rule has a
   blind spot.

> **The one sentence to say out loud if you only get one:** "Compression's damage to accuracy is
> real but narrow, its cost on hardware is dominated by something other than the model, and its cost
> to security runs in the *opposite* direction from the accuracy story — I measured three things and
> they disagree, so the deployment rule has to be built on that disagreement."

---

## 2. Reading the dashboard, top to bottom

### The banner: the decision rule

The first thing on the page is the rule itself:

> *"Compress the MLP with int8 PTQ and stop there. Never prune. Compress a DecisionTree only if
> artifact size genuinely matters, knowing `ccp_alpha` damages both cross-network accuracy and
> adversarial robustness. Never compress LogisticRegression."*

Directly under it: the rule is correct on resource axes and **silent on a risk the project
measured** — the MLP it recommends is the *least* evasion-robust family before any compression at
all. That caveat is deliberately inseparable from the rule — it's the whole point of the project,
not an afterthought.

### Three stat cards, one per axis

| Axis | Headline | What it means |
|---|---|---|
| 1 — accuracy | **4 of 116** | cells survive the conservative noise floor — all four DecisionTree `ccp_alpha`. 70 cells show nothing at all. |
| 2 — hardware | **102×** | the inference *runtime* costs more than the model itself. Pruning saves zero bytes; memory can't tell variants apart. |
| 3 — security | **0.4%→100%** | evadable after `ccp_alpha` — but the cross-network pattern *reverses* here: the model's own network got hurt more. |

### The 2×2×2 explorer

The dashboard's centrepiece — a live, clickable view into any one of the measured variants. Four
rows of buttons pick a cell:

- **Direction** — which source→target network pair (e.g. `Bot-IoT→IoT-23`). A dot next to a direction
  means it also carries the under-attack layer.
- **Model** — DecisionTree, LogisticRegression, or one of the two MLP architectures.
- **Technique** — which compression method (`ccp_alpha`, `prune`, `prune_then_int8`, `ptq_int8`,
  `ptq_int8_io`, `qat_int8`, `wq_int8`).
- **Level** — the sparsity/pruning level, where the technique has one.

Every combination renders as two stacked grids:

- **Clean traffic** — macro-F1 at a fixed 0.5 threshold, for the uncompressed parent and the
  compressed variant, each scored on the *seen* network and the *unseen* one. The gap
  (seen−unseen) is shown for both, and **Δgap** — the number the whole project is actually about —
  is the change in that gap after compression. A bar underneath shows Δgap against two statistical
  floors (see glossary).
- **Under attack** — the same seen/unseen structure, but the number is the attacker-optimal evasion
  rate instead of F1. Only variants with the dot carry this layer, because the evasion sweep
  deliberately used a smaller grid.
- Where both layers exist for the same cell, a line underneath says whether they **agree or
  disagree** on which side got hurt more — this is where you can show, live, that clean-traffic
  damage and adversarial damage are not the same phenomenon.

> **The cell worth clicking to first, if asked to demonstrate:** `NF-BoT-IoT→NF-ToN-IoT`,
> DecisionTree, `ccp_alpha`, level `0.8`. This is one of the four cells carrying the project's only
> established accuracy finding.

### "What compression buys, against what it costs"

Figure **F3** (the trade-off scatter) sits here, followed by a full table — every one of the 27
candidate variants that had enough measured data to classify, with bytes saved, latency ratio vs.
the fp32 parent, how many of the three axes were measured, and a verdict:

- **FREE** — no established cost on any axis
- **TRADE-OFF** — buys something, costs something, both measured
- **UNRESOLVED** — not enough axes measured to call it
- **NOT WORTH IT** — costs without a matching benefit

Tally across all 27: **9 NOT WORTH IT · 7 UNRESOLVED · 6 TRADE-OFF · 5 FREE.** The thresholds that
decide each verdict are a declared, editable dictionary in `tradeoff.py` — not a hard-coded
if-statement — specifically so a reviewer who disagrees with where the line is drawn can move it
and recompute.

### Axis 1, 2, 3 — the deep dives

Each axis then gets its own section with a table and 1–2 figures. These mirror sections 3 and 4
below.

### "Claims the data cannot support"

A table of eight tempting one-line conclusions — each with the specific reason it overreaches. This
exists so none of them accidentally end up in your mouth during Q&A. Worth reading end to end once
before you present; the full list is reproduced in section 4 below.

### Provenance footer

The very bottom of the page lists, section by section, exactly which `results_*.json` file produced
every number above it. If anyone asks "where does that number come from," the honest answer is
always in this table — not memory.

---

## 3. The four figures

**F1 — generalization gap vs. compression level.** One subplot per direction, never averaged
(`Bot-IoT` feeds two directions, so averaging would double-count it). Rings mark the cells that
survive the *conservative* floor — the four real findings. *Say:* "most of this plot is noise around
zero; the four ringed points are the only ones I'd stake a claim on."

**F1b — the point techniques, as bars.** Point techniques (`ptq_int8`, `qat_int8`, `wq_int8` — the
ones with no sparsity dial) shown as bars. 7 of 20 are statistically established, and **every one of
the seven is negative** — not a single point technique widened the gap. *Say:* "where int8
quantization alone has a measurable effect, it's never the bad direction."

**F2 — evasion rate vs. attack budget.** Evasion rate climbing as the attacker's perturbation budget
increases — except it doesn't always climb. 39.9% of the 1,298 (cell, seed) curves are
*non-monotonic*: a bigger budget sometimes pushes a flow back into the attack region. *Say:* "this is
why I report the per-flow union across all six budgets as the real evasion rate, not just the
biggest budget — a single number from one budget would be a lower bound someone could quietly
cherry-pick."

**F3 — bytes saved vs. latency ratio.** Every variant plotted by how much file size it saves against
how its latency compares to its fp32 parent (log scale on the latency axis, because one 7.1× outlier
would otherwise flatten everything else). The eight plain-pruning variants sit exactly on the origin
— zero bytes, zero latency change. *Say:* "pruning alone doesn't even show up on this chart as a dot
worth looking at."

---

## 4. Every finding, as a quick reference

### Axis 1 — accuracy

| Step | Cells | Meaning |
|---|---|---|
| Total measured | 116 | direction × family × technique × level |
| Below the cell's own noise floor | 70 | reported as NULL — a result, not an omission |
| Detectable | 46 | of which 41 look like they "narrowed" the gap |
| …but same-network side degraded instead | 21 | the gap shrank for the *wrong* reason |
| …cross-network side genuinely improved | 18 | only 6 of these are real ranking gains, not calibration |
| Survives the conservative floor | 27 | sd can be inflated 6.28× at n=3 seeds |
| **Established as a widened gap** | **4** | **all four: DecisionTree `ccp_alpha`** |

> **The trap:** the single largest Δgap measured anywhere in the study (+0.0608, MLP(128,64,32)
> `prune_then_int8` level 0.2) is the *one* cell that fails the conservative floor, clearing its
> primary floor by only 1.06×. Effect size and statistical confidence pointed opposite ways — never
> rank Δgap by magnitude alone.

### Axis 2 — hardware (Raspberry Pi 3 B+, 279 artifacts, 342 runs, 0 discarded)

| Assumption | What the hardware actually said |
|---|---|
| Pruning shrinks the model | 8 of 8 cells: byte-identical size, latency within 0.12–0.43% |
| int8 is always faster | only on the big MLP (0.835×); 0.994× — nothing — on the small one |
| Smaller models use less memory | all 24 cells land in 42,767–43,682 kB; the framework is ~892× the model |
| The smallest file is the fastest | inverted — LogisticRegression (1,529 B) is also the slowest thing measured |
| Per-flow speed ranking holds at any batch size | inverts — DecisionTree is 33× slower per flow but 2.6× *faster* at batch 1024 |

### Axis 3 — adversarial robustness

- **The headline:** 99.6%→0.0% unreachable flows after `ccp_alpha`, Bot-IoT cross-network — 66× its
  conservative floor.
- **The reversal:** 7 of 7 established cells say compression hurt the model's *own* network more
  than the unseen one.
- **Before any compression:** 28% / 48% / 69% evadable for LogisticRegression / DecisionTree / MLP —
  a 40-point spread before you've compressed anything.

Only 3 of the 6 shared features are attacker-controllable, and only upward: `duration`,
`src_bytes`, `src_pkts`. A 16-query adaptive attacker (measured separately, outside the main threat
model) gains +0.391 mean / +0.743 max evasion — the headline numbers assume no such feedback
channel.

### Eight claims the data cannot support

| Tempting claim | Why it fails |
|---|---|
| "Compression damages cross-network generalization" | Only 4 of 116 cells, one family, no MLP evidence |
| "Compression *improves* generalization" | 41 of 46 cells look this way; decomposition shows 21 are same-network degrading, not real gains |
| "Pruning is useless," unqualified | True for dense storage and dense kernels specifically — scope it |
| "int8 is free," unqualified | Free on resource axes; the recommended MLP is the least evasion-robust family |
| "Compression hurts the unseen network more," adversarially | Reversed — 7 of 7 cells say the model's own network was hurt more |
| "LogisticRegression is unaffected by compression" | It's statistically unmeasurable on this seed design — a different claim entirely |
| "Memory savings matter on this edge device" | Measured: the framework alone is ~892× the size of the model |
| Any RandomForest figure | Not reproducible on this environment's scikit-learn 1.9.0 |

---

## 5. Glossary

**macro-F1** (*metric*) — The F1-score (harmonic mean of precision and recall) averaged equally
across the benign and attack classes, instead of weighted by how many of each exist. This is the
project's headline accuracy metric *because* it punishes a model that ignores the rare class — which
plain accuracy would reward.

**Trivial baseline** (*metric*) — The score you'd get by predicting the same label for every single
flow — whichever of "always attack" or "always benign" scores higher on that specific test set.
Reported beside every macro-F1 because on an imbalanced set like `Bot-IoT`, answering "attack" to
everything scores 99.94% — a number that looks great and means nothing.

**ROC-AUC** (*metric*) — The probability that a model ranks a random attack flow above a random
benign flow, independent of any decision threshold. 0.5 is chance; below 0.5 means the ranking is
backwards. Reported because a model can beat the trivial baseline on macro-F1 through a lucky 0.5
threshold while still ranking traffic the wrong way round — ROC-AUC catches that, macro-F1 alone
doesn't.

**Same-network / cross-network** (*design*) — **Same-network** (also "seen"): the model is tested on
held-out traffic from the *same* network it was trained on — the accuracy ceiling.
**Cross-network** ("unseen" or "target"): tested on a completely different network's traffic. The
whole project exists to measure what happens to the gap between these two when you compress the
model.

**Generalization gap, Δgap** (*the core metric*) — `gap = macro-F1(same-network) −
macro-F1(cross-network)` — how much worse the model does on a network it's never seen. `Δgap =
gap(compressed) − gap(uncompressed)` — the number the entire project is built around. A positive
Δgap means compression cost *more* on the unseen network than on the familiar one.

**Quantization: PTQ, QAT, int8** (*compression technique*) — Shrinking a model's numbers from 32-bit
floats down to 8-bit integers (int8), roughly a 4× size cut on the weights. **PTQ** (post-training
quantization) does this to an already-trained model. **QAT** (quantization-aware training) simulates
the int8 rounding *during* training so the model adapts to it. Both need a small **representative
dataset** from the *source* network (never the target) to calibrate the rounding ranges correctly.

**Pruning, and ccp_alpha** (*compression technique*) — **Magnitude pruning**: zeroing out the
smallest-magnitude weights in a neural network, at a chosen sparsity level (20/40/60/80%). In this
project it saved zero bytes, because the file format stores dense arrays regardless of how many
entries are zero. **Cost-complexity pruning (`ccp_alpha`)** is a completely different,
DecisionTree-specific technique — it removes whole decision nodes/branches, which *does* shrink the
file, and is the only technique in the project with an established accuracy and security cost.

**Conservative floor vs. primary floor** (*statistics*) — Every Δgap is checked against the smallest
effect that direction can reliably detect, estimated from how much the result wobbles across random
seeds. The **primary floor** uses that wobble (standard deviation) directly. The **conservative
floor** inflates it by a statistical correction (up to 6.28× at just 3 seeds) to account for how
unreliable a standard deviation estimated from so few seeds really is. Only results clearing the
conservative floor are called "established"; clearing only the primary floor is "suggestive."

**Feasible cone / perturbation budget** (*security*) — The adversarial attack only moves 3 of the 6
shared features — `duration`, `src_bytes`, `src_pkts` — and only upward, because those are the only
three a real attacker actually controls (the other three are the victim's own responses). The
**budget** (ε) controls how far: six fixed values from 0.12 to 69.0, frozen *before* any attack
result was looked at.

**Evasion rate / unreachable fraction** (*security metric*) — **Evasion rate**: the share of attacks
the model originally caught that a perturbation within the feasible cone can flip to "benign."
**Unreachable fraction**: the flip side — how many attacks *stay* caught no matter how the attacker
spends their budget. Both were measured independently and agree with each other.

**FREE / TRADE-OFF / UNRESOLVED / NOT WORTH IT** (*verdict labels*) — The four possible verdicts for
a compressed variant, decided by a declared, editable rule (not a one-off judgement): **FREE** — buys
a resource, costs nothing established on any axis. **TRADE-OFF** — buys something and costs
something, both actually measured. **UNRESOLVED** — too few axes measured to call it either way.
**NOT WORTH IT** — costs without a matching measured benefit.

**Panel 1 / Panel 2** (*study design*) — The four study directions were split into two groups
*before* any result was seen. **Panel 1** (three directions) carries the headline claims. **Panel 2**
(one direction, an 88%-benign enterprise target) is reported separately and descriptively, because a
single direction can't support a general claim on its own — it's shown, not hidden, but never
averaged into Panel 1's numbers.

**Same-network vs. cross-network, for the security axis** (*careful distinction*) — Easy to conflate
with the accuracy axis's same/cross split, but they measure different things. On **accuracy**,
compression's established penalty lands on the *unseen* network. On **security**, it reverses — the
established evasion/unreachability damage lands on the model's *own* network instead. Reporting
these as one pattern would be the single easiest mistake to make live — the dashboard's "crosstalk"
line exists specifically to call this out.

---

*Built from the same source files the dashboard cites in its own provenance table. Nothing here was
typed from memory of the numbers — every figure was read directly from `dashboard.html` and the
underlying `results_*.json` files.*
