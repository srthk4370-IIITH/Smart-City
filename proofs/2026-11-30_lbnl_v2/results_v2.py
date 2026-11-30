"""results_v2.py <tagA> <tagB>: V2_ADDENDUM -> RESULTS_V2.md + results_v2.json (v1 = 2026-11-30_lbnl/results.json for reference)."""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__)); Q = ME.rsplit("/proofs/", 1)[0]
tA, tB = sys.argv[1], sys.argv[2]
S = {a: json.load(open(ME + "/ext/work/runs/%s/lbnl_scores.json" % t)) for a, t in (("A", tA), ("B", tB))}
V1 = json.load(open(Q + "/proofs/2026-11-30_lbnl/ext/work/runs/lbnl/lbnl_scores.json")) if os.path.exists(Q + "/proofs/2026-11-30_lbnl/ext/work/runs/lbnl/lbnl_scores.json") else None
f = lambda t: "-" if not t or t[0] is None else "%s [%s, %s]" % tuple(t[:3])
cols = [("v1 all", V1, None)] if V1 else []
cols += [("A all", S["A"], None), ("A visible", S["A"], "visible"), ("B all", S["B"], None), ("B visible", S["B"], "visible")]
blk = lambda s, k: s if k is None else s[k]
md = ["# LBNL RTU v2 (V2_ADDENDUM): family-scoped weather-normalised flags, campus cards (A) vs + LBNL RTU cards (B)", "",
      "Generated %s, tags `%s` / `%s`. Values %% [95 %% CI], cluster bootstrap by fault scenario. visible = >= 1 family sensor really out of its weather-normalised band." % (time.strftime("%Y-%m-%d %H:%M"), tA, tB), "",
      "| metric | " + " | ".join(c[0] for c in cols) + " |", "|---" * (len(cols) + 1) + "|"]
for m, lbl in (("severity", "severity acc"), ("label", "label acc"), ("both", "label+severity"), ("fault_not_normal", "fault not called normal")):
    for a in ("cheap", "full", "m2"):
        md.append("| %s, %s | " % (lbl, a) + " | ".join(f((blk(s, k)["arms"].get(a) or {}).get(m)) for _, s, k in cols) + " |")
md.append("| missed critical, full | " + " | ".join("%s/%s" % (blk(s, k)["arms"]["full"]["missed_critical"], blk(s, k)["arms"]["full"]["n_critical"]) for _, s, k in cols) + " |")
md.append("| McNemar full vs cheap, both (p) | " + " | ".join(str((s["mcnemar"]["full vs cheap"]["both"] if k is None else s[k]["mcnemar_full_vs_cheap"]["both"]).get("p")) for _, s, k in cols) + " |")
md.append("| false alarm fault-free, full | " + " | ".join(f(s["arms"]["full"]["false_alarm_neg"]) if k is None else "-" for _, s, k in cols) + " |")
md.append("| n fault cases | " + " | ".join(str(s["n_fault"] if k is None else s[k]["n"]) for _, s, k in cols) + " |")
md += ["", "## Per sensor group (both-correct %, full / cheap)", "", "| group | n | A full | A cheap | B full | B cheap |", "|---|---|---|---|---|---|"]
for gr in sorted(S["A"]["by_group"]):
    x, y = S["A"]["by_group"][gr], S["B"]["by_group"].get(gr, {"arms": {}})
    g_ = lambda o, a: f((o["arms"].get(a) or {}).get("both"))
    md.append("| %s | %s | %s | %s | %s | %s |" % (gr, x["n"], g_(x, "full"), g_(x, "cheap"), g_(y, "full"), g_(y, "cheap")))
md += ["", "## Caveats", "",
       "- Flags are scoped to the fault family's sensor group (oracle routing: the detector is told which sensors the family can move); negatives get a seeded random group. This tests reasoning given the right sensors, not detection.",
       "- Go cheap-arm rules stay campus in both arms; arm B changes agent CARD lines, python rule status and reasoner LIMITS lines only.",
       "- Same windows / ids as v1 (same seeds); label map unchanged (md5 in FROZEN.txt). Zero-shot models (no LBNL training).",
       "", "Raw: ext/work/runs/%s, ext/work/runs/%s (records.jsonl, reasoner_*_out.jsonl, lbnl_scores.json); sets/thresholds/cards in ext/work/ (gitignored)." % (tA, tB)]
open(ME + "/RESULTS_V2.md", "w", newline="\n").write("\n".join(md) + "\n")
json.dump(dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), A=S["A"], B=S["B"]), open(ME + "/results_v2.json", "w"), indent=1, default=str)
print("\n".join(md[:30]))
