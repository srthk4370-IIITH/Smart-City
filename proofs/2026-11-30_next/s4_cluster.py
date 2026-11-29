"""step 4 (#9): case bootstrap vs cluster bootstrap (resample source windows = window end time) for the rerun main tables
(B per stratum, D), every arm (Go post-processed) + step-1 cheap arms. Step-2/3 tables carry their own _cl CIs."""
from nx import *
R = records(); S1 = {x["id"]: x for x in rj(OUT + "/s1_cheap_fix.jsonl")}
ARMS = ["cheap", "cheap_x", "full", "full_lb", "m2", "cheap_fix", "cheap_causal"]


def rep(r, a):
    return S1[r["id"]][a] if a in ("cheap_fix", "cheap_causal") else ((r["arms"].get(a) or {}).get("go"))


G = [("B 2", lambda r: r["set"] == "B" and r["stratum"] == "2"), ("B 3-4", lambda r: r["set"] == "B" and r["stratum"] == "3-4"), ("B 5+", lambda r: r["set"] == "B" and r["stratum"] == "5+"),
     ("B all", lambda r: r["set"] == "B"), ("D", lambda r: r["set"] == "D")]
res = {}
for nm, sel in G:
    rr = [r for r in R if sel(r) and r["id"] in S1]
    if not rr:
        continue
    cl = [cluster_of(r) for r in rr]; d = dict(n=len(rr), clusters=len(set(cl)))
    for a in ARMS:
        for w in ("label", "sev", "both"):
            v = [okr(rep(r, a), r["gold"], w) for r in rr]
            d["%s_%s" % (a, w)] = dict(case=ci(v), cluster=cci(v, cl))
    res[nm] = d
json.dump(res, open(OUT + "/s4_cluster.json", "w"), indent=1)
for nm, d in res.items():
    print(nm, d["n"], "clusters", d["clusters"], "full both", f(d["full_both"]["case"]), "->cl", f(d["full_both"]["cluster"]), "| cheap_causal", f(d["cheap_causal_both"]["cluster"]))
