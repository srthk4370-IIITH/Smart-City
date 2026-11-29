# LBNL RTU zero-shot transfer test (ADDENDUM steps 1-3, 5)

Generated 2026-11-29 13:42:26, run tag `lbnl`. Question: does the escalation conclusion hold off this campus?

| metric | IIIT-H (campus) | LBNL (zero-shot, scored) | SDH (zero-shot, unscored) |
|---|---|---|---|
| severity acc, cheap | 81.5 [76.3, 86.7] | 0.7 [0.0, 2.1] | unscored |
| severity acc, full | 93.4 [89.6, 96.7] | 24.3 [17.4, 32.0] | unscored |
| severity acc, m2 | 88.6 [84.4, 92.9] | 18.8 [11.8, 25.7] | unscored |
| label acc, cheap | 30.3 [24.2, 37.0] | 3.5 [0.7, 6.9] | unscored |
| label acc, full | 72.0 [65.9, 77.7] | 2.8 [0.7, 5.6] | unscored |
| label acc, m2 | 76.3 [70.1, 82.0] | 6.2 [2.1, 11.1] | unscored |
| label+severity, cheap | 28.9 [22.7, 35.1] | 0.0 [0.0, 0.0] | unscored |
| label+severity, full | 69.7 [63.5, 75.8] | 1.4 [0.0, 3.5] | unscored |
| label+severity, m2 | 73.9 [68.2, 80.1] | 0.7 [0.0, 2.1] | unscored |
| cheap->full delta, severity (pp) | 11.9 | 23.6 (McNemar p=0.0) | unscored |
| cheap->full delta, both (pp) | 40.8 (McNemar {"b": 93, "c": 7, "p": 0.0}) | 1.4 (McNemar p=0.5) | unscored |
| missed critical, full | 7/116 | 19/20 | unscored |
| missed critical, cheap | 14/116 | 20/20 | unscored |
| false alarm on fault-free, full | 16/50 (setD normal) | 34.2 [21.1, 50.0] | unscored |
| valid report (Go), full / m2 | - | 99.5 [98.4, 100.0] / 98.9 [97.3, 100.0] | 100.0 / 97.5 |
| escalation rate (domains>=2, Go) | - | 84.6 % | 46.0 % |
| host cost s/case cheap / full / m2 | - | 7.15 / 20.91 / 10.06 | 6.16 / 18.82 / 12.33 |
| n cases | B all 211 | 144 fault (72 scenarios) + 38 fault-free | 200 |

Values: % [95 % CI]; LBNL CIs are cluster bootstrap by fault scenario.

## Per family (LBNL, both-correct %)

| family | n | cheap | full | m2 |
|---|---|---|---|---|
| lbnl_Inc_Eco_SP | 32 | 0.0 | 0.0 | 0.0 |
| lbnl_OA_damper_stuck | 32 | 0.0 | 0.0 | 0.0 |
| lbnl_SA_temp_bias | 32 | 0.0 | 0.0 | 0.0 |
| lbnl_condfouling | 10 | 0.0 | 10.0 | 0.0 |
| lbnl_evapfouling | 10 | 0.0 | 0.0 | 0.0 |
| lbnl_liquidpipe | 8 | 0.0 | 0.0 | 12.5 |
| lbnl_overcharge | 6 | 0.0 | 0.0 | 0.0 |
| lbnl_suctionpipe | 8 | 0.0 | 0.0 | 0.0 |
| lbnl_undercharge | 6 | 0.0 | 16.7 | 0.0 |

## Honest caveats

- Zero-shot and out-of-schema: models fine-tuned on IIIT-H label set / evidence ids / site vocabulary; LBNL scores are a floor. Format validity reported separately.
- LBNL RTU is simulated (NREL) + lab-experimental (ORNL FRP), single-fault, HVAC + power only: tests escalation-helps-on-faults, NOT multi-domain co-occurrence.
- Role forcing: RTU supply-air temp is fed into the campus AC room_temp slot and zone temp into the indoor air-quality temp slot; the agents/rules see campus sensor names (pcase.place_env campus tree), so site-tree links are campus links. LBNL tree (RTU -> zone) recorded only.
- Threshold transfer confound: flags come from per-dataset bands (mean +- 3 sd per 6-h block, first half of fault-free days), not deployed rules.go; model-side rule cards stay campus. ORNL zone bands fitted on zone 102 only.
- Windows with no threshold flag get the max-|z| key flagged (forced_flag 58.8 % of cases).
- Label map is a judgement call, pre-registered (label_map.json md5 5bcdf3517403698538b022c05866ee4c, FROZEN.txt) before any model output; severity tiers by intensity are ours, not LBNL's.
- Fault-free negatives come from the held-out second half of the same fault-free files the thresholds were fitted on (same unit, different days).
- Cluster bootstrap by fault scenario (CSV file); McNemar exact two-sided on paired windows. Campus column uses the 11-29 rerun (different cases, injected gold).
- Field sites (Site1 staging fault, Site2 undercharge) are not in the downloaded zip and are not used.

Raw: ext/work/runs/lbnl/ (records.jsonl, reasoner_*_out.jsonl, lbnl_scores.json); sets + thresholds in ext/work/ (gitignored).
