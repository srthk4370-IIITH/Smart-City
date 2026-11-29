"""ext_analyze.py <tag>: SDH unscored routing (ADDENDUM step 4). NX_OUT = ext/sdh/work/runs/<tag> must hold cases_asm.jsonl +
gorules_out.jsonl (s0_prep + s2_go). Reports: domain counts, trigger rates (python + Go inputs), escalation rate (domains>=2),
cheap vs full / m2 discordance, host cost, valid/format rate. No accuracy claim (no labels)."""
import collections, os, sys
import numpy as np
from nx import *
import s2_triggers as S2
from s1_cheap import multi_label
tag = sys.argv[1]; RUNX = HERE + "/ext/sdh/work/runs/" + tag
R = [r for r in rj(RUNX + "/records.jsonl") if r["id"] in S2.A]
pct = lambda v: round(100 * float(np.mean([bool(x) for x in v])), 1) if len(v) else None
lab = lambda x: (x or {}).get("label"); sev = lambda x: (x or {}).get("severity")
T = {r["id"]: S2.go_triggers(S2.A[r["id"]]) for r in R}
unc = lambda r: bool(r["triggers"]["agent_low_conf"] or r["triggers"]["agent_invalid"] or r["triggers"]["agent_asked_more"] or any(x in ("suspect", "fault") for x in r["triggers"]["agent_dq"]))
cl = lambda r: dict(r["arms"]["cheap"]["go"], label=multi_label(S2.A[r["id"]]["sensors"], causal=True))
res = dict(n=len(R), rooms=len({r["family"] for r in R}),
           n_domains_flagged=dict(collections.Counter(r["triggers"]["n_domains_flagged"] for r in R)), n_domains_app_go=dict(collections.Counter(T[r["id"]]["n_dom_app"] for r in R)),
           trigger_rate_pct={"domains>=2 (app, Go)": pct([T[r["id"]]["n_dom_app"] >= 2 for r in R]), "domains>=2 (app, python)": pct([r["triggers"]["n_domains_app"] >= 2 for r in R]),
                             "flagged domains>=2": pct([r["triggers"]["n_domains_flagged"] >= 2 for r in R]), "any critical (Go)": pct([T[r["id"]]["crit"] for r in R]),
                             "rules-vs-agent disagree (Go)": pct([T[r["id"]]["disagree"] for r in R]), "agent uncertain": pct([unc(r) for r in R]), "site-tree links (campus tree)": pct([r["triggers"]["site_linked"] for r in R]),
                             "domains>=2 OR disagree (Go)": pct([T[r["id"]]["n_dom_app"] >= 2 or T[r["id"]]["disagree"] for r in R]), "Go all-normal skip": pct([T[r["id"]]["all_normal"] for r in R])},
           escalation_rate_domains2_pct=pct([T[r["id"]]["n_dom_app"] >= 2 for r in R]), discordance_pct={}, severity_dist={}, label_dist={}, cost_s={}, valid_pct={})
for a, g in (("cheap", lambda r: r["arms"]["cheap"]["go"]), ("cheap_causal", cl), ("full", lambda r: (r["arms"].get("full") or {}).get("go")), ("m2", lambda r: (r["arms"].get("m2") or {}).get("go"))):
    res["severity_dist"][a] = dict(collections.Counter(sev(g(r)) for r in R)); res["label_dist"][a] = dict(collections.Counter(lab(g(r)) for r in R).most_common(6))
full = lambda r: (r["arms"].get("full") or {}).get("go")
for a, g in (("cheap", lambda r: r["arms"]["cheap"]["go"]), ("cheap_causal", cl), ("m2", lambda r: (r["arms"].get("m2") or {}).get("go"))):
    res["discordance_pct"]["%s vs full" % a] = dict(label_or_sev=pct([lab(g(r)) != lab(full(r)) or sev(g(r)) != sev(full(r)) for r in R]), label=pct([lab(g(r)) != lab(full(r)) for r in R]), sev=pct([sev(g(r)) != sev(full(r)) for r in R]))
ag = [S2.agent_s(r) for r in R]
res["cost_s"] = dict(cheap_agents=round(float(np.mean(ag)), 2), full=round(float(np.mean([a + ((r["arms"].get("full") or {}).get("wall_s") or 0) for a, r in zip(ag, R)])), 2),
                     m2=round(float(np.mean([((r["arms"].get("m2") or {}).get("wall_s") or 0) for r in R])), 2),
                     policy_domains2=round(float(np.mean([a + (((r["arms"].get("full") or {}).get("wall_s") or 0) if T[r["id"]]["n_dom_app"] >= 2 else 0) for a, r in zip(ag, R)])), 2))
for a in ("full", "m2"):
    res["valid_pct"][a] = dict(raw=pct([(r["arms"].get(a) or {}).get("valid_raw") for r in R]), go=pct([(r["arms"].get(a) or {}).get("valid_go") for r in R]))
res["valid_pct"]["agents"] = pct([x["valid"] for r in R for x in r["agents"]])
json.dump(res, open(RUNX + "/sdh_routing.json", "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("n", "escalation_rate_domains2_pct", "discordance_pct", "cost_s", "valid_pct")}, default=str))
