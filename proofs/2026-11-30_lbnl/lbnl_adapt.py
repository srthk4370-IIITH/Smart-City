"""lbnl_adapt.py (ADDENDUM step 1, LBNL RTU): ORNL_RTU (experimental) + Simulated RTU (NREL) CSVs at 1 min -> the frozen-case schema
pcase.py consumes {id, set, kind, family, end, flagged, series{key: [144]}, gold}. Set B = fault windows, Set D = fault-free negatives.
1. resample: 5-min means (states: mean then round), pdata gap rule (linear across <= 20 min, states held), per-key coverage >= 0.92
   else the key is dropped (missingness recorded in case["coverage"]); case kept when zone temp + RTU power survive.
2. registry (six roles, units F->C, W->kW), app keys: zone temp -> SR-AQ-KH03-03/temp; zone RH -> SR-AQ-KH03-03/rh;
   supply-air temp -> AC-KH03/room_temp (only hvac temperature slot; caveat); compressor stages on -> AC-KH03/ac_units_on;
   RTU total power -> SR-EM-KH04-01/power_kw; OA temp -> WE-VN04-00/temp; OA RH (sim) -> WE-VN04-00/rh; ORNL OCCU_MOD -> SR-OC-GW-KH95-01/occ.
   Site tree: RTU -> served zone (ORNL: 10 VAV zones, one per case by seeded rng; sim: 1 zone) in lbnl_site.json.
3. time: naive local wall clock kept as IST wall clock (epoch = local - 19800) so off-hours rules see local hours.
4. thresholds ONLY from fault-free files (ORNL ERTU per season, sim baseline), first half of their days; the second half supplies the
   negative windows. band per (source, season, key, 6-h block) = mean +- 3 sd (sd floors); flagged when >= 8 of the last 12 readings
   leave their block band (app 8-reading gate); states (ac_units_on, occ) never flagged. No flag -> key with max |z| of the last 12
   readings flagged ("forced", recorded). Frozen + md5 in lbnl_thresholds.json before any run.
5. windows: ORNL fault day -> ends 14:00 and 20:00; sim fault file -> 2 seeded days with compressor running >= 10 % of the window,
   ends 14:00 / 20:00; negatives: 25 ORNL + 25 sim from the held-out fault-free halves. Gold from label_map.json (frozen).
Usage: lbnl_adapt.py <csv dir> <label_map.json> <out work dir>"""
import calendar, collections, csv, hashlib, json, math, os, random, re, sys, time
CSV, LMAP, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
B5 = 300; NW = 144; IST = 19800
LM = json.load(open(LMAP))["families"]
K_T, K_RH, K_SAT, K_AC, K_PW, K_OT, K_ORH, K_OCC = ("SR-AQ-KH03-03/temp", "SR-AQ-KH03-03/rh", "AC-KH03/room_temp", "AC-KH03/ac_units_on",
                                                   "SR-EM-KH04-01/power_kw", "WE-VN04-00/temp", "WE-VN04-00/rh", "SR-OC-GW-KH95-01/occ")
STATE = {K_AC, K_OCC}
FLOOR = {K_T: 0.3, K_RH: 1.5, K_SAT: 0.5, K_PW: 0.2, K_OT: 0.5, K_ORH: 2.0}
ZONES = ["102", "103", "104", "105", "106", "202", "203", "204", "205", "206"]
f2c = lambda f: (f - 32) * 5 / 9
rng = random.Random(26113002)


def fv(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def load(path, src, zone):
    """-> {key: {bucket_epoch: value}}"""
    b = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in csv.DictReader(open(path)):
        try:
            e = calendar.timegm(time.strptime(r["Datetime"][:19], "%Y-%m-%d %H:%M:%S")) - IST
        except ValueError:
            continue
        k5 = e // B5 * B5
        if src == "ornl":
            c1, c2 = fv(r.get("RTU_COMP_WATT_1")), fv(r.get("RTU_COMP_WATT_2"))
            vals = {K_T: fv(r.get("TERM_RM_TEMP_" + zone)), K_RH: fv(r.get("TERM_RM_HUMD_" + zone)), K_SAT: fv(r.get("RTU_SA_TEMP")),
                    K_AC: None if c1 is None or c2 is None else (c1 > 500) + (c2 > 500), K_PW: fv(r.get("RTU_TOT_WATT")), K_OT: fv(r.get("RTU_OA_TEMP")), K_OCC: fv(r.get("OCCU_MOD"))}
        else:
            st = fv(r.get("RTU_STG_STA"))
            vals = {K_T: fv(r.get("ZA_TEMP")), K_RH: fv(r.get("ZA_HUM")), K_SAT: fv(r.get("RTU_SA_TEMP")), K_AC: None if st is None else int(st > 0.5),
                    K_PW: fv(r.get("RTU_TOT_WATT")), K_OT: fv(r.get("RTU_OA_TEMP")), K_ORH: fv(r.get("RTU_OA_HUM"))}
        for k, v in vals.items():
            if v is None:
                continue
            if k in (K_T, K_SAT, K_OT):
                v = f2c(v)
            elif k == K_PW:
                v = v / 1000.0
            b[k][k5].append(v)
    out = {}
    for k, d in b.items():
        out[k] = {t: (round(sum(v) / len(v)) if k in STATE else sum(v) / len(v)) for t, v in d.items()}
    return out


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


def window(ser, end, state):
    ks = sorted(ser)
    xs = [value_at(ser, ks, end - B5 * (NW - 1 - i), state) for i in range(NW)]
    cov = sum(x is not None for x in xs) / NW
    if cov < 0.92 or xs[-1] is None:
        return None, cov
    last = None
    for i, x in enumerate(xs):
        if x is None:
            xs[i] = last if last is not None else next(y for y in xs if y is not None)
        else:
            last = x
    return [round(x, 2) for x in xs], cov


hb = lambda e: ((e + IST) // 3600) % 24 // 6
day = lambda e: (e + IST) // 86400
season = lambda fn: (re.search(r"_(Fall_2020|Spring_2021|Summer_2021|Winter_2022)\.csv$", fn) or [None, "sim"])[1]


def family(fn):
    b = os.path.basename(fn)
    if b.startswith("ERTU"):
        return "ERTU", None
    if b.startswith("RTU_sim_baseline"):
        return "baseline", None
    for f in LM:
        if f in b:
            m = re.search(f + r"_?(-?\d+)", b)
            return f, (m.group(1) if m else None)
    raise SystemExit("unmapped file " + b)


def gold(fam, inten):
    g = LM[fam]; sev = g["severity"]
    if inten is not None and inten.lstrip("-") in g.get("critical_at", []):
        sev = "critical"
    return dict(label=g["label"], severity=sev, affected_domains=g["affected_domains"], alt_labels=g["alt_labels"], n_domains=len(g["affected_domains"]), n_sensors=1)


files = []
for sub, src in (("ORNL_RTU", "ornl"), ("Simulated RTU", "sim")):
    for fn in sorted(os.listdir(os.path.join(CSV, sub))):
        if fn.endswith(".csv"):
            files.append((src, os.path.join(CSV, sub, fn)))
os.makedirs(WORK + "/sets", exist_ok=True)
# ---- thresholds from the fault-free first halves
thr = {}; neg_pool = []
for src, p in files:
    fam, _ = family(p)
    if fam not in ("ERTU", "baseline"):
        continue
    zone = "102" if src == "ornl" else "Z1"
    d = load(p, src, zone); days = sorted({day(t) for t in d[K_PW]}); cut = days[len(days) // 2]
    ssn = season(p)
    acc = collections.defaultdict(list)
    for k, ser in d.items():
        if k in STATE:
            continue
        for t, v in ser.items():
            if day(t) < cut:
                acc[(k, hb(t))].append(v)
    for (k, h), xs in acc.items():
        m = sum(xs) / len(xs); s = max((sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5, FLOOR[k])
        thr["%s|%s|%s|%d" % (src, ssn, k, h)] = dict(lo=round(m - 3 * s, 3), hi=round(m + 3 * s, 3), mean=round(m, 3), sd=round(s, 3), n=len(xs))
    neg_pool.append((src, p, [x for x in days if x >= cut]))
blob = json.dumps(thr, sort_keys=True)
json.dump(dict(rule=__doc__.split("4. ")[1].split("5. ")[0].strip(), md5=hashlib.md5(blob.encode()).hexdigest(), bands=thr),
          open(WORK + "/lbnl_thresholds.json", "w"), indent=1)


def band(src, ssn, k, t):
    return thr.get("%s|%s|%s|%d" % (src, ssn, k, hb(t)))


def make(src, p, end, zone, fam, inten, setn):
    d = CACHE.get((p, zone)) or CACHE.setdefault((p, zone), load(p, src, zone))
    ssn = season(p) if src == "ornl" else "sim"
    if ssn != "sim" and not any(k.startswith("ornl|" + ssn) for k in thr):
        ssn = "Fall_2020"
    ser, cov, fl, zs = {}, {}, [], {}
    for k, s in d.items():
        w, c = window(s, end, k in STATE); cov[k] = round(c, 3)
        if w is None:
            continue
        ser[k] = w
        if k in STATE:
            continue
        out = 0; z = []
        for i in range(12):
            t = end - B5 * (11 - i); bd = band(src, ssn, k, t)
            if not bd:
                continue
            x = w[NW - 12 + i]; out += x < bd["lo"] or x > bd["hi"]; z.append(abs(x - bd["mean"]) / bd["sd"])
        if out >= 8:
            fl.append(k)
        if z:
            zs[k] = sum(z) / len(z)
    if K_T not in ser or K_PW not in ser:
        return None
    forced = False
    if not fl:
        fl = [max(zs, key=zs.get)] if zs else [K_T]; forced = True
    return dict(set=setn, kind="external", family="lbnl_" + fam, scenario=os.path.basename(p)[:-4], source=src, season=ssn, intensity=inten, zone=zone,
                end=end, flagged=sorted(fl), forced_flag=forced, series=ser, coverage=cov, gold=gold(fam, inten))


CACHE = {}
at = lambda dd, hh: dd * 86400 - IST + hh * 3600
rows = []
for src, p in files:
    fam, inten = family(p)
    if fam in ("ERTU", "baseline"):
        continue
    zone = rng.choice(ZONES) if src == "ornl" else "Z1"
    d = CACHE.setdefault((p, zone), load(p, src, zone)); days = sorted({day(t) for t in d[K_PW]})
    if src == "ornl":
        ends = [at(days[0], 14), at(days[0], 20)]
    else:
        ok = []
        for dd in days[1:]:
            for hh in (14, 20):
                e = at(dd, hh); ac = [v for t, v in d.get(K_AC, {}).items() if e - NW * B5 < t <= e]
                if ac and sum(ac) / len(ac) >= 0.10:
                    ok.append(e)
        rng.shuffle(ok); ends = []
        for e in ok:
            if all(abs(e - x) >= 86400 for x in ends):
                ends.append(e)
            if len(ends) == 2:
                break
    for e in ends:
        c = make(src, p, e, zone, fam, inten, "B")
        if c:
            rows.append(c)
    CACHE.clear()
neg = []
for src, p, hold in neg_pool:
    fam, _ = family(p)
    cands = [(dd, hh) for dd in hold for hh in (14, 20)]; rng.shuffle(cands); k = 0
    want = 25 if src == "sim" else 7
    for dd, hh in cands:
        if k >= want:
            break
        zone = rng.choice(ZONES) if src == "ornl" else "Z1"
        c = make(src, p, at(dd, hh), zone, fam, None, "D")
        if c:
            neg.append(c); k += 1
    CACHE.clear()
neg_o = [c for c in neg if c["source"] == "ornl"][:25]; neg_s = [c for c in neg if c["source"] == "sim"][:25]
for i, c in enumerate(rows):
    c["id"] = "L-%03d" % i
for i, c in enumerate(neg_o + neg_s):
    c["id"] = "N-%03d" % i
for c in rows + neg_o + neg_s:
    c["end_ist"] = time.strftime("%Y-%m-%d %H:%M IST", time.gmtime(c["end"] + IST)); c["stratum"] = "1"
open(WORK + "/sets/B.jsonl", "w", newline="\n").write("".join(json.dumps(r) + "\n" for r in rows))
open(WORK + "/sets/D.jsonl", "w", newline="\n").write("".join(json.dumps(r) + "\n" for r in neg_o + neg_s))
for s in "AF":
    open(WORK + "/sets/%s.jsonl" % s, "w").close()
site = dict(units={"ORNL-FRP-RTU": dict(zones=ZONES, source="ornl"), "NREL-SIM-RTU": dict(zones=["Z1"], source="sim")},
            registry={K_T: "zone air temp (C)", K_RH: "zone RH (%)", K_SAT: "RTU supply-air temp (C)", K_AC: "compressor stages on",
                      K_PW: "RTU total power (kW)", K_OT: "outdoor-air temp (C)", K_ORH: "outdoor-air RH (%, sim)", K_OCC: "ORNL occupancy mode"})
json.dump(site, open(WORK + "/lbnl_site.json", "w"), indent=1)
allc = rows + neg_o + neg_s
json.dump(dict(n_fault=len(rows), n_neg=len(neg_o) + len(neg_s), scenarios=len({c["scenario"] for c in rows}), families=collections.Counter(c["family"] for c in allc),
               gold=collections.Counter("%s/%s" % (c["gold"]["label"], c["gold"]["severity"]) for c in allc), forced_flag=sum(c["forced_flag"] for c in allc),
               flagged_keys=collections.Counter(k for c in allc for k in c["flagged"]), thresholds_md5=json.load(open(WORK + "/lbnl_thresholds.json"))["md5"],
               label_map_md5=hashlib.md5(open(LMAP, "rb").read()).hexdigest()), open(WORK + "/sets/MANIFEST.json", "w"), indent=1)
print("lbnl: fault", len(rows), "neg", len(neg_o) + len(neg_s), "scenarios", len({c["scenario"] for c in rows}))
