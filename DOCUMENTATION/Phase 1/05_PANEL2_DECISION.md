# 05 — Panel 2 Decision: Option A

**Date:** 6 September 2026 · **Status:** DECIDED, binding. Blocks Phase 2 until recorded — done here.

---

## 1. What was pre-registered

**Original rationale**, `Phase 0/09_OPTION_B_SCOPE.md` (23 Aug, frozen — recorded the design correctly
for its date, at the 9-direction population then in scope):

> If compression makes models more conservative (it generally does), performance on an 88%-benign
> target could *improve* under compression for reasons that have nothing to do with generalization...
> Panel 1 carries the headline claim. Panel 2 is the robustness check. If the two panels agree, the
> finding is strong... If they disagree, *that divergence is the most interesting result in the
> project* — it would show that measured compression robustness depends [on target class balance].

**Current numeric pre-registration**, `implementation_plan.md` §2 (fixed 23 Aug, before any
compression result exists — the split itself, not its membership, is what's pre-registered):

> | Panel | Directions | Targets | Target benign % | Role |
> | **Panel 1** | 4 | IoT-23, TON_IoT, NF-ToN-IoT | 3.6 – 36.0% | **carries the headline claim** |
> | **Panel 2** | 2 | NF-CIC2018 | 88.0% | robustness check |

Panel 1 = directions with IoT targets. Panel 2 = directions targeting NF-CSE-CIC-IDS2018 at 88.02%
benign, acting as a robustness check against compression-induced conservatism being rewarded by
target class imbalance. The population and panel membership were expected to move as Gate 2 ran on
real data — the panel *structure* and its role were fixed in advance; the panel *sizes* were not.

## 2. What survived Gate 2

Read directly from `Phase 1/scripts/results_gate2_verdict.json` (not from memory), 6 Sep:

| Source → Target | Panel |
|---|---|
| Bot-IoT → IoT-23 | Panel 1 |
| Bot-IoT → TON_IoT | Panel 1 |
| NF-BoT-IoT → NF-ToN-IoT | Panel 1 |
| NF-ToN-IoT → NF-CIC2018 | Panel 2 |

`n_directions_passing: 4`, `panel1_passing: 3`. **Confirmed: Panel 1 = 3, Panel 2 = 1.**
`NF-BoT-IoT → NF-CIC2018` — the second originally-Panel-2 candidate — failed Gate 2 under all three
model families (DecisionTree, logistic regression, and every swept MLP architecture; see
`07_CHANGELOG.md`'s Gate 2 entries).

## 3. Why n=1 breaks a robustness check

A robustness check works by comparing the *shape* of one panel's gap-vs-compression behavior against
another's — does the pattern seen in Panel 1 hold, weaken, or invert in Panel 2's different
target-balance regime. That comparison requires Panel 2 to have enough directions that a pattern
*within* it can be distinguished from one direction's own idiosyncrasy. With a single direction,
there is no internal spread to check against — any curve `NF-ToN-IoT → NF-CIC2018` produces is
indistinguishable from that direction's own noise, seed sensitivity, or peculiarities of that
specific source/target pair. It cannot answer "does this happen generally on benign-heavy targets,"
only "what happened on this one flow." That is not what a robustness check is for.

## 4. The decision — Option A

**Keep the pre-registered Panel 1 / Panel 2 split exactly as registered. Demote Panel 2 from
"robustness check" to "a single benign-heavy-target observation, reported descriptively."**

### Rejected alternatives

| Option | Why rejected |
|---|---|
| **B — Re-admit `NF-BoT-IoT → NF-CIC2018` to restore n=2** | It failed Gate 2 under all three model families on real, corrected v2.1 data. Re-admitting a failed direction after seeing which directions failed is relaxing a pre-registered bar in response to its own result — precisely what pre-registration exists to prevent. Doing it here would retroactively undermine every other pre-registered decision this project has made under the same discipline (the Gate 2 criterion restatement, the `NF-BoT-IoT → NF-UNSW` admission rule). |
| **C — Merge Panel 2 into Panel 1 / dissolve the split** | Removing a pre-registered control after the fact is worse than demoting it. The class-imbalance concern the split guards against — compression-induced conservatism being over-rewarded on an 88%-benign target — is real and does not go away because Panel 2 shrank. Folding `NF-ToN-IoT → NF-CIC2018` into the Panel 1 headline would let a benign-heavy-target artifact contaminate the main curve, exactly what the panel split was built to prevent. |
| **D — Leave Panel 2 labeled "robustness check," unchanged** | This is the option being rejected by writing this record at all. Reporting a single direction's curve with the evidentiary weight of a "robustness check" — implying it demonstrates a general pattern on benign-heavy targets — is not supportable per §3 above and would misrepresent what n=1 can show. |

**Chosen (A):** keep the structure, keep the direction, correct only the *label* on what it's
evidence of.

## 5. Timing — verified before any Phase 2 output exists

Checked directly against the filesystem, 7 Sep 2026:

- `Phase 1/models/` contains 144 files across exactly 5 family/architecture combinations:
  `decision_tree_default`, `logistic_regression_default`, `keras_mlp_32-16`, `keras_mlp_64-32`,
  `keras_mlp_128-64-32` — all fp32 base models from Phase 1 training. No filename carries a
  quantization, pruning, or compression-level suffix.
- No `.tflite` file exists anywhere in the project.
- No directory or file matching `*phase2*`/`*quant*`/`*prune*`/`*int8*`/`*compress*` exists anywhere
  under `Phase 1/`.

**No Phase 2 compression variant has been trained.** This decision is made before any compression
result exists, satisfying the pre-registration timing requirement it is itself enforcing.

## 6. What is given up

`implementation_plan.md` §9 (risk register) currently states that Panel 1/Panel 2 divergence is
*"not a risk — this is the best available outcome... write it up as a primary contribution."*
**That claim is withdrawn, stated plainly as a lost contribution, not an omission.** A single
direction cannot "diverge" from another panel in any statistically supportable sense — any observed
difference is one data point, not a pattern. The project loses the chance to report
target-balance-dependent compression robustness as a primary finding. `NF-ToN-IoT → NF-CIC2018`'s
compression curve may still be reported, but only as a descriptive single-direction observation
alongside the Panel 1 headline — never as evidence that the effect generalizes across benign-heavy
targets.
