/* Demo event sheet (eval 2026-12-02). Hidden: long-press the "Smart City Edge" title for 1.2 s.
 * Each event posts critical readings for a real sensor to /api/ingest (same origin, on-device loopback: no token,
 * no laptop). The readings take the normal device path: data quality -> rules -> critical fast path (2 critical
 * 5-min readings) -> incident -> domain agent + reasoner on the NPU. Nothing is faked downstream.
 * While an event is armed, the page keeps posting (every 60 s) so the sensor stays critical across buckets, and a
 * visible "DEMO EVENT" pill marks it as injected. State survives page reloads (localStorage). Auto-stop after 20 min. */
(function () {
  'use strict';
  var EVENTS = [
    { id: 'co2', title: 'Air · CO₂ 2000 ppm', where: 'KH building, level 03 room · main demo', domain: 'Air quality',
      sensors: [{ node: 'SR-AQ-KH03-03', metric: 'co2', value: 2000, jit: 25 }] },
    { id: 'dust', title: 'Outdoor dust · PM2.5 + PM10', where: 'KN outdoor air station · backup', domain: 'Air quality',
      sensors: [{ node: 'AQ-KN00-00', metric: 'pm25', value: 185, jit: 4 },
                { node: 'AQ-KN00-00', metric: 'pm10', value: 330, jit: 6 }] }
  ];
  var KEY = 'sce_demo_event_v1', MAX_MS = 20 * 60 * 1000, EVERY_MS = 60 * 1000;
  var timer = null, pill = null, sheet = null;

  function load() { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { return null; } }
  function save(s) { try { s ? localStorage.setItem(KEY, JSON.stringify(s)) : localStorage.removeItem(KEY); } catch (e) {} }
  function ev(id) { for (var i = 0; i < EVENTS.length; i++) if (EVENTS[i].id === id) return EVENTS[i]; return null; }

  // readings from now to now+270 s (inside the board's 5-min clock tolerance): covers this bucket and usually the next
  function post(e) {
    var now = Date.now() / 1000, rs = [];
    e.sensors.forEach(function (s) {
      for (var k = 0; k < 10; k++) {
        var v = s.value + (Math.random() * 2 - 1) * s.jit; // small noise: a constant value would read as a stuck sensor
        rs.push({ node: s.node, metric: s.metric, value: Math.round(v * 100) / 100, ts: now + k * 30 + Math.random() });
      }
    });
    return fetch('/api/ingest', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ readings: rs }) }).then(function (r) { return r.ok; }).catch(function () { return false; });
  }

  function tick() {
    var s = load();
    if (!s) return stop();
    if (Date.now() - s.at > MAX_MS) return stop();
    var e = ev(s.id);
    if (!e) return stop();
    post(e).then(function (ok) { s.posts = (s.posts || 0) + (ok ? 1 : 0); s.fail = ok ? 0 : (s.fail || 0) + 1; save(s); paint(); });
  }

  function start(id) {
    save({ id: id, at: Date.now(), posts: 0 });
    if (timer) clearInterval(timer);
    tick();
    timer = setInterval(tick, EVERY_MS);
    paint();
    if (navigator.vibrate) navigator.vibrate(60);
  }
  function stop() {
    if (timer) clearInterval(timer);
    timer = null;
    save(null);
    paint();
  }

  function css() {
    var st = document.createElement('style');
    st.textContent =
      '#demo-pill{position:fixed;left:50%;bottom:92px;white-space:nowrap;max-width:94vw;overflow:hidden;text-overflow:ellipsis;transform:translateX(-50%);z-index:9998;display:flex;gap:8px;align-items:center;' +
      'padding:7px 14px;border-radius:999px;background:#2a1208;border:1px solid #ff4b26;color:#ffb199;font:600 11.5px/1.2 var(--font,system-ui);' +
      'box-shadow:0 6px 24px rgba(0,0,0,.45);letter-spacing:.02em}' +
      '#demo-pill i{width:8px;height:8px;border-radius:50%;background:#ff4b26;animation:dpulse 1.2s infinite}' +
      '@keyframes dpulse{50%{opacity:.25}}' +
      '#demo-sheet{position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,.55);display:flex;align-items:flex-end;justify-content:center}' +
      '#demo-sheet .in{width:min(560px,100%);background:var(--card,#161412);color:var(--tx,#f5efe9);border-radius:20px 20px 0 0;padding:18px 16px 22px;' +
      'font:15px/1.35 var(--font,system-ui)}' +
      '#demo-sheet h3{margin:0 0 4px;font-size:17px}#demo-sheet p{margin:0 0 14px;opacity:.7;font-size:13px}' +
      '#demo-sheet button{display:block;width:100%;text-align:left;margin:8px 0;padding:13px 14px;border-radius:14px;border:1px solid rgba(255,236,214,.13);' +
      'background:var(--card2,#1e1b19);color:inherit;font:inherit}' +
      '#demo-sheet button b{display:block;font-size:15.5px}#demo-sheet button small{opacity:.65}' +
      '#demo-sheet button.stop{border-color:#ff4b26;color:#ff6a46}#demo-sheet button.x{text-align:center;opacity:.7}';
    document.head.appendChild(st);
  }

  function paint() {
    var s = load();
    if (!s) { if (pill) { pill.remove(); pill = null; } return; }
    var e = ev(s.id);
    if (!pill) { pill = document.createElement('div'); pill.id = 'demo-pill'; document.body.appendChild(pill); }
    var mins = Math.floor((Date.now() - s.at) / 60000);
    pill.innerHTML = '<i></i>DEMO EVENT · injected · ' + (e ? e.title : s.id) + ' · ' + mins + ' min' + (s.fail > 1 ? ' · board not answering' : '');
  }

  function open() {
    if (sheet) return;
    var s = load();
    sheet = document.createElement('div');
    sheet.id = 'demo-sheet';
    var h = '<div class="in"><h3>Demo event</h3><p>Critical readings go into the real pipeline on this device. The incident opens via the ' +
      'critical fast path (2 five-minute readings), then the agents and the reasoner write the report.</p>';
    EVENTS.forEach(function (e) { h += '<button data-id="' + e.id + '"><b>' + e.title + '</b><small>' + e.where + ' · ' + e.domain + '</small></button>'; });
    if (s) h += '<button class="stop" data-id="stop"><b>Stop the event</b><small>readings go back to the live feed</small></button>';
    h += '<button class="x" data-id="close">Close</button></div>';
    sheet.innerHTML = h;
    sheet.addEventListener('click', function (x) {
      var b = x.target.closest('button');
      if (x.target === sheet || (b && b.dataset.id === 'close')) return close();
      if (!b) return;
      if (b.dataset.id === 'stop') stop(); else start(b.dataset.id);
      close();
    });
    document.body.appendChild(sheet);
  }
  function close() { if (sheet) { sheet.remove(); sheet = null; } }

  function hook() {
    var el = document.querySelector('.brand');
    if (!el) return;
    var t = null;
    var down = function () { t = setTimeout(function () { t = null; open(); }, 1200); };
    var up = function () { if (t) { clearTimeout(t); t = null; } };
    el.addEventListener('touchstart', down, { passive: true });
    el.addEventListener('mousedown', down);
    ['touchend', 'touchcancel', 'touchmove', 'mouseup', 'mouseleave'].forEach(function (n) { el.addEventListener(n, up, { passive: true }); });
    el.addEventListener('contextmenu', function (x) { x.preventDefault(); });
  }

  function init() {
    css();
    hook();
    var s = load();
    if (s) { tick(); timer = setInterval(tick, EVERY_MS); }
    setInterval(paint, 30000);
    paint();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
