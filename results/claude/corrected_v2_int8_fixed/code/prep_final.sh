#!/bin/bash
# out_final = finished run, with the 40 Bot-IoT network files replaced by the rerun with the new int8 recipe
rm -rf /tmp/ed/out_final; mkdir /tmp/ed/out_final; cd /tmp/ed/out_final
for f in /tmp/ed/out/removed_*.json /tmp/ed/out/repaired_*.json; do b=$(basename $f); if [ -f /tmp/ed/out2/$b ]; then ln -s /tmp/ed/out2/$b $b; else ln -s $f $b; fi; done; ls | wc -l; ls -l | grep -c out2
