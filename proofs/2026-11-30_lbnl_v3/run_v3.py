# v2 copy of 2026-11-30_lbnl/lbnl_run.py (paths only changed; arm patches via v2wrap.py). GENERATED from proofs/2026-11-30_next/ext_run.py (lbnl_run.py): data dir = 2026-11-30_lbnl/ext/work; arms cheap + full + m2 (e).
"""rerun.py: escalation-paper rerun (2026-11-29) on Set B (old 153 + new 5+) + Set D with today's app logic. Reuses the paper harness
(proofs/2026-11-26_paper: run_case.py agents phase / GPU lock / server, pcase.py prompts) with D.PAPER pointed here, plus:
  - prompt facts added since the paper run: AGREE + RECOVERED lines (gopost.add_prompt_facts, Go reportfix.go agreeLines / recoveredLines)
  - arms: full (agents + reasoner), full_lb (agent cause marked '(local guess, one sensor)', LB_GO_PATCH.md), e = Mode 2-fair (reasoner, no
    agent lines, no tools), cheap / cheap_x offline
  - merge: every reasoner arm scored raw (paper rule) and with the Go post-processing port (gopost.py)
Phases (resumable, JSONL under runs/<tag>/): agents -> full -> lb -> e -> merge. ONE model on the GPU at a time.
  python rerun.py --tag main [--limit 3] --phase all"""
import argparse, hashlib, json, os, sys, time, urllib.request
_ME = os.path.dirname(os.path.abspath(__file__)); HERE = _ME + "/ext/work"; _Q = _ME.rsplit("/proofs/", 1)[0]; PAPER = _Q + "/proofs/2026-11-26_paper"
sys.path.insert(0, PAPER); sys.path.insert(0, _Q + "/proofs/2026-11-29_rerun")
ap = argparse.ArgumentParser()
ap.add_argument("--tag", required=True)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--ids", default="")
ap.add_argument("--phase", default="all")
A = ap.parse_args()
import pdata as D  # noqa: E402
D.PAPER = HERE
sys.argv = ["run_case.py", "--tag", A.tag, "--sets", "B,D"] + (["--limit", str(A.limit)] if A.limit else [])
RUN = "%s/runs/%s" % (HERE, A.tag); os.makedirs(RUN, exist_ok=True)
if A.ids and not os.path.exists(RUN + "/cases_selected.json"):
    json.dump(A.ids.split(","), open(RUN + "/cases_selected.json", "w"))
import run_case as RC  # noqa: E402
import pcase as P  # noqa: E402


def _gpu_temp():     # run_case.gpu_temp did int("55.00") -> ValueError -> None (cooling guard never fired); parse as float
    try:
        return int(float(RC.subprocess.check_output(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"]).decode().strip()))
    except Exception:
        return None


RC.gpu_temp = _gpu_temp
import gopost as GP  # noqa: E402
J = lambda o: json.dumps(o, ensure_ascii=False)
LB_TAG = " (local guess, one sensor)"


def hb(phase, i, n, extra=""):
    t = time.strftime("%Y-%m-%d %H:%M:%S")
    open(RUN + "/HEARTBEAT", "w").write("%s phase=%s %d/%d %s pid=%d\n" % (t, phase, i, n, extra, os.getpid()))
    if i == n or i % 10 == 0:
        open(RUN + "/progress.log", "a").write("%s %s %d/%d %s\n" % (t, phase, i, n, extra))


def gp_sensors(c, a):
    P_ = P.place_env(c["id"])
    return [dict(ref=s["ref"], role=s["sdef"]["role"], metric=s["sdef"]["metric"], node=s["sdef"]["node"], loc=P_.loc(P_.host.get(s["sdef"]["node"], P_.room)),
                 context=not s["flagged"], xs=[float(x) for x in s["hist"][-48:]], end=c["end"], rule=s["rule"]) for s in a["sensors"]]


def lb_mark(user):
    """agent lines of flagged sensors WITH an LLM agent (followed by an 'agent data:' line, Go cx.AgentData[s.Ref]): cause marked as a local guess"""
    L = user.split("\n")
    for i in range(len(L) - 1):
        if L[i].startswith("  agent: pattern=") and L[i + 1].startswith("  agent data:") and " confidence=" in L[i]:
            L[i] = L[i].replace(" confidence=", LB_TAG + " confidence=", 1)
    return "\n".join(L)


def build_user(c, a, findings, mode):
    fnd = {s["ref"]: findings.get("%s:%s" % (c["id"], s["ref"]), (None, False)) for s in a["sensors"] if s["flagged"] and s["prompt"]}
    user, sens, ctx = P.render_reasoner(c, a, fnd)
    user, extra = GP.add_prompt_facts(user, gp_sensors(c, a))
    if mode == "lb":
        user = lb_mark(user)
    elif mode == "e":
        user = "\n".join(l for l in user.split("\n") if not (l.startswith("  agent") or l.startswith("  - ")))
    return user, extra


OUTF = {"full": "reasoner_out.jsonl", "lb": "reasoner_lb_out.jsonl", "e": "reasoner_e_out.jsonl"}
_patched = {}


def phase_reasoner(cases, modes):
    import rb_local as RB
    if not _patched:
        _Req = urllib.request.Request

        def _req(url, data=None, *a, **k):
            if data and ("/v1/chat/completions" in url or url.endswith("/apply-template")):
                d = json.loads(data); d.setdefault("chat_template_kwargs", {})["enable_thinking"] = True; data = json.dumps(d).encode()
            return _Req(url, data, *a, **k)
        urllib.request.Request = _req
        _chat = RB.Client.chat

        def chat(self, *a, **k):
            msg, tim, dt_ = _chat(self, *a, **k)
            c = msg.get("content") or ""
            if "</think>" in c and not msg.get("tool_calls"):
                i = c.find("</think>"); th = c[:i].strip(); th = th[len("<think>"):].strip() if th.startswith("<think>") else th
                msg = dict(msg, content=c[i + len("</think>"):].lstrip(), reasoning_content=((msg.get("reasoning_content") or "") + th).strip())
            if (msg.get("reasoning_content") or "").strip():
                _patched["thinks"].append(msg["reasoning_content"].strip())
            return msg, tim, dt_
        RB.Client.chat = chat
        _patched["thinks"] = []
    todo = {}
    for m in modes:
        out = RUN + "/" + OUTF[m]
        done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()
        todo[m] = [c for c in cases if c["id"] not in done]
    if not any(todo.values()):
        print("reasoner: all done", modes, flush=True); return
    tools = json.load(open(RC.TOOLS, encoding="utf-8"))["incident_v4"]
    findings = RC.load_findings(); sysmsg = P.system_prompt()

    class ToolExec:      # EMPTY frozen corpus (paper LEAKAGE.md): identical to run_case.py
        def run(self, name, args):
            if name == "related_context":
                return {"related": [], "blocks": [], "note": "every related sensor is already in the prompt"}
            if name == "get_action_history":
                return {"items": [], "note": "no past incidents or maintenance recorded for these sensors in the last 90 days"}
            if name == "get_sensor_history":
                return {"summary": [], "note": "no stored readings beyond the incident window", "coverage": {"source": "device", "complete": False}}
            return {"items": [], "note": "no matching incidents"}
    with RC.GpuLock():
        open(RC.LOCK, "w").write("paper_run rerun reasoner %s pid=%d\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), os.getpid()))
        log = open(RUN + "/server_reasoner.log", "a")
        env = dict(os.environ, LD_LIBRARY_PATH=RC.LC + "/bin")
        srv = RC.subprocess.Popen([RC.LC + "/bin/llama-server", "-m", RC.RSN_MODEL, "-ngl", "99", "-cram", "256", "-c", "12288", "-np", "1", "--jinja", "-t", "2", "-tb", "2",
                                   "--host", "127.0.0.1", "--port", str(RC.PORT), "--no-webui"], stdout=log, stderr=RC.subprocess.STDOUT, env=env)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen("http://127.0.0.1:%d/health" % RC.PORT, timeout=3); break
                except Exception:
                    time.sleep(3)
            cli = RB.Client(RC.PORT, 1500)
            first = True
            for m in modes:                 # one model load for all reasoner arms (same GGUF)
                n = len(todo[m])
                for k, c in enumerate(todo[m]):
                    a = P.assemble(c)
                    user, extra = build_user(c, a, findings, m)
                    RC.cool(); temp = RC.gpu_temp(); del _patched["thinks"][:]
                    t0 = time.time()
                    res = RB.run_loop(cli, ToolExec(), sysmsg, [{"role": "user", "content": user}], (None if m == "e" else tools), max_tokens=1500)
                    rec = dict(id=c["id"], mode=m, user=user, facts=extra, system_sha=hashlib.md5(sysmsg.encode()).hexdigest(), wall_s=round(time.time() - t0, 2),
                               calls=res["calls"], final=res["final"], turns=res["turns"], think="\n".join(_patched["thinks"]), start_temp_c=temp, cold=first)
                    first = False
                    open(RUN + "/" + OUTF[m], "a", newline="\n").write(J(rec) + "\n")
                    hb("reasoner_" + m, k + 1, n, "%s %.1fs gpu %sC" % (c["id"], rec["wall_s"], temp))
        finally:
            srv.terminate()
            try:
                srv.wait(30)
            except RC.subprocess.TimeoutExpired:
                srv.kill()
            log.close()
            open(RC.LOCK, "w").write("paper_run done\n")


def score_arm(raw_text, ss, calls, fallback):
    """-> dict(raw=report by the paper rule, go=report after the Go post-processing port, valid_raw, valid_go, notes)"""
    pr = RC.parse_report(raw_text)
    vraw = bool(pr) and pr.get("label") in RC.LABELS and pr.get("severity") in RC.SEVS
    rep, errs, reps = GP.check_report(raw_text)
    if rep is not None and not errs:
        go, notes = GP.postprocess(rep, ss, calls); vgo = True
    else:
        go, notes, vgo = fallback, ["invalid: " + "; ".join(errs)], False
    keep = lambda r: None if r is None else {k: r.get(k) for k in ("label", "severity", "title", "affected_domains", "confidence", "needs_more_data")}
    return dict(raw=keep(pr if vraw else fallback), go=keep(go), valid_raw=vraw, valid_go=vgo, go_notes=notes, go_repairs=reps)


def phase_merge(cases):
    RC.phase_merge(cases)        # paper record (agents, triggers, cheap, cheap_x, full raw) -> records.jsonl; extended below
    base = {json.loads(l)["id"]: json.loads(l) for l in open(RUN + "/records.jsonl")}
    outs = {}
    for m, f in OUTF.items():
        p = RUN + "/" + f
        outs[m] = {json.loads(l)["id"]: json.loads(l) for l in open(p)} if os.path.exists(p) else {}
    findings = RC.load_findings()
    recs = []
    for c in cases:
        r = base[c["id"]]; a = P.assemble(c); ss = gp_sensors(c, a)
        calls = {}
        for s in a["sensors"]:
            if s["flagged"] and s["prompt"]:
                f, ok = findings.get("%s:%s" % (c["id"], s["ref"]), (None, False))
                if f is not None and ok:
                    calls[s["ref"]] = f
        r["n_domains_gold"] = (c.get("gold") or {}).get("n_domains"); r["added"] = c.get("added")
        r["arms"] = {}
        for m, nm in (("full", "full"), ("lb", "full_lb"), ("e", "m2")):
            o = outs[m].get(c["id"])
            if not o:
                continue
            raw = (o.get("final") or {}).get("content") if o.get("final") else None
            fb = r["cheap_x"] if m != "e" else None          # m2: no agents -> an invalid report counts as no report (paper rule)
            sc = score_arm(raw, ss, (calls if m != "e" else {}), fb)
            turns = o.get("turns") or []
            sc.update(wall_s=o.get("wall_s"), prefill_tokens=sum(t.get("prompt_n") or 0 for t in turns), decode_tokens=sum(t.get("predicted_n") or 0 for t in turns),
                      think_on=bool(o.get("think")), n_tool_calls=len(o.get("calls") or []), facts=o.get("facts"))
            r["arms"][nm] = sc
        r["arms"]["cheap"] = dict(raw=r["cheap"], go=r["cheap"]); r["arms"]["cheap_x"] = dict(raw=r["cheap_x"], go=r["cheap_x"])
        r["reasoner"] = {k: v for k, v in r["reasoner"].items() if k not in ("think", "turns")}     # keep the record lean; full text in reasoner_*_out.jsonl
        recs.append(r)
    open(RUN + "/records.jsonl", "w", newline="\n").write("".join(J(r) + "\n" for r in recs))
    print("merged", len(recs), "->", RUN + "/records.jsonl", flush=True)


def main():
    cases = RC.load_cases()
    print(time.strftime("%H:%M:%S"), "cases:", len(cases), "phase", A.phase, flush=True)
    ph = A.phase
    if ph in ("agents", "all"):
        hb("agents", 0, len(cases)); RC.phase_agents(cases); hb("agents", len(cases), len(cases))
    if ph in ("reasoner", "all"):
        phase_reasoner(cases, ["full", "e"])      # SDH: cheap + full + m2 only (no full_lb)
    if ph in ("merge", "all"):
        phase_merge(cases); hb("merge", 1, 1)
    open(RUN + "/DONE", "w").write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")


if __name__ == "__main__":
    main()
