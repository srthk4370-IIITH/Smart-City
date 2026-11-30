# Fog park: no row loss during long offline (2026-12-01)

## Change (app/backend/supabase_sync.go)
- In-memory cap unchanged (5000 rows / 20 MB). Rows past the cap go (newest first, in order) to `supabase_overflow.jsonl`
  next to `supabase_queue.jsonl` (appendSync = write+fsync). While overflow exists, new rows are appended behind it (order kept).
- flush(): when queue < half cap, refill 2500 oldest parked rows (queue saved before overflow file shrinks: crash = dup, not loss).
- Disk cap `fog_park_max_mb` (profile, default 200): past it oldest parked rows evicted, counted in `parked_dropped`.
- Park write error -> old rule (drop oldest health, then oldest) so no panic/stall. #46 (remove by id) and #53 (seen pruning) untouched.
- Stats: `parked` = rows currently parked on disk, `parked_dropped`, new `refused` = old meaning of parked (server-refused poison rows, supabase_parked.jsonl).
- load() rescans overflow file (count + nextID), so restart recovers it.

## Tests
- New: TestSupabaseFogParkNoLossOrderRestart (20k rows offline -> 0 lost, order 1..20000, restart twice mid-drain), TestSupabaseFogParkDiskCapEvictsOldest.
- Old test updated: refused counter. `go test ./...` (WSL, backend): ok 273 s.

## Deploy
- known-good APK: known_good.apk (md5 405619fe...). New: new.apk md5 bc0d5140... pushed as .part, md5 matched, mv, `pm install -r -d`.
- State kept (no restore). Only app stopped/started; htpd_v9h and models untouched. Build log: build.log, deploy log: deploy.log.

## Verify
- /api/prod/selftest ok:true (selftest_after.json); chat answered (chat_after.json); stats now include parked/parked_dropped/refused (health_after.txt).
- supabase sent/queued: see bottom of this file.

## Rollback
```
export MSYS_NO_PATHCONV=1; A=/c/Users/hp/Desktop/qidk/Code/platform-tools/adb.exe
$A shell 'am force-stop com.iiith.smartcityedge; pkill -x edge-agent; for p in $(pidof htpd_v9h); do kill -TERM $p; done'
# wait for exit, then:
$A install -r -d "C:\Users\hp\Desktop\qidk\proofs\2026-12-01_fogpark\known_good.apk"
$A shell 'am start -n com.iiith.smartcityedge/.MainActivity'
```

## Sent/queue check
After restart: sent 2 (boards + health) -> 3 at 20:35 (next 15-min health row), queued 0, parked 0, parked_dropped 0, refused 0, last_error empty. Final: PASS, no rollback.
