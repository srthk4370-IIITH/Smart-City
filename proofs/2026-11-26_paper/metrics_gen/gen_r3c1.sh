#!/usr/bin/env bash
# gen_r3c1.sh: run the frozen gate set (gate_full/gate_set.jsonl) on rsn_v3_4b_r3c1_q4_0.gguf exactly like gate_full.sh (think adaptive, greedy, tools_v5). GPU only when idle; lock restored.
Q=/mnt/c/Users/hp/Desktop/qidk; OUT=$Q/proofs/2026-11-26_paper/metrics_gen; GF=$Q/proofs/2026-11-21_rsn_full/gate_full; LC=~/llama-cuda-b11815; PORT=18398
LOCK=$Q/proofs/2026-10-29_rsn_v3/GPU_LOCK; TOOLS=$Q/proofs/2026-11-21_rsn_full/data/tools_v5.json; FT=$Q/proofs/2026-11-13_v3_train/rsn_ft; BIG=$Q/proofs/2026-11-20_rsn_big
M=${1:-$Q/Code/models_stage/rsn_v3_4b_r3c1_q4_0.gguf}; TAG=${2:-r3c1}
mkdir -p $OUT/res
OLD=$(cat $LOCK 2>/dev/null)
for i in $(seq 720); do
  used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -dc 0-9)
  live=$(pgrep -f '[l]lama-server|[l]lama-(imatrix|quantize|perplexity)|[t]rain' | wc -l)
  [ "$used" -lt 800 ] && [ "$live" = 0 ] && break; sleep 60
done
echo "paper_run metrics_gen_$TAG $(date -Is) pid=$$" > $LOCK
LD_LIBRARY_PATH=$LC/bin nice -n 10 $LC/bin/llama-server -m "$M" -ngl 99 -cram 256 -c 12288 -np 1 --jinja -t 2 -tb 2 --host 127.0.0.1 --port $PORT --no-webui > $OUT/res/server_$TAG.log 2>&1 &
sp=$!; for i in $(seq 90); do curl -sf http://127.0.0.1:$PORT/health >/dev/null && break; sleep 5; done
timeout 2700 python3 $FT/post/run_ft.py --think 1 --tag $TAG --port $PORT --resdir $OUT/res v4 --name inc --file $GF/gate_inc.jsonl --tools $TOOLS >> $OUT/res/run_$TAG.log 2>&1
timeout 2400 ~/venvs/rsn/bin/python $BIG/build/gate_run_chat.py --port $PORT --tag $TAG --resdir $OUT/res --file $GF/gate_set.jsonl --tools $TOOLS >> $OUT/res/run_$TAG.log 2>&1
kill $sp 2>/dev/null; wait $sp 2>/dev/null
if [ -n "$OLD" ]; then echo "$OLD" > $LOCK; else rm -f $LOCK; fi
echo done > $OUT/res/DONE_$TAG
