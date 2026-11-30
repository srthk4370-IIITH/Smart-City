#!/usr/bin/env bash
Q=/mnt/c/Users/hp/Desktop/qidk; P=$Q/proofs/2026-11-26_paper/metrics_gen; LOCK=$Q/proofs/2026-10-29_rsn_v3/GPU_LOCK; LC=~/llama-cuda-b11815
until grep -q "JUDGE DONE" $P/chain.log 2>/dev/null; do sleep 60; done
OLD=$(cat $LOCK 2>/dev/null)
for i in $(seq 720); do
  used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -dc 0-9); live=$(pgrep -f '[l]lama-server|[l]lama-(imatrix|quantize|perplexity)|[t]rain' | wc -l)
  [ "$used" -lt 800 ] && [ "$live" = 0 ] && break; sleep 60
done
echo "v2_agent_run_gpu paper_run agent_text $(date -Is) pid=$$" > $LOCK
AGT_MODEL=~/smartcity_runs/agt_topup_k2b/post/s0450/agt3_s0450_q4_0.gguf AGT_NP=4 LD_LIBRARY_PATH=$LC/bin nice python3 $Q/proofs/2026-11-13_v3_data/rsn/v2_agent_run_gpu.py $P/agent_text_in.jsonl $P/agent_text_out.jsonl >> $P/agent_text.log 2>&1
if [ -n "$OLD" ]; then echo "$OLD" > $LOCK; else rm -f $LOCK; fi
echo "$(date -Is) AGENT TEXT DONE" >> $P/chain.log
