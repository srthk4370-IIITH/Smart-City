# v3 scoring rules (fixed 2026-11-30 before any v3 model output)
- Strict: frozen v1 label_map.json (label, alt_labels count as correct; severity incl. intensity critical tiers).
- Fair: fair_map.json (campus-supported labels only, no intensity critical tiers).
- Report each on: all 144 fault + 38 fault-free; fault-active subset (TRACE active=True); fault-active AND signature slot "yes" (SA bias with VAV).
- Field scored: Go post-processed report (as campus). Arms A and B, paths cheap / full / m2. McNemar full vs cheap (both-correct), cluster bootstrap by scenario.
- False alarm = fault-free case with severity != normal.
