"""step 1 (#1): cheap-arm label fix. multiDomainLabel = the multi-domain cause->label the flagged sensors' findings support
(valid agent finding, else rule finding; Go causeToLabel map). Variant fix (severity-first): most severe non-normal sensor with a mappable label,
ties -> most sensors voting that label, then highest confidence, then sensor order. Nothing mappable: all normal -> normal_operation,
else unknown (never normal_operation for an unmappable abnormal cause). Severity, domains, evidence: Go isolatedReport unchanged.
Variant causal (added after fix underperformed; stated as post-hoc): driver role first (DRIVER score from the Go causal map), then as fix.
Re-scored from recorded agent outputs (rerun runs/main), no GPU."""
import collections, sys
from nx import *
sys.path.insert(0, PAPER)
from pcore import CAUSAL          # orchestrator.go causal map (flagged role/metric -> explaining roles)
# driver score of a role = how many OTHER-role entries of the Go causal map name it as an explanation (derived, not tuned on gold)
DRIVER = collections.Counter(r for k, v in CAUSAL.items() for r in {x[0] for x in v} if r != k.split("/")[0])

BAD = ("", "normal_operation", "unknown")


def finding(s):
    return s["agent"] if (s["agent_valid"] and s["agent"]) else s["rule"]


def multi_label(ss, causal=False):
    fl = [s for s in ss if s["flagged"]]
    cand = []
    for i, s in enumerate(fl):
        f_ = finding(s); lab = C2L.get(f_.get("likely_cause") or "", "")
        if SEVR.get(f_.get("status"), 0) > 0 and lab not in BAD:
            cand.append((SEVR[f_["status"]], lab, f_.get("confidence") or 0, i, DRIVER.get(s["role"], 0)))
    if not cand:
        return "normal_operation" if all(SEVR.get(finding(s).get("status"), 0) == 0 for s in fl) else "unknown"
    votes = collections.Counter(c[1] for c in cand)
    return sorted(cand, key=lambda c: ((-c[4],) if causal else ()) + (-c[0], -votes[c[1]], -c[2], c[3]))[0][1]


if __name__ == "__main__":
    A = asm(); R = [r for r in records() if r["id"] in A]
    rows = []
    for r in R:
        ch = dict(r["arms"]["cheap"]["go"]); ch["label"] = multi_label(A[r["id"]]["sensors"])
        cc = dict(ch); cc["label"] = multi_label(A[r["id"]]["sensors"], causal=True)
        rows.append(dict(id=r["id"], set=r["set"], stratum=r["stratum"], end=r["end"], gold=r["gold"], cheap=r["arms"]["cheap"]["go"], cheap_fix=ch, cheap_causal=cc,
                         full=r["arms"]["full"]["go"], any_label_ub=r["gold"]["label"] in {C2L.get((finding(s).get("likely_cause") or ""), "") for s in A[r["id"]]["sensors"] if s["flagged"]}))
    wj(OUT + "/s1_cheap_fix.jsonl", rows)
    res = {}
    for nm, sel in (("B all", lambda x: x["set"] == "B"), ("B 2", lambda x: x["set"] == "B" and x["stratum"] == "2"), ("B 3-4", lambda x: x["set"] == "B" and x["stratum"] == "3-4"),
                    ("B 5+", lambda x: x["set"] == "B" and x["stratum"] == "5+"), ("D", lambda x: x["set"] == "D")):
        rr = [x for x in rows if sel(x)]
        if not rr:
            continue
        cl = [cluster_of(x) for x in rr]; d = dict(n=len(rr))
        for arm in ("cheap", "cheap_fix", "cheap_causal", "full"):
            for w in ("label", "sev", "both"):
                d["%s_%s" % (arm, w)] = ci([okr(x[arm], x["gold"], w) for x in rr]); d["%s_%s_cl" % (arm, w)] = cci([okr(x[arm], x["gold"], w) for x in rr], cl)
        d["any_label_upper_bound"] = ci([x["any_label_ub"] for x in rr])
        d["mcnemar_full_vs_cheapfix_both"] = mcnemar([okr(x["full"], x["gold"]) for x in rr], [okr(x["cheap_fix"], x["gold"]) for x in rr])
        d["mcnemar_full_vs_cheapfix_label"] = mcnemar([okr(x["full"], x["gold"], "label") for x in rr], [okr(x["cheap_fix"], x["gold"], "label") for x in rr])
        d["mcnemar_full_vs_cheapcausal_both"] = mcnemar([okr(x["full"], x["gold"]) for x in rr], [okr(x["cheap_causal"], x["gold"]) for x in rr])
        d["cheap_fix_unknown_pct"] = round(100 * sum(x["cheap_fix"]["label"] == "unknown" for x in rr) / len(rr), 1)
        res[nm] = d
    json.dump(res, open(OUT + "/s1_cheap.json", "w"), indent=1)
    for k, d in res.items():
        print(k, d["n"], "label cheap", d["cheap_label"][0], "-> fix", d["cheap_fix_label"][0], "full", d["full_label"][0], "| both", d["cheap_both"][0], "->", d["cheap_fix_both"][0], "causal", d["cheap_causal_label"][0], d["cheap_causal_both"][0], "full", d["full_both"][0])
