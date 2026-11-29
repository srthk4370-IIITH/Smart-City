# Next steps run (2026-11-30_next): cheap-label fix, Go trigger inputs, live skip rule, cluster bootstrap, building split, SDH routing

Generated 2026-11-29 10:50 by run_all.sh. Data: proofs/2026-11-29_rerun runs/main (B 211 + D 65, Go post-processed arms) + paper F-injected; no new GPU run except SDH. CIs: case bootstrap [lo, hi] and cluster bootstrap by source window (IST day of the window end: every case has a unique end, same-day windows share readings), 2000 resamples, seed 26112601.

## 1. Cheap-arm label fix (#1)

fix = multi-domain causeToLabel (severity-first); causal = driver role first (Go causal map score; post-hoc variant). Severity unchanged (Go isolatedReport). Proposed Go diff: GO_CHEAP_LABEL.md (not applied).

| group | n | cheap label | fix label | causal label | full label | cheap both | causal both (cluster CI) | full both (cluster CI) | McNemar full vs causal (both) |
|---|---|---|---|---|---|---|---|---|---|
| B all | 211 | 30.3 [24.6, 36.5] | 32.7 [26.5, 38.9] | 55.9 [49.3, 62.1] | 72.0 [65.9, 77.7] | 28.9 [23.2, 35.1] | 52.1 [31.2, 66.8] (21 clusters) | 69.7 [62.0, 74.9] (21 clusters) | b=58 c=21 p=0.0 |
| B 2 | 63 | 46.0 [33.3, 58.7] | 39.7 [27.0, 50.8] | 44.4 [31.7, 55.6] | 84.1 [74.6, 92.1] | 42.9 [30.2, 55.6] | 44.4 [21.4, 63.7] (20 clusters) | 82.5 [73.5, 91.2] (20 clusters) | b=30 c=6 p=0.0001 |
| B 3-4 | 60 | 11.7 [5.0, 20.0] | 20.0 [10.0, 30.0] | 66.7 [55.0, 78.3] | 80.0 [70.0, 90.0] | 10.0 [3.3, 18.3] | 60.0 [23.7, 77.9] (15 clusters) | 78.3 [62.5, 88.9] (15 clusters) | b=16 c=5 p=0.0266 |
| B 5+ | 88 | 31.8 [22.7, 42.0] | 36.4 [26.1, 46.6] | 56.8 [46.6, 67.0] | 58.0 [47.7, 68.2] | 31.8 [22.7, 42.0] | 52.3 [37.1, 63.6] (20 clusters) | 54.5 [44.4, 62.6] (20 clusters) | b=12 c=10 p=0.8318 |
| D | 65 | 70.8 [60.0, 81.5] | 75.4 [64.6, 84.6] | 75.4 [64.6, 84.6] | 47.7 [35.4, 60.0] | 67.7 [55.4, 78.5] | 75.4 [65.3, 85.9] (20 clusters) | 47.7 [35.5, 59.5] (20 clusters) | b=4 c=22 p=0.0005 |

Upper bound (gold = label of ANY flagged sensor's cause), B all: 68.7 [62.6, 74.9].

## 2. Trigger inputs from the deployed Go rules (#5)

Go RuleFinding/normSeverity/informative via zz_paper_rules_test.go (kept as .go.txt; deleted from backend after the run). hvac sensors keep the python port (Go hvac rule needs engine HVACCtx). Sensors: 1311; Go status differs from the old python rule on 0, pattern on 0.

Agreement with the old approximated inputs: domains>=2 (app, Go) 100.0 % (rate new 90.9 / old 90.9); any critical (Go) 100.0 % (rate new 50.0 / old 50.0); rules-vs-agent disagree (Go) 100.0 % (rate new 48.2 / old 48.2)

Universe B + D (n=276); not escalated -> cheap.

| policy | esc % | both % (case CI) | both (cluster CI) | label % | sev % | D false alarm % | host s/case | precision | recall |
|---|---|---|---|---|---|---|---|---|---|
| domains>=2 (app, Go) | 90.9 | 65.9 [60.5, 71.4] | 65.9 [59.1, 71.4] (21 clusters) | 67.8 | 86.2 | 28.0 | 35.13 | 0.382 | 0.98 |
| flagged domains>=2 | 87.3 | 65.9 [60.5, 71.4] | 65.9 [58.5, 71.8] (21 clusters) | 67.8 | 86.6 | 26.0 | 34.56 | 0.394 | 0.969 |
| any critical (Go) | 50.0 | 56.5 [50.7, 62.0] | 56.5 [49.2, 62.0] (21 clusters) | 59.4 | 86.6 | 8.0 | 28.3 | 0.406 | 0.571 |
| rules-vs-agent disagree (Go) | 48.2 | 55.4 [49.6, 60.9] | 55.4 [49.1, 59.9] (21 clusters) | 56.5 | 89.9 | 8.0 | 27.81 | 0.391 | 0.531 |
| agent uncertain | 24.3 | 38.8 [33.0, 44.6] | 38.8 [34.6, 42.3] (21 clusters) | 41.7 | 80.1 | 16.0 | 23.23 | 0.164 | 0.112 |
| site-tree links | 87.3 | 65.9 [60.5, 71.4] | 65.9 [58.5, 71.8] (21 clusters) | 67.8 | 86.6 | 26.0 | 34.56 | 0.394 | 0.969 |
| domains>=2 OR disagree (Go) | 92.8 | 66.3 [60.9, 71.7] | 66.3 [59.6, 71.6] (21 clusters) | 68.1 | 86.6 | 28.0 | 35.35 | 0.379 | 0.99 |
| flagged domains>=2 OR disagree (Go) | 90.9 | 66.7 [61.2, 72.1] | 66.7 [59.9, 72.4] (21 clusters) | 68.5 | 87.3 | 26.0 | 35.07 | 0.386 | 0.99 |
| domains>=2 OR critical (Go) | 90.9 | 65.9 [60.5, 71.4] | 65.9 [59.1, 71.4] (21 clusters) | 67.8 | 86.2 | 28.0 | 35.13 | 0.382 | 0.98 |
| critical OR disagree (Go) | 67.4 | 64.1 [58.7, 69.6] | 64.1 [56.5, 70.2] (21 clusters) | 65.6 | 90.9 | 8.0 | 31.27 | 0.419 | 0.796 |
| deployed: not all-normal (Go skip) | 84.1 | 69.6 [64.5, 75.0] | 69.6 [62.8, 74.6] (21 clusters) | 71.4 | 90.2 | 8.0 | 34.03 | 0.414 | 0.98 |
| never (cheap) | 0.0 | 38.0 [32.2, 44.2] | 38.0 [33.5, 42.7] (21 clusters) | 39.9 | 80.8 | 8.0 | 19.0 | None | 0.0 |
| always (full) | 100.0 | 64.5 [59.1, 69.9] | 64.5 [56.3, 70.7] (21 clusters) | 66.3 | 85.1 | 36.0 | 36.31 | 0.355 | 1.0 |
| oracle | 35.5 | 73.6 [68.5, 78.3] | 73.6 [66.8, 78.5] (21 clusters) | 74.3 | 89.9 | 6.0 | 25.43 | 1.0 | 1.0 |

Universe B + D (n=276); not escalated -> cheap_causal.

| policy | esc % | both % (case CI) | both (cluster CI) | label % | sev % | D false alarm % | host s/case | precision | recall |
|---|---|---|---|---|---|---|---|---|---|
| domains>=2 (app, Go) | 90.9 | 66.7 [61.2, 72.1] | 66.7 [60.2, 71.8] (21 clusters) | 68.5 | 86.2 | 28.0 | 35.13 | 0.243 | 0.984 |
| flagged domains>=2 | 87.3 | 67.0 [61.6, 72.5] | 67.0 [60.2, 72.7] (21 clusters) | 68.8 | 86.6 | 26.0 | 34.56 | 0.249 | 0.968 |
| any critical (Go) | 50.0 | 63.0 [57.6, 68.5] | 63.0 [53.2, 70.7] (21 clusters) | 64.1 | 86.6 | 8.0 | 28.3 | 0.232 | 0.516 |
| rules-vs-agent disagree (Go) | 48.2 | 64.5 [58.7, 69.9] | 64.5 [53.7, 72.7] (21 clusters) | 66.7 | 89.9 | 8.0 | 27.81 | 0.241 | 0.516 |
| agent uncertain | 24.3 | 56.5 [50.7, 62.3] | 56.5 [43.5, 67.3] (21 clusters) | 59.8 | 80.1 | 16.0 | 23.23 | 0.134 | 0.145 |
| site-tree links | 87.3 | 67.0 [61.6, 72.5] | 67.0 [60.2, 72.7] (21 clusters) | 68.8 | 86.6 | 26.0 | 34.56 | 0.249 | 0.968 |
| domains>=2 OR disagree (Go) | 92.8 | 67.0 [61.6, 72.5] | 67.0 [60.9, 72.1] (21 clusters) | 68.8 | 86.6 | 28.0 | 35.35 | 0.242 | 1.0 |
| flagged domains>=2 OR disagree (Go) | 90.9 | 67.8 [62.3, 73.2] | 67.8 [61.3, 73.2] (21 clusters) | 69.6 | 87.3 | 26.0 | 35.07 | 0.247 | 1.0 |
| domains>=2 OR critical (Go) | 90.9 | 66.7 [61.2, 72.1] | 66.7 [60.2, 71.8] (21 clusters) | 68.5 | 86.2 | 28.0 | 35.13 | 0.243 | 0.984 |
| critical OR disagree (Go) | 67.4 | 68.1 [62.7, 73.2] | 68.1 [59.5, 74.5] (21 clusters) | 69.6 | 90.9 | 8.0 | 31.27 | 0.253 | 0.758 |
| deployed: not all-normal (Go skip) | 84.1 | 72.1 [67.0, 77.5] | 72.1 [66.8, 76.1] (21 clusters) | 73.9 | 90.2 | 8.0 | 34.03 | 0.267 | 1.0 |
| never (cheap) | 0.0 | 57.6 [51.8, 63.1] | 57.6 [43.7, 68.6] (21 clusters) | 60.5 | 80.8 | 8.0 | 19.0 | None | 0.0 |
| always (full) | 100.0 | 64.5 [59.1, 69.9] | 64.5 [56.3, 70.7] (21 clusters) | 66.3 | 85.1 | 36.0 | 36.31 | 0.225 | 1.0 |
| oracle | 22.5 | 80.1 [75.4, 84.4] | 80.1 [71.6, 86.5] (21 clusters) | 80.4 | 89.9 | 6.0 | 23.08 | 1.0 | 1.0 |

Collinearity (phi / Jaccard / agreement %):

- domains>=2 (app, Go) | flagged domains>=2: 0.828 / 0.96 / 96.4
- domains>=2 (app, Go) | any critical (Go): 0.316 / 0.55 / 59.1
- domains>=2 (app, Go) | rules-vs-agent disagree (Go): 0.178 / 0.5 / 53.6
- domains>=2 (app, Go) | agent uncertain: 0.031 / 0.242 / 29.7
- domains>=2 (app, Go) | site-tree links: 0.828 / 0.96 / 96.4
- flagged domains>=2 | any critical (Go): 0.381 / 0.573 / 62.7
- flagged domains>=2 | rules-vs-agent disagree (Go): 0.15 / 0.49 / 53.6
- flagged domains>=2 | agent uncertain: 0.063 / 0.247 / 32.6
- flagged domains>=2 | site-tree links: 1.0 / 1.0 / 100.0
- any critical (Go) | rules-vs-agent disagree (Go): 0.268 / 0.457 / 63.4
- any critical (Go) | agent uncertain: -0.127 / 0.145 / 44.6
- any critical (Go) | site-tree links: 0.381 / 0.573 / 62.7
- rules-vs-agent disagree (Go) | agent uncertain: 0.046 / 0.212 / 52.9
- rules-vs-agent disagree (Go) | site-tree links: 0.15 / 0.49 / 53.6
- agent uncertain | site-tree links: 0.063 / 0.247 / 32.6

## 3. All-normal skip, Go-faithful (#8)

Deployed: reason.go:1055 `allNormal` (fix1126_test.go). live = deterministic normal when the Go rule + agent of every flagged sensor say normal, else full.

| set | n | skip % (Go / old sim) | alarm % full -> live | both % full -> live (cluster CI live) | missed critical full -> live | hidden criticals | hidden non-normal | reasoner s saved/case |
|---|---|---|---|---|---|---|---|---|
| B | 211 | 0.0 / 0.0 | 100.0 -> 100.0 | 69.7 -> 69.7 (69.7 [62.0, 74.9] (21 clusters)) | 7 -> 7 | none | none | 0.0 |
| D normal | 50 | 88.0 / 88.0 | 36.0 -> 8.0 | 50.0 -> 92.0 (92.0 [84.6, 98.0] (19 clusters)) | 0 -> 0 | none | none | 12.54 |
| D sensor_fault | 15 | 0.0 / 0.0 | 53.3 -> 53.3 | 40.0 -> 40.0 (40.0 [20.0, 64.3] (9 clusters)) | 0 -> 0 | none | none | 0.0 |
| F-injected | 30 | 3.3 / 3.3 | 100.0 -> 96.7 | 100.0 -> 96.7 (96.7 [88.9, 100.0] (16 clusters)) | 0 -> 1 | F-024 | F-024 | 0.32 |

## 4. Cluster bootstrap (#9): both-correct %, case CI vs cluster CI

| group | n | clusters | cheap | cheap_causal | full | full_lb | m2 |
|---|---|---|---|---|---|---|---|
| B 2 | 63 | 20 | 42.9 [30.2, 55.6] / 42.9 [26.0, 57.4] | 44.4 [31.7, 55.6] / 44.4 [21.4, 63.7] | 82.5 [73.0, 92.1] / 82.5 [73.5, 91.2] | 76.2 [65.1, 85.7] / 76.2 [64.5, 86.8] | 84.1 [74.6, 92.1] / 84.1 [74.1, 92.7] |
| B 3-4 | 60 | 15 | 10.0 [3.3, 18.3] / 10.0 [0.0, 16.9] | 60.0 [46.7, 71.7] / 60.0 [23.7, 77.9] | 78.3 [68.3, 88.3] / 78.3 [62.5, 88.9] | 75.0 [63.3, 85.0] / 75.0 [55.3, 88.2] | 83.3 [73.3, 91.7] / 83.3 [70.0, 91.1] |
| B 5+ | 88 | 20 | 31.8 [22.7, 42.0] / 31.8 [20.0, 43.0] | 52.3 [42.0, 62.5] / 52.3 [37.1, 63.6] | 54.5 [44.3, 65.9] / 54.5 [44.4, 62.6] | 61.4 [51.1, 71.6] / 61.4 [46.4, 73.7] | 60.2 [50.0, 70.5] / 60.2 [44.0, 74.3] |
| B all | 211 | 21 | 28.9 [23.2, 35.1] / 28.9 [24.0, 32.5] | 52.1 [45.0, 58.3] / 52.1 [31.2, 66.8] | 69.7 [63.5, 75.8] / 69.7 [62.0, 74.9] | 69.7 [63.0, 75.8] / 69.7 [57.8, 78.0] | 73.9 [68.2, 79.6] / 73.9 [63.0, 81.7] |
| D | 65 | 20 | 67.7 [55.4, 78.5] / 67.7 [55.6, 80.4] | 75.4 [64.6, 84.6] / 75.4 [65.3, 85.9] | 47.7 [35.4, 60.0] / 47.7 [35.5, 59.5] | 36.9 [24.6, 49.2] / 36.9 [26.0, 47.5] | 40.0 [27.7, 52.3] / 40.0 [28.3, 51.7] |

## 5. Building split (ADDENDUM step 0)

CAVEAT: models were trained on a TIME split that includes every building, so this is a by-building breakdown of the same test windows, not a true building hold-out.

| group | n | buildings | cheap both | cheap_causal both | full both (cluster CI) | m2 both | full label |
|---|---|---|---|---|---|---|---|
| B | holdout KN+VN | 10 | KN+VN | 100.0 | 100.0 | 90.0 [66.7, 100.0] (4 clusters) | 70.0 | 90.0 |
| B | KH+GW | 97 | GW+KH | 28.9 | 24.7 | 70.1 [62.6, 77.1] (20 clusters) | 69.1 | 73.2 |
| B | mixed | 104 | GW+KH+KN+SB+VN | 22.1 | 73.1 | 67.3 [47.9, 75.0] (14 clusters) | 78.8 | 69.2 |
| D | holdout KN+VN | 2 | VN | 50.0 | 50.0 | 0.0 [0.0, 0.0] (2 clusters) | 0.0 | 0.0 |
| D | KH+GW | 43 | KH | 67.4 | 74.4 | 51.2 [35.9, 68.3] (18 clusters) | 51.2 | 51.2 |
| D | mixed | 20 | KH+SB+VN | 70.0 | 80.0 | 45.0 [25.0, 68.8] (12 clusters) | 20.0 | 45.0 |
| B+D | holdout KN+VN | 12 | KN+VN | 91.7 | 91.7 | 75.0 [50.0, 100.0] (4 clusters) | 58.3 | 75.0 |
| B+D | KH+GW | 140 | GW+KH | 40.7 | 40.0 | 64.3 [55.8, 73.0] (21 clusters) | 63.6 | 66.4 |
| B+D | mixed | 124 | GW+KH+KN+SB+VN | 29.8 | 74.2 | 63.7 [47.0, 71.5] (19 clusters) | 69.4 | 65.3 |

## 6. SDH (Kaggle ranakrc/smart-building-system), unscored routing (ADDENDUM steps 1 + 4)

Adapter ext_adapt.py (thresholds sdh_thresholds.json, frozen before the run). n=200 windows, 48 rooms. No labels, no accuracy claim.

- flagged-domain counts: {'1': 199, '2': 1}; app domain counts (Go): {'1': 108, '2': 92}
- trigger rates %: {'domains>=2 (app, Go)': 46.0, 'domains>=2 (app, python)': 46.0, 'flagged domains>=2': 0.5, 'any critical (Go)': 0.5, 'rules-vs-agent disagree (Go)': 15.0, 'agent uncertain': 18.0, 'site-tree links (campus tree)': 14.5, 'domains>=2 OR disagree (Go)': 51.5, 'Go all-normal skip': 70.0}
- escalation rate (domains>=2): 46.0 %
- discordance vs full %: {'cheap vs full': {'label_or_sev': 60.5, 'label': 60.0, 'sev': 34.5}, 'cheap_causal vs full': {'label_or_sev': 48.0, 'label': 47.0, 'sev': 34.5}, 'm2 vs full': {'label_or_sev': 53.0, 'label': 52.5, 'sev': 36.5}}
- host cost s/case: {'cheap_agents': 6.16, 'full': 18.82, 'm2': 12.33, 'policy_domains2': 11.86}
- valid/format %: {'full': {'raw': 99.0, 'go': 100.0}, 'm2': {'raw': 97.0, 'go': 97.5}, 'agents': 100.0}
- severity distribution: {'cheap': {'normal': 168, 'warning': 4, 'sensor_fault': 27, 'critical': 1}, 'cheap_causal': {'normal': 168, 'warning': 4, 'sensor_fault': 27, 'critical': 1}, 'full': {'warning': 55, 'normal': 112, 'sensor_fault': 33}, 'm2': {'normal': 164, 'warning': 12, 'sensor_fault': 19, 'null': 5}}

## Caveats

- Building split is a breakdown of time-split test windows; every model saw every building in training.
- Step-1 `causal` was designed after `fix` underperformed: report it as post-hoc.
- SDH: all sensors sit on campus app keys / campus tree (site links are campus links); model-side rule cards stay campus cards; only flagging uses SDH quiet-day thresholds.
- Go hvac rules not run (python port kept for hvac sensors).
