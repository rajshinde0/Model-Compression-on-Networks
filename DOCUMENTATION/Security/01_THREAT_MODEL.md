# Threat model — the security frame for the whole project

**Status:** Step 0 of the security addition. **Binding** on `02_MARGIN_SPEC.md` and on the evasion
spec that follows it.
**Written:** 5 November 2026 · **Origin:** October mid-sem review instruction (`CLAUDE.md` Task G)
**Data version:** `v2.1-2026-09-06` · **Scope:** spans Phases 0–4; feeds the Phase 5 write-up

---

## 1. Why this document exists, and what it is not

The mid-sem review asked for a security component covering the project "in its entirety." This
document is that frame. It states who the adversary is, what they can actually do to a flow, and —
the part that makes it span the whole project — **what each phase's results do and do not guarantee
in the presence of such an adversary.**

**What it is not:** a claim that the system is secure. Nothing in Phases 0–4 was designed against an
adversary, and this document's main output is an honest list of what that leaves undefended.

A deliberate choice of framing: rather than bolt a generic "security chapter" onto a
measurement project, the threat model is written so that **the existing research question becomes a
security question.** The project already measures whether compression costs more on a network the
model has never seen. The security axis asks whether compression also costs more **when the traffic
on that unseen network is being manipulated.** Same 2×2, one more dimension.

---

## 2. The system as actually deployed

Not as originally planned — as built and measured.

| | |
|---|---|
| **Task** | Binary flow classification: benign vs attack |
| **Features** | Exactly **6**, the only ones that align across the three flow extractors (Zeek, Argus, NetFlow): `proto`, `duration`, `src_bytes`, `dst_bytes`, `src_pkts`, `dst_pkts` |
| **Model families** | Keras MLP (two architectures), DecisionTree, LogisticRegression |
| **Compression** | PTQ int8, QAT int8, magnitude pruning 20–80%, prune-then-int8, DecisionTree `ccp_alpha` |
| **Deployment target** | Raspberry Pi 3 B+, `ai-edge-litert` 2.2.0, single core, `num_threads=1` |
| **Decision rule** | Fixed 0.5 threshold (primary) and a source-calibrated threshold (co-primary, cross-network only) |
| **Operating mode** | Offline scoring of completed flow records. **Not** inline packet blocking |

**That last row constrains everything below.** The system scores *flow records that already exist*.
It does not sit in the packet path, so an adversary cannot be blocked mid-attack by it, and equally
cannot probe it in real time through it. Any threat model that assumed an inline, feedback-providing
detector would be describing a different system.

---

## 3. The adversary

### 3.1 Goal

**Cause an attack flow to be classified benign** — a false negative. This is the only goal
considered. Two alternatives are explicitly *not* pursued and are listed in §6.

### 3.2 Knowledge — black-box, and that is the realistic case

| The adversary **does not** have | The adversary **may** have |
|---|---|
| model weights or architecture | general knowledge that an ML flow classifier is deployed |
| gradients | public knowledge of the datasets used (all four are public) |
| the training data | the 6-feature schema, since it is forced by extractor alignment |
| query access to the deployed model, or any detection feedback | the fact that models are compressed for edge deployment |
| the decision threshold | — |

**No feedback is the strongest constraint and the most realistic.** The deployment scores flows
offline, so there is no oracle to query. [Apruzzese et al.](https://dl.acm.org/doi/10.1145/3469659)
name knowledge restriction, domain constraints and manipulation space as the three criteria that
determine whether an attack is realistic; the first is satisfied here by the deployment's own
architecture rather than by assumption.

Consequence for the experiments: **the primary attack must be computed without consulting the
model.** A white-box or query-driven attack would measure something this adversary cannot do. A
query-based variant may be reported separately as an upper bound on a stronger adversary.

### 3.3 Capability

The adversary controls **their own transmitted packets** and nothing else. They can delay, pad,
fragment and add packets of their own. They cannot alter the victim's responses, cannot rewrite flow
records after capture, and cannot touch the model, the host, or the datasets.

**Functionality preservation is required.** A perturbation that stops the attack working is not an
evasion — it is a failed attack. This rules out reducing any quantity below what the attack needs.

---

## 4. The manipulation space — derived, not asserted

This is the heart of the model, and the six-feature schema makes it unusually clean.

| Feature | Who determines it | Adversary control | Permitted direction |
|---|---|---|---|
| `duration` | time between first and last packet | **yes** — insert delays between own packets | **increase only** |
| `src_bytes` | bytes the adversary sent | **yes** — pad own packets toward the MTU | **increase only** |
| `src_pkts` | packets the adversary sent | **yes** — fragment or add packets | **increase only** |
| `dst_bytes` | bytes the **victim** sent | no — indirect at best | — |
| `dst_pkts` | packets the **victim** sent | no — indirect at best | — |
| `proto` | the attack's own transport | no — changing it changes the attack | — |

**So the feasible region is a 3-dimensional upward cone.** Three of six features, monotonically
increasing only.

This matches the literature closely. Perturbations belong on "forward-direction packet counts, sizes
and timing, flow duration," while flow aggregates "depend partly on the victim's responses; an
attacker can move them only through its own packets"
([Hashemi et al.](https://par.nsf.gov/servlets/purl/10182659),
[perturb-ability score](https://www.sciencedirect.com/science/article/pii/S2214212626000396)).

### 4.1 Two consistency constraints, enforced in code

Within the cone, not every point is physically reachable:

1. **Packets carry bytes.** Adding *k* packets requires at least *k* × (minimum frame payload) extra
   bytes. An adversary cannot send empty packets.
2. **Bytes do not require packets.** Padding existing packets toward the MTU raises `src_bytes` with
   `src_pkts` unchanged. So the byte axis moves freely; the packet axis drags the byte axis with it.

These are **assertions in the perturbation code**, not prose. A generated row that violates either is
a bug, not a finding.

### 4.2 What is deliberately *not* constrained, and the resulting bias

Real traffic has correlations this model ignores — raising `duration` tends to shift inter-arrival
statistics, and padding changes packet-length distributions. Those features **are not in the
6-feature schema**, so they cannot be modelled here.

**Direction of the resulting bias, stated plainly:** ignoring unmodelled correlations makes the
adversary *slightly stronger* than reality, because a real adversary would also have to keep those
other features plausible. So any evasion success measured here is an **upper bound** on what this
adversary achieves against a detector using a richer feature set — and any *null* result is
correspondingly stronger, since even an over-permissive adversary failed.

### 4.3 The limitation that became an advantage

The six-feature schema has been this project's central constraint since Phase 0. For the security
axis it is a genuine asset: the manipulation space is **small enough to enumerate exhaustively and
defend line by line**, which is exactly what the realism literature demands and what most
feature-space attack papers cannot offer. The constraint is doing useful work here.

---

## 5. What each phase guarantees — and what it does not

The part that makes this span the project.

| Phase | What it establishes | What it does **not** establish |
|---|---|---|
| **0** — feasibility | Which dataset pairs transfer at all; the 12/18/11 failure taxonomy; transfer depends on model family | Nothing about adversarial inputs. All 50 directions were screened on **unmanipulated** traffic |
| **1** — baselines, Gate 2 | 144 fp32 models; the population of 4 directions; the paired noise floor per direction | The noise floor is for **seed variation**, not for adversarial perturbation. It does not bound how far an attacker can move a score |
| **2** — compression sweep | 783 variants built and accounted; measured size effects | Nothing about robustness. Size and sparsity say nothing about distance to a decision boundary |
| **3** — cross-evaluation | The accuracy cost of compression, same vs cross network; 4 surviving DecisionTree cells; most apparent effects are calibration drift | **Measured on clean traffic only.** A model whose fixed-threshold F1 moved while ROC-AUC held is *by definition* operating nearer its threshold — this phase flags that but never tests whether it is exploitable |
| **4** — Pi measurement | Latency, size, memory, thermal behaviour; the batching inversion | Nothing adversarial. Also: timing was measured on random/real inputs, so it carries **no claim of timing-side-channel resistance** |

### 5.1 The specific gap this addition fills

Phase 3's central finding was that **12 of 18 apparent cross-network gains were threshold movement,
not improved discrimination.** A model whose operating point has shifted relative to its score
distribution is, geometrically, a model whose inputs sit closer to the decision boundary.

**Phase 3 identified that and stopped there.** Whether a shifted operating point is *reachable by an
adversary within the feasible cone* is an unanswered question, and it is the question the margin
analysis answers directly. The security axis is therefore not an add-on: it is the natural
continuation of the finding the project already has.

---

## 6. Out of scope — with reasons, not omissions

| Threat | Why excluded |
|---|---|
| **Poisoning / backdoors** | Requires retraining the zoo. `CLAUDE.md` Task G specifies no new models and no new data; the deadline does not permit 144 retrains across poison levels. A different study |
| **Model extraction / artifact tampering** | **A real and unaddressed exposure.** The `.tflite` and `.joblib` artifacts sit on the Pi **unencrypted, unsigned and world-readable**; int8 weights are trivially recoverable, and nothing verifies integrity at load. Excluded because it is orthogonal to the compression-vs-generalization question, not because it is unimportant. Recorded here so it is acknowledged rather than missed, and it is the obvious follow-on work |
| **Membership inference** | Flow records are not personal data in these datasets; low value for the cost |
| **Denial of service on the detector** | The deployment is offline batch scoring, so starving it is an availability question about the host, not about the model |
| **Timing side channels** | Phase 4 measured latency for cost, not for leakage. The data-independence of a dense matmul and the data-*dependence* of tree traversal are both documented, so the question is well posed — but it is not pursued |
| **White-box and query-driven evasion** | Contradicts §3.2. May appear as a clearly-labelled upper bound, never as the headline |

---

## 7. Assumptions that would invalidate this model

Stated so a reader can check them rather than trust them.

1. **The deployment stays offline.** If it ever scores inline with feedback, §3.2 collapses and a
   query-driven adversary becomes realistic.
2. **The 6-feature schema stays fixed.** A richer feature set enlarges the manipulation space and
   changes §4 entirely — though per §4.2 it would make the adversary *weaker*, not stronger.
3. **Flow records are captured faithfully.** If the adversary can influence the collector itself, the
   whole feature vector becomes writable and this model is far too conservative.
4. **`proto` is fixed per attack.** An adversary who can re-implement an attack over a different
   transport escapes §4, but that is attack redesign, not evasion of the classifier.
5. **The adversary attacks flows, not the model supply chain.** See the extraction row in §6.

---

## 8. What this model commits the experiments to

Binding on everything downstream:

1. **Black-box, no feedback, as the primary setting.** Perturbations are computed from the feasible
   cone, never from the model.
2. **Perturb attack rows only**, and only inside the cone of §4 with the constraints of §4.1
   asserted in code.
3. **Functionality preserved by construction** — monotonic increase only means no quantity ever
   falls below what the attack requires.
4. **Rule 6 unchanged.** Macro-F1, the trivial baseline **and** ROC-AUC on every perturbed set. An
   "attack" that only moves the threshold is a calibration effect and must be labelled as one, using
   the Phase 3 rule.
5. **Per-cell noise floors, primary and conservative.** A point-estimate floor is not exact; with
   n=3 the true sd can be 6.3× the estimate. Phase 3's correction applies here unchanged.
6. **Nothing is written into `frozen/`.** Perturbed rows are a derived, in-memory evaluation set. No
   pool is rebuilt and **Rule 3b holds — target pools are read as-is and never deduplicated.**
7. **A null is a pre-registered outcome.** [Published work](https://arxiv.org/pdf/2306.05494) argues
   evasion attacks remain impractical against ML-NIDS in realistic settings; with a 3-dimensional
   upward cone, "no measurable evasion advantage from compression" is an expected and reportable
   result.

---

## 9. Methodological commitments from the pitfalls literature

[Arp et al.](https://www.usenix.org/system/files/sec22summer_arp.pdf) found lab-only evaluation in
92% of surveyed security papers, the base-rate fallacy in 77% and inappropriate performance measures
in 69%. Three of their pitfalls bear directly here:

- **Base rate fallacy** — already covered: Rule 6 forces the trivial baseline alongside every
  macro-F1, because on Bot-IoT answering "attack" to everything scores 99.94%.
- **Lab-only evaluation** — mitigated by measuring on a real Pi and by stating the §4.2 bias
  direction and the §7 assumptions explicitly rather than claiming field validity.
- **Inappropriate performance measures** — evasion will be reported as a **rate relative to flows
  that were correctly detected before perturbation**, not as a raw accuracy drop, which would be
  dominated by the class balance.

---

## 10. References

- [Modeling Realistic Adversarial Attacks against Network Intrusion Detection Systems — Apruzzese et al.](https://dl.acm.org/doi/10.1145/3469659)
- [Towards Evaluation of NIDSs in Adversarial Setting — Hashemi et al.](https://par.nsf.gov/servlets/purl/10182659)
- [A novel perturb-ability score to mitigate evasion adversarial attacks on flow-based ML-NIDS](https://www.sciencedirect.com/science/article/pii/S2214212626000396)
- [Evasion Adversarial Attacks Remain Impractical Against ML-based NIDS](https://arxiv.org/pdf/2306.05494)
- [Dos and Don'ts of Machine Learning in Computer Security — Arp et al.](https://www.usenix.org/system/files/sec22summer_arp.pdf)
- [On the Adversarial Robustness of Quantized Neural Networks](https://arxiv.org/pdf/2105.00227)
- [Benchmarking Adversarial Robustness of Compressed Deep Learning Models](https://arxiv.org/pdf/2308.08160)
- [What Do Compressed Deep Neural Networks Forget? — Hooker et al.](https://arxiv.org/pdf/1911.05248)
- [Towards realistic problem-space adversarial attacks against ML in NIDS](https://doi.org/10.1145/3664476.3669974)
