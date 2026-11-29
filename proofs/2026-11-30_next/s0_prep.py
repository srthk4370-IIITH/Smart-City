"""step 0 prep: assemble every rerun case (B, D) + paper F-injected with the paper pipeline -> work/cases_asm.jsonl
(per sensor: ref/key/role/metric/node/flagged/xs48/python rule/agent finding) and work/gorules_in.jsonl for the Go rules test."""
import sys, os
from nx import *
sys.path.insert(0, PAPER); sys.path.insert(0, RERUN)
import pdata as D
D.PAPER = os.environ.get("S0_PAPER") or RERUN       # SDH: the ext work dir (sets/ + runs/<tag>)
TAG = os.environ.get("S0_TAG") or "main"
sys.argv = ["run_case.py", "--tag", TAG, "--sets", "B,D"]
import run_case as RC
import pcase as P


def findings_of(run):
    wins = {o["wid"]: o for o in rj(run + "/agent_in.jsonl")}
    return {o["id"]: RC.C.agent_finding(o["text"], wins.get(o["id"], {}).get("role", "")) for o in rj(run + "/agent_out.jsonl")}


cases = RC.load_cases()                      # rerun runs/main/cases_selected.json (B 211 + D 65)
fr = findings_of(D.PAPER + "/runs/" + TAG)
Fc = [] if os.environ.get("S0_PAPER") else [c for c in rj(PAPER + "/sets/F.jsonl") if c["kind"] != "natural" and (c.get("gold") or {}).get("label")]
fp = findings_of(PAPER + "/runs/full")
todo = [(c, fr) for c in cases] + [(c, fp) for c in Fc]
if SMOKE:
    todo = todo[:3]
rows, gin = [], []
for c, fnd in todo:
    a = P.assemble(c); ss = []
    for s in a["sensors"]:
        sd = s["sdef"]; fi, ok = fnd.get("%s:%s" % (c["id"], s["ref"]), (None, False)) if (s["flagged"] and s["prompt"]) else (None, False)
        ss.append(dict(ref=s["ref"], key=sd["key"], role=sd["role"], metric=sd["metric"], node=sd["node"], flagged=s["flagged"], llm=bool(s["flagged"] and s["prompt"]),
                       xs=[float(x) for x in s["hist"][-48:]], end=c["end"], rule={k: s["rule"].get(k) for k in ("pattern", "status", "likely_cause", "confidence")},
                       agent=None if fi is None else {k: fi.get(k) for k in ("pattern", "status", "likely_cause", "confidence")}, agent_valid=bool(ok)))
    rows.append(dict(id=c["id"], set=c["set"], kind=c["kind"], family=c["family"], stratum=c.get("stratum"), end=c["end"], gold=c.get("gold"), flagged=c["flagged"], sensors=ss))
    gin.append(dict(id=c["id"], sensors=[dict(ref=s["ref"], role=s["role"], metric=s["metric"], node=s["node"], xs=s["xs"], end=s["end"]) for s in ss]))
wj(OUT + "/cases_asm.jsonl", rows); wj(OUT + "/gorules_in.jsonl", gin)
print("prep:", len(rows), "cases ->", OUT)
