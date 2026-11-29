"""analyze_rerun.py <tag>: rerun records -> RESULTS.md + results.json + current_numbers.json (website summary) in this dir.
Per-stratum label / severity / both accuracy with bootstrap 95 % CIs (seed 26112601, as the paper), missed critical, exact McNemar
(full vs full_lb vs m2, full vs cheap), every reasoner arm raw (paper scoring) and with the Go post-processing port (gopost.py)."""
import collections, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
tag = sys.argv[1] if len(sys.argv) > 1 else "main"
RUN = "%s/runs/%s" % (HERE, tag)
OUTD = HERE if tag == "main" else RUN       # only the main run writes the top-level RESULTS.md / results.json / current_numbers.json
recs = [json.loads(l) for l in open(RUN + "/records.jsonl")]
RNG = np.random.default_rng(26112601)
ARMS = ["cheap", "cheap_x", "full", "full_lb", "m2"]
NAME = {"cheap": "cheap (isolatedReport)", "cheap_x": "cheap_x (fallbackReport)", "full": "full (agents+reasoner)", "full_lb": "full_lb (cause = local guess)",
        "m2": "Mode 2-fair (reasoner, no agents)"}


def rep(r, a, v):
    x = r["arms"].get(a)
    return None if x is None else (x.get(v) or {})


def ok(r, a, v, what="both"):
    x = rep(r, a, v)
    if x is None:
        return None
    g = r["gold"]; L_, S_ = x.get("label") == g["label"], x.get("severity") == g["severity"]
    return {"both": L_ and S_, "label": L_, "sev": S_}[what]


def ci(vs, B=2000):
    v = np.array([bool(x) for x in vs], float)
    if len(v) == 0:
        return [None, None, None]
    bs = RNG.choice(v, (B, len(v))).mean(1)
    return [round(100 * v.mean(), 1), round(100 * np.percentile(bs, 2.5), 1), round(100 * np.percentile(bs, 97.5), 1)]


def mcnemar(a, b):
    n10 = sum(1 for x, y in zip(a, b) if x and not y); n01 = sum(1 for x, y in zip(a, b) if y and not x); n = n10 + n01
    if n == 0:
        return dict(b=n10, c=n01, p=1.0)
    k = min(n10, n01)
    return dict(b=n10, c=n01, p=round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n), 4))


f = lambda t: "-" if t[0] is None else "%s [%s, %s]" % tuple(t)
B = [r for r in recs if r["set"] == "B"]; Dn = [r for r in recs if r["set"] == "D"]
STRATA = collections.OrderedDict([
    ("2", lambda r: r["stratum"] == "2"), ("3-4", lambda r: r["stratum"] == "3-4"), ("5+", lambda r: r["stratum"] == "5+"),
    ("5+ old (2 heat families)", lambda r: r["stratum"] == "5+" and not r.get("added")), ("5+ new (6 families)", lambda r: r["stratum"] == "5+" and bool(r.get("added"))),
    ("5+ with >=5 domains", lambda r: r["stratum"] == "5+" and (r.get("n_domains_gold") or 0) >= 5), ("B old 153", lambda r: not r.get("added")), ("B all", lambda r: True)])
res = dict(tag=tag, generated=time.strftime("%Y-%m-%d %H:%M:%S"), n_B=len(B), n_D=len(Dn), table={}, mcnemar={}, setD={}, per_label_5p={}, validity={}, cost={})
md = ["# Escalation paper rerun (2026-11-29): today's app logic, fair 5+ stratum, label-bias A/B", "",
      "Run `%s`, %d Set B cases (%d old + %d new 5+) + %d Set D. Generated %s. Raw = paper scoring (invalid -> fallbackReport); "
      "go = Go post-processing port (gopost.py: checkReportV3For subset, contextFixReport corroborated rise, severityGuard incl. #82 beyond-critical and "
      "2026-11-29 recoveredPeak, faultGuard). Bootstrap 95 %% CI, exact McNemar on paired both-correct." % (
          tag, len(B), sum(1 for r in B if not r.get("added")), sum(1 for r in B if r.get("added")), len(Dn), res["generated"]), ""]
for v in ("go", "raw"):
    md += ["## Set B, %s" % ("with Go post-processing" if v == "go" else "raw (paper scoring, no Go post-processing)"), "",
           "| stratum | n | arm | label % | severity % | both % | missed critical |", "|---|---|---|---|---|---|---|"]
    for st, fn in STRATA.items():
        rr = [r for r in B if fn(r)]
        for a in ARMS:
            if a.startswith("cheap") and v == "raw":
                continue
            rows = [r for r in rr if rep(r, a, v) is not None]
            if not rows:
                continue
            crit = [r for r in rows if r["gold"]["severity"] == "critical"]
            miss = sum(1 for r in crit if rep(r, a, v).get("severity") != "critical")
            d = dict(n=len(rows), label=ci([ok(r, a, v, "label") for r in rows]), sev=ci([ok(r, a, v, "sev") for r in rows]), both=ci([ok(r, a, v) for r in rows]),
                     missed_critical=[miss, len(crit)])
            res["table"]["%s|%s|%s" % (v, st, a)] = d
            md.append("| %s | %d | %s | %s | %s | %s | %d/%d |" % (st, len(rows), NAME[a], f(d["label"]), f(d["sev"]), f(d["both"]), miss, len(crit)))
    md += ["", "Paired McNemar (%s; b = first right & second wrong, c = reverse):" % v, ""]
    for st, fn in STRATA.items():
        rr = [r for r in B if fn(r)]
        for x, y in (("full", "full_lb"), ("full", "m2"), ("full_lb", "m2"), ("full", "cheap"), ("full", "cheap_x")):
            rows = [r for r in rr if rep(r, x, v) is not None and rep(r, y, v) is not None]
            if not rows:
                continue
            for what in ("both", "label"):
                m = mcnemar([ok(r, x, v, what) for r in rows], [ok(r, y, v, what) for r in rows]); res["mcnemar"]["%s|%s|%s vs %s|%s" % (v, st, x, y, what)] = m
                md.append("- %s, %s vs %s (%s, n=%d): b=%d c=%d p=%s" % (st, x, y, what, len(rows), m["b"], m["c"], m["p"]))
    md.append("")
# Go post-processing effect: which guards fired
md += ["## Go post-processing: what changed", "", "| arm | valid raw % | valid go % | label changed | severity changed | guard notes (top) |", "|---|---|---|---|---|---|"]
for a in ("full", "full_lb", "m2"):
    rows = [r for r in B + Dn if a in r["arms"]]
    if not rows:
        continue
    lc = sum(1 for r in rows if (r["arms"][a]["raw"] or {}).get("label") != (r["arms"][a]["go"] or {}).get("label"))
    sc = sum(1 for r in rows if (r["arms"][a]["raw"] or {}).get("severity") != (r["arms"][a]["go"] or {}).get("severity"))
    notes = collections.Counter(n.split(":")[0].split("(")[0].strip() for r in rows for n in r["arms"][a].get("go_notes") or [])
    vr = ci([r["arms"][a]["valid_raw"] for r in rows]); vg = ci([r["arms"][a]["valid_go"] for r in rows])
    res["validity"][a] = dict(raw=vr, go=vg, label_changed=lc, severity_changed=sc, notes=dict(notes))
    md.append("| %s | %s | %s | %d/%d | %d/%d | %s |" % (a, vr[0], vg[0], lc, len(rows), sc, len(rows), "; ".join("%s x%d" % kv for kv in notes.most_common(5))))
md += ["", "## Set D (negative controls, n=%d)" % len(Dn), "", "| arm | variant | both % | label % | false alarm (warning/critical on gold normal) |", "|---|---|---|---|---|"]
for a in ARMS:
    for v in ("go", "raw"):
        if a.startswith("cheap") and v == "raw":
            continue
        rows = [r for r in Dn if rep(r, a, v) is not None]
        if not rows:
            continue
        nrm = [r for r in rows if r["gold"]["severity"] == "normal"]
        fa = sum(1 for r in nrm if rep(r, a, v).get("severity") in ("warning", "critical"))
        d = dict(n=len(rows), both=ci([ok(r, a, v) for r in rows]), label=ci([ok(r, a, v, "label") for r in rows]), false_alarm=[fa, len(nrm)])
        res["setD"]["%s|%s" % (v, a)] = d
        md.append("| %s | %s | %s | %s | %d/%d |" % (NAME[a], v, f(d["both"]), f(d["label"]), fa, len(nrm)))
md += ["", "## 5+ per gold label (go): label accuracy % (n)", "", "| gold label | n | full | full_lb | m2 |", "|---|---|---|---|---|"]
p5 = [r for r in B if r["stratum"] == "5+"]
for g in sorted({r["gold"]["label"] for r in p5}):
    rr = [r for r in p5 if r["gold"]["label"] == g]
    row = {}
    for a in ("full", "full_lb", "m2"):
        x = [ok(r, a, "go", "label") for r in rr if a in r["arms"]]
        row[a] = round(100 * sum(x) / len(x), 1) if x else None
    res["per_label_5p"][g] = dict(n=len(rr), **row)
    md.append("| %s | %d | %s | %s | %s |" % (g, len(rr), row["full"], row["full_lb"], row["m2"]))
for a in ("full", "full_lb", "m2"):
    rows = [r for r in B + Dn if a in r["arms"]]
    if rows:
        w = [r["arms"][a]["wall_s"] or 0 for r in rows]
        res["cost"][a] = dict(n=len(rows), wall_s_mean=round(float(np.mean(w)), 2), wall_s_p90=round(float(np.percentile(w, 90)), 2),
                              decode_tokens_mean=round(float(np.mean([r["arms"][a]["decode_tokens"] for r in rows])), 1),
                              prefill_tokens_mean=round(float(np.mean([r["arms"][a]["prefill_tokens"] for r in rows])), 1),
                              think_on_pct=round(100 * float(np.mean([r["arms"][a]["think_on"] for r in rows])), 1))
md += ["", "## Host cost (laptop GPU, reasoner only)", "", "| arm | n | wall s mean | p90 | prefill tok | decode tok | think on % |", "|---|---|---|---|---|---|---|"]
for a, d in res["cost"].items():
    md.append("| %s | %d | %s | %s | %s | %s | %s |" % (a, d["n"], d["wall_s_mean"], d["wall_s_p90"], d["prefill_tokens_mean"], d["decode_tokens_mean"], d["think_on_pct"]))
md += ["", "Open issues: the Go policy gate's evidence-id / number-in-input / checklist checks are not ported (a report Go rejects for those counts as valid here); "
       "the coverage retry is off on the board profile (add-lines only, no label/severity change); host GPU Q4_0, not the board NPU.", ""]
open(OUTD + "/RESULTS.md", "w", newline="\n").write("\n".join(md) + "\n")
json.dump(res, open(OUTD + "/results.json", "w", newline="\n"), indent=1)
T = res["table"]
cur = dict(source="proofs/2026-11-29_rerun (run %s, %s)" % (tag, res["generated"]), scoring="app logic incl. Go post-processing (gopost.py)",
           setB={st: {a: dict(n=T["go|%s|%s" % (st, a)]["n"], label=T["go|%s|%s" % (st, a)]["label"], severity=T["go|%s|%s" % (st, a)]["sev"],
                              both=T["go|%s|%s" % (st, a)]["both"], missed_critical=T["go|%s|%s" % (st, a)]["missed_critical"])
                      for a in ARMS if "go|%s|%s" % (st, a) in T} for st in STRATA},
           setD={k.split("|")[1]: v for k, v in res["setD"].items() if k.startswith("go|")}, cost=res["cost"],
           mcnemar_go={k[3:]: v for k, v in res["mcnemar"].items() if k.startswith("go|") and k.endswith("|both")})
json.dump(cur, open(OUTD + "/current_numbers.json", "w", newline="\n"), indent=1)
print("\n".join(md[:60]))
