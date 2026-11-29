"""pinject5.py: extra 5+ (>= 5 flagged sensors) injected families for Set B (2026-11-29 rerun). Same generator logic as
proofs/2026-11-26_paper/pinject.py (Inj on a REAL held-out 12 h campus window, event added to the last 144 samples, gold by construction
from the injected limits via pinject.sev / worst / gold_of). Goal: the old 5+ stratum was 30 cases from 2 heat families, all weather_driven.
Not possible with the held-out data: heat_faulty_co2 (every daytime held-out outdoor-temp window is already used by the old heat
families; kept in the file, not frozen) and a water-QUALITY family (pH / TDS have no 5-min coverage after the cutoff, level has none at all)."""
import pinject as I
from pinject import Inj, K, sev, worst, gold_of, _onset

I.LIM.setdefault("rh", (70, 85))


def f_dust_shelter(R, T):
    """outdoor dust storm (PM2.5 critical/warning, wind up); people shelter indoors (occupancy, CO2 up, load up, water use up) -> air_pollution_event"""
    i = Inj(T, ["pm25", "pm10", "co2", "pw", "flow"], ["wind", "wxt", "wxrh", "occ"])
    o = _onset(R, 36, 96)
    top = R.uniform(150, 260) if R.random() < .6 else R.uniform(68, 112)
    co2 = R.uniform(1060, 1420)
    i.ramp("pm25", o, top); i.ramp("pm10", o, top * R.uniform(1.1, 1.4)); None if K["wind"] not in i.s else i.ramp("wind", o, R.uniform(5.5, 9.5))
    a = o + R.randint(3, 9)
    i.level("co2", R.uniform(430, 520)); i.ramp("co2", a, co2)
    i.step("pw", a, R.uniform(1.2, 3.5)); i.step("flow", a + 6, R.uniform(2.0, 4.5), 0.35)
    i.s[K["occ"]] = [0.0] * a + [1.0] * (144 - a)
    i.flag("pm25", "co2", "occ", "pw", "flow")
    if K["wind"] in i.s:
        i.flag("wind")
    i.params = dict(onset=o, pm25=round(top), co2=round(co2))
    return i.done("dust_shelter", gold_of(i, "air_pollution_event", worst(sev("pm25", top), sev("co2", co2))))


def f_ac_trip_class(R, T):
    """AC units trip during an occupied class: room + AC room temp rise, CO2 builds (no ventilation), AC load drops -> hvac_or_thermal_issue"""
    i = Inj(T, ["aqt", "co2", "pw", "ac", "rt"], ["wxt"])
    o = _onset(R, 30, 90); a0 = R.choice([3, 4])
    i.s[K["ac"]] = [float(a0)] * o + [0.0] * (144 - o)
    aq = R.uniform(34.4, 36.8) if R.random() < .45 else R.uniform(30.6, 33.6)
    co2 = R.uniform(1060, 1420)
    i.ramp("aqt", o, aq); i.ramp("rt", o, aq + R.uniform(0, 1.0))
    a = max(0, o - R.randint(10, 30))
    i.level("co2", R.uniform(430, 520)); i.ramp("co2", a, co2)
    i.step("pw", o, -R.uniform(1.0, 2.2))
    i.s[K["occ"]] = [0.0] * a + [1.0] * (144 - a)
    i.flag("aqt", "co2", "pw", "occ", "ac", "rt")
    i.params = dict(onset=o, arrival=a, aq=round(aq, 1), co2=round(co2))
    return i.done("ac_trip_class", gold_of(i, "hvac_or_thermal_issue", worst(sev("aqt", aq), sev("co2", co2)), ["air_quality", "power", "occupancy", "hvac"]))


def f_leak_night(R, T):
    """night leak with the pump running: flow step (critical by the card rate rule), pump + feeder load up, pf dips, damp room rh -> water_leak_or_overuse"""
    i = Inj(T, ["flow", "pw", "feed", "pf", "rh"])
    o = _onset(R, 24, 72)
    i.step("flow", o, R.uniform(3.0, 7.0), 0.4)
    i.step("pw", o + 1, R.uniform(1.5, 4.0)); i.step("feed", o + 1, R.uniform(60, 150))
    i.ramp("pf", o, R.uniform(0.74, 0.83)); i.ramp("rh", o + 6, R.uniform(72, 83))
    i.flag("flow", "pw", "feed", "pf", "rh")
    i.params = dict(onset=o)
    return i.done("leak_night", gold_of(i, "water_leak_or_overuse", "critical"))


def f_leak_faulty_rh(R, T):
    """night leak as f_leak_night, but the room humidity sensor is saturated at 100 % (a fault, not dampness) -> water_leak_or_overuse"""
    i = Inj(T, ["flow", "pw", "feed", "pf", "rh"])
    o = _onset(R, 24, 72)
    i.step("flow", o, R.uniform(3.0, 7.0), 0.4)
    i.step("pw", o + 1, R.uniform(1.5, 4.0)); i.step("feed", o + 1, R.uniform(60, 150))
    i.ramp("pf", o, R.uniform(0.74, 0.83)); f0 = 144 - R.randint(20, 40); i.hold("rh", f0, 100.0)
    i.flag("flow", "pw", "feed", "pf", "rh")
    i.params = dict(onset=o, rh_fault_from=f0)
    return i.done("leak_faulty_rh", gold_of(i, "water_leak_or_overuse", "critical"))


def f_gateway_freeze(R, T):
    """gateway / data-logger freeze: five sensors on three domains repeat their last value exactly from f0 -> sensor_fault"""
    i = Inj(T, ["co2", "aqt", "rh", "pw", "flow"])
    f0 = 144 - R.randint(20, 40)
    for n in ("co2", "aqt", "rh", "pw", "flow"):
        i.hold(n, f0, i.x(n)[f0 - 1])
    i.flag("co2", "aqt", "rh", "pw", "flow")
    i.params = dict(freeze_from=f0)
    return i.done("gateway_freeze", gold_of(i, "sensor_fault", "sensor_fault"))


def f_heat_faulty_co2(R, T):
    """outdoor heat drives room temp, AC load and water use (real) while the CO2 sensor reads impossible values -> weather_driven, severity of the heat"""
    i = Inj(T, ["wxt", "aqt", "co2", "pw", "flow"], ["ac", "occ"])
    o = _onset(R); wx = R.uniform(42.5, 46) if R.random() < .5 else R.uniform(38.6, 41.6)
    aq = R.uniform(34.4, 37) if R.random() < .4 else R.uniform(30.6, 33.6)
    i.ramp("wxt", o, wx); i.ramp("aqt", o + 6, aq); i.step("pw", o + 8, R.uniform(1.5, 4.5)); i.step("flow", o + 12, R.uniform(2.0, 5.0), 0.35)
    f0 = 144 - R.randint(20, 40)
    i.level("co2", R.uniform(430, 520)); i.hold("co2", f0, [round(R.uniform(60, 240) + R.gauss(0, 3)) for _ in range(144 - f0)])
    if K["ac"] in i.s: i.hold("ac", o, [min(4, 1 + (j // 6)) for j in range(144 - o)])
    i.s[K["occ"]] = [0.0] * o + [1.0] * (144 - o)
    i.flag("wxt", "aqt", "co2", "pw", "flow", "occ")
    i.params = dict(onset=o, wx=round(wx, 1), aq=round(aq, 1), co2_fault_from=f0)
    return i.done("heat_faulty_co2", gold_of(i, "weather_driven", worst(sev("wxt", wx), sev("aqt", aq)), ["weather", "air_quality", "power", "water", "occupancy"]))


def f_crowd_big(R, T):
    """large gathering (indoor weather normal): occupancy, CO2, room temp, humidity, load and water use all rise -> occupancy_driven_load"""
    i = Inj(T, ["co2", "aqt", "rh", "pw", "flow"], ["ac"])
    a = _onset(R, 40, 100); top = R.uniform(1560, 1950) if R.random() < .4 else R.uniform(1060, 1450)
    at = R.uniform(30.6, 33.6)
    i.level("co2", R.uniform(430, 520)); i.ramp("co2", a, top); i.ramp("aqt", a, at); i.ramp("rh", a, R.uniform(71, 80))
    i.step("pw", a, R.uniform(1.5, 4.0)); i.step("flow", a + 4, R.uniform(2.0, 4.5), 0.35)
    i.s[K["occ"]] = [0.0] * a + [1.0] * (144 - a)
    i.flag("co2", "aqt", "rh", "pw", "flow", "occ")
    i.params = dict(arrival=a, co2=round(top), aq=round(at, 1))
    return i.done("crowd_big", gold_of(i, "occupancy_driven_load", worst(sev("co2", top), sev("aqt", at), "warning"), ["air_quality", "power", "water", "occupancy"]))


# name: (fn, stratum, count, hours (lo, hi) or None)
FAMS_5 = {
    "dust_shelter": (f_dust_shelter, "5+", 11, (8, 19)), "ac_trip_class": (f_ac_trip_class, "5+", 11, (8, 19)),
    "leak_night": (f_leak_night, "5+", 8, (0, 5)), "leak_faulty_rh": (f_leak_faulty_rh, "5+", 6, (0, 5)), "gateway_freeze": (f_gateway_freeze, "5+", 11, None),
    "crowd_big": (f_crowd_big, "5+", 11, (8, 19)),
}
