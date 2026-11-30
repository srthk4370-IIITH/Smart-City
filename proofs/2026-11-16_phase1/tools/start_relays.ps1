# Logon task (owner OK 2026-12-01): bring the laptop relay stack back after a reboot.
# usb_relay.ps1 = mosquitto, campus tcp_proxy 9999, heartbeat 8787, alert sink 8094, adb reverse.
# Then the Supabase report relay (8095) and the adb-reverse watchdog (re-applies ports every 30 s).
$Q = 'C:\Users\hp\Desktop\qidk'; $T = "$Q\proofs\2026-11-16_phase1\tools"
Start-Sleep -Seconds 60   # let USB / network settle after logon
wsl.exe -e adb kill-server 2>$null   # WSL adb fights the Windows adb server
& "$T\usb_relay.ps1"
if (-not (Get-NetTCPConnection -State Listen -LocalPort 8095 -ErrorAction SilentlyContinue)) {
  Start-Process -WindowStyle Hidden python -ArgumentList "$T\supabase_relay.py"
}
Start-Process -WindowStyle Hidden powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"$T\usb_relay.ps1",'-Watch'
