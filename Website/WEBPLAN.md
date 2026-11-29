# nasa-qidk.pages.dev revamp (owner decisions 2026-11-28)

Project: Cloudflare Pages `qidk-nasa` (https://nasa-qidk.pages.dev). Build: Website/build/build.py (encrypted, password from
the gitignored proofs/2026-10-28_master/website_final.sh; never print it). Deploy: `npx wrangler pages deploy dist
--project-name qidk-nasa --branch main` (no --commit-dirty).

## Decisions
- Keep password protection + raw-data guards. Fresh premium redesign (dark + light, no CDN, ECharts interactive charts;
  PNG/SVG figures only where no data). Fresh board screenshots from a capture run.
- Hero: one-line story + 4 headline numbers + two path cards (Research path, Production path).
- Keep (rebuilt into the new IA): Deck viewer, Raw data explorer, Decisions log, Q&A. Drop Today, old Journey, Route,
  Kit, stale charts (Genie-era latency, v1 agents, pre-B50 device accuracy, rsn_v1/v2, ops/training-session noise).
- Decisions: split into Research and Production; only PROJECT decisions (what to train on, model/design choices).
  No local/process items (where/which machine to train on, Kaggle/laptop quota, local machine issues).

## Information architecture
- **Home**: hero (story, 4 numbers: 75.2% vs 25.5% both-correct with escalation; 5.6 s critical alert; ~28 s AI report;
  100% on-device/offline), two path cards with mini journey, link to Showcase.
- **Research** (sub-tabs): Journey + Paper (timeline, escalation RQ1-3) · Accuracy + Models (agents v1 -> agt3_s0450,
  reasoner r3c1/p2/fix60/v5; BLEU/ROUGE/chrF/BERTScore, severity/label, test sets, valid rate) · Latency + Batching (why
  sensor time dominates; gate 4-of-8, batch, fast path, early look, htpd batching 46->20.7 s, swap, skip rule, board
  N=1..12) · Datasets + Studies (163,567 rows real/synthetic, splits, paper sets A-F, leakage 0, raw data explorer,
  window/placement studies) · Edge hardware & NPU (quantisation 94->67->90.7, GPTQ vs RTN, Genie->htpd, thermal pacing,
  board=host 207/208, Set B 73.9 vs 75.2) · What didn't work (important only: early AI flips 22-76%, retrieval no
  effect, rsn_v2/p2 gate fails, LADE corrupted output, local text judge invalid) · Safety & grounding (policy gate,
  grounding, repairs 74% of rejects, guards, AGREE 27/32 -> 54/55, human in the loop) · Impact & use cases (20,538
  breaches -> 2,190 incidents, time-to-insight, cross-domain, offline) · Research decisions.
- **Production** (sub-tabs): Architecture (animated data flow) · Features (all: what / why / how / evidence / screenshot)
  · Reliability + hardening (night sweep 121 findings -> fixes, before/after numbers, thermals, offline, restart,
  clock, fog on board) · Real production + roadmap (security, OTA, power, real feed, compliance) · Production decisions.
- **Showcase** (sub-tabs): Incident story walkthrough · Interactive scenario player (pH / heat / dust / sensor fault
  replays with real timings, agent votes, actual report) · Real AI report gallery (incl. one wrong + guard fix) · Chat &
  voice (real transcripts, Hinglish, refusals, live criticals, board Piper voice clip) · Before/after slider · Screenshot
  gallery (phone frames) · Board site tree (interactive) · Q&A (refreshed).
- **Deck** viewer kept (header link).

## Sources
Research/ (summary.md, findings/*.md, results/*.json, figures/*), proofs/*/ (RESULTS/STUDY/GATE/REPORT md + json),
proofs/2026-11-27_{features,handson,sweep}, PRODUCTION_GAP.md, HANDBOOK.md. Capture run output:
proofs/2026-11-28_site_capture/.

## Build contract (parallel workstreams)
- Pages stay `src/pages/<id>.{html,js,css}` (mount(ctx) blob modules, no imports, see README "Add a page"). New page ids:
  `home`, `research`, `production`, `showcase` (+ kept `deck`, `rawdata`, `decisions`, `qa` reused inside sections).
- Sub-tabs: hash routes `#/research/<tab>`, `#/production/<tab>`, `#/showcase/<tab>`. Shell (stream S) owns routing,
  nav, `src/js/app.js`, `src/js/ui.js`, `src/index.html`, `src/css/*`; it exposes in ctx: `ctx.sub` (current sub-tab id),
  `ctx.ui.subtabs(root, tabs:[{id,label}], active)`, `ctx.ui.stat(label, value, note)`, `ctx.ui.callout(kind, text)`,
  `ctx.ui.figure(src, caption)`, `ctx.ui.proof(path)` (source chip) on top of existing ctx (data, charts, ui.card, h).
- Section data: curated JSON in `data/site/` written by collectors `build/collect/site_<section>.py` (registered in
  run_all.py). Same shape rules as other datasets where charts are drawn: `{meta:{id,title,unit,source_files,claim},
  series}`; prose/cards as `{meta, items:[...]}`. No raw-data keys (privacy guard). Every number carries its source path.
- CSS classes for section pages: `.sec`, `.sec-hd`, `.grid-2/3/4`, `.kpi`, `.note`, `.tl` (timeline) are defined by S in
  css/components.css; section pages may add their own page css.
- Local QA build: `SITE_PASSWORD=test-only-pw py -3 build/build.py` (never the real password). Real build/deploy: owner
  stream (main session) only.
- Agents: caveman reports, token-lean (grep/head), no deploy, no git commit.
