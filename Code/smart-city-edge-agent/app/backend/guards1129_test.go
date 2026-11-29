package main

import (
	"strings"
	"testing"
)

// board INC-0019 (2026-11-28 capture): one CO2 reading of 2170 ppm, back to ~300 ppm when the report was written.
func TestRecoveredSpikeNotCritical(t *testing.T) {
	r := &Reasoner{notify: func(string, any) {}}
	xs := append(append(flatXs(30, 420), 2170), flatXs(6, 299)...)
	inc := &Incident{ID: "INC-T", Sensors: []SensorRef{
		{Ref: "S1", Role: "air_quality", Metric: "co2", Node: "SR-AQ-KH03-03", End: 1795890000, Xs: xs,
			Rule: Finding{Status: "sensor_fault", Pattern: "spike"}},
		{Ref: "S2", Role: "hvac", Metric: "ac_units_on", Node: "AC-KH03", Context: true, Xs: flatXs(37, 0)},
	}}
	rep := Report{Severity: "critical", Title: "CO2 2170 ppm over the critical limit, AC stopped: KH building, level 03",
		Explanation: "CO2 is far above the critical limit."}
	r.severityGuard(inc, &rep)
	if rep.Severity != "sensor_fault" || !strings.Contains(rep.SeverityBasis.Guard, "not critical") {
		t.Fatalf("severity %s basis %+v", rep.Severity, rep.SeverityBasis)
	}
	if !strings.HasPrefix(rep.Title, "CO2 reached 2170 ppm at ") || !strings.Contains(rep.Title, "CO2 sensor reads an impossible 299 ppm now: KH building, level 03") {
		t.Fatalf("title %q", rep.Title)
	}
	if !strings.HasPrefix(rep.Explanation, "Over now: CO2 reached 2170") {
		t.Fatalf("explanation %q", rep.Explanation)
	}
	// back to a normal value: warning (the rules saw a real spike)
	inc.Sensors[0].Xs = append(append(flatXs(30, 420), 2170), flatXs(6, 450)...)
	inc.Sensors[0].Rule.Status = "critical"
	rep = Report{Severity: "critical", Title: "CO2 2170 ppm: KH building, level 03"}
	r.severityGuard(inc, &rep)
	if rep.Severity != "warning" || !strings.Contains(rep.Title, "back to 450 ppm now: KH building, level 03") {
		t.Fatalf("recovered: %s %q", rep.Severity, rep.Title)
	}
	// still high now: the guard stays out (the #82 critical anchor and the AI decide)
	inc.Sensors[0].Xs = append(flatXs(30, 420), 2170, 2200)
	inc.Sensors[0].Rule.Status = "critical"
	rep = Report{Severity: "critical", Title: "CO2 2200 ppm: KH building, level 03"}
	r.severityGuard(inc, &rep)
	if rep.Severity != "critical" || rep.SeverityBasis.Guard != "" {
		t.Fatalf("still high: %+v", rep.SeverityBasis)
	}
}

// board INC-0015 (2026-11-28 capture): "a second meter agrees" on a pH incident whose only other water sensor is TDS.
func TestFalseAgreeRemoved(t *testing.T) {
	inc := &Incident{Sensors: []SensorRef{
		{Ref: "S1", Role: "water", Metric: "ph", Rule: Finding{Status: "critical"}},
		{Ref: "S2", Role: "water", Metric: "flow", Context: true, Rule: Finding{Status: "normal"}},
		{Ref: "S3", Role: "water", Metric: "tds", Context: true, Rule: Finding{Status: "normal"}},
	}}
	rep := &Report{RootCause: "The water pH moved beyond the critical limit and is still there; the meter is not faulty (a second meter agrees).",
		Explanation: "pH 9.60 at 23:50 (S1.E1) beyond the 9 limit (S1); the second meter S3 agrees (S3.E1); no opposing evidence.",
		Title:       "pH 9.60 is beyond the 9 critical limit and a second meter agrees",
		Observations: []V3Observation{{Text: "Second meter agrees: pH 152 ppm now"}, {Text: "pH now 9.60"}}}
	if why := falseAgreeFix(rep, inc); why == "" {
		t.Fatal("no repair")
	}
	all := rep.Title + "|" + rep.RootCause + "|" + rep.Explanation
	if strings.Contains(strings.ToLower(all), "agree") {
		t.Fatalf("agree claim left: %q", all)
	}
	if !strings.Contains(rep.RootCause, "the meter is not faulty") || !strings.Contains(rep.Explanation, "no opposing evidence") ||
		rep.Title != "PH 9.60 is beyond the 9 critical limit" && rep.Title != "pH 9.60 is beyond the 9 critical limit" {
		t.Fatalf("too much removed: %+v", rep)
	}
	if len(rep.Observations) != 1 || rep.Observations[0].Text != "pH now 9.60" {
		t.Fatalf("observations %+v", rep.Observations)
	}
	// two real temperature sensors: the AGREE story is true and stays
	inc2 := &Incident{Sensors: []SensorRef{
		{Ref: "S1", Role: "air_quality", Metric: "temp", Rule: Finding{Status: "warning"}},
		{Ref: "S2", Role: "hvac", Metric: "room_temp", Context: true, Rule: Finding{Status: "warning"}},
	}}
	rep2 := &Report{Explanation: "The room is heating up; the AC room sensor S2 agrees (S2.E1)."}
	if why := falseAgreeFix(rep2, inc2); why != "" || !strings.Contains(rep2.Explanation, "agrees") {
		t.Fatalf("true agree removed: %q %q", why, rep2.Explanation)
	}
}

// 2026-11-29 board check INC-0016: pH 9.6 beyond the 9.0 critical limit, the AI said "not an alarm" (normal).
func TestCalmStoryReplacedWhenCritical(t *testing.T) {
	r := &Reasoner{notify: func(string, any) {}}
	inc := &Incident{ID: "INC-T", Sensors: []SensorRef{{Ref: "S1", Role: "water", Metric: "ph", Node: "WM-WD-KH98-00",
		Xs: append(flatXs(20, 7.2), 8.4, 9.6, 9.6), Rule: Finding{Status: "critical", Pattern: "exponential_increase", LikelyCause: "water_quality_issue"}}}}
	rep := Report{Severity: "normal", Label: "normal_operation", Title: "pH step at 05:05, not an alarm: water quality sensor KH98-00",
		RootCause: "A one-sample pH step in a single room.", Explanation: "A single bad reading, already explained.", Action: "monitor"}
	r.severityGuard(inc, &rep)
	if rep.Severity != "critical" || rep.Title != "" || rep.Label != "water_quality_issue" || strings.Contains(rep.Explanation, "bad reading") ||
		!strings.Contains(rep.Action, "pH 9.6") {
		t.Fatalf("%+v", rep)
	}
}
