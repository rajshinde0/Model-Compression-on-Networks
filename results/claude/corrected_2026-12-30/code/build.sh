#!/bin/bash
# Builds the separate work copies: corrected code + corrected data. The project folder itself is only read.
set -e; cd /tmp/ed; C=/tmp/r2/clean/DOCUMENTATION
for w in removed:drop repaired:mag original:clean; do n=${w%%:*}; s=${w##*:}; rm -rf $n; D=$n/DOCUMENTATION
mkdir -p "$D/Phase 0/frozen" "$D/Phase 1/models" "$D/Phase 2/models"; cp "$C/Phase 0/frozen/MANIFEST.json" "$D/Phase 0/frozen/"
for f in source_Bot-IoT target_IoT-23 target_TON_IoT; do cp "$C/Phase 0/frozen/$f.parquet" "$D/Phase 0/frozen/"; done
for f in source_NF-BoT-IoT source_NF-ToN-IoT target_NF-ToN-IoT target_NF-CIC2018; do cp "/tmp/r2/$s/DOCUMENTATION/Phase 0/frozen/$f.parquet" "$D/Phase 0/frozen/"; done
for p in 1 2 3 4 5; do mkdir -p "$D/Phase $p"; cp -r "$C/Phase $p/scripts" "$D/Phase $p/scripts"; done
cp -r "$C/Security" "$D/Security"; /tmp/lt/t/bin/python patch.py $n; done
