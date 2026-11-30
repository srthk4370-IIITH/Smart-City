"""Research section (stream R-data): curated JSON for the Research sub-tabs.

Writes Website/data/site/research_<tab>.json, one file per sub-tab:
journey, paper, accuracy, latency, datasets, hardware, negatives, safety, impact, decisions.
Each file = {meta:{id,title,topic,unit,source_files,script,generated_at,claim}, blocks:[...]} where every block is
either a chart dataset {meta:{id,title,unit,source_files,claim,chart}, series} or cards/tables {meta, items}.
Numbers are read from aggregate result files where they exist (Research/results/*.json, Website/data/*/*.json);
the rest are quoted from the proof markdown named in each item's `source`. No raw readings or prompts.
"""
from __future__ import annotations

import shutil

from _lib import *  # noqa

S = __file__
OUT = DATA / "site"
RES = ROOT / "Research" / "results"
RF = ROOT / "Research" / "findings"
FIGSRC = ROOT / "Research" / "figures"
FIGDST = WEB / "src" / "pages" / "research" / "fig"
FIGS = ["fig_rq1_cost.png", "fig_rq2_by_stratum.png", "fig_rq3_cost_accuracy.png", "fig_early_ai_flip.png"]

SUMMARY = "Research/summary.md"
RESULTS_MD = "Research/findings/RESULTS.md"
BOARD_MD = "Research/findings/BOARD_RQ1.md"
METRICS_MD = "Research/findings/METRICS_MODELS.md"
EARLY_MD = "Research/findings/EARLY_AI.md"
LEAK_MD = "Research/findings/LEAKAGE.md"
EXTRA34 = "Research/findings/extra34.md"
PAPER = "Research/RESEARCH_PAPER.md"
TEACH = "teach.md"
FOLLOW = "proofs/2026-11-27_features/FOLLOWUP.md"
GATE_V5 = "proofs/2026-11-21_rsn_full/gate_full/GATE.md"
GATE_P2 = "proofs/2026-11-18_rsn_p2/GATE.md"
QFIX = "proofs/2026-10-23_3d_quant_fix/RESULTS.md"
TOPUP = "proofs/2026-11-16_agt_topup/REPORT.md"
AGT_R2 = "proofs/2026-11-17_agt_topup_v2/data/kaggle_eval_r2_pull/DECISION.md"
WIN = "proofs/2026-10-16_window_study/RESULTS.md"
HB_ = "HANDBOOK.md"
RERUN = ROOT / "proofs" / "2026-11-29_rerun"
RR_MD = "proofs/2026-11-29_rerun/RESULTS.md"
RR_CN = "proofs/2026-11-29_rerun/current_numbers.json"
RR_RJ = "proofs/2026-11-29_rerun/results.json"
NX_MD = "proofs/2026-11-30_next/RESULTS.md"
NX_RJ = "proofs/2026-11-30_next/results.json"
LB_MD = "proofs/2026-11-30_lbnl/RESULTS.md"
LB_RJ = "proofs/2026-11-30_lbnl/results.json"
SK_RJ = "proofs/2026-11-30_skiplive/results.json"
GUARDS = "proofs/2026-11-29_guards"
NOWTAG = "v5 + agt3_s0450, app logic 2026-11-29"


def cn():
    return rj(RERUN / "current_numbers.json")


def pc(v):
    return f"{v[0]:.1f} %"


def ci(v):
    return f"95 % CI {v[1]:.1f}-{v[2]:.1f}"


def mc(v):
    return f"{v[0]}/{v[1]}"

FILES: list[dict] = []


def rj(p):
    return read_json(p)


def chart(id, title, unit, series, sources, claim, kind="bar", **kw):
    m = {"id": id, "title": title, "unit": unit, "source_files": [s if isinstance(s, str) else rel(s) for s in sources],
         "claim": claim, "chart": kind}
    m.update(kw)
    return {"meta": m, "series": series}


def cards(id, title, items, sources=None, claim=None, kind="cards", **kw):
    srcs = sorted({i["source"] for i in items if i.get("source")} | set(sources or []))
    m = {"id": id, "title": title, "kind": kind, "source_files": srcs}
    if claim:
        m["claim"] = claim
    m.update(kw)
    return {"meta": m, "items": items}


def it(label, value=None, body=None, source=None, **kw):
    d = {"label": label}
    if value is not None:
        d["value"] = value
    if body:
        d["body"] = body
    if source:
        d["source"] = source
    d.update(kw)
    return d


def fig(name, caption):
    return {"src": f"pages/research/fig/{name}", "caption": caption, "source": f"Research/figures/{name}"}


def put(tab, title, claim, blocks, figures=None):
    srcs = []
    for b in blocks:
        srcs += b["meta"].get("source_files", [])
    for f in figures or []:
        srcs.append(f["source"])
    obj = {"meta": {"id": f"research_{tab}", "title": title, "topic": "site", "unit": "-",
                    "source_files": list(dict.fromkeys(srcs)), "script": rel(S), "generated_at": NOW,
                    "claim": claim},
           "blocks": blocks}
    if figures:
        obj["figures"] = figures
    bad = check_no_raw(obj)
    assert not bad, (tab, bad[:5])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"research_{tab}.json").write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
    FILES.append({"id": obj["meta"]["id"], "blocks": [b["meta"]["id"] for b in blocks]})


def ds(path):
    """Reuse an existing website dataset: returns (series, source_files, claim)."""
    d = rj(DATA / path)
    return d["series"], d["meta"]["source_files"] + [f"Website/data/{path}"], d["meta"].get("claim", "")


# ------------------------------------------------------------------ journey
def journey():
    tl = rj(DATA / "timeline/tl_milestones.json")
    ms = [it(p["what"], date=p["x"], source=p.get("source", "")) for p in tl["series"][0]["points"]]
    seen = {m["date"] + m["label"] for m in ms}
    later = [
        ("2026-10-23", "Quantisation ruled out as the board gap: host Q4_0 = Q8_0 (182/208), gap was an NPU runtime artefact", QFIX),
        ("2026-10-25", "Reasoner rsn_v1 (Qwen3.5-4B QLoRA): severity 91.9 %, label 87.8 %, JSON 98.7 %", TEACH),
        ("2026-11-04", "Evaluation day: 2B chat on CPU, 4B reports on NPU; critical alert 5.6 s, AI report ~28 s", TEACH),
        ("2026-11-16", "Domain agents agt_v3 topped up on 30,724 real windows; agt3_s0450 deployed", TOPUP),
        ("2026-11-18", "Reasoner part-2 candidate fails its gate (weighted delta -0.0044 < +0.02)", GATE_P2),
        ("2026-11-21", "Reasoner big top-up chain; v5 (rep50) wins chat 0.744 vs 0.513 and new families 0.933 vs 0.667", GATE_V5),
        ("2026-11-25", "Paper sets A-F frozen; leakage check passes (0 case/prompt overlaps)", LEAK_MD),
        ("2026-11-26", "Escalation study (historical numbers, superseded 29 Nov): full path 75.2 % vs cheap 25.5 % both-correct; skip rule + JSON repair deployed", SUMMARY),
        ("2026-11-27", "Early AI before the gate: no shape clears (flips 22-76 % vs 15 % limit); report repairs + AGREE line", EARLY_MD),
        ("2026-11-29", "Escalation rerun with today's app guards: full path 79.1 % vs causal cheap 58.2 % (post-hoc label rule) both-correct on 153; strict cheap template 25.5 %, label limited; severity 97.4 %, 0/88 missed criticals; 58 new 5+ cases added (44.8 %)", RR_MD),
    ]
    for d, w, s in later:
        if d + w not in seen:
            ms.append(it(w, date=d, source=s))
    ms.sort(key=lambda m: m["date"])
    put("journey", "Journey: from spec to a measured edge system",
        "From a spec on 17 Sep to a board-verified escalation study on 26 Nov",
        [cards("research_journey_milestones", "Milestones", ms, kind="timeline",
               sources=["Website/data/timeline/tl_milestones.json"])])


# ------------------------------------------------------------------ paper
def paper():
    r = rj(RES / "results.json")
    B = cn()["setB"]
    arms = [("cheap", "Cheap (agents + template)", "alt"), ("full", "Full (agents + reasoner)", "ours"),
            ("m2", "Reasoner without agents (Mode 2-fair)", "ref")]
    strata = [("2", "2"), ("3-4", "3-4"), ("5+ old (2 heat families)", "5+ old"), ("5+ new (6 families)", "5+ new"),
              ("B old 153", "B original 153"), ("B all", "B all 211")]
    s2 = []
    for a, name, role in arms:
        pts = []
        for st, lab in strata:
            v = B[st][a]
            pts.append(pt(lab, v["both"][0] / 100, lo=v["both"][1] / 100, hi=v["both"][2] / 100, n=v["n"],
                          sev=v["severity"][0] / 100, label=v["label"][0] / 100,
                          missed_critical=mc(v["missed_critical"])))
        s2.append(ser(name, pts, role))
    fo, co = B["B old 153"]["full"], B["B old 153"]["cheap"]
    b_rq2 = chart("research_paper_rq2", "RQ2: both label and severity correct, Set B, today's app logic (2026-11-29)",
                  "fraction", s2, [RERUN / "current_numbers.json", RR_MD],
                  f"Escalation pays at every N: {pc(co['both'])} -> {pc(fo['both'])} both-correct on the original 153 (p < 0.001)",
                  "bar", x="flagged domains N", ci="bootstrap 95 % from current_numbers.json",
                  caveat="Mode 2-fair looked best on the old 5+ slice (96.7 %) only because those 30 cases were 2 heat families with one gold label; on 58 new 5+ cases (6 families) it scores 41.4 % vs 44.8 % for the full path.")
    rq3 = r["rq3"]
    keep = ["never (cheap)", "agent uncertain", "rules-vs-agent disagree", "any critical", "critical OR disagree",
            "domains>=2", "domains>=2 OR disagree", "always (full)", "oracle"]
    p3 = [pt(k, rq3[k]["both"][0] / 100, esc_rate=rq3[k]["esc_rate"] / 100, lo=rq3[k]["both"][1] / 100,
             hi=rq3[k]["both"][2] / 100, cost_s=rq3[k]["cost"], recall=rq3[k]["recall"],
             precision=rq3[k]["precision"]) for k in keep if k in rq3]
    b_rq3 = chart("research_paper_rq3", "RQ3: escalation triggers, cost vs accuracy (all scored sets)", "fraction",
                  [ser("trigger", p3, "ours")], [RES / "results.json", RESULTS_MD],
                  "Historical (2026-11-26, approximated inputs): 'two or more domains' 70.2 % at 74 % escalation (always 69.8 %). Superseded by the 2026-11-30 Go-input table below: 'domains >= 2' now escalates 90.9 %, and the skip-all-normal rule is the better trigger",
                  "scatter", x="esc_rate", y="both-correct")
    rq1 = r["rq1"]
    p1c = [pt(k.split(" ")[0], v["cheap"], n=v["n"]) for k, v in rq1.items()]
    p1f = [pt(k.split(" ")[0], v["full"], n=v["n"], ratio=v["ratio"]) for k, v in rq1.items()]
    b_rq1 = chart("research_paper_rq1_host", "RQ1: host cost per incident by flagged domains", "s",
                  [ser("cheap path", p1c, "alt"), ser("full path", p1f, "ours")],
                  [RES / "results.json", RESULTS_MD], "Full path costs 1.6-3.7x the cheap path on the host",
                  "bar", x="flagged domains N")
    sets = [it("A", 200, "Real campus windows after the training cutoff, unscored (routing behaviour)", SUMMARY),
            it("B", "153 + 58", "Injected multi-domain events in real held-out windows (N = 2, 3-4, 5+); 58 new 5+ cases in 6 families added 2026-11-29", RR_MD),
            it("C", "50 + 1", "N = 1/2/4/8/12 flagged sensors x 10 windows on the board, plus 1 overflow probe", SUMMARY),
            it("D", 65, "50 real normal windows + 15 real sensor faults (negative controls)", SUMMARY),
            it("E", "host only", "Mode 2-fair arm (reasoner without agents), rerun 2026-11-29", RR_MD),
            it("F", 50, "Single-domain cases (30 injected with gold); forced full path", SUMMARY)]
    m2a, fa = B["B all"]["m2"], B["B all"]["full"]
    D = cn()["setD"]
    pl = rj(RERUN / "results.json")["per_label_5p"]["sensor_fault"]
    rqs = [it("RQ1 cost", "5-6x on board", "Board live: escalation costs 18-37 s per incident; host 1.6-3.7x", SUMMARY),
           it("RQ2 benefit", f"{pc(fo['both'])} vs {pc(co['both'])}",
              f"Full vs cheap both-correct on Set B (153, today's logic); severity {pc(fo['severity'])}, missed criticals {mc(fo['missed_critical'])}", RR_MD),
           it("RQ3 trigger", "skip all-normal", "Deployed app always escalates; with Go-derived inputs the all-normal skip gives 69.6 % vs always 64.5 % both-correct (B + D, n = 276), false alarms 8 % vs 36 %; domains >= 2 escalates 90.9 % and saves nothing. No accuracy gain beyond overlapping CIs", NX_MD),
           it("Agents matter", f"{pl['full']:.0f} % vs {pl['m2']:.0f} %",
              f"Sensor-fault label with vs without agents; false alarms {mc(D['full']['false_alarm'])} vs {mc(D['m2']['false_alarm'])}; both-correct gap not significant ({pc(m2a['both'])} vs {pc(fa['both'])}, p = 0.32)", RR_MD),
           it("Board = host", "73.9 % vs 75.2 %", "Set B both-correct on the board vs host under 2026-11-26 logic (historical), McNemar p = 0.88", BOARD_MD)]

    N = rj(ROOT / NX_RJ)
    s1, s2n, s3, s5, s6 = N["step1"], N["step2"], N["step3"], N["step5"]["groups"], N["step6_sdh"]
    ba = s1["B all"]
    tb = s2n["tables"]["cheap"]
    def tr(k):
        v = tb[k]
        return f"escalate {v['esc_rate']:.1f} %, both {v['both'][0]:.1f} % [{v['both_cl'][1]:.1f}, {v['both_cl'][2]:.1f}] (cluster CI), D false alarm {v['false_alarm_D']:.1f} %"
    nx = [
        it("Cheap label: honest gap", f"{ba['cheap_label'][0]:.1f} -> {ba['cheap_causal_label'][0]:.1f} vs full {ba['full_label'][0]:.1f} %",
           f"Set B 211 label accuracy. Cheap template {ba['cheap_label'][0]:.1f}; multi-domain causeToLabel fix {ba['cheap_fix_label'][0]:.1f}; driver-first causal rule {ba['cheap_causal_label'][0]:.1f} (POST-HOC, designed after the first fix underperformed); full {ba['full_label'][0]:.1f}. Gap ~56 vs 72 remains, McNemar full vs causal b={ba['mcnemar_full_vs_cheapcausal_both']['b']} c={ba['mcnemar_full_vs_cheapcausal_both']['c']} (both). Upper bound with any flagged sensor's cause {ba['any_label_upper_bound'][0]:.1f}. Go diff proposed, not applied", NX_MD),
        it("Set D: causal cheap beats full", f"{s1['D']['cheap_causal_both'][0]:.1f} vs {s1['D']['full_both'][0]:.1f} %", "Both-correct on 65 negative controls", NX_MD),
        it("Trigger: domains >= 2 (Go inputs)", f"{tb['domains>=2 (app, Go)']['esc_rate']:.1f} % escalation", tr("domains>=2 (app, Go)") + "; collinear with flagged domains >= 2 (phi 0.83) and identical to site-tree links with flagged domains", NX_MD),
        it("Trigger: all-normal skip (deployed)", f"{tb['deployed: not all-normal (Go skip)']['both'][0]:.1f} %", tr("deployed: not all-normal (Go skip)") + f"; always-full {tb['always (full)']['both'][0]:.1f} %, false alarm {tb['always (full)']['false_alarm_D']:.1f} %; recommended trigger, accuracy gain within overlapping CIs", NX_MD),
        it("Trigger: any critical / disagree", f"{tb['any critical (Go)']['esc_rate']:.1f} % / {tb['rules-vs-agent disagree (Go)']['esc_rate']:.1f} %", f"both {tb['any critical (Go)']['both'][0]:.1f} % / {tb['rules-vs-agent disagree (Go)']['both'][0]:.1f} %, recall {tb['any critical (Go)']['recall']} / {tb['rules-vs-agent disagree (Go)']['recall']}: cheaper but lose accuracy; oracle {tb['oracle']['both'][0]:.1f} % at {tb['oracle']['esc_rate']:.1f} % escalation", NX_MD),
        it("Skip rule on normal windows (live Go rule)", f"alarm {s3['D normal']['full_alarm'][0]:.0f} -> {s3['D normal']['live_alarm'][0]:.0f} %",
           f"Set D normal, n 50: both-correct {s3['D normal']['full_both'][0]:.0f} -> {s3['D normal']['live_both'][0]:.0f} %, {s3['D normal']['reasoner_s_saved_per_case']} s reasoner saved per case; Set B unchanged", NX_MD),
        it("Skip rule hidden critical", ", ".join(s3["F-injected"]["hidden_criticals"]), "F-024 (injected single-domain critical) is hidden by the skip: a real safety trade; 1 of 30 F-injected cases", NX_MD),
        it("Cluster-bootstrap CIs", f"{ba['full_both_cl'][1]:.1f}-{ba['full_both_cl'][2]:.1f} % full both", f"By source window, {ba['full_both_cl'][3]} clusters, Set B 211; wider than case CIs for cheap causal ({ba['cheap_causal_both_cl'][1]:.1f}-{ba['cheap_causal_both_cl'][2]:.1f} %)", NX_MD),
        it("Building split (not a true hold-out)", f"n = {s5['B | holdout KN+VN']['n']} (B)", "KN+VN subset is 10 cases (12 with Set D): too small to conclude; every building was seen in training (time split). No generalisation claim", NX_MD),
        it("SDH dataset: routing only", f"{s6['n']} windows, {s6['rooms']} rooms", f"Unscored: no labels, no accuracy claim. domains >= 2 would escalate {s6['escalation_rate_domains2_pct']} %, all-normal skip {s6['trigger_rate_pct']['Go all-normal skip']} %", NX_MD),
    ]
    b_next = cards("research_paper_next_1130", "Next-steps results (2026-11-30): cheap label, triggers, skip rule, building split, SDH", nx, kind="table", sources=[NX_MD, NX_RJ],
                   claim="Cheap label gap ~56 vs 72 %; the all-normal skip is the best trigger; the skip hides F-024; SDH is routing-only")
    lb = rj(ROOT / LB_RJ)
    sk = rj(ROOT / SK_RJ)["summary"]
    lbt = {r["metric"]: r for r in lb["table"]}
    lbn = [it(m, f"IIIT-H {r['IIIT-H']} | LBNL {r['LBNL']} | SDH {r['SDH']}", "INVALID v1 LBNL column (adapter artefact, do not cite); forced flags, role forcing, threshold confound, single-fault sim/lab", LB_MD)
           for m, r in lbt.items()]
    lbn.append(it("Boundary", "NOT established: LBNL v1 INVALID", "Audit 11-30: adapter ~60-70 %, campus cards ~20 %, gold design ~10 % of loss; v2 near zero; v3 (fixed tests) still poor: full path label+severity A 9.0 %, B 14.6-16.0 % (all 144), cheap 0 %; gap real, not pipeline bug; see proofs/2026-11-30_lbnl_v3/RESULTS_V3.md", LB_MD))
    lbn += [
        it("Skip live: normal stories", f"{sk['normal_stories'] - sk['normal_with_incident']}/{sk['normal_stories']} opened no incident", f"Measures 'live incidents only start from a rule flag'; {sk['normal_with_incident']} normal story opened a sensor_fault incident, not skipped", SK_RJ),
        it("Skip live: skip rule fired", f"{sk['normal_skipped']} times", f"Live saving not shown ({sk['reasoner_s_saved_total_est']} s); {sk['abnormal_skipped_WRONG']} abnormal wrongly skipped; F-024-like story opened a {sk['f024_severity'][0]} incident, not hidden. Code check 2026-11-30: rule status frozen at incident open (engine.go:901, reason.go:532); allNormal (reason.go:1435-1454) fires live only for a one-reading spike/dip back inside limits or a within-limits trend on a no-limit sensor; sustained warnings, criticals and sensor faults never skip. Offline 36 -> 8 % is a windowed-set result, not shown live", SK_RJ),
        it("Skip live: test limitation", f"{sk['abnormal_stories'] - sk['abnormal_with_incident']}/{sk['abnormal_stories']} abnormal stories opened no incident", f"{sk['stories']} stories, {sk['incidents']} incidents; 118-min feed with 4-of-8 gate: inconclusive on the skip; board test dropped (USB link unstable)", SK_RJ),
    ]
    b_lbnl = cards("research_paper_lbnl_skiplive", "INVALID v1: External validation (LBNL zero-shot) and live skip test (2026-11-30)", lbn, kind="table", sources=[LB_MD, LB_RJ, SK_RJ],
                   claim="LBNL v1 INVALID (audit 11-30: adapter flagged wrong sensors, campus cards ~20 %, gold design ~10 %); 1.4 % is not evidence of non-transfer; v3 (proofs/2026-11-30_lbnl_v3/RESULTS_V3.md): fixed tests, full path A 9.0 %, B 14.6 % strict / 16.0 % fair, cheap 0 %; SA bias 0 %; false alarm 53-58 %; campus models do not transfer zero-shot to RTU, fine-tune needed. Live skip test inconclusive")
    put("paper", "Paper: when should an edge system escalate to a reasoner?",
        f"Escalation raises both-correct from {pc(co['both'])} to {pc(fo['both'])} (today's app logic); '>= 2 domains' is a good trigger",
        [cards("research_paper_rqs", "Research questions and answers", rqs),
         cards("research_paper_sets", "Frozen test sets", sets, kind="table"),
         b_next, b_lbnl, b_rq2, b_rq3, b_rq1],
        [fig("fig_rq3_cost_accuracy.png", "RQ3: triggers on the cost-accuracy plane, oracle as frontier (2026-11-26 run)"),
         fig("fig_rq1_cost.png", "RQ1: cost of escalation")])


# ------------------------------------------------------------------ accuracy
def accuracy():
    agents = [
        it("v1 fine-tune (host)", "94.0 %", "pattern, vs 20.0 % base model and 68.0 % rules (150 windows)", "HANDBOOK.md#2.7"),
        it("v1 first NPU export (Genie w4a16)", "54.3 %", "pattern on 46 board windows", TEACH),
        it("GPTQ int4 + double-BOS fix", "82.6 % / 85.2 %", "pattern; 85.2 % on 54 windows", "HANDBOOK.md#2.7"),
        it("htpd Q4_0 (llama.cpp Hexagon)", "90.7 %", "pattern, 100 % JSON/policy (54 board windows)", "HANDBOOK.md#2.37"),
        it("v2 retrain (35,946 rows, 6 roles)", "73.8 % vs 42 %", "pattern at 40 min vs v1; false alarms 18 % vs 31 %; 3 h 82.5 % vs 88 % (p = 0.09)", "HANDBOOK.md#2.42"),
        it("B50 blend", "gate2 +61", "severity-weighted net gain, safety 16/16", TEACH),
        it("agt_v3 real top-up", "95.2 % vs 81.9 %", "status on real held-out campus (n 83) vs B50", TOPUP),
        it("agt3_s0450 (deployed)", "+0.071", "weighted delta vs reference s0300 (val/hard/tool), rule GOOD >= +0.02", AGT_R2),
    ]
    tm = rj(RES / "textmetrics.json")
    bs = rj(RES / "bertscore.json")
    bsk = {"p2": "p2", "fix60 (full_q4_0_prev)": "fix60", "v5 = rep50 (full_q4_0, deployed)": "v5 (deployed)", "r3c1": "r3c1"}
    short = {"p2": "p2", "fix60 (full_q4_0_prev)": "fix60", "v5 = rep50 (full_q4_0, deployed)": "v5 (deployed)", "r3c1": "r3c1"}
    order = ["r3c1", "p2", "fix60 (full_q4_0_prev)", "v5 = rep50 (full_q4_0, deployed)"]
    mser = []
    for metric, key in [("BLEU", "bleu"), ("ROUGE-L", "rougeL"), ("chrF", "chrf")]:
        mser.append(ser(metric, [pt(short[m], tm[m]["report"]["joined"][key],
                                    lo=tm[m]["report"]["joined"]["ci"][key][0],
                                    hi=tm[m]["report"]["joined"]["ci"][key][1], n=70) for m in order], "ours"))
    mser.append(ser("BERTScore F1 (rescaled)", [pt(short[m], bs[bsk[m]]["report"]["f1_rescaled"],
                                                   lo=bs[bsk[m]]["report"]["f1_rescaled_ci"][0],
                                                   hi=bs[bsk[m]]["report"]["f1_rescaled_ci"][1], n=70) for m in order], "alt"))
    b_text = chart("research_acc_text_metrics", "Reasoner reports: text similarity to gold (frozen gate set, n = 70)",
                   "score x100", mser, [RES / "textmetrics.json", RES / "bertscore.json", METRICS_MD],
                   "v5 (deployed) is best on every metric: BLEU 43.1, ROUGE-L 52.1, chrF 52.9, BERTScore 92.3",
                   "bar", caveat="Part of the gold text is self-distilled: similarity, not correctness")
    rows = []
    for m in order:
        t = tm[m]
        rows.append(it(short[m], body=None, source="Research/results/textmetrics.json",
                       report=[t["report"]["joined"]["bleu"], t["report"]["joined"]["rougeL"], t["report"]["joined"]["chrf"]],
                       chat_en=[t["chat_en"]["bleu"], t["chat_en"]["rougeL"], t["chat_en"]["chrf"]],
                       tool_chain=[t["tool_chain"]["bleu"], t["tool_chain"]["rougeL"], t["tool_chain"]["chrf"]],
                       valid_json=t["report"]["valid_json"],
                       bertscore_report=bs[bsk[m]]["report"]["f1"], bertscore_chat=bs[bsk[m]]["chat_en"]["f1"]))
    rows.append(it("domain agent agt3_s0450 (severity_reason, n 160)", source=METRICS_MD,
                   report=[83.3, 86.5, 84.9], bertscore_report=bs["domain agent agt3_s0450 (severity_reason)"]["severity_reason"]["f1"]))
    t_text = cards("research_acc_text_table", "Text metrics per model (BLEU / ROUGE-L / chrF; BERTScore F1)", rows,
                   kind="table", columns=["report", "chat_en", "tool_chain", "valid_json", "bertscore_report", "bertscore_chat"])
    reasoners = [
        it("rsn_v1 (Qwen3.5-4B QLoRA)", "91.9 % / 87.8 %", "severity / label on 150 held-out, JSON 98.7 %, 0 % ungrounded", TEACH),
        it("rsn_v2", "87.6 % vs 94.7 %", "severity on 106 RWH ids vs rsn_v1 -> rejected", "HANDBOOK.md#2.59"),
        it("rsn_v3 2B r2", "0.793 vs 0.919", "RWH severity vs 4B rsn_v1 -> reports gate FAIL; chat 0.737 vs 0.477 (won)", TEACH),
        it("r3c1", "58/70 valid", "report BLEU 21.7; oldest v3 4B", METRICS_MD),
        it("p2", "68/70 valid", "report BLEU 33.2; previous board model, kept as rollback", METRICS_MD),
        it("fix60", "70/70 valid", "report BLEU 38.8", METRICS_MD),
        it("v5 = rep50 (deployed)", "70/70 valid", "chat 0.744 vs 0.513, tool_chain 0.55 vs 0.25, new families 0.933 vs 0.667, report_all 0.775 vs 0.825 vs p2", GATE_V5),
    ]
    sev = []
    C = cn()
    B = C["setB"]
    for a, name in [("cheap", "cheap"), ("full", "full"), ("m2", "Mode 2-fair")]:
        pts = []
        for st, lab in [("B old 153", "153"), ("B all", "211")]:
            v = B[st][a]
            for k in ("label", "severity", "both"):
                pts.append(pt(f"{k} ({lab})", v[k][0] / 100, lo=v[k][1] / 100, hi=v[k][2] / 100, n=v["n"]))
        sev.append(ser(name, pts, "ours" if a == "full" else ("ref" if a == "m2" else "alt")))
    fo, fa = B["B old 153"]["full"], B["B all"]["full"]
    b_sev = chart("research_acc_sev_label", "Severity and label accuracy by path (Set B, today's app logic)", "fraction", sev,
                  [RERUN / "current_numbers.json", RR_MD],
                  f"Full path: severity {pc(fo['severity'])}, label {pc(fo['label'])} (n = 153); {pc(fa['severity'])} / {pc(fa['label'])} with the 58 new 5+ cases",
                  "bar")
    co, m2o, m2a, ca = B["B old 153"]["cheap"], B["B old 153"]["m2"], B["B all"]["m2"], B["B all"]["cheap"]
    n5 = B["5+ new (6 families)"]
    D = C["setD"]
    val = rj(RERUN / "results.json")["validity"]["full"]
    cur = [
        it("Both correct (label + severity), full path", pc(fo["both"]), "Set B original, n = 153 (" + ci(fo["both"]) + ")", RR_CN, model=NOWTAG),
        it("Severity, full path", pc(fo["severity"]), "Set B original, n = 153 (" + ci(fo["severity"]) + ")", RR_CN, model=NOWTAG),
        it("Label, full path", pc(fo["label"]), "Set B original, n = 153 (" + ci(fo["label"]) + ")", RR_CN, model=NOWTAG),
        it("Missed criticals, full path", mc(fo["missed_critical"]), "Set B original, critical cases", RR_CN, model=NOWTAG),
        it("Both correct, cheap path (agents + template)", pc(co["both"]), "Set B original, n = 153; McNemar vs full p < 0.001", RR_CN, model=NOWTAG),
        it("Both correct, full path, all of Set B", pc(fa["both"]),
           f"Set B 153 + 58 new 5+, n = 211; severity {pc(fa['severity'])}, missed criticals {mc(fa['missed_critical'])}; cheap {pc(ca['both'])}", RR_CN, model=NOWTAG),
        it("Both correct, new 5+ families (weakness)", pc(n5["full"]["both"]),
           "58 cases, 6 families; weak gold on water_leak (7 %) and crowd_big occupancy (9 %), see What didn't work", RR_MD, model=NOWTAG),
        it("Mode 2-fair (reasoner without agents), both correct", f"{pc(m2o['both'])} / {pc(m2a['both'])}",
           f"Set B 153 / 211; vs full {pc(fo['both'])} / {pc(fa['both'])}, McNemar p = 0.32 on 211 (not significant); needs agents for faults and false alarms", RR_MD, model="v5 without agent lines, 2026-11-29"),
        it("False alarms on normal windows", f"{mc(D['full']['false_alarm'])} full",
           f"Set D, 50 normal windows; Mode 2-fair {mc(D['m2']['false_alarm'])}, cheap {mc(D['cheap']['false_alarm'])}", RR_MD, model=NOWTAG),
        it("Valid reports after guards", f"{val['go'][0]:.1f} %",
           f"all 276 full-path reports (raw {val['raw'][0]:.1f} %); guards changed label in {val['label_changed']}/276, severity in {val['severity_changed']}/276", RR_MD, model=NOWTAG),
    ]
    b_cur = cards("research_acc_current", "Current numbers (2026-11-29 rerun, today's app logic)", cur, kind="table",
                  sources=[RR_CN, RR_RJ],
                  claim=f"Full path {pc(fo['both'])} both-correct vs cheap {pc(co['both'])}; severity {pc(fo['severity'])}; {mc(fo['missed_critical'])} missed criticals")
    hist = [
        it("rsn_v1 severity / label", "91.9 % / 87.8 %", "Reasoner alone on 150 held-out RWH cases (2026-10-25): a different test set and task, not comparable with Set B", TEACH, measure="reasoner gate (RWH)"),
        it("Domain agents host vs NPU", "94 % / 90.7 %", "Pattern accuracy of one domain agent (150 host windows; 54 board windows), not end-to-end incidents", "HANDBOOK.md#2.37", measure="single-agent pattern"),
        it("Set B on 2026-11-26", "75.2 % / 92.8 % / 6/88", "Both / severity / missed criticals on the same 153 cases before today's guards were ported; superseded by 79.1 % / 97.4 % / 0/88", SUMMARY, measure="end-to-end, old app logic"),
        it("Mode 2 '5+ 90 %'", "90 %", "30 cases from 2 heat families, all one gold label: an unfair slice; the fair 58-case 5+ set gives 41.4 % (full 44.8 %)", RR_MD, measure="unfair 5+ slice"),
        it("Board vs host Set B", "73.9 % vs 75.2 %", "Parity check under 2026-11-26 logic (p = 0.88): shows board = host, not current accuracy", BOARD_MD, measure="board/host parity"),
    ]
    b_hist = cards("research_acc_historical", "Older figures: historical, labelled by what they measure", hist, kind="table")
    setc = rj(RES / "setc_board.json")
    valid = [ser(mode, [pt(f"N={k}", v["valid"] / v["n"], k=v["valid"], n=v["n"]) for k, v in setc[mode].items()],
                 "ours" if mode == "adaptive" else "alt") for mode in ("forced", "adaptive")]
    b_valid = chart("research_acc_valid_rate", "Valid report rate on the board (Set C)", "fraction", valid,
                    [RES / "setc_board.json", BOARD_MD, SUMMARY],
                    "Forced-schema decoding: 20/50 valid; adaptive thinking: 48/50", "bar")
    tests = [it("Frozen gate set", 70, "report_all 40 + new_family 30; plus chat_en 40, tool_chain 20", METRICS_MD),
             it("Held-out cross-domain r4", 64, "8 per reasoning type of 720 held-out incidents", METRICS_MD),
             it("RWH / RWH-2 / dev", "150 / 150 / 120", "reasoner gate suites; chat dev v3 300", TEACH),
             it("Agent text gold", 160, "agt_v3 test_campus + test_unseen_layout", METRICS_MD),
             it("Paper Set B", "153 + 58", "injected multi-domain, real held-out windows; 58 new 5+ cases 2026-11-29", RR_MD)]
    put("accuracy", "Accuracy and models",
        f"Today: full path {pc(fo['both'])} both-correct, severity {pc(fo['severity'])}, {mc(fo['missed_critical'])} missed criticals (Set B 153, 2026-11-29); agents 90.7 % on the NPU; reasoner v5 best on every text metric",
        [b_cur, b_hist, cards("research_acc_agents", "Domain agent versions", agents, kind="timeline"),
         cards("research_acc_reasoners", "Reasoner versions", reasoners, kind="timeline"),
         b_text, t_text, b_sev, b_valid, cards("research_acc_testsets", "Test sets", tests, kind="table")])


# ------------------------------------------------------------------ latency
def latency():
    dom = [it("Sensor time (8-reading gate)", "40-55 min", "4 abnormal of 8 readings at 5 min; accepted for the prototype", TEACH),
           it("Critical fast path", "5.6 s", "breach -> incident, no NPU (2.6 s after a silent gap)", TEACH),
           it("AI report on the incident", "~28 s warm", "78 s cold after 4 h idle", TEACH),
           it("One agent request", "2.06 s", "was 2.59 s; memory-bandwidth bound (~84 % of NPU DMA roof)", TEACH),
           it("Reasoner swap", "2.80 s", "model load 3.67 -> 2.80 s with multithreaded repack", TEACH),
           it("Reasoner decode", "23.3 -> 9.1 s", "split decoding + verified drafts, same answers", TEACH),
           it("Skip rule (all normal)", "2.7 s vs 16.2 s", "hidden system check ends without a reasoner call", SUMMARY),
           it("Early look", "k = 3 readings", "provisional badge; full reading made independently; early AI off for the verdict", FOLLOW)]
    lad = [it("context 4096 -> 2048", "-721 ms/agent call", "14/14 identical", TEACH),
           it("early batch-window close", "-4 s", "per isolated incident", TEACH),
           it("persistent daemon (genied)", "3.64 -> 2.54 s", "per agent call", TEACH),
           it("htpd one NPU batch", "46-48 -> 20.7 s", "12 agents", TEACH),
           it("OPPOLL + split", "27.8 -> 21.6 s", "reasoner", TEACH),
           it("verified drafts + live corpus", "23.3 -> 9.1 s", "app AI 52.6 -> 27.0 s", TEACH),
           it("multithreaded repack", "3.67 -> 2.80 s", "reasoner load", TEACH)]
    s, src, _ = ds("latency/lat_chaos_genie_vs_htpd.json")
    b_htpd = chart("research_lat_htpd_batch", "htpd batching: 12-agent incident, Genie vs htpd", "s", s, src,
                   "~47 s -> 20.7 s for a 12-agent incident", "bar")
    setc = rj(RES / "setc_board.json")["adaptive"]
    sc = [ser("agents wall", [pt(int(k), v["agents_wall_s"], n=v["n"]) for k, v in setc.items()], "alt"),
          ser("reasoner wall", [pt(int(k), v["reasoner_wall_s"], n=v["n"]) for k, v in setc.items()], "ours"),
          ser("swap-in", [pt(int(k), v["swap_in_s"], n=v["n"]) for k, v in setc.items()], "ref")]
    b_setc = chart("research_lat_board_n", "Board cost vs flagged sensors N (Set C, adaptive, mean of 10)", "s", sc,
                   [RES / "setc_board.json", BOARD_MD, SUMMARY],
                   "Agents grow ~10 s per sensor (10 s at N=1, 123 s at N=12); reasoner only 30 -> 53 s; swap ~3 s",
                   "line", x="flagged sensors N", conditions="every case started <= 55 C, heated to 79-85 C: upper bounds")
    sk = rj(RES / "skip_rule.json")
    skp = [ser("Set D false alarms", [pt(k, v["D_false_alarm"]) for k, v in sk.items()], "ours"),
           ser("Set B both-correct", [pt(k, round(v["B_both"], 4)) for k, v in sk.items()], "alt"),
           ser("host s per case", [pt(k, round(v["host_s"], 2)) for k, v in sk.items()], "ref", unit="s")]
    b_skip = chart("research_lat_skip_rule", "Skip rule: skip the reasoner when every agent and rule says normal",
                   "fraction", skp, [RES / "skip_rule.json", SUMMARY],
                   "False alarms 42 % -> 12 %, Set B unchanged (75.2 % under 2026-11-26 logic), 1 F case hidden", "bar")
    put("latency", "Latency and batching",
        "Sensor time (40-55 min gate) dominates; compute cut by batching, split decoding, drafts and a fast path",
        [cards("research_lat_dominates", "Where the time goes", dom),
         cards("research_lat_ladder", "What made it faster", lad, kind="timeline"),
         b_htpd, b_setc, b_skip])


# ------------------------------------------------------------------ datasets
def datasets():
    lk = rj(RES / "leakage.json")
    data = [it("Training rows (deployed models)", "163,567", "agents + reasoner", LEAK_MD),
            it("Synthetic training rows", "140,690", "injected/generated", LEAK_MD),
            it("Real training rows (derived)", "22,877", "163,567 - 140,690", LEAK_MD),
            it("Agent v2 split", "35,946 / 1,947 / 2,965", "train / dev / test rows", "Website/data/dataset_v2/ds_roles.json"),
            it("Agent real top-up", "30,724 / 3,417", "real train / val windows (325 val groups)", TOPUP),
            it("Campus data", "174 sensors, 33.2 M readings", "8 domains, 12 months", "Website/data/use_case/uc_coverage.json"),
            it("Held-out sensors", 25, "1,221 test rows from sensors never trained on", "Website/data/dataset_v2/ds_heldout.json")]
    leak = [it("case ids vs training ids", len(lk.get("id_overlap") or []), "overlaps", "Research/results/leakage.json"),
            it("agent-prompt hashes vs training", 0, "overlaps (917 prompts)", LEAK_MD),
            it("real training rows after cutoff", 0, "cutoff 2025-12-11; eval windows start after it", LEAK_MD),
            it("evidence-block hashes", 2, "of 1,525 blocks overlap (low information)", LEAK_MD),
            it("verdict", "PASS", "no overlap", LEAK_MD)]
    s, src, cl = ds("agent_design/ad_window_headline.json")
    b_win = chart("research_ds_window_study", "Window study: pattern accuracy by window length", "fraction", s, src, cl, "bar")
    s2, src2, cl2 = ds("agent_design/ad_placement_curve.json")
    b_pl = chart("research_ds_placement", "Placement study: accuracy by event age", "fraction", s2, src2, cl2, "line")
    put("datasets", "Datasets and studies",
        "163,567 training rows (140,690 synthetic); frozen paper sets A-F with 0 leakage",
        [cards("research_ds_sizes", "Training data", data, kind="table"),
         cards("research_ds_leakage", "Leakage check (sets A, B, D, F)", leak, kind="table"),
         b_win, b_pl])


# ------------------------------------------------------------------ hardware
def hardware():
    s, src, cl = ds("accuracy/acc_quant_waterfall.json")
    b_q = chart("research_hw_quant", "Quantisation: host -> first NPU export -> fixes", "fraction", s, src, cl, "bar")
    steps = [it("Host fine-tune", "94 %", "pattern, laptop", TEACH),
             it("First device run", "67 %", "Genie, int4", TEACH),
             it("Double-BOS prompt fix", "83 %", "Genie adds its own BOS: most of the gap was the prompt", TEACH),
             it("GPTQ vs RTN int4 (host)", "74 % -> 89 %", "GPTQ recovered most int4 rounding loss", TEACH),
             it("htpd Q4_0", "90.7 %", "llama.cpp Hexagon, 54 board windows", "HANDBOOK.md#2.37"),
             it("Q4_0 vs Q8_0 (host)", "182 = 182 / 208", "Q4_0 costs nothing; board gap was a runtime artefact", QFIX)]
    s2, src2, cl2 = ds("accuracy/acc_device54_engines.json")
    b_eng = chart("research_hw_engines", "Genie -> htpd on 54 board windows", "fraction", s2, src2, cl2, "bar")
    par = [it("Host Q4_0 = board", "207/208", "rows agree for v2 agents", "HANDBOOK.md#2.45"),
           it("Set B on board vs host", "73.9 % vs 75.2 %", "Parity under 2026-11-26 logic (historical): McNemar p = 0.88; 41 % of answers differ, error count does not", BOARD_MD),
           it("Thermals in Set C", "<= 55 -> 79-85 C", "every case started cold: timings are upper bounds", SUMMARY),
           it("Decode roof", "49.3 GB/s", "3B agents ~84 % of the 59 GB/s NPU DMA ceiling", TEACH)]
    put("hardware", "Edge hardware and NPU",
        "94 % host -> 67 % first device -> 83 % (BOS fix) -> 90.7 % htpd Q4_0; board = host",
        [cards("research_hw_steps", "Closing the quantisation gap", steps, kind="timeline"), b_q, b_eng,
         cards("research_hw_parity", "Board = host", par)])


# ------------------------------------------------------------------ negatives
def negatives():
    e = rj(RES / "early_ai_v5.json")["shapes"]
    es = []
    for shape, v in e.items():
        pts = [pt(int(k), bk["flip"], n=bk.get("paired")) for k, bk in sorted(v["by_k"].items(), key=lambda x: int(x[0]))
               if bk.get("flip") is not None and int(k) < 8]
        es.append(ser(shape, pts, "alt"))
    es.append(ser("limit", [pt(k, 0.15) for k in range(3, 8)], "ref"))
    b_e = chart("research_neg_early_ai", "Early AI: verdict flips vs the full gate, by shape and k", "fraction", es,
                [RES / "early_ai_v5.json", EARLY_MD], "No shape clears at any k = 3-7 (limit 15 %)", "line",
                x="readings k")
    items = [it("Early AI before the gate", "22-76 % flips", "vs 15 % limit; 440 groups, 1,102 AI runs; stays off", EARLY_MD),
             it("Retrieval (past incidents)", "75.2 -> 74.5 %", "both-correct under 2026-11-26 logic, p = 1.0; reasoner never called incident tools", EXTRA34),
             it("Label-bias prompt (agent cause marked 'local guess')", "69.7 = 69.7 %", "both-correct on Set B 211, McNemar p = 1.0: no gain, not shipped (2026-11-29)", RR_MD),
             it("New 5+ families (honest weakness)", "44.8 %", "both-correct on 58 new 5+ cases. water_leak 7 %: those windows also hold a real substation power-factor dip (~0.78), so the gold is ambiguous and the reasoner reports the PF issue. crowd_big occupancy 9 %: read as HVAC. sensor_fault 100 %", RR_MD),
             it("Mode 2 'better at 5+' (unfair slice)", "96.7 -> 41.4 %", "the 90 %+ came from 30 cases of 2 heat families with one gold label; on 58 fair 5+ cases Mode 2-fair scores 41.4 % vs full 44.8 %, sensor_fault 9 % vs 100 %", RR_MD),
             it("rsn_v2", "87.6 vs 94.7 %", "severity vs rsn_v1 on 106 RWH; invented a location -> rejected", "HANDBOOK.md#2.59"),
             it("rsn_v3 p2 part-2 fine-tune", "-0.0044", "weighted delta (needs >= +0.02) -> gate FAIL", GATE_P2),
             it("LADE lookahead decoding", "-14 % time", "but corrupted answers ('flatline/sensor_fault' -> 'flat78/normal')", "HANDBOOK.md#2.14"),
             it("Local 4B text judge", "decoy 1.30 vs cheap 1.40", "wrong-case decoy scored almost as high: judge not valid", RESULTS_MD)]
    put("negatives", "What did not work",
        "Early AI, retrieval, the label-bias prompt, rsn_v2, p2 part-2, LADE and the local judge failed on evidence; new 5+ families stay weak (44.8 %)",
        [cards("research_neg_items", "Important negatives", items), b_e],
        [fig("fig_early_ai_flip.png", "Early AI: flip rate by shape and k")])


# ------------------------------------------------------------------ safety
def safety():
    s, src, cl = ds("agent_design/ad_policy_gate.json")
    b_pg = chart("research_safe_policy_gate", "Policy gate with transparent repairs", "fraction", s, src, cl, "bar")
    ag = chart("research_safe_agree", "AGREE fact line: corroborated heat read as critical (v5, board prompts)", "fraction",
               [ser("critical (correct)", [pt("original", 27 / 32, k=27, n=32), pt("+ AGREE first wording", 31 / 31, k=31, n=31),
                                           pt("+ AGREE final wording", 23 / 24, k=23, n=24)], "ours")],
               [FOLLOW], "27/32 -> 31/31 -> 23/24 critical", "bar")
    sk = rj(RES / "skip_rule.json")
    items = [it("Report repairs", "74 %", "156 of 210 rejected reports had only repairable errors (upper bound)", FOLLOW),
             it("Board rejections", "43 / 568", "7.6 %, 8 were htpd down -> ~6 % model output", FOLLOW),
             it("Skip rule", f"{round(sk['full']['D_false_alarm']*100)} % -> {round(sk['skip']['D_false_alarm']*100)} %",
                "false alarms on normal windows; 10 % on the board", "Research/results/skip_rule.json"),
             it("Missed criticals", "0/88", "full path, Set B original, today's app logic (was 6/88 on 2026-11-26); 7/116 with the 58 new 5+ cases", RR_MD),
             it("Go guards on 276 reports", "10 label / 14 severity", "changes by post-processing vs raw model output: the model does the work, guards fix edge cases", RR_MD),
             it("New board guards 2026-11-29", "3 guards", "stale/impossible value (recovered peak), false 'second meter agrees', calm story replaced when a reading is beyond critical; checked on the board", GUARDS),
             it("Lenient JSON repair", "1 of 50", "trailing-comma slip no longer invalidates a report", SUMMARY),
             it("rsn_v1 grounding", "0 %", "ungrounded / unit errors / actuation / injection", TEACH),
             it("Human in the loop", "0 automatic actions", "every action needs operator approval", "Website/data/use_case/uc_human_in_loop.json")]
    put("safety", "Safety and grounding",
        "Policy gate + repairs keep sound diagnoses (74 % of rejects repairable); skip rule cuts false alarms 42 -> 12 %",
        [cards("research_safe_items", "Guards and their effect", items), b_pg, ag])


# ------------------------------------------------------------------ impact
def impact():
    blocks = []
    for f, kind in [("uc_breaches_need_action", "bar"), ("uc_alert_reduction", "bar"), ("uc_time_to_insight", "bar"),
                    ("uc_cross_domain", "bar"), ("uc_coverage", "bar"), ("uc_edge_offline", "cards")]:
        d = rj(DATA / "use_case" / f"{f}.json")
        m = d["meta"]
        b = {"meta": {"id": "research_impact_" + f[3:], "title": m["title"], "unit": m.get("unit"),
                      "source_files": m["source_files"] + [f"Website/data/use_case/{f}.json"],
                      "claim": m.get("claim", ""), "chart": (m.get("chart") or {}).get("type", kind)
                      if isinstance(m.get("chart"), dict) else kind},
             "series": d.get("series", [])}
        for k in ("table", "items"):
            if k in d:
                b[k] = d[k]
        blocks.append(b)
    put("impact", "Impact and use cases", "20,538 breaches -> 7,767 persistent -> 2,190 persistent and critical",
        blocks)


# ------------------------------------------------------------------ decisions
def decisions():
    items = [
        it("Everything on the board, no cloud", body="privacy, offline, seconds", source=TEACH),
        it("One fine-tuned 3B for all domain roles", body="20 % -> 94 %; two resident models reboot the board", source=TEACH),
        it("llama.cpp Hexagon (htpd), not Genie", body="Genie dropped batching; GPU no batch gain", source=TEACH),
        it("4 h window, 8-reading gate", body="best window (64 %); young events misread (42 % at 40 min)", source=WIN),
        it("Ship agents v2 despite the 3 h miss", body="40 min 42 -> 73.8 %; false alarms 31 -> 18 %", source=TEACH),
        it("Reasoner = Qwen3.5-4B after P0 benchmark", body="best total score vs 2B and own 3B", source=TEACH),
        it("Reject rsn_v2", body="accuracy before latency (severity 87.6 vs 94.7 %)", source=TEACH),
        it("Split decoding + verified drafts", body="fewer sequential steps, identical answers", source=TEACH),
        it("Critical fast path; keep the gate otherwise", body="early AI unreliable; criticals cannot wait", source=TEACH),
        it("Reasoner on NPU, not GPU", body="GPU 2.5x slower", source=TEACH),
        it("Agents top-up on real windows (agt_v3)", body="real held-out status 81.9 -> 95.2 %", source=TOPUP),
        it("Deploy reasoner v5 (rep50), p2 as fallback", body="chat, tools and new families up; report_all slightly down", source=GATE_V5),
        it("Escalate on >= 2 domains", body="70.2 % at 74 % escalation, recall 0.92", source=SUMMARY),
        it("Keep agents; no switch to Mode 2", body="2026-11-29: without agents sensor_fault label 9 vs 100 %, false alarms 24/50 vs 16/50, severity 88.6 vs 93.4 % (Set B 211); both-correct gap not significant (p = 0.32)", source=RR_MD),
        it("Do not ship the label-bias prompt", body="69.7 = 69.7 % both-correct, p = 1.0", source=RR_MD),
        it("Skip reasoner when all agents and rules say normal", body="false alarms 42 -> 12 %, Set B unchanged", source=SUMMARY),
        it("Adaptive thinking instead of forced schema", body="valid reports 20/50 -> 48/50 on the board", source=SUMMARY),
        it("Early AI stays off; early look badge only", body="flips 22-76 % > 15 %; full reading independent", source=EARLY_MD),
        it("Repair, not reject, mechanical report slips", body="74 % of rejects repairable", source=FOLLOW),
        it("AGREE fact line for corroborated heat", body="27/32 -> 23/24 critical, guard kept as backstop", source=FOLLOW),
        it("Host GGUF as proxy for the board", body="207/208 rows agree; Set B 73.9 vs 75.2 % (2026-11-26 logic)", source=BOARD_MD),
        it("Human approval for every action", body="no actuation path", source=TEACH),
    ]
    put("decisions", "Research decisions", "Model, data and method decisions, each with its evidence",
        [cards("research_decisions_items", "Decisions", items, kind="table")])


def copy_figs():
    FIGDST.mkdir(parents=True, exist_ok=True)
    for f in FIGS:
        shutil.copy2(FIGSRC / f, FIGDST / f)


def main():
    copy_figs()
    for fn in (journey, paper, accuracy, latency, datasets, hardware, negatives, safety, impact, decisions):
        fn()
    print(f"site_research: {len(FILES)} files")
    for f in FILES:
        print(" ", f["id"], "->", ", ".join(f["blocks"]))


if __name__ == "__main__":
    main()
