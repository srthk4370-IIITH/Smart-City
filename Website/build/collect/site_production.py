"""Production section data (stream P-data): architecture, features, reliability, roadmap, production decisions.

Writes Website/data/site/production_{architecture,features,reliability,roadmap,decisions}.json as {meta, items, ...}.
Curated from the proof files named in each item's `src`; numbers are copied from those files, never computed here,
except the owner-decision table, which is parsed from proofs/2026-11-27_handson/decisions.md at build time.
Screenshots (`shot`) are filled later from proofs/2026-11-28_site_capture/shots.
"""
from _lib import *

S = __file__

PG = "PRODUCTION_GAP.md"
FEAT = "proofs/2026-11-27_features/FEATURES.md"
FUP = "proofs/2026-11-27_features/FOLLOWUP.md"
F1 = "proofs/2026-11-27_handson/findings.md"
F2 = "proofs/2026-11-27_handson/findings2.md"
DEC = "proofs/2026-11-27_handson/decisions.md"
SW = "proofs/2026-11-27_sweep/SWEEP.md"
Q = "proofs/2026-11-27_sweep/questions.md"
P1 = "proofs/2026-11-16_phase1/README.md"
EA = "proofs/2026-11-12_early_ai/STUDY.md"
DJ = "Website/data/decisions.json"
HBK = "HANDBOOK.md"
ALL_SRC = [PG, FEAT, FUP, F1, F2, DEC, SW, Q, P1, EA, DJ]


def ev(metric, value, src, before=None, after=None):
    d = {"metric": metric, "value": value, "src": src}
    if before is not None:
        d["before"], d["after"] = before, after
    return d


# ---------------------------------------------------------------- architecture
def architecture():
    comps = [
        {"id": "sensors", "name": "Campus sensors", "layer": "input",
         "role": "27 watched sensors in the sweep (water pH/TDS/level, air PM/CO2, room and AC temperature, feeder power factor)", "src": [SW]},
        {"id": "campus_api", "name": "Campus API poller", "layer": "input",
         "role": "reads the latest values every 5 s, re-reads precise values, 12 h backfill on start", "src": [P1]},
        {"id": "mqtt", "name": "MQTT bridge", "layer": "input", "role": "prod_mqtt.go feeds the same ingest path (QoS 1, ts dedupe)", "src": [P1, PG]},
        {"id": "ingest", "name": "POST /api/ingest", "layer": "input", "role": "gateway-style ingest used for the board sweeps", "src": [SW]},
        {"id": "dq", "name": "Data quality", "layer": "edge-agent (Go, CPU)",
         "role": "known sensor, a number, physical range, no duplicate timestamp, maintenance; bad device clock replaced by arrival time; late readings merge into closed buckets", "src": [SW]},
        {"id": "engine", "name": "Engine (5-min buckets)", "layer": "edge-agent (Go, CPU)",
         "role": "advances one 5-min bucket per real 5 min; catch-up up to 160 buckets after a stall", "src": [SW]},
        {"id": "rules", "name": "Rules per sensor", "layer": "edge-agent (Go, CPU)",
         "role": "4 h window (48 buckets) -> pattern + status (normal/warning/critical/sensor_fault) + likely cause; glitch removal; ISA-18.2 style deadband", "src": [SW]},
        {"id": "gate", "name": "Gate", "layer": "edge-agent (Go, CPU)",
         "role": "fast path (2 critical readings), early look (k=3, badge), batch (4 abnormal of last 8, waits 3-10 more readings), rises", "src": [SW, FUP]},
        {"id": "split", "name": "Batch split by site tree", "layer": "edge-agent (Go, CPU)",
         "role": "same building = related; other buildings separate unless same domain or a confirmed site link", "src": [FEAT]},
        {"id": "agents", "name": "Domain agents on the NPU", "layer": "htpd (Hexagon NPU)",
         "role": "agt3_s0450_q4_0, one per flagged sensor, run one after another", "src": [SW]},
        {"id": "ctx_agents", "name": "Context agents (CPU)", "layer": "edge-agent (Go, CPU)",
         "role": "rule findings of related context sensors (same building for non-weather context)", "src": [SW, FEAT]},
        {"id": "reasoner", "name": "Reasoner rsn_v3_4b_v5", "layer": "htpd (Hexagon NPU)",
         "role": "v4 prompt (site tree, memory of past incidents, evidence ids, AGREE fact line), adaptive thinking, at most one tool round", "src": [SW, FUP]},
        {"id": "policy", "name": "Policy gate + repairs + guards", "layer": "edge-agent (Go, CPU)",
         "role": "JSON/enums/evidence ids/numbers checked; mechanical slips repaired; pH, severity, fault and corroborated-rise guards; template report if invalid", "src": [SW, FUP]},
        {"id": "incident", "name": "Incident + workflow", "layer": "edge-agent (Go, CPU)",
         "role": "persisted as running, refined at 1.5 h and 3 h, checklist needs_decision -> I'm on it -> closed with outcome; auto-close after 3 days", "src": [SW, FEAT]},
        {"id": "ui", "name": "Dashboard (WebView, SSE)", "layer": "APK",
         "role": "live incidents, Watching strip, History, Map, Chat; title and severity streamed as decoded", "src": [SW, FEAT, DEC]},
        {"id": "android", "name": "Android notifications", "layer": "APK",
         "role": "I'm on it / Open buttons, Warnings channel, building and floor in the text", "src": [FEAT]},
        {"id": "alerts", "name": "Alert delivery", "layer": "edge-agent (Go, CPU)",
         "role": "webhooks/SMTP queue, retries 15 s..15 min, re-sent after 15/30/60 min unacknowledged, flood guard 30/h", "src": [SW]},
        {"id": "fog", "name": "Fog (on the board)", "layer": "edge-agent (Go, CPU)",
         "role": "fog server inside edge-agent on loopback; reports, decisions and health only, never raw readings", "src": [F2, SW]},
        {"id": "supabase", "name": "Supabase", "layer": "cloud",
         "role": "reports/decisions/health sync; queue, sent, last_ok and last_error shown in /api/prod/status", "src": [SW, DEC]},
        {"id": "chat", "name": "Campus Assistant (chat + voice)", "layer": "edge-agent + APK",
         "role": "router answers first, the 4B model with read-only tools for the rest; whisper tiny.en in, Piper voice out", "src": [SW, F2]},
    ]
    flow = [
        ("sensors", "campus_api", "readings over the campus API (or MQTT / /api/ingest)", [SW, P1]),
        ("campus_api", "dq", "each reading checked before it is stored", [SW]),
        ("mqtt", "dq", "same ingest path", [P1]),
        ("ingest", "dq", "same ingest path", [SW]),
        ("dq", "engine", "accepted readings into 5-min buckets", [SW]),
        ("engine", "rules", "every tick: 4 h window per sensor -> RuleFinding", [SW]),
        ("rules", "gate", "fast path / early look / 4-of-8 batch / rises", [SW, FUP]),
        ("gate", "split", "candidates split by site-tree relation", [FEAT, SW]),
        ("split", "agents", "one NPU queue: domain agent per flagged sensor (~3 s each)", [SW]),
        ("split", "ctx_agents", "related context sensors read on the CPU", [SW]),
        ("agents", "reasoner", "htpd swaps the reasoner in (~3 s); all-normal skips it", [SW]),
        ("ctx_agents", "reasoner", "context findings in the prompt", [SW]),
        ("reasoner", "policy", "report checked, repaired or replaced", [SW, FUP]),
        ("policy", "incident", "severity from the final report; refinements scheduled", [SW]),
        ("incident", "ui", "SSE to the dashboard", [SW, DEC]),
        ("incident", "android", "notification on the board", [FEAT]),
        ("incident", "alerts", "critical and approvals to webhooks/SMTP", [SW]),
        ("incident", "fog", "fog outbox (no raw readings)", [SW, F2]),
        ("fog", "supabase", "reports, decisions, health", [SW, DEC]),
        ("ui", "chat", "typed or spoken questions; read-only tools", [SW, F2]),
    ]
    flow = [{"step": i + 1, "from": a, "to": b, "label": l, "src": s} for i, (a, b, l, s) in enumerate(flow)]
    hw = [
        {"k": "Board", "v": "Qualcomm QIDK, SM8650", "src": SW},
        {"k": "AI accelerator", "v": "Hexagon NPU, llama.cpp Hexagon backend (htpd)", "src": "Website/build/collect/extras.py (hw_platform_paths, HANDBOOK 2.37)"},
        {"k": "Models", "v": "domain agents agt3_s0450_q4_0, reasoner rsn_v3_4b_v5_q4_0 (prompt v4, adaptive thinking)", "src": SW},
        {"k": "htpd memory", "v": "RSS 1.09 GB, 16 threads, 32 fds", "src": F1},
        {"k": "edge-agent memory", "v": "RSS 32 MB, 12 threads, 15 fds", "src": F1},
        {"k": "Free RAM under load", "v": "MemAvailable never below 3.76 GB", "src": F1},
        {"k": "API under load", "v": "29 routes, 4-190 ms during AI runs", "src": F1},
        {"k": "Thermals per AI run", "v": "hottest zone 92-95 C, back to ~50 C within 1-2 min", "src": F1},
        {"k": "Thermal limits", "v": "NPU peaks 93-97 C, throttle trip 100 C, pacing at >= 88 C", "src": PG},
        {"k": "Agent call", "v": "2.8-3.6 s each, first token 0.4-0.7 s", "src": SW},
        {"k": "Reasoner report", "v": "26.6 s (1 sensor) to 35.2 s (3 domains)", "src": SW},
    ]
    write("site", "production_architecture", "How a reading becomes a report on the board", "-", [], ALL_SRC, S,
          n=len(flow), claim="Everything from ingest to report runs on one QIDK: Go engine on the CPU, agents and reasoner on the NPU.",
          extra={"items": flow, "components": comps, "hardware": hw})


# ---------------------------------------------------------------- features
# feature id -> screenshot (WebP made by site_showcase.py from proofs/2026-11-28_site_capture/shots)
SHOTS = {"ingest", "rules_gate", "batch_split", "fast_path", "early_look", "ai_analysis", "guards", "workflow", "notifications",
         "chat", "voice", "history", "site_tree", "data_health", "clock", "offline_restart"}


def F(id, name, what, why, how, evidence, src):
    return {"id": id, "name": name, "what": what, "why": why, "how": how, "evidence": evidence, "src": src,
            "shot": f"{id}.webp" if id in SHOTS else None}


def features():
    it = [
        F("ingest", "Sensing and ingest",
          "Readings from the campus API, MQTT or POST /api/ingest go through one checked ingest path.",
          "The board must take a real gateway feed without a laptop; sliders were removed.",
          "Campus API every 5 s, 12 h backfill on start; checks for range, duplicates, maintenance and device clock; late readings merge into closed buckets.",
          [ev("campus poll", "5 s", P1), ev("backfill on start", "12 h", P1), ev("API latency under load", "29 routes, 4-190 ms", F1)],
          [P1, SW, F1]),
        F("rules_gate", "Rules and the event gate",
          "Rules judge every sensor's 4 h window; the AI runs only on persistent abnormal status.",
          "Raw threshold alarms flood operators with false alarms.",
          "A sensor with 4 abnormal readings in its last 8 opens a batch that waits 3-10 more readings for co-occurring sensors; rises re-ask an incident.",
          [ev("false alarms (threshold vs gate)", "43% -> 27%", DJ + "#G04", "43%", "27%"),
           ev("stale rule", "one rule: 3 missed readings, everywhere", DEC + "#105")],
          [SW, DJ, DEC]),
        F("batch_split", "Batch split by site tree",
          "Unrelated sensors become separate incidents; related ones share one.",
          "Unrelated sensors were merged (pH + heat; PM10 + power factor) and the reasoner invented links; a power-factor warning waited 42 min.",
          "Same building = related; other buildings separate unless same domain or a confirmed site link; a mature sensor unrelated to the open batch goes out at once.",
          [ev("unrelated PF warning wait", "42 min -> ~20 min", SW, "42 min", "~20 min"),
           ev("board run 4", "PF, heat and pH as separate, correct incidents", FEAT)],
          [SW, FEAT, Q]),
        F("fast_path", "Critical fast path",
          "Two consecutive readings beyond the critical limit open an incident at once; AI follows.",
          "A critical breach must not wait for the 8-reading gate (40-55 min of sensor time).",
          "fastpath.go opens the incident with the rules report; fast path works any time with no open incident (#78).",
          [ev("critical breach to incident", "about 5.6 s", DJ + "#G33"),
           ev("pH fast path to full AI report", "26 min (run 1) -> ~1 min (04:45:00 -> 04:46:10)", F2, "26 min", "~1 min"),
           ev("fast-path AI report (sweep run 2)", "24.3 s", SW)],
          [SW, F2, DJ, PG]),
        F("early_look", "Early look",
          "A provisional AI report with an \"Early look\" badge after 3 abnormal readings; the full reading follows independently.",
          "Operators wanted something before the gate; the study showed early verdicts flip too often to replace the full reading.",
          "ai_early_k=3; early look dropped when the gate adopts the incident; reasoner and retrieval ignore it; unconfirmed early looks close after 100 min of sensor time; none after a fast-path incident.",
          [ev("early-AI study (v5)", "440 events, 1,102 AI runs; flip 40-76% vs 15% limit; no shape clears", EA),
           ev("board run B", "PF early look 21:20, full reading 21:25, both warning", FUP)],
          [FUP, EA, FEAT, DEC]),
        F("ai_analysis", "AI analysis (agents + reasoner)",
          "Domain agents on the NPU read each flagged sensor; the 4B reasoner writes one cross-domain report.",
          "Rules alone give no cause, context or checklist; one report must cover several domains.",
          "Agents one after another on htpd; context agents on the CPU; reasoner with site tree and memory; refinements at 1.5 h and 3 h.",
          [ev("agent call", "2.8-3.6 s each", SW), ev("reasoner report", "26.6-35.2 s", SW),
           ev("pattern accuracy with refinement", "42% at 40 min -> 88% at 3 h", DJ + "#G15", "42%", "88%")],
          [SW, DJ]),
        F("guards", "Policy gate, repairs and guards",
          "Every report is checked; mechanical slips are repaired, real errors rejected; wording guards fix known misreadings.",
          "Format slips threw away sound diagnoses; the reasoner sometimes called a corroborated heat rise a sensor fault.",
          "reportrepair.go repairs policy-action order, verdict words, evidence ids; reportfix.go AGREE fact line and corroborated-rise guard; invented numbers, actuation and bad JSON still rejected.",
          [ev("study rejections", "210 of 1,102 (19%); 156 of 210 (74%) only repairable errors", FUP),
           ev("board rejections", "43 of 568 (7.6%), 8 of them htpd down", FUP),
           ev("heat A/B with AGREE line", "27/32 -> 23/24 critical (final wording)", FUP, "27/32", "23/24")],
          [FUP, FEAT, F2]),
        F("workflow", "Incident workflow",
          "Checklist steps, \"I'm on it\", outcomes, shift handover text, building filter, mini chart.",
          "Incidents need an owner and a closing outcome; stale open incidents absorbed new episodes.",
          "needs_decision -> acknowledged -> steps done / not needed -> closed; auto-close after 3 days with no decision; an incident open > 24 h no longer absorbs a new episode.",
          [ev("workflow API (ack/close)", "28-68 ms", SW), ev("old incidents auto-closed", "INC-0001..0011", FEAT)],
          [SW, FEAT, Q]),
        F("notifications", "Android notifications and alerts",
          "Board notifications with actions; critical alerts to webhooks/SMTP with reminders.",
          "Nobody sees an incident unless they look at the board.",
          "Warnings channel, I'm on it / Open buttons, grouping by site tree (critical never collapsed); alert queue retries 15 s..15 min, re-sent after 15/30/60 min.",
          [ev("alert flood guard", "30/h", SW), ev("grouping", "critical never hidden under a warning group", DEC + "#112")],
          [FEAT, SW, DEC, PG]),
        F("chat", "Campus Assistant chat",
          "Questions about readings, incidents and actions in English and Hinglish; read-only.",
          "Operators ask questions the dashboard does not show directly.",
          "Router answers deterministically where possible; the 4B model with read-only tools for the rest; answers streamed word by word; ids checked against tool results.",
          [ev("router answers", "0-0.1 s", SW), ev("model answers", "5-11 s", SW),
           ev("board chat sweeps", "39/40; 142 of 160 under 1 s", DJ + "#G34"),
           ev("streaming", "first words after 2.6 s of a 4.0 s answer", FEAT),
           ev("prompt injection", "refused in 0.2 s", F1)],
          [SW, FEAT, F1, F2, DJ]),
        F("voice", "Voice in and speak-back (Piper)",
          "Push-to-talk on the board mic; answers spoken by an offline Piper voice.",
          "Hands-free use in a plant room; no network needed.",
          "whisper tiny.en with a campus vocabulary prompt on the CPU; sherpa-onnx Piper en_US-lessac-medium via an Android TextToSpeech bridge (window.SCETTS) on the media stream.",
          [ev("transcription", "2.3-3.0 s, accurate", F1), ev("synthetic WAVs", "6/6 correct", F2),
           ev("owner real voice, \"KH level 3\"", "right 1 of 3", F2),
           ev("speech after mic", "~2.5 s, no laptop, no network", F2)],
          [F1, F2, DEC]),
        F("history", "History page",
          "24 h / 7 d / 30 d / 90 d with Timeline, Heatmap, Breakdown and List modes; CSV download.",
          "Operators need trends and recurring sensors, not only open incidents.",
          "history.go + history.js; KPIs against the previous period; recurring sensors.",
          [ev("board check", "renders with KPIs and charts", FEAT)], [FEAT, DEC]),
        F("site_tree", "Map and site tree",
          "Campus tree built from the API nodes; map coloured by roll-up; sensor search.",
          "Grouping, context and batch split need to know what is related to what.",
          "Building/floor/room from node codes; rule-proposed links marked inferred; cross-building relations use confirmed links only.",
          [ev("bug fixed", "two inferred outdoor-for links merged heat and PF", FEAT)], [P1, FEAT, DEC]),
        F("data_health", "Data health",
          "Per-sensor last-seen age, fresh / stale / no data, link states.",
          "A silent sensor looks fine unless its age is shown.",
          "One stale rule (3 missed readings); restart restores readings and shows real age.",
          [ev("27 sensors with ingest feed", "27 missing -> all fresh within 30 min", SW, "27 missing", "all 27 fresh"),
           ev("after restart", "-42300 s / missing -> restored 81 readings, age 1728 s", F2)],
          [SW, F2, DEC, P1]),
        F("fog", "Fog on the board + Supabase",
          "Fog server inside edge-agent on loopback; reports, decisions and health sync to Supabase.",
          "The fog outbox never drained; raw readings must stay on campus.",
          "fog_serve=127.0.0.1:8092 with a token; uploader with back-off and \"offline since\" status; Supabase queue state in /api/prod/status.",
          [ev("fog delivery", "18,528 queued rows sent, outbox 0 bytes", F2)], [F2, DEC, SW]),
        F("clock", "Board clock",
          "Correct time without a laptop.",
          "The board RTC resets to 2023 at boot and ran ~25 min ahead.",
          "HTTP Date header of trusted replies plus the median clock of viewing phones; the board's own fog is never a time source (fogIsSelf).",
          [ev("RTC drift", "~25 min ahead", F1), ev("fogIsSelf bug", "clock reset to 2023 -> stays 2026", F2)],
          [FEAT, F2, F1, PG]),
        F("thermal", "Thermal management",
          "Thermal pacing and a budget scheduler; hot board queues work.",
          "Every AI run heats the hottest zone to 92-95 C.",
          "NPU >= 88 C or skin >= 60 C queues the work; urgent work never waits (#88).",
          [ev("per AI run", "92-95 C, ~50 C within 1-2 min", F1),
           ev("UI CPU", "220% -> 5-11% (75 -> 43 C idle)", DJ + "#G20", "220%", "5-11%")],
          [F1, SW, DEC, DJ]),
        F("security", "Security and safety",
          "Read-only AI, human approval for every action, write token, CSRF check, private website.",
          "The AI must never actuate; off-device writes must be authenticated.",
          "Policy gate rejects actuation language; off-device writes need X-API-Token; voice upload allowed as audio/wav with an Origin check; S1-S9 hardening documented, not built.",
          [ev("automatic actions", "0", DJ + "#G05"), ev("\"turn off the AC\"", "refused: read-only, operator must act", F1)],
          [PG, F1, DEC, DJ]),
        F("offline_restart", "Offline and restart",
          "The app keeps working without network and recovers after crashes and restarts.",
          "Power cuts, USB brownouts and network loss on a real site.",
          "EdgeService restarts the backend; incidents persisted at creation; state saved on SIGTERM; no-data banner instead of full screen; campus link re-probed.",
          [ev("backend restart", "8 s; daemon <= 15 s", DJ + "#G19"),
           ev("restart", "restored 81 readings", F2)],
          [PG, F2, DJ, DEC]),
    ]
    write("site", "production_features", "Every production feature: what, why, how, evidence", "-", [], ALL_SRC, S,
          n=len(it), extra={"items": it})


# ---------------------------------------------------------------- reliability
def reliability():
    fx = [
        ("ph_latency", "pH full reading held by the batch", "26 min", "~1 min (fast path 04:45:00 -> AI done 04:46:10)",
         "only abnormal-now sensors hold a batch; a critical member goes out at once; fast path any time", [F2, DEC + "#77", DEC + "#78"]),
        ("pf_latency", "Power-factor warning waited for unrelated sensors", "42 min (sweep run 1)", "full reading 5 min after maturity (re-run)",
         "batch split by site tree + early release of unrelated mature sensors", [SW, F2, FEAT]),
        ("voice_csrf", "Voice upload refused by the CSRF JSON-only check", "transcript never written", "\"What is the temperature in KH level 3?\" transcribed and answered for KH level 03",
         "allow audio/wav on /api/chat/voice + Origin-header test", [F1, F2, DEC + "#113"]),
        ("card_contradiction", "Card body (agent view) contradicted the AI report", "agent text first", "AI report first, agent view as an \"overruled\" note",
         "lead with the final report", [DEC + "#62", DEC + "#67"]),
        ("grouping", "Duplicate and merged incidents", "pH in two incidents; PF merged with KH heat", "pH one incident (INC-0015); SB00 PF own incident (INC-0017)",
         "no early look after a fast-path incident; building/domain/link rule for early-look candidates; critical never collapsed", [F2, DEC + "#55", DEC + "#59", DEC + "#112"]),
        ("stale_rules", "Three different stale rules", "stopped feed flagged after 25 min", "stale / no_data after 3 missed readings",
         "one rule everywhere, counted as no data", [F2, DEC + "#105", DEC + "#111"]),
        ("fog", "Fog outbox never drained", "127.0.0.1:8092 refused", "18,528 queued rows sent, outbox 0 bytes; then fog server on the board",
         "fog is part of the deployment; back-off + offline-since status", [F1, F2, DEC + "#10"]),
        ("restart", "Engine forgot reading times on restart", "data health missing 27, age -42300 s", "restored 81 readings, age 1728 s, stale",
         "readings always restored; state saved on SIGTERM", [F2]),
        ("clock_fog", "Own fog reset the clock to 2023", "offset 0 (2023)", "clock stays 2026 after uploads",
         "fogIsSelf: the board's own fog is never a time source (TestFogIsSelf)", [F2]),
        ("speak_back", "Spoken answers silent, then fading", "no audio (WebView has no speechSynthesis); ASSISTANT stream faded", "Piper voice on USAGE_MEDIA, volume >= 80 %",
         "Android TTS bridge, TTS package visibility, media stream + audio focus", [F2]),
        ("since_card", "\"Since you last looked\" counted every incident as new", "12 new (board RTC 2023)", "uses the corrected server clock",
         "since-card clock fix", [F2, DEC + "#100"]),
        ("heat_verdict", "Reasoner called a real heat rise a sensor fault", "title \"Point sensor reading not credible\"", "title / root cause replaced; promoted to critical at 34 C",
         "strong corroborated-rise guard (TestCorroboratedRiseStrongVerdictReplaced)", [F2]),
        ("ac_context", "Per-unit AC sensor had no context sensors", "33.8 C called a sensor fault", "room air, other AC, AC units, outdoor temp, occupancy as context",
         "context map entry (TestContextForPerUnitACSensor)", [F2]),
        ("promotion", "New critical pH absorbed by a 6-day-old incident", "no incident, no alert", "new INC-0015, AI report 24.3 s, alert queued",
         "an incident open > 24 h no longer absorbs a new episode", [SW]),
        ("coverage", "Coverage retry discarded the AI report", "+45 s, template report", "AI report kept, one line per missing sensor, 1 reasoner call",
         "add-a-line instead of retry", [SW, Q]),
        ("co2_fault", "Impossible 300 ppm CO2 never alerted", "not re-armed for 4 h", "sensor_fault at the 2nd fault reading",
         "sensor_fault status re-arms an alerted sensor", [SW]),
    ]
    items = [{"id": a, "finding": b, "before": c, "after": d, "fix": e, "src": f} for a, b, c, d, e, f in fx]
    counts = [
        {"k": "owner decisions on the night findings", "v": 121, "src": DEC},
        {"k": "problems fixed in the 2026-11-26/27 sweep", "v": 21, "src": SW},
        {"k": "re-run build", "v": "edge-agent 809a914f (all 121 decisions); then 2ca53710 deployed", "src": F2},
        {"k": "re-run scenario", "v": "feeder5 H1-H8, 85 min, state backed up and restored", "src": F2},
    ]
    still_open = [
        {"k": "\"this sensor\" follow-up in chat", "v": "fixed after the run with a regression test", "src": F2},
        {"k": "pH root cause invented \"a second meter agrees\"", "v": "minor, open", "src": F2},
        {"k": "TDS stuck at a constant value (#80)", "v": "not testable with the noisy feeder", "src": F2},
        {"k": "real-voice accuracy", "v": "open: base.en or a router rule for \"pH level N\"", "src": F2},
    ]
    write("site", "production_reliability", "Night sweep 2026-11-27 and re-run: findings to fixes", "-", [], ALL_SRC, S,
          n=len(items), claim="121 owner decisions fixed and re-run on the board; latency of the full pH reading 26 min -> ~1 min.",
          extra={"items": items, "counts": counts, "open": still_open})


# ---------------------------------------------------------------- roadmap
def roadmap():
    R = lambda id, area, item, today, needs, pri, status, src, update=None: {
        "id": id, "area": area, "item": item, "today": today, "needs": needs, "priority": pri, "status": status,
        "update": update, "src": src}
    sec = "security"
    it = [
        R("S1", sec, "Device access (adb)", "app reaches the NPU through the board's own adbd on 127.0.0.1:5555, no auth",
          "no adb: system service with SELinux/fastrpc policy, or a Qualcomm IoT SKU with a native NPU service", "B", "documented only", [PG]),
        R("S2", sec, "API auth + TLS", "HTTP on port 8000; off-device writes need a token; reads open on the LAN; plaintext",
          "token or mTLS for reads, TLS with pinning, loopback bind unless LAN ingest is on", "B", "documented only", [PG]),
        R("S3", sec, "Secrets / keys", "one shared API token, no rotation", "Keystore / secure element, rotation runbook", "H", "documented only", [PG]),
        R("S4", sec, "Per-device keys", "one board, one token", "per-board identity, own fog user, RLS per board", "H", "documented only", [PG]),
        R("S5", sec, "Least privilege", "local adb shell; tools read-only; every action needs approval", "remove the shell path; keep approvals human", "H", "documented only", [PG]),
        R("S6", sec, "Audit log", "append-only log; operator picks a name, no password", "PIN per operator, operator id in every event, exported to the fog", "H", "documented only", [PG]),
        R("S7", sec, "Privacy of occupancy data", "per-room occupancy and CO2 readable on the LAN", "raw stays on board, cloud gets zone/hour aggregates", "M", "documented only", [PG]),
        R("S8", sec, "Update signing", "md5 checks, nothing signed", "signed bundle; board refuses unsigned", "H", "documented only", [PG]),
        R("S9", sec, "Network exposure", "board on lab Wi-Fi", "own VLAN, outbound only to the fog over TLS", "B", "documented only", [PG]),
        R("R1", "reliability", "Watchdogs", "backend restarted in 8 s", "board-level dead-man alert from the fog", "H", "process level done", [PG]),
        R("R2", "reliability", "Power loss", "brownout reboots; autostart; fsync + torn-line recovery", "DC supply + UPS; boot reason; re-run interrupted incidents", "H", "partly done", [PG]),
        R("R3", "reliability", "Thermal", "NPU 93-97 C peaks; pacing at 88 C", "heatsink, fan, enclosure; soak at 40 C ambient", "H", "open", [PG, F1],
          "thermal budget scheduler decided after the night sweep (#88)"),
        R("R4", "reliability", "Storage wear", "flash wear never measured", "measure write volume, cap and rotate logs", "M", "open", [PG, DEC],
          "Supabase queue now saved once per flush; logs/archives rotate (#45, #47)"),
        R("R5", "reliability", "Time sync", "RTC resets to 2023 at boot", "NTP or gateway timestamps; clock-uncertain flag", "H", "in progress", [PG, FEAT, F2],
          "HTTP Date header + viewer clock built; viewer clock tested by unit tests only"),
        R("O1", "ops", "OTA + rollback", "deploy over adb from a laptop, md5 + self-test + auto rollback", "signed bundle from the fog, A/B slot, self-test, auto rollback", "H", "in progress", [PG, P1],
          "OTA built but not used"),
        R("O2", "ops", "Monitoring / heartbeat", "logs on the device only", "heartbeat every 60 s, dead-man alert after 5 min", "H", "in progress", [PG, P1]),
        R("O3", "ops", "Fog uploader / backups", "uploader not built (2026-11-09)", "derived data only, idempotent upserts, offline queue, RLS per board", "B (multi-site)", "in progress", [PG, F2],
          "fog server on the board, 18,528 rows delivered, Supabase sync status visible"),
        R("O4", "ops", "Multi-site fleet", "one board", "site_id/board_id on every row, canary order", "M", "documented", [PG]),
        R("O5", "ops", "Retention", "1,000 incidents + archive", "written retention policy", "M", "documented", [PG]),
        R("O6", "ops", "Docs / handover", "HANDBOOK lab log", "operator guide, runbook, incident SOP", "M", "documented", [PG]),
        R("D1", "data", "Real sensor ingestion", "no real gateway; feeds replayed through /api/ingest", "MQTT from the site gateway into the same ingest path", "B", "in progress", [PG, P1, SW]),
        R("D2", "data", "Cadence", "engine assumes 5-min buckets", "rules-only for sparse sensors; sparse-window training", "H", "documented", [PG]),
        R("D3", "data", "Calibration metadata", "not carried", "unit / firmware / recalibration metadata from day 1", "M", "documented", [PG]),
        R("D4", "data", "Quality UI", "strong data-quality layer", "quality chip, holiday calendar, alarm-flood guard", "M", "documented", [PG]),
        R("A1", "alerts", "Off-board alerts", "board notification; webhooks/SMTP queue", "push / email / WhatsApp / SMS, escalation ladder, ack by link", "B", "in progress", [PG, SW]),
        R("A2", "alerts", "Faster AI", "8-reading gate = 40-55 min sensor time", "early AI only where the gate study allows", "H", "early look live as a badge", [PG, FUP, EA],
          "early look k=3 deployed with an independent full reading; study: no shape clears"),
        R("A3", "alerts", "Human in the loop", "every action needs approval", "keep it", "-", "done (by design)", [PG]),
        R("C1", "compliance", "Regulatory limits", "pH 6.5/8.5; other limits not checked", "IS 10500:2012, CPCB NAAQS, ASHRAE 62.1, standard name next to each limit", "M", "documented", [PG]),
        R("C2", "compliance", "Privacy", "see S7", "DPDP Act 2023 notice + retention policy", "M", "documented", [PG]),
        R("T1", "process", "Shadow mode", "every deploy proven through the app", "2-4 weeks: rules + fast path page, AI logged not paged", "H", "process", [PG]),
        R("T2", "process", "Canary", "one board", "one board first, then the fleet", "H", "process", [PG]),
        R("T3", "process", "Pilot", "lab bench, replayed data", "one floor with real sensors, in shadow", "H", "process", [PG]),
    ]
    more = [
        {"k": "Prefetch reuse", "v": "needs ~20+ shadow comparisons with >= 95 % agreement; 3 so far (2 agree)", "src": [FUP, FEAT]},
        {"k": "Reasoner top-up for corroborated heat", "v": "misjudged 2 of 4 runs, again on the NPU in the re-run; guard is the backstop", "src": [FEAT, F2]},
        {"k": "Voice accuracy", "v": "whisper base.en or a router rule for \"pH level N\"", "src": [F2]},
        {"k": "Board network", "v": "campus API direct first, USB relay second; NTP makes the RTC correct", "src": [F2]},
        {"k": "Cost", "v": "Supabase Pro $25/month; alerts and hardware not priced", "src": [PG]},
    ]
    write("site", "production_roadmap", "From prototype to production: gaps and next steps", "-", [], [PG, FUP, FEAT, F2, P1, SW, EA, DEC], S,
          n=len(it), claim="Security S1-S9 is documented, not built; production starts with a shadow pilot.",
          extra={"items": it, "more": more})


# ---------------------------------------------------------------- decisions
AREA = [("voice", ["voice", "mic", "whisper", "speak", "silence", "transcript"]),
        ("chat", ["chat", "answer", "question", "router", "hello", "\"hi\""]),
        ("fog & sync", ["fog", "supabase", "smtp", "mqtt", "campus api"]),
        ("gate & incidents", ["batch", "fast path", "early look", "gate", "incident", "spike", "flatline", "prefetch", "critical", "reading", "fast-path", "co2", "feed", "re-run"]),
        ("AI reports", ["report", "agent", "guard", "agree", "checklist", "title", "sensor_fault", "stepped"]),
        ("reliability", ["lock", "panic", "restart", "rotate", "deadline", "queue", "prune", "heat", "rtc", "disk", "resources"]),
        ("UI", ["nav", "icon", "card", "sheet", "placeholder", "hero", "map", "history", "banner", "chip", "csv", "help", "time", "jargon", "since", "handover", "reconnecting"]),
        ("API & workflow", ["api", "ack", "notification"])]
EXCLUDE = {"12", "121", "3"}   # disk clean-up on the dev board, order of work, test housekeeping (process, not product)


def area_of(s):
    t = s.lower()
    for a, kws in AREA:
        if any(k in t for k in kws):
            return a
    return "other"


def decisions():
    items = []
    for line in text(ROOT / DEC).splitlines():
        m = re.match(r"^\|\s*(\d+b?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
        if not m or m.group(1) in EXCLUDE:
            continue
        n, finding, dec = m.groups()
        items.append({"id": f"N{n}", "date": "2026-11-28", "set": "night hands-on review", "area": area_of(finding + " " + dec),
                      "finding": finding, "decision": dec, "kind": "keep" if dec.lower().startswith("keep") else "change",
                      "src": f"{DEC}#{n}"})
    sweep = [
        ("Q1", "Unrelated sensors in one batch", "Split by site-tree distance: same building related, other buildings separate unless same domain"),
        ("Q2", "Coverage miss in the AI report", "Keep add-a-line (no second NPU call)"),
        ("Q3", "Stale open incidents", "24 h cap on absorbing new episodes + auto-close after 3 days open"),
        ("Q5", "Board clock depends on the laptop", "No laptop dependency: HTTPS Date header + viewer device clock"),
        ("Q6", "Reasoner wording errors", "No top-up; fix locally with report guards unless the errors keep varying"),
        ("Q9", "AC context for heat", "AC context kept"),
        ("Q12", "Stuck sensor detection", "Flatline stays 80 min"),
        ("Q13", "Feature picks", "Watching strip, Android notifications, sparkline + handover + building filter, History, agents during the gate wait (shadow first), early AI (study rerun first), chat streaming"),
    ]
    for id, f, d in sweep:
        items.append({"id": id, "date": "2026-11-27", "set": "sweep questions", "area": area_of(f + " " + d), "finding": f, "decision": d,
                      "kind": "change", "src": Q})
    fup = [
        ("U1", "Early AI before the gate", "Show an \"Early look\" badge at k=3 with \"full reading in N min\"; the full reading is made independently", FUP),
        ("U2", "Report rejections from format slips", "Repair instead of reject where the fix is mechanical", FUP),
        ("U3", "Agents during the gate wait", "Stay in shadow (agent_prefetch=shadow); reuse off until evidence", FUP),
        ("U4", "Early AI per shape", "Not enabled as a replacement for the full reading: no shape clears (flip 40-76 %, limit 15 %)", FEAT),
    ]
    for id, f, d, s in fup:
        items.append({"id": id, "date": "2026-11-27", "set": "follow-up", "area": area_of(f + " " + d), "finding": f, "decision": d,
                      "kind": "change", "src": s})
    dj = {x["id"]: x for x in read_json(ROOT / DJ)["decisions"]}
    for gid in "G01 G04 G05 G06 G15 G17 G19 G20 G29 G30 G33 G34 G36".split():
        x = dj[gid]
        items.append({"id": gid, "date": x.get("date"), "set": "design decisions", "area": x.get("topic"), "finding": x["title"],
                      "decision": x["chosen"] if gid != "G30" else "Raw data stays private; a password-only encrypted site shows aggregates",
                      "claim": x.get("claim"), "kind": "change", "src": f"{DJ}#{gid}"})
    write("site", "production_decisions", "Production decisions (product only)", "-", [], [DEC, Q, FUP, FEAT, DJ], S,
          n=len(items), notes="Process items (dev-board clean-up, order of work, test housekeeping) excluded; laptop/Kaggle/tooling decisions excluded.",
          extra={"items": items})


def main():
    architecture()
    features()
    reliability()
    roadmap()
    decisions()
    for m in WRITTEN:
        if m["topic"] != "site":
            continue
        p = DATA / "site" / f"{m['id']}.json"
        bad = check_no_raw(read_json(p))
        assert not bad, (p, bad)
        print("ok", rel(p), m["n"])


if __name__ == "__main__":
    main()
