# Label-bias variant (`full_lb`): proposed Go change (NOT applied)

Arm `full_lb` in `rerun.py` (`lb_mark`) is the reasoner prompt of arm `full` with one change: on the `agent:` line of each flagged sensor that
has an LLM domain agent (the line followed by `agent data:`, i.e. Go `cx.AgentData[s.Ref]` exists), the cause is marked as a local guess:

```
  agent: pattern=step_increase status=critical cause=equipment_startup (local guess, one sensor) confidence=0.95
```

Severity, status, confidence, observations and agent data are unchanged. Context sensors (rule / hvac context findings) keep their line as is.
Why: on the 2026-11-26 run 4 of the 5+ misses were the reasoner copying one agent's local cause (hvac_or_thermal / air) instead of the
cross-domain label (weather_driven).

Minimal Go diff (`Code/smart-city-edge-agent/app/backend/reasoner_v4.go`, `renderV4` sensor block, ~line 122):

```diff
 		} else if s.Agent != nil {
 			a := s.Agent
-			out = append(out, fmt.Sprintf("  agent: pattern=%s status=%s cause=%s confidence=%.2f", a.Pattern, a.Status, a.Cause, a.Conf))
-			if d, ok := cx.AgentData[s.Ref]; ok {
+			d, llmAgent := cx.AgentData[s.Ref]
+			cause := a.Cause
+			if llmAgent && reasonerProfile("agent_cause_guess", "SCE_AGENT_CAUSE_GUESS") == "1" {
+				cause += " (local guess, one sensor)" // label-bias A/B (proofs/2026-11-29_rerun): one sensor's cause is not the incident label
+			}
+			out = append(out, fmt.Sprintf("  agent: pattern=%s status=%s cause=%s confidence=%.2f", a.Pattern, a.Status, cause, a.Conf))
+			if llmAgent {
 				out = append(out, "  agent data: "+d)
 			}
```

Behind a profile flag (default off) so the deployed prompt stays byte-identical until the A/B result says otherwise. The v3 renderer
(`reasoner_v3.go:206`) is the older prompt path and is not used by the v5 reasoner (incident_v4 prompt); leave it.
Board check after applying: the reasoner token count grows by ~7 tokens per flagged agent sensor; prefill cost negligible.
