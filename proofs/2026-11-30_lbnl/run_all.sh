#!/usr/bin/env bash
# run_all.sh: proofs/2026-11-30_lbnl master (ADDENDUM steps 1-3 + 5, LBNL RTU zero-shot). Detached, resumable per step. SMOKE=1 -> 3 cases, tag smoke, out smoke/.
# Launch (Windows): Start-Process wsl.exe -ArgumentList '-e','bash','/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl/run_all.sh' -WindowStyle Hidden
# Files: <out>/run_all.log, <out>/logs/<step>.log, <out>/HEARTBEAT (60 s), <out>/<step>.done, <out>/DONE. Laptop only, never the board; ONE GPU model at a
# time (lbnl_run.py = 2026-11-30_next/ext_run.py with paths swapped: run_case.GpuLock waits for other GPU users, never kills them). Aborts when C: < 20 GB.
set -u
H=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl; NEXT=${H%_lbnl}_next
cd $H || exit 1
PY=~/venvs/rsn/bin/python
if [ "${SMOKE:-0}" = 1 ]; then O=$H/smoke; TAG=smoke; LIM="--limit 3"; else O=$H/work; TAG=lbnl; LIM=""; fi
W=$H/ext/work; RX=$W/runs/$TAG
mkdir -p $O/logs; export SMOKE=0
echo $$ > $O/PID; rm -f $O/DONE
LOG=$O/run_all.log
say() { echo "$(date '+%F %T') $*" >> $LOG; }
echo init > $O/CUR
( while kill -0 $$ 2>/dev/null; do echo "$(date '+%F %T') step=$(cat $O/CUR) pid=$$ C_free=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9)G run_hb=[$(cat $RX/HEARTBEAT 2>/dev/null | tr -d '\n')]" > $O/HEARTBEAT; sleep 60; done ) &
disk() { a=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9); if [ "$a" -lt 20 ]; then say "ABORT: C: ${a} GB free (< 20)"; exit 2; fi; }
step() {   # step <name> <cmd...>: skip when done; log; stop the chain on failure
  n=$1; shift
  if [ -f $O/$n.done ]; then say "skip $n (done)"; return 0; fi
  disk; echo $n > $O/CUR; say "start $n"
  "$@" > $O/logs/$n.log 2>&1; rc=$?
  if [ $rc -ne 0 ]; then say "FAIL $n rc=$rc (see logs/$n.log)"; exit 3; fi
  date '+%F %T' > $O/$n.done; say "done $n"
}
say "start pid=$$ smoke=${SMOKE:-0} tag=$TAG C: free $(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9) GB"
frozen() { m=$(md5sum label_map.json | cut -d' ' -f1); grep -q "$m" FROZEN.txt || { echo "label_map.json changed after freeze"; return 1; }; }
adapt() { [ -s $W/sets/B.jsonl ] || $PY -I lbnl_adapt.py $H/ext/csv $H/label_map.json $W; }
step s0_frozen  frozen
step s1_adapt   adapt
step s2_gpu     $PY -u lbnl_run.py --tag $TAG --phase all $LIM
step s3_prep    env NX_OUT=$RX S0_PAPER=$W S0_TAG=$TAG SMOKE=0 $PY -u $NEXT/s0_prep.py
step s4_go      bash $NEXT/s2_go.sh $RX/gorules_in.jsonl $RX/gorules_out.jsonl
step s5_score   env NX_OUT=$RX SMOKE=0 $PY -u lbnl_score.py $TAG
step s_final    $PY -u lbnl_results.py $TAG
echo done > $O/CUR; date '+%F %T' > $O/DONE; say "ALL DONE"
