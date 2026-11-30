# LBNL v3 addendum (2026-11-30, written before any v3 model output)

Why: v2 audit (2026-11-30) found the 0/41 "visible" score was test construction: visibility measured on bands the models never see, fault-signature columns dropped, 12-h coverage bug, SA/power bands mixed compressor-off samples, gold `ventilation_issue` has zero campus support.

v3 changes (adapt_v3.py, v3wrap.py), same windows/ids/seeds as v1/v2:
1. Coverage measured on the 48 readings the models are shown (v2: 144).
2. Supply-air, power, VAV and refrigerant bands fitted on compressor-on samples only; flag tests skip compressor-off readings for those keys.
3. SA_temp_bias: VAV discharge temp of the case zone fed as a 2nd hvac room_temp sensor (AC-KH05/room_temp); flag when SA - VAV difference leaves its fault-free band (8 of last 12) -> both flagged.
4. Physical fault-active check from raw columns (damper %, refrigerant pressures, compressor kW), recorded in sets/TRACE.jsonl, never shown to models.
5. Signature slot recorded per family: supply_air yes; air_side partial (damper / mixed-air temp have no campus slot); refrig partial (pressures have no campus slot).
6. No scoring in the run. Everything logged (TRACE.jsonl, records.jsonl, agent/reasoner in+out, Go post-process). Scoring done afterwards, strict (frozen v1 label map) and fair (campus-supported labels), all cases and fault-active subset; the fair map is decided before reading model outputs.
Arms: A campus cards, B + LBNL RTU cards (as v2). Zero-shot models, no LBNL training.
