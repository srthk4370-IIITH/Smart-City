"""step 7: RESULTS.md + results.json from work/s*.json (+ SDH sdh_routing.json)."""
import os, time
from nx import *
L = lambda n: json.load(open(OUT + "/" + n)) if os.path.exists(OUT + "/" + n) else None
s1, s2, s3, s4, s5 = L("s1_cheap.json"), L("s2_triggers.json"), L("s3_skip.json"), L("s4_cluster.json"), L("s5_building.json")
sdhp = HERE + "/ext/sdh/work/runs/" + ("smoke" if SMOKE else "sdh") + "/sdh_routing.json"
sdh = json.load(open(sdhp)) if os.path.exists(sdhp) else None
cl = lambda t: "%s [%s, %s] (%s clusters)" % tuple(t) if t and t[0] is not None else "-"
md = ["# Next steps run (2026-11-30_next): cheap-label fix, Go trigger inputs, live skip rule, cluster bootstrap, building split, SDH routing", "",
      "Generated %s by run_all.sh. Data: proofs/2026-11-29_rerun runs/main (B 211 + D 65, Go post-processed arms) + paper F-injected; no new GPU run except SDH. "
      "CIs: case bootstrap [lo, hi] and cluster bootstrap by source window (IST day of the window end: every case has a unique end, same-day windows share readings), 2000 resamples, seed %d." % (time.strftime("%Y-%m-%d %H:%M"), SEED), ""]
if s1:
    md += ["## 1. Cheap-arm label fix (#1)", "", "fix = multi-domain causeToLabel (severity-first); causal = driver role first (Go causal map score; post-hoc variant). Severity unchanged (Go isolatedReport). Proposed Go diff: GO_CHEAP_LABEL.md (not applied).", "",
           "| group | n | cheap label | fix label | causal label | full label | cheap both | causal both (cluster CI) | full both (cluster CI) | McNemar full vs causal (both) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, d in s1.items():
        m = d["mcnemar_full_vs_cheapcausal_both"]
        md.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | b=%d c=%d p=%s |" % (k, d["n"], f(d["cheap_label"]), f(d["cheap_fix_label"]), f(d["cheap_causal_label"]), f(d["full_label"]), f(d["cheap_both"]),
                                                                          cl(d["cheap_causal_both_cl"]), cl(d["full_both_cl"]), m["b"], m["c"], m["p"]))
    md += ["", "Upper bound (gold = label of ANY flagged sensor's cause), B all: %s." % f(s1["B all"]["any_label_upper_bound"]) if "B all" in s1 else "", ""]
if s2:
    md += ["## 2. Trigger inputs from the deployed Go rules (#5)", "", "Go RuleFinding/normSeverity/informative via zz_paper_rules_test.go (kept as .go.txt; deleted from backend after the run). hvac sensors keep the python port (Go hvac rule needs engine HVACCtx). Sensors: %s; Go status differs from the old python rule on %s, pattern on %s." % (
        s2["input_changes"]["sensors"], s2["input_changes"]["status_changed"], s2["input_changes"]["pattern_changed"]), "",
        "Agreement with the old approximated inputs: " + "; ".join("%s %s %% (rate new %s / old %s)" % (k, v["agree_pct"], v["new_rate"], v["old_rate"]) for k, v in s2["agreement_with_old"].items()), ""]
    for arm, tab in s2["tables"].items():
        md += ["Universe B + D (n=%d); not escalated -> %s." % (s2["n"], arm), "", "| policy | esc % | both % (case CI) | both (cluster CI) | label % | sev % | D false alarm % | host s/case | precision | recall |", "|---|---|---|---|---|---|---|---|---|---|"]
        for nm, d in tab.items():
            md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (nm, d["esc_rate"], f(d["both"]), cl(d["both_cl"]), d["label"], d["sev"], d["false_alarm_D"], d["host_s"], d["precision"], d["recall"]))
        md.append("")
    md += ["Collinearity (phi / Jaccard / agreement %):", ""] + ["- %s: %s / %s / %s" % (k, v["phi"], v["jaccard"], v["agree_pct"]) for k, v in s2["collinearity"].items()] + [""]
if s3:
    md += ["## 3. All-normal skip, Go-faithful (#8)", "", "Deployed: reason.go:1055 `allNormal` (fix1126_test.go). live = deterministic normal when the Go rule + agent of every flagged sensor say normal, else full.", "",
           "| set | n | skip % (Go / old sim) | alarm % full -> live | both % full -> live (cluster CI live) | missed critical full -> live | hidden criticals | hidden non-normal | reasoner s saved/case |", "|---|---|---|---|---|---|---|---|---|"]
    for k, d in s3.items():
        md.append("| %s | %d | %s / %s | %s -> %s | %s -> %s (%s) | %d -> %d | %s | %s | %s |" % (k, d["n"], d["skip_go_pct"], d["skip_old_pct"], d["full_alarm"][0], d["live_alarm"][0], d["full_both"][0], d["live_both"][0], cl(d["live_both_cl"]),
                                                                          d["full_missed_critical"], d["live_missed_critical"], ", ".join(d["hidden_criticals"]) or "none", ", ".join(d["hidden_abnormal"]) or "none", d["reasoner_s_saved_per_case"]))
    md.append("")
if s4:
    md += ["## 4. Cluster bootstrap (#9): both-correct %, case CI vs cluster CI", "", "| group | n | clusters | " + " | ".join(["cheap", "cheap_causal", "full", "full_lb", "m2"]) + " |", "|---|---|---|---|---|---|---|---|"]
    for k, d in s4.items():
        md.append("| %s | %d | %d | %s |" % (k, d["n"], d["clusters"], " | ".join("%s / %s" % (f(d[a + "_both"]["case"]), f(d[a + "_both"]["cluster"])) for a in ("cheap", "cheap_causal", "full", "full_lb", "m2"))))
    md.append("")
if s5:
    md += ["## 5. Building split (ADDENDUM step 0)", "", "CAVEAT: " + s5["caveat"], "", "| group | n | buildings | cheap both | cheap_causal both | full both (cluster CI) | m2 both | full label |", "|---|---|---|---|---|---|---|---|"]
    for k, d in s5["groups"].items():
        md.append("| %s | %d | %s | %s | %s | %s | %s | %s |" % (k, d["n"], "+".join(d["buildings"]), d["cheap_both"]["case"][0], d["cheap_causal_both"]["case"][0], cl(d["full_both"]["cluster"]), d["m2_both"]["case"][0], d["full_label"]["case"][0]))
    md.append("")
if sdh:
    md += ["## 6. SDH (Kaggle ranakrc/smart-building-system), unscored routing (ADDENDUM steps 1 + 4)", "", "Adapter ext_adapt.py (thresholds sdh_thresholds.json, frozen before the run). n=%d windows, %d rooms. No labels, no accuracy claim." % (sdh["n"], sdh["rooms"]), "",
           "- flagged-domain counts: %s; app domain counts (Go): %s" % (sdh["n_domains_flagged"], sdh["n_domains_app_go"]), "- trigger rates %%: %s" % sdh["trigger_rate_pct"],
           "- escalation rate (domains>=2): %s %%" % sdh["escalation_rate_domains2_pct"], "- discordance vs full %%: %s" % sdh["discordance_pct"], "- host cost s/case: %s" % sdh["cost_s"],
           "- valid/format %%: %s" % sdh["valid_pct"], "- severity distribution: %s" % sdh["severity_dist"], ""]
md += ["## Caveats", "", "- Building split is a breakdown of time-split test windows; every model saw every building in training.", "- Step-1 `causal` was designed after `fix` underperformed: report it as post-hoc.",
       "- SDH: all sensors sit on campus app keys / campus tree (site links are campus links); model-side rule cards stay campus cards; only flagging uses SDH quiet-day thresholds.",
       "- Go hvac rules not run (python port kept for hvac sensors)."]
open(OUT + "/../RESULTS.md" if not SMOKE else OUT + "/RESULTS.md", "w", newline="\n").write("\n".join(md) + "\n")
json.dump(dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), step1=s1, step2=s2, step3=s3, step4=s4, step5=s5, step6_sdh=sdh), open(OUT + "/../results.json" if not SMOKE else OUT + "/results.json", "w"), indent=1, default=str)
print("results written", len(md), "lines")
