# End-sem presentation — slide layout

**Status:** layout only. The deck itself is not built yet.
**Target:** 18 slides · ~15 min talk + 5 min questions. Cut list at the bottom for a 10-min slot.

**Every figure named here already exists** in `SUBMISSION/paper/figures/` or is a live view of
`DOCUMENTATION/Phase 5/evidence/dashboard.html`. **Nothing new needs generating.**

**One rule for the whole deck: no number on a slide that is not in the paper.** The paper is
machine-verified against source JSON; the deck inherits that only if it quotes the paper.

---

## The spine — decide this before touching slide 1

A panel remembers one sentence. Make it this:

> **"Compression's damage is real but narrow, the hardware cost is dominated by something other
> than the model, and the security axis points the opposite way. I measured three things and they
> disagree — so the deployment rule has to be built on the disagreement."**

**Do not open with "compression hurts cross-network generalization."** You will be asked for the
effect size, and the honest answer — 4 of 116 cells — sounds like a retreat if the claim came
first. Lead with the three-axis framing and the narrowness becomes a *finding*, not a shortfall.

---

## Act 1 — the question (slides 1–4, ~3 min)

| # | Slide | Content | Visual |
|---|---|---|---|
| **1** | **Title** | Full title · your name · VIT · guide's name · date | Clean. No clip art |
| **2** | **The problem in one picture** | A detector trained on network A, compressed to fit a Pi, deployed on network B. Three arrows, three labels | Simple diagram — build this one |
| **3** | **Why it matters** | Standard practice: compress → check accuracy on held-out *training* distribution → ship. **If compression damages generalization unevenly, that check is blind to it** | Text + the one-line validation flow |
| **4** | **What was already known** | Hooker (2019): compression damage **concentrates**, aggregate accuracy misses it. Measured across *classes*. **I ask whether the same happens across *networks*** | Hooker citation + a one-line contrast |

**Slide 4 is load-bearing.** It converts your narrow result from weak to *predicted*. Say the
boundary out loud: *"same shape, not demonstrated same cause."*

---

## Act 2 — what I built (slides 5–8, ~4 min)

| # | Slide | Content | Visual |
|---|---|---|---|
| **5** | **The constraint nobody expects** | 8 datasets screened, 50 directions. **Zero pairs transfer both ways.** Structural, not bad luck: good source = attack-rich = useless target | The Bot-IoT/NF-CIC2018 source-vs-target table from the paper |
| **6** | **The study population** | 4 directions from **3 sources**. `Bot-IoT` feeds two → 4 unseen but only 3 seen measurements → **everything is paired, never averaged** | 4 arrows, Panel 2 marked |
| **7** | **The 2×2, then the 2×2×2** | One parent × {uncompressed, compressed} × {seen, unseen} × {clean, attacked}. Δgap = gap(compressed) − gap(fp32) | **Live dashboard** — the explorer section |
| **8** | **Scale** | 783 variants · 116 accuracy cells · 279 artifacts on a real Pi · 5,192 + 19,234 security records | Four big numbers, nothing else |

**Slide 7 is your demo moment.** Open the dashboard, land on the default cell, click one level.
Rehearse this twice — see the demo checklist below.

---

## Act 3 — the three axes (slides 9–14, ~5 min)

### Axis 1 — accuracy

| # | Slide | Content | Visual |
|---|---|---|---|
| **9** | **The decomposition** | 116 → 70 NULL → 46 detectable → 41 "narrowed" → **but 21 of those are the same-network side degrading** → 4 established | The decomposition table from the paper (Table I) |
| **10** | **The trap** | The **largest** effect in the study is the one that **fails**: d_gap +0.0608, clears primary floor by 1.06×, fails conservative. **Effect size and statistical security ran opposite ways** | F1 — rings mark the survivors |

**Slide 10 wins you more credit than slide 9.** It shows you tried to break your own result.

### Axis 2 — hardware

| # | Slide | Content | Visual |
|---|---|---|---|
| **11** | **Three predictions refuted** | Pruning: 0 bytes, 8/8 cells. Memory: can't separate variants, framework is ~892× the model. Runtime: matters **102×** more than the model | Three rows, each a struck-through assumption |
| **12** | **The inversion** | Smallest artifact (LR, 1,529 B) is the **slowest** thing measured. DT is 33× slower per flow and **2.6× faster** at batch 1024 | F3 — the trade-off scatter |

### Axis 3 — security

| # | Slide | Content | Visual |
|---|---|---|---|
| **13** | **The threat model is defensible by construction** | Only **3 of 6** features attacker-controllable, upward only. The manipulation space is small enough to **enumerate**, not assume. **The project's biggest limitation is this axis's strength** | The 3-feature cone, drawn simply |
| **14** | **The reversal** | `ccp_alpha`: 0.4% → **100%** evadable. **But 7 of 7 established gap cells say the model's OWN network was hurt more** — the reverse of the clean-traffic pattern | The Bot-IoT→IoT-23 numbers: seen 9.3% → 64.9%, unseen 0.4% → 0.4% |

**Slide 14 is the most interesting slide in the deck.** Do not rush it.

---

## Act 4 — the answer (slides 15–18, ~3 min)

| # | Slide | Content | Visual |
|---|---|---|---|
| **15** | **The decision rule** | *Compress the MLP with int8 PTQ and stop. Never prune. Compress a DT only if size matters. Never compress LR.* Each clause traced to rows: 8/8, 2/2, 3/3, 148 B larger | The rule in a box + the verdict tally |
| **16** | **What the rule does NOT cover** | It is correct on resources and **silent on a risk I measured**: the MLP it recommends is the **least evasion-robust family before any compression** (69.5% vs LR's 28.4%) | One sentence, large |
| **17** | **Limitations, with direction of bias** | 6 features (undetermined) · 4 directions (narrows generality, doesn't inflate) · LR unmeasurable (silent, not negative) · record-space attacks (conservative for defence) · **energy unmeasured** | Table: limitation → direction of bias |
| **18** | **Conclusion** | Three axes, three answers. Narrow but real penalty; runtime dominates cost; robustness reverses. **A rule built on the assumption they agree would be confidently wrong** | The spine sentence, nothing else |

**Slide 16 is the one that separates you from a project that just reports results.** Volunteering
the gap in your own recommendation is the strongest credibility move in the deck.

---

## Backup slides — do not present, keep for questions

| # | Topic | Have ready because |
|---|---|---|
| B1 | **The 12-mistake register** | *"How do I know these numbers are right?"* Five of twelve were caught by a check that existed because of an earlier mistake |
| B2 | **The conservative floor** | *"Why 4 cells and not 5?"* χ² at n=3 inflates sd by 6.28× |
| B3 | **Non-monotonic evasion** | *"Why is the evasion number a lower bound?"* 39.9% of curves; F2 right panel |
| B4 | **Why a Pi 3 and not a Pi 5** | A faster board hides kB-scale differences in timing noise. **Design choice, not a limitation** |
| B5 | **Why MLP(128,64,32)** | The only swept architecture whose int8 saving is measurable on a Pi 3 |
| B6 | **fp32 TFLite = Keras at +0.000000** | *"Could this be a conversion artifact?"* No, and here's the check |
| B7 | **Why no RandomForest** | Not reproducible on sklearn 1.9.0; one direction was dropped because its pass had been RF-carried |
| B8 | **Energy** | Blocked on an inline USB meter. Cannot be inferred from latency |

---

## Questions you will be asked — rehearse these four

**"Only 4 of 116 cells. Isn't that a negative result?"**
No — it is Hooker's result in a new domain. Compression damage concentrates; a study reporting
only aggregate accuracy would have concluded it was harmless. The 70 nulls are a finding.

**"Why didn't you use more datasets?"**
I screened 8 and 50 directions. 46 failed on *measurement*, not effort — zero two-way transfer
exists in that population. Adding datasets is a different study.

**"Your security result contradicts your thesis."**
It does, and that is in the paper in those words. Discrimination on natural traffic and
adversarial reachability are different failure modes. Reporting them as one would be wrong.

**"Why should I trust these numbers?"**
Every figure is generated from a results file; a verification script recomputes each number in
the paper from the JSON that owns it — 37 of 37. And twelve errors are logged, including two that
cost me findings I wanted.

---

## Demo checklist — rehearse twice, per the Phase 5 task

1. `python verify_dashboard.py` → PASS *(before the room, not in it)*
2. Open `dashboard.html` — **offline**, no server, no terminal visible
3. It lands on `Bot-IoT → IoT-23 · ccp 0.4`. Both grids populated. **Say the two numbers:** clean
   barely moves; attacked goes 9.3% → 64.9% on the *seen* network
4. Click `ccp` 0.8 → the disagreement line appears: clean says unseen, attacked says seen
5. Click `prune` 0.2 → "not measured", and explain the restricted grid *as a design choice*
6. Scroll to F3 → the pruning cluster on the origin
7. **Close the laptop.** Do not keep scrolling while answering questions

**Failure plan:** if the browser misbehaves, the figures are standalone PNGs in
`SUBMISSION/paper/figures/`. Have that folder open in a second window.

---

## If you only get 10 minutes

**Cut:** 3, 6, 8, 11, 17. **Merge** 9+10 into one decomposition slide.
**Never cut:** 5 (zero two-way transfer), 10 (the trap), 14 (the reversal), 16 (what the rule
misses). Those four are the talk.

---

## Build notes for when we make the deck

- **16:9.** Dark text on light; the figures are light-background PNGs
- **One idea per slide.** The numbers above are speaker notes, not bullet walls
- Figures: use the PNGs at 160 dpi from `SUBMISSION/paper/figures/` — do not screenshot them
- Slide numbers on every slide **except the title** — a panel refers to them by number
- Put the spine sentence in the footer of slides 15–18
