"""Paired exact McNemar, missed criticals full vs cheap (Go post-processing), plus causal-cheap both-correct on the 153 original Set B.
Reads 2026-11-29_rerun/runs/main/records.jsonl and work/s1_cheap_fix.jsonl. Writes s8_crit_mcnemar.json."""
import json, os
from math import comb
H = os.path.dirname(os.path.abspath(__file__)); R = H + "/../2026-11-29_rerun/runs/main/records.jsonl"
recs = [json.loads(l) for l in open(R)]
def pexact(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)
def miss(r, a): return (r["arms"][a]["go"] or {}).get("severity") != "critical"
out = {}
for nm, sel in (("B old 153", lambda r: not r.get("added")), ("B all 211", lambda r: True)):
    crit = [r for r in recs if r["set"] == "B" and r["gold"]["severity"] == "critical" and sel(r)]
    f = [miss(r, "full") for r in crit]; c = [miss(r, "cheap") for r in crit]
    b = sum(1 for x, y in zip(f, c) if x and not y); cc = sum(1 for x, y in zip(f, c) if y and not x)
    out[nm] = dict(n_critical=len(crit), full_missed=sum(f), cheap_missed=sum(c), full_missed_only=b, cheap_missed_only=cc, p_exact=round(pexact(b, cc), 4))
old = {r["id"] for r in recs if r["set"] == "B" and not r.get("added")}
rows = [json.loads(l) for l in open(H + "/work/s1_cheap_fix.jsonl")]
ok = lambda x, g: x["label"] == g["label"] and x["severity"] == g["severity"]
o = [x for x in rows if x["id"] in old]
cb = sum(ok(x["cheap_causal"], x["gold"]) for x in o); fb = sum(ok(x["full"], x["gold"]) for x in o)
b = sum(ok(x["full"], x["gold"]) and not ok(x["cheap_causal"], x["gold"]) for x in o); c = sum(ok(x["cheap_causal"], x["gold"]) and not ok(x["full"], x["gold"]) for x in o)
out["causal_cheap_153"] = dict(n=len(o), causal_both_pct=round(100 * cb / len(o), 1), full_both_pct=round(100 * fb / len(o), 1), b=b, c=c, p_exact=round(pexact(b, c), 4), posthoc=True)
json.dump(out, open(H + "/s8_crit_mcnemar.json", "w"), indent=1); print(json.dumps(out))
