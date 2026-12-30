#!/bin/bash
export OMP_NUM_THREADS=1; P=/tmp/lt/t/bin/python; W="/tmp/r2/fx/$1/DOCUMENTATION"
if [ $1 != orig ]; then
 (cd "$W/Phase 3/scripts"; $P phase3_analyse.py >/tmp/r2/log/fx_$1_p3.log 2>&1; echo "p3 $?") &
 (cd "$W/Security/scripts"; $P evasion_analyse.py >/tmp/r2/log/fx_$1_ev.log 2>&1; echo "ev $?") &
 (cd "$W/Security/scripts"; $P margin_analyse.py >/tmp/r2/log/fx_$1_mg.log 2>&1; echo "mg $?") &
 wait
fi
cd "$W/Phase 5/scripts"; $P tradeoff.py >/tmp/r2/log/fx_$1_to.log 2>&1; echo "$1 tradeoff $?"
