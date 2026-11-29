package main

// edge-agent: standalone smart-city monitor for the Qualcomm QIDK.
// Runs on the device as a native linux/arm64 binary (started via adb as the shell user), polls the
// live sensors (dashboard sliders / real devices), computes live statistics, gates anomalies and reasons over them in Mode 1/2/3 with
// Llama 3.2 3B on the Hexagon NPU through Qualcomm Genie. Serves the PWA dashboard on :8000.

import (
	"flag"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"
)

func main() {
	exe, _ := os.Executable()
	defDir := filepath.Dir(exe)
	dir := flag.String("dir", defDir, "app directory (contains data/, web/, state/)")
	port := flag.String("addr", "0.0.0.0:8000", "listen address")
	runtime := flag.String("genie", "/data/local/tmp/genie_bundle", "Genie runtime + base model bundle dir")
	mock := flag.Bool("mock", false, "development only: fake LLM responses (never on device)")
	mode := flag.Int("mode", 3, "initial reasoning mode 1|2|3")
	speed := flag.Int("speed", 1, "readings (5-minute buckets) taken per poll")
	poll := flag.Int("poll-ms", 2000, "poll interval in ms")
	clockUnix := flag.Int64("clock-unix", 0, "correct wall clock: current unix time (device clocks can be wrong)")
	fogAddr := flag.String("fog-addr", "", "laptop/fog box only: also serve the fog side (/v1/tool, /v1/status, /v1/ingest) on this address")
	flag.Parse()
	if *clockUnix > 0 {
		clockOffset = time.Unix(*clockUnix, 0).Sub(time.Now())
		if !needClockFix() {
			log.Printf("device clock already synced (%s), ignoring --clock-unix offset of %s", time.Now().Format(time.RFC3339), clockOffset.Round(time.Second))
			clockOffset = 0
		} else {
			log.Printf("clock corrected by %s", clockOffset.Round(time.Second))
		}
	}

	setNetClockDir(*dir)
	initThermal()
	initAgentVersion(*dir) // v1 (default) or v2 agent: agentversion.go
	eng, err := NewEngine(*dir)
	if err != nil {
		log.Fatalf("engine: %v", err)
	}
	eng.Speed, eng.PollMs = *speed, *poll
	genie := NewGenieRunner(*runtime, *dir, *mock)
	// persistent Genie dialog (genieclient.go): pays model init once instead of on every call;
	// absent or failed, every call falls back to the per-call CLI exactly as before
	htpdWorkDir = *dir
	if htpdEnabled() {
		superviseHtpd(genie, *dir) // batched NPU engine; genied stays stopped (HANDBOOK 2.37)
	} else {
		superviseDaemon(genie, *dir)
	}
	hub := NewHub()
	rsn := NewReasoner(genie, eng, *dir, hub.Publish)
	eng.OnBatchOpen = rsn.PrefetchAgent // prefetch.go (htpd_profile agent_prefetch=shadow|1)
	rsn.Mode = *mode
	health := NewHealthTracker()
	eng.onEvent = rsn.HandleCandidates
	eng.onRise = rsn.HandleRises
	eng.onTick = func(sim int64) {
		rsn.RefineTick(sim) // re-analyses due at 1.5 h / 3 h of sensor time (refine.go)
		hub.Publish("tick", map[string]any{"sim_time": sim, "sim_time_ist": time.Unix(sim, 0).In(IST).Format("Mon 02 Jan 15:04"), "npu": genie.Status()})
		// push live sensor values to the dashboard (no polling needed)
		_, states, _ := eng.Snapshot()
		rsn.WorkflowTick(sim, states) // approval lifecycle timers + live return to normal (workflow.go)
		live := make([]map[string]any, 0, len(states))
		for _, st := range states {
			live = append(live, map[string]any{"node": st.Node, "metric": st.Metric, "role": st.Role, "last": st.Last,
				"sma_1h": st.SMA1h, "ema_1h": st.EMA1h, "slope_per_h": st.SlopePerH, "pattern": st.Pattern,
				"status": st.Status, "injected": st.Injected, "data_ok": st.DataOK, "updated": st.Updated,
				"abnormal_for": st.AbnormalFor, "abnormal_in_window": st.AbnormalInWindow, "abnormal_of_window": trigRules().AbnormalOfWindow, "reported": st.Reported, "persist_readings": trigRules().PersistReadings,
				"quality": st.Quality, "quality_reason": st.QualityWhy, "maint_until": st.MaintUntil,
				"snoozed": st.Snoozed, "snooze_until": st.SnoozeUntil, "snooze_reason": st.SnoozeWhy,
				"warming_up": st.WarmingUp, "warming_min_left": st.WarmMinLeft})
		}
		hub.Publish("live", map[string]any{"sim_time": sim, "sensors": live})
		// per-domain health tiles (domainhealth.go): pushed only when something on them changed
		if hv, changed := health.Update(eng, rsn); changed {
			hub.Publish("health", hv)
		}
	}
	safeGo("tick loop", func() {
		for {
			eng.mu.RLock()
			ms := eng.PollMs
			eng.mu.RUnlock()
			time.Sleep(time.Duration(ms) * time.Millisecond)
			safeIter("tick", eng.Tick) // a panic costs one tick, not the loop
		}
	})
	rsn.StartWatchdog()
	if b := recordBoot(*dir); b.PrevUptimeS > 0 { // state/boots.jsonl (polish_engine.go)
		log.Printf("boot recorded: previous run lasted about %d min", b.PrevUptimeS/60)
	}
	eng.StartStateSaver(*dir) // bank + episode flags every 5 min, restored after a restart if < 2 h old
	rsn.StartRerunFailed()    // interrupted incidents are re-run once the first readings are in
	rsn.RestorePending()      // alerts that were waiting for the NPU when the board went down (pendingq.go)
	srv := &Server{eng: eng, rsn: rsn, genie: genie, hub: hub, health: health, dir: *dir, start: time.Now()}
	srv.StartHousekeeping()    // hourly file rotation + disk alarm (hardening.go)
	srv.StartResourceHistory() // RSS / memory / temperatures every minute (resources.go, night sweep 2026-11-27 #87)
	log.Printf("edge-agent: %d live sensors (sliders / %s), clock from %s, agent model: %s (available=%v, agent %s), listening on %s",
		len(eng.states), "/api/ingest", eng.Meta.StartIST, genie.AgentModel().Name, genie.AgentModel().Available, agentVer, *port)
	// header and idle timeouts stop slow or abandoned clients holding connections open; no write
	// timeout, because /api/events is a long-lived stream
	clockSync.onSynced = rsn.restampClock
	// (started before startProd, so the fog uploader's first post finds it listening)
	// 2026-11-28 owner: the fog runs on the QIDK itself (no laptop, no USB): htpd_profile fog_serve=127.0.0.1:8092
	// starts it inside this process; loopback only, so nothing outside the board can post rows
	if *fogAddr == "" {
		if a := profStr("fog_serve"); a != "" {
			if h, _, err := net.SplitHostPort(a); err == nil && (h == "127.0.0.1" || h == "localhost" || h == "::1") {
				*fogAddr = a
			} else {
				log.Printf("fog: fog_serve=%q ignored (only a loopback address is allowed on the board)", a)
			}
		}
	}
	if *fogAddr != "" {
		safeGo("fog server", func() { serveFog(*fogAddr, rsn, *dir) })
	}
	startPhase1(srv) // campus API input, daily summary (phase1.go)
	startProd(srv)   // production features (prod.go): each off unless its htpd_profile key is set
	// 2026-11-28: save the engine state on a normal stop (app stop, deploy) so a restart loses nothing; the 5-min saver
	// still covers a crash or power cut
	sigc := make(chan os.Signal, 1)
	signal.Notify(sigc, syscall.SIGTERM, syscall.SIGINT)
	go func() {
		s := <-sigc
		if err := eng.SaveState(*dir); err != nil {
			log.Printf("edge-agent: %v: engine state save failed: %v", s, err)
		} else {
			log.Printf("edge-agent: %v: engine state saved", s)
		}
		os.Exit(0)
	}()
	hsrv := &http.Server{Addr: *port, Handler: srv.routes(), ReadHeaderTimeout: 10 * time.Second,
		IdleTimeout: 120 * time.Second, MaxHeaderBytes: 64 << 10}
	log.Fatal(hsrv.ListenAndServe())
}
