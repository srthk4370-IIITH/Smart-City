"""results_v3.py <tagA> <tagB>: v3_scores.json of both arms -> RESULTS_V3.md + results_v3.json (FAIR_SCORING.md)."""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__)); tA, tB = sys.argv[1], sys.argv[2]
S = {a: json.load(open(ME + "/ext/work/runs/%s/v3_scores.json" % t)) for a, t in (("A", tA), ("B", tB))}
f = lambda t: "-" if not t or t[0] is None else "%s [%s, %s]" % tuple(t[:3])
SUB = (("all", "all faults"), ("active", "fault active"), ("active_sig", "active + signal slot"))
md = ["# LBNL RTU v3: active-fault subsets, VAV slot, strict vs fair gold (scored after the run)", "",
      "Generated %s, tags `%s` (campus cards) / `%s` (+ LBNL RTU cards). Values %% [95 %% CI], cluster bootstrap by fault scenario. Field: Go post-processed report. Rules frozen in FAIR_SCORING.md before any v3 output." % (time.strftime("%Y-%m-%d %H:%M"), tA, tB), ""]
for gn in ("strict", "fair"):
    md += ["## %s gold" % gn, "", "| metric | " + " | ".join("%s %s" % (a, s[1]) for a in "AB" for s in SUB) + " |", "|---" * 7 + "|"]
    for m, lbl in (("severity", "severity acc"), ("label", "label acc"), ("both", "label+severity"), ("fault_not_normal", "fault not called normal")):
        for p in ("cheap", "full", "m2"):
            md.append("| %s, %s | " % (lbl, p) + " | ".join(f((S[a]["scores"][gn][s[0]]["arms"].get(p) or {}).get(m)) for a in "AB" for s in SUB) + " |")
    md.append("| missed critical, full | " + " | ".join(("%s/%s" % (x["arms"]["full"]["missed_critical"], x["arms"]["full"]["n_critical"])) if x.get("arms") else "-" for a in "AB" for x in [S[a]["scores"][gn][s[0]] for s in SUB]) + " |")
    md.append("| McNemar full vs cheap, both (p) | " + " | ".join(str(x.get("mcnemar_full_vs_cheap", {}).get("both", {}).get("p", "-")) for a in "AB" for x in [S[a]["scores"][gn][s[0]] for s in SUB]) + " |")
    md.append("| n fault cases (scenarios) | " + " | ".join("%s (%s)" % (x["n"], x["n_scenarios"]) for a in "AB" for x in [S[a]["scores"][gn][s[0]] for s in SUB]) + " |")
    md.append("")
md += ["## Fault-free cases (n %s)" % S["A"]["n_neg"], "", "| path | A false alarm | B false alarm | A label normal | B label normal |", "|---|---|---|---|---|"]
for p in ("cheap", "full", "m2"):
    md.append("| %s | %s | %s | %s | %s |" % (p, f(S["A"]["false_alarm_neg"][p]), f(S["B"]["false_alarm_neg"][p]), f(S["A"]["neg_label_normal"][p]), f(S["B"]["neg_label_normal"][p])))
md += ["", "## Per family, label+severity % (fair gold; all / active)", "", "| family | n | n active | A cheap | A full | A m2 | B cheap | B full | B m2 |", "|---|---|---|---|---|---|---|---|---|"]
for fam, v in S["A"]["by_family"].items():
    w = S["B"]["by_family"].get(fam, {})
    c = lambda d, p: "%s / %s" % (d.get("fair_all_" + p), d.get("fair_active_" + p))
    md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (fam.replace("lbnl_", ""), v["n"], v["n_active"], c(v, "cheap"), c(v, "full"), c(v, "m2"), c(w, "cheap"), c(w, "full"), c(w, "m2")))
md += ["", "## Caveats", "",
       "- Zero-shot: no model saw LBNL data in training. Campus schema has no damper % or refrigerant pressure slot; those families have only indirect signals (signature slot partial).",
       "- 'Active' = adapter physics check on hidden raw columns (damper / suction / discharge / compressor power out of band in >= 8 of last 12, or SA bias with VAV and cooling share >= 0.5); heuristic, see sets/TRACE.jsonl active_why.",
       "- Flags scoped to the family's sensor group (oracle routing), as v2. Go cheap rules stay campus in both arms.",
       "", "Raw (gitignored): ext/work/runs/%s, ext/work/runs/%s, ext/work/sets/TRACE.jsonl." % (tA, tB)]
open(ME + "/RESULTS_V3.md", "w", newline="\n").write("\n".join(md) + "\n")
json.dump(dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), A=S["A"], B=S["B"]), open(ME + "/results_v3.json", "w"), indent=1, default=str)
print("\n".join(md))
