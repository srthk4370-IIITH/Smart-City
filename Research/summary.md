# Research summary: should an edge city-monitoring system escalate to a reasoner?

**Updated 2026-11-30.** Corrected framing (from `summary-corrected.md`), refreshed with the 2026-11-29 rerun (today's guards) and the 2026-11-30 next-steps run. Sources: `proofs/2026-11-29_rerun/RESULTS.md`, `current_numbers.json`, `proofs/2026-11-30_next/RESULTS.md`, `results.json`. Items marked POST-HOC were designed after seeing results.

## The system, and what is deployed

- **Cheap path:** one fine-tuned domain agent per flagged sensor (`agt3_s0450`, Q4_0, NPU) plus a deterministic Go template. It is not "no LLM".
- **Full path:** same agents plus the cross-domain reasoner (`rsn_v3_4b_v5`, Qwen3.5-4B, Q4_0, swapped in ~3 s).
- **The board always escalates** (`reason.go:1004`, owner decision 2026-10-27). So the question is prescriptive: **it always escalates; should it?** Only the all-normal skip (below) is a deployed exception.

## Data

Set A 200 real windows (unscored). Set B 153 injected + 58 new 5+ cases = 211 (N = 2, 3-4, 5+). Set C 50 + 1 board runs. Set D 65 (50 normal + 15 real sensor faults). Set F 50 single-domain (30 injected). Leakage: 0 overlaps (`findings/LEAKAGE.md`). Accuracy is scored on injected cases only.

## RQ2: what escalation buys (today's guards, 2026-11-29)

| Set B | cheap | full | Mode 2-fair (no agents) |
|---|---|---|---|
| 153: both / label / severity | 25.5 / 27.5 / 83.0 | **79.1 / 81.0 / 97.4** | 86.3 / 88.2 / 96.7 |
| 153: missed critical | 3/88 | **0/88** | 0/88 |
| 211: both / label / severity | 28.9 / 30.3 / 81.5 | 69.7 / 72.0 / 93.4 | 73.9 / 76.3 / 88.6 |
| 211: missed critical | 14/116 | 7/116 | 6/116 |

- Paired both-correct, full vs cheap: 153: b = 86, c = 4; 211: b = 93, c = 7; p < 0.001.
- **Missed critical (#3):** with today's guards the full path misses 0/88 (153) and 7/116 (211), against cheap 3/88 and 14/116. The earlier "4/88 to 6/88, no safety gain" came from raw scoring before the guards (raw full still 5/88). Counts are small and no separate paired test was run on criticals, so state counts, not significance. The 5+ new families carry most misses (7/28 full).
- **Cheap label (#1) honest gap:** the cheap template maps only the lead sensor cause. On Set B 211, label accuracy: cheap 30.3, multi-domain `causeToLabel` fix 32.7, driver-first causal rule **55.9 (POST-HOC, built after the first fix underperformed)**, full 72.0. The fair gap is about **56 vs 72**, not 30 vs 72. Both-correct full vs causal: b = 58, c = 21, p < 0.001 (`GO_CHEAP_LABEL.md`: diff proposed, not applied). On Set D the causal cheap arm beats full (75.4 vs 47.7 both).
- Escalation matters most at 2 and 3-4 domains (both 82.5 and 78.3 vs cheap 42.9 and 10.0). At 5+ it is weaker: full 54.5; the 58 new 5+ cases score 44.8.

## Value of the agents (#4)

Full vs Mode 2-fair: both-correct is a **tie** (153: b = 14, c = 25, p = 0.11; 211: p = 0.32). Mode 2-fair has the higher label point estimate (88.2 vs 81.0 on 153), also not significant. What the agents do give: no sensor_fault label collapse (5+ new: Mode 2 9 % vs full 100 %) and fewer false alarms on normal windows (Set D: 16/50 vs 24/50). The old "Mode 2 misses 22/88 criticals" (raw paper scoring, pre-guard, checked against `2026-11-29_rerun/RESULTS.md`; HISTORICAL) was a raw-scoring artefact: with today's guards it misses 0/88. Claim only: agents help on sensor faults and false alarms, not on root-cause labelling. Label-bias prompt: 69.7 = 69.7 %, no gain (p = 1.0), not adopted.

## RQ3: triggers (#2, #6) with Go-derived inputs

Inputs now come from the deployed Go rules (1311 sensors; 0 status or pattern changes vs the old Python rule). Universe B + D, n = 276; not-escalated cases use the cheap arm.

| policy | escalation % | both % (cluster CI) | D false alarm % |
|---|---|---|---|
| never (cheap) | 0 | 38.0 [33.5, 42.7] | 8 |
| domains >= 2 (app, Go) | 90.9 | 65.9 [59.1, 71.4] | 28 |
| any critical (Go) | 50.0 | 56.5 [49.2, 62.0] | 8 |
| rules-vs-agent disagree (Go) | 48.2 | 55.4 [49.1, 59.9] | 8 |
| **not all-normal (deployed skip)** | **84.1** | **69.6 [62.8, 74.6]** | **8** |
| always (full) | 100 | 64.5 [56.3, 70.7] | 36 |
| oracle | 35.5 | 73.6 [66.8, 78.5] | 6 |

- **`domains >= 2` no longer saves anything** (90.9 % escalation, up from 73.8 % with the approximated inputs). It is collinear with flagged-domains >= 2 (phi 0.83), and flagged-domains is identical to the site-tree trigger (phi 1.0). They are one trigger.
- **Recommended trigger: the all-normal skip.** Highest both-correct of the real policies, false alarms 8 % vs 36 %; its gain over `always` sits inside overlapping CIs.
- **Rishit's trigger `domains >= 2 OR disagree`** (2026-11-30 `RESULTS.md` line 35): escalates 92.8 %, both-correct 66.3 %, D false alarm 28 %. It is not recommended: it escalates almost as often as `always`, saves nothing, and keeps the false-alarm cost, whereas the all-normal skip reaches 69.6 % both at 84.1 % escalation with 8 % false alarms.
- **Missed criticals, full vs cheap, paired exact McNemar** (`proofs/2026-11-30_next/s8_crit_mcnemar.py`, `s8_crit_mcnemar.json`): Set B 153: 0/88 vs 3/88 (b = 0, c = 3, p = 0.25, not significant); Set B 211: 7/116 vs 14/116 (b = 0, c = 7, p = 0.016). Full never misses one that cheap catches.
- **Causal-cheap on the same 153:** 58.2 % both-correct (post-hoc rule) vs full 79.1 % (b = 51, c = 19, p = 0.0002); the strict template's 25.5 % is the label-limited floor.
- Cheaper triggers (any critical, disagree) escalate about half the cases and lose 9-10 points; the oracle is about 4 points above the skip at 35.5 % escalation. No trigger beats always-escalating on accuracy beyond noise.

## False alarms are the real cost (#7)

Set D, 50 normal windows: false alarm cheap 3/50, **full 16/50 (32 %)**, Mode 2-fair 24/50. **Skip rule, Go-faithful (live rule `allNormal`):** D normal alarm 36 -> 8 %, both-correct 50 -> 92 %, 12.5 s reasoner time saved per case; Set B unchanged (0 % skipped). **Price:** it hides injected critical **F-024** (1 of 30 F-injected cases: 100 -> 96.7 % both), which both the rule and the agent called normal. This is a real safety trade, not a free win.

## Cost (RQ1)

Host: full path 1.6-3.7x cheap. Board live: 5-6x (18-37 s). Set C: agents grow ~10 s per flagged sensor (10.2 s at N = 1, 123.1 s at N = 12); reasoner only 30.1 to 52.8 s; swap ~3 s. Agents run in both arms, so incident width, not escalation, drives cost. Board = host: Set B 73.9 vs 75.2 % (p = 0.88, 2026-11-26 logic).

## Other results

- **Early AI before the gate: no.** 440 groups, 1,102 runs; flips 22-76 % vs 15 % limit.
- **Retrieval: no gain** (75.2 to 74.5 %, p = 1.0, 2026-11-26).
- **Forced-schema loops on the board** fixed by adaptive thinking (48/50 valid vs 20/50). Deployed.
- **Text:** v5 best (BLEU 43.1, ROUGE-L 52.1, chrF 52.9, BERTScore F1 92.3); secondary, partly self-distilled. The local 4B judge is invalid.

## Baselines

**The rules baseline is circular (#10):** Mode 1 scores F1 1.000 on detection because the injected gold labels were generated from the same rule logic. It is an upper bound by construction, not evidence that rules beat the LLM. On labelling Mode 1 reached 17.0 % against 78.4 % full (HISTORICAL, 2026-11-26 run, pre-guards; superseded by the 2026-11-29 rerun, where Set B 153 label is cheap 27.5 / full 81.0, and the 211-case label is 30.3 / 55.9 post-hoc causal / 72.0). Isolation Forest (F1 0.903) and STL (0.882) detect events but cannot separate sensor faults and false-alarm on 36-44 % of normal windows.

## External validation (LBNL, #8 live skip test)

> **INVALID (LBNL v1, audit 2026-11-30): do not cite. The 1.4 % is NOT evidence of non-transfer.** The adapter flagged wrong sensors (mostly outdoor weather / zone RH; supply-air flagged in about 9/144; the SA bias sensor never shown; refrigerant/fouling all forced weather flags), campus-card values were placed inside LBNL cards, and critical tiers are ours. Estimated loss share: adapter ~60-70 %, campus cards ~20 %, gold design ~10 %, model small. Rerun v2 near zero, v3 done (see Boundary) (weather context-only, family flags, weather-normalised bands, fault-visible subset, arms with/without LBNL cards).

**[INVALID v1] External validation (LBNL RTU, zero-shot, 144 fault windows from 72 scenarios + 38 fault-free).** v1 scores below are INVALID (adapter artefact), not a transfer result. Label+severity: full 1.4 % [0.0, 3.5], cheap 0.0 %; label accuracy about 3 % (cheap 3.5, full 2.8, m2 6.2). Missed critical: full 19/20, cheap 20/20. False alarm on fault-free: 34.2 % [21.1, 50.0] (full). Escalation still raises severity accuracy (cheap 0.7 to full 24.3 %, McNemar p < 0.001) but not diagnosis (both-correct delta 1.4 pp, p = 0.5). Valid report 99.5 % (full) / 98.9 % (m2): the output format transfers. Step 5 table (three columns):

| metric | IIIT-H | LBNL | SDH |
|---|---|---|---|
| severity acc, cheap / full | 81.5 / 93.4 | 0.7 / 24.3 | unscored |
| label acc, cheap / full | 30.3 / 72.0 | 3.5 / 2.8 | unscored |
| label+severity, cheap / full | 28.9 / 69.7 | 0.0 / 1.4 | unscored |
| missed critical, cheap / full | 14/116 / 7/116 | 20/20 / 19/20 | unscored |
| false alarm on fault-free, full | 16/50 (Set D) | 34.2 % | unscored |
| valid report, full | - | 99.5 % | 100.0 % |
| escalation rate (domains >= 2) | - | 84.6 % | 46.0 % |

Boundary: NOT established as transfer success; v1 invalid, v2 near zero, v3 result below. LBNL v3 (2026-11-30, `proofs/2026-11-30_lbnl_v3/RESULTS_V3.md`): v3 fixed v1/v2 test bugs (VAV discharge-temp slot for SA bias, coverage on last 48, compressor-on bands, physics fault-active check on hidden raw columns, per-case TRACE logging); logged only, scored afterwards with rules frozen before output (strict v1 label map + fair campus-supported map). Zero-shot transfer is still poor: label+severity, full path, all 144 faults: A (campus cards) 9.0 %, B (+LBNL RTU cards) 14.6 % strict / 16.0 % fair; fault-active subset (64): A 10.9 %, B 17.2-18.8 %; cheap rules path 0 % everywhere; full beats cheap (McNemar p<=0.0002 all). SA temp bias (visible via VAV, 32 active): 0 % both arms, never labelled sensor_fault. Damper/economizer active cases best: B full 36-41 %, B m2 OA damper 52.9 %. False alarm on 38 fault-free: full 57.9 % A / 52.6 % B, cheap 2.6 / 5.3 %. Missed critical strict 20/20 A, 19/20 B (strict critical tiers are intensity-based and never reach campus critical limits; fair map drops them). After fixing test construction the gap is real: campus-trained models do not transfer zero-shot to RTU fault families; schema lacks damper % / refrigerant slots; LBNL cards help ~+5-7 pp; not a pipeline bug; fine-tuning on RTU data would be needed. Caveats: flags are forced when no threshold fires (58.8 % of cases), campus sensor roles are forced onto RTU channels, thresholds are fitted per dataset (a threshold confound, not deployed rules.go), and LBNL is single-fault simulated/lab data (no cross-domain co-occurrence). Source: `proofs/2026-11-30_lbnl/RESULTS.md`, `results.json`.

**Live skip test on the board (21 stories, 7 incidents).** 9 of 10 normal stories opened no incident, which measures the mitigation that live incidents only start from a rule flag; 1 normal story opened a sensor_fault incident (not skipped). The skip rule fired 0 times, so no live saving is shown (reasoner time saved 0 s). 0 abnormal stories were wrongly skipped, and the F-024-like story opened a warning incident, so it was not hidden. 7 of 10 abnormal stories opened no incident within the 118-min feed (4-of-8 gate and feed design): a test limitation, inconclusive on the skip. Code check 2026-11-30: rule status is frozen at incident open (engine.go:901, reason.go:532); allNormal (reason.go:1435-1454) can fire live only for a one-reading spike/dip back inside limits or a within-limits trend on a no-limit sensor (power/flow/level); sustained warnings, criticals and sensor faults never skip. The offline 36 % -> 8 % false-alarm cut is a windowed-set result, not shown live; the board test is dropped (USB link unstable). Source: `proofs/2026-11-30_skiplive/results.json`.

## Limits and validity

- **Clustered CIs (#9):** CIs are now bootstrapped by source window (21 clusters on Set B) and widen: full both 69.7 [62.0, 74.9] (case CI 63.5-75.8); causal cheap 52.1 [31.2, 66.8] (case CI 45.0-58.3). Earlier case-level CIs overstate precision.
- **Building split (Step 0):** the held-out KN+VN subset is n = 12 (10 in Set B): too small to conclude, and every building was seen in training (a time split). It is a breakdown, not a hold-out; no generalisation claim.
- **SDH dataset:** 200 windows, 48 rooms, **routing only, unscored, no accuracy claim.** `domains >= 2` would escalate 46.0 %, the all-normal skip 70.0 %.
- Injected gold; trigger inputs Go-derived except hvac sensors (Python port); board timings are upper bounds (cold start); sensor faults are hard (40 % host, 27 % board); no ceiling model (`CEILING_AND_API.md`).
- A trigger change is not shipped; the app still always escalates except for the all-normal skip.

## Files

`RESEARCH_PAPER.md` (plan plus section 12 update), `summary-corrected.md` (co-author draft), `findings/`, `results/`, `figures/`, `code/`, `proofs/2026-11-29_rerun/`, `proofs/2026-11-30_next/`. Raw prompts and sensor windows stay on the laptop.