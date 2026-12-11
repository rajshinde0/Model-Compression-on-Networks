> # ⚠️ SUPERSEDED — v1.0, archived 23 Aug 2026
> Replaced by `implementation_plan.md` v2.0. Retained for the audit trail only.
> **Do not build from this file.** Its symmetric two-dataset / "both directions" / 2×2 design was
> refuted by Phase 0: 8 datasets, 50 valid transfer directions, **zero pairs transfer both ways**.
> See `DOCUMENTATION/Phase 0/08_GUIDE_BRIEFING.md` §2.4 for why this is structural, not bad luck.

---

# Implementation Plan of Action

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Deployment target:** Raspberry Pi (edge gateway / aggregation node) — inference and measurement on-device; training done off-device.
**Scope committed:** Option A — models and dashboard deployed to the Pi, real hardware cost measured per compression level. Live packet capture / on-device feature extraction is explicitly out of scope (stretch goal only).

> **How to read the timeline:** phases are shown in relative week-bands, not calendar dates. Map them to your real submission deadline. The two **GATE** points are fixed decision moments — do not skip them.

---

## Guiding principles

1. **Gate before you parallelize.** The whole team works Phase 0 together. Parallel ownership begins only after Gate 1 passes.
2. **The research finding is hardware-independent.** Cross-network generalization is measured in macro-F1 and does not depend on the Pi. The Pi adds real deployment-cost numbers; it does not change the finding.
3. **Curves, not points.** Every compression result is a sweep across levels and reported over multiple seeds (mean ± std), in both transfer directions. One number is not a result.
4. **Metric discipline.** Macro-F1 / balanced accuracy is the headline everywhere (Bot-IoT is severely imbalanced; accuracy is misleading). Raw accuracy is secondary only.
5. **Disclose, don't hide.** Pre-computed features and the Pi-as-gateway framing are stated in Scope and Limitations, not buried.

---

## Team ownership (activates after Gate 1)

| Owner | Workstream | Primary responsibility |
|---|---|---|
| Member A | Data + alignment | Phase 0 lead; harmonised feature/label space; data splits |
| Member B | Modelling + baselines | Training, evaluation harness, both-direction cross-eval |
| Member C | Compression | PTQ / QAT / pruning sweep; model zoo; size/FLOPs accounting |
| Member D | Deployment + analysis + paper | Pi setup, on-device measurement, dashboard, results, write-up |

During Phase 0 all four work together. Member D runs Pi procurement/setup in parallel from week 1.

---

## Phase 0 — Feasibility gate (feature + label alignment)
**Weeks 1–2. Owner: Member A, all hands. Runs parallel to Pi procurement (Member D).**

Tasks:
- Acquire TON_IoT and Bot-IoT (Bot-IoT via the official 5% subset).
- Clean both: malformed rows, missing values, type/format standardisation.
- Identify the shared feature space; align matching features across the two schemas.
- Collapse both attack taxonomies to a common binary scheme (benign vs. attack).
- Train a quick throwaway model on one dataset, test on the other, to confirm a **non-degenerate degraded** result (clearly worse than same-network, but clearly better than random).

Deliverable: a documented aligned dataset (feature list, label mapping, row counts) + a one-page "proof of life" showing the same-network vs. cross-network gap on a throwaway model.

**GATE 1 (go / no-go):**
- **Pass** if the aligned feature set is meaningful (not a handful of trivial columns) and the cross-network result is degraded-but-real.
- **Fail** if the intersection is thin/incoherent or the cross result is random (~50%). If fail → do not proceed; escalate to the guide and either re-scope the dataset pair or reframe. **Do not build on a failed gate.**

---

## Phase 0-parallel — Pi procurement and imaging
**Weeks 1–3. Owner: Member D.**

Tasks:
- Acquire the Raspberry Pi (Pi 4 / Pi 5 recommended), power supply, SD card, and a USB inline power meter for power measurement.
- Flash OS, set up Python, TensorFlow Lite runtime, and remote access (SSH / headless).
- Verify a trivial TFLite model runs on the Pi and that you can measure inference latency, memory, and power draw.

Deliverable: a working Pi that can run a TFLite model and report latency/memory/power. This must be ready before Phase 4.

---

## Phase 1 — Baseline models
**Weeks 3–4. Owner: Member B.**

Tasks:
- Train two model families on the source training split: a decision tree and a small neural network.
- Use multiple random seeds (e.g. 5) for the neural network to enable mean ± std reporting.
- Build the reusable evaluation harness: given a model + a test set, output macro-F1, balanced accuracy, precision, recall.
- Record same-network and cross-network performance, in **both** directions (TON_IoT→Bot-IoT and Bot-IoT→TON_IoT).

Deliverable: the uncompressed 2×2 result tables (both directions) with variance — the baseline generalization gap.

---

## Phase 2 — Compression sweep
**Weeks 4–6. Owner: Member C. Depends on Phase 1 models.**

Tasks:
- Apply post-training quantization (int8 PTQ), quantization-aware training (QAT), and pruning at a **range** of levels (e.g. pruning sparsity 20/40/60/80%; int8 vs. float32).
- Produce a "model zoo": every (family × technique × level) variant, saved and versioned.
- Record for each variant: model size (KB), parameter count, FLOPs/MACs.

Deliverable: the compressed model zoo + a compression accounting table (size / params / FLOPs per variant).

---

## Phase 3 — Cross-evaluation of compressed models
**Weeks 6–7. Owner: Member B + Member C.**

Tasks:
- Pass every compressed variant back through the Phase 1 harness.
- Compute same-network F1, cross-network F1, and the generalization gap (same − cross) for each variant, both directions.
- Assemble the gap-versus-compression-level curves.
- Build the "which-survives" map: which families/techniques retain cross-network generalization under compression and which collapse.

Deliverable: gap-vs-compression curves (both directions) + the which-survives map. **This is the core research result.**

---

## Phase 4 — Pi deployment and real-hardware measurement
**Weeks 7–9. Owner: Member D. Depends on Phase 2 zoo + ready Pi.**

Tasks:
- Deploy each compressed variant to the Pi.
- Measure on real hardware, per compression level: inference latency, memory footprint, power draw (via the USB meter).
- Cross-check these against the Phase 2 FLOPs estimates (report FLOPs as secondary proxy, Pi numbers as primary).
- Stand up the Streamlit dashboard **running on the Pi**, driven by the compression selection, showing same-F1 / cross-F1 / gap / model size and the gap curve.

Deliverable: real Pi cost table (latency/memory/power × compression level) + the dashboard running on the Pi.

---

## Phase 5 — Analysis, decision rule, and paper
**Weeks 9–12. Owner: Member D lead, all hands.**

Tasks:
- Combine the generalization finding (Phase 3) with the real Pi cost (Phase 4) into the central trade-off: benefit gained vs. generalization lost per compression level.
- Derive the practical decision rule: how far a given model type can be compressed before cross-network reliability drops below an acceptable threshold.
- Finalise the dashboard; rehearse the live demo on the Pi.
- Write the paper: fold in the Hooker (2019) framing (domain-specific novelty), the literature table, both-direction results, and the honest limitations.

Deliverable: decision rule + final Pi dashboard + paper draft + presentation.

---

## Risk register (pre-decided fallbacks)

| Risk | Trigger | Fallback |
|---|---|---|
| Feature alignment too thin | Gate 1 fail | Escalate to guide; try an alternate dataset pair or reframe to a single-dataset compression-robustness study. Decide within week 2 — do not drift. |
| A model family won't compress (accuracy cliff) | int8 collapses the NN | This is itself a finding ("which survives"). Report it; do not force it. Keep the decision tree / whichever survives as the working line. |
| Which-survives map collapses (all models degrade identically) | Phase 3 shows no differentiation | The primary finding (gap-vs-compression curve + decision rule) still stands. Report uniform degradation as the result; drop the "map" as a secondary claim. |
| Pi toolchain / measurement issues | Phase 4 delays | You already have FLOPs/size proxies from Phase 2 as a backstop; deploy at least the two endpoint models (full + most-compressed) to the Pi to secure real numbers, even if the full sweep isn't deployed. |
| Timeline slips | Any phase overruns | Protect Phases 0, 3, and the Pi endpoint deployment — these are the minimum viable project. Trim the number of compression levels or seeds before cutting a whole phase. |

---

## Minimum viable project (if everything runs late)

If time collapses, the smallest defensible deliverable is: Gate 1 passed + baseline gap (both directions) + a coarse compression sweep + the full and most-compressed models deployed and measured on the Pi + the decision-rule framing. That alone is a complete, honest project. Everything beyond it (fine-grained sweep, full which-survives map, live demo polish) is upside.
