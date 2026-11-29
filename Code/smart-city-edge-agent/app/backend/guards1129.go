package main

// Report guards added 2026-11-29 after the site-capture run (owner: "fix the stale-value report and the false
// 'second meter agrees'"). Both are wording/severity checks against the incident's own readings, like reportfix.go.

import (
	"fmt"
	"math"
	"regexp"
	"strings"
	"time"
)

// metricFamily: sensors that measure the same quantity (a room sensor and an AC-room sensor both read temperature).
func metricFamily(metric string) string {
	switch metric {
	case "temp", "room_temp":
		return "temp"
	}
	return metric
}

var (
	agreeWordRe   = regexp.MustCompile(`(?i)\b(agree[sd]?|agreeing|confirm(s|ed)?|corroborat\w*|matches)\b`)
	agreePeerRe   = regexp.MustCompile(`(?i)\b(second|another|other|both|two|independent)\b[^.;]{0,30}\b(meters?|sensors?|probes?|readings?|stations?)\b|\bS\d+\b`)
	agreeParenRe  = regexp.MustCompile(`\s*\([^()]*\)`)
	sensorRefWord = regexp.MustCompile(`\bS(\d+)\b`)
)

// falseAgreeFix (2026-11-29, board INC-0015): the reasoner wrote "a second meter agrees" for a pH incident, citing the
// TDS sensor (152 ppm). An "another sensor agrees / confirms" claim is kept only when a sensor of the same quantity as
// a flagged sensor exists in the incident and is not itself a fault; claims citing a sensor of another quantity are
// removed. Returns the repair line ("" = nothing changed).
func falseAgreeFix(rep *Report, inc *Incident) string {
	byRef := map[string]SensorRef{}
	flagged := map[string]bool{} // metric families of the flagged sensors
	for _, s := range inc.Sensors {
		byRef[s.Ref] = s
		if !s.Context {
			flagged[metricFamily(s.Metric)] = true
		}
	}
	peerOK := func(s SensorRef) bool { // a sensor that can back up a flagged one
		return flagged[metricFamily(s.Metric)] && normSeverity(s.Rule.Status) != "sensor_fault"
	}
	// does the incident have two healthy-enough sensors of one flagged quantity at all?
	anyPeer := false
	count := map[string]int{}
	for _, s := range inc.Sensors {
		if peerOK(s) {
			count[metricFamily(s.Metric)]++
			if count[metricFamily(s.Metric)] >= 2 {
				anyPeer = true
			}
		}
	}
	bad := func(c string) bool {
		if !agreeWordRe.MatchString(c) || !agreePeerRe.MatchString(c) {
			return false
		}
		refs := sensorRefWord.FindAllStringSubmatch(c, -1)
		if len(refs) == 0 {
			return !anyPeer
		}
		// every cited sensor must be a same-quantity, non-faulty sensor (the flagged one itself may be cited too)
		for _, m := range refs {
			s, ok := byRef["S"+m[1]]
			if !ok || !peerOK(s) {
				return true
			}
		}
		return !anyPeer
	}
	hit := false
	fix := func(p *string) {
		t := agreeParenRe.ReplaceAllStringFunc(*p, func(par string) string {
			if bad(par) {
				hit = true
				return ""
			}
			return par
		})
		if n, ch := dropClauses(t, bad); ch {
			t, hit = n, true
		}
		*p = t
	}
	for _, p := range []*string{&rep.Title, &rep.RootCause, &rep.Explanation, &rep.CausalChain} {
		fix(p)
	}
	keep := rep.Observations[:0]
	for _, o := range rep.Observations {
		fix(&o.Text)
		if strings.TrimSpace(o.Text) != "" {
			keep = append(keep, o)
		}
	}
	rep.Observations = keep
	if !hit {
		return ""
	}
	return "'another sensor agrees' removed: no healthy sensor of the same kind backs it up"
}

// recoveredPeak (2026-11-29, board INC-0019): one CO2 reading of 2170 ppm, then readings of ~299 ppm (below the card's
// "impossible" bound) were reported as "CO2 2170 ppm over the critical limit". When every flagged sensor that went
// abnormal is either back inside its card limits now or reads an impossible value now, nothing is critical now.
// Returns the title words and whether a sensor reads an impossible value now (fault), else ok = false.
func recoveredPeak(ss []SensorRef) (title string, fault, ok bool) {
	for _, s := range ss {
		if s.Context || normSeverity(s.Rule.Status) == "normal" {
			continue
		}
		n := len(s.Xs)
		if n == 0 || math.IsNaN(s.Xs[n-1]) {
			return "", false, false
		}
		m, mok := effectiveMetricOK(s.Role, s.Metric, s.Node)
		if !mok || !m.HasLimits {
			return "", false, false
		}
		last := s.Xs[n-1]
		lastFault := readingFaultM(m, last)
		if !lastFault && returnedToNormalFact(s.Role, s.Metric, s.Node, s.Xs, s.End) == "" {
			return "", false, false
		}
		fault = fault || lastFault
		if title != "" {
			continue
		}
		pi := -1 // the reading furthest outside the limits (not an impossible one): the peak of the episode
		for i, v := range s.Xs {
			if math.IsNaN(v) || readingFaultM(m, v) || !(valueAbnormalM(m, v) || valueCriticalM(m, v)) {
				continue
			}
			if pi < 0 || math.Abs(v-last) > math.Abs(s.Xs[pi]-last) {
				pi = i
			}
		}
		was := ""
		if pi >= 0 {
			at := time.Unix(s.End-int64(n-1-pi)*bucketSec, 0).In(IST).Format("15:04")
			was = fmt.Sprintf("%s reached %s%s at %s, ", metricWord(s.Metric), valStr(m, s.Xs[pi]), unitSfx(m), at)
		}
		if lastFault {
			title = fmt.Sprintf("%s%s sensor reads an impossible %s%s now", was, metricWord(s.Metric), valStr(m, last), unitSfx(m))
		} else if was != "" {
			title = fmt.Sprintf("%sback to %s%s now", was, valStr(m, last), unitSfx(m))
		} else {
			return "", false, false
		}
	}
	return title, fault, title != ""
}

// placeSuffix: the ": <place>" tail of a title, or "".
func placeSuffix(t string) string {
	if i := strings.LastIndex(t, ": "); i >= 0 {
		return t[i:]
	}
	return ""
}

// calmStoryReplaced (2026-11-29 board check, INC-0016): pH 7.2 -> 9.6 and staying there was reported as "pH step at
// 05:05, not an alarm ... a single bad reading", label normal_operation, action monitor. The #82 anchor kept it critical,
// but a report whose whole story is "nothing is wrong" cannot stand next to a reading beyond its critical limit: the
// title (findings title is used), label, root cause, explanation and action come from the rules instead. Observations
// (numbers from the input) are kept.
func calmStoryReplaced(rep *Report, inc *Incident, what string) {
	rep.Title = ""
	label := "unknown"
	for _, s := range inc.Sensors {
		if s.Context || normSeverity(s.Rule.Status) != "critical" {
			continue
		}
		if l, ok := causeToLabel[s.Rule.LikelyCause]; ok && l != "normal_operation" {
			label = l
			break
		}
	}
	rep.Label = label
	rep.RootCause = "A reading is beyond its critical limit now (" + what + "); the AI read it as normal, so its explanation is not used."
	rep.Explanation = "The rules see " + what + ". This is treated as a real critical event until a person checks it."
	rep.Action = "Check now: " + what + "."
	rep.CausalChain = ""
}
