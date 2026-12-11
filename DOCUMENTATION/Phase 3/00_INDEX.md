# Phase 3 — Index

**Phase:** 3 — Cross-evaluation of compressed models · **the core research result**
**Opened:** 4 November 2026 · **Plan of record:** `../../implementation_plan.md` §5 Phase 3
**Inputs:** `../Phase 2/models/` (the zoo) · `../Phase 1/scripts/harness.py` (**used unchanged**)
**Data:** `../Phase 0/frozen/` — version in `MANIFEST.json`

---

## Status

| # | Task | Status |
|---|---|---|
| 1 | Cross-eval driver — every accuracy-relevant variant through the unchanged harness | ✅ `scripts/phase3_crosseval.py` |
| 2 | **Sanity check: fp32 TFLite must reproduce Phase 1's Keras numbers** | ✅ **exact — diff `+0.000000`** on `Bot-IoT → IoT-23` seed 0 |
| 3 | Analysis layer — gap, paired `d_gap`, panels, which-survives, stability, labelling | ✅ `scripts/phase3_analyse.py` |
| 4 | Run the full cross-evaluation | ✅ **1,687 records, 0 skipped, 386 s** → 116 cells / 964 paired rows |
| 5 | Gap-vs-compression curves, Panel 1 / Panel 2 separately | ✅ `results_phase3_summary.md` |
| 6 | Which-survives map | ✅ **32 cells lose Rule 6 passes**, concentrated in MLP pruning |
| 7 | Stability question — does compression change transfer variance? | ✅ **answered: quantization NARROWS it**, 4.01× → 2.26× |
| 8 | Paired `d_gap` verified against the MDE pilot | ✅ **−0.2295, diff `+0.000000`** |

### ⚠️ Headline results — and the trap in them

**Do not quote `d_gap` without the decomposition.** Of 46 detectable cells, 41 "narrowed the gap",
which naively reads as *compression improves cross-network generalization*. It does not:

- **21 of those 41 narrowed because the SAME-network side degraded** — the model got worse where it
  was supposed to be good. `gap = same − cross` narrows either way.
- Of the 18 where cross-network F1 genuinely rose: **6 are calibration artifacts** (ROC flat),
  **6 have ROC actively worsening** while F1 climbed, and only **6 are genuine ranking gains**.
- **So 6 of 46 detectable cells show a real cross-network improvement.** Reporting fixed-0.5 macro-F1
  alone would have yielded a false headline — which is exactly what the three-co-primary metric policy
  exists to prevent.

**The hypothesis is confirmed in 4 cells, and it is a DecisionTree result** — signature `d_same ≈ 0`,
`d_cross < 0`, `ΔROC < 0`: the model keeps its own network, loses the unseen one, and loses genuine
ranking quality. **All 4 are DecisionTree `ccp_alpha`**; 3 of 4 are `NF-BoT-IoT → NF-ToN-IoT`.
**There is no surviving MLP evidence for the effect.**

⚠️ **A 5th cell has the largest `d_gap` in the study (+0.0608, MLP) and is its weakest result** — it
clears its primary floor by 1.06× and fails a conservative floor outright. The primary floor is built
on an `sd` estimated from n paired differences, which is itself uncertain (6.3× at n=3, 1.83× at
n=10). **Never rank `d_gap` by magnitude.** See `07_CHANGELOG.md` top entry and the Robustness
section of `results_phase3_summary.md`.

**70 of 116 cells are NULL** — below their own noise floor. Nulls are reported, not hidden.

---

## The two design decisions that govern this phase

**1. `ptq_int8_io` variants are excluded from accuracy evaluation.** Those are int8-input/output
*deployment* artifacts for the Pi; feeding them float32 features is meaningless. Their accuracy is
represented by their float-I/O sibling `ptq_int8` — which is the artifact the MDE pilot validated and
which Phase 2's acceptance criterion 3 regression-checked.

**2. The source-calibrated-threshold metric is recorded CROSS-NETWORK ONLY.**
`harness.evaluate(..., same_network=True)` uses the **calibration split** as the same-network test
set — the same rows the threshold was fitted on. Reporting that metric same-network would fit and
test on identical data, and a `gap` built from it would be optimistic by construction. Nothing earlier
is invalidated: Phase 1 and Gate 2 both used the fixed 0.5 threshold. Same-network therefore reports
**fixed-0.5 macro-F1 and ROC-AUC only**.

---

## Non-negotiables

1. **`harness.py` is used unchanged.** The only adaptation is an `lru_cache` around `h.load_pool`
   applied *inside the driver*, so 250k-row target parquets aren't re-read ~900 times. The file on
   disk stays byte-identical — same discipline Phase 2 and the MDE pilot followed.
2. **Aggregation happens only in `phase3_analyse.py`.** The driver emits unaggregated per-seed
   records. The paired design cannot be rebuilt from pre-averaged numbers.
3. **Every effect is read against its own cell's noise floor**, computed from that cell's observed
   `d_gap` spread — never one project-wide threshold. The Phase 1 pilot's per-direction MDE is
   carried for continuity but was measured for `keras_mlp(128,64,32)` + PTQ and **does not transfer**
   to other families or techniques.
4. **A cell below its own floor is a NULL and is reported as one.** Nulls are results here, not gaps
   in the data — `Phase 1` already established that 2 of 4 directions show no detectable int8 effect
   on robust, above-baseline models.
5. **The calibration-vs-capacity labelling rule is mandatory** (`implementation_plan.md` §5): flat
   ROC-AUC with moving fixed-threshold F1 is a **calibration** effect and must never be reported as
   capacity loss.
6. Figures are **generated** from `results_*.json`, never typed.

---

## Documents

| File | Contents |
|---|---|
| `00_INDEX.md` | This file |
| `07_CHANGELOG.md` | Append-only. Newest at the top. Never rewrite. |
| `scripts/phase3_crosseval.py` | Driver → `results_phase3_records.json` (unaggregated) |
| `scripts/phase3_analyse.py` | Analysis → `results_phase3_summary.json` + `.md` (generated) |
| `scripts/verify_int8io_equivalence.py` | Proves `ptq_int8_io` accuracy == its float-I/O sibling, which is what licenses Phase 4 to pair int8-I/O latency with float-I/O accuracy → `results_int8io_equivalence.json` |
| `evidence/` | HTML pages for anything shown to the guide |

**Phase 3's findings are consolidated into `../EXPERIMENTAL_DESIGN.md` §7** — the read-first document
after any gap. The tables here stay authoritative; §7 is the summary that points at them.
