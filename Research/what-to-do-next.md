# What to do next (2026-11-29)

Read against the plan we agreed on 2026-11-20 and the results in `findings/RESULTS.md`, `summary.md`, `findings/BOARD_RQ1.md`.

**The plan was executed.** Frozen hashed sets, leakage check (0 overlaps), time split, offline trigger evaluation from a single recorded pass, oracle trigger, always/never baselines, Set F forcing the full path on single-domain cases, negative controls, no cloud arm, text metrics demoted. Nothing from the agreed design was skipped except the ceiling model, which is justified in `CEILING_AND_API.md`.

What follows is not about the experiment design. It is about **six claims in `summary.md` that the data in `findings/RESULTS.md` does not support as written.** Each would be found by a reviewer in the first pass.

---

## BLOCKING — fix before anything is written up

### 1. The headline gain is inflated by a template bug, not a reasoning gap

`summary.md` leads with cheap 25.5 % → full 75.2 % both-correct.

But `RESULTS.md` Caveats says the cheap template reports only the **lead** sensor's cause mapped through `causeToLabel`, and emits `normal_operation` for causes it cannot map. Correct for that and cheap label accuracy goes **27.5 % → 69.3 %**, against full at 78.4 %.

So the honest label gap is roughly **69 → 78**, not **27 → 78**. Most of the advertised 50-point gain is a Go template that was never written to express multi-domain causes.

**Fix, in order of preference:**
- (a) Rewrite the cheap arm's `causeToLabel` to emit the multi-domain label it actually has available, and re-run the cheap arm. Host-only, cheap, and it makes the comparison honest.
- (b) If (a) will not fit, lead with the mapping-corrected 69.3 % in the abstract and relegate the strict 27.5 % to a footnote explaining it is a template limitation.

Do **not** publish 25.5 % → 75.2 % as the headline. `cheap_x` (the cross-domain template, 28.8 %) does not rescue it either — that number has the same structural problem.

### 2. The framing contradicts the deployed system

`summary.md` and `RESEARCH_PAPER.md` both open with "~86 % of incidents take the cheap path."

`findings/BOARD_RQ1.md` says: **"the deployed app always escalates"** — `reason.go:1004` sends single-domain incidents to reasoner v3 as well (owner decision, 2026-10-27), and all 7 single-domain board incidents produced a reasoner report. "Domains ≥ 2" is the **pre-v3** policy.

So the paper currently describes a routing policy the product does not use. The RQ is still a good one, but it is **prescriptive, not descriptive**.

**Fix:** reword throughout — "the deployed system always escalates; we ask whether it should." That reframing costs nothing and it makes RQ3 more interesting, because the paper is then proposing a change rather than explaining a thing that already exists. Fix `summary.md` first; it is the document that will be read.

### 3. The safety floor regressed and is not reported

We agreed missed-critical rate is the safety floor. The data:

| arm | missed critical |
|---|---|
| cheap | **4/88** |
| full | **6/88** |

**Escalation made the designated safety metric worse.** `summary.md` prints both numbers in the RQ2 table without comment and then says escalation "clearly pays."

The counts are small and almost certainly not significant, but that is the point: say so. **Fix:** report it explicitly with a paired test and a CI, and state that escalation does not improve critical recall. Burying this is the single fastest way to lose a reviewer's trust, because the number is already in your own table.

### 4. The agents do not improve diagnosis — only severity and safety

`summary.md` says "agents matter for safety." True, but it sits under a table that invites a stronger reading. The data:

- full vs Mode 2-fair, both-correct: **b=31, c=25, p=0.50** — a tie.
- Mode 2-fair has **higher** label accuracy: 88.2 % vs 78.4 %.
- At N = 5+, Mode 2-fair **beats** full: 90.0 % vs 76.7 % both-correct (n=30, underpowered).
- Agents win on severity (92.8 vs 79.7) and critical recall (6/88 missed vs 22/88).

**Fix:** state the narrow claim and only that claim — *agents buy severity calibration and critical recall; they do not improve root-cause labelling, and at 5+ domains the reasoner alone may be better.* That is a real, defensible, interesting finding. Claiming the agents improve diagnosis is not supported and the 5+ row contradicts it.

---

## SHOULD FIX — cheap, and each closes an obvious attack

### 5. RQ3's trigger inputs are approximations

Caveats: *"Rule status / patterns come from the training-time rules (generate_dataset.py + features.py), not rules.go with per-node card thresholds; disagreement, critical and domain-count trigger inputs are approximate."*

RQ3 is the headline research question, and its independent variable is approximated. **Fix:** re-derive the trigger inputs from `rules.go` output on the same frozen cases and re-run the offline policy evaluation. No board time, no model calls — the policy evaluation is pure post-processing over the recorded table, which is exactly why we designed it that way. If it cannot be done, this becomes the paper's primary stated limitation, not a caveat line.

### 6. Two reported triggers are the same trigger

`domains>=2` and `site-tree links` have **identical** rows: 73.8 % escalation, 70.2 % both-correct, precision 0.459, recall 0.923. They are collinear in this data. Presenting them as two independent candidates overstates the search.

**Fix:** say they coincide on this set and explain why. Then recommend **`domains>=2 OR rules-vs-agent disagree`**: 71.4 % both-correct, recall 0.956 vs oracle, 79.8 % escalation — the best real trigger you tested.

Also state plainly that `domains>=2` (70.2 %) and `always` (69.8 %) have fully overlapping CIs. **The trigger saves cost, it does not improve accuracy.** Cost saving is 18.19 vs 20.59 host s/case ≈ 12 %, and escalation rate 73.8 % vs 100 %. Quote both; `summary.md`'s "about 12 % less cost" reads as if it were the escalation rate.

### 7. Escalation's real cost is false alarms, and that is a better story than latency

Set D: cheap 10 % false-alarm on normal windows, full **42 %** (board 50 %). On Set D overall, cheap beats full on both-correct (66.2 % vs 43.1 %).

So: **escalation helps on events and hurts on non-events.** That is a crisp cost-benefit statement, it is well measured, and it motivates the skip rule directly. It is a stronger framing than the latency cost, which the data shows is modest.

Related, and currently underplayed: Set C shows **agents dominate cost** (10 s at N=1 → 123 s at N=12) while the reasoner grows only 30 → 53 s. The agents run in *both* arms. So the marginal cost of escalation is small and roughly flat in N — a genuinely good result for escalation that `summary.md` leaves buried in a bullet.

### 8. The skip rule is deployed but was only simulated

`skip_rule.py` computes the fix offline from the full run (`results/skip_rule.json`), with no re-runs, and `RESULTS.md` notes it is "not deployed: the owner reviews all fixes" — while `summary.md` says it was deployed on 2026-11-26. **Fix:** reconcile those two statements, and run the skip rule live on Set D before claiming the 12 % / 10 % number as a deployed result.

Also keep **F-024** visible: the skip hides one real injected critical that both the rule and the agent missed. One case in 30 is a real safety trade, and the mitigation ("live incidents only start from a rule flag") is an argument, not a measurement.

---

## STATISTICS

### 9. Cluster the bootstrap by source window

Caveats: weather exists for ~3.8 days, outdoor PM for 6.7, occupancy and water level essentially never; **"N = 5+ cases reuse the same windows with different injections"** and "effective independent baselines are far fewer than 153."

Your CIs bootstrap over cases, which assumes 153 independent units. They are not independent. **Fix:** cluster-bootstrap by source window. The CIs will widen. Better that they widen in your draft than in review — and the main RQ2 effect (b=82, c=6) is large enough to survive it.

### 10. Keep the rules baseline labelled circular

Mode 1 scores F1 1.000 on detection because the injected gold was generated with the same rule logic. `RESULTS.md` says this clearly. **Make sure that label travels with the table into every later document** — a 1.000 next to the LLM arms, without the circularity note attached, reads as "rules beat the LLM."

---

## What is already right — keep it

- Leakage check: 0 case and prompt overlaps, all windows post-cutoff.
- Board = host validation: Set B both-correct 73.9 % vs 75.2 %, McNemar p = 0.88, with the honest note that 41 % of individual answers differ while the error *count* does not. This is the result that lets the host numbers carry the paper.
- Early AI: a clean, well-powered negative result (440 groups, 1,102 runs, no shape clears at any k). Publish it as a negative result — it is one of the most credible things in the set.
- Judge validity check: the decoy scoring 1.30 against the cheap template's 1.40 is exactly why the judge was demoted. Keeping that check in the paper is a credibility asset, not an embarrassment.
- Overflow measured, not inferred: 8192, prefill then `stop = "ctx"`, template fallback, no crash.
- Retrieval: a clean null (75.2 → 74.5, p = 1.0, 152/153 prompts reached, 0 tool calls) with a populated store.
- No ceiling model, with reasons recorded.

---

## Suggested order

1. Fix the cheap-arm label mapping and re-run that arm (#1) — host only, and it changes the headline number.
2. Reword the framing to "should it escalate" (#2) and fix `summary.md`.
3. Add the missed-critical regression and the agents-tie statement (#3, #4) — writing only.
4. Re-derive trigger inputs from `rules.go` and re-run the offline policy evaluation (#5) — no board time.
5. Cluster-bootstrap the CIs (#9).
6. Reconcile and live-test the skip rule (#8).

Items 2, 3, 4, 6, 7 and 10 are writing changes and cost nothing but care. Items 1, 5, 8 and 9 are host-side re-runs. **None of this needs the board.**

---

# ADDENDUM (2026-11-29): external validation was never done

Checked: `findings/`, `summary.md`, `RESEARCH_PAPER.md`, `CEILING_AND_API.md` contain **zero** references to LBNL, SDH, LEMMA-RCA, ASHRAE or any other public dataset. Every number in the study comes from one campus, one sensor network (18 series), one injection generator and one set of rules.

This reopens something `output/research-workflow.md` (19 Nov) recommended and the project then dropped: *"Use the Berkeley Lab FDD collection as a labelled external benchmark."*

## Why this matters more than the other open items

The paper's exposure in one sentence:

> Models fine-tuned on this campus, tested on this campus, against faults the authors injected with their own generators, scored against gold the authors defined.

Every accuracy number is conditional on all four. The leakage check (0 overlaps) rules out *memorisation*, which is a different and weaker thing than *generalisation*. A reviewer will ask whether the escalation finding is a property of decomposition or a property of this campus, and nothing currently in the study can answer that.

**Scope it correctly.** The goal is not to show the models are accurate elsewhere — they are fine-tuned on this campus's schema, label set, phrasing and site tree, so they will not be. The goal is to show the **conclusion transfers**: that escalation still buys severity over a cheap path, that the trigger still behaves, that the cost shape still holds. Frame it as a **transfer test of the finding**, not a benchmark of the models.

## The two datasets, and what each can and cannot carry

| | LBNL FDD (RTU collection) | SDH Smart Building System |
|---|---|---|
| Source | `faultdetection.lbl.gov/data/`, DOI 10.25984/1881324 (contact form; RTU zip ~292 MB, 74 CSVs) | Kaggle `ranakrc/smart-building-system` |
| Content | HVAC/RTU time series, 1-min, fault-free and single-fault cases with severity, mixed simulation / lab / field | 255 series, 51 rooms, 4 floors: CO₂, humidity, temperature, luminosity, PIR; one week, Aug 2013 |
| Labels | **Yes** — scenario-level fault condition and severity, documented in inventory PDFs | **No** |
| Cross-domain | Weak (HVAC + power only) | Moderate (indoor environment + occupancy proxy + light) |
| Maps onto | **Set B** (scored accuracy) | **Set A** (unscored routing / cost) |
| Carries | "escalation still buys severity on faults somebody else labelled" | "the trigger fires sensibly on a building we have never seen" |

Neither alone is sufficient; together they cover the two claims. LBNL removes the injected-gold criticism; SDH removes the one-building criticism. Use **both, zero-shot, with no fine-tuning on either.**

LEMMA-RCA is not suitable here — its domains are IT microservices and water-treatment testbeds, not buildings.

## Steps

### Step 0 — the cheap precursor, do this first (≈1 day, host)

Before touching external data, re-run the existing frozen sets with a **building split** instead of the time split: hold out KN and VN series entirely, keep KH and GW. Same cases, same code, `analyze.py` unchanged.

This gives a first generalisation signal using data you already have and code that already works. If accuracy collapses across buildings on the *same campus*, that is important to know before spending three days on LBNL — and it is a result either way.

### Step 1 — the adapter (≈1 day, the only real engineering)

Write `code/ext_adapt.py` producing the **existing frozen-case schema** that `pcase.py` already consumes:

```
{id, set, kind, family, end, flagged: [key...], series: {key: [144 values]}, gold: {label, severity, domains}}
```

Everything downstream — `pcase.py`, `run_case.py`, `analyze.py`, the trigger evaluation — then works unmodified. That is the whole point: **do not fork the pipeline.** Inside the adapter:

1. **Resample to the app's grid.** Both sources are finer than the app (LBNL 1-min, SDH 5–10 s) against the app's 5-min cadence and 144-sample / 12-h window. Resample by mean, keep a missingness indicator, and apply the app's own 20-min gap rule from `pdata.py` rather than a new one. Do not forward-fill across long gaps.
2. **Build a sensor registry** mapping each external point to one of the six roles (air quality, water, power, HVAC, occupancy, weather) with unit conversion. LBNL RTU → HVAC and power. SDH → air quality (CO₂, temp, RH), occupancy (PIR), plus luminosity, which has no role and should be dropped rather than forced.
3. **Build a site tree** for each dataset: LBNL RTU unit → served zone; SDH room → floor → building. The `site-tree links` trigger needs it, and `pcore.py` already expects a Place.
4. **Set thresholds from each dataset's own fault-free period, never from the test cases.** `rules.go` per-node card thresholds are campus-specific and will be meaningless on an RTU. Fit them on LBNL's fault-free CSVs and on SDH's quietest days, freeze, hash, and record them before any run.

### Step 2 — pre-register the label map (≈2 hours, do it before seeing any output)

LBNL fault conditions do not match your 13 report labels. Write `ext_labelmap.json` mapping each LBNL fault scenario to one of your labels — e.g. *RTU cooling coil valve leaking* → `hvac_or_thermal_issue`, *outdoor air damper stuck* → `ventilation_issue` — mark the ones with no honest mapping as **unmappable and exclude them**, and commit the file with a hash.

Doing this after seeing results is p-hacking and a reviewer will assume you did unless the commit order proves otherwise.

### Step 3 — LBNL run, scored (≈1 day, host, no board)

- Select fault-free and single-fault windows across the mapped scenarios. Target ~150 fault windows plus ~50 fault-free as negative controls, mirroring Sets B and D.
- Run the same three arms: **cheap**, **full**, **Mode 2-fair**. Zero-shot.
- Score with `analyze.py`: label, severity, both-correct, missed-critical, false-alarm rate on fault-free.
- **Separate format failures from reasoning failures.** Report invalid-JSON / out-of-vocabulary-label rate as its own column. On out-of-domain data a chunk of the loss will be schema compliance, not diagnosis, and conflating them understates the models and misleads the reader.
- Report **absolute numbers and the cheap→full delta**. The delta is the claim; the absolute numbers are context.

### Step 4 — SDH run, unscored routing (≈0.5 day, host)

- Build ~200 windows across rooms and floors, matching Set A's role.
- Record: N-domain distribution, trigger firing rates (all five), escalation rate under `domains ≥ 2`, cheap-vs-full discordance, host cost per case.
- **Claim:** the routing policy behaves predictably on an unseen building — or it does not, which is equally worth reporting.
- No accuracy claim. SDH has no labels; do not invent any.

### Step 5 — analysis and write-up (≈0.5 day)

One table, three columns — IIIT-H / LBNL / SDH — with the campus column first and the others marked zero-shot transfer. The question the table answers:

> **Does the escalation conclusion hold off this campus?**

- **If the cheap→full severity gain reproduces on LBNL:** the finding is about decomposition, the paper is substantially stronger, and this becomes a headline result rather than a limitation.
- **If it does not:** that is a real and publishable boundary — *escalation pays on the campus it was tuned for and does not transfer zero-shot* — and it tells you the next experiment is a small fine-tune on external data.

Either outcome is worth the three days. The current position, with no external data at all, is the only one that cannot be defended.

### Step 6 — optional board parity (≈2 hours)

Re-run the LBNL subset on the board to confirm the host–board agreement (McNemar p = 0.88) holds off-distribution too. Only worth it if Step 3 produces a usable result.

## Cost

| Step | Effort | Board? |
|---|---|---|
| 0 — building split on existing data | 1 day | no |
| 1 — adapter | 1 day | no |
| 2 — label map | 2 h | no |
| 3 — LBNL scored run | 1 day | no |
| 4 — SDH routing run | 0.5 day | no |
| 5 — analysis | 0.5 day | no |
| 6 — board parity (optional) | 2 h | yes |

**About 4 days, almost entirely host-side.** Step 0 alone is a day and gives a usable generalisation signal, so if time is short, do Step 0 and state the absence of external validation as an explicit limitation rather than leaving it unmentioned.

## Honest caveats to state in the paper

- **Zero-shot and out-of-schema.** The models are fine-tuned on this campus's label set, evidence-id format and site vocabulary. External scores are a floor, not a fair measure of reasoning. Report format-validity separately.
- **LBNL is largely simulated and single-fault**, so it tests fault diagnosis, not genuine cross-domain co-occurrence. It cannot validate the multi-domain claim — only the escalation-helps-on-faults claim.
- **SDH has no labels and one week of 2013 data**; its PIR is an occupancy proxy, not a ledger.
- **The label map is a judgement call.** Publish it with its hash and its commit timestamp.
- **Threshold transfer is a confound.** Rules fitted per-dataset are not the deployed `rules.go`, so a gap may reflect thresholds rather than models. Say which.
