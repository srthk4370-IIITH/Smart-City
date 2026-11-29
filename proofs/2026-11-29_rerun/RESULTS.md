# Escalation paper rerun (2026-11-29): today's app logic, fair 5+ stratum, label-bias A/B

Run `main`, 211 Set B cases (153 old + 58 new 5+) + 65 Set D. Generated 2026-11-29 03:28:03. Raw = paper scoring (invalid -> fallbackReport); go = Go post-processing port (gopost.py: checkReportV3For subset, contextFixReport corroborated rise, severityGuard incl. #82 beyond-critical and 2026-11-29 recoveredPeak, faultGuard). Bootstrap 95 % CI, exact McNemar on paired both-correct.

## Set B, with Go post-processing

| stratum | n | arm | label % | severity % | both % | missed critical |
|---|---|---|---|---|---|---|
| 2 | 63 | cheap (isolatedReport) | 46.0 [33.3, 58.7] | 79.4 [68.3, 88.9] | 42.9 [31.7, 55.6] | 1/33 |
| 2 | 63 | cheap_x (fallbackReport) | 38.1 [27.0, 49.2] | 82.5 [73.0, 92.1] | 38.1 [27.0, 50.8] | 1/33 |
| 2 | 63 | full (agents+reasoner) | 84.1 [74.6, 92.1] | 96.8 [92.1, 100.0] | 82.5 [73.0, 92.1] | 0/33 |
| 2 | 63 | full_lb (cause = local guess) | 76.2 [65.1, 87.3] | 95.2 [88.9, 100.0] | 76.2 [65.1, 87.3] | 1/33 |
| 2 | 63 | Mode 2-fair (reasoner, no agents) | 85.7 [76.2, 93.7] | 95.2 [90.5, 100.0] | 84.1 [74.6, 92.1] | 0/33 |
| 3-4 | 60 | cheap (isolatedReport) | 11.7 [5.0, 20.0] | 85.0 [75.0, 93.3] | 10.0 [3.3, 18.3] | 1/33 |
| 3-4 | 60 | cheap_x (fallbackReport) | 20.0 [10.0, 30.0] | 88.3 [80.0, 96.7] | 20.0 [11.6, 30.0] | 1/33 |
| 3-4 | 60 | full (agents+reasoner) | 80.0 [70.0, 90.0] | 98.3 [95.0, 100.0] | 78.3 [66.7, 88.3] | 0/33 |
| 3-4 | 60 | full_lb (cause = local guess) | 78.3 [68.3, 88.3] | 96.7 [91.7, 100.0] | 75.0 [63.3, 86.7] | 0/33 |
| 3-4 | 60 | Mode 2-fair (reasoner, no agents) | 86.7 [78.3, 95.0] | 96.7 [91.7, 100.0] | 83.3 [73.3, 93.3] | 0/33 |
| 5+ | 88 | cheap (isolatedReport) | 31.8 [21.6, 40.9] | 80.7 [71.6, 88.6] | 31.8 [22.7, 40.9] | 12/50 |
| 5+ | 88 | cheap_x (fallbackReport) | 38.6 [28.4, 48.9] | 83.0 [75.0, 90.9] | 38.6 [28.4, 48.9] | 4/50 |
| 5+ | 88 | full (agents+reasoner) | 58.0 [46.6, 68.2] | 87.5 [80.7, 94.3] | 54.5 [44.3, 64.8] | 7/50 |
| 5+ | 88 | full_lb (cause = local guess) | 64.8 [54.5, 73.9] | 87.5 [79.5, 94.3] | 61.4 [51.1, 71.6] | 7/50 |
| 5+ | 88 | Mode 2-fair (reasoner, no agents) | 62.5 [52.3, 72.7] | 78.4 [69.3, 86.4] | 60.2 [50.0, 70.5] | 6/50 |
| 5+ old (2 heat families) | 30 | cheap (isolatedReport) | 20.0 [6.7, 33.3] | 86.7 [73.3, 96.7] | 20.0 [6.7, 33.3] | 1/22 |
| 5+ old (2 heat families) | 30 | cheap_x (fallbackReport) | 33.3 [16.7, 50.0] | 86.7 [73.3, 96.7] | 33.3 [16.7, 50.0] | 0/22 |
| 5+ old (2 heat families) | 30 | full (agents+reasoner) | 76.7 [60.0, 90.0] | 96.7 [90.0, 100.0] | 73.3 [56.7, 86.7] | 0/22 |
| 5+ old (2 heat families) | 30 | full_lb (cause = local guess) | 86.7 [73.3, 96.7] | 93.3 [83.3, 100.0] | 83.3 [70.0, 96.7] | 0/22 |
| 5+ old (2 heat families) | 30 | Mode 2-fair (reasoner, no agents) | 96.7 [90.0, 100.0] | 100.0 [100.0, 100.0] | 96.7 [90.0, 100.0] | 0/22 |
| 5+ new (6 families) | 58 | cheap (isolatedReport) | 37.9 [25.9, 50.0] | 77.6 [67.2, 87.9] | 37.9 [25.9, 51.7] | 11/28 |
| 5+ new (6 families) | 58 | cheap_x (fallbackReport) | 41.4 [29.3, 53.4] | 81.0 [70.7, 89.7] | 41.4 [27.6, 53.4] | 4/28 |
| 5+ new (6 families) | 58 | full (agents+reasoner) | 48.3 [34.5, 60.3] | 82.8 [72.4, 91.4] | 44.8 [32.8, 56.9] | 7/28 |
| 5+ new (6 families) | 58 | full_lb (cause = local guess) | 53.4 [41.4, 65.5] | 84.5 [75.8, 93.1] | 50.0 [36.2, 63.8] | 7/28 |
| 5+ new (6 families) | 58 | Mode 2-fair (reasoner, no agents) | 44.8 [32.8, 58.6] | 67.2 [55.2, 79.3] | 41.4 [29.3, 53.4] | 6/28 |
| 5+ with >=5 domains | 30 | cheap (isolatedReport) | 20.0 [6.7, 33.3] | 86.7 [73.3, 96.7] | 20.0 [6.7, 33.3] | 1/22 |
| 5+ with >=5 domains | 30 | cheap_x (fallbackReport) | 33.3 [16.7, 50.0] | 86.7 [73.3, 96.7] | 33.3 [16.7, 50.0] | 0/22 |
| 5+ with >=5 domains | 30 | full (agents+reasoner) | 76.7 [60.0, 90.0] | 96.7 [90.0, 100.0] | 73.3 [56.7, 90.0] | 0/22 |
| 5+ with >=5 domains | 30 | full_lb (cause = local guess) | 86.7 [73.3, 96.7] | 93.3 [83.3, 100.0] | 83.3 [70.0, 96.7] | 0/22 |
| 5+ with >=5 domains | 30 | Mode 2-fair (reasoner, no agents) | 96.7 [90.0, 100.0] | 100.0 [100.0, 100.0] | 96.7 [90.0, 100.0] | 0/22 |
| B old 153 | 153 | cheap (isolatedReport) | 27.5 [20.9, 34.6] | 83.0 [76.5, 88.9] | 25.5 [19.0, 32.7] | 3/88 |
| B old 153 | 153 | cheap_x (fallbackReport) | 30.1 [22.9, 37.3] | 85.6 [79.7, 90.8] | 30.1 [22.9, 37.3] | 2/88 |
| B old 153 | 153 | full (agents+reasoner) | 81.0 [74.5, 86.9] | 97.4 [94.8, 99.3] | 79.1 [72.5, 85.0] | 0/88 |
| B old 153 | 153 | full_lb (cause = local guess) | 79.1 [72.5, 85.0] | 95.4 [92.2, 98.0] | 77.1 [69.9, 83.7] | 1/88 |
| B old 153 | 153 | Mode 2-fair (reasoner, no agents) | 88.2 [83.0, 92.8] | 96.7 [93.5, 99.3] | 86.3 [80.4, 91.5] | 0/88 |
| B all | 211 | cheap (isolatedReport) | 30.3 [24.2, 37.0] | 81.5 [76.3, 86.7] | 28.9 [22.7, 35.1] | 14/116 |
| B all | 211 | cheap_x (fallbackReport) | 33.2 [26.5, 39.3] | 84.4 [79.1, 89.1] | 33.2 [27.0, 39.8] | 6/116 |
| B all | 211 | full (agents+reasoner) | 72.0 [65.9, 77.7] | 93.4 [89.6, 96.7] | 69.7 [63.5, 75.8] | 7/116 |
| B all | 211 | full_lb (cause = local guess) | 72.0 [65.4, 78.2] | 92.4 [88.6, 95.7] | 69.7 [63.5, 75.8] | 8/116 |
| B all | 211 | Mode 2-fair (reasoner, no agents) | 76.3 [70.1, 82.0] | 88.6 [84.4, 92.9] | 73.9 [68.2, 80.1] | 6/116 |

Paired McNemar (go; b = first right & second wrong, c = reverse):

- 2, full vs full_lb (both, n=63): b=12 c=8 p=0.5034
- 2, full vs full_lb (label, n=63): b=12 c=7 p=0.3593
- 2, full vs m2 (both, n=63): b=6 c=7 p=1.0
- 2, full vs m2 (label, n=63): b=5 c=6 p=1.0
- 2, full_lb vs m2 (both, n=63): b=6 c=11 p=0.3323
- 2, full_lb vs m2 (label, n=63): b=5 c=11 p=0.2101
- 2, full vs cheap (both, n=63): b=29 c=4 p=0.0
- 2, full vs cheap (label, n=63): b=29 c=5 p=0.0
- 2, full vs cheap_x (both, n=63): b=32 c=4 p=0.0
- 2, full vs cheap_x (label, n=63): b=33 c=4 p=0.0
- 3-4, full vs full_lb (both, n=60): b=11 c=9 p=0.8238
- 3-4, full vs full_lb (label, n=60): b=9 c=8 p=1.0
- 3-4, full vs m2 (both, n=60): b=8 c=11 p=0.6476
- 3-4, full vs m2 (label, n=60): b=6 c=10 p=0.4545
- 3-4, full_lb vs m2 (both, n=60): b=7 c=12 p=0.3593
- 3-4, full_lb vs m2 (label, n=60): b=5 c=10 p=0.3018
- 3-4, full vs cheap (both, n=60): b=41 c=0 p=0.0
- 3-4, full vs cheap (label, n=60): b=41 c=0 p=0.0
- 3-4, full vs cheap_x (both, n=60): b=35 c=0 p=0.0
- 3-4, full vs cheap_x (label, n=60): b=36 c=0 p=0.0
- 5+, full vs full_lb (both, n=88): b=6 c=12 p=0.2379
- 5+, full vs full_lb (label, n=88): b=7 c=13 p=0.2632
- 5+, full vs m2 (both, n=88): b=14 c=19 p=0.4869
- 5+, full vs m2 (label, n=88): b=15 c=19 p=0.6076
- 5+, full_lb vs m2 (both, n=88): b=15 c=14 p=1.0
- 5+, full_lb vs m2 (label, n=88): b=16 c=14 p=0.8555
- 5+, full vs cheap (both, n=88): b=23 c=3 p=0.0001
- 5+, full vs cheap (label, n=88): b=26 c=3 p=0.0
- 5+, full vs cheap_x (both, n=88): b=20 c=6 p=0.0094
- 5+, full vs cheap_x (label, n=88): b=23 c=6 p=0.0023
- 5+ old (2 heat families), full vs full_lb (both, n=30): b=3 c=6 p=0.5078
- 5+ old (2 heat families), full vs full_lb (label, n=30): b=3 c=6 p=0.5078
- 5+ old (2 heat families), full vs m2 (both, n=30): b=0 c=7 p=0.0156
- 5+ old (2 heat families), full vs m2 (label, n=30): b=0 c=6 p=0.0312
- 5+ old (2 heat families), full_lb vs m2 (both, n=30): b=1 c=5 p=0.2188
- 5+ old (2 heat families), full_lb vs m2 (label, n=30): b=1 c=4 p=0.375
- 5+ old (2 heat families), full vs cheap (both, n=30): b=16 c=0 p=0.0
- 5+ old (2 heat families), full vs cheap (label, n=30): b=17 c=0 p=0.0
- 5+ old (2 heat families), full vs cheap_x (both, n=30): b=13 c=1 p=0.0018
- 5+ old (2 heat families), full vs cheap_x (label, n=30): b=14 c=1 p=0.001
- 5+ new (6 families), full vs full_lb (both, n=58): b=3 c=6 p=0.5078
- 5+ new (6 families), full vs full_lb (label, n=58): b=4 c=7 p=0.5488
- 5+ new (6 families), full vs m2 (both, n=58): b=14 c=12 p=0.845
- 5+ new (6 families), full vs m2 (label, n=58): b=15 c=13 p=0.8506
- 5+ new (6 families), full_lb vs m2 (both, n=58): b=14 c=9 p=0.4049
- 5+ new (6 families), full_lb vs m2 (label, n=58): b=15 c=10 p=0.4244
- 5+ new (6 families), full vs cheap (both, n=58): b=7 c=3 p=0.3438
- 5+ new (6 families), full vs cheap (label, n=58): b=9 c=3 p=0.146
- 5+ new (6 families), full vs cheap_x (both, n=58): b=7 c=5 p=0.7744
- 5+ new (6 families), full vs cheap_x (label, n=58): b=9 c=5 p=0.424
- 5+ with >=5 domains, full vs full_lb (both, n=30): b=3 c=6 p=0.5078
- 5+ with >=5 domains, full vs full_lb (label, n=30): b=3 c=6 p=0.5078
- 5+ with >=5 domains, full vs m2 (both, n=30): b=0 c=7 p=0.0156
- 5+ with >=5 domains, full vs m2 (label, n=30): b=0 c=6 p=0.0312
- 5+ with >=5 domains, full_lb vs m2 (both, n=30): b=1 c=5 p=0.2188
- 5+ with >=5 domains, full_lb vs m2 (label, n=30): b=1 c=4 p=0.375
- 5+ with >=5 domains, full vs cheap (both, n=30): b=16 c=0 p=0.0
- 5+ with >=5 domains, full vs cheap (label, n=30): b=17 c=0 p=0.0
- 5+ with >=5 domains, full vs cheap_x (both, n=30): b=13 c=1 p=0.0018
- 5+ with >=5 domains, full vs cheap_x (label, n=30): b=14 c=1 p=0.001
- B old 153, full vs full_lb (both, n=153): b=26 c=23 p=0.7754
- B old 153, full vs full_lb (label, n=153): b=24 c=21 p=0.766
- B old 153, full vs m2 (both, n=153): b=14 c=25 p=0.1081
- B old 153, full vs m2 (label, n=153): b=11 c=22 p=0.0801
- B old 153, full_lb vs m2 (both, n=153): b=14 c=28 p=0.0436
- B old 153, full_lb vs m2 (label, n=153): b=11 c=25 p=0.0288
- B old 153, full vs cheap (both, n=153): b=86 c=4 p=0.0
- B old 153, full vs cheap (label, n=153): b=87 c=5 p=0.0
- B old 153, full vs cheap_x (both, n=153): b=80 c=5 p=0.0
- B old 153, full vs cheap_x (label, n=153): b=83 c=5 p=0.0
- B all, full vs full_lb (both, n=211): b=29 c=29 p=1.0
- B all, full vs full_lb (label, n=211): b=28 c=28 p=1.0
- B all, full vs m2 (both, n=211): b=28 c=37 p=0.3211
- B all, full vs m2 (label, n=211): b=26 c=35 p=0.3057
- B all, full_lb vs m2 (both, n=211): b=28 c=37 p=0.3211
- B all, full_lb vs m2 (label, n=211): b=26 c=35 p=0.3057
- B all, full vs cheap (both, n=211): b=93 c=7 p=0.0
- B all, full vs cheap (label, n=211): b=96 c=8 p=0.0
- B all, full vs cheap_x (both, n=211): b=87 c=10 p=0.0
- B all, full vs cheap_x (label, n=211): b=92 c=10 p=0.0

## Set B, raw (paper scoring, no Go post-processing)

| stratum | n | arm | label % | severity % | both % | missed critical |
|---|---|---|---|---|---|---|
| 2 | 63 | full (agents+reasoner) | 85.7 [77.8, 93.7] | 93.7 [87.3, 98.4] | 82.5 [73.0, 92.1] | 1/33 |
| 2 | 63 | full_lb (cause = local guess) | 77.8 [66.7, 87.3] | 90.5 [82.5, 96.8] | 76.2 [65.1, 85.7] | 2/33 |
| 2 | 63 | Mode 2-fair (reasoner, no agents) | 85.7 [76.2, 93.7] | 88.9 [81.0, 96.8] | 81.0 [69.8, 90.5] | 3/33 |
| 3-4 | 60 | full (agents+reasoner) | 80.0 [70.0, 90.0] | 95.0 [88.3, 100.0] | 78.3 [66.7, 88.3] | 2/33 |
| 3-4 | 60 | full_lb (cause = local guess) | 78.3 [66.7, 88.3] | 91.7 [85.0, 98.3] | 73.3 [61.7, 85.0] | 2/33 |
| 3-4 | 60 | Mode 2-fair (reasoner, no agents) | 86.7 [76.7, 95.0] | 63.3 [51.7, 75.0] | 51.7 [38.3, 65.0] | 17/33 |
| 5+ | 88 | full (agents+reasoner) | 58.0 [47.7, 68.2] | 83.0 [75.0, 90.9] | 52.3 [42.0, 62.5] | 11/50 |
| 5+ | 88 | full_lb (cause = local guess) | 63.6 [53.4, 73.9] | 85.2 [77.3, 92.0] | 58.0 [47.7, 68.2] | 9/50 |
| 5+ | 88 | Mode 2-fair (reasoner, no agents) | 62.5 [52.3, 72.7] | 67.0 [56.8, 76.1] | 55.7 [45.5, 65.9] | 15/50 |
| 5+ old (2 heat families) | 30 | full (agents+reasoner) | 76.7 [60.0, 90.0] | 90.0 [80.0, 100.0] | 66.7 [50.0, 83.3] | 2/22 |
| 5+ old (2 heat families) | 30 | full_lb (cause = local guess) | 86.7 [73.3, 96.7] | 83.3 [70.0, 96.7] | 73.3 [56.7, 86.7] | 3/22 |
| 5+ old (2 heat families) | 30 | Mode 2-fair (reasoner, no agents) | 96.7 [90.0, 100.0] | 93.3 [83.3, 100.0] | 90.0 [76.7, 100.0] | 2/22 |
| 5+ new (6 families) | 58 | full (agents+reasoner) | 48.3 [34.5, 60.3] | 79.3 [69.0, 89.7] | 44.8 [31.0, 56.9] | 9/28 |
| 5+ new (6 families) | 58 | full_lb (cause = local guess) | 51.7 [39.7, 63.8] | 86.2 [77.6, 94.8] | 50.0 [37.9, 62.1] | 6/28 |
| 5+ new (6 families) | 58 | Mode 2-fair (reasoner, no agents) | 44.8 [32.8, 56.9] | 53.4 [41.4, 67.2] | 37.9 [25.9, 50.0] | 13/28 |
| 5+ with >=5 domains | 30 | full (agents+reasoner) | 76.7 [60.0, 90.0] | 90.0 [80.0, 100.0] | 66.7 [50.0, 83.3] | 2/22 |
| 5+ with >=5 domains | 30 | full_lb (cause = local guess) | 86.7 [73.3, 96.7] | 83.3 [70.0, 96.7] | 73.3 [56.7, 90.0] | 3/22 |
| 5+ with >=5 domains | 30 | Mode 2-fair (reasoner, no agents) | 96.7 [90.0, 100.0] | 93.3 [83.3, 100.0] | 90.0 [76.7, 100.0] | 2/22 |
| B old 153 | 153 | full (agents+reasoner) | 81.7 [75.2, 87.6] | 93.5 [89.5, 97.4] | 77.8 [70.6, 83.7] | 5/88 |
| B old 153 | 153 | full_lb (cause = local guess) | 79.7 [73.2, 86.3] | 89.5 [84.3, 94.1] | 74.5 [67.3, 81.0] | 7/88 |
| B old 153 | 153 | Mode 2-fair (reasoner, no agents) | 88.2 [83.0, 92.8] | 79.7 [73.2, 85.6] | 71.2 [64.1, 78.4] | 22/88 |
| B all | 211 | full (agents+reasoner) | 72.5 [66.4, 78.2] | 89.6 [85.3, 93.4] | 68.7 [62.6, 74.9] | 14/116 |
| B all | 211 | full_lb (cause = local guess) | 72.0 [65.9, 77.7] | 88.6 [83.9, 92.9] | 67.8 [61.1, 73.9] | 13/116 |
| B all | 211 | Mode 2-fair (reasoner, no agents) | 76.3 [70.1, 82.0] | 72.5 [66.8, 78.2] | 62.1 [55.5, 68.2] | 35/116 |

Paired McNemar (raw; b = first right & second wrong, c = reverse):

- 2, full vs full_lb (both, n=63): b=11 c=7 p=0.4807
- 2, full vs full_lb (label, n=63): b=11 c=6 p=0.3323
- 2, full vs m2 (both, n=63): b=9 c=8 p=1.0
- 2, full vs m2 (label, n=63): b=6 c=6 p=1.0
- 2, full_lb vs m2 (both, n=63): b=8 c=11 p=0.6476
- 2, full_lb vs m2 (label, n=63): b=5 c=10 p=0.3018
- 2, full vs cheap (both, n=63): b=28 c=3 p=0.0
- 2, full vs cheap (label, n=63): b=29 c=4 p=0.0
- 2, full vs cheap_x (both, n=63): b=31 c=3 p=0.0
- 2, full vs cheap_x (label, n=63): b=33 c=3 p=0.0
- 3-4, full vs full_lb (both, n=60): b=12 c=9 p=0.6636
- 3-4, full vs full_lb (label, n=60): b=9 c=8 p=1.0
- 3-4, full vs m2 (both, n=60): b=24 c=8 p=0.007
- 3-4, full vs m2 (label, n=60): b=6 c=10 p=0.4545
- 3-4, full_lb vs m2 (both, n=60): b=23 c=10 p=0.0351
- 3-4, full_lb vs m2 (label, n=60): b=5 c=10 p=0.3018
- 3-4, full vs cheap (both, n=60): b=41 c=0 p=0.0
- 3-4, full vs cheap (label, n=60): b=41 c=0 p=0.0
- 3-4, full vs cheap_x (both, n=60): b=35 c=0 p=0.0
- 3-4, full vs cheap_x (label, n=60): b=36 c=0 p=0.0
- 5+, full vs full_lb (both, n=88): b=8 c=13 p=0.3833
- 5+, full vs full_lb (label, n=88): b=7 c=12 p=0.3593
- 5+, full vs m2 (both, n=88): b=17 c=20 p=0.7428
- 5+, full vs m2 (label, n=88): b=15 c=19 p=0.6076
- 5+, full_lb vs m2 (both, n=88): b=19 c=17 p=0.8679
- 5+, full_lb vs m2 (label, n=88): b=15 c=14 p=1.0
- 5+, full vs cheap (both, n=88): b=22 c=4 p=0.0005
- 5+, full vs cheap (label, n=88): b=26 c=3 p=0.0
- 5+, full vs cheap_x (both, n=88): b=19 c=7 p=0.029
- 5+, full vs cheap_x (label, n=88): b=23 c=6 p=0.0023
- 5+ old (2 heat families), full vs full_lb (both, n=30): b=5 c=7 p=0.7744
- 5+ old (2 heat families), full vs full_lb (label, n=30): b=3 c=6 p=0.5078
- 5+ old (2 heat families), full vs m2 (both, n=30): b=1 c=8 p=0.0391
- 5+ old (2 heat families), full vs m2 (label, n=30): b=0 c=6 p=0.0312
- 5+ old (2 heat families), full_lb vs m2 (both, n=30): b=3 c=8 p=0.2266
- 5+ old (2 heat families), full_lb vs m2 (label, n=30): b=1 c=4 p=0.375
- 5+ old (2 heat families), full vs cheap (both, n=30): b=15 c=1 p=0.0005
- 5+ old (2 heat families), full vs cheap (label, n=30): b=17 c=0 p=0.0
- 5+ old (2 heat families), full vs cheap_x (both, n=30): b=12 c=2 p=0.0129
- 5+ old (2 heat families), full vs cheap_x (label, n=30): b=14 c=1 p=0.001
- 5+ new (6 families), full vs full_lb (both, n=58): b=3 c=6 p=0.5078
- 5+ new (6 families), full vs full_lb (label, n=58): b=4 c=6 p=0.7539
- 5+ new (6 families), full vs m2 (both, n=58): b=16 c=12 p=0.5716
- 5+ new (6 families), full vs m2 (label, n=58): b=15 c=13 p=0.8506
- 5+ new (6 families), full_lb vs m2 (both, n=58): b=16 c=9 p=0.2295
- 5+ new (6 families), full_lb vs m2 (label, n=58): b=14 c=10 p=0.5413
- 5+ new (6 families), full vs cheap (both, n=58): b=7 c=3 p=0.3438
- 5+ new (6 families), full vs cheap (label, n=58): b=9 c=3 p=0.146
- 5+ new (6 families), full vs cheap_x (both, n=58): b=7 c=5 p=0.7744
- 5+ new (6 families), full vs cheap_x (label, n=58): b=9 c=5 p=0.424
- 5+ with >=5 domains, full vs full_lb (both, n=30): b=5 c=7 p=0.7744
- 5+ with >=5 domains, full vs full_lb (label, n=30): b=3 c=6 p=0.5078
- 5+ with >=5 domains, full vs m2 (both, n=30): b=1 c=8 p=0.0391
- 5+ with >=5 domains, full vs m2 (label, n=30): b=0 c=6 p=0.0312
- 5+ with >=5 domains, full_lb vs m2 (both, n=30): b=3 c=8 p=0.2266
- 5+ with >=5 domains, full_lb vs m2 (label, n=30): b=1 c=4 p=0.375
- 5+ with >=5 domains, full vs cheap (both, n=30): b=15 c=1 p=0.0005
- 5+ with >=5 domains, full vs cheap (label, n=30): b=17 c=0 p=0.0
- 5+ with >=5 domains, full vs cheap_x (both, n=30): b=12 c=2 p=0.0129
- 5+ with >=5 domains, full vs cheap_x (label, n=30): b=14 c=1 p=0.001
- B old 153, full vs full_lb (both, n=153): b=28 c=23 p=0.5758
- B old 153, full vs full_lb (label, n=153): b=23 c=20 p=0.7608
- B old 153, full vs m2 (both, n=153): b=34 c=24 p=0.237
- B old 153, full vs m2 (label, n=153): b=12 c=22 p=0.1214
- B old 153, full_lb vs m2 (both, n=153): b=34 c=29 p=0.6147
- B old 153, full_lb vs m2 (label, n=153): b=11 c=24 p=0.041
- B old 153, full vs cheap (both, n=153): b=84 c=4 p=0.0
- B old 153, full vs cheap (label, n=153): b=87 c=4 p=0.0
- B old 153, full vs cheap_x (both, n=153): b=78 c=5 p=0.0
- B old 153, full vs cheap_x (label, n=153): b=83 c=4 p=0.0
- B all, full vs full_lb (both, n=211): b=31 c=29 p=0.8974
- B all, full vs full_lb (label, n=211): b=27 c=26 p=1.0
- B all, full vs m2 (both, n=211): b=50 c=36 p=0.1606
- B all, full vs m2 (label, n=211): b=27 c=35 p=0.3742
- B all, full_lb vs m2 (both, n=211): b=50 c=38 p=0.2408
- B all, full_lb vs m2 (label, n=211): b=25 c=34 p=0.2976
- B all, full vs cheap (both, n=211): b=91 c=7 p=0.0
- B all, full vs cheap (label, n=211): b=96 c=7 p=0.0
- B all, full vs cheap_x (both, n=211): b=85 c=10 p=0.0
- B all, full vs cheap_x (label, n=211): b=92 c=9 p=0.0

## Go post-processing: what changed

| arm | valid raw % | valid go % | label changed | severity changed | guard notes (top) |
|---|---|---|---|---|---|
| full | 97.5 | 98.9 | 10/276 | 14/276 | fault guard x6; beyond critical now x5; invalid x3; corroborated rise x2 |
| full_lb | 97.5 | 97.8 | 12/276 | 19/276 | fault guard x8; invalid x6; beyond critical now x4; normal vs rules warning x4; recovered peak x1 |
| m2 | 100.0 | 100.0 | 9/276 | 41/276 | beyond critical now x28; fault guard x9; normal vs rules critical x2; normal vs rules warning x2; corroborated rise x1 |

## Set D (negative controls, n=65)

| arm | variant | both % | label % | false alarm (warning/critical on gold normal) |
|---|---|---|---|---|
| cheap (isolatedReport) | go | 67.7 [56.9, 78.5] | 70.8 [60.0, 81.5] | 3/50 |
| cheap_x (fallbackReport) | go | 24.6 [13.8, 35.4] | 29.2 [18.5, 40.0] | 18/50 |
| full (agents+reasoner) | go | 47.7 [35.4, 60.0] | 47.7 [35.4, 60.0] | 16/50 |
| full (agents+reasoner) | raw | 47.7 [35.4, 60.0] | 49.2 [38.4, 61.5] | 14/50 |
| full_lb (cause = local guess) | go | 36.9 [26.2, 49.2] | 40.0 [29.2, 52.3] | 21/50 |
| full_lb (cause = local guess) | raw | 33.8 [23.1, 46.2] | 36.9 [26.2, 49.2] | 17/50 |
| Mode 2-fair (reasoner, no agents) | go | 40.0 [27.7, 52.3] | 40.0 [27.7, 52.3] | 24/50 |
| Mode 2-fair (reasoner, no agents) | raw | 40.0 [29.2, 52.3] | 40.0 [29.2, 52.3] | 17/50 |

## 5+ per gold label (go): label accuracy % (n)

| gold label | n | full | full_lb | m2 |
|---|---|---|---|---|
| air_pollution_event | 11 | 54.5 | 90.9 | 63.6 |
| hvac_or_thermal_issue | 11 | 81.8 | 72.7 | 81.8 |
| occupancy_driven_load | 11 | 9.1 | 9.1 | 63.6 |
| sensor_fault | 11 | 100.0 | 100.0 | 9.1 |
| water_leak_or_overuse | 14 | 7.1 | 7.1 | 14.3 |
| weather_driven | 30 | 76.7 | 86.7 | 96.7 |

## Host cost (laptop GPU, reasoner only)

| arm | n | wall s mean | p90 | prefill tok | decode tok | think on % |
|---|---|---|---|---|---|---|
| full | 276 | 17.3 | 20.39 | 1987.7 | 542.0 | 90.6 |
| full_lb | 276 | 17.49 | 20.29 | 2005.3 | 546.6 | 91.3 |
| m2 | 276 | 15.96 | 18.52 | 1586.8 | 511.1 | 94.9 |

Open issues: the Go policy gate's evidence-id / number-in-input / checklist checks are not ported (a report Go rejects for those counts as valid here); the coverage retry is off on the board profile (add-lines only, no label/severity change); host GPU Q4_0, not the board NPU.

