"""capture.py: screenshots + API snapshots of the board app during the feeder5 scenario (site revamp, 2026-11-28).
Every 5 min: live, incidents, newest incident sheet, history, map (+ sensors, chat at set minutes). Stops on STOP_CAPTURE."""
import json, os, subprocess, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ADB = r"C:\Users\hp\Desktop\qidk\Code\platform-tools\adb.exe"
B = "http://127.0.0.1:8000"
NODE_CDP = os.path.join(HERE, "cdp.js")
T0 = time.time()

def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k).stdout

def ws_url(want="/"):
    sh(ADB, "shell", "input keyevent KEYCODE_WAKEUP; am start -n com.iiith.smartcityedge/.MainActivity >/dev/null 2>&1")
    time.sleep(1)
    sock = [l for l in sh(ADB, "shell", "cat /proc/net/unix").split() if "webview_devtools_remote_" in l]
    if not sock: return None
    s = sorted(set(x.split("@")[-1] for x in sock))[-1]
    subprocess.run([ADB, "forward", "tcp:9229", "localabstract:" + s], capture_output=True)
    try:
        pages = json.load(urllib.request.urlopen("http://127.0.0.1:9229/json", timeout=5))
    except Exception:
        return None
    pages = [p for p in pages if p.get("type") == "page" and "sw.js" not in p["url"]]
    return pages[0]["webSocketDebuggerUrl"] if pages else None

def js(expr):
    w = ws_url()
    if not w: return None
    return sh("node", NODE_CDP, w, expr, timeout=30)

def shot(name):
    sh(ADB, "shell", "input keyevent KEYCODE_WAKEUP")
    with open(os.path.join(HERE, "shots", name + ".png"), "wb") as f:
        f.write(subprocess.run([ADB, "exec-out", "screencap", "-p"], capture_output=True).stdout)

def get(p):
    try:
        return json.load(urllib.request.urlopen(B + p, timeout=15))
    except Exception as e:
        return {"error": str(e)}

def save(name, obj):
    json.dump(obj, open(os.path.join(HERE, "api", name + ".json"), "w", encoding="utf-8"), indent=1)

def go(url_or_hash, wait=4):
    if url_or_hash.startswith("/"):
        js("location.href='" + url_or_hash + "'; 'ok'")
    else:
        js("if(location.pathname!=='/'){location.href='/'+'" + url_or_hash + "'} else {location.hash='" + url_or_hash + "'}; 'ok'")
    time.sleep(wait)
    js("window.scrollTo(0,0); 'ok'"); time.sleep(0.5)

CHAT_Q = {20: "Which readings are critical right now?", 40: "Is the water pH problem a sensor fault or real?",
          55: "What is the temperature in KH level 3?", 70: "What is an early look and can I trust it?"}

i = 0
while not os.path.exists(os.path.join(HERE, "STOP_CAPTURE")):
    m = int((time.time() - T0) / 60)
    tag = "m%02d" % m
    sh(ADB, "shell", "input keyevent KEYCODE_WAKEUP")
    js("try{document.querySelectorAll('.sheet .x, [aria-label^=Close]').forEach(b=>b.click())}catch(e){}; 'ok'")
    go("#live", 5); shot(tag + "_live")
    js("window.scrollBy(0, 1400); 'ok'"); time.sleep(1); shot(tag + "_live2")
    go("#incidents", 4); shot(tag + "_incidents")
    incs = get("/api/incidents")
    if isinstance(incs, list) and incs:
        newest = sorted(incs, key=lambda x: x.get("created_unix", 0))[-1]["id"]
        go("#incident/" + newest, 5); shot(tag + "_inc_" + newest)
        js("var s=document.querySelector('.sheet .body, .sheet');if(s)s.scrollTop=1200; 'ok'"); time.sleep(1); shot(tag + "_inc_" + newest + "_b")
    if i % 2 == 0:
        go("#history", 5); shot(tag + "_history")
        go("#map", 5); shot(tag + "_map")
        go("#sensors", 4); shot(tag + "_sensors")
    for qm, q in CHAT_Q.items():
        if m >= qm and not os.path.exists(os.path.join(HERE, "shots", "chat_%02d.done" % qm)):
            go("/chat/", 5)
            js("var q=document.querySelector('#q, textarea');q.value=" + json.dumps(q) + ";q.dispatchEvent(new Event('input'));(window.ask?window.ask(q.value):document.querySelector('#send, button[type=submit]').click()); 'ok'")
            time.sleep(20); shot("chat_%02d" % qm)
            open(os.path.join(HERE, "shots", "chat_%02d.done" % qm), "w").close()
            go("/", 4)
    save(tag + "_status", get("/api/status")); save(tag + "_incidents", incs)
    i += 1
    while time.time() - T0 < (m + 5) * 60 and not os.path.exists(os.path.join(HERE, "STOP_CAPTURE")):
        time.sleep(10)
# end: full artifacts
incs = get("/api/incidents?all=1")
save("end_incidents", incs)
for x in incs if isinstance(incs, list) else []:
    save("inc_" + x["id"], get("/api/incidents/" + x["id"]))
for p, n in (("/api/site", "site"), ("/api/topology", "topology"), ("/api/history?days=1", "history_1d"), ("/api/health", "health"),
             ("/api/chat/sessions", "chat_sessions"), ("/api/prod/status", "prod_status")):
    save(n, get(p))
print("capture done")
