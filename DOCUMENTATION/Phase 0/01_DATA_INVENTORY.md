# 01 — Data Inventory

**Last updated:** 16 Aug 2026
**Root:** `G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI\Datasets\`

---

## 1. Bot-IoT

### 1.1 What is present

| Path | Files | Rows | Notes |
|---|---|---|---|
| `BOT_IOT\__Dataset\5%\All features\UNSW_2018_IoT_Botnet_Full5pc_{1..4}.csv` | 4 | **3,668,522** | ✅ The working dataset. ~1.017 GB, 46 columns. |
| `BOT_IOT\Ground Truth\*.csv` | 3 | 21,601 | Small per-attack verification samples. 37 columns, semicolon-delimited. **Not representative** — see §1.4. |
| `BOT_IOT\Dataset\Entire Dataset\..._Feature_Names.csv` | 1 | 0 | 203-byte header list only. Documents 35 columns — **does not match the 5% files**. |
| `BOT_IOT\ARGUS\**\*.argus` | 7 | — | Raw Argus binaries, 496 KB. Need the `ra` tool. Unused. |
| `BOT_IOT\PCAPs\**\*.pcap` | 98 | — | ~20 GB raw packet captures. Unused. |
| `BOT_IOT\The Bot-IoT Dataset.pdf` | 1 | — | Dataset paper. |
| `BOT_IOT\Dataset\Features Explanation\Total Feature Description.xlsx` | 1 | — | Feature dictionary. |

### 1.2 What failed to download

**672 `*_Error.txt` stub files, 135 bytes each.** Every folder prefixed `__` originally contained
only stubs. Stub contents:

```
The file size exceeds the allowed limit.
CorrelationId: 268f92fd-529c-4bfc-975b-d24b47be204a
```

This is a SharePoint bulk-folder-download size limit, not corruption — the bytes were never sent.
The 5% subset was recovered by downloading the four files **individually**. The 74-file "Entire
Dataset" family (~73M rows) remains missing and is **not needed** — the 5% subset is the standard
choice and matches the implementation plan.

### 1.3 Bot-IoT 5% subset — exact composition

| File | pkSeqID range | Rows | Benign rows |
|---|---|---|---|
| `Full5pc_1.csv` | 1 – 1,000,000 | 1,000,000 | **0** |
| `Full5pc_2.csv` | 1,000,001 – 2,000,000 | 1,000,000 | **0** |
| `Full5pc_3.csv` | 2,000,001 – 3,000,000 | 1,000,000 | **0** |
| `Full5pc_4.csv` | 3,000,001 – 3,668,522 | 668,522 | **477** |
| **Total** | | **3,668,522** | **477 (0.013%)** |

**Category distribution**

| category | count | % |
|---|---|---|
| DDoS | 1,926,624 | 52.52 |
| DoS | 1,650,260 | 44.99 |
| Reconnaissance | 91,082 | 2.48 |
| Normal | 477 | 0.013 |
| Theft | 79 | 0.002 |

**Subcategory distribution**

| subcategory | count |
|---|---|
| UDP | 1,981,230 |
| TCP | 1,593,180 |
| Service_Scan | 73,168 |
| OS_Fingerprint | 17,914 |
| HTTP | 2,474 |
| Normal | 477 |
| Keylogging | 73 |
| Data_Exfiltration | **6** |

**Protocol:** udp 1,996,437 · tcp 1,662,812 · icmp 9,052 · arp 213 · ipv6-icmp 8

**Duplicate rate on the six aligned features + label: 81.89%.**
After deduplication: **664,192 rows, 406 benign (0.061%)**.

### 1.4 Critical properties

1. **Files are sequential `pkSeqID` slices, not random partitions.** All 477 benign rows are in
   file 4. Training on files 1–3 means training with zero benign examples.
2. **Four subcategories have under 500 rows.** Data_Exfiltration has six. Multiclass work beyond
   {DDoS, DoS, Reconnaissance} is not viable on this dataset.
3. **The Ground Truth files are not a valid sample.** They are 98.9% TCP; the real subset is 54% UDP.
   Gate 1 v1 used them as a stand-in and produced materially wrong numbers. Do not use them for
   anything except spot-checking column semantics.

---

## 2. TON_IoT

| Path | Files | Rows | Notes |
|---|---|---|---|
| `TON_IOT[USNW]\Processed_datasets\Processed_Network_dataset\Network_dataset_{1..23}.csv` | 23 | **22,339,021** | ✅ Primary source. ~3.3 GB, 46 columns. |
| `TON_IOT[Kaggle]\train_test_network.csv` | 1 | 211,043 | Curated near-balanced derivative of the above. 44 columns. |
| `TON_IOT[USNW]\Processed_datasets\Processed_IoT_dataset\*.csv` | — | — | Per-device telemetry (Fridge, GPS, …). ~175 MB. Not network flows — out of scope. |
| `TON_IOT[USNW]\Processed_datasets\Processed_Linux_dataset\*.csv` | — | — | Host audit logs, ~266 MB. Out of scope. |
| `TON_IOT[USNW]\Processed_datasets\Processed_Windows_dataset\*.csv` | — | — | Perf counters, ~62 MB. Out of scope. |
| `TON_IOT[USNW]\Raw_datasets\**` | 1,186 | — | Raw Zeek/pcap. Unused. |

### 2.1 USNW full network dataset — class distribution

Full-file streaming scan, all 23 files, 22,339,021 rows.

Binary `label`: 0 (normal) = 796,380 (**3.57%**) · 1 (attack) = 21,542,641 (**96.43%**)

| type | count | % |
|---|---|---|
| scanning | 7,140,161 | 31.96 |
| ddos | 6,165,008 | 27.60 |
| dos | 3,375,328 | 15.11 |
| xss | 2,108,944 | 9.44 |
| password | 1,718,568 | 7.69 |
| normal | 796,380 | 3.57 |
| backdoor | 508,116 | 2.27 |
| injection | 452,659 | 2.03 |
| ransomware | 72,805 | 0.33 |
| mitm | 1,052 | 0.005 |

### 2.2 Kaggle curated file — class distribution

Binary `label`: 0 = 50,000 (23.69%) · 1 = 161,043 (76.31%)
`type`: normal 50,000 · backdoor/ddos/dos/injection/password/ransomware/scanning/xss 20,000 each ·
mitm 1,043

This is a deliberately balanced sample. It is a **derivative of the same USNW capture**, not an
independent dataset — identical column semantics minus `ts` and `http_referrer`, identical label
vocabulary. Fine for prototyping; do not present it as a second network.

### 2.3 Critical properties

1. **Shard 6 has 47 columns, not 46** — an extra `uid` (Zeek connection UID) inserted after `ts`.
   A naive positional `pd.concat` across all 23 files silently misaligns every field in that file
   (1,000,000 rows, 4.5% of the dataset).
2. **Shards are time-ordered captures, not random partitions.** Shards 1 and 12 together contain only
   4 of the 10 `type` values (scanning, ddos, injection, normal). Sampling "a few shards" gives a
   biased subset.
3. **Duplicate rate on the six aligned features + label: 60.8%** (USNW shards) / **57.7%** (Kaggle).
4. Protocol-conditional sparsity (`ssl_*`/`http_*` 95–96% `-`, `dns_*` ~89%, `service` 71%) is
   expected Zeek behaviour, not malformed data.

---

## 3. Sample used in the Gate 1 v2 analysis

| Side | Source | Rows before dedup | Rows after dedup | Benign after dedup |
|---|---|---|---|---|
| TON_IoT | shards 1 + 12 + Kaggle split | 2,211,043 | 846,157 → sampled to 250,000 | 19,776 |
| Bot-IoT | all four `Full5pc` files | 3,668,522 | **664,192** | **406** |

**Known limitation:** TON_IoT was sampled from 2 of 23 shards, so its attack mix is not the full
dataset's. The matched-type domain controls in `04` hold regardless, but transfer numbers would shift
somewhat if run on all 23 shards. This does not affect the Gate 1 verdict, which is set by Bot-IoT's
benign count.


---

## 4. IoT-23 (evaluated as an alternative pair — REJECTED, see `05`)

**Root:** `Datasets\IOT_23\` — raw downloads. `Datasets\IOT_23\sampled\` — systematically sampled copies.

| | |
|---|---|
| Full name | Aposemat IoT-23 |
| Authors | Sebastian Garcia, Agustin Parmisano, Maria Jose Erquiaga — Stratosphere Laboratory, CTU Prague |
| Licence | CC-BY-4.0 |
| DOI | 10.5281/zenodo.4743746 |
| Source | https://mcfp.felk.cvut.cz/publicDatasets/IoT-23-Dataset/IndividualScenarios/ |

**On disk:** 19 of 20 malware captures + 3 benign captures, `conn.log.labeled` only (no pcaps).
**37,697,429,239 bytes (35.1 GiB).** Capture `43-1` (67M+ flows) deliberately excluded.

**Sampled set:** 160,323,000 source rows → 2,426,970 rows / 335.3 MB, by keeping every *n*-th data
line per capture (n chosen for ~25 MB each; n = 1 for small captures up to n = 415 for
`malware-39-1`). Per-capture rates in `sampled\_sampling_manifest.csv`. Systematic, not random.

| | Rows | Benign | Benign % |
|---|---|---|---|
| Sampled | 2,426,970 | 284,696 | 11.72% |
| After dedup (95.0% dup) | 120,473 | 34,888 | 28.96% |

**Attack taxonomy (`detailed-label`):** PartOfAHorizontalPortScan 1,329,436 · Okiru 478,719 ·
DDoS 297,984 · (benign) 282,773 · C&C 8,303 · Attack 6,097 · C&C-HeartBeat 377 · others < 50

**Schema:** Zeek `conn.log` + 2 label columns, 23 fields. **11 features align with TON_IoT** versus 6
for Bot-IoT, and `conn_state` matches code-for-code across all 13 Zeek states — no crosswalk needed.

**Why it was rejected:** concept shift. The same `conn_state` carries opposite label meaning in the
two datasets (`SF` 93.7% attack in TON_IoT vs 38.4% in IoT-23; `REJ` 100% vs 32.2%). Transfer ROC-AUC
is 0.2417 — below chance. Full analysis in `04` §4.

**Keep or delete:** the raw 35 GB is no longer needed for Option A. The 335 MB `sampled\` folder and
the manifest should be **kept** — they are the evidence behind the concept-shift finding, which is a
reportable result.
