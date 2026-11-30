# V2 ADDENDUM: LBNL RTU transfer test, v2 (pre-registered)

Written 2026-11-30 before any v2 model output (no `ext/work/runs/` dir exists at freeze). Frozen by FROZEN.txt (md5 of every input and script).

## Why v2

v1 (proofs/2026-11-30_lbnl) scored a floor of 1.4 % label+severity, full arm. The audit (v1 audit/a1.py) found that the input was mostly noise: 58.8 % of
cases had a forced flag, weather keys were flagged (outdoor temp 74 times), RH flagged more than the fault sensors, and the bands ignored outdoor temperature.
v2 fixes the input. It does not change the models or the label map.

## Changes (adapt_v2.py; same windows, zones, ids and seeds as v1)

1. Weather keys (outdoor temp / RH) are context only and never flagged.
2. Flags come from the fault family's sensor group only:
   - SA temp bias -> supply-air temp
   - refrigerant / fouling (cond, evap, liquid, suction, over/undercharge) -> supply-air temp, RTU power, compressor stages
   - damper / economizer (OA_damper_stuck, Inc_Eco_SP) -> supply-air temp, zone temp, zone RH
   - fault-free negatives: one of the three groups, chosen by a seeded draw (rng 26113003).
3. Bands are weather-normalised. For each (source, season, key, 6-h block), fit OLS x = a + b*OAT on the fault-free first halves. A key is flagged when at least 8 of
   its last 12 readings have |resid| > 3 sd (sd floors as v1, compressor 0.3). If no group key is flagged, the group key with the largest mean |z| is flagged and
   `forced_flag` is set.
4. `fault_visible` = at least one group key is really out of its band (not forced). The visible subset is scored separately, and so is the hidden subset.

## Arms (run one after the other on one GPU; same frozen cases)

- **A: campus cards (zero-shot).** These are the v1 prompts and rules, run on the v2 flags.
- **B: A + LBNL RTU cards.** Cards are fitted per source (ORNL / sim) from the fault-free first halves (ext/work/lbnl_cards.json): normal = p2.5-p97.5,
  warning = mean +- 3 sd, critical = mean +- 5 sd. Supply air is fitted only while the compressor runs (ORNL normal 11.7-15.6 C, sim 9.2-16.4 C).
  The cards change three things (v2wrap.py):
  - the agent CARD line for zone temp / RH / RTU power
  - the reasoner card line, including supply air
  - the python rule status, from the card limits. Supply-air limits apply only while the compressor is on.

  The Go cheap-arm rules stay campus in both arms.

## Metrics (score_v2.py = v1 lbnl_score.py + subsets)

The primary metric is label+severity (strict) for the full, cheap and m2 arms. It is reported for all faults, for the visible subset and for the hidden subset,
and per sensor group. The test also reports:
- false alarm on fault-free cases
- missed critical
- McNemar full vs cheap (exact, paired)
- cluster bootstrap by fault scenario

The label map is unchanged (label_map.json md5 5bcdf3517403698538b022c05866ee4c). Outputs are RESULTS_V2.md and results_v2.json.

## Known limits (stated before results)

- Group-scoped flags are oracle routing: the test tells the system which sensors the family can move. It tests reasoning given the right sensors, not detection.
- At freeze only 41/144 fault windows are visible (v2 bands). All 41 are damper/economizer: Inc_Eco_SP 21/32 and OA_damper 20/32. No SA-bias window (0/32) and no
  refrigerant/fouling window (0/48) is visible: a 2-4 C bias and these sim faults stay inside the weather-normalised 3-sd bands. "Visible" therefore means the air-side faults only.
- Models are not trained on LBNL. The campus site tree and sensor names stay (role forcing as in v1).
