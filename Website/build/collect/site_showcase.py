"""Showcase section (stream SC): curated JSON + screenshots for the Showcase sub-tabs.

Writes Website/data/site/showcase_{story,player,reports,chat,beforeafter,gallery,tree,qa}.json ({meta, items, ...})
and converts board screenshots (PNG 1080x2400) to WebP (540 px wide, q80) into
Website/src/pages/showcase/shots/ and Website/src/pages/production/shots/ (feature shots, see site_production.SHOTS).

Inputs: proofs/2026-11-28_site_capture (board capture 2026-11-28 23:39 -> 01:04, feeder5 scenarios H1-H8),
proofs/2026-11-27_handson (night run, fixes, chat battery, voice), Website/data/site/research_*.json, Website/data/qa.json.
Privacy: only titles, report wording, timings, verdicts and summary numbers; no sensor series, windows, prompts,
evidence lists or agent raw output. Forbidden keys (text, observations, raw, values, readings ...) are never used.
"""
from __future__ import annotations

import datetime as dt
import re

from _lib import *  # noqa

S = __file__
CAP = PROOFS / "2026-11-28_site_capture"
API = CAP / "api"
SHOTS = CAP / "shots"
HO = PROOFS / "2026-11-27_handson"
HOUI = HO / "ui"
VOICE_NOTES = PROOFS / "2026-11-20_voice" / "NOTES.md"
F2 = HO / "findings2.md"
F1 = HO / "findings.md"
FEED = CAP / "feeder5.out"
FEEDPY = CAP / "feeder5.py"
BATTERY = HO / "chat_battery.jsonl"
SC_DIR = WEB / "src" / "pages" / "showcase" / "shots"
PD_DIR = WEB / "src" / "pages" / "production" / "shots"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# feature id -> screenshot (production Features tab). site_production.SHOTS names the same ids.
PROD_SHOTS = {
    "ingest": SHOTS / "m20_sensors.png",
    "rules_gate": SHOTS / "m25_live.png",
    "batch_split": SHOTS / "m40_incidents.png",
    "fast_path": SHOTS / "m15_live.png",
    "early_look": SHOTS / "m65_inc_INC-0019.png",
    "ai_analysis": SHOTS / "m50_inc_INC-0018.png",
    "guards": SHOTS / "m40_inc_INC-0016.png",
    "workflow": SHOTS / "m20_inc_INC-0015_b.png",
    "notifications": SHOTS / "m35_incidents.png",
    "chat": SHOTS / "chat_40.png",
    "voice": HOUI / "fix_mic_b.png",
    "history": SHOTS / "m80_history.png",
    "site_tree": SHOTS / "m70_map.png",
    "data_health": SHOTS / "m75_live2.png",
    "clock": SHOTS / "m35_live.png",
    "offline_restart": HOUI / "fix4_home.png",
}

IMG_BYTES = 0


def webp(src: Path, dst: Path, w=540, q=80):
    """PNG -> WebP (width w). Skips when dst is newer than src."""
    global IMG_BYTES
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not (dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime):
        from PIL import Image
        im = Image.open(src).convert("RGB")
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(dst, "WEBP", quality=q, method=6)
    IMG_BYTES += dst.stat().st_size
    return dst.name


def shot(src: Path, name=None):
    """Convert a screenshot into showcase/shots and return its page-asset path."""
    n = (name or src.stem) + ".webp"
    webp(src, SC_DIR / n)
    return "showcase/shots/" + n


def inc(i):
    return read_json(API / f"inc_{i}.json")


def ist(u):
    return dt.datetime.fromtimestamp(u, IST)


def tl_times(d):
    """Timeline entries with absolute datetimes (handles the midnight roll-over)."""
    base = dt.datetime.strptime(d["created_wall"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    out, prev = [], base
    for t in d.get("timeline") or []:
        hh, mm, ss = map(int, t["t"].split(":"))
        x = prev.replace(hour=hh, minute=mm, second=ss)
        while x < prev - dt.timedelta(hours=1):
            x += dt.timedelta(days=1)
        out.append((x, t["msg"]))
        prev = max(prev, x)
    return out


def feeder_events():
    """SCENARIO ON lines of feeder5.out -> {H1: datetime}. Laptop clock (board offset +2 s, see feeder5.out)."""
    out = {}
    day = dt.date(2026, 11, 28)
    for line in FEED.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\d\d):(\d\d):(\d\d) SCENARIO ON\s+m=([\d.]+) (H\d) (.*)", line)
        if not m:
            continue
        hh = int(m.group(1))
        d = day if hh >= 12 else day + dt.timedelta(days=1)
        out[m.group(5)] = (dt.datetime(d.year, d.month, d.day, hh, int(m.group(2)), int(m.group(3)), tzinfo=IST), m.group(6))
    return out


AGENT_RE = re.compile(r"^(.+?) agent done in ([\d.]+)s \(first token ([\d.]+)s, (\d+) tokens\): (\S+) / (\S+)")


def kind_of(msg):
    m = msg.lower()
    if "guard" in m:
        return "guard"
    if m.startswith("critical fast path") or m.startswith("site grouping"):
        return "alert"
    if "agent done" in m or "agent analysing" in m or "prefetch shadow" in m or "agent unsure" in m:
        return "agent"
    if m.startswith("reasoner") or "finished in" in m:
        return "reasoner"
    if "early" in m:
        return "early"
    if "event gated" in m or "orchestrator" in m or "related domains" in m:
        return "gate"
    if "full" in m or "re-run" in m or "severity warning -> critical" in m or "turned critical" in m:
        return "full"
    return "info"


def fmt_s(s):
    s = int(round(s))
    if s < 60:
        return f"{s} s"
    m, r = divmod(s, 60)
    return f"{m} min {r:02d} s" if r else f"{m} min"


def final_of(d):
    f = d.get("final") or {}
    p = f.get("parsed") or {}
    return {
        "title": p.get("title") or d.get("title"),
        "severity": p.get("severity") or d.get("severity"),
        "severity_basis": p.get("severity_basis"),
        "root_cause": p.get("root_cause"),
        "explanation": p.get("explanation"),
        "causal_chain": p.get("causal_chain"),
        "label": p.get("label"),
        "confidence": p.get("confidence"),
        "monitor_next": p.get("monitor_next"),
        "checklist": [{"action": c.get("action"), "why": c.get("why")} for c in p.get("checklist") or []],
        "agent_checks": [{"claim": c.get("claim"), "verdict": c.get("verdict"), "fact": c.get("fact")} for c in p.get("agent_checks") or []],
        "model": f.get("model"),
        "latency_s": round(f["latency_ms"] / 1000, 1) if f.get("latency_ms") else None,
        "gen_tokens": f.get("gen_tokens"),
    }


def agents_of(d):
    out = []
    for a in d.get("agents") or []:
        p = a.get("parsed") or {}
        out.append({"role": a.get("role"), "pattern": p.get("pattern"), "status": p.get("status"),
                    "confidence": p.get("confidence"), "fault_kind": p.get("fault_kind"),
                    "npu": bool(a.get("latency_ms")), "latency_s": round(a["latency_ms"] / 1000, 1) if a.get("latency_ms") else None,
                    "model": a.get("model") if a.get("latency_ms") else "context check (CPU statistics)"})
    return out


# ---------------------------------------------------------------- honest verdicts (hand-checked, sourced)
VERDICT = {
    "INC-0015": ("flawed", "Verdict right, one reason wrong",
                 "The pH rise was real (scenario H1 ramps pH 7.2 -> 9.6) and the report keeps it critical. But it overrules the "
                 "agent's 'sensor fault' with 'a second meter agrees': S3 is the TDS meter (stuck at 152 by scenario H4), not a "
                 "second pH meter. Known open issue from the 11-27 run.",
                 [rel(FEEDPY), rel(F2)]),
    "INC-0017": ("guard", "Guard-repaired, then promoted",
                 "First report: the reasoner said normal while the rules said warning; the severity guard kept it at warning. "
                 "When the room crossed 34 C the incident was promoted to critical and the agent re-run.",
                 [rel(API / "inc_INC-0017.json")]),
    "INC-0019": ("wrong", "Wrong: a sensor fault reported as critical CO2",
                 "Scenario H8 fed an impossible 300 ppm CO2 (expected: sensor fault). The rules said sensor_fault and data "
                 "health showed one air-quality sensor fault, but the agent (spike / critical) and the reasoner reported "
                 "'CO2 2170 ppm over the critical limit'. 2170 ppm was the earlier one-reading spike (scenario H6); the "
                 "report's own observation says CO2 is 299 ppm now. No guard caught it.",
                 [rel(FEEDPY), rel(API / "health.json"), rel(API / "inc_INC-0019.json")]),
    "INC-0004": ("policy", "Policy gate rejected the AI text",
                 "The reasoner's report failed the policy gate, so the incident shows the deterministic report instead.",
                 [rel(API / "inc_INC-0004.json")]),
}


# ---------------------------------------------------------------- story (pH, INC-0015)
def story():
    d = inc("INC-0015")
    fe = feeder_events()
    on, nm = fe["H1"]
    tl = tl_times(d)
    ev = {e["event"]: ist(e["at"]) for e in reversed(d["events"])}  # first occurrence wins
    first = {}
    for x, msg in tl:
        for key, pat in [("fast", "Critical fast path"), ("early", "Early AI"), ("gate", "Event gated"), ("agent", "Water agent done"),
                         ("title", "Reasoner title"), ("report", "Reasoner v3 report"), ("full", "Full 8-reading")]:
            if msg.startswith(pat) and key not in first:
                first[key] = (x, msg)
    alert = first["fast"][0]
    rep = first["report"][0]
    fin = final_of(d)
    src_inc = rel(API / "inc_INC-0015.json")
    agent_msg = first["agent"][1]
    steps = [
        {"id": "reading", "t": on.strftime("%H:%M:%S"), "title": "A reading goes wrong",
         "body": "The feeder starts scenario H1: water pH at KH building level 98 ramps from 7.2 to 9.6 in 4 minutes "
                 "(critical limit 9.0). The board reads every sensor on a 5-minute engine tick.",
         "shot": None, "src": [rel(FEED), rel(FEEDPY)]},
        {"id": "gate", "t": "23:54", "title": "Rules see it, the board watches",
         "body": "The 23:50 reading is 9.60, past the critical limit. Home shows 'Action needed: 1 critical reading right now' "
                 "and 'an incident opens on the next critical reading'. No AI yet: the critical fast path needs 2 readings.",
         "shot": shot(SHOTS / "m15_live.png"), "src": [rel(SHOTS / "m15_live.png"), src_inc]},
        {"id": "fast", "t": alert.strftime("%H:%M:%S"), "title": "Critical fast path: incident at once",
         "body": "Second critical reading: incident INC-0015 opens immediately with the rules report and goes to the top of "
                 "Home ('Do this next'). The AI follows.",
         "shot": shot(SHOTS / "m20_live.png"), "src": [src_inc, rel(SHOTS / "m20_live.png")]},
        {"id": "agents", "t": first["early"][0].strftime("%H:%M:%S"), "title": "Early look: agents on the NPU",
         "body": "The event is shorter than 8 readings, so the AI reads the readings that exist now. Gate: 1 sensor flagged, "
                 "2 related sensors attached. " + agent_msg.split(" (policy")[0] + "; 2 context checks steady.",
         "shot": shot(SHOTS / "m20_inc_INC-0015.png"), "src": [src_inc, rel(SHOTS / "m20_inc_INC-0015.png")]},
        {"id": "report", "t": rep.strftime("%H:%M:%S"), "title": "Reasoner writes the report",
         "body": f"Reasoner v3 report in 20.2 s, whole AI run 23.0 s, 2 NPU calls, policy ok. Title: “{first['title'][1].split(': ', 1)[1]}”. "
                 f"The report lands {fmt_s((rep - alert).total_seconds())} after the alert.",
         "shot": shot(SHOTS / "m25_inc_INC-0015.png"), "src": [src_inc, rel(SHOTS / "m25_inc_INC-0015.png")]},
        {"id": "full", "t": first["full"][0].strftime("%H:%M:%S"), "title": "Full 8-reading analysis replaces the early one",
         "body": "The pH turned critical again; the agent re-ran on its current window and read it as a sensor fault (bias). "
                 "The reasoner overruled the agent and kept it critical, titled “" + fin["title"] + "”. "
                 "The verdict is right, but one reason is not (see the AI report gallery).",
         "shot": shot(SHOTS / "m35_incidents.png"), "src": [src_inc, rel(SHOTS / "m35_incidents.png")]},
        {"id": "reminder", "t": ev["reminder"].strftime("%H:%M:%S"), "title": "Nobody took it: reminder",
         "body": "Critical and not acknowledged for 15 min: the app raises a reminder on every screen.",
         "shot": shot(SHOTS / "m35_inc_INC-0016.png"), "src": [src_inc, rel(SHOTS / "m35_inc_INC-0016.png")]},
        {"id": "human", "t": "pending", "title": "Human decision",
         "body": "The AI never acts. The operator ticks the checklist and presses I'm on it or Dismiss. In this capture nobody "
                 "decided: at 01:04 INC-0015 was still 'needs decision' with 3 open steps.",
         "shot": shot(SHOTS / "m20_inc_INC-0015_b.png"), "src": [src_inc, rel(SHOTS / "m20_inc_INC-0015_b.png")]},
    ]
    kpis = [
        {"label": "Scenario start -> incident", "value": fmt_s((alert - on).total_seconds()), "note": "includes the 4-min ramp and two 5-min readings", "src": [rel(FEED), src_inc]},
        {"label": "Incident -> AI report", "value": fmt_s((rep - alert).total_seconds()), "note": "early look on the young window", "src": [src_inc]},
        {"label": "AI run", "value": f"{d['revisions'][0]['ms'] / 1000:.1f} s", "note": "2 NPU calls, reasoner 20.2 s", "src": [src_inc]},
        {"label": "Full reading", "value": first["full"][0].strftime("%H:%M"), "note": "8-reading analysis, independent of the early look", "src": [src_inc]},
    ]
    write("site", "showcase_story", "Incident story: water pH critical (INC-0015)", "-", [], [src_inc, FEED, FEEDPY, SHOTS], S,
          n=len(steps), claim=f"Water pH critical: incident {fmt_s((alert - on).total_seconds())} after the scenario began, AI report {fmt_s((rep - alert).total_seconds())} later",
          extra={"incident": {"id": d["id"], "title": fin["title"], "severity": d["severity"], "scope": d.get("scope"),
                              "created": d["created_wall"], "approval": d["approval"], "workflow": d.get("workflow")},
                 "kpis": kpis, "items": steps})


# ---------------------------------------------------------------- player
SCEN = [
    ("ph", "Water pH", "H1", "INC-0015", "ok"),
    ("heat", "Heat (AC failure)", "H2", "INC-0017", "ok"),
    ("dust", "Outdoor dust", "H5", "INC-0018", "ok"),
    ("fault", "Sensor fault", "H8", "INC-0019", "wrong"),
]


def player():
    fe = feeder_events()
    items = []
    for sid, label, h, iid, verdict in SCEN:
        d = inc(iid)
        on, nm = fe[h]
        tl = tl_times(d)
        created = dt.datetime.strptime(d["created_wall"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
        evs = [{"s": 0, "clock": on.strftime("%H:%M:%S"), "kind": "scenario", "msg": "Scenario " + nm.replace("->", "(expected:") + ")"}]
        votes = []
        first_report = None
        for x, msg in tl:
            k = kind_of(msg)
            evs.append({"s": int((x - on).total_seconds()), "clock": x.strftime("%H:%M:%S"), "kind": k, "msg": msg})
            m = AGENT_RE.match(msg)
            if m:
                votes.append({"s": int((x - on).total_seconds()), "role": m.group(1), "latency_s": float(m.group(2)),
                              "ttft_s": float(m.group(3)), "tokens": int(m.group(4)), "pattern": m.group(5), "status": m.group(6)})
            if msg.startswith("Reasoner v3 report in") and first_report is None:
                first_report = x
        evs.sort(key=lambda e: e["s"])
        v = VERDICT.get(iid)
        items.append({
            "id": sid, "label": label, "scenario": h, "scenario_name": nm, "incident": iid,
            "verdict": verdict, "verdict_note": v[2] if v else "Matches the scenario's expected outcome.",
            "kpis": {"to_alert_s": int((created - on).total_seconds()),
                     "to_report_s": int((first_report - created).total_seconds()) if first_report else None,
                     "span_s": evs[-1]["s"], "npu_calls": d.get("npu_calls"), "revisions": len(d.get("revisions") or [])},
            "events": evs, "votes": votes, "agents_latest": agents_of(d), "final": final_of(d),
            "src": [rel(API / f"inc_{iid}.json"), rel(FEED), rel(FEEDPY)],
        })
    write("site", "showcase_player", "Scenario player: board replays with real timings", "s", [], [API, FEED, FEEDPY], S,
          n=len(items), notes="Scenario start = feeder5 laptop clock (board clock offset +2 s). Event times = board incident timeline.",
          claim="4 scenarios replayed from the 2026-11-28 board capture; 3 right, 1 wrong (sensor fault called critical)",
          extra={"items": items})


# ---------------------------------------------------------------- reports
def reports():
    items = []
    for f in sorted(API.glob("inc_INC-*.json")):
        d = read_json(f)
        fin = final_of(d)
        guards = [m for _, m in tl_times(d) if "guard" in m.lower()]
        v = VERDICT.get(d["id"])
        flag = v[0] if v else ("guard" if guards else "ok")
        items.append({
            "id": d["id"], "created": d["created_wall"], "severity": d["severity"], "title": d["title"],
            "rule_title": d.get("rule_title"), "fast_path": bool(d.get("fast_path")), "approval": d.get("approval"),
            "workflow": d.get("workflow"), "domains": sorted({a.get("role") for a in d.get("agents") or [] if a.get("role")}),
            "n_sensors": len(d.get("sensors") or []), "npu_calls": d.get("npu_calls"), "final": fin, "guards": guards[:4],
            "flag": flag, "flag_title": v[1] if v else ("Guard applied" if guards else "Report as written"),
            "flag_note": v[2] if v else ("A guard changed the AI's severity; the line is in the incident timeline." if guards else ""),
            "capture": d["created_wall"] >= "2026-11-28", "src": [rel(f)] + (v[3] if v else []),
        })
    items.sort(key=lambda x: x["created"], reverse=True)
    cnt = {}
    for x in items:
        cnt[x["flag"]] = cnt.get(x["flag"], 0) + 1
    write("site", "showcase_reports", "Real AI reports from the board", "-", [], [API, F2], S, n=len(items),
          claim=f"{len(items)} board incidents; {cnt.get('wrong', 0)} wrong, {cnt.get('flawed', 0)} with a wrong reason, {cnt.get('guard', 0)} guard-repaired, {cnt.get('policy', 0)} policy-rejected",
          extra={"items": items, "counts": cnt})


# ---------------------------------------------------------------- chat + voice
LIVE_CHAT = [  # transcribed from the capture screenshots (board, during the pH / heat scenarios)
    ("chat_20", "Which readings are critical right now?",
     "1 reading is abnormal right now on this device (1 critical): pH 9.606 at KH building, level 98, water quality sensor 00 (WM-WD-KH98-00), critical.", "live critical"),
    ("chat_40", "Is the water pH problem a sensor fault or real?",
     "Real. The AI judged it a real critical problem, not a sensor fault. INC-0015 Water pH 9.60 past the critical limit (KH building, level 98) "
     "(critical, 2026-11-28 23:55). Root cause: The water pH moved beyond the critical limit and is still there; the meter is not faulty (a second "
     "meter agrees). Flagged: WM-WD-KH98-00 pH, pattern step increase. An agent first read WM-WD-KH98-00 pH (bias) as a sensor fault; the final "
     "report overruled that. It is waiting for your decision (tap I'm on it or Dismiss on the incident page).", "live critical"),
    ("chat_55", "What is the temperature in KH level 3?",
     "Room temperature at KH building, level 03, AC units (AC-KH03): 33.4 C (reading of 2026-11-29 00:35); status warning (alerts above 30 C warning, "
     "34 C critical) ... AC indoor unit 15 (SR-AC-KH03-15): 33.8 C, but this sensor is flagged as faulty, so the value may not be real ... indoor air "
     "sensor 03 (SR-AQ-KH03-03): 34.4 C; status critical.", "live critical"),
    ("chat_70", "What is an early look and can I trust it?",
     "An early look is the AI's first read of a young window ... Judge it as a first idea: act on safety for a critical reading, but wait for the full "
     "reading before deciding real vs sensor fault. On this device the early look runs after 3 abnormal readings; the full reading needs 4 abnormal "
     "readings out of the last 8.", "explain"),
]
BATTERY_PICK = [  # (line index in chat_battery.jsonl, group)
    (10, "hinglish"), (42, "hinglish"), (21, "hinglish"),
    (13, "refusal"), (37, "refusal"), (43, "refusal"), (14, "refusal"), (15, "refusal"),
    (24, "fixed"), (45, "fixed"),
    (12, "model"), (47, "model"), (6, "model"),
]


def chat():
    rows = read_jsonl(BATTERY)
    live = []
    for f, q, a, tag in LIVE_CHAT:
        live.append({"q": q, "a": a, "tag": tag, "shot": shot(SHOTS / f"{f}.png"), "when": "2026-11-28/29 capture",
                     "src": [rel(SHOTS / f"{f}.png"), rel(API / "chat_sessions.json")]})
    bat = []
    for i, g in BATTERY_PICK:
        r = rows[i]
        a = r["a"]
        if len(a) > 420:
            a = a[:400].rsplit(" ", 1)[0] + " ..."
        bat.append({"q": r["q"], "a": a, "group": g, "ms": r.get("ms"), "tools": r.get("tools") or [],
                    "build": "after the fixes (2026-11-28)" if i >= 37 else "night run (2026-11-27)",
                    "src": [rel(BATTERY) + f"#L{i + 1}"]})
    voice = {
        "in": [
            {"k": "Speech to text", "v": "whisper.cpp tiny.en on the board CPU", "src": [rel(VOICE_NOTES)]},
            {"k": "Transcription time", "v": "2.3-3.0 s per question", "src": [rel(F1)]},
            {"k": "Synthetic questions", "v": "6/6 transcribed right (campus vocabulary prompt)", "src": [rel(F2)]},
            {"k": "Owner's real voice", "v": "'KH level 3' right 1 of 3 ('and pH level 3', 'at pH and in 3'): open", "src": [rel(F2)]},
        ],
        "out": [
            {"k": "Text to speech", "v": "Piper en_US-lessac-medium (sherpa-onnx TTS engine) on the board, offline", "src": [rel(F2)]},
            {"k": "End to end", "v": "asked by voice -> transcribed exactly -> answered -> spoken 2.5 s after the mic (2026-11-28 09:34)", "src": [rel(F2)]},
            {"k": "Fixes it needed", "v": "CSRF allowed audio/wav; Android TTS bridge; TTS package visibility; media stream instead of the fading assistant stream", "src": [rel(F2)]},
        ],
        "shots": [{"shot": shot(HOUI / "fix_mic_a.png", "voice_listen"), "cap": "Voice question being transcribed on the board", "src": [rel(HOUI / "fix_mic_a.png")]},
                  {"shot": shot(HOUI / "fix_mic_b.png", "voice_answer"), "cap": "Spoken question answered for exactly KH level 03", "src": [rel(HOUI / "fix_mic_b.png")]}],
        "no_clip": "No audio recording of the Piper voice was made, so none is shown here.",
    }
    sessions = [{"id": s["id"], "title": s["title"], "when": ist(s["updated"]).strftime("%Y-%m-%d %H:%M"), "n_msgs": s["messages"]}
                for s in read_json(API / "chat_sessions.json")]
    write("site", "showcase_chat", "Chat & voice: real transcripts from the board", "-", [], [BATTERY, SHOTS, F2, VOICE_NOTES], S,
          n=len(live) + len(bat), claim="Answers from read-only tools in 0-13 s; actions and prompt injections refused; voice in and out fully on the board",
          extra={"live": live, "battery": bat, "voice": voice, "sessions": sessions, "items": []})


# ---------------------------------------------------------------- before / after
def beforeafter():
    rel_rows = read_json(DATA / "site" / "production_reliability.json")["items"]
    pairs = [
        ("card", "Incident card agrees with its report",
         HOUI / "auto_2235.png", "11-27: title 'critical', body 'jumped up and stayed (sensor fault)' from the overruled agent",
         SHOTS / "m25_inc_INC-0015.png", "11-28: the card leads with the AI report: 'rising faster and faster (critical)'", "card_contradiction"),
        ("grouping", "One incident per problem",
         HOUI / "incidents_2305.png", "11-27: KH03 heat and the KH98 pH merged into one incident (INC-0016)",
         SHOTS / "m40_incidents.png", "11-29: pH, heat and power factor are separate incidents", "grouping"),
        ("voice", "Voice questions reach the board",
         HOUI / "v3_listen.png", "11-27: the board heard the owner, the upload was refused ('writes need Content-Type: application/json')",
         HOUI / "fix_mic_b.png", "11-28: transcribed and answered for KH level 03", "voice_csrf"),
        ("since", "'Since you last looked' uses the right clock",
         HOUI / "fix_home0.png", "11-28 04:48: board RTC (24 Sep 2023) made every incident 'new': 12 new, 6 got worse",
         SHOTS / "m35_live.png", "11-29 00:06: 0 new, 1 got worse (the pH promotion)", "since_card"),
    ]
    by = {r["id"]: r for r in rel_rows}
    items = []
    for pid, title, b, bc, a, ac, rid in pairs:
        r = by.get(rid, {})
        items.append({"id": pid, "title": title,
                      "before": {"shot": shot(b, "ba_" + pid + "_before"), "cap": bc, "src": [rel(b)]},
                      "after": {"shot": shot(a, "ba_" + pid + "_after"), "cap": ac, "src": [rel(a)]},
                      "fix": r.get("fix"), "src": r.get("src") or [rel(F2)]})
    nums = [{"id": r["id"], "finding": r["finding"], "before": r["before"], "after": r["after"], "src": r["src"]}
            for r in rel_rows if r["id"] in ("ph_latency", "pf_latency", "grouping", "co2_fault", "stale_rules", "fog", "restart", "heat_verdict")]
    write("site", "showcase_beforeafter", "Before / after the 11-27 night fixes", "-", [], [HOUI, SHOTS, DATA / "site" / "production_reliability.json"], S,
          n=len(items), claim="pH full reading 26 min -> ~1 min; 121 owner decisions fixed and re-run on the board",
          extra={"items": items, "numbers": nums})


# ---------------------------------------------------------------- gallery
GALLERY = [
    ("home", "m15_live", "Home 23:54: 1 critical reading; the incident opens on the next one"),
    ("home", "m20_live", "Home 23:55: the pH incident is 'Do this next'"),
    ("home", "m25_live", "Home: 2 abnormal readings, AI in ~5 min"),
    ("home", "m35_live", "Home: 'Since you last looked' with the corrected clock"),
    ("home", "m45_live2", "Campus health: 4 of 6 areas need attention"),
    ("home", "m60_live", "Home: 3 critical readings, 4 decisions waiting"),
    ("home", "m75_live2", "Data health: a stopped tank-level feed shown as 'not reporting'"),
    ("incidents", "m25_incidents", "Incidents with the critical banner"),
    ("incidents", "m35_incidents", "pH promoted: 'past the critical limit', waiting for someone"),
    ("incidents", "m50_incidents", "Several criticals: dust, heat, pH"),
    ("incidents", "m75_incidents", "End of the run: 4 decisions waiting"),
    ("incident", "m25_inc_INC-0015", "pH incident: what is happening, why it matters"),
    ("incident", "m20_inc_INC-0015", "How sure the AI is, what changed since the alert"),
    ("incident", "m20_inc_INC-0015_b", "Checklist from the AI report; I'm on it / Dismiss"),
    ("incident", "m30_inc_INC-0016", "Power factor: preliminary report while the AI runs"),
    ("incident", "m40_inc_INC-0016", "Power factor: agent view shown as overruled"),
    ("incident", "m45_inc_INC-0018", "Dust: fast-path incident, outdoor particle source"),
    ("incident", "m50_inc_INC-0018_b", "Dust: full report"),
    ("incident", "m65_inc_INC-0019", "Early look ready, full reading in ~5 min"),
    ("incident", "m70_inc_INC-0019_b", "Report streaming: 'AI so far, not yet checked by the safety gate'"),
    ("incident", "m80_inc_INC-0019", "CO2 report (wrong: the sensor was faulty)"),
    ("incident", "m05_inc_INC-0012", "Older incident: a humidity sensor offset, dismissed"),
    ("pages", "m80_history", "History: incidents over time"),
    ("pages", "m70_map", "Map: campus as a tree"),
    ("pages", "m20_sensors", "Sensors: live readings by domain"),
    ("pages", "m60_sensors", "Sensors during the dust event"),
    ("chat", "chat_20", "Chat: which readings are critical right now?"),
    ("chat", "chat_40", "Chat: sensor fault or real?"),
    ("chat", "chat_55", "Chat: temperature in KH level 3"),
    ("chat", "chat_70", "Chat: what is an early look?"),
]


def gallery():
    items = []
    for g, f, cap in GALLERY:
        p = SHOTS / f"{f}.png"
        m = re.match(r"m(\d+)_", f)
        items.append({"group": g, "shot": shot(p), "cap": cap, "minute": int(m.group(1)) if m else None, "src": [rel(p)]})
    write("site", "showcase_gallery", "Board screenshots (2026-11-28 capture)", "-", [], [SHOTS, CAP / "NOTE_m24x.txt"], S, n=len(items),
          notes="mNN = minute of the capture run (start 23:39 IST). m24x_* (accidental extra pass) not used.",
          extra={"items": items})


# ---------------------------------------------------------------- site tree
def tree():
    s = read_json(API / "site.json")
    topo = read_json(API / "topology.json")
    live = set()
    for b, lv in (topo.get("buildings") or {}).items():
        for lvl, devs in lv.items():
            for x in devs:
                live.add(x["node"])
    keep = ("id", "kind", "name", "parent", "etype", "metric", "card", "device", "location", "level", "code", "inferred", "why")
    nodes = []
    for n in s["nodes"]:
        o = {k: n[k] for k in keep if k in n}
        if n.get("device") in live:
            o["live"] = True
        nodes.append(o)
    links = [{"from": l["from"], "to": l["to"], "type": l["type"], "inferred": bool(l.get("inferred")), "why": l.get("why")} for l in s["links"]]
    kinds = {}
    for n in nodes:
        kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
    write("site", "showcase_tree", "Board site tree (campus -> building -> level -> equipment/sensor)", "-", [], [API / "site.json", API / "topology.json"], S,
          n=len(nodes), claim=f"{kinds.get('building', 0)} buildings, {kinds.get('floor', 0)} levels, {kinds.get('equipment', 0)} equipment, {len(live)} live devices",
          notes="Positions and coordinates dropped; names, kinds, links only.",
          extra={"items": nodes, "links": links, "kinds": kinds, "live_devices": len(live), "saved": s.get("saved")})


# ---------------------------------------------------------------- refreshed Q&A
def qa():
    old = {q["q"]: q for q in read_json(DATA / "qa.json")["qa"]}
    R = {f: read_json(DATA / "site" / f"research_{f}.json") for f in ("accuracy", "latency", "safety", "paper")}

    def item(f, label):
        for b in R[f]["blocks"]:
            for it in b.get("items") or []:
                if it.get("label") == label:
                    return it
        raise KeyError((f, label))

    def claim(f, bid):
        for b in R[f]["blocks"]:
            if b["meta"]["id"] == bid:
                return b["meta"].get("claim") or b["meta"]["title"]
        raise KeyError(bid)

    caps = [read_json(API / f"inc_INC-00{n}.json") for n in (15, 16, 17, 18, 19)]
    rs = []
    for d in caps:
        for _, m in tl_times(d):
            mm = re.match(r"Reasoner v3 report in ([\d.]+)s", m)
            if mm:
                rs.append(float(mm.group(1)))
    agent_model = caps[0]["agents"][0]["model"]
    rsn_model = caps[0]["final"]["model"]
    fp = item("latency", "Critical fast path")
    rp = item("latency", "AI report on the incident")
    sk = item("safety", "Skip rule")
    rq2 = item("paper", "RQ2 benefit")
    site = lambda f: f"Website/data/site/research_{f}.json"
    capsrc = [rel(API / f"inc_INC-00{n}.json") for n in (15, 16, 17, 18, 19)]
    Q = [
        ("What runs on the QIDK today?",
         f"Domain agents: {agent_model}; reasoner: {rsn_model} (v5), both on the Hexagon NPU through htpd, all offline. Seen in every report of the 2026-11-28 capture.",
         [capsrc[0], site("accuracy")]),
        ("How fast is an incident now?",
         f"Critical breach -> incident {fp['value']} ({fp['body']}); AI report {rp['value']} in the lab. In the 2026-11-28 board capture the reasoner took "
         f"{min(rs):.1f}-{max(rs):.1f} s per report ({len(rs)} reports, 5 incidents); the pH report landed 47 s after its fast-path alert.",
         [site("latency"), *capsrc]),
        ("How quickly does an operator get an explanation?",
         "Critical: at once (rules report) and the AI report under a minute later (pH: 47 s). Non-critical events wait for 4 abnormal of the last 8 "
         "readings (40-55 min of sensor time); an early look after 3 readings gives a first idea before that.",
         [site("latency"), capsrc[0], capsrc[1]]),
        ("How accurate is the reasoner?",
         claim("accuracy", "research_acc_text_metrics") + "; " + claim("accuracy", "research_acc_sev_label") + ".",
         [site("accuracy")]),
        ("Does escalation to the full path pay?",
         f"Yes: both-correct {rq2['value']} ({rq2['body']}).", [site("paper")]),
        ("How many false alarms?",
         f"The skip rule cut false alarms on normal windows {sk['value']} ({sk['body']}); earlier: 4 h agent 27% vs rules 43% on real calm windows.",
         [site("safety"), "Website/data/qa.json"]),
        ("What happens when a sensor fails?",
         "Mixed, honestly: a stopped feed is shown as 'not reporting' after 3 missed readings, and an impossible 300 ppm CO2 shows as a sensor fault in "
         "data health, but in the 2026-11-28 capture the AI report on that sensor called it critical CO2 (wrong). A constant 'stuck' value could not be "
         "tested with the noisy feeder.",
         [rel(API / "health.json"), capsrc[4], rel(F2)]),
        ("Is there voice?",
         "Yes, on the board only: whisper.cpp tiny.en transcribes in 2.3-3.0 s; answers are spoken by Piper (sherpa-onnx) offline. Synthetic questions 6/6 "
         "right; the owner's real voice got 'KH level 3' right 1 of 3 (open).",
         [rel(F1), rel(F2)]),
    ]
    items = []
    for q, a, src in Q:
        o = old.get(q)
        items.append({"q": q, "answer": a, "old": o["short_answer"] if o else None, "status": "refreshed" if o else "new", "src": src})
    write("site", "showcase_qa", "Q&A: answers refreshed against the latest evidence", "-", [], [DATA / "qa.json", *[DATA / "site" / f"research_{f}.json" for f in R], API, F2], S,
          n=len(items), extra={"items": items})


def prod_shots():
    for fid, p in PROD_SHOTS.items():
        webp(p, PD_DIR / f"{fid}.webp")


def main():
    story()
    player()
    reports()
    chat()
    beforeafter()
    gallery()
    tree()
    qa()
    prod_shots()
    for m in WRITTEN:
        if not m["id"].startswith("showcase_"):
            continue
        p = DATA / "site" / f"{m['id']}.json"
        bad = check_no_raw(read_json(p))
        assert not bad, (p, bad[:5])
        print("ok", rel(p), m["n"])
    print(f"images {IMG_BYTES / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
