"""freeze_5plus.py: rerun sets = the frozen paper sets (A, D, F byte-identical copies; B = the old 153 cases unchanged) + new 5+ cases B-153..
from pinject5.FAMS_5. Same rules as freeze_sets.py: deterministic seed (26112629 for the new cases; the paper's 26112601 is not re-drawn so the
old cases stay byte-identical), 15-min slots after cutoff + 12 h, >= 20 min from every used window end (old sets included), heat/day families
08-19 h. Writes sets/{A,B,D,F}.jsonl + MANIFEST.json under the rerun dir."""
import collections, hashlib, json, os, random, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE.replace("2026-11-29_rerun", "2026-11-26_paper"))
import pdata as D, pcore as C  # noqa: E402
import pinject5 as I5  # noqa: E402

SRC = D.PAPER + "/sets"; OUT = HERE + "/sets"; os.makedirs(OUT, exist_ok=True)
R = random.Random(26112629)
T0 = D.CUTOFF + 12 * 3600
SLOTS = list(range(T0 - T0 % 900 + 900, D.DATA_END - 300, 900))
old = {n: [json.loads(l) for l in open("%s/%s.jsonl" % (SRC, n))] for n in "ABDF"}
used = [c["end"] for n in old for c in old[n]]
free = lambda T, sep=1200: all(abs(T - u) >= sep for u in used)
ist = lambda e: C.dtime(e).strftime("%Y-%m-%d %H:%M IST")
new = []
for name, (fn, strat, cnt, hrs) in I5.FAMS_5.items():
    got = tries = 0
    while got < cnt and tries < 8000:
        tries += 1
        T = R.choice(SLOTS)
        if not free(T) or (hrs and not hrs[0] <= C.dtime(T).hour <= hrs[1]):
            continue
        try:
            r = fn(R, T)
        except KeyError:
            continue
        used.append(T)
        new.append(dict(id="", set="B", kind="injected", family=name, stratum=strat, end=T, end_ist=ist(T), series=r["series"], flagged=r["flagged"],
                        gold=r["gold"], params=r["params"] or {}, added="2026-11-29"))
        got += 1
    print(name, got, "/", cnt, "tries", tries)
R.shuffle(new)
for i, c in enumerate(new):
    c["id"] = "B-%03d" % (len(old["B"]) + i)
man = {"seed_old": 26112601, "seed_new": 26112629, "cutoff_epoch": D.CUTOFF, "min_window_end_epoch": T0, "files": {},
       "note": "A, D, F and B-000..B-152 byte-identical to proofs/2026-11-26_paper/sets; B-153.. new 5+ families (pinject5.py)"}
for n in "ADF":
    shutil.copyfile("%s/%s.jsonl" % (SRC, n), "%s/%s.jsonl" % (OUT, n))
with open(OUT + "/B.jsonl", "w", newline="\n") as f:
    f.write(open(SRC + "/B.jsonl", encoding="utf-8").read())
    f.write("".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in new))
for n in "ABDF":
    p = "%s/%s.jsonl" % (OUT, n); rows = [json.loads(l) for l in open(p)]
    man["files"][n] = dict(sha256=hashlib.sha256(open(p, "rb").read()).hexdigest(), n=len(rows), by_stratum=dict(collections.Counter(str(c.get("stratum")) for c in rows)),
                           by_family=dict(collections.Counter(c["family"] for c in rows)))
b5 = [json.loads(l) for l in open(OUT + "/B.jsonl")]; b5 = [c for c in b5 if c.get("stratum") == "5+"]
man["b5"] = dict(n=len(b5), labels=dict(collections.Counter(c["gold"]["label"] for c in b5)), severity=dict(collections.Counter(c["gold"]["severity"] for c in b5)),
                 n_domains=dict(collections.Counter(c["gold"]["n_domains"] for c in b5)), n_sensors=dict(collections.Counter(c["gold"]["n_sensors"] for c in b5)))
json.dump(man, open(OUT + "/MANIFEST.json", "w", newline="\n"), indent=1, sort_keys=True)
print(json.dumps(man["b5"]))
