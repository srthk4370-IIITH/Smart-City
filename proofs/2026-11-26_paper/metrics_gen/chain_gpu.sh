#!/usr/bin/env bash
# chain_gpu.sh: sequential GPU jobs for items 3, 4, 7 (one at a time, each waits for an idle GPU, lock restored). Detached; logs in metrics_gen/chain.log
P=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-26_paper; PY=~/venvs/rsn/bin/python; cd $P
until [ -f $P/metrics_gen/res/DONE_r3c1 ]; do sleep 60; done
echo "$(date -Is) mode2_asbuilt" >> $P/metrics_gen/chain.log
nice $PY mode2_asbuilt.py >> $P/runs/mode2_asbuilt.log 2>&1
echo "$(date -Is) ablate nt" >> $P/metrics_gen/chain.log
nice $PY ablate_run.py --tag full --phase nt >> $P/runs/ablate_nt.log 2>&1
echo "$(date -Is) ablate nc" >> $P/metrics_gen/chain.log
nice $PY ablate_run.py --tag full --phase nc >> $P/runs/ablate_nc.log 2>&1
echo "$(date -Is) r4 models" >> $P/metrics_gen/chain.log
bash $P/metrics_gen/r4_models.sh >> $P/metrics_gen/chain.log 2>&1
echo "$(date -Is) ALL DONE" >> $P/metrics_gen/chain.log
