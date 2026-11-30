#!/bin/bash
# finish.sh: wait for work/DONE, then score both arms (outside the run) + results. Detached.
cd /mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl_v3; PY=~/venvs/rsn/bin/python; R=$PWD/ext/work/runs
until [ -e work/DONE ]; do sleep 120; done
for a in A B; do LBNL_ARM=$a NX_OUT=$R/v3$a SMOKE=0 $PY -u score_v3.py v3$a > work/logs/score_$a.log 2>&1 || { echo FAIL score $a > work/FINISH; exit 1; }; done
$PY -u results_v3.py v3A v3B > work/logs/results.log 2>&1 && echo OK > work/FINISH || echo FAIL results > work/FINISH
