# Website_esw
Home + /report/ (report-viewer) + /fleet/ (fleet-viewer). Build: `sh build.sh` (regenerates fleet config.js if missing).
Deploy (wrangler v4 turns new projects into Workers; use v3 for Pages): `npx wrangler@3.114.0 pages deploy dist --project-name smart-city-esw --branch main` -> https://smart-city-esw.pages.dev
dist/ and config.js are gitignored.

## Demo account (not shown on the site)
demo@smartcity-demo.dev / smartcity-demo-2026. User created by `tools/create_demo_user.py` after `demo_hardening.sql`. Fleet hides forgot/reset for users with app_metadata.demo=true.

## Fleet live updates (owner action)
Fleet subscribes to Supabase realtime (INSERT/UPDATE on incident_reports, decisions, board_health) and refetches (debounced). If realtime is not subscribed it polls every 60 s ("polling" indicator instead of "live"). Run once in the SQL editor:
```sql
alter publication supabase_realtime add table public.incident_reports, public.decisions, public.board_health;
```
URL state: ?q, range, from, to, sev, dom, board, status, sort, incident (+board; fboard = board filter while a drawer is open). Report viewer links verified reports to /fleet/?incident=<id>&board=<board>.
