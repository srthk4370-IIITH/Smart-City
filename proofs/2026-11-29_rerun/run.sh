#!/usr/bin/env bash
# run.sh [tag] [extra rerun.py args]: detached escalation-paper rerun (2026-11-29). WSL, ~/venvs/rsn python, laptop GPU, ONE model at a time
# (rerun.py -> paper run_case.py GpuLock: waits while any llama-server / quantize / train runs or the GPU holds >= 800 MB; never kills others).
# Resumable: rerun.py skips finished ids per phase. Logs: runs/<tag>/run.log, progress.log, HEARTBEAT; DONE at the end.
# Launch (Windows): Start-Process wsl.exe -ArgumentList '-e','bash','/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-29_rerun/run.sh','main' -WindowStyle Hidden
set -u
cd /mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-29_rerun || exit 1
TAG=${1:-main}; shift || true
mkdir -p runs/$TAG
echo $$ > runs/$TAG/PID
LOG=runs/$TAG/run.log
avail=$(df -BG --output=avail /mnt/c | tail -1 | tr -dc 0-9)
if [ "$avail" -lt 20 ]; then echo "$(date '+%F %T') ABORT: C: has ${avail} GB free (< 20)" >> $LOG; exit 2; fi
echo "$(date '+%F %T') start tag=$TAG pid=$$ C: free ${avail} GB args: $*" >> $LOG
PY=~/venvs/rsn/bin/python
$PY -u rerun.py --tag $TAG --phase all "$@" >> $LOG 2>&1; rc=$?
echo "$(date '+%F %T') rerun.py rc=$rc" >> $LOG
if [ $rc -eq 0 ]; then
  $PY -u analyze_rerun.py $TAG >> $LOG 2>&1; echo "$(date '+%F %T') analyze rc=$?" >> $LOG
fi
echo "$(date '+%F %T') end" >> $LOG
