"""score_v3.py <tag>: FAIR_SCORING.md (frozen before v3 model output). Scored outside the run (owner: run logs, does not score).
Strict = frozen v1 gold in sets (label_map.json); fair = fair_map.json by family. Subsets: all, active (TRACE active=True),
active+sig (active and signature_slot starts "yes"). Field = Go post-processed report. Arms cheap / full / m2 (+ raw for reference).
McNemar full vs cheap; cluster bootstrap by scenario; false alarm = fault-free (set D) severity != normal.
Needs NX_OUT = ext/work/runs/<tag> (cases_asm.jsonl + gorules_out.jsonl)."""
import collections, hashlib, json, os, sys
ME = os.path.dirname(os.path.abspath(__file__)); NEXT = ME.rsplit("/proofs/", 1)[0] + "/proofs/2026-11-30_next"
sys.path.insert(0, NEXT)
from nx import *            # noqa
import s2_triggers as S2    # noqa
tag = sys.argv[1]; W = ME + "/ext/work"; RUNX = W + "/runs/" + tag
fz = open(ME + "/FROZEN.txt").read()
for fn in ("label_map.json", "fair_map.json", "FAIR_SCORING.md"):
    assert hashlib.md5(open(ME + "/" + fn, "rb").read()).hexdigest() in fz, fn + " changed after freeze"
FM = json.load(open(ME + "/fair_map.json"))["families"]
TR = {t["id"]: t for t in rj(W + "/sets/TRACE.jsonl")}
G = {c["id"]: c for s in "BD" for c in rj(W + "/sets/%s.jsonl" % s)}
R = [r for r in rj(RUNX + "/records.jsonl") if r["id"] in G and r["id"] in S2.A]
lab = lambda x: (x or {}).get("label"); sev = lambda x: (x or {}).get("severity")
ARMS = {"cheap": lambda r: r["arms"]["cheap"]["go"], "full": lambda r: (r["arms"].get("full") or {}).get("go"),
        "m2": lambda r: (r["arms"].get("m2") or {}).get("go"), "full_raw": lambda r: (r["arms"].get("full") or {}).get("raw")}
GOLD = {"strict": lambda r: G[r["id"]]["gold"], "fair": lambda r: FM[G[r["id"]]["family"].replace("lbnl_", "")]}
F = [r for r in R if G[r["id"]]["set"] == "B"]; N = [r for r in R if G[r["id"]]["set"] == "D"]
act = lambda r: bool(TR[r["id"]].get("active")); sig = lambda r: str(TR[r["id"]].get("signature_slot", "")).startswith("yes")
pct = lambda v: round(100 * sum(bool(x) for x in v) / len(v), 1) if v else None


def score(Fs, gold):
    cl = [G[r["id"]]["scenario"] for r in Fs]; o = dict(n=len(Fs), n_scenarios=len(set(cl)), arms={})
    if not Fs:
        return o
    hh = {}
    for a, fn in ARMS.items():
        L_ = [lab(fn(r)) == gold(r)["label"] or lab(fn(r)) in gold(r).get("alt_labels", []) for r in Fs]
        S_ = [sev(fn(r)) == gold(r)["severity"] for r in Fs]; B_ = [x and y for x, y in zip(L_, S_)]
        crit = [r for r in Fs if gold(r)["severity"] == "critical"]; hh[a] = dict(label=L_, sev=S_, both=B_)
        o["arms"][a] = dict(label=cci(L_, cl), severity=cci(S_, cl), both=cci(B_, cl),
                            fault_not_normal=cci([sev(fn(r)) not in (None, "normal") for r in Fs], cl),
                            missed_critical=sum(1 for r in crit if sev(fn(r)) != "critical"), n_critical=len(crit),
                            severity_dist=dict(collections.Counter(sev(fn(r)) for r in Fs)),
                            label_dist=dict(collections.Counter(lab(fn(r)) for r in Fs).most_common(6)))
    o["mcnemar_full_vs_cheap"] = {m: mcnemar(hh["full"][m], hh["cheap"][m]) for m in ("sev", "both", "label")}
    o["mcnemar_m2_vs_cheap"] = {m: mcnemar(hh["m2"][m], hh["cheap"][m]) for m in ("sev", "both", "label")}
    return o


SUBS = {"all": F, "active": [r for r in F if act(r)], "active_sig": [r for r in F if act(r) and sig(r)]}
res = dict(tag=tag, arm=os.environ.get("LBNL_ARM", "?"), n_fault=len(F), n_neg=len(N), cards_md5=json.load(open(W + "/lbnl_cards.json"))["md5"],
           scores={gn: {sn: score(Fs, gf) for sn, Fs in SUBS.items()} for gn, gf in GOLD.items()},
           false_alarm_neg={a: ci([sev(fn(r)) not in (None, "normal") for r in N]) for a, fn in ARMS.items()},
           neg_label_normal={a: ci([lab(fn(r)) == "normal_operation" for r in N]) for a, fn in ARMS.items()},
           by_family={}, format={a: dict(valid_raw=pct([(r["arms"].get(a) or {}).get("valid_raw") for r in R]),
                                         valid_go=pct([(r["arms"].get(a) or {}).get("valid_go") for r in R])) for a in ("full", "m2")})
for fam in sorted({G[r["id"]]["family"] for r in F}):
    Fs = [r for r in F if G[r["id"]]["family"] == fam]; Fa = [r for r in Fs if act(r)]
    res["by_family"][fam] = {"n": len(Fs), "n_active": len(Fa), **{"%s_%s_%s" % (gn, sn, a): pct([lab(ARMS[a](r)) in [gf(r)["label"]] + gf(r).get("alt_labels", []) and sev(ARMS[a](r)) == gf(r)["severity"] for r in X])
                                                                  for gn, gf in GOLD.items() for sn, X in (("all", Fs), ("active", Fa)) for a in ("cheap", "full", "m2")}}
json.dump(res, open(RUNX + "/v3_scores.json", "w"), indent=1, default=str)
print(tag, "fault", len(F), "neg", len(N), {gn: {sn: (v["n"], (v["arms"].get("full") or {}).get("both")) for sn, v in d.items()} for gn, d in res["scores"].items()})
