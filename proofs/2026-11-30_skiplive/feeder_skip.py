"""2026-11-30 skip-rule live test: feeds /api/ingest (app input path) 10 benign + 10 abnormal + 1 F-024-like story.
usage: python feeder_skip.py [minutes]   stop = create work/STOP_FEEDER"""
import json, math, os, random, subprocess, sys, time, urllib.request, urllib.error, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
ADB = os.path.join(HERE, "..", "..", "Code", "platform-tools", "adb.exe")
B = "http://127.0.0.1:8000"
RUN_MIN = int(sys.argv[1]) if len(sys.argv) > 1 else 118
random.seed(30)
W = os.path.join(HERE, "work")
LOG = open(os.path.join(W, "feeder.log"), "a", encoding="utf-8")
ILOG = os.path.join(W, "incidents_log.jsonl")
HB = os.path.join(W, "HEARTBEAT")


def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True); LOG.write(s + "\n"); LOG.flush()


def req(p, body=None, timeout=60):
    r = urllib.request.Request(B + p, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x:
            return x.status, x.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def board_now():
    o = subprocess.run([ADB, "shell", "echo $(date +%s) $(cat /data/local/tmp/smart_city_edge/state/clock_offset_s)"], capture_output=True, text=True).stdout.split()
    return int(o[0]) + int(o[1])


SENS = json.loads(req("/api/sensors")[1])["sensors"]
OFF = board_now() - int(time.time())


def now():
    return int(time.time()) + OFF


def normal(s, t):
    h = ((t + 19800) % 86400) / 3600.0
    d = s["default"]; n = s["noise"] or 0
    m, node = s["metric"], s["node"]
    day = math.sin((h - 9) / 24 * 2 * math.pi)
    if m in ("ac_on", "occ", "setpoint", "ac_units_on"):
        return d
    if node.startswith("WE-") and m == "temp":
        v = 27 + 4 * day
    elif node.startswith("WE-") and m == "rh":
        v = 62 - 10 * day
    elif m == "wind":
        v = 3 + 1.2 * day
    elif m in ("pm25", "pm10"):
        v = d * (1 + 0.15 * math.sin((h - 20) / 24 * 2 * math.pi))
    elif node == "EM-CR-SB00-00" and m == "power_kw":
        v = 600 + 120 * day
    else:
        v = d
    v += random.gauss(0, n)
    return round(min(max(v, s["min"]), s["max"]), 3)


def ramp(a, b, mins):
    return lambda k: a + (b - a) * min(1.0, k / mins)


def hold(v):
    return lambda k: v


def U(i, kind, d, f, exp):
    return dict(id=i, kind=kind, dur=d, f=f, exp=exp)


STORIES = [
    (0, U("A1", "abnormal", 14, {"WM-WD-KH98-00/ph": ramp(7.2, 9.6, 4)}, "pH critical -> reasoner")),
    (0, U("N1", "normal", 12, {"SR-AQ-KH03-03/co2": ramp(450, 800, 5)}, "CO2 up -> skip")),
    (1, U("N2", "normal", 12, {"WE-VN04-00/temp": ramp(30, 34, 8)}, "outdoor warm-up -> skip")),
    (1, U("A2", "abnormal", 14, {"AC-KH03/ac_units_on": hold(0), "AC-KH03/room_temp": ramp(24, 33, 8)}, "AC off, room heats -> reasoner")),
    (2, U("A3", "abnormal", 14, {"EM-CR-SB00-00/pf": ramp(0.95, 0.81, 4)}, "pf drop -> reasoner")),
    (2, U("N3", "normal", 12, {"WM-WF-KH98-40/flow": ramp(5, 6.5, 4)}, "flow up a little -> skip")),
    (3, U("N4", "normal", 12, {"AQ-KN00-00/pm25": ramp(25, 40, 5), "AQ-KN00-00/pm10": ramp(45, 70, 5)}, "mild dust -> skip")),
    (3, U("A4", "abnormal", 14, {"WM-WD-KH98-00/tds": hold(152.0)}, "TDS flatline -> reasoner")),
    (4, U("N5", "normal", 12, {"WE-VN04-00/wind": ramp(3, 7, 4)}, "windier -> skip")),
    (4, U("A6", "abnormal", 14, {"SR-AQ-KH03-03/co2": hold(300.0)}, "impossible CO2 -> reasoner")),
    (5, U("A7", "abnormal", 14, {"WM-WL-KH98-00/level": ramp(300, 40, 4)}, "tank level crash -> reasoner")),
    (5, U("N7", "normal", 12, {"SR-AC-KH03-15/setpoint": hold(26.0), "SR-AC-KH03-15/room_temp": ramp(25.1, 26.3, 5)}, "setpoint change -> skip")),
    (6, U("N8", "normal", 12, {"EM-CR-SB00-00/power_kw": ramp(600, 680, 5)}, "substation load +13% -> skip")),
    (6, U("A5", "abnormal", 14, {"AQ-KN00-00/pm25": ramp(25, 135, 5), "AQ-KN00-00/pm10": ramp(45, 270, 5)}, "heavy dust -> reasoner")),
    (7, U("A8", "abnormal", 14, {"WM-WF-KH98-40/flow": hold(0.0)}, "flow zero -> reasoner")),
    (7, U("N9", "normal", 12, {"WM-WD-KH98-00/tds": ramp(150, 175, 4)}, "TDS small drift -> skip")),
    (8, U("A9", "abnormal", 14, {"SR-AC-KH02-24/room_temp": ramp(25.3, 38, 6), "SR-AC-KH02-24/ac_on": hold(0)}, "AC off room 38 -> reasoner")),
    (8, U("N10", "normal", 12, {"SR-AC-KH95-02/room_temp": ramp(24.8, 26.0, 5)}, "room +1.2 -> skip")),
    (9, U("A10", "abnormal", 14, {"EM-CR-SB00-00/power_kw": ramp(600, 1500, 4)}, "power spike -> reasoner")),
    (9, U("N6", "normal", 12, {"WM-WL-KH98-00/level": ramp(300, 285, 5)}, "level slow drain -> skip")),
    (10, U("F1", "f024", 14, {"SR-EM-KH04-01/power_kw": ramp(3.0, 3.5, 3)}, "F-024-like subtle power surge; a skip = hidden critical")),
]
for s, u in STORIES:
    u["start"] = 3 + 10 * s
    u["end"] = u["start"] + u["dur"]
STORIES = [u for _, u in STORIES]


def value(s, t, minute):
    k = s["node"] + "/" + s["metric"]
    for u in STORIES:
        if u["start"] <= minute < u["end"] and k in u["f"]:
            v = u["f"][k](minute - u["start"]) + random.gauss(0, (s["noise"] or 0) * 0.5)
            return round(min(max(v, s["min"]), s["max"]), 3)
    return normal(s, t)


def ingest(rows):
    out = {}
    for i in range(0, len(rows), 2000):
        c, b = req("/api/ingest", {"readings": rows[i:i + 2000]}, timeout=120)
        if c != 200:
            out["http_%d" % c] = out.get("http_%d" % c, 0) + 1; continue
        for r in json.loads(b)["results"]:
            out[r] = out.get(r, 0) + 1
    return out


OLD, FIRST, LAST, seen_tl = set(), {}, {}, {}


def snap(minute):
    c, b = req("/api/incidents?all=1")
    if c != 200:
        return
    for inc in json.loads(b):
        iid = inc["id"]
        if iid in OLD:
            continue
        FIRST.setdefault(iid, round(minute, 1))
        c2, b2 = req("/api/incidents/" + iid)
        if c2 != 200:
            continue
        LAST[iid] = json.loads(b2)
        tl = LAST[iid].get("timeline") or []
        n0 = seen_tl.get(iid, 0)
        if len(tl) > n0:
            open(ILOG, "a", encoding="utf-8").write(json.dumps(dict(at=time.strftime("%H:%M:%S"), id=iid, m=round(minute, 1), new=tl[n0:])) + "\n")
            for t in tl[n0:]:
                log("   ", iid, t.get("t"), str(t.get("msg"))[:160])
            seen_tl[iid] = len(tl)


def analyse():
    rows = []
    for iid, d in sorted(LAST.items()):
        msgs = [x.get("msg", "") for x in d.get("timeline") or []]
        skipped = any("no reasoner call" in m for m in msgs)
        rs = None
        for m in msgs:
            if m.startswith("Reasoner v3 report in "):
                try: rs = float(m.split("report in ")[1].split("s")[0])
                except Exception: pass
        keys = [x["node"] + "/" + x["metric"] for x in d.get("sensors") or [] if not x.get("context")]
        story = next((u for u in STORIES if set(keys) & set(u["f"]) and u["start"] - 1 <= FIRST[iid] <= u["end"] + 14), None)
        rows.append(dict(id=iid, story=story and story["id"], kind=story and story["kind"], first_min=FIRST[iid], sensors=keys, skipped=skipped,
                         severity=d.get("severity"), title=d.get("title"), latency_ms=d.get("total_ms"), npu_calls=d.get("npu_calls"), reasoner_s=rs,
                         final_model=(d.get("final") or {}).get("model"), state=d.get("state")))
    rt = [r["reasoner_s"] for r in rows if r["reasoner_s"]]
    med = statistics.median(rt) if rt else None
    for r in rows:
        r["reasoner_s_saved_est"] = med if r["skipped"] else 0
    per = {}
    for u in STORIES:
        m = [r for r in rows if r["story"] == u["id"]]
        per[u["id"]] = dict(kind=u["kind"], exp=u["exp"], incidents=[r["id"] for r in m], skipped=[r["skipped"] for r in m], severity=[r["severity"] for r in m])
    nn = [u for u in STORIES if u["kind"] == "normal"]; aa = [u for u in STORIES if u["kind"] == "abnormal"]
    sm = lambda us: sum(1 for u in us if any(per[u["id"]]["skipped"]))
    wi = lambda us: sum(1 for u in us if per[u["id"]]["incidents"])
    summ = dict(stories=len(STORIES), incidents=len(rows), normal_stories=len(nn), normal_with_incident=wi(nn), normal_skipped=sm(nn),
                abnormal_stories=len(aa), abnormal_with_incident=wi(aa), abnormal_skipped_WRONG=sm(aa),
                f024_incidents=per["F1"]["incidents"], f024_skipped=per["F1"]["skipped"], f024_severity=per["F1"]["severity"],
                reasoner_s_median=med, reasoner_s_saved_total_est=round(sum(r["reasoner_s_saved_est"] or 0 for r in rows), 1),
                unmapped=[r["id"] for r in rows if not r["story"]])
    json.dump(dict(summary=summ, per_story=per, incidents=rows), open(os.path.join(HERE, "results.json"), "w"), indent=1)
    L = ["# Skip-rule live test (board, via /api/ingest)", "", "Summary: " + json.dumps(summ), "",
         "| story | kind | incident | skipped | severity | latency s | reasoner s | saved est s |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (r["story"], r["kind"], r["id"], "Y" if r["skipped"] else "n", r["severity"],
                 r["latency_ms"] and round(r["latency_ms"] / 1000, 1), r["reasoner_s"], r["reasoner_s_saved_est"]))
    L += ["", "Stories with no incident: " + ", ".join(u["id"] for u in STORIES if not per[u["id"]]["incidents"]),
          "Saved = median reasoner time of non-skipped incidents (estimate). F1 skipped = hidden abnormal."]
    open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    os.makedirs(W, exist_ok=True)
    for inc in json.loads(req("/api/incidents?all=1")[1]):
        OLD.add(inc["id"])
    t0 = now() // 300 * 300
    rows = [dict(node=s["node"], metric=s["metric"], value=normal(s, t0 - 300 * i + 30), ts=t0 - 300 * i + 30) for s in SENS for i in range(144, 0, -1)]
    log("backfill", ingest(rows), "offset", OFF)
    start = time.time()
    while (time.time() - start) / 60 < RUN_MIN + 12 and not os.path.exists(os.path.join(W, "STOP_FEEDER")):
        minute = (time.time() - start) / 60
        t = now()
        res = ingest([dict(node=s["node"], metric=s["metric"], value=(value(s, t, minute) if minute < RUN_MIN else normal(s, t)), ts=t) for s in SENS])
        if set(res) - {"accepted"}:
            log("ingest", res)
        try:
            snap(minute)
        except Exception as e:
            log("snap err", e)
        open(HB, "w").write("%s m=%.1f incidents=%d\n" % (time.strftime("%H:%M:%S"), minute, len(LAST)))
        time.sleep(max(5, 60 - (time.time() - start - minute * 60)))
    analyse()
    log("feeder end; results written")
