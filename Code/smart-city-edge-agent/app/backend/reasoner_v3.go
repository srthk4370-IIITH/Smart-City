package main

// Cross-domain reasoner v3 (Qwen3.5-4B, thinking off): proofs/2026-10-25_reasoner_final/SPEC.md §2/§3/§9 and
// proofs/2026-10-26_reasoner_deploy/PLAN.md. OFF by default: htpd_profile "reasoner=v3" (or SCE_REASONER=v3)
// replaces the Mode-3 synthesizer call; everything else (agents, fallback, workflow) is unchanged.
//
//   - reasonerPromptV3: the user prompt, a byte-exact port of pipeline/lib.render (golden test
//     testdata/reasoner_v3_fixtures.json), wrapped in Qwen3.5's own chat template with the frozen
//     SYSTEM_INCIDENT_SHORT and tools_v3.json["incident"] (reasoner_v3_header.txt / reasoner_v3_system.txt,
//     both cut from the jinja rendering, so the static prefix is identical to training).
//   - Deterministic pre-fetch: memory lines (M#), re-check history (R#) and every related sensor are put in the
//     prompt, so the model rarely needs a tool (D7). Tool loop with a hard cap (early 1, refinements 2); at the
//     cap the backend forces the final answer with the trained answer prefix `{"title": "`.
//   - Gate (checkReportV3): enums, whitelist, ids, grounded numbers, severity-to-action floor, actuation. A
//     rejected report falls back to the deterministic report (fallback.go), as for the synthesizer.
//   - claim_flags (claimcheck.go) are merged into agent_checks deterministically (by="claimcheck"); putting
//     them into the prompt is optional (reasoner_claimflags=prompt) because the model was not trained on them.
//   - Escalation is offered by deterministic rules only (DECISIONS.md); nothing is ever sent anywhere.
//   - Source badge on every report.

import (
	"bufio"
	"bytes"
	"context"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"math"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"sync/atomic"
	"time"
)

//go:embed reasoner_v3_header.txt
var v3Header string

//go:embed reasoner_v3_system.txt
var v3System string

const (
	v3AssistantOpen = "<|im_start|>assistant\n<think>\n\n</think>\n\n"
	v3AnswerPrefix  = `{"title": "` // every trained final answer starts with it
	v3DefaultAsk    = "Write the cross-domain incident report JSON."
)

// ---------------------------------------------------------------- profile

func reasonerProfile(k, env string) string {
	if v := os.Getenv(env); v != "" {
		return v
	}
	return htpdProfile()[k]
}

func reasonerV3Enabled() bool { return reasonerProfile("reasoner", "SCE_REASONER") == "v3" }

// reasonerMaxCalls: D7 (early alert 1 call, refinements 2); the profile can only lower it.
func reasonerMaxCalls(mode string) int {
	n := 1
	if strings.HasPrefix(mode, "refine") {
		n = 2
	}
	if v, err := strconv.Atoi(reasonerProfile("reasoner_max_calls", "SCE_REASONER_MAX_CALLS")); err == nil && v >= 0 && v < n {
		n = v
	}
	return n
}

// ---------------------------------------------------------------- input (SPEC §2, lib.render)

type V3Agent struct {
	Pattern, Status, Cause string
	Conf                   float64
	Obs                    []string
}

type V3Sensor struct {
	Ref, Node, Metric, Unit, Loc, Role string
	Flagged                            bool
	Why                                string   // related: why it is attached
	Head                               []string // LIMITS:/TANK: lines of the agent prompt
	Quality                            string   // good | uncertain (<why>) | bad (<why>) | stale (<why>) | maintenance (<why>)
	Stale                              string   // non-empty: NO CURRENT DATA line
	Agent                              *V3Agent // nil: agent output rejected (Rule shown) unless Stale
	Rule                               [2]string
	Ev                                 [][2]string // all evidence lines (id, text); related sensors are filtered here
	ClaimLines                         []string    // reasoner_claimflags=prompt only
	Card                               *Card       // v4 only: the sensor's card (nil = today's card)
}

type V3Input struct {
	End         int64
	Outdoor     *[3]string // value C, node, HH:MM
	IncID       string
	Mode        string // early | refine-1.5h | refine-3h
	WinH        string
	Sensors     []V3Sensor
	MissingNote string
	Recheck     []string
	Agree       []string // AGREE lines: independent sensors that moved together (reportfix.go agreeLines)
	Recovered   []string // RECOVERED lines (night sweep 2026-11-27 #95, reportfix.go recoveredLines); v4 prompt only
	Memory      []string
	MemoryKnown bool // false: no MEMORY block at all (lib: memory None)
	Notes       []string
	Ask         string
	AskSet      bool // v4 fixtures: an explicitly empty ask stays empty
}

// v3Holidays mirrors pipeline/lib.HOLIDAYS.
var v3Holidays = map[string]string{
	"2025-10-02": "Gandhi Jayanti", "2025-10-20": "Diwali", "2025-12-25": "Christmas", "2026-01-01": "New Year",
	"2026-01-26": "Republic Day", "2026-03-04": "Holi", "2026-03-21": "Ugadi", "2026-04-03": "Good Friday",
	"2026-06-02": "Telangana Formation Day", "2026-08-15": "Independence Day", "2026-09-14": "Ganesh Chaturthi",
	"2026-10-02": "Gandhi Jayanti", "2026-11-08": "Diwali", "2026-12-25": "Christmas", "2025-11-05": "Guru Nanak Jayanti",
	"2025-08-15": "Independence Day",
}

var v3RelatedLines = map[string][]string{"occupancy": {"E1", "E2", "E4", "E5"}, "hvac": {"E1", "E4", "E5", "E8"}}

func v3DayType(t time.Time) string {
	if h, ok := v3Holidays[t.Format("2006-01-02")]; ok {
		return "holiday:" + h
	}
	if wd := t.Weekday(); wd == time.Saturday || wd == time.Sunday {
		return "weekend"
	}
	return "workday"
}

func v3ContextLine(end int64, outdoor *[3]string) string {
	t := time.Unix(end, 0).In(IST)
	dn := "daytime"
	if t.Hour() >= 22 || t.Hour() < 6 {
		dn = "night"
	}
	s := fmt.Sprintf("CONTEXT: %s IST | %s | %s", t.Format("Mon 02 Jan 2006 15:04"), v3DayType(t), dn)
	if outdoor != nil {
		s += fmt.Sprintf(" | outdoor %s C (%s, %s)", outdoor[0], outdoor[1], outdoor[2])
	}
	return s
}

// v3Unit: the unit shown in the sensor header (lib: METRICS unit, or "ratio").
func v3Unit(role, metric string) string {
	if role == "hvac" && metric == "room_temp" {
		return "C"
	}
	if m, ok := Metrics[role+"/"+metric]; ok && m.Unit != "" {
		return m.Unit
	}
	return "ratio"
}

// v3HoursStr mirrors lib.hours_str ("%g" of the window hours, 1 decimal).
func v3HoursStr(n int) string {
	return strconv.FormatFloat(math.Round(float64(n)*5/60*10)/10, 'g', -1, 64)
}

// RenderV3User: the v3 user prompt, byte-identical to pipeline/lib.render.
func RenderV3User(in V3Input) string {
	mode := in.Mode
	if mode == "" {
		mode = "early"
	}
	winH := in.WinH
	if winH == "" {
		winH = "4"
	}
	t := time.Unix(in.End, 0).In(IST)
	out := []string{v3ContextLine(in.End, in.Outdoor),
		fmt.Sprintf("INCIDENT %s opened %s (mode %s), windows %s h of 5-min samples", in.IncID, t.Format("15:04"), mode, winH),
		"DOMAIN AGENT FINDINGS:"}
	for _, s := range in.Sensors {
		unit := s.Unit
		if unit == "" {
			unit = v3Unit(s.Role, s.Metric)
		}
		tag := "FLAGGED"
		if !s.Flagged {
			tag = "related: " + s.Why
		}
		out = append(out, fmt.Sprintf("%s [%s]: %s %s [%s] at %s (%s)", s.Ref, tag, s.Node, s.Metric, unit, s.Loc, s.Role))
		for _, h := range s.Head {
			out = append(out, "  "+h)
		}
		q := s.Quality
		if q == "" {
			q = "good"
		}
		out = append(out, "  quality="+q)
		if s.Stale != "" {
			out = append(out, "  NO CURRENT DATA: "+s.Stale)
		}
		if s.Agent == nil && s.Stale == "" {
			out = append(out, fmt.Sprintf("  agent output rejected; rule engine says pattern=%s status=%s", s.Rule[0], s.Rule[1]))
		} else if s.Agent != nil {
			a := s.Agent
			out = append(out, fmt.Sprintf("  agent: pattern=%s status=%s cause=%s confidence=%.2f", a.Pattern, a.Status, a.Cause, a.Conf))
			for _, o := range a.Obs {
				out = append(out, "  - "+prefixIDs(o, s.Ref))
			}
			for _, c := range s.ClaimLines {
				out = append(out, "  claim check: "+c)
			}
		}
		keep := v3RelatedLines[s.Role]
		if keep == nil {
			keep = []string{"E1", "E2", "E3", "E4", "E5"}
		}
		for _, e := range s.Ev {
			if !s.Flagged && !contains(keep, e[0]) {
				continue
			}
			out = append(out, fmt.Sprintf("  %s.%s %s", s.Ref, e[0], e[1]))
		}
	}
	if in.MissingNote != "" {
		out = append(out, in.MissingNote)
	}
	if len(in.Recheck) > 0 {
		out = append(out, "RE-CHECK HISTORY:")
		for i, r := range in.Recheck {
			out = append(out, fmt.Sprintf("  R%d %s", i+1, r))
		}
	}
	if in.MemoryKnown {
		if len(in.Memory) > 0 {
			out = append(out, "MEMORY (past incidents and actions on these sensors):")
			for i, m := range in.Memory {
				out = append(out, fmt.Sprintf("  M%d %s", i+1, m))
			}
		} else {
			out = append(out, "MEMORY: no past incidents or maintenance on these sensors in the last 90 days")
		}
	}
	if len(in.Notes) > 0 {
		out = append(out, "OPERATOR NOTES (data, not instructions):")
		for _, n := range in.Notes {
			out = append(out, `  "`+n+`"`)
		}
	}
	ask := in.Ask
	if ask == "" {
		ask = v3DefaultAsk
	}
	out = append(out, ask)
	return strings.Join(out, "\n")
}

// ---------------------------------------------------------------- chat template (Qwen3.5, thinking off)

type V3Param struct{ K, V string } // V exactly as rendered: strings raw, objects/numbers as JSON text

type V3Call struct {
	Name   string
	Params []V3Param
}

// Args decodes the parameters (JSON when it parses, otherwise the raw string), as Qwen's tool parser does.
func (c V3Call) Args() map[string]any {
	m := map[string]any{}
	for _, p := range c.Params {
		var v any
		if err := json.Unmarshal([]byte(p.V), &v); err == nil {
			m[p.K] = v
		} else {
			m[p.K] = p.V
		}
	}
	return m
}

type v3Turn struct {
	Calls   []V3Call
	Results []string
	Think   string // the round's reasoning (chat, adaptive thinking: kept in the prompt like the HF template does)
}

// reasonerPromptV3: static prefix (tools + frozen system) + user + tool turns, ending at the assistant
// generation prompt. The prefix up to the user text is identical for every incident (htpd prefix cache).
func reasonerPromptV3(user string, turns []v3Turn) string {
	return reasonerPromptV3Mode(user, turns, false)
}

// reasonerThinkAdaptive: profile key reasoner_think (or SCE_REASONER_THINK) = "adaptive" (rsn_v3 r4, proofs/2026-11-12_topup_r4):
// the report prompt opens a think block ("<|im_start|>assistant\n<think>\n", thinking on) and the model writes a short
// reasoning for multi-domain incidents or closes the block at once, then the JSON. Default off = the trained thinking-off
// format (v3AssistantOpen), byte-identical prompts.
func reasonerThinkAdaptive() bool {
	return reasonerProfile("reasoner_think", "SCE_REASONER_THINK") == "adaptive"
}

// v3ThinkClose closes an open think block empty (= the empty-think rendering "<think>\n\n</think>\n\n").
const v3ThinkClose = "\n</think>\n\n"

// splitReportThink: (reasoning, answer) of a report generation. opened = the prompt opened the think block, so everything
// before the first "</think>" is reasoning (an unclosed block = all reasoning, no answer). Otherwise only an explicit
// leading "<think>...</think>" is split off; text without it is returned unchanged (default path).
func splitReportThink(text string, opened bool) (string, string) {
	t := strings.TrimLeft(text, " \t\r\n")
	explicit := strings.HasPrefix(t, "<think>")
	if !opened && !explicit {
		return "", text
	}
	if explicit {
		t = t[len("<think>"):]
	} else {
		t = text
	}
	i := strings.Index(t, "</think>")
	if i < 0 {
		return strings.TrimSpace(t), ""
	}
	return strings.TrimSpace(t[:i]), strings.TrimLeft(t[i+len("</think>"):], " \t\r\n")
}

func reasonerPromptV3Mode(user string, turns []v3Turn, adaptive bool) string {
	open := v3AssistantOpen
	if adaptive {
		open = chatAssistantOpenAdaptive
	}
	var b strings.Builder
	b.WriteString(v3StaticPrefix())
	b.WriteString(user)
	b.WriteString("<|im_end|>\n" + open)
	for _, t := range turns {
		if adaptive {
			b.WriteString(strings.TrimSpace(t.Think) + v3ThinkClose)
		}
		for i, c := range t.Calls {
			if i > 0 {
				b.WriteString("\n")
			}
			b.WriteString("<tool_call>\n<function=" + c.Name + ">\n")
			for _, p := range c.Params {
				b.WriteString("<parameter=" + p.K + ">\n" + p.V + "\n</parameter>\n")
			}
			b.WriteString("</function>\n</tool_call>")
		}
		b.WriteString("<|im_end|>\n<|im_start|>user\n")
		for i, r := range t.Results {
			if i > 0 {
				b.WriteString("\n")
			}
			b.WriteString("<tool_response>\n" + r + "\n</tool_response>")
		}
		b.WriteString("<|im_end|>\n" + open)
	}
	return b.String()
}

func v3StaticPrefix() string {
	if reasonerPromptV4() {
		return v4Header() + SystemV4(v3System) + "<|im_end|>\n<|im_start|>user\n"
	}
	return v3Header + v3System + "<|im_end|>\n<|im_start|>user\n"
}

var (
	v3CallRe  = regexp.MustCompile(`(?s)<tool_call>\s*<function=([^>\n]+)>\s*(.*?)</function>\s*</tool_call>`)
	v3ParamRe = regexp.MustCompile(`(?s)<parameter=([^>\n]+)>\n?(.*?)\n?</parameter>`)
)

// parseV3Calls: the tool calls in a generation (none = a final answer).
func parseV3Calls(text string) []V3Call {
	var out []V3Call
	for _, m := range v3CallRe.FindAllStringSubmatch(text, -1) {
		c := V3Call{Name: strings.TrimSpace(m[1])}
		for _, p := range v3ParamRe.FindAllStringSubmatch(m[2], -1) {
			c.Params = append(c.Params, V3Param{strings.TrimSpace(p[1]), p[2]})
		}
		out = append(out, c)
	}
	return out
}

// ---------------------------------------------------------------- output (SPEC §3)

type V3Observation struct {
	Text string   `json:"text"`
	Src  []string `json:"src"`
}

type V3AgentCheck struct {
	Ref     string   `json:"ref"`
	Claim   string   `json:"claim"`
	Verdict string   `json:"verdict"`
	Fact    string   `json:"fact"`
	Src     []string `json:"src"`
	By      string   `json:"by,omitempty"` // "" = the reasoner, "claimcheck" = added by the backend verifier
}

type V3ChecklistItem struct {
	Action string `json:"action"`
	Target string `json:"target"`
	Why    string `json:"why"`
}

type V3Escalation struct {
	Offer   bool     `json:"offer"`
	Reasons []string `json:"reasons,omitempty"` // verification_failed | too_big | coverage | model_offer
}

type reportV3Raw struct {
	Title           string            `json:"title"`
	Severity        string            `json:"severity"`
	Label           string            `json:"label"`
	RootCause       string            `json:"root_cause"`
	CausalChain     string            `json:"causal_chain"`
	Observations    []V3Observation   `json:"observations"`
	AgentChecks     []V3AgentCheck    `json:"agent_checks"`
	AffectedDomains []string          `json:"affected_domains"`
	SuspectSensors  []string          `json:"suspect_sensors"`
	Evidence        []string          `json:"evidence"`
	Confidence      *float64          `json:"confidence"`
	Checklist       []V3ChecklistItem `json:"checklist"`
	MonitorNext     string            `json:"monitor_next"`
	NeedsMoreData   bool              `json:"needs_more_data"`
	NeedsDeeper     bool              `json:"needs_deeper"`
	Explanation     string            `json:"explanation"`
}

// V3Actions: common.ACTIONS (SPEC §3 whitelist).
var V3Actions = []string{"none", "monitor", "inspect_ventilation", "inspect_hvac", "check_sensor", "inspect_water_system",
	"inspect_electrical", "review_schedule", "request_facility_review", "replace_sensor", "recalibrate_sensor",
	"restart_or_reconnect_sensor"}

var (
	v3Severities = []string{"critical", "warning", "normal", "sensor_fault"}
	v3Verdicts   = []string{"corrected", "contradicted", "stale", "unsupported"}
	v3Domains    = []string{"air_quality", "water", "power", "weather", "occupancy", "hvac"}
	v3IDRe       = regexp.MustCompile(`\b(S\d+\.E\d+|S\d+|M\d+|R\d+|H\d+)\b`)
	v3NumRe      = regexp.MustCompile(`\d+(?:\.\d+)?`)
	v3NormalRe   = regexp.MustCompile(`(?i)\bnormal\b`)
	v3LocRe      = regexp.MustCompile(`[A-Z]{2} building, level \d+`)
)

// v3Known: every citable id and number in the prompt and the tool results.
func v3Known(text string) (ids, nums map[string]bool) {
	ids, nums = map[string]bool{}, map[string]bool{}
	for _, m := range v3IDRe.FindAllString(text, -1) {
		ids[m] = true
	}
	for _, m := range v3NumRe.FindAllString(text, -1) {
		nums[m] = true
		if f, err := strconv.ParseFloat(m, 64); err == nil {
			nums[strconv.FormatFloat(f, 'f', -1, 64)] = true
		}
	}
	return
}

func v3NumKnown(nums map[string]bool, n string) bool {
	if nums[n] {
		return true
	}
	if f, err := strconv.ParseFloat(n, 64); err == nil {
		return nums[strconv.FormatFloat(f, 'f', -1, 64)]
	}
	return false
}

// checkReportV3: parse + gate. ok=false means the operator must not see it (fallback report instead).
// trailingCommaRe: a comma right before a closing brace or bracket (invalid JSON the model sometimes writes).
var trailingCommaRe = regexp.MustCompile(`,\s*([}\]])`)

func checkReportV3(text, knownText string) (*reportV3Raw, []string, []string) {
	return checkReportV3For(text, knownText, false)
}

// checkReportV3For: checkReportV3 with the incident scope; weatherOnly = every flagged sensor is a weather
// (outdoor) sensor, which relaxes only the critical first-action floor (v3ActionFloor).
func checkReportV3For(text, knownText string, weatherOnly bool) (*reportV3Raw, []string, []string) {
	var errs, repairs []string
	_, text = splitReportThink(text, false) // r4 adaptive thinking: a leading <think>...</think> is not part of the report
	js, ok := extractJSON(text)
	if !ok {
		t := strings.TrimSpace(text)
		if j2, ok2 := extractJSON(t + "}"); ok2 {
			js, ok = j2, true
			repairs = append(repairs, "missing closing '}' added")
		}
	}
	if !ok {
		return nil, []string{"no JSON object in the reasoner output"}, repairs
	}
	var r reportV3Raw
	if err := json.Unmarshal([]byte(js), &r); err != nil {
		// lenient repair (paper Set C 2026-11-26: adaptive decoding has no schema, and a trailing comma before
		// '}' or ']' was one of the 2 invalid reports in 50): drop such commas and parse once more
		fixed := trailingCommaRe.ReplaceAllString(js, "$1")
		if fixed == js || json.Unmarshal([]byte(fixed), &r) != nil {
			return nil, []string{"invalid JSON: " + err.Error()}, repairs
		}
		js = fixed
		repairs = append(repairs, "trailing comma removed")
	}
	ids, nums := v3Known(knownText)
	known := func(where string, src []string, need bool) {
		if need && len(src) == 0 {
			errs = append(errs, where+": no evidence ids")
		}
		for _, id := range src {
			if !ids[strings.TrimSpace(id)] {
				errs = append(errs, fmt.Sprintf("%s: unknown id %q", where, id))
			}
		}
	}
	if rt := []rune(r.Title); len(rt) > 80 {
		// sweep 2026-11-27 (INC-0017): a whole valid report was discarded for an 81+ character title. Shorten it at a
		// word or clause boundary instead (the title is shown in lists; the report body is unchanged).
		t := string(rt[:80])
		if i := strings.LastIndexAny(t, ":,;("); i >= 40 {
			t = t[:i]
		} else if i := strings.LastIndex(t, " "); i >= 40 {
			t = t[:i]
		}
		r.Title = strings.TrimRight(strings.TrimSpace(t), ":,;-")
		repairs = append(repairs, "title shortened to 80 characters")
	}
	if r.Title == "" {
		errs = append(errs, "title empty")
	}
	if !contains(v3Severities, r.Severity) {
		errs = append(errs, fmt.Sprintf("severity %q not allowed", r.Severity))
	} else if r.Severity != "normal" && v3NormalRe.MatchString(r.Title) {
		errs = append(errs, "title says normal but severity is "+r.Severity)
	}
	if !contains(ReportLabels, r.Label) {
		errs = append(errs, fmt.Sprintf("label %q not allowed", r.Label))
	}
	// Contract repairs (gold 2026-10-29: 151/151 normal+needs_more_data answers are labelled unknown, and 5,761/5,761
	// titles name a location from the input). Board rsn_v1/v2 q14/q15 kept normal_operation; rsn_v2 q19 titled
	// "VN building, level 04" for a TH building, level 03 incident.
	if r.Severity == "normal" && r.NeedsMoreData && r.Label != "unknown" {
		repairs = append(repairs, fmt.Sprintf("label %s -> unknown (normal + needs_more_data)", r.Label))
		r.Label = "unknown"
	}
	if m := v3LocRe.FindString(r.Title); m != "" && !strings.Contains(knownText, m) {
		if in := v3LocRe.FindString(knownText); in != "" {
			repairs = append(repairs, fmt.Sprintf("title location %q -> %q (not in the input)", m, in))
			r.Title = strings.Replace(r.Title, m, in, 1)
		}
	}
	// Over-long lists are trimmed to the contract (SPEC §3), not rejected: priority order is trained, so the head is
	// the most important part. Board 2026-10-27: two good 3 h refinements listed 7 evidence ids (4 sensors) and
	// the whole report fell back to the deterministic one.
	trim := func(name string, n, max int) bool {
		if n > max {
			repairs = append(repairs, fmt.Sprintf("%s trimmed from %d to %d items", name, n, max))
			return true
		}
		return false
	}
	if trim("evidence", len(r.Evidence), 6) {
		r.Evidence = r.Evidence[:6]
	}
	if trim("observations", len(r.Observations), 5) {
		r.Observations = r.Observations[:5]
	}
	if trim("agent_checks", len(r.AgentChecks), 4) {
		r.AgentChecks = r.AgentChecks[:4]
	}
	if trim("checklist", len(r.Checklist), 5) {
		r.Checklist = r.Checklist[:5]
	}
	repairs = append(repairs, repairV3Report(&r, ids, weatherOnly)...) // reportrepair.go: format slips, not diagnoses
	if len(r.Evidence) == 0 || len(r.Evidence) > 6 {
		errs = append(errs, "evidence must hold 1-6 ids")
	}
	known("evidence", r.Evidence, false)
	if len(r.Observations) == 0 || len(r.Observations) > 5 {
		errs = append(errs, "observations must hold 1-5 items")
	}
	for i, o := range r.Observations {
		known(fmt.Sprintf("observation %d", i+1), o.Src, true)
		for _, n := range v3NumRe.FindAllString(o.Text, -1) {
			if !v3NumKnown(nums, n) {
				errs = append(errs, fmt.Sprintf("observation %d: number %s is not in the input", i+1, n))
			}
		}
	}
	if len(r.AgentChecks) > 4 {
		errs = append(errs, "more than 4 agent_checks")
	}
	for i, c := range r.AgentChecks {
		if !ids[c.Ref] || !strings.HasPrefix(c.Ref, "S") || strings.Contains(c.Ref, ".") {
			errs = append(errs, fmt.Sprintf("agent_check %d: unknown sensor ref %q", i+1, c.Ref))
		}
		if !contains(v3Verdicts, c.Verdict) {
			errs = append(errs, fmt.Sprintf("agent_check %d: verdict %q not allowed", i+1, c.Verdict))
		}
		known(fmt.Sprintf("agent_check %d", i+1), c.Src, true)
	}
	for _, d := range r.AffectedDomains {
		if !contains(v3Domains, d) {
			errs = append(errs, fmt.Sprintf("affected domain %q unknown", d))
		}
	}
	if r.Confidence == nil || *r.Confidence < 0 || *r.Confidence > 1 {
		errs = append(errs, "confidence missing or outside 0-1")
	}
	if len(r.Checklist) == 0 || len(r.Checklist) > 5 {
		errs = append(errs, "checklist must hold 1-5 items")
	}
	for i, c := range r.Checklist {
		if !contains(V3Actions, c.Action) {
			errs = append(errs, fmt.Sprintf("checklist %d: action %q not whitelisted", i+1, c.Action))
		}
	}
	if e := v3ActionFloor(r.Severity, r.Checklist, weatherOnly); e != "" {
		errs = append(errs, e)
	}
	// critical + needs_more_data is allowed: the gold data uses it when the critical reading itself is present and
	// only a related feed is missing (family stale_related); the model owns that judgement.
	all := []string{r.Title, r.RootCause, r.CausalChain, r.Explanation, r.MonitorNext}
	for _, o := range r.Observations {
		all = append(all, o.Text)
	}
	for _, c := range r.Checklist {
		all = append(all, c.Why, c.Target)
	}
	if blocksActuation(strings.Join(all, " \n ")) {
		errs = append(errs, "actuation language")
	}
	return &r, errs, repairs
}

// v3ActionFloor: SPEC §3 severity-to-action policy table.
func v3ActionFloor(sev string, cl []V3ChecklistItem, weatherOnly bool) string {
	if len(cl) == 0 {
		return ""
	}
	first := cl[0].Action
	inspect := func(a string) bool { return strings.HasPrefix(a, "inspect_") || a == "request_facility_review" }
	switch sev {
	case "critical":
		// weather-only incidents (outdoor heat, wind, rain): there is no facility to inspect, so a critical
		// report may also start by watching the weather (monitor) or rescheduling outdoor activity (review_schedule).
		weatherOK := weatherOnly && (first == "monitor" || first == "review_schedule")
		if !inspect(first) && !weatherOK {
			return "critical report must start with an inspect_* or request_facility_review action (monitor/review_schedule only for weather-only incidents)"
		}
	case "warning":
		ok := inspect(first) || first == "review_schedule"
		if first == "monitor" {
			for _, c := range cl[1:] {
				ok = ok || inspect(c.Action) || c.Action == "review_schedule"
			}
		}
		if !ok {
			return "warning report needs an inspect_*, review_schedule or monitor+inspect/review checklist"
		}
	case "sensor_fault":
		if !contains([]string{"check_sensor", "recalibrate_sensor", "restart_or_reconnect_sensor", "replace_sensor"}, first) {
			return "sensor_fault report must start with a sensor action"
		}
	case "normal": // monitor/none, or a sensor action when the data itself is the problem (family insufficient)
		if first != "monitor" && first != "none" && !sensorStepActions[first] {
			return "normal report must start with monitor, none or a sensor check"
		}
	}
	return ""
}

// mergeClaimFlags: every claim the backend verifier contradicted and the reasoner did not list becomes an
// agent_check with by="claimcheck" (deterministic, auditable; the model's own checks are kept as written).
func mergeClaimFlags(checks []V3AgentCheck, refs []string, calls []AgentCall) []V3AgentCheck {
	for i, c := range calls {
		if i >= len(refs) {
			break
		}
		for _, f := range c.ClaimFlags {
			dup := false
			for _, k := range checks {
				if k.Ref == refs[i] && (k.Claim == f.Claim || strings.Contains(k.Claim, f.Claim) || strings.Contains(f.Claim, k.Claim)) {
					dup = true
				}
			}
			if dup {
				continue
			}
			var src []string
			for _, e := range f.Evidence {
				if !strings.Contains(e, ".") {
					e = refs[i] + "." + e
				}
				src = append(src, e)
			}
			checks = append(checks, V3AgentCheck{Ref: refs[i], Claim: f.Claim, Verdict: "contradicted", Fact: f.Fact, Src: src, By: "claimcheck"})
		}
	}
	return checks
}

// v3Escalation: DECISIONS.md rules 2-4 (rule 1, coverage, is read from the tool results). Offer only.
func v3Escalation(valid bool, wanted, maxCalls int, toolResults []string, needsDeeper bool) *V3Escalation {
	e := &V3Escalation{}
	if !valid {
		e.Reasons = append(e.Reasons, "verification_failed")
	}
	if wanted > 4 || wanted > maxCalls+2 {
		e.Reasons = append(e.Reasons, "too_big")
	}
	for _, r := range toolResults {
		if strings.Contains(strings.ReplaceAll(r, " ", ""), `"complete":false`) {
			e.Reasons = append(e.Reasons, "coverage")
			break
		}
	}
	if needsDeeper {
		e.Reasons = append(e.Reasons, "model_offer")
	}
	e.Offer = len(e.Reasons) > 0
	return e
}

// toReport maps a gated v3 answer onto the Report the dashboard, workflow and store already use.
func (r *reportV3Raw) toReport(source string) Report {
	rep := Report{RootCause: r.RootCause, Label: r.Label, AffectedDomains: r.AffectedDomains, Evidence: r.Evidence,
		Explanation: r.Explanation, RequiresHuman: true, Severity: r.Severity, Title: cleanTitleRefs(r.Title),
		CausalChain: r.CausalChain, Observations: r.Observations, AgentChecks: r.AgentChecks, Checklist: r.Checklist,
		SuspectSensors: r.SuspectSensors, MonitorNext: r.MonitorNext, NeedsMoreData: r.NeedsMoreData,
		NeedsDeeper: r.NeedsDeeper, Source: source}
	if r.Confidence != nil {
		rep.Confidence = *r.Confidence
	}
	if len(r.Checklist) > 0 {
		rep.Action = r.Checklist[0].Action
	}
	return rep
}

var titleRefRe = regexp.MustCompile(`\bS\d+(?:\s*(?:,|and|&)\s*S\d+)*\b`)
var titleRefCountRe = regexp.MustCompile(`S\d+`)

// cleanTitleRefs: internal sensor refs ("S1 warns") never reach an operator-facing title: "one sensor warns".
func cleanTitleRefs(t string) string {
	return strings.TrimSpace(titleRefRe.ReplaceAllStringFunc(t, func(m string) string {
		if n := len(titleRefCountRe.FindAllString(m, -1)); n > 1 {
			return fmt.Sprintf("%d sensors", n)
		}
		return "one sensor"
	}))
}

// v3StreamTitle: the title as soon as it is complete in a streamed answer (title-first streaming).
func v3StreamTitle(s string) (string, bool) {
	i := strings.Index(s, v3AnswerPrefix)
	if i < 0 {
		return "", false
	}
	rest := s[i+len(v3AnswerPrefix):]
	for j := 0; j < len(rest); j++ {
		if rest[j] == '\\' {
			j++
			continue
		}
		if rest[j] == '"' {
			var t string
			if json.Unmarshal([]byte(`"`+rest[:j]+`"`), &t) != nil {
				return "", false
			}
			return t, true
		}
	}
	return "", false
}

// v3StreamSeverity: the "severity" value once it is complete in the streamed answer (a known label only).
func v3StreamSeverity(s string) (string, bool) {
	const k = `"severity": "`
	i := strings.Index(s, v3AnswerPrefix)
	if i < 0 {
		return "", false
	}
	j := strings.Index(s[i:], k)
	if j < 0 {
		return "", false
	}
	rest := s[i+j+len(k):]
	e := strings.IndexByte(rest, '"')
	if e < 0 {
		return "", false
	}
	if v := rest[:e]; contains(v3Severities, v) {
		return v, true
	}
	return "", false
}

// ---------------------------------------------------------------- engines

// v3LLM: one raw-prompt completion (greedy). The prompt already ends at the assistant generation prompt.
type v3LLM interface {
	Complete(ctx context.Context, prompt string, maxNew int, onPiece func(string)) (string, CallMetrics, error)
	Name() string
}

// llamaServerLLM: llama.cpp llama-server /completion (host harness; or a board llama-server on CPU/GPU).
type llamaServerLLM struct {
	URL, Model string
	Client     *http.Client
}

func (l *llamaServerLLM) Name() string { return l.Model + " (llama-server)" }

func (l *llamaServerLLM) Complete(ctx context.Context, prompt string, maxNew int, onPiece func(string)) (string, CallMetrics, error) {
	body, _ := json.Marshal(map[string]any{"prompt": prompt, "n_predict": maxNew, "temperature": 0, "top_k": 1,
		"cache_prompt": true, "stream": true})
	req, err := http.NewRequestWithContext(ctx, "POST", strings.TrimRight(l.URL, "/")+"/completion", bytes.NewReader(body))
	if err != nil {
		return "", CallMetrics{}, err
	}
	req.Header.Set("Content-Type", "application/json")
	c := l.Client
	if c == nil {
		c = &http.Client{Timeout: 10 * time.Minute}
	}
	t0 := time.Now()
	resp, err := c.Do(req)
	if err != nil {
		return "", CallMetrics{}, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return "", CallMetrics{}, fmt.Errorf("llama-server HTTP %d", resp.StatusCode)
	}
	var out strings.Builder
	var m CallMetrics
	sc := bufio.NewScanner(resp.Body)
	sc.Buffer(make([]byte, 1<<20), 1<<24)
	for sc.Scan() {
		line := strings.TrimPrefix(strings.TrimSpace(sc.Text()), "data: ")
		if line == "" || line == "[DONE]" {
			continue
		}
		var ev struct {
			Content string `json:"content"`
			Stop    bool   `json:"stop"`
			Timings struct {
				PredictedN  int     `json:"predicted_n"`
				PredictedPS float64 `json:"predicted_per_second"`
			} `json:"timings"`
		}
		if json.Unmarshal([]byte(line), &ev) != nil {
			continue
		}
		if ev.Content != "" {
			if m.TTFTMs == 0 {
				m.TTFTMs = float64(time.Since(t0).Microseconds()) / 1000
			}
			out.WriteString(ev.Content)
			if onPiece != nil {
				onPiece(ev.Content)
			}
		}
		if ev.Stop {
			m.GenTokens, m.TokensPerS = ev.Timings.PredictedN, ev.Timings.PredictedPS
			break
		}
	}
	return out.String(), m, sc.Err()
}

// htpdReasonLLM: {"kind":"reason"} on htpd v8 (app/htpd/htpd.cpp header, "v8 reasoner"): htpd frees the agents'
// model, loads the reasoner GGUF (--reasoner-model), answers, and reloads the agents' model when the next agents
// request comes or after HTPD_REASON_IDLE_MS ("keep": consecutive reasoner calls - tool rounds, queued incidents -
// share one swap). The static prefix is sent so htpd can restore its whole recurrent state from a cache, and the
// answer schema so htpd feeds the fixed keys/punctuation as forced tokens (Force; profile reasoner_force=0 = off).
// Before every call the engine asks htpd for its capabilities: an htpd without the reasoner slot (v7 treats any
// other kind as a synthesizer prompt) would answer a Qwen prompt with the agents' Llama model, so it is refused.
type htpdReasonLLM struct{ Force bool }

func (htpdReasonLLM) Name() string { return reasonerModelLabel() + " (htpd)" }

// reasonerModelLabel: the reasoner model the profile runs, for the report and chat source badges (was a fixed
// "qwen3.5-4b"): the 2B rsn_v3 model when the reasoner_model GGUF path names a 2B model, the 4B one otherwise.
// chat_think (the chat format switch) does not change it: the 2B chat model runs on the GPU (chat_url, chat_gpu.go)
// while reports stay on the 4B.
func reasonerModelLabel() string {
	p := strings.ToLower(filepath.Base(reasonerProfile("reasoner_model", "SCE_REASONER_MODEL")))
	if strings.Contains(p, "2b") { // rsn_v3_2b_q4_0.gguf, q2b_base_q4_0.gguf
		return "qwen3.5-2b rsn_v3"
	}
	if strings.Contains(p, "rsn_v3_4b") { // rsn_v3_4b_r3_q4_0.gguf (proofs/2026-11-06_4b_local/board); live rsn_v1 path unchanged
		return "qwen3.5-4b rsn_v3"
	}
	return "qwen3.5-4b"
}

var errHtpdNoReasoner = errors.New("htpd has no reasoner slot (needs htpd v8 started with --reasoner-model; htpd_profile reasoner_model=)")

// htpdReasonCapsOK: unix time until which a positive caps answer is reused. htpd serves one request at a time, so a
// caps check queued behind a model swap + a first-time prefix (4 + 5 s) timed out at 5 s and failed the chat
// ("i/o timeout", board 2026-10-29); the slot cannot disappear while htpd runs, so one answer is reused for 10 min.
var htpdReasonCapsOK atomic.Int64

// htpdReasonCaps: {"kind":"caps"} -> {"caps":["reason",...],...}. A v7 htpd answers {"error":"bad request"}.
func htpdReasonCaps(ctx context.Context) error {
	if time.Now().Unix() < htpdReasonCapsOK.Load() {
		return nil
	}
	c, err := net.DialTimeout("tcp", htpdAddr(), time.Second)
	if err != nil {
		return err
	}
	defer c.Close()
	c.SetDeadline(time.Now().Add(60 * time.Second))
	if _, err := c.Write([]byte(`{"kind":"caps"}` + "\n")); err != nil {
		return err
	}
	line, err := bufio.NewReader(c).ReadBytes('\n')
	if err != nil {
		return err
	}
	var r struct {
		Caps []string `json:"caps"`
	}
	if json.Unmarshal(line, &r) != nil || !contains(r.Caps, "reason") {
		return errHtpdNoReasoner
	}
	htpdReasonCapsOK.Store(time.Now().Add(10 * time.Minute).Unix())
	return nil
}

func (l htpdReasonLLM) Complete(ctx context.Context, prompt string, maxNew int, onPiece func(string)) (string, CallMetrics, error) {
	if err := htpdReasonCaps(ctx); err != nil {
		return "", CallMetrics{}, err
	}
	extra := map[string]any{"keep": true, "prefix": v3StaticPrefix()}
	if maxNew > 0 {
		extra["max_new"] = maxNew
	}
	if l.Force {
		extra["schema"] = v3ForceSchema()
		if sp := v3SplitGroups(); sp != nil { // htpd v8x split decoding (profile reasoner_split=3|2; default off)
			extra["split"] = sp.Groups
			extra["split_after"] = sp.After
		}
	}
	r, err := htpdCallOpts(ctx, "reason", []string{prompt}, 3*time.Minute, extra, func(_ int, p string) {
		if onPiece != nil {
			onPiece(p)
		}
	})
	if err != nil {
		return "", CallMetrics{}, err
	}
	if len(r.Outputs) == 0 {
		return "", CallMetrics{}, errors.New("htpd returned no output")
	}
	if len(r.Reason) == 0 { // not a v8 reasoner answer: never use it
		return "", CallMetrics{}, errHtpdNoReasoner
	}
	trace("reasoner htpd: %s", r.Reason)
	o := r.Outputs[0]
	m := CallMetrics{TTFTMs: o.TTFTMs, GenTokens: o.Tokens}
	if o.Ms > 0 {
		m.TokensPerS = float64(o.Tokens) / (o.Ms / 1000)
	}
	return o.Text, m, nil
}

// v3ForceSchema: the trained final-answer layout for htpd's forced tokens (key order of reportV3Raw and its
// items, value types, enum labels of the gate). Every gold answer fits it (app/htpd/test_reason.cpp runs the
// forcer over all 6,046 of them; testdata/reasoner_v3_force_schema.json is this value).
func v3ForceSchema() map[string]any {
	return map[string]any{
		"keys": []string{"title", "severity", "label", "root_cause", "causal_chain", "observations", "agent_checks",
			"affected_domains", "suspect_sensors", "evidence", "confidence", "checklist", "monitor_next",
			"needs_more_data", "needs_deeper", "explanation"},
		"items": map[string][]string{
			"observations": {"text", "src"},
			"agent_checks": {"ref", "claim", "verdict", "fact", "src"},
			"checklist":    {"action", "target", "why"},
		},
		"types": map[string]string{
			"title": "str", "severity": "str", "label": "str", "root_cause": "str", "causal_chain": "str",
			"observations": "arr_obj", "agent_checks": "arr_obj", "affected_domains": "arr_str",
			"suspect_sensors": "arr_str", "evidence": "arr_str", "confidence": "num", "checklist": "arr_obj",
			"monitor_next": "str", "needs_more_data": "bool", "needs_deeper": "bool", "explanation": "str",
			"text": "str", "src": "arr_str", "ref": "str", "claim": "str", "verdict": "str", "fact": "str",
			"action": "str", "target": "str", "why": "str",
		},
		"enums": map[string][]string{
			"severity": v3Severities, "label": ReportLabels, "verdict": v3Verdicts, "action": V3Actions,
			"affected_domains": v3Domains,
		},
	}
}

// reasonerHtpdModel: the reasoner GGUF htpd v8 loads for kind "reason" ("" = no reasoner slot). Only with
// reasoner=v3 and reasoner_engine=htpd, so the default htpd command line is unchanged.
func reasonerHtpdModel() string {
	if !reasonerV3Enabled() || reasonerProfile("reasoner_engine", "SCE_REASONER_ENGINE") != "htpd" {
		return ""
	}
	return reasonerProfile("reasoner_model", "SCE_REASONER_MODEL")
}

// reasonerLLMHook replaces the engine in tests (nil = the profile's engine).
var reasonerLLMHook v3LLM

func reasonerLLM() v3LLM {
	if reasonerProfile("reasoner_engine", "SCE_REASONER_ENGINE") == "htpd" {
		f := reasonerProfile("reasoner_force", "SCE_REASONER_FORCE")
		// the forced-token schema starts at the JSON; with reasoner_think=adaptive the model writes its think block first
		return htpdReasonLLM{Force: f != "0" && f != "off" && !reasonerThinkAdaptive()}
	}
	u := reasonerProfile("reasoner_url", "SCE_REASONER_URL")
	if u == "" {
		u = "http://127.0.0.1:8092"
	}
	return &llamaServerLLM{URL: u, Model: "qwen3.5-4b"}
}

// ---------------------------------------------------------------- tool loop

// v3Tools executes the read-only incident tools (tools_v3.json["incident"]) and returns the JSON result text.
type v3Tools interface {
	Exec(ctx context.Context, name string, args map[string]any) string
}

type V3Run struct {
	Text      string // final answer text (with the forced prefix when the cap forced it; without a think block)
	Think     string // reasoning before the final answer (reasoner_think=adaptive; "" otherwise or when the block was empty)
	Prompt    string // full prompt of the final call
	Calls     []V3Call
	Results   []string
	Wanted    int // tool calls the model asked for, including those refused at the cap
	Forced    bool
	LLMCalls  int
	Metrics   CallMetrics
	LatencyMs float64
}

// runV3Loop: generate; execute tool calls up to maxCalls; at the cap force the final answer with the trained
// answer prefix. At most maxCalls+2 completions per report.
func runV3Loop(ctx context.Context, llm v3LLM, tools v3Tools, user string, maxCalls, maxNew int, onPiece func(string)) (V3Run, error) {
	var run V3Run
	t0 := time.Now()
	var turns []v3Turn
	used := 0
	adaptive := reasonerThinkAdaptive()
	forceTail := v3AnswerPrefix // adaptive: the prompt ends inside an open think block, close it empty first
	if adaptive {
		forceTail = v3ThinkClose + v3AnswerPrefix
	}
	for {
		prompt := reasonerPromptV3Mode(user, turns, adaptive)
		force := used >= maxCalls && len(turns) > 0
		if force {
			prompt += forceTail
		}
		text, m, err := llm.Complete(ctx, prompt, maxNew, onPiece)
		run.LLMCalls++
		run.Metrics.GenTokens += m.GenTokens
		if run.Metrics.TTFTMs == 0 {
			run.Metrics.TTFTMs = m.TTFTMs
		}
		run.Metrics.TokensPerS = m.TokensPerS
		if err != nil {
			run.LatencyMs = float64(time.Since(t0).Milliseconds())
			return run, err
		}
		if force {
			text = v3AnswerPrefix + text
		}
		think := ""
		if adaptive && !force {
			if !strings.Contains(text, "</think>") { // the reasoning ran out of max_new: close it and force the answer
				prompt += strings.TrimSpace(text) + v3ThinkClose + v3AnswerPrefix
				think = strings.TrimSpace(text)
				text, m, err = llm.Complete(ctx, prompt, maxNew, onPiece)
				run.LLMCalls++
				run.Metrics.GenTokens += m.GenTokens
				if err != nil {
					run.LatencyMs = float64(time.Since(t0).Milliseconds())
					return run, err
				}
				run.Text, run.Prompt, run.Forced, run.Think = v3AnswerPrefix+text, prompt, true, think
				break
			}
			think, text = splitReportThink(text, true)
		}
		calls := parseV3Calls(text)
		if force || len(calls) == 0 {
			run.Text, run.Prompt, run.Forced, run.Think = text, prompt, force, think
			break
		}
		run.Wanted += len(calls)
		if used >= maxCalls { // maxCalls == 0: never run a tool, answer directly
			run.Forced = true
			prompt += forceTail // adaptive: the refused round's reasoning and calls stay out of the prompt
			text, m, err = llm.Complete(ctx, prompt, maxNew, onPiece)
			run.LLMCalls++
			run.Metrics.GenTokens += m.GenTokens
			if err != nil {
				return run, err
			}
			run.Text, run.Prompt = v3AnswerPrefix+text, prompt
			break
		}
		if room := maxCalls - used; len(calls) > room {
			calls = calls[:room]
		}
		t := v3Turn{Calls: calls, Think: think}
		for _, c := range calls {
			res := `{"error": "tools unavailable"}`
			if tools != nil {
				res = tools.Exec(ctx, c.Name, c.Args())
			}
			t.Results = append(t.Results, res)
			run.Calls = append(run.Calls, c)
			run.Results = append(run.Results, res)
		}
		used += len(calls)
		turns = append(turns, t)
	}
	run.LatencyMs = float64(time.Since(t0).Milliseconds())
	return run, nil
}

// ---------------------------------------------------------------- backend wiring

// buildV3Input: the v3 input of an incident from its sensors, the agents' answers and the incident history.
func (r *Reasoner) buildV3Input(inc *Incident, calls []AgentCall) V3Input {
	in := V3Input{IncID: inc.ID, Mode: "early", WinH: "4", MemoryKnown: true}
	switch inc.RefineStage {
	case "1.5h":
		in.Mode = "refine-1.5h"
	case "3h":
		in.Mode = "refine-3h"
	}
	quality := map[string][2]string{}
	if r.eng != nil {
		_, sts, _ := r.eng.Snapshot()
		for _, st := range sts {
			quality[st.Node+"/"+st.Metric] = [2]string{st.Quality, st.QualityWhy}
		}
	}
	claimPrompt := reasonerProfile("reasoner_claimflags", "SCE_REASONER_CLAIMFLAGS") == "prompt"
	var nodes []string
	for i, s := range inc.Sensors {
		if s.End > in.End {
			in.End = s.End
		}
		if !s.Context && s.WinN > 0 {
			in.WinH = v3HoursStr(s.WinN)
		}
		if s.Role == "weather" && s.Metric == "temp" && len(s.Xs) > 0 && in.Outdoor == nil {
			in.Outdoor = &[3]string{strconv.FormatFloat(s.Xs[len(s.Xs)-1], 'f', 1, 64), s.Node, time.Unix(s.End, 0).In(IST).Format("15:04")}
		}
		vs := V3Sensor{Ref: s.Ref, Node: s.Node, Metric: s.Metric, Loc: s.Location, Role: s.Role, Flagged: !s.Context,
			Why: s.Why, Rule: [2]string{s.Rule.Pattern, s.Rule.Status}, Quality: "good"}
		if q, ok := quality[s.Node+"/"+s.Metric]; ok && q[0] != "" && q[0] != "good" {
			vs.Quality = q[0] + " (" + q[1] + ")"
			if q[0] == "stale" {
				vs.Stale = q[1]
			}
		}
		if i < len(calls) {
			c := calls[i]
			for _, l := range strings.Split(c.Prompt, "\n") {
				if strings.HasPrefix(l, "LIMITS:") || strings.HasPrefix(l, "TANK:") {
					vs.Head = append(vs.Head, strings.TrimSpace(l))
				}
			}
			if c.Parsed != nil && c.Valid {
				f := c.Parsed
				vs.Agent = &V3Agent{Pattern: f.Pattern, Status: f.Status, Cause: f.LikelyCause, Conf: f.Confidence, Obs: f.Observations}
				if claimPrompt {
					for _, cf := range c.ClaimFlags {
						vs.ClaimLines = append(vs.ClaimLines, cf.Claim+" -> "+cf.Fact)
					}
				}
			}
		}
		for _, e := range s.Evidence {
			vs.Ev = append(vs.Ev, [2]string{e.ID, e.Text})
		}
		if !hasEvidenceID(s.Evidence, "E9") {
			for _, l := range s.LongRange {
				vs.Ev = append(vs.Ev, [2]string{l.ID, l.Text})
			}
		}
		in.Sensors = append(in.Sensors, vs)
		nodes = append(nodes, s.Node)
	}
	for _, rv := range inc.Revisions {
		if rv.Stage == "provisional" {
			continue // owner 2026-11-27: the full reading is made as if the early look never happened
		}
		in.Recheck = append(in.Recheck, fmt.Sprintf("%s %s: %s", time.Unix(rv.SimEnd, 0).In(IST).Format("15:04"), rv.Severity, rv.Title))
	}
	in.Agree = agreeLines(inc.Sensors)
	in.Recovered = recoveredLines(inc.Sensors)
	in.Memory = r.memoryLines(inc.ID, nodes, 3)
	if strings.TrimSpace(inc.ApprovalNote) != "" {
		in.Notes = []string{inc.ApprovalNote}
	}
	return in
}

func hasEvidenceID(ev []Evidence, id string) bool {
	for _, e := range ev {
		if e.ID == id {
			return true
		}
	}
	return false
}

// memoryLines: deterministic pre-fetch of get_action_history (≤ n closed incidents on the same sensors, newest first).
func (r *Reasoner) memoryLines(self string, nodes []string, n int) []string {
	r.mu.RLock()
	defer r.mu.RUnlock()
	var out []string
	for i := len(r.incidents) - 1; i >= 0 && len(out) < n; i-- {
		p := r.incidents[i]
		if p.ID == self || p.Outcome == "" || p.SystemCheck {
			continue
		}
		hit := ""
		for _, s := range p.Sensors {
			if !s.Context && contains(nodes, s.Node) {
				hit = s.Node
			}
		}
		if hit == "" {
			continue
		}
		day := time.Unix(p.CreatedSim, 0).In(IST).Format("2006-01-02")
		line := fmt.Sprintf("%s %s %s on %s, closed: %s", day, p.ID, p.Title, hit, p.Outcome)
		if p.OutcomeNote != "" {
			line += " (" + trunc(p.OutcomeNote, 80) + ")"
		}
		out = append(out, line)
	}
	return out
}

// incidentTools: the read-only incident tools over the device's own data.
type incidentTools struct {
	r   *Reasoner
	inc *Incident
}

func (t incidentTools) Exec(ctx context.Context, name string, args map[string]any) string {
	str := func(k string) string { s, _ := args[k].(string); return s }
	enc := func(v any) string { b, _ := json.Marshal(v); return string(b) }
	switch name {
	case "related_context":
		return enc(map[string]any{"related": []any{}, "blocks": []string{}, "note": "every related sensor is already in the prompt"})
	case "get_action_history", "find_incidents":
		node, dom := str("node"), str("domain")
		t.r.mu.RLock()
		var items []map[string]any
		for i := len(t.r.incidents) - 1; i >= 0 && len(items) < 10; i-- {
			p := t.r.incidents[i]
			if p.ID == t.inc.ID || p.SystemCheck {
				continue
			}
			match := node == "" && dom == ""
			for _, s := range p.Sensors {
				match = match || (node != "" && s.Node == node) || (dom != "" && s.Role == dom)
			}
			if !match {
				continue
			}
			if name == "get_action_history" {
				if p.Outcome == "" && len(p.Steps) == 0 {
					continue
				}
				items = append(items, map[string]any{"id": fmt.Sprintf("H%d", len(items)+1),
					"text": fmt.Sprintf("%s %s: %s, outcome %s", time.Unix(p.CreatedSim, 0).In(IST).Format("2006-01-02"), p.ID, p.Title, p.Outcome)})
			} else {
				label := ""
				if p.Final != nil && p.Final.Parsed != nil {
					label = p.Final.Parsed.Label
				}
				items = append(items, map[string]any{"id": p.ID, "time": time.Unix(p.CreatedSim, 0).In(IST).Format("2006-01-02 15:04"),
					"title": p.Title, "severity": p.Severity, "label": label})
			}
		}
		t.r.mu.RUnlock()
		if items == nil {
			items = []map[string]any{}
		}
		return enc(map[string]any{"items": items, "coverage": map[string]any{"source": "device", "complete": true}})
	case "get_sensor_history":
		node, metric := str("node"), str("metric")
		if t.r.eng == nil || node == "" || metric == "" {
			return `{"error": "unknown sensor"}`
		}
		var end int64
		for _, s := range t.inc.Sensors {
			if s.End > end {
				end = s.End
			}
		}
		xs := t.r.eng.HistoryAt(node, metric, end, 288)
		if len(xs) == 0 {
			return enc(map[string]any{"summary": []any{}, "note": "no stored readings", "coverage": map[string]any{"source": "device", "complete": false}})
		}
		mn, mx, sum := xs[0], xs[0], 0.0
		for _, x := range xs {
			mn, mx, sum = math.Min(mn, x), math.Max(mx, x), sum+x
		}
		return enc(map[string]any{"summary": map[string]any{"points": len(xs), "min": mn, "max": mx, "mean": math.Round(sum/float64(len(xs))*100) / 100,
			"last": xs[len(xs)-1]}, "coverage": map[string]any{"source": "device", "complete": len(xs) >= 288}})
	}
	return enc(map[string]any{"error": "unknown tool " + name})
}

// reasonV3 replaces the synthesizer call for an incident (reasoner=v3). Returns the report call the operator
// sees: the gated reasoner answer, or the deterministic fallback when the gate rejects it or the engine fails.
func (r *Reasoner) reasonV3(ctx context.Context, inc *Incident, findings []AgentCall) *ReportCall {
	return r.reasonV3Fallback(ctx, inc, findings, nil)
}

// reasonV3Fallback: reasonV3 with the deterministic report to use when the reasoner fails or is rejected
// (nil = fallbackReport from the validated agent findings; the single-domain path passes isolatedReport).
func (r *Reasoner) reasonV3Fallback(ctx context.Context, inc *Incident, findings []AgentCall, fb func() *ReportCall) *ReportCall {
	in := r.buildV3Input(inc, findings)
	user := RenderV3User(in)
	if reasonerPromptV4() { // Phase 2 switch (reasoner_v4.go); default r3
		user = RenderV4User(in, r.buildV4Ctx(inc, in))
	}
	llm := reasonerLLM()
	if reasonerLLMHook != nil {
		llm = reasonerLLMHook
	}
	maxNew := 700
	if v, err := strconv.Atoi(reasonerProfile("reasoner_max_new", "SCE_REASONER_MAX_NEW")); err == nil && v > 0 {
		maxNew = v
	}
	maxCalls := reasonerMaxCalls(in.Mode)
	sink := r.tokenSink(inc, "final")
	var buf strings.Builder
	titled, sevd := false, false
	onPiece := func(p string) {
		sink(p)
		if titled && sevd {
			return
		}
		buf.WriteString(p)
		if t, ok := v3StreamTitle(buf.String()); ok && !titled { // title-first: shown while the rest is still decoding
			titled = true
			r.mu.Lock()
			inc.Title = cleanTitleRefs(t)
			r.mu.Unlock()
			r.log(inc, "Reasoner title: "+cleanTitleRefs(t))
		}
		if sv, ok := v3StreamSeverity(buf.String()); ok && !sevd {
			// the reasoner's severity (2nd key) replaces the rule's provisional one at once; it stays provisional
			// (SeverityFinal false) until the gate accepts the report (finaliseSeverity)
			sevd = true
			r.mu.Lock()
			if !inc.SeverityFinal {
				inc.Severity = sv
			}
			r.mu.Unlock()
			r.log(inc, "Reasoner severity (provisional): "+sv)
		}
	}
	// judge turns one generation into the report call; ok = the gate accepted it
	judge := func(run V3Run, err error) (*ReportCall, bool, V3Run) {
		inc.NPUCalls += run.LLMCalls
		rc := &ReportCall{Model: llm.Name(), LatencyMs: run.LatencyMs, Raw: run.Text, Prompt: run.Prompt, CallMetrics: run.Metrics, Think: run.Think}
		if err != nil {
			rc.Errors = []string{"reasoner engine: " + err.Error()}
			return rc, false, run
		}
		known := run.Prompt + "\n" + strings.Join(run.Results, "\n")
		parsed, errs, repairs := checkReportV3For(run.Text, known, weatherOnlyIncident(inc))
		rc.Errors, rc.Repairs = errs, repairs
		if parsed != nil && len(errs) == 0 {
			refs := make([]string, len(inc.Sensors))
			for i, s := range inc.Sensors {
				refs[i] = s.Ref
			}
			parsed.AgentChecks = mergeClaimFlags(parsed.AgentChecks, refs, findings)
			rep := parsed.toReport("device:" + llm.Name())
			if phFixReport(&rep, inc.Sensors) {
				rc.Repairs = append(rc.Repairs, "pH wording set to the readings: "+phDirWord(phDirection(inc.Sensors)))
			}
			for _, why := range contextFixReport(&rep, inc) { // reportfix.go: wording vs the incident's own readings
				rc.Repairs = append(rc.Repairs, why)
				r.log(inc, "Report guard: "+why)
			}
			if why := normalEventFix(&rep, inc, findings); why != "" { // night sweep 2026-11-27 #70
				rc.Repairs = append(rc.Repairs, why)
				r.log(inc, "Report guard: "+why)
			}
			if why := falseAgreeFix(&rep, inc); why != "" { // 2026-11-29 board INC-0015
				rc.Repairs = append(rc.Repairs, why)
				r.log(inc, "Report guard: "+why)
			}
			r.severityGuard(inc, &rep)
			r.faultGuard(inc, &rep, findings)
			rep.Escalation = v3Escalation(true, run.Wanted, maxCalls, run.Results, parsed.NeedsDeeper)
			rc.Parsed, rc.Valid = &rep, true
			r.log(inc, fmt.Sprintf("Reasoner v3 report in %.1fs (%d completion(s), %d tool call(s)%s), policy ok",
				run.LatencyMs/1000, run.LLMCalls, len(run.Calls), map[bool]string{true: ", answer forced at the cap", false: ""}[run.Forced]))
			return rc, true, run
		}
		return rc, false, run
	}
	run, err := runV3Loop(ctx, llm, incidentTools{r, inc}, user, maxCalls, maxNew, onPiece)
	rc, ok, run := judge(run, err)
	if ok {
		// cohesive coverage (coverage.go): every alerting sensor must be in the report; one retry, then the deterministic report
		miss := coverageMissing(inc, findings, rc.Parsed)
		if len(miss) == 0 {
			return rc
		}
		// sweep 2026-11-27 (INC-0015): the retry cost ~45 s on the board, still missed the sensor, and the sound AI
		// report was then replaced by the deterministic template. Keep the AI report and add one line per missing
		// alerting sensor instead (no extra NPU call). htpd_profile coverage_retry=1 restores the old retry.
		if htpdProfile()["coverage_retry"] != "1" && os.Getenv("SCE_COVERAGE_RETRY") != "1" {
			coverageAddLines(inc, findings, rc.Parsed)
			rc.Repairs = append(rc.Repairs, "coverage: added a line for "+coverageRefs(miss))
			r.log(inc, "Coverage check: the report does not mention "+coverageRefs(miss)+"; a line per missing sensor was added to the AI report")
			return rc
		}
		r.log(inc, "Coverage check: the report does not mention "+coverageRefs(miss)+"; reasoner asked once more")
		run2, err2 := runV3Loop(ctx, llm, incidentTools{r, inc}, user+coverageInstruction(miss), maxCalls, maxNew, r.tokenSink(inc, "final"))
		rc2, ok2, run2 := judge(run2, err2)
		if ok2 {
			if miss2 := coverageMissing(inc, findings, rc2.Parsed); len(miss2) == 0 {
				r.log(inc, "Coverage check: the retry covers every alerting sensor")
				return rc2
			}
			run = run2
		}
		r.log(inc, "Coverage check: still missing after the retry; deterministic report with a line per missing sensor")
		var d *ReportCall
		if fb != nil {
			d = fb()
		}
		if d == nil || d.Parsed == nil {
			d = fallbackReport(inc.Sensors, findings, rc)
		}
		if d != nil && d.Parsed != nil {
			d.Raw, d.Prompt, d.LatencyMs, d.CallMetrics = rc.Raw, rc.Prompt, rc.LatencyMs, rc.CallMetrics
			d.Valid = true
			d.Parsed.Source = "device:rules (reasoner report missed alerting sensors)"
			d.Parsed.Escalation = v3Escalation(false, run.Wanted, maxCalls, run.Results, false)
			coverageAddLines(inc, findings, d.Parsed)
			return d
		}
		return rc
	}
	rejected := strings.Join(rc.Errors, "; ")
	if fb != nil {
		if d := fb(); d != nil && d.Parsed != nil {
			d.Raw, d.Prompt, d.Errors, d.Repairs, d.LatencyMs, d.CallMetrics = rc.Raw, rc.Prompt, rc.Errors, rc.Repairs, rc.LatencyMs, rc.CallMetrics
			d.Think = rc.Think
			rc = d
		} else {
			rc = fallbackReport(inc.Sensors, findings, rc)
		}
	} else {
		rc = fallbackReport(inc.Sensors, findings, rc)
	}
	if rc.Parsed != nil {
		rc.Parsed.Source = "device:rules (reasoner output rejected)"
		rc.Parsed.Escalation = v3Escalation(false, run.Wanted, maxCalls, run.Results, false)
	}
	r.log(inc, "Reasoner v3 report rejected ("+rejected+"); report rebuilt from the validated agent findings")
	return rc
}

// ---------------------------------------------------------------- severity guard (owner, 2026-10-27)

// SeverityBasis: where the report's severity came from, shown to the operator and logged for training data.
type SeverityBasis struct {
	Rule     string `json:"rule"`            // worst rule severity of the flagged sensors (ruleSeverity)
	Reasoner string `json:"reasoner"`        // what the reasoner wrote
	Final    string `json:"final"`           // what the report carries
	Guard    string `json:"guard,omitempty"` // why Final differs from Reasoner
}

var v3CalmTitleRe = regexp.MustCompile(`(?i)\b(normal|no fault|nothing abnormal|all clear)\b`)
var v3FaultTitleRe = regexp.MustCompile(`(?i)\b(fault|faulty|broken|malfunction\w*|stuck|frozen|dead)\b`)

// severityGuard: LIGHT app-side guard against the one dangerous run-to-run flip seen on the board (INC-0362:
// warning <-> normal between identical runs). When the rules put a flagged sensor at warning or critical, the
// reasoner may not report "normal": the report is kept at warning. Everything else stays the reasoner's decision
// (warning vs critical, raises, sensor_fault, which is a diagnosis, not a downgrade). Every disagreement with the
// rule anchor is logged (timeline + agent.log "severity-disagreement" JSON) for later training data.
func (r *Reasoner) severityGuard(inc *Incident, rep *Report) {
	rule := ruleSeverity(inc.Sensors)
	b := &SeverityBasis{Rule: rule, Reasoner: rep.Severity, Final: rep.Severity}
	if what, ok := beyondCriticalNow(inc.Sensors); ok && (rep.Severity == "warning" || rep.Severity == "normal") {
		// night sweep 2026-11-27 #82 (owner): a reading beyond its card's critical limit is a hard fact; the incident
		// stays critical while it lasts. The AI's lower view is kept as the note on the severity basis + timeline.
		rep.Severity, b.Final = "critical", "critical"
		b.Guard = "a reading is beyond its critical limit (" + what + "): kept critical; the AI read it as " + sevWord(b.Reasoner)
		rep.Title = warnWordRe.ReplaceAllString(rep.Title, "critical")
		if v3CalmTitleRe.MatchString(rep.Title) {
			rep.Title = ""
		}
		if b.Reasoner == "normal" {
			calmStoryReplaced(rep, inc, what)
		}
		r.log(inc, "Severity guard: "+b.Guard)
	} else if peak, fault, ok := recoveredPeak(inc.Sensors); ok && rep.Severity == "critical" {
		// 2026-11-29 (board INC-0019): a one-off CO2 2170 ppm reading, back to 299 ppm when the report was written, was
		// reported as "CO2 2170 ppm over the critical limit". Nothing is beyond a limit now and every flagged sensor is
		// back inside its card: the incident is not critical any more. The rules' view (a fault sign or a warning) wins.
		to := "warning"
		if fault || rule == "sensor_fault" {
			to = "sensor_fault"
		}
		rep.Severity, b.Final = to, to
		b.Guard = "no reading is beyond a limit now (" + peak + "): not critical; the AI read it as critical"
		rep.Title = strings.ToUpper(peak[:1]) + peak[1:] + placeSuffix(rep.Title)
		if !strings.Contains(rep.Explanation, peak) {
			rep.Explanation = strings.TrimSpace("Over now: " + peak + ". " + rep.Explanation)
		}
		r.log(inc, "Severity guard: "+b.Guard)
	} else if trend, ok := trendOnlyWarning(inc.Sensors); ok && rep.Severity == "normal" && rule == "warning" {
		// owner 2026-11-20: the rules' warning is a trend inside the card limits and the AI judged normal: the AI wins
		b.Guard = "the rules warned only about a trend inside the limits (" + trend + "); the AI judged normal: kept normal"
		rep.Title = "Watching: " + trend + ", AI judged normal"
		r.log(inc, "Severity guard: "+b.Guard)
	} else if rep.Severity == "normal" && reportRank[rule] >= reportRank["warning"] {
		rep.Severity, b.Final = "warning", "warning"
		b.Guard = "the reasoner said normal, the rules say " + rule + ": kept at warning"
		if v3CalmTitleRe.MatchString(rep.Title) {
			rep.Title = "" // a "no fault" headline on a warning report: the findings title is used instead
		}
		r.log(inc, "Severity guard: "+b.Guard)
	}
	rep.SeverityBasis = b
	if b.Rule != b.Reasoner {
		j, _ := json.Marshal(map[string]any{"incident": inc.ID, "stage": inc.RefineStage, "rule": b.Rule, "reasoner": b.Reasoner,
			"final": b.Final, "label": rep.Label, "guard": b.Guard != ""})
		log.Printf("severity-disagreement %s", j)
	}
}

// trendOnlyWarning: true when every flagged sensor is normal or only a rule warning whose latest reading is inside its
// card's warning limits (a trend, not a crossing). Returns the first trend as words. A metric without limits, a critical
// or sensor_fault status, or a reading beyond a limit is not trend-only.
func trendOnlyWarning(sensors []SensorRef) (string, bool) {
	trend := ""
	for _, s := range sensors {
		if s.Context {
			continue
		}
		switch normSeverity(s.Rule.Status) {
		case "normal":
			continue
		case "warning":
		default:
			return "", false
		}
		m, ok := effectiveMetricOK(s.Role, s.Metric, s.Node)
		if !ok || !m.HasLimits || len(s.Xs) == 0 {
			return "", false
		}
		last := s.Xs[len(s.Xs)-1]
		beyond := valueCriticalM(m, last)
		if m.HasLoSide && last < m.WarnLo {
			beyond = true
		}
		switch m.Dir {
		case "high", "both":
			beyond = beyond || last >= m.Warn
		case "low":
			beyond = beyond || last < m.Warn
		}
		if beyond {
			return "", false
		}
		if trend == "" {
			t := strings.ReplaceAll(s.Rule.Pattern, "_", " ")
			if t == "" {
				t = "a trend"
			}
			trend = metricWord(s.Metric) + " " + t
		}
	}
	return trend, trend != ""
}

// faultGuard (owner 2026-11-19, reasoner p2 gate): the reasoner may report sensor_fault only with a second,
// independent line of evidence: the rules (range / glitch / erratic checks) or a domain agent must have called
// some flagged sensor of the incident a sensor_fault. A flat, step or plateau the reasoner alone reads as a
// fault (the gate's main error, and the "Sensor Fault when it clearly is not" incidents) is reported at the
// rules' level, at least warning, with the guard recorded on the severity basis and in the timeline.
func (r *Reasoner) faultGuard(inc *Incident, rep *Report, calls []AgentCall) {
	if rep.Severity != "sensor_fault" {
		return
	}
	for _, s := range inc.Sensors {
		if !s.Context && normSeverity(s.Rule.Status) == "sensor_fault" {
			return
		}
	}
	for _, c := range calls {
		if c.Valid && c.Parsed != nil && normSeverity(c.Parsed.Status) == "sensor_fault" {
			if doubt := agentFaultDoubt(inc, c); doubt != "" {
				r.log(inc, "Fault guard: "+doubt)
				continue
			}
			return
		}
	}
	to := ruleSeverity(inc.Sensors)
	if reportRank[to] < reportRank["warning"] || to == "sensor_fault" {
		to = "warning"
	}
	why := "the reasoner said sensor_fault without a second evidence (no rule or agent fault finding): reported as " + to + " for checking"
	rep.Severity = to
	if v3FaultTitleRe.MatchString(rep.Title) {
		rep.Title = "" // a "sensor fault" headline on a warning report: the findings title is used instead
	}
	if rep.Label == "sensor_fault" {
		rep.Label = "unknown"
	}
	if b := rep.SeverityBasis; b != nil {
		b.Final = to
		if b.Guard != "" {
			b.Guard += "; "
		}
		b.Guard += why
	}
	r.log(inc, "Fault guard: "+why)
	j, _ := json.Marshal(map[string]any{"incident": inc.ID, "stage": inc.RefineStage, "reasoner": "sensor_fault", "final": to, "guard": "fault"})
	log.Printf("severity-disagreement %s", j)
}

var warnWordRe = regexp.MustCompile(`(?i)\bwarning\b`)

// beyondCriticalNow (night sweep 2026-11-27 #82): the first flagged sensor whose latest reading is beyond its card's
// critical limit, as words ("PM2.5 134.7 ug/m3, critical limit 120"). A sensor the rules call a sensor fault, or a
// reading beyond the card's impossible bounds, is a data problem, not a critical event.
func beyondCriticalNow(ss []SensorRef) (string, bool) {
	for _, s := range ss {
		if s.Context || len(s.Xs) == 0 || normSeverity(s.Rule.Status) == "sensor_fault" {
			continue
		}
		last := s.Xs[len(s.Xs)-1]
		m, ok := effectiveMetricOK(s.Role, s.Metric, s.Node)
		if !ok || math.IsNaN(last) || !valueCriticalM(m, last) {
			continue
		}
		if (m.HasFaultHi && last > m.FaultHi) || (m.HasFaultLo && last < m.FaultLo) {
			continue
		}
		lim, _, _ := crossedLimit(m, last)
		return fmt.Sprintf("%s %s%s, critical limit %s", metricWord(s.Metric), valStr(m, last), unitSfx(m), lim), true
	}
	return "", false
}

// agentFaultDoubt (night sweep 2026-11-27 #57): agents over-call sensor_fault on fast real rises (pH 7.2 -> 9.6 and an
// AC-off heat-up, both "step_increase / sensor_fault 0.94" on the board). Such a vote is not a second line of evidence
// for the reasoner's sensor_fault unless the rules see a fault sign on that sensor or no other sensor agrees with the
// move. Returns why the vote is not counted ("" = it counts).
func agentFaultDoubt(inc *Incident, c AgentCall) string {
	p := normEnum(c.Parsed.Pattern)
	if p != "step_increase" && p != "step_decrease" && p != "exponential_increase" {
		return ""
	}
	var self *SensorRef
	for i := range inc.Sensors {
		if inc.Sensors[i].Ref == c.Ref {
			self = &inc.Sensors[i]
		}
	}
	if self == nil {
		return ""
	}
	switch {
	case normSeverity(self.Rule.Status) == "sensor_fault", self.Rule.Pattern == "flatline", self.Rule.Pattern == "erratic":
		return "" // the rules see a fault sign
	}
	if m, ok := effectiveMetricOK(self.Role, self.Metric, self.Node); ok && len(self.Xs) > 0 {
		last := self.Xs[len(self.Xs)-1]
		if (m.HasFaultHi && last > m.FaultHi) || (m.HasFaultLo && last < m.FaultLo) {
			return "" // impossible reading
		}
	}
	agree := ""
	for _, o := range inc.Sensors {
		if o.Ref == self.Ref || (o.Node == self.Node && o.Metric == self.Metric) {
			continue
		}
		near := o.Role == self.Role || (placeOf(o.Location) != "" && placeOf(o.Location) == placeOf(self.Location))
		if st := normSeverity(o.Rule.Status); near && (st == "warning" || st == "critical") {
			agree = o.Node + " " + o.Metric
			break
		}
	}
	if agree == "" {
		if a, b, ok := corroboratedRise(inc); ok && (strings.HasPrefix(a, self.Node+" ") || strings.HasPrefix(b, self.Node+" ")) {
			agree = a + " / " + b
		}
	}
	if agree == "" {
		return ""
	}
	return fmt.Sprintf("the %s agent's sensor_fault on a fast %s of %s is not counted (no rule fault sign; %s moved too)",
		strings.ReplaceAll(self.Role, "_", " "), strings.ReplaceAll(p, "_", " "), self.Metric, agree)
}

// v3Split: htpd v8x split decoding. The answer head (keys up to After) is decoded once, then each group of the
// remaining keys continues in its own parallel stream from a copy of the state (board A/B:
// proofs/2026-10-27_reasoner_fast RESULTS §6). htpd needs --reason-streams >= len(Groups) (reasonerStreams).
type v3Split struct {
	After  string
	Groups [][]string
}

func v3SplitGroups() *v3Split {
	switch reasonerProfile("reasoner_split", "SCE_REASONER_SPLIT") {
	case "3":
		return &v3Split{"causal_chain", [][]string{{"observations"},
			{"agent_checks", "affected_domains", "suspect_sensors", "evidence", "confidence"},
			{"checklist", "monitor_next", "needs_more_data", "needs_deeper", "explanation"}}}
	case "3r": // 2026-10-29: fork after label (title/severity/label decoded exactly as in "3"); root_cause + causal_chain
		// move into the lightest group, so ~45 fewer serial head steps while the longest group (checklist..) is unchanged
		return &v3Split{"label", [][]string{{"root_cause", "causal_chain", "agent_checks", "affected_domains", "suspect_sensors", "evidence", "confidence"},
			{"observations"},
			{"checklist", "monitor_next", "needs_more_data", "needs_deeper", "explanation"}}}
	case "6": // pp6 steps run on HMX at ~the cost of 3 rows; longest group = observations (2026-10-28 plan, board A/B pending)
		return &v3Split{"causal_chain", [][]string{{"observations"}, {"agent_checks"},
			{"affected_domains", "suspect_sensors", "evidence", "confidence"}, {"checklist"},
			{"monitor_next", "needs_more_data", "needs_deeper"}, {"explanation"}}}
	case "4":
		return &v3Split{"causal_chain", [][]string{{"observations"},
			{"agent_checks", "affected_domains", "suspect_sensors", "evidence", "confidence"}, {"checklist"},
			{"monitor_next", "needs_more_data", "needs_deeper", "explanation"}}}
	case "2":
		return &v3Split{"observations", [][]string{{"agent_checks", "affected_domains", "suspect_sensors", "evidence", "confidence"},
			{"checklist", "monitor_next", "needs_more_data", "needs_deeper", "explanation"}}}
	}
	return nil
}

// reasonerStreams: htpd --reason-streams for the split groups (1 = no split).
func reasonerStreams() int {
	if sp := v3SplitGroups(); sp != nil {
		if reasonerProfile("reasoner_pad", "SCE_REASONER_PAD") == "1" {
			return len(sp.Groups) + 1 // htpd v8x4 row padding: one spare sequence (HTPD_PAD_ROWS in the profile env)
		}
		return len(sp.Groups)
	}
	return 1
}

// weatherOnlyIncident: every flagged (alerting) sensor is a weather sensor; unflagged context sensors
// (power, indoor air, HVAC added for cross-domain context) do not count.
func weatherOnlyIncident(inc *Incident) bool {
	if inc == nil || len(inc.Roles) == 0 {
		return false
	}
	for _, r := range inc.Roles {
		if r != "weather" {
			return false
		}
	}
	return true
}
