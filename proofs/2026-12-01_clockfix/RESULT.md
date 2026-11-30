# Clock fix (2026-12-01)

Bug: device clock fixed while the app runs (auto_time on) -> old RTC offset (+3.2 y) kept, app time 2030, true Date rejected as "absurd", clock never moves back.
Fix: clocknet.go applyTrueTime: if device clock sane (>= 2025), app time > 24 h off, and truth within 24 h of the device clock -> drop stale offset, reset monotonic hold, persist.
Test: TestNetClockDeviceFixedWhileRunning (2023 RTC -> offset learned -> device fixed -> app time == true time). Full `go test ./...` ok (287 s, WSL, ~/go-sdk).
Build: app/build.sh + app/android/build_apk.sh; APK md5 10b2076329c95e438dc1dc2efc4fdad8 (build.log). Binary contains "dropped stale offset".
Deploy: pushed .part, md5 matched, pm install -r -d, app restarted. Verify (verify.txt): selftest ok, corrected == device (offset 0), chat ok, Supabase queued 0 / no error.
Rollback: adb install -r -d proofs/2026-12-01_clockfix/known_good.apk (= fogpark build) then restart (see 2026-12-01_fogpark/RESULT.md).
Network checks same day: Supabase direct over Wi-Fi works (TLS ok); campus API not reachable on phone hotspot (uses USB relay), reachable directly on campus Wi-Fi.
