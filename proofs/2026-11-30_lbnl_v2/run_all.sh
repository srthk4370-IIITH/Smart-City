#!/usr/bin/env bash
# run_all.sh: proofs/2026-11-30_lbnl_v2 master (V2_ADDENDUM.md). Detached, resumable per step. SMOKE=1 -> 3 cases, tags smokeA/smokeB, out smoke/.
# Launch (Windows): Start-Process wsl.exe -ArgumentList '-e','bash','/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl_v2/run_all.sh' -WindowStyle Hidden
# Files: <out>/run_all.log, <out>/logs/<step>.log, <out>/HEARTBEAT (60 s), <out>/<step>.done, <out>/DONE. Laptop only, never the board; ONE GPU model at a
# time (run_case.GpuLock waits for other GPU users, never kills them). Arms run one after the other. Aborts when C: < 20 GB.
set -u
H=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_lbnl_v2; NEXT=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-30_next
cd $H || exit 1
PY=~/venvs/rsn/bin/python
if [ "${SMOKE:-0}" = 1 ]; then O=$H/smoke; P=smoke; LIM="--limit 3"; else O=$H/work; P=v2; LIM=""; fi
W=$H/ext/work
mkdir -p $O/logs; export SMOKE=0
echo $$ > $O/PID; rm -f $O/DONE
LOG=$O/run_all.log
say() { echo "$(date '+%F %T') $*" >> $LOG; }
echo init > $O/CUR
( while kill -0 $$ 2>/dev/null; do s=$(cat $O/CUR); t=${s##*_}; echo "$(date '+%F %T') step=$s pid=$$ C_free=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9)G run_hb=[$(cat $W/runs/$P$t/HEARTBEAT 2>/dev/null | tr -d '\n')]" > $O/HEARTBEAT; sleep 60; done ) &
disk() { a=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9); if [ "$a" -lt 20 ]; then say "ABORT: C: ${a} GB free (< 20)"; exit 2; fi; }
step() {   # step <name> <cmd...>: skip when done; log; stop the chain on failure
  n=$1; shift
  if [ -f $O/$n.done ]; then say "skip $n (done)"; return 0; fi
  disk; echo $n > $O/CUR; say "start $n"
  "$@" > $O/logs/$n.log 2>&1; rc=$?
  if [ $rc -ne 0 ]; then say "FAIL $n rc=$rc (see logs/$n.log)"; exit 3; fi
  date '+%F %T' > $O/$n.done; say "done $n"
}
say "start pid=$$ smoke=${SMOKE:-0} prefix=$P C: free $(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9) GB"
frozen() { grep -v '^#' FROZEN.txt | md5sum -c --quiet || { echo "frozen file changed after freeze"; return 1; }; }
step s0_frozen frozen
for ARM in A B; do
  TAG=$P$ARM; RX=$W/runs/$TAG
  step s2_gpu_$ARM   env LBNL_ARM=$ARM $PY -u v2wrap.py run_v2.py --tag $TAG --phase all $LIM
  step s3_prep_$ARM  env LBNL_ARM=$ARM NX_OUT=$RX S0_PAPER=$W S0_TAG=$TAG SMOKE=0 $PY -u v2wrap.py $NEXT/s0_prep.py
  step s4_go_$ARM    bash $NEXT/s2_go.sh $RX/gorules_in.jsonl $RX/gorules_out.jsonl
  step s5_score_$ARM env LBNL_ARM=$ARM NX_OUT=$RX SMOKE=0 $PY -u score_v2.py $TAG
done
if [ "$P" = v2 ]; then step s_final $PY -u results_v2.py v2A v2B; fi
echo done > $O/CUR; date '+%F %T' > $O/DONE; say "ALL DONE"
