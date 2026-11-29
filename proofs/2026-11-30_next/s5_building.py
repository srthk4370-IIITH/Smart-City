"""step 5 (ADDENDUM step 0): building split on existing records. Building of a case = the buildings of its flagged sensors
(node code: KH, KN, VN, GW, SB). Groups: holdout = every flagged sensor in KN/VN; train-side = every flagged sensor in KH/GW;
mixed = the rest. CAVEAT: models were trained on a TIME split that includes every building, so this is a by-building
breakdown of the same test windows, not a true building hold-out."""
import re
from nx import *
A = asm(); R = [r for r in records() if r["id"] in A]; S1 = {x["id"]: x for x in rj(OUT + "/s1_cheap_fix.jsonl")}
BLD = re.compile(r"(KH|KN|VN|GW|SB|AN)")


def bld(node):
    m = re.findall(r"-(?:GW-)?([A-Z]{2})\d", node)
    return "GW" if "-GW-" in node else (m[0] if m else node.split("-")[0])


def group(c):
    b = {bld(s["node"]) for s in c["sensors"] if s["flagged"]}
    return "holdout KN+VN" if b <= {"KN", "VN"} else ("KH+GW" if b <= {"KH", "GW"} else "mixed"), sorted(b)


rep = lambda r, a: S1[r["id"]][a] if a in ("cheap_fix", "cheap_causal") else (r["arms"].get(a) or {}).get("go")
res = {}
for st in ("B", "D", "B+D"):
    for g in ("holdout KN+VN", "KH+GW", "mixed"):
        rr = [r for r in R if (st == "B+D" or r["set"] == st) and group(A[r["id"]])[0] == g and r["id"] in S1]
        if not rr:
            continue
        cl = [cluster_of(r) for r in rr]; d = dict(n=len(rr), buildings=sorted({b for r in rr for b in group(A[r["id"]])[1]}))
        for a in ("cheap", "cheap_causal", "full", "m2"):
            for w in ("label", "sev", "both"):
                v = [okr(rep(r, a), r["gold"], w) for r in rr]; d["%s_%s" % (a, w)] = dict(case=ci(v), cluster=cci(v, cl))
        res["%s | %s" % (st, g)] = d
json.dump(dict(caveat=__doc__.split("CAVEAT: ")[1].replace("\n", " "), groups=res), open(OUT + "/s5_building.json", "w"), indent=1)
for k, d in res.items():
    print(k, d["n"], d["buildings"], "full both", f(d["full_both"]["case"]), "cheap", d["cheap_both"]["case"][0], "m2", d["m2_both"]["case"][0])
