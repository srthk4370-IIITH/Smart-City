"""ext_adapt.py (ADDENDUM step 1, SDH only): Kaggle ranakrc/smart-building-system (KETI, Sutardja Dai Hall, UC Berkeley, Aug 2013,
51 rooms, co2/temperature/humidity/light/pir at 5-10 s) -> the frozen-case schema pcase.py consumes:
{id, set, kind, family, end, flagged, series{key: [144]}, gold}. No labels: gold = null (unscored routing only).
1. resample to 5-min means; missing buckets filled by pdata's rule (linear across <= 20 min, states held), window coverage >= 0.92.
2. registry: co2/temp/rh -> air_quality at the app key SR-AQ-KH03-03/<m>; pir -> occupancy SR-OC-GW-KH95-01/occ (1 = any motion in
   the 5-min bucket); light dropped (no role). The pipeline places every case on the campus tree (pcase.place_env), so site-tree
   links are campus links; the SDH tree (room -> floor -> building) is recorded in sdh_site.json.
3. time: wall clock kept (US/Pacific PDT -> same wall-clock time in IST: ts - 45000 s) so off-hours rules see local hours.
4. flag thresholds from each room's own 2 quietest days (lowest co2 std), frozen + md5 in sdh_thresholds.json BEFORE any run:
   band = quiet mean +- 3 sd (co2/temp/rh); flagged when >= 8 of the last 12 readings (app 8-reading gate) leave the band;
   occ flagged when >= 8 of the last 12 buckets show motion during 22:00-06:00 local. Model-side rules keep campus cards.
Usage: ext_adapt.py <raw KETI dir> <out work dir> [n=200]"""
import collections, hashlib, json, math, os, random, sys
RAW, WORK = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 200
SHIFT = -45000; B5 = 300; NW = 144
MAP = {"co2": ("SR-AQ-KH03-03/co2", False), "temperature": ("SR-AQ-KH03-03/temp", False), "humidity": ("SR-AQ-KH03-03/rh", False), "pir": ("SR-OC-GW-KH95-01/occ", True)}


def load(room, fn):
    b = collections.defaultdict(list)
    for l in open(os.path.join(RAW, room, fn + ".csv")):
        p = l.split(",")
        if len(p) < 2:
            continue
        try:
            t, v = int(p[0]), float(p[1])
        except ValueError:
            continue
        if math.isfinite(v):
            b[(t + SHIFT) // B5 * B5].append(v)
    if fn == "pir":
        return {k: (1 if max(v) > 0 else 0) for k, v in b.items()}
    return {k: sum(v) / len(v) for k, v in b.items()}


def value_at(ser, ks, e, state):
    if e in ser:
        return ser[e]
    import bisect
    i = bisect.bisect_right(ks, e) - 1
    if i < 0:
        return None
    if state:
        return ser[ks[i]] if e - ks[i] <= 24 * 3600 else None
    if i + 1 >= len(ks) or ks[i + 1] - ks[i] > 20 * 60:
        return None
    a = (e - ks[i]) / (ks[i + 1] - ks[i]); return ser[ks[i]] + a * (ser[ks[i + 1]] - ser[ks[i]])


def window(ser, ks, end, state):
    xs = [value_at(ser, ks, end - B5 * (NW - 1 - i), state) for i in range(NW)]
    if sum(x is not None for x in xs) < 0.92 * NW or xs[-1] is None:
        return None
    last = None
    for i, x in enumerate(xs):
        if x is None:
            xs[i] = last if last is not None else next(y for y in xs if y is not None)
        else:
            last = x
    return [round(x, 2) for x in xs]


def hour(e):                     # e is already IST-aligned wall clock
    return ((e + 19800) // 3600) % 24


rooms = sorted(d for d in os.listdir(RAW) if os.path.isdir(os.path.join(RAW, d)))
os.makedirs(WORK + "/sets", exist_ok=True)
data, thr = {}, {}
for rm in rooms:
    if not all(os.path.exists(os.path.join(RAW, rm, f + ".csv")) for f in MAP):
        continue
    data[rm] = {f: load(rm, f) for f in MAP}
    days = collections.defaultdict(list)
    for k, v in data[rm]["co2"].items():
        days[(k + 19800) // 86400].append(v)
    sd = lambda xs: (sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) ** 0.5
    quiet = sorted((sd(v), d) for d, v in days.items() if len(v) >= 200)[:2]
    qd = {d for _, d in quiet}; thr[rm] = dict(quiet_days=sorted(qd))
    for f in ("co2", "temperature", "humidity"):
        xs = [v for k, v in data[rm][f].items() if (k + 19800) // 86400 in qd]
        if len(xs) < 50:
            continue
        m = sum(xs) / len(xs); s = max(sd(xs), {"co2": 10.0, "temperature": 0.2, "humidity": 1.0}[f])
        thr[rm][f] = dict(lo=round(m - 3 * s, 3), hi=round(m + 3 * s, 3), mean=round(m, 3), sd=round(s, 3), n=len(xs))
blob = json.dumps(thr, sort_keys=True)
json.dump(dict(rule=__doc__.split("4. ")[1].split("Usage")[0].strip(), md5=hashlib.md5(blob.encode()).hexdigest(), rooms=thr), open(WORK + "/sdh_thresholds.json", "w"), indent=1)
site = dict(building="SDH", floors={}, rooms={})
for rm in data:
    fl = "F" + rm[0]; site["floors"].setdefault(fl, []).append(rm); site["rooms"][rm] = dict(floor=fl, sensors=[MAP[f][0] for f in MAP])
json.dump(site, open(WORK + "/sdh_site.json", "w"), indent=1)
cands = []
for rm, dd in data.items():
    ks = {f: sorted(dd[f]) for f in MAP}
    lo, hi = max(ks[f][0] for f in MAP) + NW * B5, min(ks[f][-1] for f in MAP)
    for end in range(lo // 3600 * 3600 + 3600, hi + 1, 3 * 3600):
        ser, fl = {}, []
        for f, (key, st) in MAP.items():
            w = window(dd[f], ks[f], end, st)
            if w is None:
                break
            ser[key] = w; t = thr[rm].get(f)
            if f == "pir":
                if (hour(end) >= 22 or hour(end) < 6) and sum(w[-12:]) >= 8:
                    fl.append(key)
            elif t and sum(1 for x in w[-12:] if x < t["lo"] or x > t["hi"]) >= 8:
                fl.append(key)
        if len(ser) == len(MAP) and fl:
            cands.append(dict(room=rm, end=end, flagged=fl, series=ser))
rng = random.Random(26113001); rng.shuffle(cands)
by = collections.defaultdict(list)
for c in cands:
    by[c["room"]].append(c)
pick = []
while len(pick) < N and any(by.values()):
    for rm in sorted(by):
        if by[rm] and len(pick) < N:
            pick.append(by[rm].pop())
import time as _t
rows = []
for i, c in enumerate(sorted(pick, key=lambda c: (c["room"], c["end"]))):
    rows.append(dict(id="S-%03d" % i, set="S", kind="natural", family="sdh_room_" + c["room"], stratum=str(len({k.split("/")[0].split("-")[1] for k in c["flagged"]})), end=c["end"],
                     end_ist=_t.strftime("%Y-%m-%d %H:%M IST", _t.gmtime(c["end"] + 19800)), flagged=sorted(c["flagged"]), series=c["series"], gold=None, room=c["room"], floor="F" + c["room"][0]))
open(WORK + "/sets/B.jsonl", "w", newline="\n").write("".join(json.dumps(r) + "\n" for r in rows))
for s in "ADF":
    open(WORK + "/sets/%s.jsonl" % s, "w").close()
json.dump(dict(n=len(rows), candidates=len(cands), rooms=len(data), rooms_used=len({r["room"] for r in rows}), thresholds_md5=json.load(open(WORK + "/sdh_thresholds.json"))["md5"],
               flagged_keys=collections.Counter(k for r in rows for k in r["flagged"])), open(WORK + "/sets/MANIFEST.json", "w"), indent=1)
print("sdh: rooms", len(data), "candidates", len(cands), "picked", len(rows))
