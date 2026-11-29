"""lbnl_results.py <tag>: ADDENDUM step 5 -> RESULTS.md + results.json. Table IIIT-H (campus, proofs/2026-11-29_rerun/current_numbers.json
'B all' + setD, McNemar from mcnemar_go) / LBNL (zero-shot, this run) / SDH (zero-shot, unscored, proofs/2026-11-30_next/results.json step6_sdh)."""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__)); Q = ME.rsplit("/proofs/", 1)[0] if "/proofs/" in ME else ME.rsplit("\\proofs\\", 1)[0]
tag = sys.argv[1]
L = json.load(open(ME + "/ext/work/runs/%s/lbnl_scores.json" % tag))
C = json.load(open(Q + "/proofs/2026-11-29_rerun/current_numbers.json"))
S = json.load(open(Q + "/proofs/2026-11-30_next/results.json"))["step6_sdh"]
CB, CD = C["setB"]["B all"], C["setD"]
f = lambda t: "-" if not t or t[0] is None else "%s [%s, %s]" % tuple(t[:3])
cm = lambda k: C["mcnemar_go"].get("B all|full vs cheap|%s" % k) or C["mcnemar_go"].get("B all|full vs cheap|both")
mc = L["mcnemar"]["full vs cheap"]
rows = []
for m, lbl in (("severity", "severity acc"), ("label", "label acc"), ("both", "label+severity")):
    for a in ("cheap", "full", "m2"):
        rows.append(("%s, %s" % (lbl, a), f(CB.get(a, {}).get(m)), f(L["arms"][a][m]), "unscored"))
km = {"severity": "sev", "label": "label", "both": "both"}
rows.append(("cheap->full delta, severity (pp)", "%.1f" % (CB["full"]["severity"][0] - CB["cheap"]["severity"][0]), "%s (McNemar p=%s)" % (mc["delta_pp"]["sev"], mc["sev"]["p"]), "unscored"))
rows.append(("cheap->full delta, both (pp)", "%.1f (McNemar %s)" % (CB["full"]["both"][0] - CB["cheap"]["both"][0], json.dumps(cm("both"))), "%s (McNemar p=%s)" % (mc["delta_pp"]["both"], mc["both"]["p"]), "unscored"))
rows.append(("missed critical, full", "%s/%s" % tuple(CB["full"]["missed_critical"]), "%s/%s" % (L["arms"]["full"]["missed_critical"], L["arms"]["full"]["n_critical"]), "unscored"))
rows.append(("missed critical, cheap", "%s/%s" % tuple(CB["cheap"]["missed_critical"]), "%s/%s" % (L["arms"]["cheap"]["missed_critical"], L["arms"]["cheap"]["n_critical"]), "unscored"))
rows.append(("false alarm on fault-free, full", "%s/%s (setD normal)" % tuple(CD["full"]["false_alarm"][:2]), f(L["arms"]["full"]["false_alarm_neg"]), "unscored"))
rows.append(("valid report (Go), full / m2", "-", "%s / %s" % (f(L["format"]["full"]["valid_go"]), f(L["format"]["m2"]["valid_go"])), "%s / %s" % (S["valid_pct"]["full"]["go"], S["valid_pct"]["m2"]["go"])))
rows.append(("escalation rate (domains>=2, Go)", "-", "%s %%" % L["routing"]["domains>=2 (app, Go)"], "%s %%" % S["escalation_rate_domains2_pct"]))
rows.append(("host cost s/case cheap / full / m2", "-", "%s / %s / %s" % (L["cost_s"]["cheap_agents"], L["cost_s"]["full"], L["cost_s"]["m2"]), "%s / %s / %s" % (S["cost_s"]["cheap_agents"], S["cost_s"]["full"], S["cost_s"]["m2"])))
rows.append(("n cases", "B all %s" % CB["full"].get("n"), "%s fault (%s scenarios) + %s fault-free" % (L["n_fault"], L["n_scenarios"], L["n_neg"]), str(S["n"])))
CAV = ["Zero-shot and out-of-schema: models fine-tuned on IIIT-H label set / evidence ids / site vocabulary; LBNL scores are a floor. Format validity reported separately.",
       "LBNL RTU is simulated (NREL) + lab-experimental (ORNL FRP), single-fault, HVAC + power only: tests escalation-helps-on-faults, NOT multi-domain co-occurrence.",
       "Role forcing: RTU supply-air temp is fed into the campus AC room_temp slot and zone temp into the indoor air-quality temp slot; the agents/rules see campus sensor names (pcase.place_env campus tree), so site-tree links are campus links. LBNL tree (RTU -> zone) recorded only.",
       "Threshold transfer confound: flags come from per-dataset bands (mean +- 3 sd per 6-h block, first half of fault-free days), not deployed rules.go; model-side rule cards stay campus. ORNL zone bands fitted on zone 102 only.",
       "Windows with no threshold flag get the max-|z| key flagged (forced_flag %s %% of cases)." % L["forced_flag_pct"],
       "Label map is a judgement call, pre-registered (label_map.json md5 %s, FROZEN.txt) before any model output; severity tiers by intensity are ours, not LBNL's." % L["label_map_md5"],
       "Fault-free negatives come from the held-out second half of the same fault-free files the thresholds were fitted on (same unit, different days).",
       "Cluster bootstrap by fault scenario (CSV file); McNemar exact two-sided on paired windows. Campus column uses the 11-29 rerun (different cases, injected gold).",
       "Field sites (Site1 staging fault, Site2 undercharge) are not in the downloaded zip and are not used."]
d = dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), tag=tag, table=[dict(zip(("metric", "IIIT-H", "LBNL", "SDH"), r)) for r in rows], lbnl=L, caveats=CAV,
         sources=dict(campus="proofs/2026-11-29_rerun/current_numbers.json", sdh="proofs/2026-11-30_next/results.json step6_sdh"))
json.dump(d, open(ME + "/results.json", "w"), indent=1, default=str)
md = ["# LBNL RTU zero-shot transfer test (ADDENDUM steps 1-3, 5)", "", "Generated %s, run tag `%s`. Question: does the escalation conclusion hold off this campus?" % (d["generated"], tag), "",
      "| metric | IIIT-H (campus) | LBNL (zero-shot, scored) | SDH (zero-shot, unscored) |", "|---|---|---|---|"]
md += ["| %s | %s | %s | %s |" % r for r in rows]
md += ["", "Values: % [95 % CI]; LBNL CIs are cluster bootstrap by fault scenario.", "", "## Per family (LBNL, both-correct %)", "", "| family | n | cheap | full | m2 |", "|---|---|---|---|---|"]
md += ["| %s | %s | %s | %s | %s |" % (k, v["cheap"]["n"], v["cheap"]["both"], v["full"]["both"], v["m2"]["both"]) for k, v in L["by_family"].items()]
md += ["", "## Honest caveats", ""] + ["- " + c for c in CAV] + ["", "Raw: ext/work/runs/%s/ (records.jsonl, reasoner_*_out.jsonl, lbnl_scores.json); sets + thresholds in ext/work/ (gitignored)." % tag]
open(ME + "/RESULTS.md", "w", newline="\n").write("\n".join(md) + "\n")
print("wrote RESULTS.md + results.json")
