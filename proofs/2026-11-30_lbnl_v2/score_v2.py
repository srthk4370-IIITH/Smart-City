"""score_v2.py <tag> (v2 copy of 2026-11-30_lbnl/lbnl_score.py + V2_ADDENDUM subsets: fault_visible / hidden / per sensor group, cards md5).
lbnl_score.py <tag>: ADDENDUM step 3 scoring vs the FROZEN label map (gold copied into sets at adapt time; md5 re-checked here).
Arms: cheap (rules/agents, Go port), cheap_causal, full (agents + reasoner, Go post-process), m2 (Mode 2-fair). Reports label / severity /
both (strict), lenient label (alt_labels), missed-critical, false alarm on fault-free (D), format validity separately, McNemar full vs
cheap (and m2 vs cheap), cluster bootstrap by fault scenario (file), routing (Go triggers, escalation domains>=2), host cost.
Needs NX_OUT = ext/work/runs/<tag> holding cases_asm.jsonl + gorules_out.jsonl (s0_prep + s2_go of 2026-11-30_next)."""
import collections, hashlib, json, os, sys
ME = os.path.dirname(os.path.abspath(__file__)); NEXT = ME.rsplit("/proofs/", 1)[0] + "/proofs/2026-11-30_next"
sys.path.insert(0, NEXT)
from nx import *            # noqa
import s2_triggers as S2    # noqa
from s1_cheap import multi_label  # noqa
tag = sys.argv[1]; W = ME + "/ext/work"; RUNX = W + "/runs/" + tag
fz = open(ME + "/FROZEN.txt").read(); lm5 = hashlib.md5(open(ME + "/label_map.json", "rb").read()).hexdigest()
assert lm5 in fz, "label_map.json changed after freeze"
G = {}
for s in "BD":
    for c in rj(W + "/sets/%s.jsonl" % s):
        G[c["id"]] = c
R = [r for r in rj(RUNX + "/records.jsonl") if r["id"] in G and r["id"] in S2.A]
T = {r["id"]: S2.go_triggers(S2.A[r["id"]]) for r in R}
lab = lambda x: (x or {}).get("label"); sev = lambda x: (x or {}).get("severity")
ARMS = {"cheap": lambda r: r["arms"]["cheap"]["go"], "cheap_causal": lambda r: dict(r["arms"]["cheap"]["go"], label=multi_label(S2.A[r["id"]]["sensors"], causal=True)),
        "full": lambda r: (r["arms"].get("full") or {}).get("go"), "m2": lambda r: (r["arms"].get("m2") or {}).get("go"),
        "full_raw": lambda r: (r["arms"].get("full") or {}).get("raw"), "m2_raw": lambda r: (r["arms"].get("m2") or {}).get("raw")}
F = [r for r in R if G[r["id"]]["set"] == "B"]; N = [r for r in R if G[r["id"]]["set"] == "D"]
cl = [G[r["id"]]["scenario"] for r in F]
g = lambda r: G[r["id"]]["gold"]
res = dict(tag=tag, label_map_md5=lm5, thresholds_md5=json.load(open(W + "/lbnl_thresholds.json"))["md5"], n_fault=len(F), n_neg=len(N),
           n_scenarios=len(set(cl)), forced_flag_pct=round(100 * sum(G[r["id"]]["forced_flag"] for r in R) / max(1, len(R)), 1), arms={}, mcnemar={}, routing={}, by_family={})
hit = {}
for a, fn in ARMS.items():
    L_ = [lab(fn(r)) == g(r)["label"] for r in F]; S_ = [sev(fn(r)) == g(r)["severity"] for r in F]; B_ = [x and y for x, y in zip(L_, S_)]
    LL = [lab(fn(r)) == g(r)["label"] or lab(fn(r)) in g(r)["alt_labels"] for r in F]
    crit = [r for r in F if g(r)["severity"] == "critical"]
    hit[a] = dict(label=L_, sev=S_, both=B_)
    res["arms"][a] = dict(label=cci(L_, cl), severity=cci(S_, cl), both=cci(B_, cl), label_lenient=cci(LL, cl),
                          fault_not_normal=cci([sev(fn(r)) not in (None, "normal") for r in F], cl),
                          missed_critical=sum(1 for r in crit if sev(fn(r)) != "critical"), n_critical=len(crit),
                          false_alarm_neg=ci([sev(fn(r)) not in (None, "normal") for r in N]), neg_label_normal=ci([lab(fn(r)) == "normal_operation" for r in N]),
                          severity_dist=dict(collections.Counter(sev(fn(r)) for r in F)), label_dist=dict(collections.Counter(lab(fn(r)) for r in F).most_common(6)))
LABELS = {"ventilation_issue", "hvac_or_thermal_issue", "occupancy_driven_load", "air_pollution_event", "water_leak_or_overuse", "water_supply_issue",
          "water_quality_issue", "power_load_anomaly", "power_quality_issue", "weather_driven", "sensor_fault", "normal_operation", "unknown"}
res["format"] = {a: dict(valid_raw=ci([(r["arms"].get(a) or {}).get("valid_raw") for r in R]), valid_go=ci([(r["arms"].get(a) or {}).get("valid_go") for r in R]),
                         oov_or_missing_label=ci([lab((r["arms"].get(a) or {}).get("go")) not in LABELS for r in R])) for a in ("full", "m2")}
res["format"]["agents_valid"] = ci([x["valid"] for r in R for x in r.get("agents") or []])
for x, y in (("full", "cheap"), ("m2", "cheap"), ("full", "m2"), ("full", "cheap_causal")):
    res["mcnemar"]["%s vs %s" % (x, y)] = {m: mcnemar(hit[x][m], hit[y][m]) for m in ("sev", "both", "label")}
    res["mcnemar"]["%s vs %s" % (x, y)]["delta_pp"] = {m: round(100 * (sum(hit[x][m]) - sum(hit[y][m])) / max(1, len(F)), 1) for m in ("sev", "both", "label")}
pct = lambda v: round(100 * sum(bool(x) for x in v) / len(v), 1) if v else None
res["routing"] = {"domains>=2 (app, Go)": pct([T[r["id"]]["n_dom_app"] >= 2 for r in R]), "any critical (Go)": pct([T[r["id"]]["crit"] for r in R]),
                  "rules-vs-agent disagree (Go)": pct([T[r["id"]]["disagree"] for r in R]), "Go all-normal skip": pct([T[r["id"]]["all_normal"] for r in R]),
                  "n_domains_app": dict(collections.Counter(T[r["id"]]["n_dom_app"] for r in R))}
ag = [S2.agent_s(r) for r in R]
res["cost_s"] = dict(cheap_agents=round(sum(ag) / max(1, len(ag)), 2), full=round(sum(a + ((r["arms"].get("full") or {}).get("wall_s") or 0) for a, r in zip(ag, R)) / max(1, len(R)), 2),
                     m2=round(sum(((r["arms"].get("m2") or {}).get("wall_s") or 0) for r in R) / max(1, len(R)), 2))
for fam in sorted({G[r["id"]]["family"] for r in F}):
    ix = [i for i, r in enumerate(F) if G[r["id"]]["family"] == fam]
    res["by_family"][fam] = {a: dict(n=len(ix), both=pct([hit[a]["both"][i] for i in ix]), sev=pct([hit[a]["sev"][i] for i in ix]), label=pct([hit[a]["label"][i] for i in ix])) for a in ("cheap", "full", "m2")}


def sub(Fs):
    cl_ = [G[r["id"]]["scenario"] for r in Fs]; o = dict(n=len(Fs), n_scenarios=len(set(cl_)), arms={})
    if not Fs:
        return o
    hh = {}
    for a, fn in ARMS.items():
        L_ = [lab(fn(r)) == g(r)["label"] for r in Fs]; S_ = [sev(fn(r)) == g(r)["severity"] for r in Fs]; B_ = [x and y for x, y in zip(L_, S_)]
        crit = [r for r in Fs if g(r)["severity"] == "critical"]; hh[a] = dict(label=L_, sev=S_, both=B_)
        o["arms"][a] = dict(label=cci(L_, cl_), severity=cci(S_, cl_), both=cci(B_, cl_), fault_not_normal=cci([sev(fn(r)) not in (None, "normal") for r in Fs], cl_),
                            missed_critical=sum(1 for r in crit if sev(fn(r)) != "critical"), n_critical=len(crit))
    o["mcnemar_full_vs_cheap"] = {m: mcnemar(hh["full"][m], hh["cheap"][m]) for m in ("sev", "both", "label")}
    return o


res["visible"] = sub([r for r in F if G[r["id"]].get("fault_visible")])
res["hidden"] = sub([r for r in F if not G[r["id"]].get("fault_visible")])
res["by_group"] = {gr: sub([r for r in F if G[r["id"]].get("group") == gr]) for gr in sorted({G[r["id"]].get("group") for r in F})}
res["neg_by_visible"] = {str(v): {a: ci([sev(fn(r)) not in (None, "normal") for r in N if bool(G[r["id"]].get("fault_visible")) == v]) for a, fn in ARMS.items()} for v in (True, False)}
res["cards_md5"] = json.load(open(W + "/lbnl_cards.json"))["md5"]; res["arm"] = os.environ.get("LBNL_ARM", "A")
json.dump(res, open(RUNX + "/lbnl_scores.json", "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("n_fault", "n_neg", "n_scenarios", "mcnemar")}, default=str)[:2000])
