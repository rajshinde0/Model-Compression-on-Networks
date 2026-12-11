# Gate 1 — Go/No-Go Results (v2, real Bot-IoT 5% subset)

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT IDS
**Run:** 16 Aug 2026. Supersedes v1, which used the 21,601-row Ground Truth sample as a stand-in.
**Data:** Bot-IoT = all four `UNSW_2018_IoT_Botnet_Full5pc_*.csv` (3,668,522 rows). TON_IoT = USNW
shards 1 & 12 + Kaggle split. Both deduplicated on the six aligned features + label before any split.

---

## Verdict

**PARTIAL FAIL. One transfer direction is dead and cannot be repaired.**

| Direction | Cross macro-F1 | Trivial baseline | Verdict |
|---|---|---|---|
| TON_IoT → Bot-IoT | **0.4007 – 0.4025** | 0.4998 | ❌ **FAIL — worse than doing nothing** |
| Bot-IoT → TON_IoT (random forest) | 0.7196 | 0.4794 | ✅ pass |
| Bot-IoT → TON_IoT (decision tree) | 0.4903 | 0.4794 | ⚠️ marginal (+0.011) |

Your plan's Gate 1 criterion: *fail if the cross result is random (~50%)*. TON_IoT → Bot-IoT is not
merely at chance — it is **below** the trivial always-predict-attack baseline. A model that ignores
every input and outputs "attack" beats your trained model in that direction.

**v1 said CONDITIONAL PASS on the strength of a 0.72 cross macro-F1. That number came from the
Ground Truth files and was wrong.** Those 21,601 rows were 98.9% TCP; the real subset is 54% UDP.
The Ground Truth sample was not representative, and it was optimistic in the direction that mattered.

---

## 1. What the real Bot-IoT actually contains

| File | pkSeqID range | Rows | Benign |
|---|---|---|---|
| `Full5pc_1.csv` | 1 – 1,000,000 | 1,000,000 | **0** |
| `Full5pc_2.csv` | 1,000,001 – 2,000,000 | 1,000,000 | **0** |
| `Full5pc_3.csv` | 2,000,001 – 3,000,000 | 1,000,000 | **0** |
| `Full5pc_4.csv` | 3,000,001 – 3,668,522 | 668,522 | **477** |
| **Total** | | **3,668,522** | **477 (0.013%)** |

Category: DDoS 1,926,624 · DoS 1,650,260 · Reconnaissance 91,082 · Normal 477 · Theft 79
Subcategory: UDP 1,981,230 · TCP 1,593,180 · Service_Scan 73,168 · OS_Fingerprint 17,914 ·
HTTP 2,474 · Normal 477 · Keylogging 73 · **Data_Exfiltration 6**

**Duplicate rate on the six aligned features + label: 81.89%.** After deduplication the dataset is
664,192 rows with **406 benign (0.061%)**.

Three consequences:

1. **Files are sequential `pkSeqID` slices, not random partitions.** Every benign row is in file 4.
   Anyone who trains on files 1–3 trains with zero benign examples. Concatenate all four and shuffle
   before anything else.
2. **Four of the eight subcategories have fewer than 500 rows.** Data_Exfiltration has six. Multiclass
   work on Bot-IoT beyond {DDoS, DoS, Reconnaissance} is not viable.
3. **81.9% duplicates.** Split before deduplicating and the same-network score is leakage.

## 2. Schema correction — the 5% subset has 46 columns, not 35

`dataset_analysis.md` documented 35 columns from `Feature_Names.csv`. The actual files have 46. The
six aligned features are unchanged, so nothing in this report is affected — but Member A's alignment
code must be written against the real header.

**Exclude these 14 engineered columns — they are label leakage:**
`TnBPSrcIP, TnBPDstIP, TnP_PSrcIP, TnP_PDstIP, TnP_PerProto, TnP_Per_Dport, AR_P_Proto_P_SrcIP,
AR_P_Proto_P_DstIP, N_IN_Conn_P_DstIP, N_IN_Conn_P_SrcIP, AR_P_Proto_P_Sport, AR_P_Proto_P_Dport,
Pkts_P_State_P_Protocol_P_DestIP, Pkts_P_State_P_Protocol_P_SrcIP`

They are per-IP aggregates computed over the whole capture (total bytes per source IP, inbound
connection count per source IP, average rate per protocol per source IP). Bot-IoT's attacking bots
have fixed addresses, so these columns encode "is this IP an attacker." (Likely) This is why
published Bot-IoT papers routinely report 99.99% accuracy. You already excluded `saddr`/`daddr`;
these smuggle the same information back under different names.

Also drop `flgs_number`, `proto_number`, `state_number` — redundant numeric encodings.

## 3. The domains are still perfectly separable

| Comparison | n/side | Domain AUC |
|---|---|---|
| All TON_IoT vs all Bot-IoT | 20,000 | **0.9999** |
| **Control:** TON `ddos` vs Bot-IoT `DDoS` | 20,000 | **1.0000** |
| **Control:** TON `scanning` vs Bot-IoT `Reconnaissance` | 13,653 | **1.0000** |
| **Control:** benign only vs benign only | 406 | **0.9923** |

Per-feature: `src_bytes` 0.9963 · `duration` 0.9607 · `dst_pkts` 0.9005 · `dst_bytes` 0.8799 ·
`src_pkts` 0.7340 · `proto` 0.6207.

The distributions overlap more than the Ground Truth sample suggested (KS dropped from 0.70–0.89 to
0.28–0.73), but the joint separation is unchanged. The six features still identify the testbed.

## 4. It is not a threshold problem

If the transferred model ranked flows correctly and only chose a bad cut-off, tuning the threshold
would rescue it. It does not.

| Direction | ROC-AUC | macro-F1 | Oracle-tuned macro-F1 | Baseline |
|---|---|---|---|---|
| Same-network TON_IoT | 0.9994 | 0.9850 | — | 0.4794 |
| Same-network Bot-IoT | 0.9999 | 0.9603 | — | 0.4998 |
| **TON_IoT → Bot-IoT** | **0.7088** | **0.4020** | **0.4031** | 0.4998 |
| Bot-IoT → TON_IoT | 0.8091 | 0.7193 | 0.7492 | 0.4794 |

Oracle tuning means picking the threshold *using the target labels* — cheating, an upper bound no
honest method can reach. Even cheating, TON_IoT → Bot-IoT reaches 0.4031, still below its 0.4998
baseline. Confusion matrix at the default threshold: the model correctly flags 393 of 406 benign
rows, but also misclassifies **220,846 of 663,786 attacks as benign**.

**Why it is structurally unfixable.** macro-F1 averages benign-F1 and attack-F1. Bot-IoT's benign
class is 406 of 664,192 rows. To reach benign-F1 = 0.5 the model would need benign precision ≈ 0.33,
i.e. predict benign at most ~1,200 times and be right ~400 of them — under a domain shift that
separates the datasets at AUC 0.9999. No model, feature set, or compression level changes this. It
is a property of the dataset.

Bootstrap 95% CIs (1,000 resamples): TON→Bot 0.4020 [0.4016, 0.4024], width 0.0009. Bot→TON 0.7193
[0.7147, 0.7238], width 0.0091. **The v1 resolution worry is resolved** — with 664k test rows the
CIs are tight enough to measure compression effects. The problem is no longer noise; it is that one
direction has no signal to measure.

## 5. Full transfer results

Mean ± std over 3 seeds, deduplicated, `class_weight='balanced'`.

| Model | Direction | Same-network | Cross-network | Gap |
|---|---|---|---|---|
| Decision tree (d=8) | TON_IoT → Bot-IoT | 0.9423 ± 0.0032 | **0.4025 ± 0.0000** | 0.5397 |
| Decision tree (d=8) | Bot-IoT → TON_IoT | 0.8450 ± 0.0794 | **0.4903 ± 0.0017** | 0.3547 |
| Random forest (120) | TON_IoT → Bot-IoT | 0.9850 ± 0.0005 | **0.4007 ± 0.0026** | 0.5843 |
| Random forest (120) | Bot-IoT → TON_IoT | 0.9603 ± 0.0047 | **0.7196 ± 0.0029** | 0.2407 |

Note the decision tree's same-network Bot-IoT score has std 0.0794 — twenty times the random
forest's — because the benign half of the metric rests on ~120 test rows. And the decision tree
fails the Bot→TON direction too (0.4903 vs 0.4794 baseline is +0.011, inside anyone's noise).

**Only one of four model × direction combinations produces a defensible cross-network result.**

---

## 6. Decision required

Your risk register already anticipates this: *"Gate 1 fail → escalate to guide; try an alternate
dataset pair or reframe to a single-dataset compression-robustness study. Decide within week 2 — do
not drift."* Trigger it. Three options:

**Option A — Single-direction study (lowest cost, keeps the project).**
Drop TON_IoT → Bot-IoT. Run the whole compression sweep on Bot-IoT → TON_IoT only, where you have
0.7196 vs 0.4794 baseline, a 0.24 gap, and 11,994 benign test rows. Report the failed direction as a
*finding*, with §4's argument for why it is a dataset property. Costs you the symmetric 2×2 tables in
Phases 1 and 3; the core research question — does compression widen the generalization gap — survives
intact and is arguably strengthened by an honest negative result.

**Option B — Swap TON_IoT for a dataset with real benign traffic.**
Keep Bot-IoT as source, replace the target (or vice versa) with UNSW-NB15 (~2.54M rows, ~87% benign,
same lab, similar Argus-style features) or CIC-IDS2017 (~2.8M flows, ~80% benign). Restores both
directions. Costs 2–3 weeks of re-doing Phase 0. Only viable if your deadline has slack.

**Option C — Reframe to single-dataset compression robustness.**
Drop cross-network entirely. Study how compression affects performance on held-out *attack types* or
*time windows* within TON_IoT. Safest, uses the 22M rows you have, but loses the cross-network angle
that makes the project distinctive.

**My read (Likely):** take Option A. It costs the least, the surviving direction is solid, and "we
tested both directions and one is structurally impossible on this dataset pair, here is the proof"
is a stronger contribution than a symmetric table where half the cells are meaningless. Bring §4 to
your guide — the oracle-tuning result is the part that makes it a finding rather than a failure.

**Do not:** report the TON→Bot direction as "degraded performance" and move on. It is below the
trivial baseline. Any examiner who computes the majority-class baseline will find it in a minute.

---

## 7. Preprocessing contract — lock this before Phase 1

1. Concatenate all four Bot-IoT files and shuffle. Never split by file.
2. Deduplicate on the feature set + label **before** train/test split. (Bot-IoT 81.9%, TON_IoT 61%.)
3. Load TON_IoT shards by header name, not position (shard 6 has an extra `uid` column). Sample
   randomly across all 23 — shards are time-ordered, and shards 1+12 contain only 4 of 10 attack types.
4. Exclude: identifier columns per §E of the schema analysis, the 14 per-IP aggregates in §2, and the
   `*_number` duplicates.
5. Drop `conn_state`/`state` rather than crosswalking Zeek↔Argus codes.
6. Report macro-F1 or balanced accuracy alongside the trivial baseline, always. Raw accuracy on
   Bot-IoT is 99.94% for a model that does nothing.

## 8. Reproducing

`/tmp/gate1/`: `load2.py` (TON_IoT staging), `load_real.py` (Bot-IoT 5% staging + alignment),
`analyze_real.py` (distributions, domain AUC, baselines, multi-seed transfer, bootstrap CIs).
Seeds 0–2, random_state 42/7 for sampling.

**Limitations.** TON_IoT is sampled from 2 of 23 shards plus the Kaggle split, so its attack mix is
not the full dataset's — the matched-type domain controls hold regardless, but transfer numbers would
shift somewhat on the full data. This does not affect §4: the TON→Bot ceiling is set by Bot-IoT's
benign count, which is now measured exactly.
