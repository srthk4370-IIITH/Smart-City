# LBNL RTU v2 (V2_ADDENDUM): family-scoped weather-normalised flags, campus cards (A) vs + LBNL RTU cards (B)

Generated 2026-11-30 00:15, tags `v2A` / `v2B`. Values % [95 % CI], cluster bootstrap by fault scenario. visible = >= 1 family sensor really out of its weather-normalised band.

| metric | v1 all | A all | A visible | B all | B visible |
|---|---|---|---|---|---|
| severity acc, cheap | 0.7 [0.0, 2.1] | 0.7 [0.0, 2.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| severity acc, full | 24.3 [17.4, 32.0] | 26.4 [18.1, 35.4] | 29.3 [14.6, 44.2] | 24.3 [16.7, 32.6] | 41.5 [25.6, 57.5] |
| severity acc, m2 | 18.8 [11.8, 25.7] | 19.4 [11.8, 27.1] | 9.8 [2.3, 19.5] | 23.6 [16.0, 31.9] | 29.3 [12.2, 47.6] |
| label acc, cheap | 3.5 [0.7, 6.9] | 0.7 [0.0, 2.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label acc, full | 2.8 [0.7, 5.6] | 1.4 [0.0, 3.5] | 0.0 [0.0, 0.0] | 3.5 [0.7, 6.9] | 0.0 [0.0, 0.0] |
| label acc, m2 | 6.2 [2.1, 11.1] | 6.2 [2.1, 11.1] | 0.0 [0.0, 0.0] | 4.2 [1.4, 7.6] | 0.0 [0.0, 0.0] |
| label+severity, cheap | 0.0 [0.0, 0.0] | 0.7 [0.0, 2.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| label+severity, full | 1.4 [0.0, 3.5] | 1.4 [0.0, 3.5] | 0.0 [0.0, 0.0] | 1.4 [0.0, 3.5] | 0.0 [0.0, 0.0] |
| label+severity, m2 | 0.7 [0.0, 2.1] | 1.4 [0.0, 3.5] | 0.0 [0.0, 0.0] | 0.7 [0.0, 2.1] | 0.0 [0.0, 0.0] |
| fault not called normal, cheap | 5.6 [2.1, 9.7] | 1.4 [0.0, 3.5] | 2.4 [0.0, 7.7] | 4.2 [0.7, 8.3] | 0.0 [0.0, 0.0] |
| fault not called normal, full | 45.1 [36.1, 53.5] | 47.2 [38.2, 56.2] | 36.6 [22.0, 50.0] | 38.9 [29.9, 47.9] | 41.5 [25.6, 57.5] |
| fault not called normal, m2 | 34.7 [27.1, 42.4] | 47.9 [38.2, 56.9] | 12.2 [4.3, 23.1] | 48.6 [39.6, 57.0] | 29.3 [12.2, 47.6] |
| missed critical, full | 19/20 | 20/20 | 0/0 | 19/20 | 0/0 |
| McNemar full vs cheap, both (p) | 0.5 | 1.0 | 1.0 | 0.5 | 1.0 |
| false alarm fault-free, full | 34.2 [21.1, 50.0] | 42.1 [26.3, 57.9] | - | 28.9 [15.8, 44.7] | - |
| n fault cases | 144 | 144 | 41 | 144 | 41 |

## Per sensor group (both-correct %, full / cheap)

| group | n | A full | A cheap | B full | B cheap |
|---|---|---|---|---|---|
| air_side | 64 | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| refrig | 48 | 2.1 [0.0, 6.2] | 0.0 [0.0, 0.0] | 4.2 [0.0, 10.4] | 0.0 [0.0, 0.0] |
| supply_air | 32 | 3.1 [0.0, 9.4] | 3.1 [0.0, 9.4] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |

## Caveats

- Flags are scoped to the fault family's sensor group (oracle routing: the detector is told which sensors the family can move); negatives get a seeded random group. This tests reasoning given the right sensors, not detection.
- Go cheap-arm rules stay campus in both arms; arm B changes agent CARD lines, python rule status and reasoner LIMITS lines only.
- Same windows / ids as v1 (same seeds); label map unchanged (md5 in FROZEN.txt). Zero-shot models (no LBNL training).

Raw: ext/work/runs/v2A, ext/work/runs/v2B (records.jsonl, reasoner_*_out.jsonl, lbnl_scores.json); sets/thresholds/cards in ext/work/ (gitignored).
