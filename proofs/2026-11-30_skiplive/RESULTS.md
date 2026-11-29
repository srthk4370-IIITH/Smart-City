# Skip-rule live test (board, via /api/ingest)

Summary: {"stories": 21, "incidents": 7, "normal_stories": 10, "normal_with_incident": 1, "normal_skipped": 0, "abnormal_stories": 10, "abnormal_with_incident": 3, "abnormal_skipped_WRONG": 0, "f024_incidents": ["INC-0021"], "f024_skipped": [false], "f024_severity": ["warning"], "reasoner_s_median": 32.2, "reasoner_s_saved_total_est": 0, "unmapped": ["INC-0015", "INC-0019"]}

| story | kind | incident | skipped | severity | latency s | reasoner s | saved est s |
|---|---|---|---|---|---|---|---|
| None | None | INC-0015 | n | warning | 36.1 | 33.8 | 0 |
| A1 | abnormal | INC-0016 | n | critical | 32.8 | 29.5 | 0 |
| N7 | normal | INC-0017 | n | sensor_fault | 0 | 34.4 | 0 |
| A5 | abnormal | INC-0018 | n | critical | 0 | 25.7 | 0 |
| None | None | INC-0019 | n | warning | 42.8 | 37.2 | 0 |
| A10 | abnormal | INC-0020 | n | warning | 0 | 30.6 | 0 |
| F1 | f024 | INC-0021 | n | warning | 0 | None | 0 |

Stories with no incident: N1, N2, A2, A3, N3, N4, A4, N5, A6, A7, N8, A8, N9, A9, N10, N6
Saved = median reasoner time of non-skipped incidents (estimate). F1 skipped = hidden abnormal.
