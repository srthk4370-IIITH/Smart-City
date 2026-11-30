# LBNL RTU v3: active-fault subsets, VAV slot, strict vs fair gold (scored after the run)

Generated 2026-11-30 04:23, tags `v3A` (campus cards) / `v3B` (+ LBNL RTU cards). Values % [95 % CI], cluster bootstrap by fault scenario. Field: Go post-processed report. Rules frozen in FAIR_SCORING.md before any v3 output.

## strict gold

| metric | A all faults | A fault active | A active + signal slot | B all faults | B fault active | B active + signal slot |
|---|---|---|---|---|---|---|
| severity acc, cheap | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| severity acc, full | 31.2 [22.2, 41.0] | 17.2 [7.4, 29.5] | 0.0 [0.0, 0.0] | 25.7 [18.8, 33.3] | 18.8 [8.8, 29.7] | 0.0 [0.0, 0.0] |
| severity acc, m2 | 21.5 [13.9, 29.2] | 7.8 [1.5, 16.7] | 0.0 [0.0, 0.0] | 24.3 [16.7, 32.7] | 18.8 [7.7, 31.1] | 0.0 [0.0, 0.0] |
| label acc, cheap | 20.8 [13.2, 28.5] | 6.2 [0.0, 14.3] | 0.0 [0.0, 0.0] | 15.3 [8.3, 22.9] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label acc, full | 9.7 [4.9, 16.0] | 10.9 [3.1, 20.3] | 0.0 [0.0, 0.0] | 18.8 [11.8, 26.4] | 21.9 [10.9, 33.9] | 0.0 [0.0, 0.0] |
| label acc, m2 | 9.0 [4.2, 14.6] | 7.8 [1.6, 14.9] | 3.1 [0.0, 9.4] | 15.3 [9.7, 21.5] | 21.9 [10.4, 34.4] | 0.0 [0.0, 0.0] |
| label+severity, cheap | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label+severity, full | 9.0 [4.9, 14.6] | 10.9 [3.1, 20.3] | 0.0 [0.0, 0.0] | 14.6 [9.0, 21.5] | 17.2 [7.7, 28.1] | 0.0 [0.0, 0.0] |
| label+severity, m2 | 2.1 [0.0, 4.9] | 3.1 [0.0, 8.1] | 0.0 [0.0, 0.0] | 11.8 [6.9, 18.1] | 18.8 [7.7, 31.1] | 0.0 [0.0, 0.0] |
| fault not called normal, cheap | 0.7 [0.0, 2.1] | 1.6 [0.0, 5.0] | 0.0 [0.0, 0.0] | 4.2 [0.7, 8.3] | 6.2 [0.0, 14.9] | 6.2 [0.0, 15.6] |
| fault not called normal, full | 53.5 [44.4, 62.5] | 46.9 [33.8, 60.3] | 53.1 [34.4, 71.9] | 45.8 [36.8, 54.2] | 50.0 [35.9, 63.5] | 53.1 [31.2, 75.0] |
| fault not called normal, m2 | 54.2 [45.1, 63.2] | 56.2 [41.0, 69.8] | 84.4 [68.8, 96.9] | 53.5 [43.8, 62.5] | 65.6 [51.6, 78.8] | 87.5 [75.0, 96.9] |
| missed critical, full | 20/20 | 4/4 | 0/0 | 19/20 | 4/4 | 0/0 |
| McNemar full vs cheap, both (p) | 0.0002 | 0.0156 | 1.0 | 0.0 | 0.001 | 1.0 |
| n fault cases (scenarios) | 144 (72) | 64 (37) | 32 (16) | 144 (72) | 64 (37) | 32 (16) |

## fair gold

| metric | A all faults | A fault active | A active + signal slot | B all faults | B fault active | B active + signal slot |
|---|---|---|---|---|---|---|
| severity acc, cheap | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 2.8 [0.0, 6.9] | 3.1 [0.0, 9.8] | 0.0 [0.0, 0.0] |
| severity acc, full | 39.6 [29.9, 49.3] | 17.2 [7.4, 29.5] | 0.0 [0.0, 0.0] | 32.6 [24.3, 41.0] | 21.9 [10.2, 33.3] | 0.0 [0.0, 0.0] |
| severity acc, m2 | 33.3 [24.3, 42.4] | 12.5 [3.2, 23.7] | 0.0 [0.0, 0.0] | 34.0 [25.0, 43.8] | 21.9 [9.4, 35.0] | 0.0 [0.0, 0.0] |
| label acc, cheap | 20.8 [13.2, 28.5] | 6.2 [0.0, 14.3] | 0.0 [0.0, 0.0] | 15.3 [8.3, 22.9] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label acc, full | 9.7 [4.9, 16.0] | 10.9 [3.1, 20.3] | 0.0 [0.0, 0.0] | 18.8 [11.8, 26.4] | 21.9 [10.9, 33.9] | 0.0 [0.0, 0.0] |
| label acc, m2 | 9.0 [4.2, 14.6] | 7.8 [1.6, 14.9] | 3.1 [0.0, 9.4] | 15.3 [9.7, 21.5] | 21.9 [10.4, 34.4] | 0.0 [0.0, 0.0] |
| label+severity, cheap | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label+severity, full | 9.0 [4.9, 14.6] | 10.9 [3.1, 20.3] | 0.0 [0.0, 0.0] | 16.0 [9.7, 22.2] | 18.8 [8.6, 29.7] | 0.0 [0.0, 0.0] |
| label+severity, m2 | 6.2 [2.1, 11.1] | 3.1 [0.0, 8.1] | 0.0 [0.0, 0.0] | 14.6 [9.0, 20.8] | 20.3 [9.0, 32.8] | 0.0 [0.0, 0.0] |
| fault not called normal, cheap | 0.7 [0.0, 2.1] | 1.6 [0.0, 5.0] | 0.0 [0.0, 0.0] | 4.2 [0.7, 8.3] | 6.2 [0.0, 14.9] | 6.2 [0.0, 15.6] |
| fault not called normal, full | 53.5 [44.4, 62.5] | 46.9 [33.8, 60.3] | 53.1 [34.4, 71.9] | 45.8 [36.8, 54.2] | 50.0 [35.9, 63.5] | 53.1 [31.2, 75.0] |
| fault not called normal, m2 | 54.2 [45.1, 63.2] | 56.2 [41.0, 69.8] | 84.4 [68.8, 96.9] | 53.5 [43.8, 62.5] | 65.6 [51.6, 78.8] | 87.5 [75.0, 96.9] |
| missed critical, full | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| McNemar full vs cheap, both (p) | 0.0002 | 0.0156 | 1.0 | 0.0 | 0.0005 | 1.0 |
| n fault cases (scenarios) | 144 (72) | 64 (37) | 32 (16) | 144 (72) | 64 (37) | 32 (16) |

## Fault-free cases (n 38)

| path | A false alarm | B false alarm | A label normal | B label normal |
|---|---|---|---|---|
| cheap | 2.6 [0.0, 7.9] | 5.3 [0.0, 13.2] | 81.6 [68.4, 92.1] | 81.6 [68.4, 92.1] |
| full | 57.9 [42.1, 73.7] | 52.6 [36.8, 68.4] | 28.9 [15.8, 42.2] | 28.9 [15.8, 44.7] |
| m2 | 78.9 [65.8, 92.1] | 60.5 [44.7, 76.3] | 13.2 [2.6, 23.7] | 13.2 [2.6, 23.7] |

## Per family, label+severity % (fair gold; all / active)

| family | n | n active | A cheap | A full | A m2 | B cheap | B full | B m2 |
|---|---|---|---|---|---|---|---|---|
| Inc_Eco_SP | 32 | 11 | 0.0 / 0.0 | 12.5 / 27.3 | 9.4 / 18.2 | 0.0 / 0.0 | 28.1 / 36.4 | 15.6 / 27.3 |
| OA_damper_stuck | 32 | 17 | 0.0 / 0.0 | 18.8 / 23.5 | 0.0 / 0.0 | 0.0 / 0.0 | 28.1 / 41.2 | 34.4 / 52.9 |
| SA_temp_bias | 32 | 32 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 |
| condfouling | 10 | 0 | 0.0 / None | 10.0 / None | 40.0 / None | 0.0 / None | 20.0 / None | 20.0 / None |
| evapfouling | 10 | 0 | 0.0 / None | 10.0 / None | 0.0 / None | 0.0 / None | 10.0 / None | 0.0 / None |
| liquidpipe | 8 | 0 | 0.0 / None | 0.0 / None | 0.0 / None | 0.0 / None | 12.5 / None | 0.0 / None |
| overcharge | 6 | 0 | 0.0 / None | 0.0 / None | 16.7 / None | 0.0 / None | 0.0 / None | 16.7 / None |
| suctionpipe | 8 | 4 | 0.0 / 0.0 | 12.5 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 12.5 / 25.0 | 12.5 / 25.0 |
| undercharge | 6 | 0 | 0.0 / None | 0.0 / None | 16.7 / None | 0.0 / None | 0.0 / None | 16.7 / None |

## Caveats

- Zero-shot: no model saw LBNL data in training. Campus schema has no damper % or refrigerant pressure slot; those families have only indirect signals (signature slot partial).
- 'Active' = adapter physics check on hidden raw columns (damper / suction / discharge / compressor power out of band in >= 8 of last 12, or SA bias with VAV and cooling share >= 0.5); heuristic, see sets/TRACE.jsonl active_why.
- Flags scoped to the family's sensor group (oracle routing), as v2. Go cheap rules stay campus in both arms.

Raw (gitignored): ext/work/runs/v3A, ext/work/runs/v3B, ext/work/sets/TRACE.jsonl.
