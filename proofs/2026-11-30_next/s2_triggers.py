"""step 2 (#5): trigger inputs from the deployed Go rules (zz_paper_rules_test.go output) + recorded agent outputs; offline
trigger evaluation on the rerun records (B + D). Escalate -> full (Go post-processed); else cheap (strict Go isolatedReport)
and, second table, cheap_causal (step 1). Also: agreement with the old approximated inputs and trigger collinearity."""
import itertools, os, sys
import numpy as np
from nx import *
sys.path.insert(0, PAPER)
import pcore as PC
A = asm(); G = {}
for o in rj(OUT + "/gorules_out.jsonl"):
    G[(o["id"], o["ref"])] = o
R = [r for r in records() if r["id"] in A]
S1 = {x["id"]: x for x in rj(OUT + "/s1_cheap_fix.jsonl")} if os.path.exists(OUT + "/s1_cheap_fix.jsonl") else {}


def gorule(cid, s):
    g = G.get((cid, s["ref"]))
    if g is None or g.get("skipped"):
        return dict(s["rule"], informative=bool(PC.informative(s["rule"])), src="py")
    return dict(g, src="go")


def go_triggers(c):
    fl = [s for s in c["sensors"] if s["flagged"]]; ctx = [s for s in c["sensors"] if not s["flagged"]]
    rules = {s["ref"]: gorule(c["id"], s) for s in c["sensors"]}
    valid = [s for s in fl if s["llm"] and s["agent_valid"] and s["agent"]]
    fin = lambda s: s["agent"] if (s["llm"] and s["agent_valid"] and s["agent"]) else rules[s["ref"]]
    app_doms = {s["role"] for s in fl} | {s["role"] for s in ctx if rules[s["ref"]]["informative"]}
    return dict(n_dom_flagged=len({s["role"] for s in fl}), n_dom_app=len(app_doms),
                crit=any(rules[s["ref"]]["status"] == "critical" for s in fl) or any(s["agent"]["status"] == "critical" for s in valid),
                disagree=any(s["agent"]["status"] != rules[s["ref"]]["status"] for s in valid),
                all_normal=all(SEVR.get(rules[s["ref"]]["status"], 0) == 0 and SEVR.get(fin(s)["status"], 0) == 0 for s in fl),
                status_changed=sum(rules[s["ref"]]["status"] != s["rule"]["status"] for s in c["sensors"]),
                pattern_changed=sum(rules[s["ref"]].get("pattern") != s["rule"]["pattern"] for s in c["sensors"]), n_sensors=len(c["sensors"]))


def agent_s(r):
    return sum(((a.get("prompt_ms") or 0) + (a.get("predicted_ms") or 0)) for a in r["agents"]) / 1000.0


if __name__ == "__main__":
    T = {r["id"]: go_triggers(A[r["id"]]) for r in R}
    wj(OUT + "/s2_go_triggers.jsonl", [dict(id=k, **v) for k, v in T.items()])
    unc = lambda r: bool(r["triggers"]["agent_low_conf"] or r["triggers"]["agent_invalid"] or r["triggers"]["agent_asked_more"] or any(x in ("suspect", "fault") for x in r["triggers"]["agent_dq"]))
    base = {"domains>=2 (app, Go)": lambda r: T[r["id"]]["n_dom_app"] >= 2, "flagged domains>=2": lambda r: T[r["id"]]["n_dom_flagged"] >= 2,
            "any critical (Go)": lambda r: T[r["id"]]["crit"], "rules-vs-agent disagree (Go)": lambda r: T[r["id"]]["disagree"], "agent uncertain": unc,
            "site-tree links": lambda r: bool(r["triggers"]["site_linked"])}
    POL = dict(base)
    POL["domains>=2 OR disagree (Go)"] = lambda r: base["domains>=2 (app, Go)"](r) or base["rules-vs-agent disagree (Go)"](r)
    POL["flagged domains>=2 OR disagree (Go)"] = lambda r: base["flagged domains>=2"](r) or base["rules-vs-agent disagree (Go)"](r)
    POL["domains>=2 OR critical (Go)"] = lambda r: base["domains>=2 (app, Go)"](r) or base["any critical (Go)"](r)
    POL["critical OR disagree (Go)"] = lambda r: base["any critical (Go)"](r) or base["rules-vs-agent disagree (Go)"](r)
    POL["deployed: not all-normal (Go skip)"] = lambda r: not T[r["id"]]["all_normal"]
    POL["never (cheap)"] = lambda r: False
    POL["always (full)"] = lambda r: True
    cl = [cluster_of(r) for r in R]
    res = dict(n=len(R), tables={}, agreement_with_old={}, collinearity={}, input_changes={})
    for cheap_arm in ("cheap", "cheap_causal"):
        cheap = lambda r: r["arms"]["cheap"]["go"] if cheap_arm == "cheap" else S1[r["id"]]["cheap_causal"]
        full = lambda r: r["arms"]["full"]["go"]
        orc = [okr(full(r), r["gold"]) and not okr(cheap(r), r["gold"]) for r in R]
        P2 = dict(POL); P2["oracle"] = None; tab = {}
        for nm, pf in P2.items():
            esc = orc if pf is None else [bool(pf(r)) for r in R]
            ok = [okr(full(r) if e else cheap(r), r["gold"]) for r, e in zip(R, esc)]
            cost = np.mean([agent_s(r) + ((r["arms"]["full"].get("wall_s") or 0) if e else 0) for r, e in zip(R, esc)])
            tp = sum(e and o for e, o in zip(esc, orc))
            tab[nm] = dict(esc_rate=round(100 * np.mean(esc), 1), both=ci(ok), both_cl=cci(ok, cl), label=ci([okr(full(r) if e else cheap(r), r["gold"], "label") for r, e in zip(R, esc)])[0],
                           sev=ci([okr(full(r) if e else cheap(r), r["gold"], "sev") for r, e in zip(R, esc)])[0], host_s=round(float(cost), 2),
                           precision=round(tp / sum(esc), 3) if sum(esc) else None, recall=round(tp / max(1, sum(orc)), 3),
                           false_alarm_D=ci([SEVR.get((full(r) if e else cheap(r)).get("severity"), 0) > 0 for r, e in zip(R, esc) if r["set"] == "D" and r["gold"]["severity"] == "normal"])[0])
        res["tables"][cheap_arm] = tab
    old = {"domains>=2 (app, Go)": lambda r: r["triggers"]["n_domains_app"] >= 2, "any critical (Go)": lambda r: r["triggers"]["any_critical"],
           "rules-vs-agent disagree (Go)": lambda r: r["triggers"]["rule_agent_disagree"]}
    for k, of in old.items():
        a = [bool(base[k](r)) for r in R]; b = [bool(of(r)) for r in R]
        res["agreement_with_old"][k] = dict(agree_pct=round(100 * np.mean([x == y for x, y in zip(a, b)]), 1), new_rate=round(100 * np.mean(a), 1), old_rate=round(100 * np.mean(b), 1))
    for x, y in itertools.combinations(list(base), 2):
        a = np.array([bool(base[x](r)) for r in R], float); b = np.array([bool(base[y](r)) for r in R], float)
        phi = None if a.std() == 0 or b.std() == 0 else round(float(np.corrcoef(a, b)[0, 1]), 3)
        res["collinearity"]["%s | %s" % (x, y)] = dict(phi=phi, jaccard=round(float((a * b).sum() / max(1, ((a + b) > 0).sum())), 3), agree_pct=round(100 * float((a == b).mean()), 1))
    res["input_changes"] = dict(sensors=sum(t["n_sensors"] for t in T.values()), status_changed=sum(t["status_changed"] for t in T.values()), pattern_changed=sum(t["pattern_changed"] for t in T.values()))
    json.dump(res, open(OUT + "/s2_triggers.json", "w"), indent=1)
    print("inputs", res["input_changes"]); print("agree", res["agreement_with_old"])
    for nm, d in res["tables"]["cheap"].items():
        print("%-40s esc %5s both %s cl %s s %s" % (nm, d["esc_rate"], f(d["both"]), f(d["both_cl"]), d["host_s"]))
