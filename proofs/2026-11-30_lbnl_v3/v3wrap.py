"""v3wrap.py (v3: + AC-KH05/room_temp = VAV discharge temp registered as a 2nd hvac room_temp sensor, both arms). v2 doc: v2wrap.py <script.py> [args]: run a v1 pipeline script with the V2_ADDENDUM arm applied in-process.
LBNL_ARM=A: campus cards (zero-shot), no patch. LBNL_ARM=B: + LBNL RTU cards (ext/work/lbnl_cards.json, per case source):
  - cards.existing_cards: temp_indoor / rh_indoor / power_load get the RTU-zone normal / warning / critical (agent CARD line + reasoner LIMITS)
  - pcore.rule_finding: status of zone temp / RH / RTU power / supply air from those limits (sensor_fault kept); supply-air text = RTU supply air
  - fmt_v4.card_for: supply air gets an RTU card on the reasoner card line (limits while cooling); pcase.assemble records source + compressor state
Go rules (cheap triggers) stay campus in both arms."""
import json, os, runpy, sys
ME = os.path.dirname(os.path.abspath(__file__)); Q = ME.rsplit("/proofs/", 1)[0]
PAPER = Q + "/proofs/2026-11-26_paper"
ARM = os.environ.get("LBNL_ARM", "A")
script = os.path.abspath(sys.argv[1]); sys.argv = [script] + sys.argv[2:]
sys.path.insert(0, PAPER); sys.path.insert(0, os.path.dirname(script))
import env_setup  # noqa: F401,E402
import pdata as _D, pcase as _P  # noqa: E402
_s = dict(_D.BY_KEY["AC-KH03/room_temp"], node="AC-KH05", key="AC-KH05/room_temp", location="KH building, level 03, AC units (zone VAV)")
if "AC-KH05/room_temp" not in _D.BY_KEY:
    _D.SENSORS.append(_s); _D.BY_KEY[_s["key"]] = _s
_pe = _P.place_env


def _place_env(cid):
    P = _pe(cid)
    fl = P.host["AC-KH03"]
    if not any(x["id"] == "AC-KH05/room_temp" for x in P.site["nodes"]):
        P._add_node({"id": "AC-KH05/room_temp", "kind": "sensor", "parent": fl, "device": "AC-KH05", "metric": "room_temp", "card": "", "dev_kind": "hvac"})
    P.host["AC-KH05"] = fl
    return P


_P.place_env = _place_env
if ARM == "B":
    import env_setup  # noqa: F401  (paths)
    import cards as CD, pcore as C, pcase as P
    K = json.load(open(ME + "/ext/work/lbnl_cards.json"))["cards"]
    KEYMAP = {("air_quality", "temp"): ("SR-AQ-KH03-03/temp", "temp_indoor", "RTU-served zone air temperature", "C"),
              ("air_quality", "rh"): ("SR-AQ-KH03-03/rh", "rh_indoor", "RTU-served zone relative humidity", "%"),
              ("power", "power_kw"): ("SR-EM-KH04-01/power_kw", "power_load", "rooftop unit (RTU) total electrical power", "kW"),
              ("hvac", "room_temp"): ("AC-KH03/room_temp", None, "RTU supply-air temperature (while cooling)", "C"),
              ("hvac", "ac_units_on"): ("AC-KH03/ac_units_on", None, "RTU compressor stages on", "stages")}
    CUR = {"src": "ornl", "ac_on": True}
    card_of = lambda role, metric: K.get(CUR["src"], {}).get(KEYMAP[(role, metric)][0]) if (role, metric) in KEYMAP else None
    _ex = CD.existing_cards

    def existing_cards():
        c = _ex()
        for (role, metric), (key, cid, q, unit) in KEYMAP.items():
            k = card_of(role, metric)
            if cid and k:
                c[cid] = dict(c[cid], quantity=q, context="LBNL rooftop unit site", normal=list(k["normal"]), warning=dict(k["warning"]), critical=dict(k["critical"]),
                              dynamics="fitted on this unit's fault-free days: mean %g, sd %g %s" % (k["mean"], k["sd"], unit),
                              cycle="values inside the normal band are normal for this unit", line_hint="follows the rooftop unit and outdoor air")
        return c
    CD.existing_cards = existing_cards
    import fmt_v4 as FM
    _cf = FM.card_for

    def card_for(role, metric, node, loc):          # reasoner one-line card: supply air gets an RTU card (campus hvac_unit = room temp, impossible <10)
        k = card_of(role, metric)
        if role == "hvac" and metric == "room_temp" and k:
            b = CD.existing_cards()["hvac_unit"]
            return dict(b, quantity=KEYMAP[(role, metric)][2], short="RTU supply air", normal=list(k["normal"]), warning=dict(k["warning"]), critical=dict(k["critical"]),
                        impossible={"below": -20, "above": 70}, line_hint="limits apply while the compressor runs")
        return _cf(role, metric, node, loc)
    FM.card_for = card_for
    _rf = C.rule_finding

    def rule_finding(role, metric, xs48, end):
        f = _rf(role, metric, xs48, end); k = card_of(role, metric)
        if not k or f["status"] == "sensor_fault" or metric == "ac_units_on":
            return f
        if role == "hvac" and not CUR["ac_on"]:
            return dict(f, observations=f["observations"] + ["Compressor off now: supply-air limits (cooling) not applicable [E1]"])
        x = float(xs48[-1]); w, c = k["warning"], k["critical"]
        st = "critical" if (x < c["low"] or x > c["high"]) else "warning" if (x < w["low"] or x > w["high"]) else "normal"
        f = dict(f, status=st)
        if role == "hvac" and metric == "room_temp":
            f["observations"] = ["RTU supply-air temperature %.1f C (normal %g-%g C while cooling) [E1,E4]" % (x, k["normal"][0], k["normal"][1])]
        return f
    C.rule_finding = rule_finding
    _as = P.assemble

    def assemble(case):
        CUR["src"] = case.get("source") or "ornl"; ac = (case.get("series") or {}).get("AC-KH03/ac_units_on")
        CUR["ac_on"] = True if not ac else ac[-1] >= 1
        return _as(case)
    P.assemble = assemble
    print("v3wrap: arm B patches on (cards md5 %s)" % json.load(open(ME + "/ext/work/lbnl_cards.json"))["md5"], flush=True)
else:
    print("v3wrap: arm A (campus cards, no patch)", flush=True)
runpy.run_path(script, run_name="__main__")
