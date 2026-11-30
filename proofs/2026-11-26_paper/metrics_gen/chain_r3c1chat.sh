#!/usr/bin/env bash
Q=/mnt/c/Users/hp/Desktop/qidk; P=$Q/proofs/2026-11-26_paper/metrics_gen; LOCK=$Q/proofs/2026-10-29_rsn_v3/GPU_LOCK; LC=~/llama-cuda-b11815; PORT=18394
until grep -q "AGENT TEXT DONE" $P/chain.log 2>/dev/null; do sleep 60; done
OLD=$(cat $LOCK 2>/dev/null)
for i in $(seq 720); do used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -dc 0-9); live=$(pgrep -f '[l]lama-server|[l]lama-(imatrix|quantize|perplexity)|[t]rain' | wc -l); [ "$used" -lt 800 ] && [ "$live" = 0 ] && break; sleep 60; done
echo "paper_run r3c1_chat $(date -Is) pid=$$" > $LOCK
LD_LIBRARY_PATH=$LC/bin nice -n 10 $LC/bin/llama-server -m $Q/Code/models_stage/rsn_v3_4b_r3c1_q4_0.gguf -ngl 99 -cram 256 -c 12288 -np 1 --jinja -t 2 -tb 2 --host 127.0.0.1 --port $PORT --no-webui > $P/res/server_r3c1_chat.log 2>&1 &
sp=$!; for i in $(seq 90); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
timeout 2400 ~/venvs/rsn/bin/python $Q/proofs/2026-11-20_rsn_big/build/gate_run_chat.py --port $PORT --tag r3c1 --resdir $P/res --file $Q/proofs/2026-11-21_rsn_full/gate_full/gate_set.jsonl --tools $Q/proofs/2026-11-21_rsn_full/data/tools_v5.json >> $P/res/run_r3c1_chat.log 2>&1
kill $sp; wait $sp 2>/dev/null
if [ -n "$OLD" ]; then echo "$OLD" > $LOCK; else rm -f $LOCK; fi
echo "$(date -Is) R3C1 CHAT DONE" >> $P/chain.log
