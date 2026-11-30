"""adapt_v3.py (V3_ADDENDUM; v3 = v2 + audit 2026-11-30 fixes: coverage on the 48 shown readings; SA/power bands on cooling-on samples; SA bias via VAV discharge temp as a 2nd hvac room_temp slot (AC-KH05) and the SA-VAV difference band; physical fault-active check from raw columns (damper, refrigerant pressure, compressor) recorded, never shown; full per-case TRACE. v2 doc: adapt_v2.py (V2_ADDENDUM; copy of 2026-11-30_lbnl/lbnl_adapt.py, same windows/seeds/ids). v2 changes: weather keys context-only;
flags only on the fault-family sensor group; bands weather-normalised (per block x = a + b*OAT, residual +- 3 sd); fault_visible = >=1 group key
really out of band (not forced); LBNL RTU cards (arm B) fitted from the fault-free first halves -> lbnl_cards.json.
v1 doc:
lbnl_adapt.py (ADDENDUM step 1, LBNL RTU): ORNL_RTU (experimental) + Simulated RTU (NREL) CSVs at 1 min -> the frozen-case schema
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
K_VAV = "AC-KH05/room_temp"                 # v3: VAV discharge air temp of the case zone (ORNL), 2nd hvac temperature sensor
AUX = ["dmpr", "mat", "suct", "disc", "compw", "dmpr_ra"]   # v3: raw columns for the fault-active check only (not shown to models)
COLS = {}
STATE = {K_AC, K_OCC}
FLOOR = {K_VAV: 0.5, "dSA": 0.3, "dmpr": 2.0, "mat": 0.5, "suct": 2.0, "disc": 2.0, "compw": 0.1, "dmpr_ra": 2.0, K_T: 0.3, K_RH: 1.5, K_SAT: 0.5, K_PW: 0.2, K_OT: 0.5, K_ORH: 2.0}
ZONES = ["102", "103", "104", "105", "106", "202", "203", "204", "205", "206"]
f2c = lambda f: (f - 32) * 5 / 9
rng = random.Random(26113002)
FLOOR[K_AC] = 0.3
WEATHER = {K_OT, K_ORH}                      # v2: context only, never flagged
FIT = [K_T, K_RH, K_SAT, K_PW, K_AC, K_VAV, "dmpr", "mat", "suct", "disc", "compw", "dmpr_ra"]
COOL = {K_SAT, K_VAV, K_PW, "suct", "disc", "compw"}     # v3: bands fitted on compressor-on samples only          # banded keys (compressor stages = continuous 5-min mean)
GROUPS = {"supply_air": [K_SAT, K_VAV], "refrig": [K_SAT, K_PW, K_AC], "air_side": [K_SAT, K_T, K_RH]}
FAM_GROUP = dict(SA_temp_bias="supply_air", Inc_Eco_SP="air_side", OA_damper_stuck="air_side", condfouling="refrig", evapfouling="refrig",
                 liquidpipe="refrig", suctionpipe="refrig", overcharge="refrig", undercharge="refrig")
rng_neg = random.Random(26113003)            # separate stream: v1 windows / zones / ids unchanged
CARDACC = collections.defaultdict(list)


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
                    K_AC: None if c1 is None or c2 is None else (c1 > 500) + (c2 > 500), K_PW: fv(r.get("RTU_TOT_WATT")), K_OT: fv(r.get("RTU_OA_TEMP")), K_OCC: fv(r.get("OCCU_MOD")),
                    K_VAV: fv(r.get("VAV_RM_SAT_" + zone)), "dmpr": fv(r.get("RTU_OA_DMPR_DM")), "mat": fv(r.get("RTU_MA_TEMP")), "dmpr_ra": fv(r.get("RTU_RA_DMPR_DM")),
                    "compw": None if c1 is None or c2 is None else (c1 + c2) / 1000.0}
            COLS.setdefault("ornl", {K_T: "TERM_RM_TEMP_<zone>", K_RH: "TERM_RM_HUMD_<zone>", K_SAT: "RTU_SA_TEMP", K_AC: "RTU_COMP_WATT_1/2 > 500 W", K_PW: "RTU_TOT_WATT", K_OT: "RTU_OA_TEMP", K_OCC: "OCCU_MOD", K_VAV: "VAV_RM_SAT_<zone>", "dmpr": "RTU_OA_DMPR_DM", "mat": "RTU_MA_TEMP", "dmpr_ra": "RTU_RA_DMPR_DM", "compw": "RTU_COMP_WATT_1+2"})
        else:
            st = fv(r.get("RTU_STG_STA"))
            vals = {K_T: fv(r.get("ZA_TEMP")), K_RH: fv(r.get("ZA_HUM")), K_SAT: fv(r.get("RTU_SA_TEMP")), K_AC: None if st is None else int(st > 0.5),
                    K_PW: fv(r.get("RTU_TOT_WATT")), K_OT: fv(r.get("RTU_OA_TEMP")), K_ORH: fv(r.get("RTU_OA_HUM")),
                    "suct": fv(r.get("RTU_REFG_SUCT_PRES")), "disc": fv(r.get("RTU_REFG_DISC_PRES")), "compw": None if fv(r.get("RTU_COMP_WATT")) is None else fv(r.get("RTU_COMP_WATT")) / 1000.0}
            COLS.setdefault("sim", {K_T: "ZA_TEMP", K_RH: "ZA_HUM", K_SAT: "RTU_SA_TEMP", K_AC: "RTU_STG_STA > 0.5", K_PW: "RTU_TOT_WATT", K_OT: "RTU_OA_TEMP", K_ORH: "RTU_OA_HUM", "suct": "RTU_REFG_SUCT_PRES", "disc": "RTU_REFG_DISC_PRES", "compw": "RTU_COMP_WATT"})
        for k, v in vals.items():
            if v is None:
                continue
            if k in (K_T, K_SAT, K_OT, K_VAV, "mat"):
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
    cov = sum(x is not None for x in xs[-48:]) / 48          # v3: coverage of the 48 readings the models are shown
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
    acc = collections.defaultdict(list); ot = d.get(K_OT, {}); acs = d.get(K_AC, {})
    for k in FIT:
        for t, v in d.get(k, {}).items():
            if day(t) >= cut:
                continue
            if k not in (K_SAT, K_VAV) or acs.get(t, 0) >= 1:              # card: supply air while cooling only
                CARDACC[(src, k)].append(v)
            if k in COOL and acs.get(t, 0) < 1:
                continue
            if t in ot:
                acc[(k, hb(t))].append((ot[t], v))
    for t, v in d.get(K_SAT, {}).items():                     # v3: SA - VAV difference band (sensor agreement), cooling on
        if day(t) < cut and acs.get(t, 0) >= 1 and t in d.get(K_VAV, {}) and t in ot:
            acc[("dSA", hb(t))].append((ot[t], v - d[K_VAV][t]))
    for (k, h), xy in acc.items():
        n = len(xy); mx = sum(x for x, _ in xy) / n; my = sum(y for _, y in xy) / n; vx = sum((x - mx) ** 2 for x, _ in xy) / n
        b = sum((x - mx) * (y - my) for x, y in xy) / n / vx if vx > 1e-6 and n >= 30 else 0.0; a = my - b * mx
        s = max((sum((y - a - b * x) ** 2 for x, y in xy) / n) ** 0.5, FLOOR[k])
        thr["%s|%s|%s|%d" % (src, ssn, k, h)] = dict(a=round(a, 4), b=round(b, 4), sd=round(s, 3), mean=round(my, 3), mean_oat=round(mx, 3), n=n)
    neg_pool.append((src, p, [x for x in days if x >= cut]))
blob = json.dumps(thr, sort_keys=True)
json.dump(dict(rule="v2: per (source, season, key, 6-h block) OLS x = a + b*OAT on fault-free first halves; flagged when >= 8 of last 12 |resid| > 3 sd (sd floor); only fault-family group keys; weather never; forced = max mean |z| group key", md5=hashlib.md5(blob.encode()).hexdigest(), bands=thr),
          open(WORK + "/lbnl_thresholds.json", "w"), indent=1)


def band(src, ssn, k, t):
    return thr.get("%s|%s|%s|%d" % (src, ssn, k, hb(t)))


def make(src, p, end, zone, fam, inten, setn, group):
    d = CACHE.get((p, zone)) or CACHE.setdefault((p, zone), load(p, src, zone))
    ssn = season(p) if src == "ornl" else "sim"
    if ssn != "sim" and not any(k.startswith("ornl|" + ssn) for k in thr):
        ssn = "Fall_2020"
    ser, cov, fl, zs = {}, {}, [], {}
    for k, s in d.items():
        w, c = window(s, end, k in STATE); cov[k] = round(c, 3)
        if w is not None:
            ser[k] = w
    aux = {k: ser.pop(k) for k in AUX if k in ser}          # v3: raw fault-signature columns, trace only (never shown)
    grp = GROUPS[group]; otw = ser.get(K_OT); acw = ser.get(K_AC); tr = {}

    def resid(k, w):                                       # -> (out count, mean |z|, n used) over the last 12 readings
        out = 0; z = []
        for i in range(12):
            t = end - B5 * (11 - i); bd = band(src, ssn, k, t)
            if not bd or (k in COOL or k == "dSA") and acw and acw[NW - 12 + i] < 1:
                continue
            o = otw[NW - 12 + i] if otw else bd["mean_oat"]
            r = w[NW - 12 + i] - (bd["a"] + bd["b"] * o); out += abs(r) > 3 * bd["sd"]; z.append(abs(r) / bd["sd"])
        return out, (round(sum(z) / len(z), 3) if z else None), len(z)
    for k in grp:
        if k not in ser or k == K_VAV:
            continue
        if k == K_SAT and group == "supply_air" and K_VAV in ser:   # v3: a biased SA sensor shows as SA - VAV disagreement
            out, zm, nu = resid("dSA", [a - b for a, b in zip(ser[K_SAT], ser[K_VAV])]); tr["dSA"] = dict(out=out, z=zm, n=nu)
            if out >= 8:
                fl += [K_SAT, K_VAV]
            if zm is not None:
                zs[K_SAT] = zm
            continue
        out, zm, nu = resid(k, ser[k]); tr[k] = dict(out=out, z=zm, n=nu)
        if out >= 8:
            fl.append(k)
        if zm is not None:
            zs[k] = zm
    act = {}
    for k, w in aux.items():
        out, zm, nu = resid(k, w); act[k] = dict(out=out, z=zm, n=nu, last=w[-1], mean12=round(sum(w[-12:]) / 12, 2))
    cool12 = round(sum(1 for x in (acw or [])[-12:] if x >= 1) / 12, 2) if acw else None
    fam_active, why = active_check(fam, src, aux, act, cool12, ser)
    if K_T not in ser or K_PW not in ser:
        return None
    forced = False
    if not fl:
        fl = [max(zs, key=zs.get)] if zs else [next((k for k in grp if k in ser and k != K_VAV), K_T)]; forced = True
    if K_VAV in fl and K_VAV not in ser:
        fl.remove(K_VAV)
    trace = dict(columns=COLS.get(src), series_shown=sorted(ser), aux_hidden=sorted(aux), coverage=cov, flag_test=tr, forced_flag=forced, flagged=sorted(fl),
                 active=fam_active, active_why=why, active_stats=act, cooling_share_last12=cool12, signature_slot=SIGSLOT.get(group) if setn == "B" else None)
    return dict(trace=trace, fault_active=fam_active, set=setn, kind="external", family="lbnl_" + fam, scenario=os.path.basename(p)[:-4], source=src, season=ssn, intensity=inten, zone=zone,
                end=end, flagged=sorted(fl), forced_flag=forced, fault_visible=not forced, group=group, group_z=zs, series=ser, coverage=cov, gold=gold(fam, inten))


SIGSLOT = {"supply_air": "yes: RTU supply-air temp + VAV discharge temp (2nd hvac room_temp slot)", "air_side": "partial: zone temp / RH only (damper %, mixed-air temp have no campus slot)",
          "refrig": "partial: supply-air temp, compressor stages, total power (refrigerant pressures have no campus slot)"}


def active_check(fam, src, aux, act, cool12, ser):
    """physical fault-active test from raw columns (trace only). Faults are continuous in the files; active = the fault changes the plant now."""
    if fam in (None, "ERTU", "baseline"):
        return None, "fault-free window"
    zz = lambda k: (act.get(k) or {}).get("z")
    if fam == "SA_temp_bias":
        ok = K_VAV in ser and (cool12 or 0) >= 0.5
        return ok, "SA sensor bias is always present; observable while cooling with VAV discharge temp available (cooling %s, vav %s, dSA z vs fault-free %s)" % (cool12, K_VAV in ser, None)
    if fam in ("Inc_Eco_SP", "OA_damper_stuck"):
        z = zz("dmpr"); o = (act.get("dmpr") or {}).get("out", 0)
        return bool(o >= 8), "OA damper position vs fault-free band (same season/6-h block, OAT-regressed): out %s/12, mean z %s, last %s %%" % (o, z, (act.get("dmpr") or {}).get("last"))
    if (cool12 or 0) < 0.5:
        return False, "refrigerant-side fault acts only while the compressor runs; cooling share last 12 = %s" % cool12
    zs_ = {k: zz(k) for k in ("suct", "disc", "compw")}
    o = max((act.get(k) or {}).get("out", 0) for k in ("suct", "disc", "compw"))
    return bool(o >= 8), "compressor on (%s); refrigerant pressure / compressor kW vs fault-free band: max out %s/12, z %s" % (cool12, o, zs_)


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
        c = make(src, p, e, zone, fam, inten, "B", FAM_GROUP[fam])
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
        c = make(src, p, at(dd, hh), zone, fam, None, "D", rng_neg.choice(sorted(GROUPS)))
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
open(WORK + "/sets/TRACE.jsonl", "w", newline="\n").write("".join(json.dumps(dict(id=c["id"], set=c["set"], scenario=c["scenario"], family=c["family"], intensity=c["intensity"], source=c["source"], season=c["season"], zone=c["zone"], end=c["end"], gold=c["gold"], **c["trace"])) + "\n" for c in rows + neg_o + neg_s))
open(WORK + "/sets/B.jsonl", "w", newline="\n").write("".join(json.dumps(r) + "\n" for r in rows))
open(WORK + "/sets/D.jsonl", "w", newline="\n").write("".join(json.dumps(r) + "\n" for r in neg_o + neg_s))
for s in "AF":
    open(WORK + "/sets/%s.jsonl" % s, "w").close()
site = dict(units={"ORNL-FRP-RTU": dict(zones=ZONES, source="ornl"), "NREL-SIM-RTU": dict(zones=["Z1"], source="sim")},
            registry={K_T: "zone air temp (C)", K_RH: "zone RH (%)", K_SAT: "RTU supply-air temp (C)", K_AC: "compressor stages on",
                      K_PW: "RTU total power (kW)", K_OT: "outdoor-air temp (C)", K_ORH: "outdoor-air RH (%, sim)", K_OCC: "ORNL occupancy mode"})
json.dump(site, open(WORK + "/lbnl_site.json", "w"), indent=1)


def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))]


cards = {}
for (src, k), xs in sorted(CARDACC.items()):
    m = sum(xs) / len(xs); s = max((sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5, FLOOR[k]); lo0 = 0.0 if k in (K_PW, K_AC, K_RH) else -1e9
    cards.setdefault(src, {})[k] = dict(n=len(xs), mean=round(m, 2), sd=round(s, 2), normal=[round(pct(xs, .025), 1), round(pct(xs, .975), 1)],
                                        warning=dict(dir="both", low=round(max(lo0, m - 3 * s), 1), high=round(m + 3 * s, 1)),
                                        critical=dict(dir="both", low=round(max(lo0, m - 5 * s), 1), high=round(m + 5 * s, 1)))
cb = json.dumps(cards, sort_keys=True)
json.dump(dict(rule="arm B cards per source from fault-free first halves (ORNL zone 102): normal = p2.5-p97.5, warning = mean +- 3 sd, critical = mean +- 5 sd (low clipped at 0 for power/stages/RH); supply air only while compressor on",
               md5=hashlib.md5(cb.encode()).hexdigest(), cards=cards), open(WORK + "/lbnl_cards.json", "w"), indent=1)
allc = rows + neg_o + neg_s
json.dump(dict(n_fault=len(rows), n_neg=len(neg_o) + len(neg_s), scenarios=len({c["scenario"] for c in rows}), families=collections.Counter(c["family"] for c in allc),
               gold=collections.Counter("%s/%s" % (c["gold"]["label"], c["gold"]["severity"]) for c in allc), forced_flag=sum(c["forced_flag"] for c in allc),
               flagged_keys=collections.Counter(k for c in allc for k in c["flagged"]), visible=collections.Counter("%s/%s" % (c["set"], c["fault_visible"]) for c in allc), groups=collections.Counter("%s/%s" % (c["set"], c["group"]) for c in allc), cards_md5=json.load(open(WORK + "/lbnl_cards.json"))["md5"], thresholds_md5=json.load(open(WORK + "/lbnl_thresholds.json"))["md5"],
               active=collections.Counter("%s/%s/%s" % (c["set"], c["family"], c["fault_active"]) for c in allc), label_map_md5=hashlib.md5(open(LMAP, "rb").read()).hexdigest()), open(WORK + "/sets/MANIFEST.json", "w"), indent=1)
print("lbnl: fault", len(rows), "neg", len(neg_o) + len(neg_s), "scenarios", len({c["scenario"] for c in rows}))
