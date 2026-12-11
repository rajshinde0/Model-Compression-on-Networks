# Security addition — CONTINUATION STATE

**Read this first if the previous session ended, ran out of context, or was interrupted.**
Written 5 November 2026. This file is working scaffolding, not a project record — the binding
documents are `01_THREAT_MODEL.md` and `02_MARGIN_SPEC.md`, and the permanent log is
`07_CHANGELOG.md`.

---

## What this is and where it came from

The **October mid-sem review** instructed that a security component be added to the project "in its
entirety." `CLAUDE.md` Task G records it: a threat model running through the whole project, plus an
"evasion under compression" experiment using attacker-feasible monotonic perturbations to
attacker-controlled features. **Reuses the existing harness and models — no new data, no retraining.**

It is **not a new phase.** It is one extra evaluation axis that folds into the Phase 5 write-up.
That is why it lives in `DOCUMENTATION/Security/` rather than `DOCUMENTATION/Phase 5/` — the threat
model spans Phases 0–4 and belongs to none of them.

---

## Status — what is done and what is not

| Step | What | Status |
|---|---|---|
| 0 | Threat model | ✅ `01_THREAT_MODEL.md` |
| 1a | Margin spec, pre-registered | ✅ `02_MARGIN_SPEC.md` (amended §2.1 — hybrid budget) |
| 2 | Margin measurement + ε=0 gate | ✅ **354/354 variants, 5,192 records, 6/6 criteria PASS** |
| 1b | Evasion spec, pre-registered | ✅ `03_EVASION_SPEC.md` — predictions registered as exact numbers |
| 3 | Evasion sweep | ✅ **354/354, 19,234 records, 6/6 criteria** |
| — | **⏸ AWAITING USER REVIEW before step 4** | ⏸ **STOP HERE** |
| 4 | Fold into Phase 5 | ⬜ next |

**The evasion budget grid is FROZEN at `[0.12, 0.45, 1.6, 5.6, 20.0, 69.0]`** — derived by §6's
pre-registered rule from 372,736 pooled fp32 flows. **Do not re-derive it after seeing evasion
results**; that is the one thing that would invalidate the pre-registration.

**Step 2's results in one line:** `ccp_alpha` takes DecisionTrees from 99.6% un-evadable to 0%
(66× the conservative floor), but all three established `d_unreach_gap` cells are **positive**, so
the weakening is **not** cross-network-specific — the project's headline pattern does **not**
reproduce in the evasion domain. Full write-up in `07_CHANGELOG.md`.

**Step 3's results in one line:** `ccp_alpha` takes a DecisionTree from **0.4% to 100% evasion** on
`Bot-IoT` cross-network (~2000× its floor), but 3 of 12 established cells go the *other* way, and
**all 4 established `d_evade_gap` cells are negative** — which, given the opposite sign convention,
**agrees with the margin analysis**: 7 of 7 established gap cells across both measurements say
compression weakened the model more on its OWN network. The cross-network pattern **reverses**
adversarially.

**⚠️ Criterion 2 was amended TWICE and ended up as a diagnostic, not a test.** The two budget grids
are disjoint and flipping is non-monotonic, so each finite grid is an *incomparable lower bound*.
**Do not try to make it a bound test again** — the reasoning is in `07_CHANGELOG.md`.

**Two things that cost time and should not be rediscovered:** the environment killed the run twice
(variant 28, variant 254), so `margin_driver.py` now checkpoints after every variant and resumes
automatically — just re-run the same command. And `margin_analyse.py` needed a `d_unreach` extension
because `d_margin` is undefined precisely where the effect is largest.

---

## The ordering decision, and why it is 1 → 3 → 2 and not 1 → 2 → 3

The four options originally offered were: (1) threat model, (2) evasion experiment, (3) decision-margin
analysis, (4) Pi artifact/extraction security.

**Agreed scope: options 1, 3 and 2, in that order.** Option 4 is acknowledged in the threat model
as out of scope with a stated reason, and is not pursued.

Assistant initially recommended 1 → 2 → 3. **Anas proposed 1 → 3 → 2 and that was adopted**, for
three reasons worth preserving because they will not be obvious later:

1. **The margin analysis calibrates the evasion budget grid.** Sweeping a perturbation budget ε *is*
   measuring each flow's distance to the decision boundary — the evasion curve is the cumulative
   distribution of margins. Measuring margins first means the later budget grid is derived from data
   instead of guessed.
2. **It front-loads the defensible deliverable.** Margin analysis needs no attack model at all, so it
   is immune to the "your attack is unrealistic" criticism the evasion experiment must answer. If
   December gets tight, threat model + margins is already a complete security contribution.
3. **Precedent inside this project.** This is exactly what the Phase 1 MDE pilot did for Phase 3 —
   measure the resolution first, then design the experiment against it.

**The safeguard this ordering requires:** choosing the evasion budget grid after seeing margins is a
data-dependent choice. It is legitimate only because `02_MARGIN_SPEC.md` **pre-registers the rule**
for deriving the grid rather than the numbers, and requires the full margin distribution to be
reported. Do not quietly change that rule once the margins are known.

---

## The design decisions already made — do not re-litigate these

- **The feasible cone is 3 of the 6 features, upward only:** `duration`, `src_bytes`, `src_pkts`.
  `dst_bytes` and `dst_pkts` are the victim's responses and not directly controllable; `proto` is
  fixed by the attack itself. Derivation and citations are in `01_THREAT_MODEL.md` §4.
- **Only attack rows are perturbed.** An attacker wants their attack classified benign; perturbing
  benign flows is meaningless.
- **Primary attack is black-box with NO feedback** — a fixed heuristic scaling, no gradients, no
  model queries. A query-based random search within the cone may be reported as a secondary
  "stronger attacker" bound, clearly labelled.
- **The headline quantity mirrors `d_gap`** so Phase 3's machinery carries over unchanged:
  `d_evade = evade(compressed) − evade(fp32)` paired at the same seed, and
  `d_evade_gap = d_evade(cross) − d_evade(same)`.
- **Phase 3's conservative floor applies.** A point-estimate MDE is not exact — with n=3 the true sd
  can be 6.3× the estimate. This was a real correction made on 4 Nov; do not regress it.
- **Nothing is written into `frozen/`.** Perturbed rows are a derived in-memory evaluation set. No
  pool is rebuilt, and Rule 3b still holds — target pools are read as-is, never deduplicated.
- **A null is a pre-registered expected outcome.** With 3 upward-only features the attack surface is
  small and the literature says these attacks are hard. Reporting "no measurable evasion advantage
  from compression" is a result, not a failure.

---

## Project state this work sits on top of (as of 5 Nov 2026)

- **Phases 0–3 complete.** Data version `v2.1-2026-09-06`. Population frozen at **4 directions**:
  `Bot-IoT→IoT-23`, `Bot-IoT→TON_IoT`, `NF-BoT-IoT→NF-ToN-IoT`, `NF-ToN-IoT→NF-CIC2018`.
- **Phase 2 zoo:** 783 variants, 723 accuracy-relevant, two MLP architectures plus DecisionTree and
  LogisticRegression.
- **Phase 3:** 116 cells / 964 paired rows. **The only hypothesis-confirming cells that survive a
  conservative floor are 4 DecisionTree `ccp_alpha` cells** — 3 on `NF-BoT-IoT→NF-ToN-IoT`, 1 on
  `NF-ToN-IoT→NF-CIC2018`. **There is no surviving MLP evidence** for the compression penalty.
- **Phase 4 complete except power.** Pass 1 (MLP/TFLite) and pass 2 (sklearn) both measured, 0
  discarded. Key results: pruning buys nothing at all; int8 helps latency only on the big MLP;
  memory cannot separate variants (framework ≫ model); the runtime matters 102× more than the model;
  the per-flow ranking inverts under batching.
- **Phase 5 not started.** Deadline **first week of December 2026**.

**The tension the security axis lands in:** the family carrying the only surviving accuracy finding
(DecisionTree) is ~33× slower per flow than the MLP you would actually deploy, and the MLP shows no
conservatively-established compression penalty. That is the honest headline of Phases 3 and 4
together, and the security axis should be read against it rather than in isolation.

---

## Practical notes for the next session

- **The Pi is on DHCP and its address moves.** Reach it as **`rajshinde@edi-pi.local`** (mDNS). It
  was `192.168.0.163` on 4 Nov and `192.168.0.164` on 5 Nov. Do not hard-code an IP.
- **The Pi now has scikit-learn 1.9.0** installed (pinned to match the lockfile) alongside
  `ai-edge-litert` 2.2.0 — a recorded relaxation of `PI_SETUP.md` §4 rule 5. Pass 1 was measured
  before that change, so pass 1 numbers are unaffected.
- **The margin work does not need the Pi at all.** It is an accuracy-side measurement and runs on the
  PC against `DOCUMENTATION/Phase 0/frozen/`.
- **Reuse, do not rewrite:** `Phase 1/scripts/harness.py` **unchanged** (wrap `load_pool` in an
  `lru_cache` inside the driver only, as Phases 2–3 did), `Phase 1/scripts/mde_pilot.TFLiteAdapter`
  for `.tflite` variants, and the cell/paired-row patterns from `Phase 3/scripts/phase3_analyse.py`.
- **`TF_USE_LEGACY_KERAS=1` before importing TensorFlow**, always.
- **Use `os.listdir`, not `glob`** — dataset paths contain square brackets.
- **Windows gotchas already hit twice:** write file lists with `newline='\n'` (CRLF broke a `tar -T`
  transfer), and prefer the Write/Edit tools over bash heredocs for long content with apostrophes
  and `§` characters.
- **`frozen/` contains 17 `.parquet` files, not the 16 `CLAUDE.md` says to expect — this is correct.**
  It is **16 real pools** (8 source + 8 target) plus **`source_NF-BoT-IoT.v2.0.bak.parquet`**, the
  v2.0 backup deliberately retained so the D1 rebuild stays verifiable (`frozen/README.md`:
  deleting it "would make that verification unreproducible"). Do not treat the 17th file as
  corruption and do not delete it. Verified 5 Nov 2026.

---

## Open items elsewhere, not part of this work

- **Power measurement** (Phase 4) — blocked on an inline USB meter.
- **Backup** — the project is still a single copy on `G:\`, ~52 MB excluding datasets. Flagged in the
  risk register and worth acting on with four weeks to deadline.
- **Streamlit dashboard** — overlaps Phase 5's demo task.
- **`cleanup_phase0.ps1`** never executed (~61 GB recoverable); orphaned
  `d1_intermediate_presample.parquet`.
