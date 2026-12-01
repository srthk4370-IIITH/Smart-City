# Empty-window panic fix + demo event sheet (2026-12-02)

Bug: re-running the AI on a batched fast-path incident (3 sensors) built a prompt for a sensor with no readings.
`ComputeStats` did `make([]float64, n-1)` with n = 0 -> `PANIC in analysis: makeslice: len out of range`, and the backend
restarted (board log 2026-12-01 22:29:51 and 22:31:06 UTC). A single reading also panicked (negative slice bound).
Fix: `features.go` ComputeStats returns empty stats for 0 readings and flat stats for 1 reading.
Test: `TestComputeStatsEmptyWindow` (new); full `go test ./...` ok (gotest.txt, 300 s, WSL).

Also shipped in the APK: the hidden demo event sheet (`device/web/chaos.js`; long-press the app logo). It posts critical
readings to `/api/ingest` on the device (CO2 2000 ppm KH-03 or outdoor PM2.5/PM10 at KN), keeps them going every 60 s,
shows a "DEMO EVENT · injected" pill, and stops after 20 min. Board test 2026-12-02 03:30: the CO2 reading went critical
at the next 5-min bucket; the reasoner report (27.6 s on the NPU) said "CO2 sensor reads 1971 ppm in an empty room"
(sensor fault: occupancy empty, AC off, +1501 ppm in 5 min). Test incidents INC-0019 and INC-0022 were closed as false alarm.

Build: app/build.sh + app/android/build_apk.sh; APK md5 c75b3e4bde168711c69d99ec15d04eff (build.log).
Deploy: app + edge-agent + htpd stopped and exited, APK pushed as .part, md5 matched, `pm install -r -d`, app started.
Verify: board edge-agent == APK libedgeagent.so; `/api/prod/selftest` ok (htpd up, clock valid, store writable); `/` serves chaos.js.
Rollback: `adb install -r -d proofs/2026-12-02_emptystats/known_good.apk` (md5 10b2076329c95e438dc1dc2efc4fdad8 = 12-01 clockfix
build), after stopping the app the same way, then `am start -n com.iiith.smartcityedge/.MainActivity`.
