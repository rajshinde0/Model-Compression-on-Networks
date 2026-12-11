# 03 — MLP Architecture Decision

**Date:** 6 September 2026 · **Status:** BINDING — referenced from `gate2.py`'s `PREFERRED_MLP`
constant and from the compression scope for Phases 2–4. Deviating from it requires a new entry
here, not a silent code change.

---

## 1. The comparison, generated from `results_phase1_summary.json`

Full table: `Phase 1/scripts/results_mlp_architecture_comparison.md`, produced by
`compute_mlp_architecture_comparison.py`. Re-run that script if the underlying results change —
do not hand-edit the numbers below.

### Per-direction F1 (the 6 study-population candidate directions)

| Source | Target | MLP(32,16) | MLP(64,32) | MLP(128,64,32) | Best |
|---|---|---|---|---|---|
| Bot-IoT | IoT-23 | 0.5365 | 0.5360 | 0.5366 | MLP(128,64,32) |
| Bot-IoT | TON_IoT | 0.5494 | 0.5476 | 0.5456 | MLP(32,16) |
| NF-BoT-IoT | NF-ToN-IoT | 0.5269 | 0.5022 | 0.4896 | MLP(32,16) |
| NF-ToN-IoT | NF-CIC2018 | 0.6390 | 0.6429 | 0.6283 | MLP(64,32) |
| NF-BoT-IoT | NF-CIC2018 | 0.4847 | 0.4788 | 0.4821 | MLP(32,16) |
| UNSW-NB15 | NF-ToN-IoT | 0.4631 | 0.4165 | 0.4118 | MLP(32,16) |

### Aggregate

| Architecture | Params | int8 size (vs. fp32) | Mean F1 | Mean seed std | Mean ROC-AUC | Directions won |
|---|---|---|---|---|---|---|
| MLP(32,16) | 865 | **2.5 KB** | **0.5333** | **0.0353** | **0.6736** | **4 of 6** |
| MLP(64,32) | 2,753 | 8.1 KB | 0.5207 | 0.0371 | 0.6700 | 1 of 6 |
| MLP(128,64,32) | 11,649 | **34.1 KB** | 0.5157 | 0.0428 | 0.6650 | 1 of 6 |

**Every relationship is monotonic across the sweep.** Going from MLP(32,16) → MLP(64,32) →
MLP(128,64,32): mean F1 falls (0.5333 → 0.5207 → 0.5157), mean seed-to-seed std rises (0.0353 →
0.0371 → 0.0428, i.e. the largest network is also the least stable across seeds), mean ROC-AUC
falls (0.6736 → 0.6700 → 0.6650), and int8 size savings rise (2.5 KB → 8.1 KB → 34.1 KB). Bigger is
worse at the task and better for the compression study, with no exception anywhere in the sweep.

## 2. The conflict, stated plainly

`implementation_plan.md`'s architecture-sweep task set two selection criteria: transfer accuracy
**and** compressibility range. On this data those two criteria point in **opposite directions,
monotonically** — there is no architecture in the sweep that is simultaneously among the best
transferers and large enough to matter for compression.

- **MLP(32,16) generalizes best** (highest mean F1, lowest seed variance, wins 4 of 6 directions)
  but its int8 conversion saves only **2.5 KB** — below the resolution of any measurement instrument
  on a Raspberry Pi 3, per `PHASE0_TEAM_REFERENCE.md` §9's own observation that an 865-parameter
  model's compression savings are unmeasurable against interpreter overhead.
- **MLP(128,64,32) is the weakest performer** in the sweep on every metric, but its int8 conversion
  saves **34.1 KB** — the only savings large enough to be a measurable signal against Pi 3 overhead.

## 3. The decision

**MLP(128,64,32) remains the compression subject for Phases 2–4**, chosen for measurability despite
being the weakest transferer in the sweep. This is a deliberate trade — the project cannot study a
compression effect it cannot measure, so accuracy is not the deciding criterion here; compressibility
is.

**MLP(32,16) is reported alongside as the accuracy reference.** It is already trained (10 seeds, all
4 sources, `Phase 1/models/`), so carrying it forward as a comparison point costs nothing further.

## 4. Why this is safe — it does not move Gate 2

Checked directly against `results_gate2_verdict.json`: `any_mlp_arch_pass` equals
`mlp_128_64_32_pass` on **all seven** evaluated directions (0 mismatches, verified 6 Sep). In every
direction, either all three swept architectures pass together or all three fail together — there is
no direction where picking a different architecture would have changed the smooth-family verdict.
**The architecture choice therefore carries no suspicion of having been made to help the gate**: Gate
2's population (4 of 7, 3 in Panel 1) is identical regardless of which of the three architectures had
been designated `PREFERRED_MLP`.

## 5. Where this is wired into code

`Phase 1/scripts/gate2.py`, the `PREFERRED_MLP` constant — see the comment there pointing back to
this document. Changing that constant is a study-design decision and must come with a new entry in
this file, not a silent edit.

## 6. The limitation this creates — state it as an inherited design cost, not a small feature set

**The trade-off in §2 is not an unlucky choice of architecture. It is a cost inherited from the
cross-network design itself, and it should be written up that way.** The causal chain is short and
each link is forced by the one before it:

1. **The study is cross-network by definition** — train on one capture, test on a different one. That
   is the research question; it is not negotiable.
2. **Cross-network forces feature alignment across three different flow extractors** — Zeek (TON_IoT,
   IoT-23), Argus (Bot-IoT, UNSW-NB15) and NetFlow (the NF-* family). A feature must mean the same
   thing in all three to be usable.
3. **Only six features survive that intersection** (`proto`, `duration`, `src_bytes`, `dst_bytes`,
   `src_pkts`, `dst_pkts` — Rule 5). Everything richer is either absent from one extractor, defined
   incompatibly, or leaks the label (Rule 4).
4. **Six features is a task that needs very little capacity.** MLP(32,16) at 865 parameters is the
   best transferer in the sweep on 4 of 6 directions, and is *more* seed-stable than anything larger.
   The task is simply not hard enough, in representational terms, to reward a bigger network.
5. **But compression only becomes measurable at a size the task does not need.** int8 on MLP(32,16)
   saves 2.5 KB — below any instrument's resolution against ~20–100 µs of Pi 3 interpreter overhead.
   Reaching a measurable 34.1 KB requires MLP(128,64,32) at 11,649 parameters, which §1 shows is the
   *worst* performer in the sweep on every metric.

**Therefore: any model large enough for compression to be measurable on this task is already
over-parameterised for it.** The compression study is necessarily conducted on a network the task
does not need — that is the honest framing, and it is a consequence of choosing a cross-network
design, not of choosing a small feature set or a careless architecture.

**How to write it up.** Not as "we only had six features" (which reads as a data-collection failure),
but as: *a cross-network design over heterogeneous extractors admits only a low-dimensional aligned
feature space; the resulting task is satisfied by models far smaller than those at which compression
effects become instrumentable; consequently the compression results characterise an
over-parameterised regime, and would not transfer unchanged to a richer single-network feature
space.* That is a real bound on external validity and belongs in the limitations section.

**Related, same root cause:** NF-BoT-IoT's 3.89 samples per parameter against this architecture
(`Phase 0/06_PREPROCESSING_CONTRACT.md` Rule 12c) — the architecture cannot be shrunk to improve that
ratio without losing the measurability that motivated choosing it, and the pool cannot be grown
because it is dedup-limited under the same six-feature contract (Rule 12a). The two constraints close
on each other.
