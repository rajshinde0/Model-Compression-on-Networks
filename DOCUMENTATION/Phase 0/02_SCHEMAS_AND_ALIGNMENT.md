# 02 — Schemas and Feature Alignment

**Last updated:** 16 Aug 2026

---

## 1. There are five different schemas in play

| Family | Columns | Delimiter | Present locally? |
|---|---|---|---|
| TON_IoT USNW `Network_dataset_*.csv` | **46** (47 in shard 6) | comma | ✅ |
| TON_IoT Kaggle `train_test_network.csv` | **44** | comma | ✅ |
| Bot-IoT 5% `Full5pc_*.csv` | **46** | comma | ✅ **← the working file** |
| Bot-IoT Ground Truth `*.csv` | **37** | semicolon, quoted | ✅ (not used) |
| Bot-IoT `Feature_Names.csv` (Entire Dataset family) | **35** | comma | ✅ header only, **data missing** |

⚠️ The original `dataset_analysis.md` documented Bot-IoT as 35 columns from `Feature_Names.csv`.
**That is not the schema of the files we are using.** Write alignment code against the 46-column
`Full5pc` header below.

---

## 2. TON_IoT — USNW full (46 columns)

```
ts, src_ip, src_port, dst_ip, dst_port, proto, service, duration, src_bytes, dst_bytes,
conn_state, missed_bytes, src_pkts, src_ip_bytes, dst_pkts, dst_ip_bytes,
dns_query, dns_qclass, dns_qtype, dns_rcode, dns_AA, dns_RD, dns_RA, dns_rejected,
ssl_version, ssl_cipher, ssl_resumed, ssl_established, ssl_subject, ssl_issuer,
http_trans_depth, http_method, http_uri, http_referrer, http_version,
http_request_body_len, http_response_body_len, http_status_code, http_user_agent,
http_orig_mime_types, http_resp_mime_types, weird_name, weird_addl, weird_notice,
label, type
```

Kaggle file = the same minus `ts` and `http_referrer` (44 columns).
Shard 6 = the same plus `uid` after `ts` (47 columns).

**Labels:** `label` (0 = normal, 1 = attack) · `type` (10 classes including `normal`)

---

## 3. Bot-IoT — 5% subset (46 columns)

```
pkSeqID, stime, flgs, flgs_number, proto, proto_number, saddr, sport, daddr, dport,
pkts, bytes, state, state_number, ltime, seq, dur, mean, stddev, sum, min, max,
spkts, dpkts, sbytes, dbytes, rate, srate, drate,
TnBPSrcIP, TnBPDstIP, TnP_PSrcIP, TnP_PDstIP, TnP_PerProto, TnP_Per_Dport,
AR_P_Proto_P_SrcIP, AR_P_Proto_P_DstIP, N_IN_Conn_P_DstIP, N_IN_Conn_P_SrcIP,
AR_P_Proto_P_Sport, AR_P_Proto_P_Dport,
Pkts_P_State_P_Protocol_P_DestIP, Pkts_P_State_P_Protocol_P_SrcIP,
attack, category, subcategory
```

**Labels:** `attack` (0 = normal, 1 = attack — **same polarity as TON_IoT's `label`**) ·
`category` (5 classes) · `subcategory` (8 classes)

Note: no `smac`/`dmac`/`soui`/`doui`/`sco`/`dco`, no `srcid`/`dir`/`record`. Those appear only in the
Ground Truth files and were 100% empty or constant there anyway.

Sample row:
```
3000001,1528099338.28798,e,1,udp,3,192.168.100.147,6226,192.168.100.3,80,15,900,INT,4,
1528099351.94587,109223,13.657889,3.91046,1.367803,11.73138,1.976111,4.884452,15,0,900,0,
1.025049,1.025049,0,90000,90000,1500,1500,1500,1500,1.09825,1.09825,100,100,1.09827,1.09825,
1500,1500,1,DDoS,UDP
```

---

## 4. The aligned feature space

**Six features. This is the whole overlap.**

| Concept | TON_IoT | Bot-IoT | Type | Match quality |
|---|---|---|---|---|
| Transport protocol | `proto` | `proto` | categorical | Good. Both have tcp/udp/icmp; Bot-IoT adds arp/igmp/rarp/ipv6-icmp |
| Flow duration | `duration` | `dur` | float, seconds | Good. Same unit, no rescaling needed |
| Source → dest bytes | `src_bytes` | `sbytes` | int | Good. Raw payload bytes, headers excluded, both sides |
| Dest → source bytes | `dst_bytes` | `dbytes` | int | Good |
| Source packet count | `src_pkts` | `spkts` | int | Good |
| Dest packet count | `dst_pkts` | `dpkts` | int | Good |
| **Binary label** | `label` | `attack` | 0/1 | **Identical polarity. Directly usable.** |

⚠️ Do **not** pair TON_IoT's `src_ip_bytes`/`dst_ip_bytes` with Bot-IoT's `sbytes`/`dbytes` — the
TON_IoT `*_ip_bytes` variants include IP headers and have no Bot-IoT counterpart.

### 4.1 Attack taxonomy overlap

| TON_IoT `type` | Bot-IoT `category` | Usable? |
|---|---|---|
| `ddos` | `DDoS` | ✅ |
| `dos` | `DoS` | ✅ |
| `scanning` | `Reconnaissance` | ✅ |
| `normal` | `Normal` | ✅ |
| `backdoor`, `injection`, `password`, `ransomware`, `xss`, `mitm` | — | ❌ no counterpart |
| — | `Theft` (Keylogging, Data_Exfiltration) | ❌ no counterpart |

Multiclass cross-network evaluation is limited to **{Normal, DoS, DDoS, Scanning}**. Anything wider
requires inventing category equivalences that do not exist. Bot-IoT's `Theft` has 79 rows total in
the 5% subset, so it is not usable regardless.

---

## 5. Exclusion lists — binding

### 5.1 TON_IoT — exclude

`ts` (timestamp) · `src_ip` · `dst_ip` · `src_port` · `dst_port` · `uid` (shard 6 only)

### 5.2 Bot-IoT — exclude

**Identifiers:** `pkSeqID` · `stime` · `ltime` · `saddr` · `daddr` · `sport` · `dport` · `seq`

**Redundant encodings:** `flgs_number` · `proto_number` · `state_number` — these are just numeric
re-codings of `flgs`/`proto`/`state`, which are already present.

**⚠️ Label leakage — exclude all 14:**

```
TnBPSrcIP        TnBPDstIP        TnP_PSrcIP       TnP_PDstIP
TnP_PerProto     TnP_Per_Dport    AR_P_Proto_P_SrcIP   AR_P_Proto_P_DstIP
N_IN_Conn_P_DstIP    N_IN_Conn_P_SrcIP    AR_P_Proto_P_Sport   AR_P_Proto_P_Dport
Pkts_P_State_P_Protocol_P_DestIP     Pkts_P_State_P_Protocol_P_SrcIP
```

These are **per-IP aggregates computed over the entire capture** — total bytes per source IP,
inbound connection count per source IP, average packet rate per protocol per source IP, and so on.
Bot-IoT's attacking bots use fixed addresses, so these columns functionally encode *"is this IP an
attacker."* They reintroduce the exact information that excluding `saddr`/`daddr` was meant to remove.

(Likely) This is why published Bot-IoT results routinely report 99.99% accuracy — the model reads
the answer off an aggregate feature rather than learning attack behaviour. Any result computed with
these columns included is not comparable to ours and should not be cited as a baseline without a
caveat.

### 5.3 Deliberately dropped, not excluded as identifiers

`conn_state` (TON_IoT, Zeek) ↔ `state` (Bot-IoT, Argus). The names match; the vocabularies do not.

- Zeek: `OTH, REJ, S0, S1, S2, S3, SF, RSTO, RSTR, RSTOS0, RSTRH, SH, SHR`
- Argus: `FIN, RST, CON, INT, REQ, NRS, URP`

Zeek's code summarises a whole connection lifecycle; Argus's is the flow state at record export.
They answer different questions, and a hand-built many-to-many crosswalk adds noise that cannot be
defended. **Drop the field on both sides.**
