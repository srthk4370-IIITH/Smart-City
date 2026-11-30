#!/usr/bin/env bash
# r4_models.sh: per-reasoning-type run of 4 reasoner GGUFs on a stratified subset (8 per type = 64 rows) of the held-out cross-domain test (proofs/2026-11-12_topup_r4 test_inc_r4), app v3 incident prompt, think adaptive, greedy.
Q=/mnt/c/Users/hp/Desktop/qidk; P=$Q/proofs/2026-11-26_paper/metrics_gen; LC=~/llama-cuda-b11815; PORT=18396; LOCK=$Q/proofs/2026-10-29_rsn_v3/GPU_LOCK; S=$Q/Code/models_stage
R4=$Q/proofs/2026-11-12_topup_r4/tools
mkdir -p $P/r4
for m in "p2:$S/rsn_v3_4b_p2_q4_0.gguf" "fix60:$S/rsn_v3_4b_full_q4_0_prev_1795632761.gguf" "v5:$S/rsn_v3_4b_v5_q4_0.gguf" "r3c1:$S/rsn_v3_4b_r3c1_q4_0.gguf"; do
  tag=${m%%:*}; g=${m#*:}; [ -s $P/r4/$tag.done ] && continue
  OLD=$(cat $LOCK 2>/dev/null)
  for i in $(seq 720); do
    used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -dc 0-9); live=$(pgrep -f '[l]lama-server|[l]lama-(imatrix|quantize|perplexity)|[t]rain' | wc -l)
    [ "$used" -lt 800 ] && [ "$live" = 0 ] && break; sleep 60
  done
  echo "paper_run r4_$tag $(date -Is) pid=$$" > $LOCK
  LD_LIBRARY_PATH=$LC/bin nice -n 10 $LC/bin/llama-server -m "$g" -ngl 99 -cram 256 -c 12288 -np 1 -t 2 -tb 2 --host 127.0.0.1 --port $PORT --no-webui > $P/r4/server_$tag.log 2>&1 &
  sp=$!; for i in $(seq 90); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
  timeout 3600 python3 $R4/run_r4_inc.py --port $PORT --think adaptive --rows $P/r4_subset.jsonl --out $P/r4/$tag.jsonl >> $P/r4/run_$tag.log 2>&1
  kill $sp 2>/dev/null; wait $sp 2>/dev/null
  if [ -n "$OLD" ]; then echo "$OLD" > $LOCK; else rm -f $LOCK; fi
  echo done > $P/r4/$tag.done
done
