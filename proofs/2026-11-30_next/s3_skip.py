"""step 3 (#8): the all-normal skip IS deployed (reason.go:1055 allNormal -> deterministic normal report, no reasoner;
fix1126_test.go). Here: the Go-faithful rule (Go rule statuses + recorded agent findings, flagged sensors only; context ignored)
applied to Set B + D (rerun records, full = Go post-processed) and F-injected (paper run records). Old = paper skip_rule.py simulation."""
import sys
from nx import *
from s2_triggers import go_triggers
A = asm()
R = [r for r in records() if r["id"] in A]
PF = [r for r in rj(PAPER + "/runs/full/records.jsonl") if r["set"] == "F" and r["id"] in A]
NORMAL = dict(label="normal_operation", severity="normal")


def old_skip(r):
    st = lambda a: ((a.get("finding") if a.get("valid") else None) or {}).get("status") or (a.get("rule") or {}).get("status")
    return all(st(a) == "normal" and (a.get("rule") or {}).get("status") == "normal" for a in r["agents"])


rows = []
for r in R + PF:
    full = r["arms"]["full"]["go"] if "arms" in r else r["full"]
    t = go_triggers(A[r["id"]]); sk = t["all_normal"]
    rows.append(dict(id=r["id"], set=r["set"], end=r["end"], gold=r["gold"], skip_go=sk, skip_old=old_skip(r), full=full, live=NORMAL if sk else full,
                     reasoner_s=(r["arms"]["full"].get("wall_s") if "arms" in r else r["reasoner"].get("wall_s")) or 0))
wj(OUT + "/s3_skip.jsonl", rows)
res = {}
for nm, sel in (("B", lambda x: x["set"] == "B"), ("D normal", lambda x: x["set"] == "D" and x["gold"]["severity"] == "normal"),
                ("D sensor_fault", lambda x: x["set"] == "D" and x["gold"]["severity"] == "sensor_fault"), ("F-injected", lambda x: x["set"] == "F")):
    rr = [x for x in rows if sel(x)]
    if not rr:
        continue
    cl = [cluster_of(x) for x in rr]; d = dict(n=len(rr), skip_go_pct=round(100 * sum(x["skip_go"] for x in rr) / len(rr), 1), skip_old_pct=round(100 * sum(x["skip_old"] for x in rr) / len(rr), 1),
                                             skip_go_vs_old_disagree=[x["id"] for x in rr if x["skip_go"] != x["skip_old"]])
    for arm in ("full", "live"):
        d[arm + "_both"] = ci([okr(x[arm], x["gold"]) for x in rr]); d[arm + "_both_cl"] = cci([okr(x[arm], x["gold"]) for x in rr], cl)
        d[arm + "_alarm"] = ci([SEVR.get(x[arm].get("severity"), 0) > 0 for x in rr]); d[arm + "_alarm_cl"] = cci([SEVR.get(x[arm].get("severity"), 0) > 0 for x in rr], cl)
        d[arm + "_missed_critical"] = sum(1 for x in rr if x["gold"]["severity"] == "critical" and x[arm].get("severity") != "critical")
    d["hidden_criticals"] = [x["id"] for x in rr if x["skip_go"] and x["gold"]["severity"] == "critical"]
    d["hidden_abnormal"] = [x["id"] for x in rr if x["skip_go"] and x["gold"]["severity"] != "normal"]
    d["reasoner_s_saved_per_case"] = round(sum(x["reasoner_s"] for x in rr if x["skip_go"]) / len(rr), 2)
    res[nm] = d
json.dump(res, open(OUT + "/s3_skip.json", "w"), indent=1)
for k, d in res.items():
    print(k, d["n"], "skip go/old", d["skip_go_pct"], d["skip_old_pct"], "alarm full->live", d["full_alarm"][0], d["live_alarm"][0], "both", d["full_both"][0], d["live_both"][0], "hidden crit", d["hidden_criticals"])
