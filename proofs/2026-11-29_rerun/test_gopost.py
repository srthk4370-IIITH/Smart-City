"""test_gopost.py: hand cases mirroring the Go tests (expected values copied from them) for the gopost.py port.
Go sources: nightsweep_b_test.go TestSeverityGuardBeyondCritical / TestFaultGuardFastRiseAgentFault, faultguard_test.go TestFaultGuard,
reasoner_v3_test.go TestSeverityGuardLight, incident_fixes_test.go TestSeverityGuardTrendOnly, guards1129_test.go TestRecoveredSpikeNotCritical,
fix1127_test.go (corroborated rise, strong verdict). Run: python test_gopost.py"""
import gopost as G

flat = lambda n, v: [float(v)] * n
ramp = lambda n, a, b: [a + (b - a) * i / (n - 1) for i in range(n)]


def S(ref, role="", metric="", xs=None, status="normal", pattern="", context=False, node="", loc=""):
    return dict(ref=ref, role=role, metric=metric, node=node, loc=loc, context=context, xs=xs or [], end=1795890000, rule=dict(status=status, pattern=pattern))


def guards(rep, ss, calls=None):
    r = dict(rep); G.severity_guard(r, ss); G.fault_guard(r, ss, calls or {}); return r


def test_beyond_critical():
    ss = [S("S1", "air_quality", "pm25", flat(10, 40) + [135], "critical", "step_increase", loc="KN outdoor")]
    assert guards({"severity": "warning"}, ss)["severity"] == "critical"
    ss[0]["xs"] = flat(10, 135) + [90]
    assert guards({"severity": "warning"}, ss)["severity"] == "warning"
    ss[0]["xs"] = flat(10, 40) + [135]; ss[0]["rule"]["status"] = "sensor_fault"
    assert G.severity_guard({"severity": "warning"}, ss) == ""
    ss[0]["rule"]["status"] = "critical"
    r = {"severity": "sensor_fault"}; G.severity_guard(r, ss); assert r["severity"] == "sensor_fault"


def test_fault_guard_table():
    ok = {"S1": dict(status="sensor_fault")}; warn = {"S1": dict(status="warning")}
    for rule, ctx, sev, calls, want, label in [
        ("warning", "", "sensor_fault", warn, "warning", "unknown"), ("normal", "", "sensor_fault", {}, "warning", "unknown"),
        ("critical", "", "sensor_fault", {}, "critical", "unknown"), ("normal", "sensor_fault", "sensor_fault", {}, "warning", "unknown"),
        ("sensor_fault", "", "sensor_fault", {}, "sensor_fault", "sensor_fault"), ("warning", "", "sensor_fault", ok, "sensor_fault", "sensor_fault"),
        ("warning", "", "warning", {}, "warning", "sensor_fault")]:
        ss = [S("S1", status=rule)] + ([S("S2", status=ctx, context=True)] if ctx else [])
        r = guards({"severity": sev, "label": "sensor_fault"}, ss, calls)
        assert (r["severity"], r["label"]) == (want, label), (rule, ctx, sev, r)


def test_severity_guard_light():
    for rule, sev, want in [("warning", "normal", "warning"), ("critical", "normal", "warning"), ("critical", "warning", "warning"),
                            ("warning", "critical", "critical"), ("warning", "sensor_fault", "sensor_fault"), ("normal", "normal", "normal")]:
        ss = [S("S1", status=rule), S("S2", status="critical", context=True)]
        r = {"severity": sev}; G.severity_guard(r, ss); assert r["severity"] == want, (rule, sev, r)


def test_trend_only():
    mk = lambda v: [S("S1", "air_quality", "co2", flat(48, v), "warning", "gradual_increase")]
    r = {"severity": "normal"}; G.severity_guard(r, mk(800)); assert r["severity"] == "normal"
    r = {"severity": "normal"}; G.severity_guard(r, mk(1100)); assert r["severity"] == "warning"


def test_fast_rise_agent_fault():
    loc = "KH building, level 03, indoor air sensor 03"
    f = {"S1": dict(status="sensor_fault", pattern="step_increase")}
    mk = lambda other, pat: [S("S1", "air_quality", "temp", ramp(8, 25, 34.5), "critical", pat, node="SR-AQ-KH03-03", loc=loc),
                             S("S2", "air_quality", "co2", flat(8, 600), other, node="SR-AQ-KH03-04", loc=loc)]
    assert guards({"severity": "sensor_fault", "label": "sensor_fault"}, mk("warning", "step_increase"), f)["severity"] == "critical"
    assert guards({"severity": "sensor_fault", "label": "sensor_fault"}, mk("normal", "step_increase"), f)["severity"] == "sensor_fault"
    assert guards({"severity": "sensor_fault", "label": "sensor_fault"}, mk("warning", "erratic"), f)["severity"] == "sensor_fault"


def test_recovered_peak():
    ss = [S("S1", "air_quality", "co2", flat(30, 420) + [2170] + flat(6, 299), "sensor_fault", "spike", node="SR-AQ-KH03-03"),
          S("S2", "hvac", "ac_units_on", flat(37, 0), context=True, node="AC-KH03")]
    r = {"severity": "critical"}; G.severity_guard(r, ss); assert r["severity"] == "sensor_fault"
    ss[0]["xs"] = flat(30, 420) + [2170] + flat(6, 450); ss[0]["rule"]["status"] = "critical"
    r = {"severity": "critical"}; G.severity_guard(r, ss); assert r["severity"] == "warning"
    ss[0]["xs"] = flat(30, 420) + [2170, 2200]
    r = {"severity": "critical"}; assert G.severity_guard(r, ss) == "" and r["severity"] == "critical"


def test_corroborated_rise_strong():
    ss = [S("S1", "air_quality", "temp", ramp(8, 25, 34.5), "critical", node="SR-AQ-KH03-03", loc="KH building, level 03, room"),
          S("S2", "hvac", "room_temp", ramp(8, 24, 33.5), context=True, node="AC-KH03", loc="KH building, level 03")]
    r = {"severity": "sensor_fault", "label": "sensor_fault", "title": "Point sensor reading not credible"}
    G.context_fix(r, ss)
    assert (r["severity"], r["label"]) == ("critical", "hvac_or_thermal_issue"), r
    r = {"severity": "critical", "label": "weather_driven", "title": "pH sensor fault"}
    G.context_fix(r, ss); assert r["label"] == "weather_driven"
    assert G.agree_lines(ss)[0].startswith("AGREE: S1 temp and S2 room_temp are two independent temperature sensors in the same area (KH building, level 03)")


def test_check_report():
    r, e, _ = G.check_report('{"title":"x","severity":"normal","label":"weather_driven","needs_more_data":true,}')
    assert not e and r["label"] == "unknown"
    _, e, _ = G.check_report('{"title":"All normal","severity":"warning","label":"unknown"}')
    assert e == ["title says normal but severity is warning"]
    r, e, _ = G.check_report('{"title":"a } b","severity":"warning","label":"unknown"} {"x":1}')   # extractJSON: first balanced object
    assert not e and r["title"] == "a } b"


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); n += 1
    print("gopost: %d tests passed" % n)
