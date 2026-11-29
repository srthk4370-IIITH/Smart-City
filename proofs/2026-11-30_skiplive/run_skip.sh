#!/bin/bash
# 2026-11-29 guard check on the board: state backed up, feeder_g 45 min, incidents saved, state kept as state_guards1129, original restored.
set -u
export MSYS_NO_PATHCONV=1
A=/c/Users/hp/Desktop/qidk/Code/platform-tools/adb.exe
W=/data/local/tmp/smart_city_edge
HERE=/c/Users/hp/Desktop/qidk/proofs/2026-11-30_skiplive
sh_(){ $A shell "$@" | tr -d '\r'; }
stop_(){ sh_ 'am force-stop com.iiith.smartcityedge; pkill -x edge-agent; for p in $(pidof htpd_v9h); do kill -TERM $p; done; i=0; while [ $i -lt 120 ] && ps -A -o NAME= | grep -qE "^(htpd|edge-agent)"; do sleep 1; i=$((i+1)); done; sleep 3; ps -A -o NAME= | grep -E "^(htpd|edge-agent)" || echo STOPPED'; }
start_(){ sh_ 'am start -n com.iiith.smartcityedge/.MainActivity >/dev/null 2>&1'; for i in $(seq 1 40); do sleep 5; curl -s -m 3 127.0.0.1:8000/api/status >/dev/null && break; done; }
echo "$(date +%T) stop: $(stop_)"
sh_ "cd $W && tar czf /data/local/tmp/skiplive_state_backup.tgz state && ls -la /data/local/tmp/skiplive_state_backup.tgz"
$A forward tcp:8000 tcp:8000 >/dev/null
start_; echo "$(date +%T) started"
cd "$HERE" && py -u feeder_skip.py 118 > work/feeder.out 2>&1
sleep 60
mkdir -p work/api; curl -s 127.0.0.1:8000/api/incidents > work/api/end_incidents.json
for id in $(py -3 -c "import json;print(' '.join(x['id'] for x in json.load(open('work/api/end_incidents.json'))))"); do curl -s 127.0.0.1:8000/api/incidents/$id > work/api/inc_$id.json; done
echo "$(date +%T) stop: $(stop_)"
sh_ "cd $W && mv state state_skiplive && tar xzf /data/local/tmp/skiplive_state_backup.tgz && ls state | wc -l"
start_; echo "$(date +%T) restored + started: $(sh_ 'pidof htpd_v9h edge-agent')"
echo DONE > work/DONE
