// Production section (stream P). One view per ctx.sub: architecture, features, reliability, roadmap, decisions.
// Data: data/site/production_*.json (collector build/collect/site_production.py). Every number carries a source chip.
export default async function mount(ctx) {
  const { root, ui, h, data, sub } = ctx;
  const tabs = ui.SECTIONS.production;
  ui.subtabs(root, tabs, sub);
  const tab = tabs.find((t) => t.id === sub) || tabs[0];
  const body = root.querySelector('[data-slot="body"]');
  const cleanups = [];
  const load = (n) => data.json(`site/production_${n}.json`);
  const fileChip = (n) => ui.proof([`Website/data/site/production_${n}.json`], 'Website/build/collect/site_production.py');
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const views = { architecture, features, reliability, roadmap, decisions };
  try {
    await views[tab.id](body);
  } catch (e) {
    console.error('[production] ' + tab.id + ': ' + (e && e.message));
    body.replaceChildren(ui.callout('bad', 'This view could not load its data: ' + (e && e.message)));
  }
  cleanups.push(ui.reveal(body.querySelectorAll('.reveal-me')));
  return () => cleanups.forEach((f) => { try { f(); } catch (_) { /* ignore */ } });

  /* ---------------- shared bits ---------------- */
  function searchBox(placeholder, oninput) {
    const inp = h('input.pd-search__in', { type: 'search', placeholder, 'aria-label': placeholder, autocomplete: 'off' });
    inp.addEventListener('input', () => oninput(inp.value.trim().toLowerCase()));
    return h('label.pd-search', null, h('span.pd-search__icon', { 'aria-hidden': 'true' }), inp);
  }
  function pills(options, active, onpick, label) {
    const wrap = h('div.pd-pills', { role: 'group', 'aria-label': label });
    const btns = options.map((o) => h('button.pd-pill', {
      type: 'button', 'aria-pressed': String(o.id === active), style: o.color ? `--pc:${o.color}` : null,
      onclick: () => { btns.forEach((b) => b.setAttribute('aria-pressed', String(b === btn(o.id)))); onpick(o.id); },
      'data-id': o.id,
    }, o.color ? h('i', { 'aria-hidden': 'true' }) : null, o.label, o.count != null ? h('span.pd-pill__n', { text: String(o.count) }) : null));
    function btn(id) { return btns.find((b) => b.dataset.id === id); }
    wrap.append(...btns);
    return wrap;
  }

  /* ---------------- Architecture ---------------- */
  async function architecture(el) {
    const arch = await load('architecture');
    const comps = Object.fromEntries(arch.components.map((c) => [c.id, c]));
    const SHORT = { sensors: 'Sensors', campus_api: 'Campus API', mqtt: 'MQTT', ingest: '/api/ingest', dq: 'Data quality', engine: 'Engine 5-min',
      rules: 'Rules', gate: 'Gate', split: 'Batch split', agents: 'Domain agents', ctx_agents: 'Context agents', reasoner: 'Reasoner',
      policy: 'Policy gate', incident: 'Incident', alerts: 'Alerts', fog: 'Fog', ui: 'Dashboard', android: 'Notify', chat: 'Chat + voice', supabase: 'Supabase' };
    const LANES = [
      { id: 'in', label: 'Input', sub: 'campus feed', color: 'var(--dom-water)' },
      { id: 'cpu', label: 'Board CPU', sub: 'Go edge-agent', color: 'var(--accent)' },
      { id: 'npu', label: 'Hexagon NPU', sub: 'htpd', color: 'var(--t-hardware)' },
      { id: 'out', label: 'App + cloud', sub: 'APK, Supabase', color: 'var(--good)' },
    ];
    const laneOf = (c) => {
      const L = c.layer || '';
      if (L === 'input') return 'in';
      if (L.includes('NPU')) return 'npu';
      if (L === 'APK' || L === 'cloud' || L.includes('APK')) return 'out';
      return 'cpu';
    };
    // row = order along the flow (hand-placed so no edge crosses a node)
    const ROW = { sensors: 0, campus_api: 1, mqtt: 2, dq: 2, ingest: 3, engine: 3, rules: 4, gate: 5, split: 6, ctx_agents: 7, agents: 7,
      reasoner: 8, policy: 9, incident: 10, android: 10, alerts: 11, ui: 11, fog: 12, chat: 12, supabase: 13 };
    let nextRow = 14;
    for (const c of arch.components) if (ROW[c.id] == null) ROW[c.id] = nextRow++;
    const nRows = Math.max(...Object.values(ROW)) + 1;
    const laneIdx = (id) => LANES.findIndex((l) => l.id === laneOf(comps[id] || { layer: '' }));

    const HW = {
      npu: ['AI accelerator', 'Models', 'htpd memory', 'Thermals per AI run', 'Thermal limits'],
      agents: ['Agent call'], reasoner: ['Reasoner report'],
      cpu: ['edge-agent memory', 'Free RAM under load', 'API under load'],
    };
    const hwFor = (id) => {
      const keys = ['Board', ...(HW[laneOf(comps[id])] || []), ...(HW[id] || [])];
      return arch.hardware.filter((x) => keys.includes(x.k));
    };

    // layout
    const hero = h('div.pd-arch');
    const stage = h('div.pd-arch__stage');
    const panel = h('aside.pd-arch__panel', { 'aria-live': 'polite' });
    const caption = h('p.pd-arch__cap', { 'aria-live': 'polite' });
    let playing = null;
    const playBtn = h('button.btn.pd-play', { type: 'button', onclick: () => (playing ? stopPlay() : startPlay()) }, h('span', { text: 'Follow one reading' }));
    const tools = h('div.pd-arch__tools', null, playBtn, caption);
    hero.append(h('div.pd-arch__main', null, tools, stage), panel);

    el.append(
      h('section.sec', null,
        ui.secHead('Architecture', arch.meta.title, arch.meta.claim),
        hero,
        h('p.pd-hint', null, 'Tap a box to see what it does and the hardware it runs on. ', fileChip('architecture'))),
      h('section.sec', null,
        ui.secHead('Hardware', 'One board, measured under load', 'Numbers from the night sweep on the QIDK. Each line links to its source.'),
        h('div.pd-hw', null, arch.hardware.map((x) => h('div.pd-hw__row.reveal-me', null,
          h('span.pd-hw__k', { text: x.k }), h('span.pd-hw__v', { text: x.v }), ui.proof(x.src))))),
      h('section.sec', null,
        ui.secHead('Flow', 'The 20 steps, in order', null),
        h('ol.pd-steps', null, arch.items.map((s) => h('li.pd-steps__li', { 'data-step': s.step },
          h('span.pd-steps__n', { text: String(s.step).padStart(2, '0') }),
          h('span.pd-steps__fromto', null, h('b', { text: SHORT[s.from] || s.from }), ' → ', h('b', { text: SHORT[s.to] || s.to })),
          h('span.pd-steps__l', { text: s.label }),
          ui.proof(s.src))))));

    let selected = 'gate';
    let orient = null;
    const svgNS = 'http://www.w3.org/2000/svg';
    const S = (tag, attrs = {}, ...kids) => { const e = document.createElementNS(svgNS, tag); for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, v); kids.forEach((k) => k && e.append(k)); return e; };
    let nodeEls = {}, edgeEls = [];

    function draw() {
      const wide = stage.clientWidth >= 900;
      const o = wide ? 'h' : 'v';
      if (o === orient && stage.firstChild) return;
      orient = o;
      // geometry: along = flow axis, across = lane axis
      const G = wide
        ? { laneHead: 112, laneSize: 92, step: 76, nodeA: 68, nodeX: 50, pad: 12, font: 11.5 }
        : { laneHead: 40, laneSize: 92, step: 58, nodeA: 46, nodeX: 82, pad: 8, font: 12 };
      const W = wide ? G.laneHead + nRows * G.step + G.pad : LANES.length * G.laneSize + 2 * G.pad;
      const H = wide ? LANES.length * G.laneSize + 2 * G.pad : G.laneHead + nRows * G.step + G.pad;
      const pos = (id) => {
        const li = laneIdx(id), r = ROW[id];
        const along = G.laneHead + r * G.step + G.step / 2;
        const across = G.pad + li * G.laneSize + G.laneSize / 2;
        return wide ? { x: along, y: across, w: G.nodeA, h: G.nodeX } : { x: across, y: along, w: G.nodeX, h: G.nodeA };
      };
      const svg = S('svg', { viewBox: `0 0 ${W} ${H}`, class: 'pd-flow pd-flow--' + o, role: 'group', 'aria-label': 'Data flow diagram: ' + arch.meta.claim });
      svg.append(S('defs', {}, S('marker', { id: 'pdArrow', viewBox: '0 0 10 10', refX: '9', refY: '5', markerWidth: '6', markerHeight: '6', orient: 'auto-start-reverse' },
        S('path', { d: 'M0 0 L10 5 L0 10 z', class: 'pd-flow__arrow' }))));
      // lanes
      LANES.forEach((l, i) => {
        const a = G.pad + i * G.laneSize;
        const r = wide ? S('rect', { x: 4, y: a + 3, width: W - 8, height: G.laneSize - 6, rx: 16 }) : S('rect', { x: a + 3, y: 4, width: G.laneSize - 6, height: H - 8, rx: 16 });
        r.setAttribute('class', 'pd-flow__lane');
        r.style.setProperty('--lc', l.color);
        svg.append(r);
        const t = wide
          ? S('text', { x: 18, y: a + G.laneSize / 2 - 4, class: 'pd-flow__lanet' })
          : S('text', { x: a + G.laneSize / 2, y: 22, 'text-anchor': 'middle', class: 'pd-flow__lanet' });
        t.style.setProperty('--lc', l.color);
        t.append(S('tspan', {}, document.createTextNode(l.label)));
        if (wide) t.append(S('tspan', { x: 18, dy: 15, class: 'pd-flow__lanes' }, document.createTextNode(l.sub)));
        svg.append(t);
      });
      // edges
      const eg = S('g', { class: 'pd-flow__edges' });
      edgeEls = arch.items.map((s) => {
        const a = pos(s.from), b = pos(s.to);
        const same = laneIdx(s.from) === laneIdx(s.to);
        let d;
        if (same) {
          const skip = Math.abs(ROW[s.to] - ROW[s.from]) > 1;
          if (wide) {
            const x1 = a.x + a.w / 2, x2 = b.x - b.w / 2;
            d = skip ? `M${a.x} ${a.y - a.h / 2} C${a.x} ${a.y - a.h / 2 - 26} ${b.x} ${b.y - b.h / 2 - 26} ${b.x} ${b.y - b.h / 2}` : `M${x1} ${a.y} L${x2} ${b.y}`;
          } else {
            const y1 = a.y + a.h / 2, y2 = b.y - b.h / 2;
            d = skip ? `M${a.x - a.w / 2} ${a.y} C${a.x - a.w / 2 - 14} ${a.y} ${b.x - b.w / 2 - 14} ${b.y} ${b.x - b.w / 2} ${b.y}` : `M${a.x} ${y1} L${b.x} ${y2}`;
          }
        } else {
          const fwd = laneIdx(s.to) > laneIdx(s.from);
          if (wide) {
            const y1 = a.y + (fwd ? a.h / 2 : -a.h / 2), y2 = b.y + (fwd ? -b.h / 2 : b.h / 2);
            const my = (y1 + y2) / 2;
            d = `M${a.x} ${y1} C${a.x} ${my} ${b.x} ${my} ${b.x} ${y2}`;
          } else {
            const x1 = a.x + (fwd ? a.w / 2 : -a.w / 2), x2 = b.x + (fwd ? -b.w / 2 : b.w / 2);
            const mx = (x1 + x2) / 2;
            d = `M${x1} ${a.y} C${mx} ${a.y} ${mx} ${b.y} ${x2} ${b.y}`;
          }
        }
        const g = S('g', { class: 'pd-flow__edge', 'data-from': s.from, 'data-to': s.to, 'data-step': s.step });
        g.append(S('path', { d, class: 'pd-flow__base', 'marker-end': 'url(#pdArrow)' }), S('path', { d, class: 'pd-flow__dash' }));
        const tt = S('title'); tt.textContent = `${s.step}. ${s.label}`; g.append(tt);
        eg.append(g);
        return g;
      });
      svg.append(eg);
      // nodes
      nodeEls = {};
      for (const c of arch.components) {
        const p = pos(c.id);
        const lane = LANES[laneIdx(c.id)];
        const g = S('g', { class: 'pd-flow__node', tabindex: '0', role: 'button', 'aria-label': `${c.name}: ${c.role}`, 'data-id': c.id });
        g.style.setProperty('--lc', lane.color);
        g.append(S('rect', { x: p.x - p.w / 2, y: p.y - p.h / 2, width: p.w, height: p.h, rx: 12, class: 'pd-flow__box' }));
        const words = (SHORT[c.id] || c.name).split(' ');
        const lines = words.length > 1 && (SHORT[c.id] || '').length > 9 ? [words[0], words.slice(1).join(' ')] : [words.join(' ')];
        const t = S('text', { x: p.x, y: p.y - (lines.length - 1) * 6.5 + 4, 'text-anchor': 'middle', class: 'pd-flow__label', 'font-size': G.font });
        lines.forEach((ln, i) => t.append(S('tspan', { x: p.x, dy: i ? 13 : 0 }, document.createTextNode(ln))));
        g.append(t);
        g.addEventListener('click', () => select(c.id, true));
        g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(c.id, true); } });
        svg.append(g);
        nodeEls[c.id] = g;
      }
      stage.replaceChildren(svg);
      select(selected, false);
    }

    function select(id, user) {
      selected = id;
      if (user && playing) stopPlay();
      Object.entries(nodeEls).forEach(([k, g]) => g.classList.toggle('is-on', k === id));
      edgeEls.forEach((g) => g.classList.toggle('is-on', g.dataset.from === id || g.dataset.to === id));
      const c = comps[id];
      const lane = LANES[laneIdx(id)];
      const ins = arch.items.filter((s) => s.to === id), outs = arch.items.filter((s) => s.from === id);
      const stepRow = (s, dir) => h('li', null, h('span.pd-panel__dir', { text: dir === 'in' ? '← ' + (SHORT[s.from] || s.from) : '→ ' + (SHORT[s.to] || s.to) }), ' ', s.label, ' ', ui.proof(s.src));
      panel.replaceChildren(
        h('div.pd-panel__head', null,
          h('span.pd-panel__lane', { style: `--lc:${lane.color}`, text: c.layer }),
          h('h3.pd-panel__name', { text: c.name }),
          h('p.pd-panel__role', { text: c.role }),
          h('div.pd-panel__src', null, ui.proof(c.src))),
        ins.length || outs.length ? h('div.pd-panel__blk', null, h('span.label', { text: 'Steps' }),
          h('ul.pd-panel__steps', null, ins.map((s) => stepRow(s, 'in')), outs.map((s) => stepRow(s, 'out')))) : null,
        h('div.pd-panel__blk', null, h('span.label', { text: 'Hardware' }),
          h('dl.pd-panel__hw', null, hwFor(id).map((x) => h('div', null, h('dt', { text: x.k }), h('dd', null, x.v, ' ', ui.proof(x.src)))))));
      if (user) panel.scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth', block: 'nearest' });
    }

    function startPlay() {
      let i = 0;
      hero.classList.add('is-playing');
      playBtn.firstChild.textContent = 'Stop';
      const tick = () => {
        const s = arch.items[i % arch.items.length];
        edgeEls.forEach((g) => g.classList.toggle('is-step', +g.dataset.step === s.step));
        Object.entries(nodeEls).forEach(([k, g]) => g.classList.toggle('is-step', k === s.from || k === s.to));
        caption.replaceChildren(h('b', { text: `Step ${s.step} of ${arch.items.length}` }), ' ', `${SHORT[s.from]} → ${SHORT[s.to]}: ${s.label}`);
        i++;
        if (i >= arch.items.length) { playing = setTimeout(stopPlay, 2200); return; }
        playing = setTimeout(tick, reduced() ? 2600 : 1600);
      };
      tick();
    }
    function stopPlay() {
      clearTimeout(playing); playing = null;
      hero.classList.remove('is-playing');
      playBtn.firstChild.textContent = 'Follow one reading';
      caption.textContent = '';
      edgeEls.forEach((g) => g.classList.remove('is-step'));
      Object.values(nodeEls).forEach((g) => g.classList.remove('is-step'));
    }

    draw();
    const ro = new ResizeObserver(() => draw());
    ro.observe(stage);
    cleanups.push(() => { ro.disconnect(); clearTimeout(playing); });
  }

  /* ---------------- Features ---------------- */
  async function features(el) {
    const f = await load('features');
    const GROUPS = [
      { id: 'pipeline', label: 'Pipeline', color: 'var(--accent)', ids: ['ingest', 'rules_gate', 'batch_split', 'fast_path', 'early_look'] },
      { id: 'ai', label: 'AI on the NPU', color: 'var(--t-hardware)', ids: ['ai_analysis', 'guards'] },
      { id: 'operators', label: 'For operators', color: 'var(--good)', ids: ['workflow', 'notifications', 'chat', 'voice', 'history', 'site_tree'] },
      { id: 'platform', label: 'Platform', color: 'var(--t-agent_design)', ids: ['data_health', 'fog', 'clock', 'thermal', 'security', 'offline_restart'] },
    ];
    const groupOf = (it) => GROUPS.find((g) => g.ids.includes(it.id)) || GROUPS[GROUPS.length - 1];
    const nEv = f.items.reduce((a, it) => a + (it.evidence || []).length, 0);
    let grp = 'all', q = '';

    const list = h('div.pd-feats');
    const empty = h('p.pd-empty', { text: 'No feature matches.', hidden: true });
    const countEl = h('span.pd-count');
    const cards = f.items.map((it) => {
      const g = groupOf(it);
      const shot = shotSlot(it);
      const card = h('article.pd-feat.reveal-me', { id: 'f-' + it.id, style: `--gc:${g.color}`, 'data-group': g.id },
        h('div.pd-feat__body', null,
          h('span.pd-feat__grp', { text: g.label }),
          h('h3.pd-feat__name', { text: it.name }),
          h('p.pd-feat__what', { text: it.what }),
          h('div.pd-feat__wh', null,
            h('div', null, h('span.label', { text: 'Why it was added' }), h('p', { text: it.why })),
            h('div', null, h('span.label', { text: 'How it works' }), h('p', { text: it.how }))),
          (it.evidence || []).length ? h('div.pd-ev', null, it.evidence.map((e) => h('div.pd-ev__i', null,
            h('span.pd-ev__v', { text: e.value }), h('span.pd-ev__m', { text: e.metric }), ui.proof(e.src)))) : null,
          h('div.pd-feat__src', null, h('span.label', { text: 'Sources' }), ui.proof(it.src))),
        shot);
      card._text = [it.name, it.what, it.why, it.how, ...(it.evidence || []).flatMap((e) => [e.metric, e.value])].join(' ').toLowerCase();
      return card;
    });
    list.append(...cards);

    function apply() {
      let n = 0;
      cards.forEach((c) => {
        const ok = (grp === 'all' || c.dataset.group === grp) && (!q || c._text.includes(q));
        c.hidden = !ok; if (ok) n++;
      });
      empty.hidden = n > 0;
      countEl.textContent = `${n} of ${cards.length}`;
    }
    const groupPills = pills([{ id: 'all', label: 'All', count: f.items.length },
      ...GROUPS.map((g) => ({ id: g.id, label: g.label, color: g.color, count: f.items.filter((it) => groupOf(it) === g).length }))],
    'all', (id) => { grp = id; apply(); }, 'Feature group');

    el.append(h('section.sec', null,
      ui.secHead('Features', f.meta.title, 'Every feature on the board: what it does, why it was added, how it works, and the measured numbers behind it.'),
      h('div.grid-3.pd-kpis', null,
        ui.stat('Features on the board', String(f.items.length), 'Grouped into pipeline, AI, operator tools and platform.', { source: ['Website/data/site/production_features.json'] }),
        ui.stat('Measured evidence lines', String(nEv), 'Each card lists its numbers with the file they come from.', { source: ['Website/data/site/production_features.json'] }),
        ui.stat('Source files', String((f.meta.source_files || []).length), 'Sweep, hands-on and feature proofs.', { source: f.meta.source_files })),
      h('div.pd-bar', null, groupPills, searchBox('Search features', (v) => { q = v; apply(); }), countEl),
      list, empty));
    apply();
  }

  function shotSlot(it) {
    if (it.shot) {
      const p = String(it.shot).replace(/^.*src\/pages\//, '');
      const path = p.includes('/') ? p : `production/shots/${p}`;
      const fig = ui.figure(path, null, { alt: it.name + ' screenshot' });
      return h('div.pd-shot.pd-shot--img', null, fig);
    }
    return h('div.pd-shot', { 'aria-hidden': 'true' },
      h('div.pd-shot__phone', null, h('span.pd-shot__notch'), h('span.pd-shot__bars', null, h('i'), h('i'), h('i')), h('span.pd-shot__t', { text: 'Screenshot coming' })));
  }

  /* ---------------- Reliability ---------------- */
  async function reliability(el) {
    const [r, arch] = await Promise.all([load('reliability'), load('architecture')]);
    const mins = (s) => { const m = String(s).match(/(\d+(?:\.\d+)?)\s*min/); return m ? +m[1] : null; };
    const timed = r.items.filter((it) => mins(it.before) != null && mins(it.after) != null);
    const rest = r.items.filter((it) => !timed.includes(it));
    const num = r.counts.filter((c) => typeof c.v === 'number');
    const txt = r.counts.filter((c) => typeof c.v !== 'number');

    const bars = timed.map((it) => {
      const b = mins(it.before), a = mins(it.after), max = Math.max(...timed.map((t) => mins(t.before)));
      return h('div.pd-ba.reveal-me', null,
        h('div.pd-ba__hd', null, h('h3', { text: it.finding }), h('span.pd-ba__x', { text: `${Math.round(b / a)}× faster` })),
        h('div.pd-ba__row', null, h('span.pd-ba__k', { text: 'Before' }),
          h('div.pd-ba__track', null, h('div.pd-ba__fill.pd-ba__fill--before', { style: `--w:${(b / max) * 100}%` })), h('span.pd-ba__v', { text: it.before })),
        h('div.pd-ba__row', null, h('span.pd-ba__k', { text: 'After' }),
          h('div.pd-ba__track', null, h('div.pd-ba__fill.pd-ba__fill--after', { style: `--w:${Math.max((a / max) * 100, 1.5)}%` })), h('span.pd-ba__v', { text: it.after })),
        h('p.pd-ba__fix', null, h('b', { text: 'Fix: ' }), it.fix, ' ', ui.proof(it.src)));
    });

    const hw = Object.fromEntries(arch.hardware.map((x) => [x.k, x]));
    const therm = hw['Thermals per AI run'] && hw['Thermal limits'] ? thermo(hw['Thermals per AI run'], hw['Thermal limits']) : null;

    el.append(
      h('section.sec', null,
        ui.secHead('Reliability + hardening', r.meta.title, r.meta.claim),
        h('div.grid-4.pd-kpis', null,
          num.map((c, i) => ui.stat(c.k, String(c.v), null, { source: [c.src], accent: i === 0 })),
          ui.stat('Waits cut', `${timed.length}`, 'findings with a measured before/after time, shown below', { source: ['Website/data/site/production_reliability.json'] }),
          ui.stat('Still open', String(r.open.length), 'listed at the bottom of this page', { source: ['Website/data/site/production_reliability.json'] })),
        txt.length ? h('dl.pd-facts', null, txt.map((c) => h('div', null, h('dt', { text: c.k }), h('dd', null, c.v, ' ', ui.proof(c.src))))) : null),
      h('section.sec', null,
        ui.secHead('Before / after', 'Time to a full reading', 'Bars are to scale. The full AI reading used to wait for the batch; now only sensors that are abnormal right now hold it.'),
        h('div.pd-bas', null, bars)),
      h('section.sec', null,
        ui.secHead('Findings to fixes', `${rest.length} more fixes, verified in the re-run`, 'What the night sweep saw, what the board does now.'),
        h('div.pd-fixes', null, rest.map((it) => h('article.pd-fix.reveal-me', null,
          h('h3.pd-fix__t', { text: it.finding }),
          h('div.pd-fix__ba', null,
            h('div.pd-fix__b', null, h('span.label', { text: 'Before' }), h('p', { text: it.before })),
            h('span.pd-fix__arrow', { 'aria-hidden': 'true', text: '→' }),
            h('div.pd-fix__a', null, h('span.label', { text: 'After' }), h('p', { text: it.after }))),
          h('p.pd-fix__fix', null, h('b', { text: 'Fix: ' }), it.fix),
          h('div', null, ui.proof(it.src)))))),
      therm ? h('section.sec', null, ui.secHead('Thermals', 'Hot, then cool, every AI run', 'The NPU runs near its limit for a few seconds; pacing starts before the throttle trip.'), therm) : null,
      h('section.sec', null,
        ui.secHead('Open', 'What is still open', null),
        h('ul.pd-open', null, r.open.map((o) => h('li.reveal-me', null, h('span.pd-open__k', { text: o.k }), h('span.pd-open__v', { text: o.v }), ui.proof(o.src))))));
  }

  function thermo(run, lim) {
    // numbers parsed from the facts text; marks drawn on a 40..105 C scale
    const n = (s, re) => { const m = String(s).match(re); return m ? m.slice(1).map(Number) : null; };
    const peak = n(run.v, /(\d+)-(\d+)\s*C/), cool = n(run.v, /~(\d+)\s*C/);
    const trip = n(lim.v, /trip\s*(\d+)/), pace = n(lim.v, /(\d+)\s*C\s*$/) || n(lim.v, />=\s*(\d+)/);
    const lo = 40, hi = 105, at = (c) => `${((c - lo) / (hi - lo)) * 100}%`;
    const marks = [
      cool && { c: cool[0], l: `~${cool[0]} °C after 1-2 min`, k: 'cool' },
      pace && { c: pace[0], l: `pacing ≥ ${pace[0]} °C`, k: 'pace' },
      trip && { c: trip[0], l: `throttle trip ${trip[0]} °C`, k: 'trip' },
    ].filter(Boolean);
    return h('div.pd-thermo.reveal-me', null,
      h('div.pd-thermo__scale', null,
        peak ? h('div.pd-thermo__peak', { style: `left:${at(peak[0])};width:calc(${at(peak[1])} - ${at(peak[0])})`, title: 'hottest zone per AI run' }) : null,
        marks.map((m) => h(`div.pd-thermo__mark.pd-thermo__mark--${m.k}`, { style: `left:${at(m.c)}` }, h('span', { text: m.l })))),
      h('div.pd-thermo__legend', null,
        peak ? h('span', null, h('i.pd-thermo__sw'), `hottest zone ${peak[0]}-${peak[1]} °C per AI run`) : null,
        ui.proof([run.src, lim.src])));
  }

  /* ---------------- Roadmap ---------------- */
  async function roadmap(el) {
    const m = await load('roadmap');
    const AREAS = [['security', 'Security', 'var(--sev-critical)'], ['reliability', 'Reliability', 'var(--accent)'], ['ops', 'Operations', 'var(--t-hardware)'],
      ['data', 'Data', 'var(--dom-water)'], ['alerts', 'Alerts', 'var(--sev-warning)'], ['compliance', 'Compliance', 'var(--t-agent_design)'], ['process', 'Process', 'var(--silver)']];
    for (const a of new Set(m.items.map((i) => i.area))) if (!AREAS.find((x) => x[0] === a)) AREAS.push([a, a, 'var(--muted)']);
    const stKind = (s) => { s = String(s || '').toLowerCase();
      if (s.includes('done') || s.includes('live')) return 'done';
      if (s.includes('progress') || s.includes('partly')) return 'progress';
      if (s.includes('open')) return 'open';
      if (s.includes('process')) return 'process';
      return 'doc'; };
    const ST = { done: ['Done', 'good'], progress: ['In progress', 'warn'], doc: ['Documented', 'ns'], open: ['Open', 'bad'], process: ['Process', 'ns'] };
    const cnt = (k) => m.items.filter((i) => stKind(i.status) === k).length;
    const hi = m.items.filter((i) => String(i.priority).startsWith('H')).length;
    const SRC = ['Website/data/site/production_roadmap.json'];
    let area = 'all', q = '';

    // status mix bar
    const mix = h('div.pd-mix', { role: 'img', 'aria-label': Object.keys(ST).map((k) => `${ST[k][0]} ${cnt(k)}`).join(', ') },
      Object.keys(ST).filter((k) => cnt(k)).map((k) => h(`span.pd-mix__seg.pd-mix__seg--${k}`, { style: `flex:${cnt(k)}`, title: `${ST[k][0]}: ${cnt(k)}` }, h('b', { text: String(cnt(k)) }))));
    const mixLegend = h('div.pd-mix__lg', null, Object.keys(ST).filter((k) => cnt(k)).map((k) => h('span', null, h(`i.pd-mix__sw.pd-mix__seg--${k}`), `${ST[k][0]} ${cnt(k)}`)));

    const board = h('div.pd-board');
    const cols = AREAS.map(([id, label, color]) => {
      const items = m.items.filter((i) => i.area === id);
      const cards = items.map((i) => {
        const k = stKind(i.status);
        const c = h('article.pd-gap', { 'data-k': k },
          h('div.pd-gap__hd', null, h('span.pd-gap__id', { text: i.id }), h('span.pd-gap__pri', { text: 'P ' + i.priority, title: 'priority' }),
            h(`span.chip.chip--${ST[k][1]}.pd-gap__st`, { text: i.status })),
          h('h4.pd-gap__t', { text: i.item }),
          h('dl.pd-gap__dl', null, h('dt', { text: 'Today' }), h('dd', { text: i.today }), h('dt', { text: 'Needs' }), h('dd', { text: i.needs })),
          i.update ? h('p.pd-gap__up', null, h('b', { text: 'Update ' }), i.update) : null,
          ui.proof(i.src));
        c._text = [i.id, i.item, i.today, i.needs, i.status, i.update].join(' ').toLowerCase();
        return c;
      });
      const col = h('section.pd-col.reveal-me', { 'data-area': id, style: `--ac:${color}` },
        h('header.pd-col__hd', null, h('h3', { text: label }), h('span.pd-col__n', { text: String(items.length) })), ...cards);
      col._cards = cards;
      return col;
    }).filter((c) => c._cards.length);
    board.append(...cols);
    const empty = h('p.pd-empty', { text: 'No gap matches.', hidden: true });
    function apply() {
      let tot = 0;
      cols.forEach((col) => {
        let n = 0;
        col._cards.forEach((c) => { const ok = !q || c._text.includes(q); c.hidden = !ok; if (ok) n++; });
        col.hidden = (area !== 'all' && col.dataset.area !== area) || n === 0;
        if (!col.hidden) tot += n;
      });
      empty.hidden = tot > 0;
    }

    el.append(
      h('section.sec', null,
        ui.secHead('Real production + roadmap', m.meta.title, m.meta.claim),
        h('div.grid-4.pd-kpis', null,
          ui.stat('Gaps tracked', String(m.items.length), 'From PRODUCTION_GAP.md: what a real campus deployment still needs.', { source: SRC, accent: true }),
          ui.stat('High priority', String(hi), 'Must be closed before a real pilot.', { source: SRC }),
          ui.stat('Done or in progress', String(cnt('done') + cnt('progress')), null, { source: SRC }),
          ui.stat('Security items', String(m.items.filter((i) => i.area === 'security').length), 'Documented with a design, not built yet.', { source: SRC })),
        h('div.pd-mixwrap', null, mix, mixLegend, fileChip('roadmap'))),
      h('section.sec', null,
        ui.secHead('Gap board', 'Grouped by area', 'Today = what the prototype does now. Needs = what production would need.'),
        h('div.pd-bar', null,
          pills([{ id: 'all', label: 'All', count: m.items.length }, ...AREAS.filter(([id]) => m.items.some((i) => i.area === id))
            .map(([id, label, color]) => ({ id, label, color, count: m.items.filter((i) => i.area === id).length }))], 'all', (id) => { area = id; apply(); }, 'Area'),
          searchBox('Search gaps', (v) => { q = v; apply(); })),
        board, empty),
      h('section.sec', null,
        ui.secHead('What more could be done', 'Next steps beyond the gap list', null),
        h('div.grid-2', null, (m.more || []).map((x) => h('article.pd-more.reveal-me', null, h('h3', { text: x.k }), h('p', { text: x.v }), ui.proof(x.src))))));
    apply();
  }

  /* ---------------- Decisions ---------------- */
  async function decisions(el) {
    const d = await load('decisions');
    const byArea = new Map();
    for (const it of d.items) { if (!byArea.has(it.area)) byArea.set(it.area, []); byArea.get(it.area).push(it); }
    const areas = [...byArea.keys()].sort((a, b) => byArea.get(b).length - byArea.get(a).length);
    const kinds = [...new Set(d.items.map((i) => i.kind))];
    let area = 'all', kind = 'all', q = '';

    const groups = areas.map((a, gi) => {
      const rows = byArea.get(a).map((it) => {
        const r = h('li.pd-dec', null,
          h('div.pd-dec__meta', null, h('span.pd-dec__id', { text: it.id }), h(`span.chip.chip--${it.kind === 'keep' ? 'kept' : 'replaced'}`, { text: it.kind }),
            h('span.pd-dec__date', { text: it.date }), h('span.pd-dec__set', { text: it.set })),
          h('p.pd-dec__f', null, h('span.label', { text: 'Finding' }), ' ', it.finding),
          h('p.pd-dec__d', null, h('span.label', { text: 'Decision' }), ' ', it.decision),
          ui.proof(it.src));
        r._text = [it.id, it.finding, it.decision, it.set, it.area].join(' ').toLowerCase();
        r._kind = it.kind;
        return r;
      });
      const n = h('span.pd-dgrp__n', { text: String(rows.length) });
      const det = h('details.pd-dgrp', { open: gi < 2 ? true : null, 'data-area': a },
        h('summary', null, h('span.pd-dgrp__t', { text: a }), n), h('ul.pd-dgrp__ul', null, rows));
      det._rows = rows; det._n = n;
      return det;
    });
    const empty = h('p.pd-empty', { text: 'No decision matches.', hidden: true });
    const countEl = h('span.pd-count');
    function apply() {
      let tot = 0;
      groups.forEach((g) => {
        let n = 0;
        g._rows.forEach((r) => { const ok = (kind === 'all' || r._kind === kind) && (!q || r._text.includes(q)); r.hidden = !ok; if (ok) n++; });
        g.hidden = (area !== 'all' && g.dataset.area !== area) || n === 0;
        g._n.textContent = String(n);
        if (q && n) g.open = true;
        if (!g.hidden) tot += n;
      });
      empty.hidden = tot > 0;
      countEl.textContent = `${tot} of ${d.items.length}`;
    }
    const SRC = ['Website/data/site/production_decisions.json'];
    const sets = [...new Set(d.items.map((i) => i.set))];
    el.append(h('section.sec', null,
      ui.secHead('Production decisions', d.meta.title, 'Product decisions only: what the owner decided on each finding. Process and tooling choices are left out.'),
      h('div.grid-4.pd-kpis', null,
        ui.stat('Decisions', String(d.items.length), null, { source: d.meta.source_files || SRC, accent: true }),
        ui.stat('Changes', String(d.items.filter((i) => i.kind === 'change').length), 'the board behaves differently now', { source: SRC }),
        ui.stat('Kept as is', String(d.items.filter((i) => i.kind === 'keep').length), 'checked and kept on purpose', { source: SRC }),
        ui.stat('Areas', String(areas.length), sets.length + ' review sets', { source: SRC })),
      h('div.pd-bar', null,
        pills([{ id: 'all', label: 'All areas', count: d.items.length }, ...areas.map((a) => ({ id: a, label: a, count: byArea.get(a).length }))], 'all', (id) => { area = id; apply(); }, 'Area'),
        pills([{ id: 'all', label: 'Any kind' }, ...kinds.map((k) => ({ id: k, label: k }))], 'all', (id) => { kind = id; apply(); }, 'Kind'),
        searchBox('Search decisions', (v) => { q = v; apply(); }), countEl),
      h('div.pd-dgrps', null, groups), empty,
      h('p.pd-hint', null, 'Research and design decisions across the whole project are on ', h('a', { href: '#/decisions', text: 'the decisions page' }), '. ', fileChip('decisions'))));
    apply();
  }
}
