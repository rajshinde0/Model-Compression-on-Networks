# Phase 0 Cleanup — plan and rationale

**Date:** 24 August 2026 · **Script:** `cleanup_phase0.ps1` · **Frees ≈ 65 GB (85% of the project folder)**

---

## Run it

```powershell
cd "G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI"
.\cleanup_phase0.ps1              # DRY RUN — reports only, changes nothing
.\cleanup_phase0.ps1 -Execute     # performs it
```

The script **refuses to run** if anything on the KEEP list is missing, and **verifies afterwards** —
including an explicit count that all 23 TON_IoT shards survive. If verification fails it exits with an
error rather than reporting success.

| | Before | After |
|---|---|---|
| Project folder | ≈ 76.7 GB | **≈ 11.6 GB** |

---

## What gets DELETED — 65 GB

| Item | Size | Why it is safe |
|---|---|---|
| `Datasets\BOT_IOT\PCAPs` | **21.5 GB** | Raw packet captures. Never opened by any script. `implementation_plan.md` puts live packet capture and on-device feature extraction explicitly **out of scope**. |
| `Datasets\IOT_23\*.log` (root only) | **37.4 GB** | Raw Zeek captures. Superseded by `IOT_23\sampled\`, which holds **all 22 captures**, systematically sampled, with `_sampling_manifest.csv` recording the rate. Attack-type coverage is preserved by construction (Rule 8). |
| `Datasets\NF-CSE-CIC-IDS2018-v2\` | 3.2 GB | Superseded by `NF_sampled\NF-CSE-CIC-IDS2018-v2.csv` — the file every NF result actually used. |
| `Datasets\NF-ToN-IoT-v2\` | 2.7 GB | Superseded by `NF_sampled\NF-ToN-IoT-v2.csv`. |
| `Datasets\NF-UNSW-NB15-v2\` | 0.4 GB | Superseded by `NF_sampled\NF-UNSW-NB15-v2.csv`. |
| `BOT_IOT\__ARGUS`, `__PCAPs`, `__Ground Truth` | 88 KB | **668 `_Error.txt` stubs**, 135 bytes each, from the SharePoint bulk-download size limit. Pure junk — the bytes were never sent. |
| `gate1_evidence.html`, `gate1_evidence_v2.html` at the EDI root | 58 KB | Byte-identical duplicates of files already in `Phase 0\evidence\`. |

**Recovery cost if ever needed:** the IoT-23 captures re-download from Stratosphere Lab; the three NF
files from the UQ NIDS-Datasets repository. Roughly half a day each, and neither is on any critical
path. Bot-IoT PCAPs would only matter if the project reversed its scope decision on live capture.

---

## What gets ARCHIVED — moved to `Phase 0\_archive\`, ~200 KB

**These are not deleted, and the reason matters.** `07_CHANGELOG.md` cites them as the record of
figures that were measured, found wrong, and corrected. Delete them and the changelog becomes a set of
unverifiable assertions — which is exactly the wrong answer when a reviewer or examiner asks *"how do
you know your earlier numbers were wrong?"* Being able to produce the wrong page is what makes the
correction credible.

At 200 KB there is no disk argument for deleting them. The only argument is folder noise, and a
subfolder solves that.

**`_archive\docs\`**

| File | Superseded by |
|---|---|
| `05_VERDICT_AND_DECISION.md` | `09` — it recommends Option A, which the guide overruled |
| `10_GATE2_PROBE.md` | `11` — built on the withdrawn v1.0 dataset |
| `gate1_findings.md` | `04`, `08` — earliest draft, pre-v3 numbers |

**`_archive\evidence\`** — 7 superseded result pages, including the two with **known-wrong numbers**
(`gate1_evidence_v1_superseded.html`, unrepresentative Bot-IoT stand-in; `gate1_evidence_v2.html`,
deduplicated-target bug).

**`_archive\scripts\`** — 21 exploratory / pre-v2.0 scripts and 13 of their result JSONs.

An `_archive\README.md` is written explaining what the folder is and that **nothing in it is current**.

---

## What is NEVER touched

The script verifies each of these before and after, and aborts if any is missing.

| Path | Why |
|---|---|
| `TON_IOT[USNW]\...\Processed_Network_dataset` (23 shards, 3.4 GB) | **Rule 2.** The v2.0 freeze was rebuilt from these on 23 Aug, specifically to fix a violation of this rule. Deleting them re-creates the exact error we just spent a morning correcting. The script counts them afterwards and fails loudly if the count is not 23. |
| `NF-BoT-IoT-v2\` raw (6.0 GB) | **Held deliberately.** Its deduplicated source pool is only **12,806 rows with 777 benign** — the thinnest of all eight datasets — and NF-BoT-IoT is a source in **2 of the 6 working directions**. If Gate 2 finds the neural network needs a denser sample, this is the only way to produce one without re-downloading. |
| `BOT_IOT\__Dataset\5%\All features` (1.0 GB) | Source in 2 of 6 working directions. |
| `IOT_23\sampled\` (0.35 GB) | The IoT-23 data every result used. |
| `NF_sampled\` (0.69 GB) | The NF data every result used. |
| `UNSW_NB15\` (48 MB) | Source in 1 working direction. |
| `TON_IOT[Kaggle]\` (30 MB) | **Keep, but never use as data** (Rule 2 — it is a derivative of the same capture). It is the evidence for changelog error #6. |
| `Phase 0\frozen\` (22 MB) | The v2.0 versioned dataset — the Phase 0 deliverable. |
| All current documents, `evidence\`, current `scripts\` | In use. |

---

## What survives in `Phase 0\` afterwards

**Documents:** `00_INDEX` · `01_DATA_INVENTORY` · `02_SCHEMAS_AND_ALIGNMENT` · `03_METHODOLOGY` ·
`04_RESULTS` · `06_PREPROCESSING_CONTRACT` · `07_CHANGELOG` · `08_GUIDE_BRIEFING` ·
`09_OPTION_B_SCOPE` · `11_CORRECTION_AND_FAILURE_DIAGNOSIS`

**Evidence:** `transfer_matrix_v2.html` (all 50 directions, current) · `failure_diagnosis.html` ·
`guide_briefing.html`

**Scripts:** `edi_data.py` · `rebuild_ton23.py` · `rerun_matrix_v2.py` · `diagnose_failures.py` ·
`nn_recipe_test.py` · `samenet_check_v2.py` + 4 current result JSONs

**Data:** `frozen\` v2.0 — 16 parquet files + `MANIFEST.json`

---

## Two things added during this cleanup

Archiving the old pages would have left gaps. Both are now filled:

1. **`evidence\transfer_matrix_v2.html`** — the full 50-direction matrix on corrected v2.0 data, with
   RF / DT / NN columns. Replaces `transfer_matrix_8datasets.html`, which was v1.0 data. Without this
   there would have been no current full-matrix page.
2. **`scripts\samenet_check_v2.py`** and **`results_samenet_v2.json`** — the same-network reference
   figures quoted in `PHASE0_TEAM_REFERENCE.md` §4 and §6 were computed on v2.0 data but had never
   been written to disk.

---

## Open follow-up, not part of this cleanup

**`04_RESULTS.md` still contains pre-correction TON_IoT figures.** It is not archived — a document
called RESULTS is the first thing a reviewer opens — but it needs a v2.0 refresh before any paper
draft cites it. Same for `edi_data.py`, which was written for the TON_IoT + Bot-IoT pair and predates
the 8-dataset, 23-shard loading path.
