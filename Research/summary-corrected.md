# Research summary: should an edge city-monitoring system escalate to a reasoner?

**Draft 2026-11-29.** A corrected rewrite of `summary.md`. Every number is from `findings/RESULTS.md`, `findings/BOARD_RQ1.md` and `results/`; nothing new was run. Changes from the previous summary are listed in the last section.

Status: every planned experiment for this round has been run except the ceiling model (`CEILING_AND_API.md`). Fixes found by the study are listed in "Problems found", with their deployment state marked honestly.

## The system, and what is actually deployed

- **Cheap path:** one fine-tuned domain agent per flagged sensor (`agt3_s0450`, Q4_0, Snapdragon NPU). A deterministic Go template turns the agent findings into a report. This is not "no LLM" — it is one specialist agent per sensor plus a template.
- **Full path (escalation):** the same agents, plus a cross-domain reasoner (`rsn_v3_4b_v5`, Qwen3.5-4B fine-tune, Q4_0) swapped onto the NPU (~3 s) to write root cause, label, severity and causal chain.
- **What the board runs today: the full path, always.** `reason.go:1004` sends single-domain incidents to the reasoner as well (owner decision, 2026-10-27); all 7 single-domain board incidents produced a reasoner report. The deployed policy is therefore the **"always escalate"** baseline. "Domains ≥ 2" is the pre-v3 policy and a *candidate* trigger in this study, not a description of the product.

**This paper is therefore prescriptive, not descriptive: we ask whether the system should keep escalating on everything.**

- **RQ1:** what escalation costs. **RQ2:** what it buys at 2–5+ domains. **RQ3:** which trigger, if any, should decide.

## Data

| Set | Size | What |
|---|---|---|
| A | 200 | Real campus windows after the training cutoff, unscored (routing behaviour) |
| B | 153 | Injected multi-domain events in real held-out windows (N = 2, 3–4, 5+) |
| C | 50 + 1 | N = 1/2/4/8/12 flagged sensors × 10 windows, board-measured, plus 1 overflow probe |
| D | 65 | 50 real normal windows + 15 real sensor faults (negative controls) |
| F | 50 | Single-domain cases, full path forced (30 injected with gold) |

Leakage: 0 case or prompt overlaps with training, all windows after the cutoff (`findings/LEAKAGE.md`). All accuracy numbers are on **injected** cases; real windows (A, F-natural) are unscored, so they carry routing and cost claims only.

---

## RQ2: escalation buys severity and cross-domain labels, not safety

### The honest label comparison

The cheap arm's Go template reports only the **lead** sensor's cause through `causeToLabel`, and emits `normal_operation` for causes it cannot map. Its strict label score is therefore a **template limitation, not a reasoning result**. Both numbers:

| measure | cheap (strict) | cheap (mapping-corrected) | full | Mode 2-fair |
|---|---|---|---|---|
| label accuracy % | 27.5 [20.3, 34.6] | **69.3 [61.4, 76.5]** | **78.4 [71.9, 85.0]** | 88.2 [82.4, 93.5] |
| severity accuracy % | 82.4 [76.5, 88.2] | — | **92.8 [88.2, 96.7]** | 79.7 [73.2, 85.6] |
| both correct % | 25.5 [19.0, 32.7] | — | 75.2 [68.6, 81.7] | 71.2 [64.1, 78.4] |
| missed critical | **4/88** | — | **6/88** | 22/88 |

**Mapping-corrected label accuracy is the number to quote: 69.3 % → 78.4 %, a gain of about 9 points, not 50.** The strict both-correct figures (25.5 → 75.2) inherit the same artefact and are an upper bound on the architectural gain, not a measurement of it. Re-running the cheap arm with a corrected cause→label map is the first open item.

Severity is where escalation is unambiguous: **82.4 % → 92.8 %**, and severity macro-F1 0.766 → 0.789 with sensor_fault F1 0.560 → 0.719.

Paired, both-correct, full vs cheap: b = 82, c = 6, p < 0.001. The effect is large enough to survive the corrections below.

### Escalation did not improve critical recall

Missed criticals went **4/88 (cheap) → 6/88 (full)**. The counts are small and the difference is not significant, but the designated safety floor did **not** improve, and this study provides no evidence that escalation makes the system safer on criticals. It should not be claimed.

### The agents do not improve diagnosis — they fix severity and critical recall

Full (agents + reasoner) against Mode 2-fair (the same reasoner reading raw evidence, no agent findings):

- both-correct: **b = 31, c = 25, p = 0.50 — a tie.**
- Mode 2-fair has **higher** label accuracy: 88.2 % vs 78.4 %.
- At **N = 5+, Mode 2-fair beats full**: 90.0 % vs 76.7 % both-correct (n = 30, underpowered, p = 0.29).
- Agents win decisively on severity (92.8 vs 79.7) and on criticals (**6/88 missed vs 22/88**).

**Claim, and only this claim: the agent stage buys severity calibration and critical recall. It does not improve root-cause labelling, and at 5+ domains the reasoner alone may be better.**

### Mode 2 as built

The October-era single call (agent model + old `singlePrompt`) scores 20.9 % both-correct on Set B with 79.7 % valid JSON — far below both Mode 2-fair and the full path. The old deck's "single AI" baseline was handicapped by a prompt format no deployed model was trained on; Mode 2-fair is the fair single-call baseline and should be used in its place.

---

## RQ1: the reasoner is cheap; the agents are the expensive part

| where | cost of escalation |
|---|---|
| Host proxy | 1.6–3.7× the cheap path (falls as N rises) |
| Board, live incidents | ~5–6× (18–37 s per incident) |
| Swap-in | ~2.8–3.3 s, flat |

**Set C (board, N = 1 → 12 flagged sensors):** agent time grows roughly linearly, **10.2 s → 123.1 s**; the reasoner grows only **30.1 s → 52.8 s**; prefill/TTFT 1.7 → 14.6 s.

**The agents run in both arms.** So the *marginal* cost of escalation is the swap plus a reasoner stage that is nearly flat in N, while the term that actually explodes with incident width is the agent fan-out, which the cheap path pays too. Escalation is cheaper than the end-to-end ratios suggest, and incident width — not escalation — is the real cost driver.

Prompts over the 8192-token reasoner context end in `stop = "ctx"`, an empty report and the Go template fallback; measured, no crash, no silent truncation.

*Board caveat:* every Set C case started at ≤ 55 °C and heated to 79–85 °C, so decode ran at 186–222 ms/step against 83–152 ms live. These are upper bounds.

---

## RQ3: a trigger saves cost; it does not improve accuracy

Universe: B + D + F-injected = 248 gold-labelled cases. The oracle escalates exactly when the full path is right and the cheap path is wrong (36.7 % of cases) and is not implementable.

| policy | escalation % | both-correct % [95% CI] | host s/case | recall vs oracle |
|---|---|---|---|---|
| never (cheap) | 0.0 | 44.8 [38.7, 51.2] | 9.14 | 0.0 |
| agent uncertain | 20.2 | 44.0 [38.3, 50.4] | 11.40 | 0.099 |
| rules-vs-agent disagree | 39.5 | 63.3 [57.7, 69.0] | 14.03 | 0.549 |
| any critical | 48.4 | 62.5 [56.5, 68.5] | 14.88 | 0.527 |
| **domains ≥ 2** | 73.8 | 70.2 [64.5, 75.8] | 18.19 | 0.923 |
| **domains ≥ 2 OR disagree** | 79.8 | **71.4 [65.7, 77.0]** | 18.80 | **0.956** |
| always (full) — *deployed* | 100.0 | 69.8 [63.7, 75.8] | 20.59 | 1.0 |
| oracle | 36.7 | **81.5 [76.6, 86.3]** | 13.65 | 1.0 |

Three readings:

1. **No trigger beats always-escalating on accuracy.** `domains ≥ 2` (70.2) and `always` (69.8) have fully overlapping confidence intervals. What a trigger buys is **cost**: 18.19 vs 20.59 host s/case (≈ 12 % less compute) at 73.8 % vs 100 % escalation. The recommendation is therefore a cost recommendation.
2. **`domains ≥ 2 OR rules-vs-agent disagree` is the best real trigger**: 71.4 % both-correct at 0.956 recall of the cases escalation actually fixes.
3. **Routing headroom is real but unreachable with these signals.** The oracle reaches 81.5 % — about 10 points above the best trigger — while escalating on only 36.7 % of cases. Every trigger tested has precision 0.37–0.51 against it, so most escalations are unnecessary. Better routing is the clearest open direction this study identifies.

**`domains ≥ 2` and `site-tree links` are collinear on this data** — identical escalation rate, accuracy, precision and recall. They are one trigger here, not two.

**Set F (single-domain, full path forced):** the `domains ≥ 2` rule misses escalation on 1 of 30 injected cases (3.3 %) and harmful escalations are 0 of 30. A domain-count trigger is conservative in the right direction on single-domain incidents.

**Set A (natural, 200 real windows, unscored):** the pre-v3 routing rule would escalate 15.5 %; flagged domains ≥ 2 in 14.0 %. Dominated by feeder power-factor dips and PM/CO₂ sensor quirks, so these rates describe this campus in this period, not a general workload.

---

## The real cost of escalation is false alarms

Set D, negative controls:

| arm | false alarm on 50 normal windows | fault detected as sensor_fault (n=15) |
|---|---|---|
| cheap | **10.0 % [2.0, 20.0]** | 33.3 % |
| full | **42.0 % [28.0, 56.0]** (board: 50.0 %) | 46.7 % |
| Mode 2-fair | 54.0 % [40.0, 68.0] | 33.3 % |

On Set D overall the cheap path beats the full path on both-correct (66.2 % vs 43.1 %).

**Escalation helps on events and hurts on non-events.** That trade — not latency — is the substantive cost of always escalating, and it is what motivates the skip rule below.

---

## Board = host

Sets B and D re-run on the board with the deployed models:

- Set B both-correct: **73.9 % (board) vs 75.2 % (host)**, McNemar **p = 0.88**; identical raw at 73.2 % each.
- Individual answers differ in **41 %** of cases — Q4_0 on the NPU and on the GPU are not bit-identical, so greedy decoding drifts. The errors **move between cases; their number does not.**
- False alarms reproduce on the board (50 %) and the skip rule removes them there too (10 %).
- Board reasoner wall time is ~2.8× host (34 s vs 12 s median on B), including swap and thermal pacing.

The host-run results therefore carry to the device, which is what makes the host-side experiment budget defensible.

---

## Problems found

1. **Forced-schema decoding loops on the board.** 30 of 50 Set C forced reports were invalid, most running to the token limit repeating a sentence so the JSON never closed; the app would show the template fallback. Adaptive thinking (`reasoner_think=adaptive`) gives **48/50 valid at about the same cost** (+5 s at N=1, −4 to +6 s at N=2–12), one call per case, no tool calls. **Deployed 2026-11-26.**
2. **False alarms on normal windows.** In 15 of the 21 Set D false alarms every agent and rule said normal and the reasoner raised severity anyway. Fix: skip the reasoner when every flagged agent and rule says normal. Host 42 % → 12 %, board 50 % → 10 %, Set B unchanged. **Status: computed offline from the full run (`skip_rule.py`), not yet re-run live. `RESULTS.md` records it as awaiting owner review; it must be validated live before being reported as deployed.** The skip hides one injected critical (F-024) that both the rule and the agent missed — a real safety trade, mitigated only by the argument that live incidents start from a rule flag (0 of 200 natural windows would skip).
3. **Small JSON slips** (a trailing comma) made 1 of 50 adaptive reports invalid. Lenient repair before parse. Deployed in `reasoner_v3.go`.

---

## Negative results worth publishing

- **Early AI before the gate does not work.** 440 event groups, 1,102 AI runs on the board models: no shape clears at any k = 3–7. Verdicts flip against the full-gate verdict 22–76 % of the time (limit 15 %); flatline, noisy and fault lose 23–33 pp severity accuracy. Early AI stays off. This is the best-powered result in the study.
- **Retrieval does not help.** A populated past-incident store reached 152 of 153 prompts, but both-correct moved 75.2 → 74.5 % (p = 1.0) for +170 prefill tokens, and the reasoner never called the incident tools (0/153). Caveat: outcomes are simulated from the gold of earlier cases, not real operator closures.
- **Tools, context agents and guards** changed both-correct within noise (±9–15 pp CIs). But dropping context agents cut severity accuracy 90 → 80 %, so all sensors are still sent.
- **The local 4B text judge is not valid.** A wrong-case decoy scored 1.30 against the cheap template's 1.40 and 64.7 % top marks. Only the coarse ordering (LLM > template/decoy, p < 1e-6) is usable, and full vs Mode 2-fair is a tie (p = 0.64), consistent with the label result. Root-cause text quality needs a human or a stronger judge.

## Classical baselines

Mode 1 (rules) scores **F1 1.000 on detection by construction** — the injected gold was generated with the same rule logic. **This is a circular upper bound, not evidence that rules beat the LLM, and the label must travel with the number wherever it is quoted.** The informative comparison is on *labelling*: Mode 1 reaches 17.0 % label accuracy on Set B against 78.4 % for the full path.

Isolation Forest (F1 0.903) and STL + threshold (0.882) detect injected events at 0.95–0.99 recall but cannot distinguish a real sensor fault from an event (recall 0.13–0.33) and false-alarm on 36–44 % of normal windows. Detection is cheap and rule-solvable; what the LLM arms add is cause and label.

## Grounding and text

- Evidence-id validity: full 99.91 %, Mode 2-fair 99.65 %, cheap 100 %. Flagged-sensor coverage: full 88.5 %, cheap 99.4 %. Ungrounded-number rate: full 1.90 % (upper bound — derived values count as ungrounded).
- v5 (deployed) is the best reasoner on every text metric: BLEU 43.1, ROUGE-L 52.1, chrF 52.9, BERTScore F1 92.3 (rescaled 54.5). **Secondary metrics only:** part of the gold text is self-distilled, and the paper's frozen sets have no gold text at all.

## Limitations

- **Injected gold.** Events are injected into real windows and the gold encodes one root-cause story per family; reasonable alternative labels count as wrong.
- **Effective sample size is well below 153.** Weather exists for ~3.8 days of post-cutoff data, outdoor PM for 6.7, occupancy and water level essentially never, so N = 5+ cases reuse the same windows with different injections. **The current CIs bootstrap over cases and therefore assume an independence the data does not have; they should be cluster-bootstrapped by source window and will widen.**
- **RQ3's trigger inputs are approximate.** Rule status and patterns come from the training-time Python rule mirror, not `rules.go` with per-node card thresholds. Since RQ3 is the headline question, this is its primary limitation until the inputs are re-derived.
- **CO₂ re-base.** The campus CO₂ sensor reads implausibly low (median 364 ppm; 44 % of windows rule-flagged as sensor_fault), so injections level-shift pre-event CO₂ to 430–520 ppm.
- **Board timings are upper bounds** (cold start, no heatsink).
- **Sensor faults remain hard:** 40 % caught on the host, 27 % on the board.
- **No ceiling model** (`CEILING_AND_API.md`).

## Open items, in order

1. Re-run the cheap arm with a corrected `causeToLabel` map, so the headline comparison is not a template artefact. Host only.
2. Re-derive RQ3 trigger inputs from `rules.go` and re-run the offline policy evaluation. No model calls — pure post-processing over the recorded table.
3. Cluster-bootstrap every CI by source window.
4. Validate the skip rule live on Set D and reconcile its deployment status.

---

## What changed from the previous summary

| # | Previous | Now |
|---|---|---|
| 1 | Headline "25.5 % → 75.2 %" | Mapping-corrected label **69.3 % → 78.4 %** is the headline; the strict figures are flagged as a template artefact |
| 2 | "~86 % of incidents take the cheap path" | The deployed app **always escalates**; the paper is prescriptive |
| 3 | Missed criticals printed without comment | Stated explicitly: **4/88 → 6/88**, escalation did not improve critical recall |
| 4 | "Agents matter for safety" | Narrowed: tie on both-correct (p = 0.50), Mode 2-fair higher on label, agents win severity and criticals only |
| 5 | Triggers listed flat | `domains ≥ 2` ≡ `site-tree links`; no trigger beats `always` on accuracy; **`domains ≥ 2 OR disagree`** recommended |
| 6 | Latency framed as the cost | **False alarms (10 % → 42 %) framed as the cost**; agents, not the reasoner, drive cost in N |
| 7 | Skip rule "deployed" | Marked offline-simulated, live validation pending, F-024 trade surfaced |
| 8 | Rules baseline unqualified | Circularity label attached to the F1 1.000 |
| 9 | CIs as computed | Flagged as needing a cluster bootstrap |
