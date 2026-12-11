# 02 — D1 Specification: NF-BoT-IoT re-sample → freeze v2.1 → re-run matrix

**Date:** 6 September 2026 · **Owner:** you · **Blocks:** the harness, Gate 2, everything downstream
**Implementation is yours.** This is the spec and the acceptance criteria, not the code.

---

## 1. Why

NF-BoT-IoT's source pool is **12,806 rows** after deduplication. The architecture the compression
study requires — MLP(128,64,32) — has **11,649 parameters**. That is **1.10 training samples per
parameter**, for **2 of the 6 study directions** (`NF-BoT-IoT → NF-ToN-IoT` and
`NF-BoT-IoT → NF-CIC2018`).

The full NF-BoT-IoT-v2 release holds **135,037 benign rows**. The current pool captured **777** of
them. The 6.0 GB raw bag was deliberately kept on disk for exactly this.

---

## 2. Input and output

**Read:** `Datasets\NF-BoT-IoT-v2\befb58edf3428167_MOHANAD_A4706\data\NF-BoT-IoT-v2.csv` (6.05 GB)

**Write:**
- `Phase 0\frozen\source_NF-BoT-IoT.parquet` — replaced
- `Phase 0\frozen\MANIFEST.json` — version bumped to **v2.1-2026-09-XX**, new hash, new fields
- **Nothing else in `frozen\` changes.** Not one other file.

**Column mapping** — identical to `rerun_matrix_v2.py`, do not re-derive it:

```
proto      = PROTOCOL mapped {6:'tcp', 17:'udp', 1:'icmp'}, else 'other'
duration   = FLOW_DURATION_MILLISECONDS / 1000.0
src_bytes  = IN_BYTES
dst_bytes  = OUT_BYTES
src_pkts   = IN_PKTS
dst_pkts   = OUT_PKTS
y          = Label
```

---

## 3. Method

**Read in chunks.** 6 GB will not fit comfortably in memory alongside pandas overhead. Use
`pd.read_csv(..., usecols=[...], chunksize=1_000_000)` and accumulate.

**Construction rule — take all the benign, then fill with attacks:**

1. Stream the file. From each chunk keep **every** row with `Label == 0`.
2. From each chunk, reservoir-sample or systematically sample attack rows toward the fill quota.
3. Concatenate. Apply the standard cleaning (numeric coercion, `-` → NaN → 0.0, proto lowercased).
4. **Deduplicate on the 6 features + label** (Rule 3a). Count distinct benign — this is the number
   that matters.
5. Fill with attack rows to a **total cap of 150,000**, matching the other source pools.
6. Shuffle with `random_state=7` (the sampling seed, Rule 10).

**Do not balance the classes.** A 50:50 pool would be a different intervention: it changes what the
model sees relative to the other three sources and confounds the source-prior stratum (D2), which is
the axis you are about to pre-register. Take all available distinct benign, then fill. Whatever ratio
falls out is the ratio — record it, don't engineer it.

**This does not violate Rule 3b.** Rule 3b governs *targets*, which must stay natural. Source pools
are already deduplicated and class-reweighted; they are explicitly not natural-distribution objects.
But the construction must be *written down as a rule* rather than done ad hoc — which is precisely
the failure that produced the v1.0 Rule 2 violation.

---

## 4. New manifest fields

Add per dataset, not just NF-BoT-IoT:

```
"sampling_strategy":     "systematic 1-in-N" | "benign-enriched, attack-filled to cap"
"distinct_benign":        <int>
"enrichment_applied":     true | false
"source_sha256_16":       <recomputed>
```

Bump `"version"` to `v2.1-2026-09-XX`. Keep `ton_iot_note` and add an equivalent
`nf_bot_iot_note` recording what was done and why.

---

## 5. Acceptance criteria — all four, before you build anything on top

| # | Check | Pass condition |
|---|---|---|
| 1 | **Distinct benign in the new pool** | **≥ 500** (the D3 source-adequacy threshold). Target ≥ 5,000 given an 11,649-parameter architecture. If it lands under 500, D1 has failed and the architecture decision reopens. |
| 2 | **Target pool untouched** | `target_NF-BoT-IoT.parquet` byte-identical to v2.0. Verify by hash. |
| 3 | **Other 7 source pools untouched** | All 7 hashes match `MANIFEST.json` v2.0 exactly. |
| 4 | **Matrix isolation test** | Re-run all 50 directions. **The 44 directions that do not use NF-BoT-IoT as a source must reproduce this machine's baseline exactly** — compare against `Phase 1/scripts/results_baseline_check.json`, **not** `results_matrix_v2.json` (see below), to 4 decimals. Only the 6 NF-BoT-IoT-as-source rows may move. |

**Criterion 4 is the important one.** It proves the change is isolated. If any of those 44 rows moves,
something other than the NF-BoT-IoT source pool changed, and you stop and find out what before
proceeding. This is the check that would have caught the v1.0 TON_IoT error immediately.

> **Updated 6 Sep 2026 (Task A):** the comparison target for criterion 4 is
> `Phase 1/scripts/results_baseline_check.json`, not `Phase 0/scripts/results_matrix_v2.json`.
> Task A found RandomForest does not reproduce v2.0 exactly on this machine's sklearn 1.9.0
> (drift up to ~0.09 macro-F1 on some directions; DecisionTree and the NN both reproduce almost
> exactly) — a pre-existing environment effect, unrelated to and predating the NF-BoT-IoT
> resample. Diffing against the original v2.0 numbers would make criterion 4 fail on that
> pre-existing RF drift and mask whatever the resample actually does. See
> `07_CHANGELOG.md` 2026-09-06.

---

## 6. Expected outcome

**Should move:** the 6 directions with NF-BoT-IoT as source. Two of them are in the study population
(`→ NF-ToN-IoT`, `→ NF-CIC2018`); one is the deferred candidate (`→ NF-UNSW`).

**Direction of movement is not predictable** — do not assume improvement. More benign coverage should
help the neural network place a boundary, but it also changes the source prior, which changes where a
0.5 threshold lands on the target. **If the two study directions get worse, that is a result, not a
failure** — log it and keep the pool that is methodologically correct rather than the one that scores
better. Choosing a pool on its downstream score is the same class of error as tuning a threshold on
the target.

**Should not move:** everything else. See criterion 4.

---

## 7. Then, and only then

1. Log the run in `Phase 1\07_CHANGELOG.md` — what was done, the four criteria results, what moved.
2. Regenerate `Phase 0\evidence\transfer_matrix_v2.html` from the new results JSON so the current
   matrix page reflects v2.1.
3. Update the population table in `Phase 1\00_INDEX.md` if any direction changed status.
4. **Now** build the harness, against final data.

---

## 8. Practical notes

- **Runtime:** the previous full matrix re-run took **339 seconds** for all 50 directions across three
  model families. The 6 GB streaming read is the slow part — budget 15–25 minutes for that.
- **Save the intermediate.** Write the extracted benign rows to a parquet before deduplicating, so a
  mistake in the dedup or fill step does not mean re-streaming 6 GB.
- **`results_matrix_v2.json` is your baseline for criterion 4** — do not overwrite it. Write the new
  run to `results_matrix_v2_1.json` and diff.
- Script name: `Phase 1\scripts\d1_resample_nf_botiot.py`. Results:
  `Phase 1\scripts\results_d1_verification.json`.

---

## 9. What I'll do

Paste the script when it's written and I'll review it against `06` before you spend the runtime —
specifically Rules 3a, 3b, 5, 10, and the new Rule 12. Paste the four criteria results and I'll tell
you whether they hold. If criterion 4 fails, send me the diff and I'll help find what moved.
