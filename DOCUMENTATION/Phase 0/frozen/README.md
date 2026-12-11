# frozen/ — what's authoritative here and what isn't

**Current data version (read from `MANIFEST.json`, not from memory): `v2.1-2026-09-06`.**

## Authoritative contents — 16 parquet files + MANIFEST.json

Confirmed by listing this directory directly, not assumed:

**8 source pools:**
`source_Bot-IoT.parquet`, `source_IoT-23.parquet`, `source_NF-BoT-IoT.parquet`,
`source_NF-CIC2018.parquet`, `source_NF-ToN-IoT.parquet`, `source_NF-UNSW.parquet`,
`source_TON_IoT.parquet`, `source_UNSW-NB15.parquet`

**8 target pools:**
`target_Bot-IoT.parquet`, `target_IoT-23.parquet`, `target_NF-BoT-IoT.parquet`,
`target_NF-CIC2018.parquet`, `target_NF-ToN-IoT.parquet`, `target_NF-UNSW.parquet`,
`target_TON_IoT.parquet`, `target_UNSW-NB15.parquet`

Plus `MANIFEST.json` — the manifest for the 16 files above, with content hashes, seeds, and
per-dataset provenance. This is the single source of truth for the current data version; read it
directly rather than citing a version number from any other document.

## NOT authoritative — do not load these

- `MANIFEST.v2.0.bak.json`
- `source_NF-BoT-IoT.v2.0.bak.parquet`

**Nothing current should load either file.** They are not part of the 16-file deliverable above and
are not read by any script in the current pipeline (`harness.py`, `baseline_check.py`, `gate2.py`,
`build_summary_table.py`) — those all load the 16 files listed above by explicit filename.

## The `.bak` convention

Introduced 6 September 2026, during Task B / D1 (the NF-BoT-IoT re-sample). Before D1 overwrote
`source_NF-BoT-IoT.parquet` and `MANIFEST.json` in place to produce v2.1, `d1_resample_nf_botiot.py`
copied the v2.0 originals aside under a `.v2.0.bak` suffix so the prior version wouldn't simply be
lost to the overwrite. It is a one-off provenance copy, not a naming convention this project reuses
elsewhere — no other file in this project carries a `.bak` suffix.

## Why they're retained — evidence, not clutter

`source_NF-BoT-IoT.v2.0.bak.parquet` and `MANIFEST.v2.0.bak.json` are the exact v2.0 reference that
D1's acceptance criteria 2 and 3 (`Phase 1/03_D1_SPEC.md` §5) were verified against: criterion 2
checks `target_NF-BoT-IoT.parquet` is byte-identical to v2.0, criterion 3 checks the other 7 source
pools are byte-identical to v2.0. Deleting the v2.0 copies would make that verification
unreproducible after the fact. Keep them; don't load them.

## ⚠️ Warning for anyone touching these files

`Phase 1/scripts/d1_resample_nf_botiot.py` references both of these exact filenames by path in
executable existence-checks, not just in a comment:

- Lines 63–64 define `BACKUP_SOURCE = FROZEN / 'source_NF-BoT-IoT.v2.0.bak.parquet'` and
  `BACKUP_MANIFEST = FROZEN / 'MANIFEST.v2.0.bak.json'`.
- Lines 135 and 140 check `BACKUP_SOURCE.exists()` / `BACKUP_MANIFEST.exists()` to decide whether to
  create a backup before overwriting `frozen/`.

**Moving or renaming either file without updating those line numbers first would cause a future
re-run of that script to find nothing at the expected path and silently create a *new* "backup" by
copying whatever is *currently* in `frozen/` — at the time of writing, v2.1 data — under a filename
that looks like a v2.0 backup. No error would be raised.** If you need to relocate these files,
update `d1_resample_nf_botiot.py`'s `BACKUP_SOURCE`/`BACKUP_MANIFEST` constants in the same change,
not after.
