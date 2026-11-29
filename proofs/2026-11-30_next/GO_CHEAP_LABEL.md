# Proposed Go change: multi-domain cheap label (NOT applied)

Port of `s1_cheap.py` (variant `causal`; variant `fix` = same without the driver key). `reason.go isolatedReport` keeps
severity, domains, evidence and text; only the label changes. Numbers: `RESULTS.md` step 1.

```diff
--- a/Code/smart-city-edge-agent/app/backend/reason.go
+++ b/Code/smart-city-edge-agent/app/backend/reason.go
@@ func isolatedReport(sensors []SensorRef, calls []AgentCall) *ReportCall {
-	lab := causeToLabel[f.LikelyCause]
-	if lab == "" {
-		lab = "normal_operation"
-	}
+	lab := multiDomainLabel(sensors, calls)
@@
+// multiDomainLabel: the label the flagged sensors' findings support together (valid agent finding, else rule finding).
+// Candidates = non-normal findings whose cause maps to a real label. Order: driver role first (how many other-role
+// entries of the orchestrator causal map name the role as an explanation), then severity, then votes for the label,
+// then confidence, then sensor order. No candidate: every flagged sensor normal -> normal_operation, else unknown.
+func multiDomainLabel(sensors []SensorRef, calls []AgentCall) string {
+	type cand struct {
+		lab               string
+		drv, sev, i       int
+		conf              float64
+	}
+	var cs []cand
+	votes := map[string]int{}
+	allNorm := true
+	for i, s := range sensors {
+		if s.Context {
+			continue
+		}
+		f := s.Rule
+		if i < len(calls) && calls[i].Parsed != nil && calls[i].Valid {
+			f = *calls[i].Parsed
+		}
+		sv := sevRank[normSeverity(f.Status)]
+		if sv > 0 {
+			allNorm = false
+		}
+		lab := causeToLabel[f.LikelyCause]
+		if sv == 0 || lab == "" || lab == "normal_operation" || lab == "unknown" {
+			continue
+		}
+		cs = append(cs, cand{lab, causalDriverScore(s.Role), sv, i, f.Confidence})
+		votes[lab]++
+	}
+	if len(cs) == 0 {
+		if allNorm {
+			return "normal_operation"
+		}
+		return "unknown"
+	}
+	sort.SliceStable(cs, func(a, b int) bool {
+		x, y := cs[a], cs[b]
+		if x.drv != y.drv {
+			return x.drv > y.drv
+		}
+		if x.sev != y.sev {
+			return x.sev > y.sev
+		}
+		if votes[x.lab] != votes[y.lab] {
+			return votes[x.lab] > votes[y.lab]
+		}
+		if x.conf != y.conf {
+			return x.conf > y.conf
+		}
+		return x.i < y.i
+	})
+	return cs[0].lab
+}
+
+// causalDriverScore: count of causal-map entries of OTHER roles that list role as an explanation (computed once from the map).
+func causalDriverScore(role string) int { /* derive from orchestrator.go causal map at init; s1_cheap.py DRIVER */ }
```

Notes: `sevRank` = engine.go rank (normal 0, warning 1, sensor_fault 2, critical 3). Needs a unit test mirroring
`s1_cheap.py` on 3 frozen cases before deploy. Owner decides; no board change made.
