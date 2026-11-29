"""shared helpers for proofs/2026-11-30_next (WSL ~/venvs/rsn python). SMOKE=1 -> 3 cases, outputs under smoke/."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
Q = HERE.rsplit("/proofs/", 1)[0]
RERUN = Q + "/proofs/2026-11-29_rerun"; PAPER = Q + "/proofs/2026-11-26_paper"
SMOKE = os.environ.get("SMOKE") == "1"
OUT = os.environ.get("NX_OUT") or (HERE + ("/smoke" if SMOKE else "/work")); os.makedirs(OUT, exist_ok=True)
SEED = 26112601
J = lambda o: json.dumps(o, ensure_ascii=False)
C2L = json.load(open(RERUN + "/cause_to_label.json"))          # Go reason.go causeToLabel (rerun export)
SEVR = {"normal": 0, "warning": 1, "sensor_fault": 2, "critical": 3}


def rj(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def wj(p, rows):
    open(p, "w", newline="\n").write("".join(J(r) + "\n" for r in rows))


def records():
    R = rj(RERUN + "/runs/main/records.jsonl")
    return R[:3] if SMOKE else R


def asm():
    return {r["id"]: r for r in rj(OUT + "/cases_asm.jsonl")}


def okr(rep, gold, what="both"):
    if rep is None:
        return False
    L_, S_ = rep.get("label") == gold["label"], rep.get("severity") == gold["severity"]
    return {"both": L_ and S_, "label": L_, "sev": S_}[what]


def ci(v, B=2000, seed=SEED):
    v = np.array([bool(x) for x in v], float)
    if not len(v):
        return [None, None, None]
    bs = np.random.default_rng(seed).choice(v, (B, len(v))).mean(1)
    return [round(100 * v.mean(), 1), round(100 * np.percentile(bs, 2.5), 1), round(100 * np.percentile(bs, 97.5), 1)]


def cci(v, cl, B=2000, seed=SEED):
    """cluster bootstrap: resample source windows (cl = cluster id per case) with replacement"""
    v = np.array([bool(x) for x in v], float)
    if not len(v):
        return [None, None, None, 0]
    ks = sorted(set(cl)); idx = {k: [i for i, c in enumerate(cl) if c == k] for k in ks}
    s = np.array([v[idx[k]].sum() for k in ks]); n = np.array([len(idx[k]) for k in ks], float)
    rng = np.random.default_rng(seed); pick = rng.integers(0, len(ks), (B, len(ks)))
    bs = s[pick].sum(1) / n[pick].sum(1)
    return [round(100 * v.mean(), 1), round(100 * np.percentile(bs, 2.5), 1), round(100 * np.percentile(bs, 97.5), 1), len(ks)]


def cluster_of(r):
    """source-window cluster = IST calendar day of the window end. Every case has a distinct end time, but 12-h windows on the
    same day share the same underlying campus readings (weather, occupancy, baselines), so cases are clustered by day."""
    return str((int(r["end"]) + 19800) // 86400)


def mcnemar(a, b):
    n10 = sum(1 for x, y in zip(a, b) if x and not y); n01 = sum(1 for x, y in zip(a, b) if y and not x); n = n10 + n01
    if n == 0:
        return dict(b=n10, c=n01, p=1.0)
    k = min(n10, n01)
    return dict(b=n10, c=n01, p=round(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n), 4))


f = lambda t: "-" if t[0] is None else "%s [%s, %s]" % tuple(t[:3])
