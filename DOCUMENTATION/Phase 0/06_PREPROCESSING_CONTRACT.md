# 06 — Preprocessing Contract

**Last updated:** 23 Aug 2026
**Status:** BINDING. Every phase must follow this. Deviations must be recorded in `07_CHANGELOG.md`.

This exists because four workstreams run in parallel after Gate 1. If Members B, C and D each build
their own loader, the results will not be comparable and nobody will know why.

**Implement this once, as code, in a shared module. Not as prose. Not copy-pasted per notebook.**

---

## Rule 1 — Load Bot-IoT as one shuffled whole

```python
bot = pd.concat([pd.read_csv(f'{BOT}/UNSW_2018_IoT_Botnet_Full5pc_{i}.csv') for i in (1,2,3,4)],
                ignore_index=True)
bot = bot.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
```

**Never split by file.** The four files are sequential `pkSeqID` slices. All 477 benign rows are in
file 4; files 1–3 contain zero. Training on files 1–3 means training a benign-vs-attack model with no
benign class.

## Rule 2 — Load TON_IoT by header name, sample across all shards

```python
d = pd.read_csv(path, usecols=REQUIRED_COLS)   # by NAME, never by position
```

- `Network_dataset_6.csv` has **47 columns** — an extra `uid` after `ts`. Positional reads silently
  misalign every field in that file (1,000,000 rows, 4.5% of the dataset).
- Shards are **time-ordered captures**, not random partitions. Shards 1 + 12 together contain only 4
  of the 10 `type` values. Sample randomly across all 23, or document the shard selection as a stated
  limitation.
- The Kaggle `train_test_network.csv` is a **derivative** of the same capture. Use it for prototyping
  only. Never present it as a second network.

## Rule 3 — Deduplicate the TRAINING set before splitting. Never the cross-network target.

**Two separate rules. Getting the second wrong silently changes every result.**

### 3a — same-network: deduplicate, then split

```python
df = df.drop_duplicates(subset=FEATURES + ['label']).reset_index(drop=True)
X_tr, X_te, y_tr, y_te = train_test_split(...)   # only after the line above
```

| Dataset | Duplicate rate on the six features + label |
|---|---|
| Bot-IoT 5% | **81.89%** |
| TON_IoT USNW shards | **60.84%** |
| TON_IoT Kaggle | **57.65%** |

Split first and identical rows land on both sides. The same-network score inflates, the gap inflates,
and the gap is the project's headline number.

### 3b — cross-network: test on the NATURAL distribution. Do NOT deduplicate the target.

```python
model.fit(prep(dedup(SOURCE)), dedup(SOURCE).y)      # train: deduplicated
score(model.predict(prep(TARGET)), TARGET.y)          # test:  NATURAL, untouched
```

Deduplication exists to stop identical rows landing on both sides of a *split*. Source and target are
disjoint datasets, so there is no leakage to prevent — and deduplicating the target destroys its class
balance and massively upweights rare flows. This bug was present in the v1 and v2 Gate 1 runs. Its
impact scales with the target's duplicate rate:

| Result | dedup target (wrong) | natural target (correct) | Change |
|---|---|---|---|
| Bot-IoT → TON_IoT, RF | 0.7201 | 0.6568 | −0.063 |
| Bot-IoT → TON_IoT, DT | 0.4885 | 0.6351 | +0.147 |
| TON_IoT → Bot-IoT, RF | 0.4007 | 0.3099 | −0.091 |
| TON_IoT → IoT-23, RF | 0.4950 | 0.1839 | −0.311 |

The direction of the error is not predictable. Always test on the natural target.

## Rule 4 — Exclusion lists

**TON_IoT — exclude:** `ts`, `src_ip`, `dst_ip`, `src_port`, `dst_port`, `uid` (shard 6 only)

**Bot-IoT — exclude:**

*Identifiers:* `pkSeqID`, `stime`, `ltime`, `saddr`, `daddr`, `sport`, `dport`, `seq`

*Redundant encodings:* `flgs_number`, `proto_number`, `state_number`

*Label leakage — all 14 per-IP aggregates:*
`TnBPSrcIP`, `TnBPDstIP`, `TnP_PSrcIP`, `TnP_PDstIP`, `TnP_PerProto`, `TnP_Per_Dport`,
`AR_P_Proto_P_SrcIP`, `AR_P_Proto_P_DstIP`, `N_IN_Conn_P_DstIP`, `N_IN_Conn_P_SrcIP`,
`AR_P_Proto_P_Sport`, `AR_P_Proto_P_Dport`, `Pkts_P_State_P_Protocol_P_DestIP`,
`Pkts_P_State_P_Protocol_P_SrcIP`

These are computed over the whole capture and keyed by IP. Bot-IoT's bots have fixed addresses, so
they encode "is this IP an attacker" — reintroducing exactly what excluding `saddr`/`daddr` removed.

**Both — drop:** `conn_state` / `state`. Zeek and Argus state vocabularies do not overlap and a
hand-built many-to-many crosswalk is indefensible.

## Rule 5 — The feature set

```python
FEATURES = ['proto', 'duration', 'src_bytes', 'dst_bytes', 'src_pkts', 'dst_pkts']

BOT_RENAME = {'dur': 'duration', 'sbytes': 'src_bytes', 'dbytes': 'dst_bytes',
              'spkts': 'src_pkts', 'dpkts': 'dst_pkts', 'attack': 'label'}
```

`proto` encoding: `{'tcp': 0, 'udp': 1, 'icmp': 2}`, everything else → 3.
Coerce numerics with `errors='coerce'`, then drop rows with NaN in any feature or the label.

Do **not** pair TON_IoT's `src_ip_bytes`/`dst_ip_bytes` with Bot-IoT's `sbytes`/`dbytes` — the
TON_IoT `*_ip_bytes` variants include IP headers.

## Rule 6 — Metrics

**Headline: macro-F1 or balanced accuracy. Always reported alongside the trivial baseline AND ROC-AUC.**

The trivial baseline is **`max(always-predict-attack, always-predict-benign)`** — whichever is higher
for that specific test set. Using always-attack alone understates the bar on benign-majority targets:
on NF-CSE-CIC-IDS2018 (88% benign) always-attack scores 0.1074 while always-benign scores 0.4680. One
Gate 1 verdict flipped from PASS to INVERTED when this was corrected.

**ROC-AUC is not optional.** A macro-F1 above the baseline with ROC-AUC below 0.5 is an inverted
ranking exploited by a lucky threshold, not transfer. This has produced three false positives during
Phase 0, including a DecisionTree that appeared to pass both NetFlow directions at ROC 0.41/0.46.

| Test set | Always-predict-attack macro-F1 | Raw accuracy of that same do-nothing model |
|---|---|---|
| Bot-IoT | 0.4998 | **99.94%** |
| TON_IoT | 0.4794 | **92.09%** |

Raw accuracy may appear as a secondary column. It may never be a headline. A result that does not
beat the baseline in the table above is a **negative result** and must be described as one.

Report mean ± std over at least 3 seeds. Report bootstrap CIs on any number a conclusion rests on.

## Rule 7 — Multiclass scope

Cross-network multiclass is limited to **{Normal, DoS, DDoS, Scanning/Reconnaissance}**. TON_IoT's
backdoor / injection / password / ransomware / xss / mitm and Bot-IoT's Theft have no counterpart.
Bot-IoT's Theft has 79 rows in the whole 5% subset, so it is unusable regardless.

## Rule 8 — Verify attack-type coverage before trusting any transfer number

An interim Gate 1 run scored 0.8520 on TON_IoT → IoT-23 using four IoT-23 captures that happened to be
~99% C&C traffic. With the full taxonomy present the same measurement gave 0.1839. Before reporting a
transfer result, print the target's attack-type distribution and confirm it is representative of the
dataset, not of whichever files were convenient to load.

## Rule 9 — Screen any new dataset pair for concept shift BEFORE committing to it

> **⚠️ DOWNGRADED 23 Aug 2026 — this is a cheap warning flag, NOT a predictor.**
> On the expanded 50-direction evidence the screen no longer tracks outcome. `TON_IoT → NF-CIC2018`
> has **0** opposite features and fails; `NF-BoT-IoT → NF-CIC2018` and `NF-BoT-IoT → NF-ToN-IoT` each
> have **2** and pass. It also has a known false negative: it detects *inverted* features but not
> *dead* ones, so it clears pairs that fail because the source's signal is simply absent in the target.
> Run it — it costs minutes and a high count is still worth investigating — but **do not use it to
> accept or reject a pair.** Rework pending. See `11` §5 Test 1.

Costs minutes. Would have saved three weeks across the IoT-23 and UNSW-NB15 evaluations, and it
correctly predicted the UNSW-NB15 failure before a single transfer model was trained.

```python
# For every shared feature, compute its AUC against the label WITHIN each dataset separately.
for c in SHARED_FEATURES:
    a = roc_auc_score(dsA.label, dsA[c])     # >0.5: high value => attack
    b = roc_auc_score(dsB.label, dsB[c])     # <0.5: high value => benign
    if (a-0.5)*(b-0.5) < 0 and min(abs(a-.5), abs(b-.5)) > 0.05:
        print(f'{c}: OPPOSITE  ({a:.3f} vs {b:.3f})')
```

A feature that predicts "attack" in one dataset and "benign" in the other drags transfer toward
inversion. **Two or more opposite features and the pair will not transfer.**

Measured on the full datasets:

| Pair | Features opposite | Outcome |
|---|---|---|
| TON_IoT ↔ Bot-IoT | **1 of 6** (`dst_pkts`: 0.7111 vs 0.3062) | ✅ transfers one way at 0.6568 |
| TON_IoT ↔ IoT-23 | `conn_state` inverted on 4 of 6 states | ❌ ROC-AUC 0.2417 |
| TON_IoT ↔ UNSW-NB15 | **3 of 7** (`duration`, `src_pkts`, `dst_pkts`) | ❌ ROC-AUC 0.3174 |

The counts track the outcome monotonically: 1 opposite feature gives degraded-but-real transfer;
3 gives inversion. The single opposite feature in the working pair is a plausible partial explanation
for why that transfer lands at 0.6568 rather than near its 0.9603 same-network score.

⚠️ **Run the screen on representative samples.** On one TON_IoT shard plus one Bot-IoT file, the same
screen reports 3 of 6 for the pair that *does* transfer — Rule 8's coverage requirement applies to the
screen itself.

For categorical features, map each level to its in-dataset attack rate and compare the two mappings
directly (this is how the IoT-23 `conn_state` inversion was found).

## Rule 10 — Seeds and provenance

Fix and record: the sampling seed, the split seed, and the model seed, separately. Every table in a
report must state which script and which seeds produced it.

---

## Rule 11 — Fit every preprocessing transform on the SOURCE only

```python
sc = StandardScaler().fit(X_source_train)    # fit: source training pool ONLY
X_target_scaled = sc.transform(X_target)     # apply: never re-fit, never pool
```

Scalers, encoders, imputers, discretisers, PCA — all of them. Fitting on the target, or on source and
target pooled, leaks the target's distribution into the model and silently converts a cross-network
evaluation into a partially domain-adapted one.

Phase 0 never had to state this because RandomForest and DecisionTree are scale-invariant and took
`proto` as an ordinal code. The moment a neural network enters the study this becomes load-bearing:

- `proto` must be **one-hot** (4 dims) for an NN. An ordinal code 0–3 asserts a false ordering.
- The five numeric features are heavy-tailed byte and packet counts — apply `log1p` before scaling.
- `MLPClassifier` has no `class_weight`. Mirror the trees' `class_weight='balanced'` by oversampling
  the minority class to parity, or the comparison across model families is not like-for-like.

This is the same class of silent error as Rule 3b (deduplicating the target): the result still looks
plausible, and the direction of the distortion is not predictable.

---

## Rule 12 — Source pool construction, source-prior stratification, source-adequacy threshold

**Added 6 Sep 2026.** Three related additions responding to the Phase 1 external review (D1/D2/D3,
`Phase 1/02_REVIEW_RESPONSE.md`), pre-registered here before any compression number exists.

### 12a — Constructing a source pool when the minority class is scarce: take all distinct benign, then fill

When a source pool's distinct benign rows are scarce relative to a candidate architecture's parameter
count (NF-BoT-IoT against MLP(128,64,32)'s 11,649 params — see `Phase 1/03_D1_SPEC.md`), rebuild it as:

```python
benign = dedup_full_population(all_benign_rows)   # every row streamed, not a presample
attack = dedup_full_population(all_attack_rows)
pool = benign + sample(attack, n=CAP - len(benign), random_state=SAMPLE_SEED)   # CAP = 150,000
pool = shuffle(pool, random_state=SAMPLE_SEED)
```

**Deduplicate against the FULL population, not a presample.** An earlier attempt at this pre-sampled
attack rows (systematic 1-in-94) before deduplicating and found only 9,657 distinct rows; a
full-population check found the true figure is 33,186 — over 3x more. The presample was undersampling
before dedup could see the true diversity, not reflecting a real ceiling. See `Phase 1/07_CHANGELOG.md`,
6 Sep.

**Keep every distinct benign row, then fill with attack rows to the pool's cap. Do NOT balance the
classes** — whatever ratio results is recorded, not engineered. A 50:50 pool would be a different
intervention that confounds the source-prior stratum (12b below).

**This does not violate Rule 3b.** Rule 3b governs *targets*, which must stay natural. Source pools
are already deduplicated and class-reweighted (Rule 3a); they are explicitly not natural-distribution
objects.

**The cap is an upper bound, not a target — a rebuilt pool may be DEDUP-LIMITED instead.** NF-BoT-IoT
v2.1 is the worked example and the reason this is stated as a rule: the intended cap was 150,000 rows,
but the release contains only **33,186 distinct attack rows** in 37,628,460 raw attack rows — a
**99.91% duplicate rate** under the six-feature contract. The pool therefore stops at **45,270 rows**,
104,730 short of the cap, with every distinct attack row in the release already included.

**Consequence: re-sampling NF-BoT-IoT again cannot produce a larger pool.** 33,186 is a property of
the dataset under Rule 5's six aligned features, not an artifact of sampling effort — it was reached by
streaming and deduplicating every row of the 6 GB release, not a subsample. The held raw bag has no
further computational use once v2.1 exists, and the only way past this ceiling would be a wider feature
set, which the cross-network alignment (Rule 5) forbids. **Record which bound a pool hit — cap or
dedup — because "we could collect more" is true for a cap-limited pool and false for a dedup-limited
one.**

### 12b — Source benign fraction is a second pre-registered stratum

The target-balance split (Panel 1 / Panel 2) controls *target* class balance only. It does not control
the *source* prior, which the trained model actually drifts toward under compression. Verified source
priors within Panel 1 span roughly three orders of magnitude:

| Source | Pool rows | Distinct benign | Benign % |
|---|---|---|---|
| Bot-IoT | 150,000 | 101 | 0.067% |
| NF-BoT-IoT | 45,270 | 12,084 | 26.69% |
| NF-ToN-IoT | 88,846 | 18,616 | 20.95% |
| UNSW-NB15 | 124,368 | 68,034 | 54.70% |

Record source benign fraction alongside every result table, so that if a source-vs-target confound
ever needs ruling in or out, this stratum is there from the start rather than reconstructed after the
fact. (Panel 2's own divergence-as-primary-result claim, once made here by extension, is withdrawn —
Panel 2 is now a single direction; see `Phase 1/05_PANEL2_DECISION.md`.)

⚠️ **NF-BoT-IoT's position on this stratum MOVED at the v2.0 → v2.1 re-freeze, and the move is large.**
The D1 re-sample took it from **777 distinct benign in 12,806 rows (6.07% benign)** to **12,084 in
45,270 rows (26.69% benign)** — a 4.4× shift in source prior, verified against
`frozen/MANIFEST.v2.0.bak.json` and the live `MANIFEST.json`. This matters because source prior is a
*pre-registered analysis stratum*: NF-BoT-IoT sat near Bot-IoT's degenerate end under v2.0 and now sits
next to NF-ToN-IoT in the middle of the range. **Any analysis that stratifies on source prior must use
the v2.1 figure, and any pre-D1 result quoting NF-BoT-IoT at 6.07% is describing a pool that no longer
exists.** The shift was a deliberate, logged intervention (D1), not drift — but it is exactly the kind
of change that silently invalidates a stratified comparison if the stratum value is remembered rather
than re-read from the manifest.

### 12c — Source-adequacy threshold

A source pool needs **≥500 distinct minority-class (benign) rows** to be used as a source, fixed here
before any Gate 2 result exists — not tuned after seeing which pools would otherwise fail.

Below the floor, the direction is **not dropped.** It is reported as the **degenerate-source
stratum** — a deliberate research question (does compression damage cross-network transfer more when
the source's minority class is thin?), not an exclusion.

**Bot-IoT fails this threshold at 101 distinct benign rows** and is reported as the degenerate-source
stratum by design.

**Clearing the ≥500 floor is not the same as having enough data to train the architecture.** D1 was
motivated by NF-BoT-IoT's ratio against MLP(128,64,32)'s 11,649 parameters, and the honest
before/after is:

| | Pool rows | Samples per parameter |
|---|---|---|
| v2.0 (pre-D1) | 12,806 | **1.10** |
| v2.1 (post-D1) | 45,270 | **3.89** |

**A 3.5× improvement that is still thin.** 3.89 samples per parameter remains well below the
rules-of-thumb usually cited for fitting a network of this size, and because the pool is dedup-limited
(12a) it **cannot be improved further** without changing the feature set. This is the honest reading:
D1 fixed a severe problem into a merely uncomfortable one. Two consequences to carry forward:
- NF-BoT-IoT-sourced results should be read with wider error bars than better-provisioned sources —
  and the MDE pilot bears this out empirically (`Phase 1/scripts/results_mde_pilot.json`).
- This ratio is a limitation to state in the write-up, not a resolved item. See
  `Phase 1/04_MLP_ARCHITECTURE_DECISION.md` §6 for why the architecture cannot simply be shrunk to fix
  it.

---

## Checklist before any model is trained

- [ ] Bot-IoT concatenated across all four files and shuffled
- [ ] TON_IoT loaded by header name; shard 6's `uid` handled
- [ ] Training set deduplicated **before** the split
- [ ] Cross-network target **NOT** deduplicated (natural distribution)
- [ ] Target's attack-type distribution printed and checked for coverage
- [ ] All excluded columns dropped (Rule 4)
- [ ] Labels aligned to a single 0/1 convention (0 = benign)
- [ ] Trivial baseline computed for the exact test set in use
- [ ] For a NEW dataset pair: concept-shift screen run (Rule 9) before any training
- [ ] All preprocessing transforms fit on the SOURCE only (Rule 11)
- [ ] For an NN: proto one-hot, log1p on numerics, minority oversampled to parity
- [ ] Seeds recorded
- [ ] Source pool checked against the ≥500 distinct minority-row threshold (Rule 12c); below it,
      reported as the degenerate-source stratum, not dropped
- [ ] Source benign fraction recorded alongside the result (Rule 12b)
