# 05 — Gate 1 Verdict and Scope Decision

**Last updated:** 16 Aug 2026 (v3 — final figures)
**Status:** ⏳ **AWAITING GUIDE DECISION** — recommendation is unambiguous

---

## 1. Verdict

# PARTIAL PASS — one direction of one dataset pair

| Gate 1 criterion (`implementation_plan.md`) | Result |
|---|---|
| Aligned feature set is meaningful, not trivial columns | ✅ Six features with direct semantic and unit correspondence, plus a matching binary label |
| Cross-network result is degraded-but-real | ✅ **Bot-IoT → TON_IoT**, both model families, +0.17 to +0.19 over the trivial baseline, ROC-AUC 0.81, correctly oriented |
| The reverse direction | ❌ TON_IoT → Bot-IoT is below the trivial baseline and cannot be repaired |
| An alternative dataset pair | ❌ IoT-23 fails in both directions, worse than Bot-IoT |

**Gate 1 passes for a single-direction study. It fails for the symmetric both-directions design
the plan assumes.**

---

## 2. The evidence in one table

| Source → Target | macro-F1 | Baseline | ROC-AUC | |
|---|---|---|---|---|
| **Bot-IoT → TON_IoT (RF)** | **0.6568 ± 0.0028** | 0.4649 | 0.8097 | ✅ |
| **Bot-IoT → TON_IoT (DT)** | **0.6351 ± 0.0004** | 0.4649 | 0.6122 | ✅ |
| TON_IoT → Bot-IoT | 0.3099 | 0.5000 | 0.5078 | ❌ |
| TON_IoT → IoT-23 | 0.1839 | 0.4691 | 0.2417 | ❌ |
| IoT-23 → TON_IoT | 0.1457 | 0.4648 | 0.7801 | ❌ |
| TON_IoT → UNSW-NB15 | 0.3659 | 0.3899 | 0.3174 | ❌ |
| UNSW-NB15 → TON_IoT | 0.2209 | 0.4648 | 0.2686 | ❌ |

**Eight directions tested, across three dataset pairings and two model families. One works.**

**TON_IoT has never transferred as a source — zero of three pairings.** Its attacks are high-volume
(packet-count AUC 0.74) while every other dataset's are low-volume (0.24–0.30), so a TON_IoT-trained
detector learns "large flow = attack" and is wrong in every other testbed.

**Three distinct failure mechanisms, all documented in `04`:**

- **Bot-IoT as target — missing benign class.** 477 benign rows in 3.67M (0.013%). macro-F1 is
  structurally capped below the baseline. Verified by oracle threshold tuning.
- **IoT-23 either direction — connection-state inversion.** The same Zeek `conn_state` carries
  opposite label meaning: `SF` is 94% attack in TON_IoT and 62% benign in IoT-23; `REJ` is 100% vs
  32%. Inverting the predictions scores 0.6972 against 0.5057 for correct orientation.
- **UNSW-NB15 either direction — flow-volume inversion.** `duration`, `src_pkts` and `dst_pkts` all
  point the opposite way (TON_IoT AUC 0.63/0.74/0.71 vs UNSW 0.35/0.30/0.24). Predicted by the
  concept-shift screen *before* any model was trained. Same lab as both other datasets and it still
  failed.

---

## 3. Recommendation

# Option A — single-direction study, Bot-IoT → TON_IoT

| | |
|---|---|
| Cost | **0 weeks** |
| Cross macro-F1 | 0.6568 (RF) / 0.6351 (DT) vs 0.4649 baseline |
| Same-network reference | 0.9603 |
| **Generalization gap to study** | **0.3035** |
| Benign rows in target test set | 39,388 |
| Bootstrap CI width | **0.0055** — compression effects above ~0.01 are resolvable |
| Both model families pass? | ✅ Yes |

Everything the project needs survives: a wide, stable, well-measured gap; two model families; a
target with a healthy benign class; and enough resolution for Phase 3's gap-versus-compression
curves. Phases 2, 4 and 5 are unaffected. Phase 1's 2×2 both-directions table becomes a 1×2.

**Report the failures as findings, not as omissions.** The IoT-23 concept-shift table is the
strongest single result of Phase 0 — it says something true about cross-network IDS benchmarking
that most published work does not check.

### Why not the alternatives

**Option B (swap datasets)** — tested twice and rejected on evidence, not cost.

- **IoT-23**: identical Zeek schema, 11 aligned features, `conn_state` matching code-for-code, benign
  class 29%. Failed both directions, ROC-AUC 0.2417.
- **UNSW-NB15**: 87% normal in the full release, 7 aligned features, **same lab** as both existing
  datasets. Failed both directions, ROC-AUC 0.3174 / 0.2686.

Four alternative *evaluation designs* were also tried on existing data with no download — balanced
target sets at three ratios, matched attack concepts, and four feature-set sizes. All rejected; see
`04` §4c. In particular the balanced-target design produces macro-F1 0.7001 against a 0.3333 baseline
and looks like a working second direction, but its ROC-AUC is 0.5275 and attack recall 0.47 — a
threshold artifact on a bimodal score distribution. It would not survive review.

Remaining candidates (CICIoT2023, CIC-IDS2017/2018, Edge-IIoTset) all have *less* schema overlap with
TON_IoT than IoT-23 had and less benign traffic than UNSW-NB15 had. There is no basis for expecting a
different outcome, and each costs 2–3 weeks to find out. **Screen any future candidate with `06`
Rule 9 first — it costs minutes and correctly predicted the UNSW-NB15 failure.**

**Option C (drop cross-network entirely)** — unnecessary. A working direction exists.

---

## 4. Framing for the paper

**Call it what it is: robustness under distribution shift, not "cross-network generalization."**
Domain AUC between TON_IoT and Bot-IoT is 0.9999 — the two datasets are essentially perfectly
separable on the shared features. State that up front as a characterisation of the benchmark. Cite
Hooker (2019) on compression and disparate impact under distribution shift.

**Three claims Phase 0 supports that are worth making explicitly:**

1. Cross-network IDS transfer between public IoT datasets is asymmetric — direction matters, and
   most papers report only one without saying so.
2. A dataset with < 0.1% benign traffic cannot serve as a cross-network *target* at all, regardless
   of model quality. Bot-IoT is widely used this way.
3. Schema compatibility does not imply label compatibility. IoT-23 and TON_IoT share an identical
   Zeek feature space and still invert, because attack semantics are testbed-specific.
4. Neither does shared provenance. UNSW-NB15 is from the same lab as both TON_IoT and Bot-IoT and
   still inverts.
5. A cheap per-feature AUC screen tracks transfer outcome before any model is trained (`06` Rule 9).
   Measured: 1 opposite feature → degraded-but-real transfer; 3 → inversion. Three pairings.

**Do not:** describe TON_IoT → Bot-IoT as "degraded performance." It is below the trivial baseline.
**Do not:** report raw accuracy as a headline — 99.94% on Bot-IoT means nothing.

---

## 5. Corrections recorded

Two errors were made during Phase 0 and are corrected in `04`. Both are logged in `07` rather than
erased, and both are worth stating in the limitations section of the paper:

1. **Deduplicating the cross-network target** inflated or deflated every v2 figure in proportion to
   the target's duplicate rate (up to −0.31 for IoT-23 at 95% duplicates). Fixed; rule added to `06`.
2. **Treating domain AUC ≈ 1.0 as disqualifying.** It is not. Both dataset pairs sit at ≈ 0.999 and
   one transfers usefully. Domain AUC measures covariate shift and does not predict transferability.

A third, earlier error — using the 21,601-row Ground Truth files as a Bot-IoT stand-in — is logged
in `07` under the v1 entry.

---

## 6. Action items

| # | Action | Owner | Status |
|---|---|---|---|
| 1 | Present this document + `04` to the project guide; obtain a decision on Option A | All | ⬜ |
| 2 | ~~Write the cleaning + alignment module per `06`~~ — **done**: `scripts/edi_data.py`, smoke-tested | Member A | ✅ |
| 2b | Run `edi_data.py` over all 23 TON_IoT shards + all 4 Bot-IoT files to produce the final versioned dataset | Member A | ⬜ |
| 3 | Correct any draft citing v1 (0.72 / 0.7241) or v2 (0.7201 / 0.8520) figures | All | ⬜ |
| 4 | Build the Phase 1 harness for **one** direction; do not scaffold a symmetric 2×2 | Member B | ⬜ |
| 5 | Continue Pi procurement and imaging — unaffected | Member D | 🟢 proceed |

**Phase 0 closes when items 1 and 2 are done.** Everything else in Phase 0 is complete.
