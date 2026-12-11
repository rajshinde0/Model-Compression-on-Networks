# Phase 5 — Index

**Phase:** 5 — Analysis, decision rule, paper
**Opened:** 5 November 2026 · **Plan of record:** `../../implementation_plan.md` §5 Phase 5
**Inputs:** Phase 3 (accuracy) · Phase 4 (hardware cost) · Security (robustness) — all complete
**Deadline:** first week of December 2026

---

## Status

| # | Task | Status |
|---|---|---|
| 1 | **The three-way trade-off table** — joins all three axes per compression level | ✅ `scripts/results_tradeoff.md` · **27 rows, 12 with all three axes** |
| 1a | *(Security step 4)* fold the security axis in | ✅ done by the same join — the axis is folded in by being in the frame |
| 2 | **Derive the decision rule** | ✅ derived **from the rows**, not asserted — see `results_tradeoff.md` |
| 3 | Write the paper; fold in **Hooker (2019)** on compression and disparate impact | ◐ **drafted** — `SUBMISSION/paper/main.{tex,docx}`, ~4,900 words, all 9 sections. **37/37 numbers machine-verified.** Needs the author’s edit pass + 10 citation details |
| 4 | Limitations section | ✅ `02_LIMITATIONS.md` — **9 limitations in 5 groups**, each with its direction of bias, plus the 12-mistake register |
| 5 | Finalise the dashboard; rehearse the demo twice | ◐ **dashboard built and verified** (`SUBMISSION/demo/dashboard.html`, self-contained, no server). **Rehearsals outstanding** |
| 6 | End-sem deck | ◐ **layout written** (`SUBMISSION/presentation/SLIDE_LAYOUT.md`, 18 slides + 8 backups). **Deck not built** |

---

## The rule, as derived

> **Compress the MLP with int8 PTQ and stop there.** Never prune. Compress a DecisionTree only if
> artifact size genuinely matters, knowing `ccp_alpha` damages both cross-network accuracy *and*
> adversarial robustness. Never compress LogisticRegression.

**Verdict counts across 27 candidate variants:** 9 NOT WORTH IT · 7 UNRESOLVED · 6 TRADE-OFF ·
5 FREE.

### And the tension the paper must keep

The three axes **do not agree**. The rule is correct on the resource axes and **silent on a risk the
project measured**: the MLP it recommends is the *least* evasion-robust family before any
compression (69.5% evadable vs LogisticRegression's 28.4%). That is the finding, not a flaw in the
rule.

---

## Non-negotiables

1. **The worth-it rule lives in `tradeoff.py` as an editable dict**, printed into the generated
   output. It is a judgement call and must stay visible, not buried in an `if`.
2. **"Established" always means the CONSERVATIVE floor.** Point-estimate-only results are
   *suggestive*. This distinction overturned the Phase 3 headline on 4 Nov.
3. **Sign conventions are normalised once, in the joiner.** `d_gap` positive = worse, `d_evade`
   positive = worse, `d_unreach` **negative** = worse. No table may show two conventions together.
4. **Rows missing an axis are marked, never dropped.** The security sweep used a restricted grid by
   design.
5. Figures are **generated**, never typed. Where a document is **prose** and that is impossible,
   `verify_phase5_docs.py` recomputes each typed figure from its owning JSON instead — and figures
   owned by a changelog rather than a `results_*.json` are **listed as unverified with their source
   named**, never silently skipped.

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `07_CHANGELOG.md` | Append-only. Newest at the top |
| `01_PAPER_SKELETON.md` | The paper structure — claim, evidence file, and trap per section; §8 lists claims the data cannot support |
| `02_LIMITATIONS.md` | 9 limitations, each stating its **direction of bias**; the mistake register; what they do *not* undermine |
| `scripts/tradeoff.py` | The three-way join and the rule → `results_tradeoff.{json,md}` |
| `scripts/verify_phase5_docs.py` | Recomputes every figure typed into the two prose docs from its owning JSON. **38/38** |
| `scripts/make_figures.py` | F1, F1b, F2, F3 → `figures/*.png` + `results_figures.json`. Cross-checks its own non-monotonic fraction against the published one |
| `scripts/build_dashboard.py` | The demo page → `evidence/dashboard.html`. One self-contained file, no server, works offline. Carries the **interactive 2×2×2 explorer**: button controls over 100 measured cells, 48 of which also carry the attacked layer. Ported from the Sep prototype (artifact `49ff1d28`) and extended with the security axis |
| `scripts/verify_dashboard.py` | Pre-demo check: self-contained, images decode, tags balanced, no placeholders, prose figures match JSON |
| `evidence/` | HTML pages for anything shown to the guide |
