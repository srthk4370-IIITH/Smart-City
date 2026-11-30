# Escalation paper rerun (2026-11-29): today's app logic, fair 5+ stratum, label-bias A/B

Run `smoke`, 2 Set B cases (1 old + 1 new 5+) + 1 Set D. Generated 2026-11-28 22:50:29. Raw = paper scoring (invalid -> fallbackReport); go = Go post-processing port (gopost.py: checkReportV3For subset, contextFixReport corroborated rise, severityGuard incl. #82 beyond-critical and 2026-11-29 recoveredPeak, faultGuard). Bootstrap 95 % CI, exact McNemar on paired both-correct.

## Set B, with Go post-processing

| stratum | n | arm | label % | severity % | both % | missed critical |
|---|---|---|---|---|---|---|
| 5+ | 2 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| 5+ | 2 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/2 |
| 5+ | 2 | full (agents+reasoner) | 50.0 [0.0, 100.0] | 100.0 [100.0, 100.0] | 50.0 [0.0, 100.0] | 0/2 |
| 5+ | 2 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| 5+ | 2 | Mode 2-fair (reasoner, no agents) | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 1/2 |
| 5+ old (2 heat families) | 1 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ old (2 heat families) | 1 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ old (2 heat families) | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ old (2 heat families) | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ old (2 heat families) | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ new (6 families) | 1 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| 5+ new (6 families) | 1 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ new (6 families) | 1 | full (agents+reasoner) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ new (6 families) | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| 5+ new (6 families) | 1 | Mode 2-fair (reasoner, no agents) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| 5+ with >=5 domains | 1 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ with >=5 domains | 1 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ with >=5 domains | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ with >=5 domains | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ with >=5 domains | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B old 153 | 1 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| B old 153 | 1 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| B old 153 | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B old 153 | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| B old 153 | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B all | 2 | cheap (isolatedReport) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| B all | 2 | cheap_x (fallbackReport) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/2 |
| B all | 2 | full (agents+reasoner) | 50.0 [0.0, 100.0] | 100.0 [100.0, 100.0] | 50.0 [0.0, 100.0] | 0/2 |
| B all | 2 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| B all | 2 | Mode 2-fair (reasoner, no agents) | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 1/2 |

Paired McNemar (go; b = first right & second wrong, c = reverse):

- 5+, full vs full_lb (both, n=2): b=1 c=0 p=1.0
- 5+, full vs full_lb (label, n=2): b=1 c=0 p=1.0
- 5+, full vs m2 (both, n=2): b=0 c=0 p=1.0
- 5+, full vs m2 (label, n=2): b=0 c=0 p=1.0
- 5+, full_lb vs m2 (both, n=2): b=0 c=1 p=1.0
- 5+, full_lb vs m2 (label, n=2): b=0 c=1 p=1.0
- 5+, full vs cheap (both, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap (label, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap_x (both, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap_x (label, n=2): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs full_lb (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs full_lb (label, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ old (2 heat families), full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ old (2 heat families), full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- 5+ old (2 heat families), full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- 5+ old (2 heat families), full vs cheap (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap (label, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- 5+ new (6 families), full vs full_lb (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs full_lb (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full_lb vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full_lb vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap_x (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap_x (label, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full vs full_lb (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs full_lb (label, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- 5+ with >=5 domains, full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- 5+ with >=5 domains, full vs cheap (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap (label, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs full_lb (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs full_lb (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs m2 (both, n=1): b=0 c=0 p=1.0
- B old 153, full vs m2 (label, n=1): b=0 c=0 p=1.0
- B old 153, full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- B old 153, full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- B old 153, full vs cheap (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- B all, full vs full_lb (both, n=2): b=1 c=0 p=1.0
- B all, full vs full_lb (label, n=2): b=1 c=0 p=1.0
- B all, full vs m2 (both, n=2): b=0 c=0 p=1.0
- B all, full vs m2 (label, n=2): b=0 c=0 p=1.0
- B all, full_lb vs m2 (both, n=2): b=0 c=1 p=1.0
- B all, full_lb vs m2 (label, n=2): b=0 c=1 p=1.0
- B all, full vs cheap (both, n=2): b=1 c=0 p=1.0
- B all, full vs cheap (label, n=2): b=1 c=0 p=1.0
- B all, full vs cheap_x (both, n=2): b=1 c=0 p=1.0
- B all, full vs cheap_x (label, n=2): b=1 c=0 p=1.0

## Set B, raw (paper scoring, no Go post-processing)

| stratum | n | arm | label % | severity % | both % | missed critical |
|---|---|---|---|---|---|---|
| 5+ | 2 | full (agents+reasoner) | 50.0 [0.0, 100.0] | 100.0 [100.0, 100.0] | 50.0 [0.0, 100.0] | 0/2 |
| 5+ | 2 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| 5+ | 2 | Mode 2-fair (reasoner, no agents) | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 1/2 |
| 5+ old (2 heat families) | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ old (2 heat families) | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ old (2 heat families) | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ new (6 families) | 1 | full (agents+reasoner) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ new (6 families) | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| 5+ new (6 families) | 1 | Mode 2-fair (reasoner, no agents) | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| 5+ with >=5 domains | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| 5+ with >=5 domains | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| 5+ with >=5 domains | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B old 153 | 1 | full (agents+reasoner) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B old 153 | 1 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0/1 |
| B old 153 | 1 | Mode 2-fair (reasoner, no agents) | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| B all | 2 | full (agents+reasoner) | 50.0 [0.0, 100.0] | 100.0 [100.0, 100.0] | 50.0 [0.0, 100.0] | 0/2 |
| B all | 2 | full_lb (cause = local guess) | 0.0 [0.0, 0.0] | 50.0 [0.0, 100.0] | 0.0 [0.0, 0.0] | 1/2 |
| B all | 2 | Mode 2-fair (reasoner, no agents) | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 50.0 [0.0, 100.0] | 1/2 |

Paired McNemar (raw; b = first right & second wrong, c = reverse):

- 5+, full vs full_lb (both, n=2): b=1 c=0 p=1.0
- 5+, full vs full_lb (label, n=2): b=1 c=0 p=1.0
- 5+, full vs m2 (both, n=2): b=0 c=0 p=1.0
- 5+, full vs m2 (label, n=2): b=0 c=0 p=1.0
- 5+, full_lb vs m2 (both, n=2): b=0 c=1 p=1.0
- 5+, full_lb vs m2 (label, n=2): b=0 c=1 p=1.0
- 5+, full vs cheap (both, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap (label, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap_x (both, n=2): b=1 c=0 p=1.0
- 5+, full vs cheap_x (label, n=2): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs full_lb (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs full_lb (label, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ old (2 heat families), full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ old (2 heat families), full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- 5+ old (2 heat families), full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- 5+ old (2 heat families), full vs cheap (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap (label, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- 5+ old (2 heat families), full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- 5+ new (6 families), full vs full_lb (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs full_lb (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full_lb vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full_lb vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap (label, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap_x (both, n=1): b=0 c=0 p=1.0
- 5+ new (6 families), full vs cheap_x (label, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full vs full_lb (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs full_lb (label, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs m2 (both, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full vs m2 (label, n=1): b=0 c=0 p=1.0
- 5+ with >=5 domains, full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- 5+ with >=5 domains, full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- 5+ with >=5 domains, full vs cheap (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap (label, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- 5+ with >=5 domains, full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs full_lb (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs full_lb (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs m2 (both, n=1): b=0 c=0 p=1.0
- B old 153, full vs m2 (label, n=1): b=0 c=0 p=1.0
- B old 153, full_lb vs m2 (both, n=1): b=0 c=1 p=1.0
- B old 153, full_lb vs m2 (label, n=1): b=0 c=1 p=1.0
- B old 153, full vs cheap (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap (label, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap_x (both, n=1): b=1 c=0 p=1.0
- B old 153, full vs cheap_x (label, n=1): b=1 c=0 p=1.0
- B all, full vs full_lb (both, n=2): b=1 c=0 p=1.0
- B all, full vs full_lb (label, n=2): b=1 c=0 p=1.0
- B all, full vs m2 (both, n=2): b=0 c=0 p=1.0
- B all, full vs m2 (label, n=2): b=0 c=0 p=1.0
- B all, full_lb vs m2 (both, n=2): b=0 c=1 p=1.0
- B all, full_lb vs m2 (label, n=2): b=0 c=1 p=1.0
- B all, full vs cheap (both, n=2): b=1 c=0 p=1.0
- B all, full vs cheap (label, n=2): b=1 c=0 p=1.0
- B all, full vs cheap_x (both, n=2): b=1 c=0 p=1.0
- B all, full vs cheap_x (label, n=2): b=1 c=0 p=1.0

## Go post-processing: what changed

| arm | valid raw % | valid go % | label changed | severity changed | guard notes (top) |
|---|---|---|---|---|---|
| full | 66.7 | 66.7 | 0/3 | 0/3 | invalid x1 |
| full_lb | 100.0 | 100.0 | 0/3 | 0/3 |  |
| m2 | 100.0 | 100.0 | 0/3 | 0/3 |  |

## Set D (negative controls, n=1)

| arm | variant | both % | label % | false alarm (warning/critical on gold normal) |
|---|---|---|---|---|
| cheap (isolatedReport) | go | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| cheap_x (fallbackReport) | go | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0/1 |
| full (agents+reasoner) | go | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| full (agents+reasoner) | raw | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| full_lb (cause = local guess) | go | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| full_lb (cause = local guess) | raw | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| Mode 2-fair (reasoner, no agents) | go | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |
| Mode 2-fair (reasoner, no agents) | raw | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1/1 |

## 5+ per gold label (go): label accuracy % (n)

| gold label | n | full | full_lb | m2 |
|---|---|---|---|---|
| water_leak_or_overuse | 1 | 0.0 | 0.0 | 0.0 |
| weather_driven | 1 | 100.0 | 0.0 | 100.0 |

## Host cost (laptop GPU, reasoner only)

| arm | n | wall s mean | p90 | prefill tok | decode tok | think on % |
|---|---|---|---|---|---|---|
| full | 3 | 17.68 | 22.02 | 2628.0 | 531.3 | 66.7 |
| full_lb | 3 | 18.65 | 21.76 | 2224.0 | 581.3 | 66.7 |
| m2 | 3 | 16.06 | 18.24 | 1903.0 | 507.0 | 100.0 |

Open issues: the Go policy gate's evidence-id / number-in-input / checklist checks are not ported (a report Go rejects for those counts as valid here); the coverage retry is off on the board profile (add-lines only, no label/severity change); host GPU Q4_0, not the board NPU.

