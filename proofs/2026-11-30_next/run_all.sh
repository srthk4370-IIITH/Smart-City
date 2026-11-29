#!/usr/bin/env bash
# run_all.sh: proofs/2026-11-30_next master (detached, resumable per step). SMOKE=1 -> 3 cases, everything under smoke/.
# Launch (Windows): Start-Process wsl.exe -ArgumentList '-e','bash','/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_next/run_all.sh' -WindowStyle Hidden
# Files: <out>/run_all.log, <out>/logs/<step>.log, <out>/HEARTBEAT (60 s), <out>/<step>.done, <out>/DONE. Laptop only; ONE GPU model at a time
# (SDH step reuses rerun.py machinery: GpuLock waits for other GPU users, never kills them). Aborts when C: < 20 GB.
set -u
H=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_next
cd $H || exit 1
PY=~/venvs/rsn/bin/python
if [ "${SMOKE:-0}" = 1 ]; then O=$H/smoke; TAGX=smoke; LIM="--limit 3"; else O=$H/work; TAGX=sdh; LIM=""; fi
mkdir -p $O/logs; export SMOKE=${SMOKE:-0}
echo $$ > $O/PID; rm -f $O/DONE
LOG=$O/run_all.log
say() { echo "$(date '+%F %T') $*" >> $LOG; }
echo init > $O/CUR
( while kill -0 $$ 2>/dev/null; do echo "$(date '+%F %T') step=$(cat $O/CUR) pid=$$ C_free=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9)G sdh_hb=[$(cat $H/ext/sdh/work/runs/$TAGX/HEARTBEAT 2>/dev/null | tr -d '\n')]" > $O/HEARTBEAT; sleep 60; done ) &
disk() { a=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9); if [ "$a" -lt 20 ]; then say "ABORT: C: ${a} GB free (< 20)"; exit 2; fi; }
step() {   # step <name> <cmd...>: skip when done; log; stop the chain on failure
  n=$1; shift
  if [ -f $O/$n.done ]; then say "skip $n (done)"; return 0; fi
  disk; echo $n > $O/CUR; say "start $n"
  "$@" > $O/logs/$n.log 2>&1; rc=$?
  if [ $rc -ne 0 ]; then say "FAIL $n rc=$rc (see logs/$n.log)"; exit 3; fi
  date '+%F %T' > $O/$n.done; say "done $n"
}
say "start pid=$$ smoke=$SMOKE C: free $(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9) GB"
step s0_prep    $PY -u s0_prep.py
step s2_go      bash s2_go.sh $O/gorules_in.jsonl $O/gorules_out.jsonl
step s1_cheap   $PY -u s1_cheap.py
step s2_trig    $PY -u s2_triggers.py
step s3_skip    $PY -u s3_skip.py
step s4_cluster $PY -u s4_cluster.py
step s5_build   $PY -u s5_building.py
W=$H/ext/sdh/work; RX=$W/runs/$TAGX
sdh_adapt() { [ -s $W/sets/B.jsonl ] || $PY -I ext_adapt.py $H/ext/sdh/raw/KETI $W 200; }
step s6a_adapt  sdh_adapt
step s6b_gpu    $PY -u ext_run.py --tag $TAGX --phase all $LIM
step s6c_prep   env NX_OUT=$RX S0_PAPER=$W S0_TAG=$TAGX SMOKE=0 $PY -u s0_prep.py
step s6d_go     bash s2_go.sh $RX/gorules_in.jsonl $RX/gorules_out.jsonl
step s6e_anal   env NX_OUT=$RX SMOKE=0 $PY -u ext_analyze.py $TAGX
step s7_results $PY -u s7_results.py
echo done > $O/CUR; date '+%F %T' > $O/DONE; say "ALL DONE"
