# 01 — Phase 1 Improvement Backlog

**Project:** Impact of Model Compression on Cross-Network Generalization in IoT Intrusion Detection Systems
**Date:** 24 August 2026 · Week 1, Day 1
**Author:** external review pass (Claude), commissioned by Member A
**Basis:** `PHASE0_TEAM_REFERENCE.md` v1.0 · `TEAMMATE_INSTRUCTIONS.md` · `Phase 0/00_INDEX.md` · `Phase 0/06` · `Phase 0/07` · `Phase 0/09` · `Phase 0/11` · `implementation_plan.md` v2.1 · `frozen/MANIFEST.json` v2.0-2026-08-23 · full recursive walk of `G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI`
**Data version referenced throughout:** `frozen/` v2.0-2026-08-23
**Status:** proposal. Nothing here is binding until Member A accepts it into `06` or the plan.

> **Confidence tags used below:** (certain) = arithmetic or direct observation from a file on disk ·
> (likely) = strong inference from documented evidence · (guessing) = filling a gap, verify before acting.

---

## 0. Recommendation summary

### 0.1 The three open decisions

| # | Decision | Recommendation |
|---|---|---|
| **D1** | Re-sample NF-BoT-IoT denser from the held 6.0 GB raw? | **Yes — this week.** Build a benign-enriched *source* pool. Re-freeze as **v2.1** and re-run the 50-direction matrix (the last full re-run cost 339 s). Then declare v2.1 the final pre-Gate-2 freeze and write the source-pool construction rule into `06` as **Rule 12** so it is never re-litigated. |
| **D2** | Add source class prior to the pre-registration? | **Yes — unambiguously, before any compression number exists.** Costs one paragraph now. Without it, panel divergence — the plan's own "best available outcome" — is uninterpretable and therefore unpublishable. |
| **D3** | Bot-IoT's 101-benign source: limitation or Gate 2 exclusion? | **Neither. Make it a third pre-registered stratum.** Define a *source-adequacy threshold* now (distinct benign rows in the source pool), before seeing Gate 2 numbers. Directions failing it are reported separately as a degenerate-source stratum rather than dropped. This converts the project's biggest hidden weakness into a free research question: *does compression damage transfer more when the source's minority class is thin?* |

### 0.2 The five things that matter most

1. **Tell the guide the population is 6, not 9** (§5.1). Flagged red in the changelog on 23 Aug as "the highest-priority action of week 1." It is now week 1.
2. **Fix the measurement-resolution claim** (§3.1). The project believes it can resolve compression effects above 0.01 macro-F1. With 5 seeds and unpaired comparison the real figure is closer to **0.09**. Phase 3 is built on the wrong number.
3. **Decide the threshold policy inside the harness, now** (§1.4). Compression shifts calibration. At a fixed 0.5 threshold, the Phase 3 gap-vs-compression curve measures threshold drift and generalization loss mixed together, with no way to separate them afterwards.
4. **Drop the oversample-to-parity prescription for Keras** (§1.3). It was a workaround for an sklearn limitation that Keras does not have, and on Bot-IoT it replicates 101 rows ~1,500× each.
5. **Write a changelog correction: the 24 Aug cleanup never executed** (§4.1). 77.6 GB still on disk against a claimed 11.6 GB.

---

## 1. Blocking — methodology. Fix before any Phase 1 number is recorded.

### 1.1 Source class starvation is undocumented — P0

(certain — arithmetic from `frozen/MANIFEST.json`)

| # | Direction | Source pool rows | Distinct benign | Benign % | Panel |
|---|---|---|---|---|---|
| 1 | Bot-IoT → IoT-23 | 150,000 | **101** | 0.067% | 1 |
| 3 | Bot-IoT → TON_IoT ⚠ | 150,000 | **101** | 0.067% | 1 |
| 4 | NF-BoT-IoT → NF-ToN-IoT | **12,806** | 777 | 6.07% | 1 |
| 5 | NF-BoT-IoT → NF-CIC2018 | **12,806** | 777 | 6.07% | 2 |
| 2 | NF-ToN-IoT → NF-CIC2018 | 88,846 | 18,616 | 20.95% | 2 |
| 6 | UNSW-NB15 → NF-ToN-IoT ⚠ | 124,368 | 68,034 | 54.70% | 1 |

Four of six directions, and **three of Panel 1's four**, train a benign-vs-attack detector on a source with under 7% benign — two of them on 101 distinct rows.

Phase 0 established at length that Bot-IoT is unusable as a **target** because it has no benign class (Mechanism 1, 12 directions). It never asked the symmetric question about Bot-IoT as a **source**. The asymmetry is real — a source only needs enough benign examples to place a boundary, not enough to score against — but "enough" is not 101, and nowhere in the documentation set is that number written down next to the six directions it underwrites.

(likely) This is also the best available explanation for the NN's cross-network seed instability. `Bot-IoT → IoT-23` shows F1 ±0.3146 at MLP(32,16) in `11` Test 4 — the largest spread in the study — and it collapses to ±0.0005 when the network is widened. A boundary fitted to 101 replicated points is exactly the kind of thing that moves wholesale with the random seed.

**Action:** adopt D3. Pick the source-adequacy threshold before Gate 2 runs. A defensible starting point is **≥1,000 distinct minority-class rows in the source pool** (guessing — the number is a judgement call, but it must be fixed *before* the results, not after). Record the choice and its date in `06`.

### 1.2 MLP(128,64,32) cannot be trained on NF-BoT-IoT — P0

(certain)

- `MLP(128,64,32)` on 9 one-hot inputs = **11,649 parameters** (`PI_SETUP.md` §3, restated in plan §5).
- NF-BoT-IoT's entire deduplicated source pool = **12,806 rows**.
- **≈1.1 training samples per parameter**, for two of the six directions.

The plan makes that architecture a *mandatory* Gate 2 candidate, and correctly so — MLP(32,16) at 865 params saves 2.5 KB under int8, which no instrument on any hardware can measure, and that makes Phases 2–4 vacuous. So two constraints collide head-on: the architecture the compression study needs is the one a third of the population cannot support.

The escape hatch is already on disk and already documented. From the 24 Aug changelog entry, on why `NF-BoT-IoT-v2` raw (6.0 GB) was kept:

> "If Gate 2 finds the network needs a denser sample this is the only way to produce one without re-downloading. **Held at the user's decision.**"

That decision is due now, in week 1 — not at Gate 2, because the harness should be validated against final data.

**Action:** D1.

### 1.3 Rule 11's oversample-to-parity is an sklearn workaround that Keras does not need — P0

(certain that Keras supports `class_weight`; likely on the consequence)

`06` Rule 11 says:

> "`MLPClassifier` has no `class_weight`. Mirror the trees' `class_weight='balanced'` by oversampling the minority class to parity, or the comparison across model families is not like-for-like."

That was the right call for the sklearn probe. Phase 1 moves to **Keras**, and `model.fit(..., class_weight={0: w0, 1: w1})` is natively supported. Keeping the oversampling prescription after the toolchain change carries a real cost:

- On Bot-IoT it replicates **101 distinct benign rows to ~149,899**, roughly **1,500 copies each**, seen every epoch. That is memorisation pressure, not a learned boundary.
- Oversampling and loss reweighting are near-equivalent for a tree. They are **not** equivalent for an MLP trained with minibatch SGD and early stopping — replication changes the effective epoch length, the minibatch composition, and the early-stopping trigger.
- So the current recipe does not achieve the like-for-like comparison Rule 11 claims for it. It achieves the opposite.

**Action:** amend Rule 11 for the Keras path — use `class_weight` in `fit()`, not row replication. Log the amendment in the Phase 1 changelog. If Member B wants both, run oversampling as an ablation on one direction and report the difference; do not make it the default.

### 1.4 Threshold policy is unspecified, and it is the study's largest confound — P0

(likely, and I hold this one firmly)

Every macro-F1 in Phase 0 uses the default 0.5 threshold inherited from the source. Phase 0 itself proved that this threshold is the dominant failure mode: **Mechanism 3 accounts for 11 of the 41 failures**, where tree ROC-AUC is a perfectly usable 0.63–0.73 and macro-F1 fails anyway because the cut lands in the wrong place.

Now consider what Phase 3 does. Quantization and pruning both change a model's output distribution. So the Phase 3 gap-vs-compression curve will move for two entirely different reasons — genuine loss of ranking quality, and pure threshold drift — and at a fixed 0.5 threshold **there is no way to separate them after the fact**.

**Action, all three parts, specified in the harness now because Phase 3 reuses it unchanged:**

1. Report **ROC-AUC gap as a co-headline** alongside macro-F1 gap, not merely as a Rule 6 gate check. ROC-AUC is threshold-free, so the divergence between the two curves *is* the calibration signal, measured for free.
2. Fix the default at 0.5 for the headline, and state it.
3. Emit, per variant, a **source-validation-calibrated threshold** as a secondary column — threshold chosen on a held-out split of the *source*, never the target. This is the same machinery the Mechanism 3 sub-experiment needs (§1.5), so it is built once.

### 1.5 Scope the calibration sub-experiment properly — P1

`11` and the changelog both flag this and both say "untested, do not act on it." Correct. But it is currently an orphan: named as a Gate 2 sub-experiment with no protocol, no owner, and no reporting slot.

The temptation is obvious and should be named out loud: up to 11 additional directions could clear the baseline honestly, taking the population from 6 to as many as 17. **Do not let it expand the study population.** It changes the design mid-flight, and the honest version needs a source-validation threshold protocol that does not exist yet.

**Action:** run it, report it as a **standalone secondary result** ("how many Phase 0 failures were calibration rather than transfer failures"), and keep the Gate 2 population defined on the fixed-threshold rule. Owner B, half a day, after Gate 2 reports — not before.

### 1.6 The Gate 2 bar was quietly loosened — P1

(certain — compare plan v2.0 and v2.1)

| Version | Gate 2 pass criterion |
|---|---|
| v2.0 | ≥4 directions clear the bar under **both** model families (of 2) |
| v2.1 | ≥4 directions clear the bar under **at least two of the three** families |

Passing under 2-of-3 is strictly easier than 2-of-2. The gate was weakened in the same edit that grew the population from 5 to 6 and added logistic regression. Neither the plan nor `11` acknowledges this.

Adding LR was well argued on its merits (`11` §7) and I do not dispute it. But a criterion that gets easier at the moment the study needs it to pass is the first thing a reviewer will find.

**Action:** either restate the criterion as "≥4 under **DecisionTree and at least one smooth family**" — which preserves the original intent, that transfer must survive a change of function class — or keep 2-of-3 and add one sentence in the plan acknowledging the loosening and why it is justified. Do not leave it silent.

### 1.7 The same-vs-cross gap compares differently-processed test sets — P2 (document, don't fix)

(certain on the mechanism; the gap is still the right measurement)

The gap is `same-network (deduplicated, held-out split, Rule 3a)` minus `cross-network (natural, untouched, Rule 3b)`. Both rules are correct in isolation. Their combination means the headline number differences two test sets built under different processing.

It matters most where duplicate rates are extreme — Bot-IoT 81.89%, TON_IoT 60.84%. A natural target weights a handful of flow patterns enormously, which is the honest thing to do and is exactly why Rule 3b exists, but it must be stated as a property of the gap rather than left implicit.

**Action:** one paragraph in the Phase 1 methodology doc. No change to the rules.

---

## 2. Data and freeze

### 2.1 Build a benign-enriched NF-BoT-IoT source pool — P0

(likely on feasibility — verify against the raw file before committing)

The 16 Aug changelog records that NF-BoT-IoT-v2's full release holds **135,037 benign rows** at 0.36%. The current source pool captured 777 of them after deduplication. The raw 6.0 GB bag is on disk at `Datasets\NF-BoT-IoT-v2\befb58edf3428167_MOHANAD_A4706\`.

**This does not violate Rule 3b.** Rule 3b governs *targets*, which must stay natural. Source pools are already deduplicated (3a) and already class-reweighted, so they are explicitly not natural-distribution objects. Enriching a source pool for minority coverage is a legitimate construction — it just has to be *written down as a rule* rather than done ad hoc, which is precisely the failure that produced the v1.0 Rule 2 violation.

**Action:** new **Rule 12 — source pool construction**. Sources are sampled to maximise distinct minority-class rows subject to a stated cap; targets are never touched. Record per dataset in the manifest: sampling strategy, distinct benign count, and whether enrichment was applied.

### 2.2 Bot-IoT cannot be fixed the same way — P1

(certain) The 5% subset contains **477 benign rows in 3,668,522** — that is the whole population available, not a sampling artifact. The 74-file "Entire Dataset" family was never downloaded and `01_DATA_INVENTORY.md` records it as not required.

So Bot-IoT stays at ~101–477 distinct benign no matter what. That is what makes D3 necessary rather than optional: you cannot engineer the problem away, so you pre-register around it.

**Action:** confirm with Member A whether acquiring the full Bot-IoT release is worth one download attempt. (guessing) My expectation is that it is not — the benign fraction is a property of the testbed, not the subset — but it is a cheap question to close.

### 2.3 Verify frozen parquets against the manifest hashes — P1

`MANIFEST.json` records a `source_sha256_16` for each of the 8 source pools. Nobody has re-verified them since the v2.0 rebuild on 23 Aug. Sixteen parquet files, one script, five minutes.

**Action:** `scripts/verify_frozen.py`, writes `results_verify_frozen.json`, run before the harness is trusted and again after any re-freeze.

### 2.4 Neutralise `edi_data.py` — P0 (trivial, high consequence)

Direct contradiction between two day-one documents:

| File | Says |
|---|---|
| `Phase 0/00_INDEX.md` doc map | "`scripts/edi_data.py` — **The shared loader. Import this — do not write your own.**" |
| `TEAMMATE_INSTRUCTIONS.md` §8 | "Labelled 'the shared loader' but **predates** the 8-dataset, 23-shard path. **Do not import it.**" |

A teammate reading `00_INDEX` first — which is the documented reading order — imports a loader that predates the Rule 2 fix.

**Action:** rename to `edi_data_v1_superseded.py`, add a module-level docstring pointing at `frozen/`, and fix the `00_INDEX` line. Ten minutes. Leaving it is the single cheapest way to reproduce the 3.7× error in a different workstream.

### 2.5 Refresh `04_RESULTS.md` to v2.0 — P2

Carries pre-correction TON_IoT figures. Deliberately not archived, on the sound reasoning that a reviewer opens the file called RESULTS first. Currently mitigated only by a note in `TEAMMATE_INSTRUCTIONS` §8.

**Action:** add a v2.0 section at the top with a banner marking everything below it historical. Do not delete the old figures — they are the audit trail.

---

## 3. Statistical design

### 3.1 The claimed measurement resolution is wrong by roughly 9× — P0

(certain on the inputs; likely on the exact multiplier)

`PHASE0_TEAM_REFERENCE.md` §3.3 states:

> "Bootstrap confidence intervals — 1,000 resamples of the target. Widths came out 0.004–0.006, **so a compression effect above ~0.01 macro-F1 is detectable.**"

That inference conflates two different sources of variance. The bootstrap CI measures **sampling noise on the target only**, holding the trained model fixed. It says nothing about variance across trained models — and that is the variance that dominates here:

| NN macro-F1 seed-to-seed std | Value | Source |
|---|---|---|
| Same-network | 0.0082 | ref §6 |
| Cross-network, mean | **0.0522** | ref §6 |
| Cross-network, worst direction | **0.2928** (NF-CIC2018 → IoT-23) | changelog 23 Aug |

With 5 seeds and an unpaired comparison between two compression levels at sd = 0.0522, the minimum detectable difference at conventional power is approximately **0.09 macro-F1** — not 0.01. On the worst directions it is far larger. (likely)

Phase 3's entire deliverable is a gap-vs-compression *curve*. If the real resolution is 0.09, most of that curve is noise for the MLP.

**Action, three parts, all cheap:**

1. **Raise the NN seed count to 10.** The plan's ≥5 is a floor, not a target. These models train in seconds; there is no cost argument.
2. **Use a paired design.** Derive every compression variant from the *same* base model per seed, and report the paired difference `gap(compressed_s) − gap(fp32_s)` per seed rather than differencing two independent means. The seed-driven component cancels. (guessing on magnitude — plausibly an order of magnitude tighter, but measure it in Phase 1 rather than assuming.)
3. **Correct the claim in the reference document.** It is currently the number Members B, C and D will design against.

### 3.2 The harness must be built for pairing from day one — P0

`TEAMMATE_INSTRUCTIONS` calls the harness "the single most reused piece of code in the project," and Phase 3 reuses it unchanged. Pairing is impossible to retrofit if the harness only emits aggregates.

**Harness must emit, per run:** seed triple (sample / split / model), base-model identifier, per-seed metrics **unaggregated**, the raw score vector or a sufficient statistic for post-hoc thresholding, target attack-type distribution (Rule 8), and the data version tag. Aggregation happens in the analysis layer, never in the harness.

### 3.3 Pre-register the source-prior stratum — P0

(this is D2)

The current split controls **target** benign fraction. It does not control **source** benign fraction, and within Panel 1 the source prior runs from **0.067% (Bot-IoT) to 54.70% (UNSW-NB15)** — a range wider than the between-panel target contrast the split was designed around.

I disagree with the stated rationale for the split, for two reasons:

- The rationale is "compression makes models more conservative, and a conservative model is over-rewarded on an 88%-benign target." But macro-F1 against a `max(always-attack, always-benign)` baseline already absorbs most of that — a model drifting toward always-benign converges *to* 0.4681 on NF-CIC2018, i.e. to the baseline, not above it. Rule 6 was built to kill exactly this artifact.
- More seriously, "conservative" has no fixed direction. It means *drift toward the training prior*. A compressed Bot-IoT model (99.93% attack) drifts toward **attack-everywhere** — punished on NF-CIC2018, rewarded on TON_IoT. That is the opposite of the assumed mechanism.

**What I'd do instead:** keep the target-balance split exactly as pre-registered — it costs nothing and removing it after the fact looks like p-hacking — and **add source benign fraction as a second reported stratum, pre-registered this week.**

**The risk in the current approach:** if Panel 1 and Panel 2 diverge, the plan calls that "the best available outcome" and "a primary contribution." But with source and target priors confounded across only six rows, you will not be able to attribute the divergence to either. You would be publishing the project's most interesting claim with no defence available.

### 3.4 State the inference framing explicitly — P2

Phase 3 produces 6 directions × 3 families × ~5 compression levels × 2 techniques. That is a large grid and there is no correction strategy written down.

**Action:** one sentence in the Phase 3 methodology declaring the analysis **descriptive and pre-registered** — curves with seed spread, no null-hypothesis significance testing on individual cells. That is both honest and easier to defend than a Bonferroni argument over a grid this shape.

### 3.5 Report per-cell seed spread in the which-survives map — P2

Already implied by Guiding Principle 5. Make it a hard column in the table spec so it cannot be dropped for layout reasons.

---

## 4. Documentation integrity

### 4.1 The 24 Aug cleanup never executed — P0

(certain — measured on disk today)

The changelog entry claims 76.7 GB → 11.6 GB plus an archive of 3 documents, 7 evidence pages, 21 scripts and 13 result JSONs. Actual state:

| Claimed | Actual |
|---|---|
| 11.6 GB on disk | **77.6 GB** |
| `BOT_IOT\PCAPs` deleted (21.5 GB) | present, 21.5 GB |
| `IOT_23\*.log` deleted (37.4 GB) | present, **37.7 GB** |
| 3 NF raw bags deleted (6.3 GB) | all present |
| 668 `_Error.txt` stubs deleted | **734** present |
| 2 root duplicate HTMLs deleted | both present |
| `Phase 0/_archive/` created with 44 items | **does not exist** — every file still live at its original path |

What *did* happen: `evidence/transfer_matrix_v2.html`, `scripts/samenet_check_v2.py` and `results_samenet_v2.json` were created. (likely) `cleanup_phase0.ps1` was run in its default dry-run mode and the file-generation steps were done by hand.

The changelog is append-only and must never be rewritten, so this needs a **new entry**, not an edit. By the project's own framing — "Phase 0 logged seven errors it made and corrected… that list is a strength" — this is error #8, and logging it is the cheapest credibility the project will ever buy.

**Action:** append the correction entry, then decide separately whether to actually run the cleanup. **Sequencing matters: do not delete `NF-BoT-IoT-v2` raw until §2.1 is complete.** It is the input.

### 4.2 `00_INDEX.md` contradicts itself three times — P0

It is second in the documented day-one reading list and currently tells a new teammate:

- "**one** transfer direction works out of eight tested" (Gate 1 v3 banner, superseded)
- "Option B — transfer-panel study over all **nine** working directions" (23 Aug scope banner)
- "Only **5** of the 9 directions survive both model families" (probe banner)
- "**The population is 6, not 5**" (correction banner)

All four are present, in that order, on one screen. Three of them are withdrawn. Plus the `edi_data.py` contradiction in §2.4 above.

**Action:** rewrite the status board to state the current position once, and move the superseded banners into a clearly-labelled "history of this status board" section at the bottom. Preserve them — they are the audit trail — but stop leading with them.

### 4.3 Stale lines in `implementation_plan.md` v2.1 — P1

| Location | Says | Should say |
|---|---|---|
| §1 current-state table | frozen at "**v1.0**-2026-08-23" | v2.0-2026-08-23 |
| §1 "What Phase 0 established" | failure mechanisms **12 / 22 / 7**, third = "source signal dead in target" | **12 / 18 / 11**, third = calibration failure (changelog 23 Aug taxonomy entry) |
| §6 calendar, week 2 | "4 sources × **2 families** × 5 seeds" | 3 families |

The mechanism-count line matters most — the plan of record still carries the description that `07` explicitly corrected as *wrong*, and it is the version Member C will read when scoping Phase 2.

### 4.4 `Phase 1/` is empty — P0

`DOCUMENTATION\Phase 1\` exists with zero files. The structure is specified in `TEAMMATE_INSTRUCTIONS` §7.1 and should be scaffolded before Member B writes any code, so the first script lands in the right place.

**Action:** create `00_INDEX.md`, `07_CHANGELOG.md` (append-only, seeded with a day-one entry), and empty `evidence/`, `scripts/`, `models/`.

### 4.5 Root-level clutter — P2

`gate1_evidence.html`, `gate1_evidence_v2.html` and `gate1_findings.md` sit at the EDI root, duplicating copies already in `Phase 0/evidence/`. Low stakes, but the root is where a reviewer looks first.

### 4.6 Retire Rule 9 rather than reworking it — P2

`11` §2 lists "Rule 9 rework" as an open item and `06` carries a downgrade banner. My recommendation is **do not spend Phase 1 time reworking it.** It has two independent known failures — it misses dead-signal cases, and on the expanded evidence its counts no longer track outcome (0 opposite → fails; 2 opposite → passes, twice). Repairing it is a research project of its own with no payoff for this paper.

**Action:** demote it from "Rule 9" to an appendix diagnostic in `06`, renumber nothing (rules are cited by number across the doc set), and state in the paper's limitations that the screen was tried and abandoned with the reason. That is a finding too.

---

## 5. Scope and stakeholder

### 5.1 The guide still believes the population is nine — P0, top of the list

From the 23 Aug changelog, marked as a standing red item:

> "the guide approved Option B on the basis of **nine** directions and has not yet been told the Gate 2 probe cut it to **five**. This is the highest-priority action of week 1."

It has since moved to six, which is better news than the entry anticipated — but the conversation still has not happened, and it is now week 1.

**Action:** one meeting or one email this week, covering four things together since they are all guide-facing:
1. Population 9 → 6, with the reason (model-family sensitivity), and that this is itself a reportable finding.
2. The dataset correction and re-freeze — lead with it. Self-reported errors land well; discovered ones do not.
3. The IoT→IoT framing decision (§5.2).
4. Third model family added.

### 5.2 IoT→IoT framing — P1, decide with the guide now

Three of six directions are IoT → IoT. The plan recommends leading with those three and presenting the enterprise directions as evidence the effect is not IoT-specific, keeping the paper title intact. **I agree with that recommendation** — the alternative retitle weakens the contribution's framing for no methodological gain.

Deciding it during Phase 5 writing is expensive. Deciding it in week 1 is free. Bundle it with §5.1.

### 5.3 `NF-BoT-IoT → NF-UNSW` candidate — P1

Passes under the NN (0.5917, ROC 0.723), inverts under trees (0.3608). Decision deferred to Gate 2, correctly.

**Action:** pre-register the decision rule *before* Gate 2 produces the number, otherwise the choice will be made on whether it helps the count reach 4. NF-UNSW is 96.02% benign, which makes it a fourth distinct target-balance regime and arguably a Panel 2 member rather than a Panel 1 one.

### 5.4 Rule 7 (multiclass) is orphaned — P2

`06` Rule 7 constrains multiclass work to {Normal, DoS, DDoS, Scanning}. No phase in the plan v2.1 does any multiclass work.

**Action:** either mark Rule 7 dormant with a note ("retained for any future multiclass extension; not exercised in Phases 1–5"), or state multiclass as an explicit non-goal. Right now it reads as an unstated deliverable.

### 5.5 Start the related-work thread in week 1 — P2

Hooker (2019) on compression and disparate impact under distribution shift is the paper's framing anchor and it appears only in Phase 5. Member D has Pi work in week 1 and nothing else until week 9.

**Action:** Member D drafts the related-work section in the weeks 2–8 gap. It is the cheapest slack-filling available and it de-risks Phase 5, the most schedule-exposed phase.

---

## 6. Hardware and Phase 4 (parallel, Member D)

### 6.1 Six-point Pi acceptance test — P0, week 1

Already specified in `PI_SETUP.md` §6 with a hard deadline of 18 Oct. Do it now while it is cheap. Bookworm 64-bit Lite, `tflite-runtime` needs glibc ≥ 2.34, 5 V/2.5 A supply, heatsink, `vcgencmd get_throttled` reading `0x0` after a 10-minute stress loop. No changes recommended — the protocol is sound.

### 6.2 Define the throughput metric concretely — P1

"Throughput (flows/sec)" is the right headline choice and the reasoning in `PI_SETUP.md` §3 is correct. But it is not yet a measurement:

- **Batch size is undefined.** It is the free parameter that determines how much interpreter overhead is amortised, so a single value must be fixed and justified, or throughput must be reported as a curve over batch size.
- **The comparison threshold is asserted, not derived.** "~300 Mbps usable network" needs converting to a flows/sec target using a stated mean flow size before it can serve as the Phase 5 decision rule.

**Action:** fix both in Phase 1, not Phase 4 — the decision rule in Phase 5 depends on them and a late change invalidates the analysis.

### 6.3 Pre-declare the power noise floor — P1

The plan already says to fall back to the FLOPs/size proxy if the delta sits inside the meter's noise floor. **Declare the numeric floor before measuring** (guessing: ~0.05 W at ~1 Hz for a USB inline meter, per `PI_SETUP.md`), so the fallback is a pre-registered rule rather than a judgement made after seeing an inconvenient result.

### 6.4 Rehearse the Streamlit demo twice on the Pi — P2

Already in the plan. Flagging it because 1 GB with a 250–400 MB resident dashboard is genuinely tight and the demo is a graded artifact.

---

## 7. Deliberately NOT doing

Stating these so they do not get re-opened:

| Item | Why not |
|---|---|
| Reworking Rule 9 into a valid predictor | Two independent known failure modes. Own research project, no payoff for this paper. Retire it (§4.6). |
| Growing the population via the calibration fix | Tempting (6 → up to 17) and it changes the design mid-flight. Report as a standalone secondary result (§1.5). |
| Acquiring more datasets | Eight tested, three rejected without download, 50 directions measured. The zero-two-way result is structural, not a sampling problem. Adding a ninth dataset buys nothing and costs weeks. |
| Executing the 65 GB cleanup this week | `NF-BoT-IoT-v2` raw is the input to §2.1. Re-sample first, then clean. |
| Deleting `_archive` candidates | The changelog cites them as evidence that the wrong figures existed. Being able to produce the wrong page is what makes the correction credible. |
| Re-freezing more than once | v2.1 for the NF-BoT-IoT enrichment, then frozen until after Gate 2. Three freezes in a week destroys confidence in all of them. |

---

## 8. Suggested week-1 sequence

| Order | Item | § | Owner | Est. |
|---|---|---|---|---|
| 1 | Guide conversation — population 6, correction, framing, third family | 5.1, 5.2 | A | 1 h |
| 2 | Neutralise `edi_data.py`; fix the `00_INDEX` loader line | 2.4 | A | 15 m |
| 3 | Changelog correction — cleanup never executed | 4.1 | A | 20 m |
| 4 | Scaffold `Phase 1/` | 4.4 | A / B | 20 m |
| 5 | Rewrite `00_INDEX` status board | 4.2 | A | 45 m |
| 6 | Fix the three stale lines in the plan | 4.3 | A | 15 m |
| 7 | **Pi 6-point acceptance test** (parallel, independent) | 6.1 | D | 1 day |
| 8 | Verify frozen parquet hashes | 2.3 | B | 30 m |
| 9 | **Decide D1/D2/D3 and write them into `06`** (Rule 12, source-adequacy threshold, source-prior stratum) | 0.1 | A + B | 2 h |
| 10 | Re-sample NF-BoT-IoT → freeze **v2.1** → re-run the 50-direction matrix | 2.1 | B | half day |
| 11 | Build the harness — pairing-ready, threshold policy, ROC-AUC co-headline | 1.4, 3.2 | B | 2 days |
| 12 | Amend Rule 11 for the Keras `class_weight` path | 1.3 | B | 15 m |
| 13 | Correct the resolution claim in the reference doc; raise NN seeds to 10 | 3.1 | A + B | 30 m |
| 14 | Restate or acknowledge the Gate 2 criterion change | 1.6 | A | 15 m |

Items 1–9 are roughly a day of Member A's time and unblock everything else. Items 11–13 are Member B's critical path and should not start before item 10 lands, so the harness is validated against final data.

---

## 9. Provenance

No new measurements were made for this document. Every figure is quoted from `frozen/MANIFEST.json` v2.0-2026-08-23, `Phase 0/07_CHANGELOG.md`, `Phase 0/11`, `PHASE0_TEAM_REFERENCE.md` v1.0, or `implementation_plan.md` v2.1, except the disk-state findings in §4.1, which were measured by a recursive directory walk of `G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI` on 24 Aug 2026 (1,265 entries, depth 5; totals computed from reported file sizes).

Parameter counts in §1.2 are quoted from `PI_SETUP.md` §3, not recomputed.

The minimum-detectable-effect estimate in §3.1 assumes an unpaired two-sample comparison at 80% power, α = 0.05, sd = 0.0522, n = 5 per condition. It is an order-of-magnitude argument, not a formal power analysis — the point survives a factor of two either way.
