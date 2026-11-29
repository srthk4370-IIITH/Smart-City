import os
"""gopost.py: python port of the deployed Go report post-processing that CHANGES label / severity (app/backend, HEAD 2df27c3 + 2026-11-29 guards1129.go),
plus the two prompt facts added since the paper run (AGREE, RECOVERED). Text-only guards (stepSignFix, AC wording, outdoor dust, normalEventFix,
falseAgreeFix, title repairs) are not ported: they never change label or severity.
Order = reasoner_v3.go judge(): checkReportV3For (subset) -> contextFixReport (corroborated-rise label/severity part) -> severityGuard -> faultGuard.
NOT ported: the rest of the checkReportV3For policy gate (evidence-id / number-in-input / checklist whitelist checks); a report Go would reject
for those is kept valid here (see RESULTS open issues).
Sensor dict used here (mirrors Go SensorRef): ref, role, metric, node, loc, context (bool), xs (48-sample window, Go Window), end (epoch), rule {status, pattern}.
Agent calls: {ref: finding dict (status, pattern) or None}, only VALID findings."""
import json, math, re, time

IST_OFF = 19800
BUCKET = 300                                   # engine.go bucketSec
REPORT_RANK = {"critical": 3, "warning": 2, "sensor_fault": 1, "normal": 0}     # severity.go reportRank
V3_SEVERITIES = ["critical", "warning", "normal", "sensor_fault"]               # reasoner_v3.go v3Severities
REPORT_LABELS = ["ventilation_issue", "hvac_or_thermal_issue", "occupancy_driven_load", "air_pollution_event", "water_leak_or_overuse", "water_supply_issue",
                 "water_quality_issue", "power_load_anomaly", "power_quality_issue", "weather_driven", "sensor_fault", "normal_operation", "unknown"]  # reason.go ReportLabels


def _lim(unit, dec, warn, crit, d):
    m = dict(unit=unit, dec=dec, dir=d, has_limits=warn is not None, warn=warn or 0.0, crit=crit or 0.0, has_lo=False, warn_lo=0.0, crit_lo=0.0,
             fault_lo=None, fault_hi=None)
    return m


# features.go Metrics + orchestrator.go hvac entries + rules_config.go init() (pH low side, indoor CO2 FaultLo 350). The campus cards equal the
# built-in defaults, so overlayCard keeps these (impossible bounds become fault bounds only where the owner moved them).
METRICS = {
    "air_quality/co2": _lim("ppm", 0, 1000, 1500, "high"), "air_quality/pm25": _lim("ug/m3", 1, 60, 120, "high"),
    "air_quality/pm10": _lim("ug/m3", 1, 100, 250, "high"), "air_quality/temp": _lim("C", 1, 30, 34, "high"),
    "air_quality/rh": _lim("%", 1, 70, 85, "high"), "water/level": _lim("level", 1, None, None, "low"), "water/flow": _lim("m3/h", 2, None, None, "both"),
    "water/tds": _lim("ppm", 0, 500, 1000, "high"), "water/ph": _lim("pH", 2, 8.5, 9.0, "both"), "power/power_kw": _lim("kW", 2, None, None, "both"),
    "power/pf": _lim("", 3, 0.85, 0.7, "low"), "weather/temp": _lim("C", 1, 38, 42, "high"), "weather/rh": _lim("%", 1, 90, 97, "high"),
    "weather/wind": _lim("m/s", 2, 10, 15, "high"), "occupancy/occ": _lim("0/1", 0, None, None, "high"),
    "hvac/ac_units_on": _lim("units", 0, None, None, "high"), "hvac/room_temp": _lim("C", 1, 30, 34, "high"),
}
METRICS["water/ph"].update(has_lo=True, warn_lo=6.5, crit_lo=6.0)
METRICS["air_quality/co2"].update(fault_lo=350.0)


def metric(s):                                  # rules_config.go effectiveMetricOK
    return METRICS.get(s["role"] + "/" + s["metric"])


def value_critical(m, v):                       # engine.go valueCriticalM
    if not m["has_limits"]:
        return False
    if m["has_lo"] and v < m["crit_lo"]:
        return True
    if m["dir"] in ("high", "both"):
        return v >= m["crit"]
    if m["dir"] == "low":
        return v < m["crit"]
    return False


def value_abnormal(m, v):                       # engine.go valueAbnormalM
    if m["warn"] == 0 and m["crit"] == 0:
        return False
    if m["has_lo"] and v < m["warn_lo"]:
        return True
    if m["dir"] in ("high", "both"):
        return v >= m["warn"]
    if m["dir"] == "low":
        return v <= m["warn"]
    return False


def reading_fault(m, v):                        # engine.go readingFaultM
    return (m["fault_lo"] is not None and v < m["fault_lo"]) or (m["fault_hi"] is not None and v > m["fault_hi"])


def norm_sev(s):                                # severity.go normSeverity (enum part)
    n = re.sub(r"[^a-z0-9]+", "_", (s or "").strip().lower()).strip("_")
    if n in REPORT_RANK:
        return n
    return {"fine": "normal", "ok": "normal", "info": "normal", "none": "normal", "low": "normal", "normal_operation": "normal", "high": "critical",
            "severe": "critical", "alarm": "critical", "medium": "warning", "moderate": "warning", "warn": "warning", "fault": "sensor_fault",
            "faulty": "sensor_fault", "faulty_sensor": "sensor_fault"}.get(n, "")


def rule_severity(ss):                          # severity.go ruleSeverity
    worst = "normal"
    for s in ss:
        st = norm_sev(s["rule"]["status"])
        if not s["context"] and REPORT_RANK.get(st, -1) > REPORT_RANK[worst]:
            worst = st
    return worst


def place_of(loc):                              # gateview.go placeOf
    parts = (loc or "").split(",")
    if len(parts) >= 3:
        parts = parts[:2]
    elif len(parts) == 2 and "level" not in parts[1].lower():
        parts = parts[:1]
    return ", ".join(p.strip() for p in parts)


TEMP_METRIC = re.compile(r"(?i)^(temp|temperature|room_temp|air_temp)$")      # reportfix.go tempMetricRe


def rise_over(s, n):                            # reportfix.go riseOver
    xs = s["xs"]
    return 0.0 if len(xs) <= n else xs[-1] - xs[-1 - n]


def corroborated_rise(ss):                      # reportfix.go corroboratedRise
    up = [s for s in ss if TEMP_METRIC.match(s["metric"]) and rise_over(s, 6) >= 1.0]
    for i in range(len(up)):
        for j in range(i + 1, len(up)):
            if up[i]["node"] != up[j]["node"] or up[i]["metric"] != up[j]["metric"]:
                return up[i]["node"] + " " + up[i]["metric"], up[j]["node"] + " " + up[j]["metric"], True
    return "", "", False


JUMP_CLAIM = re.compile(r"(?i)\b(sensor (jump|glitch|spike|error|fault|malfunction|problem|issue)|not (a )?real (heat|rise|event|change)|not a hot room|faulty sensor|"
                        r"suspect(ed)? (\w+ ){0,2}(readings?|sensors?|values?)|sensor (is )?heating itself)\b")
CLAUSE_SEP = re.compile(r"\s*[;,:]\s*|\s+(?:and|but|while|whereas)\s+")
TEMP_WORD = re.compile(r"(?i)\b(temp\w*|room|heat\w*|hot|warm\w*|thermal|cool\w*|ac|a/c|hvac)\b|\d\s?°?\s?C\b")
OTHER_METRIC = re.compile(r"(?i)\b(ph|co2|pm\s?2\.?5|pm\s?10|dust|flow|power|pf|load|tds|turbidity|tank|humidity|rh|occupancy|wind|voltage|current|chlorine)\b")
SENSOR_REF = re.compile(r"\bS\d+\b")


def temp_claimer(ss):                           # reportfix.go tempClaimer
    temp_ref = {s["ref"] for s in ss if TEMP_METRIC.match(s["metric"])}
    other_ref = {s["ref"] for s in ss if not TEMP_METRIC.match(s["metric"]) and s["ref"]}

    def f(t):
        for c in CLAUSE_SEP.split(t or ""):
            if not JUMP_CLAIM.search(c):
                continue
            temp, other = bool(TEMP_WORD.search(c)), bool(OTHER_METRIC.search(c))
            for r in SENSOR_REF.findall(c):
                temp, other = temp or r in temp_ref, other or r in other_ref
            if temp or not other:
                return True
        return False
    return f


def returned_to_normal(s):                      # engine.go returnedToNormalFact -> (time, n) or None
    m = metric(s)
    xs = s["xs"]
    if not m or not m["has_limits"] or not xs:
        return None
    bad = lambda v: reading_fault(m, v) or value_abnormal(m, v) or value_critical(m, v)
    i = len(xs) - 1; normal = 0
    while i >= 0 and not bad(xs[i]):
        normal += 1; i -= 1
    n = 0
    while i >= 0 and bad(xs[i]):
        n += 1; i -= 1
    if normal == 0 or n == 0:
        return None
    back = s["end"] - (normal - 1) * BUCKET
    return time.strftime("%H:%M", time.gmtime(back + IST_OFF)), n


# ---------------------------------------------------------------- prompt facts (reasoner_v4.go: after NEARBY/SUSPECT, before MEMORY)
def _fmt(v, dec):
    return ("%%.%df" % dec) % v


def agree_lines(ss):                            # reportfix.go agreeLines
    ups = []
    for s in ss:
        if s["role"] == "weather" or not TEMP_METRIC.match(s["metric"]) or rise_over(s, 6) < 1.0:
            continue
        xs = [x for x in s["xs"] if not (math.isnan(x) or math.isinf(x))]
        if xs:
            ups.append((s, min(xs), s["xs"][-1]))
    out = []
    for i in range(len(ups)):
        for j in range(i + 1, len(ups)):
            if len(out) >= 2:
                return out
            a, b = ups[i], ups[j]
            pa = place_of(a[0]["loc"])
            if a[0]["node"] == b[0]["node"] or pa == "" or pa != place_of(b[0]["loc"]):
                continue
            out.append("AGREE: %s %s and %s %s are two independent temperature sensors in the same area (%s); both rose over the window: "
                       "%s %.1f -> %.1f C, %s %.1f -> %.1f C (now %.1f C apart)." % (a[0]["ref"], a[0]["metric"], b[0]["ref"], b[0]["metric"], pa,
                                                                                      a[0]["ref"], a[1], a[2], b[0]["ref"], b[1], b[2], abs(a[2] - b[2])))
    return out


def recovered_lines(ss):                        # reportfix.go recoveredLines
    out = []
    for s in ss:
        if s["context"] or len(s["xs"]) < 2 or math.isnan(s["xs"][-1]):
            continue
        r = returned_to_normal(s)
        if not r:
            continue
        m = metric(s)
        u = (" " + m["unit"]) if m["unit"] else ""
        out.append("RECOVERED: %s %s returned to normal at %s after %d abnormal readings; now %s%s, inside the card limits." % (
            s["ref"], s["metric"], r[0], r[1], _fmt(s["xs"][-1], m["dec"]), u))
    return out


def add_prompt_facts(user, ss):
    extra = agree_lines(ss) + recovered_lines(ss)
    if not extra:
        return user, extra
    lines = user.split("\n")
    k = next((i for i, l in enumerate(lines) if l.startswith("MEMORY")), len(lines) - 1)
    return "\n".join(lines[:k] + extra + lines[k:]), extra


# ---------------------------------------------------------------- checkReportV3For (subset: parse + contract checks on title / severity / label)
TRAILING_COMMA = re.compile(r",\s*([}\]])")
V3_NORMAL = re.compile(r"(?i)\bnormal\b")


def _extract(t):                                # reasoner_v3.go / policy extractJSON: the first balanced {...} (strings respected)
    s = t.find("{")
    if s < 0:
        return None
    depth, in_str, esc = 0, False, False
    for i in range(s, len(t)):
        c = t[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return t[s:i + 1]
    return None


def check_report(text):
    """-> (report dict | None, errs, repairs)"""
    errs, rep = [], []
    t = (text or "").strip()
    js = _extract(t)
    if js is None and _extract(t + "}"):
        js = _extract(t + "}"); rep.append("missing closing '}' added")
    if js is None:
        return None, ["no JSON object in the reasoner output"], rep
    try:
        r = json.loads(js)
    except Exception as e:
        fixed = TRAILING_COMMA.sub(r"\1", js)
        try:
            if fixed == js:
                raise ValueError
            r = json.loads(fixed); rep.append("trailing comma removed")
        except Exception:
            return None, ["invalid JSON: %s" % e], rep
    if not isinstance(r, dict):
        return None, ["not an object"], rep
    title = r.get("title") or ""
    if len(title) > 80:
        rep.append("title shortened to 80 characters")      # repaired, never an error (2026-11-27)
    if not str(title).strip():
        errs.append("title empty")
    sv, lb = r.get("severity"), r.get("label")
    if sv not in V3_SEVERITIES:
        errs.append("severity %r not allowed" % sv)
    elif sv != "normal" and V3_NORMAL.search(str(title)):
        errs.append("title says normal but severity is " + sv)
    if lb not in REPORT_LABELS:
        errs.append("label %r not allowed" % lb)
    if sv == "normal" and r.get("needs_more_data") and lb != "unknown":
        rep.append("label %s -> unknown (normal + needs_more_data)" % lb); r["label"] = "unknown"
    return r, errs, rep


# ---------------------------------------------------------------- guards
def context_fix(rep, ss):
    """reportfix.go contextFixReport: the corroborated-rise branch (the only one that changes label / severity)"""
    a, b, ok = corroborated_rise(ss)
    if not ok:
        return []
    tc = temp_claimer(ss)
    claim = rep.get("severity") == "sensor_fault" or rep.get("label") == "sensor_fault"
    strong = claim
    for k in ("title", "root_cause", "explanation"):
        claim = claim or tc(rep.get(k) or "")
    if not claim:
        return []
    if rep.get("severity") == "sensor_fault":
        to = rule_severity(ss)
        rep["severity"] = "warning" if REPORT_RANK[to] < REPORT_RANK["warning"] or to == "sensor_fault" else to
    if rep.get("label") == "sensor_fault":
        rep["label"] = "unknown"
    if strong:
        if rep.get("label") in ("unknown", "", None):
            rep["label"] = "hvac_or_thermal_issue"
        return ["corroborated rise (strong): %s / %s" % (a, b)]
    return ["corroborated rise: %s / %s" % (a, b)]


def beyond_critical_now(ss):                    # reasoner_v3.go beyondCriticalNow
    for s in ss:
        if s["context"] or not s["xs"] or norm_sev(s["rule"]["status"]) == "sensor_fault":
            continue
        last = s["xs"][-1]; m = metric(s)
        if not m or math.isnan(last) or not value_critical(m, last) or reading_fault(m, last):
            continue
        return "%s %s" % (s["metric"], last), True
    return "", False


def recovered_peak(ss):                         # guards1129.go recoveredPeak -> (title, fault, ok)
    title, fault = "", False
    for s in ss:
        if s["context"] or norm_sev(s["rule"]["status"]) == "normal":
            continue
        xs = s["xs"]
        if not xs or math.isnan(xs[-1]):
            return "", False, False
        m = metric(s)
        if not m or not m["has_limits"]:
            return "", False, False
        last = xs[-1]; lf = reading_fault(m, last)
        if not lf and returned_to_normal(s) is None:
            return "", False, False
        fault = fault or lf
        if title:
            continue
        pi = -1
        for i, v in enumerate(xs):
            if math.isnan(v) or reading_fault(m, v) or not (value_abnormal(m, v) or value_critical(m, v)):
                continue
            if pi < 0 or abs(v - last) > abs(xs[pi] - last):
                pi = i
        was = ("%s reached %s, " % (s["metric"], xs[pi])) if pi >= 0 else ""
        if lf:
            title = "%s%s sensor reads an impossible %s now" % (was, s["metric"], last)
        elif was:
            title = "%sback to %s now" % (was, last)
        else:
            return "", False, False
    return title, fault, title != ""


def trend_only_warning(ss):                     # reasoner_v3.go trendOnlyWarning
    trend = ""
    for s in ss:
        if s["context"]:
            continue
        st = norm_sev(s["rule"]["status"])
        if st == "normal":
            continue
        if st != "warning":
            return "", False
        m = metric(s)
        if not m or not m["has_limits"] or not s["xs"]:
            return "", False
        last = s["xs"][-1]
        beyond = value_critical(m, last)
        if m["has_lo"] and last < m["warn_lo"]:
            beyond = True
        if m["dir"] in ("high", "both"):
            beyond = beyond or last >= m["warn"]
        elif m["dir"] == "low":
            beyond = beyond or last < m["warn"]
        if beyond:
            return "", False
        if not trend:
            trend = s["metric"] + " " + ((s["rule"].get("pattern") or "").replace("_", " ") or "a trend")
    return trend, trend != ""


_C2L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cause_to_label.json"), encoding="utf-8"))


def calm_story_replaced(rep, ss):                # guards1129.go calmStoryReplaced (label part; text not scored)
    label = "unknown"
    for s in ss:
        if s["context"] or norm_sev(s["rule"]["status"]) != "critical":
            continue
        l = _C2L.get(s["rule"].get("likely_cause") or "")
        if l and l != "normal_operation":
            label = l; break
    rep["label"] = label


def severity_guard(rep, ss):                    # reasoner_v3.go (*Reasoner).severityGuard
    rule = rule_severity(ss); sv = rep.get("severity")
    what, ok = beyond_critical_now(ss)
    if ok and sv in ("warning", "normal"):
        rep["severity"] = "critical"
        if sv == "normal":
            calm_story_replaced(rep, ss)
        return "beyond critical now (%s): %s -> critical" % (what, sv)
    peak, fault, ok = recovered_peak(ss)
    if ok and sv == "critical":
        to = "sensor_fault" if (fault or rule == "sensor_fault") else "warning"
        rep["severity"] = to; return "recovered peak (%s): critical -> %s" % (peak, to)
    trend, ok = trend_only_warning(ss)
    if ok and sv == "normal" and rule == "warning":
        return "trend-only warning (%s): normal kept" % trend
    if sv == "normal" and REPORT_RANK[rule] >= REPORT_RANK["warning"]:
        rep["severity"] = "warning"; return "normal vs rules %s: -> warning" % rule
    return ""


def agent_fault_doubt(ss, ref, f):             # reasoner_v3.go agentFaultDoubt ("" = the vote counts)
    p = re.sub(r"[^a-z0-9]+", "_", (f.get("pattern") or "").lower()).strip("_")
    if p not in ("step_increase", "step_decrease", "exponential_increase"):
        return ""
    me = next((s for s in ss if s["ref"] == ref), None)
    if me is None:
        return ""
    if norm_sev(me["rule"]["status"]) == "sensor_fault" or me["rule"].get("pattern") in ("flatline", "erratic"):
        return ""
    m = metric(me)
    if m and me["xs"] and reading_fault(m, me["xs"][-1]):
        return ""
    agree = ""
    for o in ss:
        if o["ref"] == me["ref"] or (o["node"] == me["node"] and o["metric"] == me["metric"]):
            continue
        near = o["role"] == me["role"] or (place_of(o["loc"]) != "" and place_of(o["loc"]) == place_of(me["loc"]))
        if near and norm_sev(o["rule"]["status"]) in ("warning", "critical"):
            agree = o["node"] + " " + o["metric"]; break
    if not agree:
        a, b, ok = corroborated_rise(ss)
        if ok and (a.startswith(me["node"] + " ") or b.startswith(me["node"] + " ")):
            agree = a + " / " + b
    return ("not counted (%s moved too)" % agree) if agree else ""


def fault_guard(rep, ss, calls):                # reasoner_v3.go (*Reasoner).faultGuard
    if rep.get("severity") != "sensor_fault":
        return ""
    if any(not s["context"] and norm_sev(s["rule"]["status"]) == "sensor_fault" for s in ss):
        return ""
    for ref, f in calls.items():
        if f is not None and norm_sev(f.get("status")) == "sensor_fault":
            if agent_fault_doubt(ss, ref, f):
                continue
            return ""
    to = rule_severity(ss)
    if REPORT_RANK[to] < REPORT_RANK["warning"] or to == "sensor_fault":
        to = "warning"
    rep["severity"] = to
    if rep.get("label") == "sensor_fault":
        rep["label"] = "unknown"
    return "fault guard: sensor_fault without second evidence -> " + to


def postprocess(rep, ss, calls):
    """apply the Go guards in judge() order to a copy of a VALID parsed report; -> (new report, [guard notes])"""
    r = dict(rep); notes = []
    notes += context_fix(r, ss)
    for g in (severity_guard(r, ss), fault_guard(r, ss, calls)):
        if g:
            notes.append(g)
    return r, notes
