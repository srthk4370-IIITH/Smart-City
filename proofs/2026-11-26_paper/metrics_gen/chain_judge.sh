#!/usr/bin/env bash
P=/mnt/c/Users/hp/Desktop/qidk/proofs/2026-11-26_paper; cd $P
until grep -q "ALL DONE" $P/metrics_gen/chain.log 2>/dev/null; do sleep 60; done
nice ~/venvs/rsn/bin/python judge.py >> $P/runs/judge.log 2>&1
echo "$(date -Is) JUDGE DONE" >> $P/metrics_gen/chain.log
