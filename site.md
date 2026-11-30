# site.md — smart-city-esw.pages.dev: owner actions, decisions, improvements (2026-11-30)

## State
- Revamp built + verified locally (Playwright: home / report / fleet, 1366 + 390 px, light + dark, 0 console errors, no horizontal scroll). No secrets in `dist/`.
- Report viewer crypto files (`viewer.js`, `core.js`, `config.js`, jsqr) byte-identical to before; only its header/CSS restyled.
- NOT deployed yet: Claude's deploy command was blocked by the permission classifier.
- Preview locally: `cd Website_esw && sh build.sh && python -m http.server 8737 --directory dist` -> http://localhost:8737/

## YOU need to do (in this order)
1. **Harden Supabase BEFORE creating the demo user** (the demo password is public on the login card):
   - Run `Website_esw/tools/demo_hardening.sql` in the Supabase SQL editor (audit queries first, then revoke/grant + demo password-lock trigger).
   - Dashboard -> Auth: turn **off** open signup (it is ON now: anyone who confirms an email can read every report); turn **on** "Secure password change".
2. **Create the demo user** (needs the secret key, which is not in the repo by design):
   `SUPABASE_SERVICE_ROLE_KEY=sb_secret_... python Website_esw/tools/create_demo_user.py`
   Creds: `demo@smartcity-demo.dev` / `smartcity-demo-2026`. Until this runs, "Try the demo" shows "Wrong email or password".
   Note: the trigger also blocks admin-API password resets for the demo user; disable it first if you ever re-run the script.
2b. **Live refresh** (else fleet falls back to 60 s polling): in Supabase SQL editor run
   `alter publication supabase_realtime add table public.incident_reports, public.decisions, public.board_health;`
3. **Deploy** (PowerShell 5: use `;` not `&&`): `cd Website_esw && sh build.sh && npx wrangler@3.114.0 pages deploy dist --project-name smart-city-esw --branch main`
4. Open https://smart-city-esw.pages.dev/fleet/ -> "Try the demo" -> check that charts fill with real data (only tested on mock data so far).

## Owner decisions 2026-12-01
- Demo creds: NOT on site; README.md only. Anon INSERT: keep for now. Demo user sees all data (no masking).
- Build: live auto-refresh, filters in URL, QR -> fleet deep link (agent running), board fog queue overflow parked to disk (agent running, APK redeploy with rollback).
- Relay startup: done, logon task "SmartCity relay" -> proofs/2026-11-16_phase1/tools/start_relays.ps1 (remove: `Unregister-ScheduledTask "SmartCity relay"`).
- Stray C:\c folder: was empty folders only, deleted.

## Board clock (2026-12-01 03:40 IST)
- Board had auto_time OFF and RTC at 2023 -> HTTPS cert checks failed -> Wi-Fi "limited connection" (hotspot too) and OpenVPN TLS fail. Fixed: `settings put global auto_time 1` -> device clock correct, HTTPS 200.
- BUG found (clocknet.go applyTrueTime): when the device clock gets fixed while the app runs, the old +3.2-year offset stays, app time jumps to 2030 and true network time is rejected as "absurd" (needClockFix false) + clock never moves back. Mitigated by app restart (timeSyncOffset ignores >24 h offsets on a sane clock): now offset 0, no 2030-stamped incidents. Some Supabase health rows from the ~25-min window may carry 2030 times.
- Code fix DONE + deployed 2026-12-01 04:00 IST (proofs/2026-12-01_clockfix/RESULT.md, rollback there).

## qidk-nasa fuzzy search (built, NOT deployed: needs your site password)
- Global search: Ctrl/Cmd+K anywhere, nav magnifier, Home hero bar -> jumps to page/tab/section. Per-tab bar on every page (`/`, Enter/Shift+Enter, Esc). Typo-tolerant (4+ letter words).
- Index encrypted like the pages; build aborts if index text leaks into plain files.
- YOU run (PowerShell 5, from C:\Users\hp\Desktop\qidk):
  `$env:SITE_PASSWORD='<real>'; py -3 Website\build\build.py --no-collect; cd Website; npx wrangler pages deploy dist --project-name qidk-nasa --branch main`
  Check the build prints "search entries"; "search crawl failed" = stale/empty index (needs Node + Playwright).

## Decide (answered above, kept for history)
- Demo creds shown openly on login card, or only shared on request? (Currently open.)
- Keep anon INSERT on the 4 report tables (the board posts without login)? Safer: per-board key / signed rows, but needs an app change.
- Public read-only demo means anyone sees real incident reports (titles, buildings, actors in decisions). OK for the eval, or anonymise actors/buildings for demo users?
- Deploy before or after the Supabase hardening? Recommended: after (step order above).

## Can still improve
- Fleet charts were verified on mock data only; tune after you see real data (empty states, long labels).
- Live auto-refresh (Supabase realtime) instead of manual reload.
- Shareable filter state in the URL (link to "critical, last 7 days, board X").
- Per-incident deep link from the QR report viewer into the fleet drawer.
- Board-side: Supabase queue was 5001 rows (cap) after laptop reboot; rows beyond cap may have been dropped while offline. Consider a bigger cap or parking older rows to disk.
- Board-side: laptop relay must be restarted by hand after a laptop reboot (`proofs/2026-11-16_phase1/tools/usb_relay.ps1`, then `-Watch`, plus `supabase_relay.py`). Could be a Windows startup task (your call: it is personal config).

## Checked today (board, 17:47 IST)
- Board up 5 days; app, edge-agent, htpd_v9h running; selftest ok; chat ok; disk 78 %.
- Laptop relay was down after reboot -> restarted (campus 9999, heartbeat, alert sink, Supabase 8095, adb-reverse watchdog). Campus feed online, Supabase draining (28 sent at last check).
- Clock fix works: device RTC reads 2023, app corrects from campus Date header (matches real UTC within ~12 s).
- 3 hvac + 3 water sensors still no data at last check (likely campus side).
- MQTT still down (known since WSL restart; not needed for the USB campus feed).
- A stray `C:\c\Users\hp\Desktop\qidk\proofs\...` folder exists (made earlier by a path bug, not today). Safe to delete after a look.
