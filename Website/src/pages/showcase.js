// Showcase section (stream SC). One view per ctx.sub: incident, player, reports, chat, before-after, screens, site-tree, qa.
// Data: data/site/showcase_*.json (collector build/collect/site_showcase.py). Screenshots: src/pages/showcase/shots/*.webp.
// Every number and card carries a source chip (ui.proof).
export default async function mount(ctx) {
  const { root, ui, h, data, sub } = ctx;
  const tabs = ui.SECTIONS.showcase;
  ui.subtabs(root, tabs, sub);
  const tab = tabs.find((t) => t.id === sub) || tabs[0];
  const body = root.querySelector('[data-slot="body"]');
  const cleanups = [];
  const load = (n) => data.json(`site/showcase_${n}.json`);
  const fileChip = (n) => ui.proof([`Website/data/site/showcase_${n}.json`], 'Website/build/collect/site_showcase.py');
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------- shared bits ---------------- */
  const SEV = { critical: 'critical', warning: 'warning', normal: 'normal', sensor_fault: 'fault', fault: 'fault' };
  function sev(s) {
    const k = SEV[s] || 'normal';
    return h('span.sc-sev', { style: `--c:var(--sev-${k})`, text: String(s || '—').replace('_', ' ') });
  }
  const FLAG = {
    wrong: { label: 'Wrong', c: 'var(--bad)' }, flawed: { label: 'Right verdict, wrong reason', c: 'var(--warn)' },
    guard: { label: 'Guard applied', c: 'var(--accent)' }, policy: { label: 'Policy-rejected', c: 'var(--warn)' },
    ok: { label: 'As written', c: 'var(--good)' },
  };
  function flagChip(f, title) { const x = FLAG[f] || FLAG.ok; return h('span.sc-flag', { style: `--c:${x.c}`, text: title || x.label }); }
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((ents) => ents.forEach((en) => {
    if (en.isIntersecting) { io.unobserve(en.target); en.target._load(); }
  }), { rootMargin: '400px 0px' }) : null;
  cleanups.push(() => io && io.disconnect());
  /** Screenshot <img> (encrypted page asset), loaded when near the viewport. */
  function pimg(path, alt, eager) {
    const img = h('img.sc-img', { alt: alt || '', decoding: 'async', width: 540, height: 1200 });
    img._load = () => ctx.asset(path).then((u) => { img.src = u; }).catch(() => img.replaceWith(ui.chip('image missing', 'warn')));
    if (eager || !io) img._load(); else io.observe(img);
    return img;
  }
  /** Phone frame around a screenshot; click opens the lightbox over `list` at `idx`. */
  function phone(path, alt, list, idx, eager) {
    const fr = h('div.sc-phone', null, h('span.sc-phone__notch', { 'aria-hidden': 'true' }), pimg(path, alt, eager));
    if (!list) return fr;
    return h('button.sc-phone-btn', { type: 'button', 'aria-label': 'Open screenshot: ' + alt, onclick: (e) => lightbox(list, idx, e.currentTarget) }, fr);
  }
  /** Lightbox dialog: list = [{shot, cap, src}], arrows / Esc / buttons. */
  function lightbox(list, idx, opener) {
    let i = idx;
    const img = h('img.sc-lb__img', { alt: '' });
    const cap = h('p.sc-lb__cap');
    const count = h('span.sc-lb__n');
    const src = h('span.sc-lb__src');
    const dlg = h('dialog.sc-lb', { 'aria-label': 'Screenshot viewer' });
    const show = () => {
      const it = list[i];
      img.removeAttribute('src'); img.alt = it.cap || '';
      ctx.asset(it.shot).then((u) => { if (list[i] === it) img.src = u; }).catch(() => {});
      cap.textContent = it.cap || '';
      count.textContent = `${i + 1} / ${list.length}`;
      src.replaceChildren(it.src ? ui.proof(it.src) : '');
    };
    const go = (d) => { i = (i + d + list.length) % list.length; show(); };
    const close = () => { dlg.close(); dlg.remove(); if (opener) opener.focus(); };
    dlg.append(h('div.sc-lb__top', null, count, h('button.icon-btn', { type: 'button', 'aria-label': 'Close', onclick: close }, '×')),
      h('div.sc-lb__stage', null,
        h('button.sc-lb__nav', { type: 'button', 'aria-label': 'Previous screenshot', onclick: () => go(-1), disabled: list.length < 2 }, '‹'),
        h('div.sc-lb__frame', null, img),
        h('button.sc-lb__nav', { type: 'button', 'aria-label': 'Next screenshot', onclick: () => go(1), disabled: list.length < 2 }, '›')),
      h('div.sc-lb__foot', null, cap, src));
    dlg.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight') { e.preventDefault(); go(1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1); } });
    dlg.addEventListener('click', (e) => { if (e.target === dlg) close(); });
    dlg.addEventListener('cancel', (e) => { e.preventDefault(); close(); });
    document.body.append(dlg);
    dlg.showModal();
    show();
    cleanups.push(() => { if (dlg.isConnected) { dlg.close(); dlg.remove(); } });
  }
  function pills(options, active, onpick, label) {
    const wrap = h('div.sc-pills', { role: 'group', 'aria-label': label });
    const btns = options.map((o) => h('button.sc-pill', {
      type: 'button', 'aria-pressed': String(o.id === active), style: o.color ? `--pc:${o.color}` : null, 'data-id': o.id,
      onclick: () => { btns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === o.id))); onpick(o.id); },
    }, o.color ? h('i', { 'aria-hidden': 'true' }) : null, o.label, o.count != null ? h('span.sc-pill__n', { text: String(o.count) }) : null));
    wrap.append(...btns);
    return wrap;
  }
  const kv = (k, v, src) => h('div.sc-kv', null, h('span.sc-kv__k', { text: k }), h('span.sc-kv__v', null, v), src ? ui.proof(src) : null);
  const mmss = (s) => { const neg = s < 0; s = Math.abs(Math.round(s)); const m = Math.floor(s / 60), r = s % 60; return `${neg ? '-' : ''}${m}:${String(r).padStart(2, '0')}`; };
  const dur = (s) => (s == null ? '—' : s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, '0')} s`);
  function reportBlock(fin, opts = {}) {
    const basis = fin.severity_basis;
    return h('div.sc-report', null,
      h('div.sc-report__hd', null, sev(fin.severity), h('h4.sc-report__title', { text: fin.title || '' })),
      fin.root_cause ? h('p.sc-report__p', null, h('b', { text: 'Root cause. ' }), fin.root_cause) : null,
      fin.explanation ? h('p.sc-report__p', null, h('b', { text: 'In short. ' }), fin.explanation) : null,
      fin.causal_chain && !opts.short ? h('p.sc-report__p.sc-muted', null, h('b', { text: 'Chain. ' }), fin.causal_chain) : null,
      (fin.agent_checks || []).length && !opts.short ? h('ul.sc-checks', null, fin.agent_checks.map((c) => h('li', null,
        h('span.sc-verdict', { text: c.verdict }), ` agent said “${c.claim}”: ${c.fact}`))) : null,
      (fin.checklist || []).length ? h('ol.sc-todo', null, fin.checklist.map((c) => h('li', null, h('code', { text: c.action }), ' ', c.why || ''))) : null,
      h('div.sc-report__meta', null,
        basis ? h('span', { text: `severity: rules ${basis.rule} · reasoner ${basis.reasoner} · final ${basis.final}` }) : null,
        fin.model ? h('span', { text: `${fin.model}${fin.latency_s ? ' · ' + fin.latency_s + ' s' : ''}` }) : null));
  }

  /* ---------------- dispatch (after the shared consts above are initialised) ---------------- */
  const views = { incident, player, reports, chat, 'before-after': beforeAfter, screens, 'site-tree': siteTree, qa };
  try {
    await views[tab.id](body);
  } catch (e) {
    console.error('[showcase] ' + tab.id + ': ' + (e && e.message));
    body.replaceChildren(ui.callout('bad', 'This view could not load its data: ' + (e && e.message)));
  }
  cleanups.push(ui.reveal(body.querySelectorAll('.sc-rv')));
  return () => cleanups.forEach((f) => { try { f(); } catch (_) { /* ignore */ } });

  /* ---------------- 1. Incident story ---------------- */
  async function incident(el) {
    const d = await load('story');
    const inc = d.incident;
    const list = d.items.filter((s) => s.shot).map((s) => ({ shot: s.shot, cap: `${s.t} · ${s.title}`, src: s.src }));
    let k = 0;
    el.append(h('section.sec', null,
      ui.secHead('Incident story', 'Water pH goes critical, end to end',
        'One real incident from the board capture of 28 Nov 2026 (scenario H1), from the first bad reading to the operator. Times are the board clock (IST).'),
      h('div.sc-inc.sc-rv', null,
        h('div.sc-inc__id', null, h('span.sc-mono', { text: inc.id }), sev(inc.severity), h('span.sc-muted', { text: inc.scope || '' })),
        h('h3.sc-inc__title', { text: inc.title }),
        h('p.sc-muted', { text: `Opened ${inc.created} IST · approval: ${inc.approval} · ${String(inc.workflow || '').replace('_', ' ')}` }),
        fileChip('story')),
      h('div.grid-4.sc-kpis', null, d.kpis.map((x, i) => ui.stat(x.label, x.value, x.note, { source: x.src, accent: i === 1 }))),
      h('ol.sc-steps', null, d.items.map((s, i) => {
        const idx = s.shot ? k++ : -1;
        return h('li.sc-step.sc-rv', { 'data-step': s.id },
          h('div.sc-step__rail', { 'aria-hidden': 'true' }, h('span.sc-step__dot', { text: String(i + 1) })),
          h('div.sc-step__body', null,
            h('span.sc-step__t', { text: s.t === 'pending' ? 'still pending at 01:04' : s.t }),
            h('h3.sc-step__title', { text: s.title }),
            h('p.sc-step__p', { text: s.body }),
            ui.proof(s.src)),
          s.shot ? h('div.sc-step__shot', null, phone(s.shot, `${s.title} (screenshot ${s.t})`, list, idx)) : h('div.sc-step__shot.sc-step__shot--none', null, h('span', { text: 'Scenario feeder (laptop), no app screen' })));
      })),
      ui.callout('info', ['Want to watch it happen? The ', h('a', { href: '#/showcase/player', text: 'scenario player' }), ' replays this and three other scenarios on their real timings.'])));
  }

  /* ---------------- 2. Scenario player ---------------- */
  async function player(el) {
    const d = await load('player');
    let sc = d.items[0], t = 0, playing = false, raf = 0, last = 0, speed = 60;
    const KIND = { scenario: 'var(--muted)', alert: 'var(--sev-critical)', gate: 'var(--accent)', agent: 'var(--t-hardware)', reasoner: 'var(--good)',
      guard: 'var(--warn)', early: 'var(--t-latency)', full: 'var(--t-refinement)', info: 'var(--line-strong)' };
    const KL = { scenario: 'scenario', alert: 'alert', gate: 'gate', agent: 'agent', reasoner: 'reasoner', guard: 'guard', early: 'early look', full: 'full reading', info: 'status' };

    const kpiBox = h('div.grid-4.sc-kpis');
    const verdictBox = h('div');
    const clock = h('div.sc-pl__clock', { 'aria-live': 'off' });
    const range = h('input.sc-pl__range', { type: 'range', min: 0, max: 100, step: 1, value: 0, 'aria-label': 'Scenario time' });
    const playBtn = h('button.btn.sc-pl__play', { type: 'button', 'aria-label': 'Play' }, h('span.sc-pl__icon', { 'aria-hidden': 'true' }), h('span.sc-pl__lbl', { text: 'Play' }));
    const stepBack = h('button.btn.sc-pl__step', { type: 'button', 'aria-label': 'Previous event', text: '◀ event' });
    const stepFwd = h('button.btn.sc-pl__step', { type: 'button', 'aria-label': 'Next event', text: 'event ▶' });
    const speedSel = h('select.sc-pl__speed', { 'aria-label': 'Playback speed' },
      [30, 60, 120, 300].map((x) => h('option', { value: x, text: `${x}x`, selected: x === speed })));
    const marks = h('div.sc-pl__marks', { 'aria-hidden': 'true' });
    const evList = h('ol.sc-pl__events', { 'aria-label': 'Incident timeline' });
    const votes = h('div.sc-pl__votes');
    const rep = h('div.sc-pl__report');
    const live = h('p.sc-sr', { 'aria-live': 'polite' });

    function setScenario(id) {
      sc = d.items.find((x) => x.id === id) || d.items[0];
      pause(); t = 0;
      range.max = String(sc.events[sc.events.length - 1].s + 30);
      const k = sc.kpis;
      kpiBox.replaceChildren(
        ui.stat('Scenario start → incident', dur(k.to_alert_s), 'feeder start to the incident (rules report)', { source: sc.src }),
        ui.stat('Incident → AI report', dur(k.to_report_s), 'first reasoner report on the incident', { source: sc.src, accent: true }),
        ui.stat('NPU calls', String(k.npu_calls), `${k.revisions} report revision(s)`, { source: sc.src }),
        ui.stat('Replay span', dur(sc.events[sc.events.length - 1].s), 'scenario start to last timeline line', { source: sc.src }));
      verdictBox.replaceChildren(ui.callout(sc.verdict === 'wrong' ? 'bad' : 'good',
        [h('b', { text: sc.verdict === 'wrong' ? 'Got it wrong. ' : 'Matches the expected outcome. ' }), `Scenario ${sc.scenario}: ${sc.scenario_name}. `, sc.verdict_note]));
      const span = +range.max;
      marks.replaceChildren(...sc.events.map((e) => h('i', { style: `left:${(e.s / span) * 100}%;--c:${KIND[e.kind]}` })));
      evList.replaceChildren(...sc.events.map((e, i) => h('li.sc-ev', { style: `--c:${KIND[e.kind]}`, 'data-i': i },
        h('span.sc-ev__t', null, h('b', { text: 'T+' + mmss(e.s) }), ' ', e.clock),
        h('span.sc-ev__k', { text: KL[e.kind] || e.kind }),
        h('span.sc-ev__m', { text: e.msg }))));
      render(true);
    }
    function render(force) {
      range.value = String(Math.round(t));
      const span = +range.max;
      range.style.setProperty('--p', (t / span) * 100 + '%');
      const past = sc.events.filter((e) => e.s <= t);
      const cur = past[past.length - 1];
      clock.replaceChildren(h('b', { text: 'T+' + mmss(t) }), h('span', { text: cur ? ` · board ${cur.clock}` : '' }));
      let curEl = null;
      evList.querySelectorAll('.sc-ev').forEach((li) => {
        const e = sc.events[+li.dataset.i];
        li.classList.toggle('is-past', e.s <= t);
        li.classList.toggle('is-cur', e === cur);
        if (e === cur) curEl = li;
      });
      if (curEl && (playing || force)) evList.scrollTop = Math.max(0, curEl.offsetTop - evList.clientHeight / 2);
      const vs = sc.votes.filter((v) => v.s <= t);
      votes.replaceChildren(vs.length ? h('ul.sc-votes', null, vs.map((v) => h('li.sc-vote', null,
        h('span.sc-vote__r', { text: v.role + ' agent' }), sev(v.status), h('span.sc-vote__p', { text: v.pattern.replace(/_/g, ' ') }),
        h('span.sc-vote__m', { text: `${v.latency_s} s · ${v.tokens} tok · NPU` })))) : h('p.sc-muted', { text: 'No agent has answered yet.' }));
      const hasRep = sc.events.some((e) => e.kind === 'reasoner' && e.msg.startsWith('Reasoner v3 report') && e.s <= t);
      if (hasRep !== rep._shown || force) {
        rep._shown = hasRep;
        rep.replaceChildren(hasRep ? h('div', null, h('p.sc-muted.sc-small', { text: 'Final report on the board (after all revisions):' }), reportBlock(sc.final), ui.proof(sc.src[0]))
          : h('p.sc-muted', { text: 'The reasoner has not written its report yet. Play or drag the timeline.' }));
        if (hasRep && !force) live.textContent = 'AI report ready: ' + sc.final.title;
      }
    }
    function frame(now) {
      const dt = (now - last) / 1000; last = now;
      t = Math.min(+range.max, t + dt * speed);
      render();
      if (t >= +range.max) { pause(); return; }
      raf = requestAnimationFrame(frame);
    }
    function play() {
      if (t >= +range.max) t = 0;
      if (reduced()) { t = +range.max; render(true); return; }
      playing = true; playBtn.classList.add('is-playing'); playBtn.setAttribute('aria-label', 'Pause'); playBtn.querySelector('.sc-pl__lbl').textContent = 'Pause';
      last = performance.now(); raf = requestAnimationFrame(frame);
    }
    function pause() {
      playing = false; cancelAnimationFrame(raf); playBtn.classList.remove('is-playing'); playBtn.setAttribute('aria-label', 'Play');
      const l = playBtn.querySelector('.sc-pl__lbl'); if (l) l.textContent = 'Play';
    }
    const jump = (dir) => {
      pause();
      const ss = [...new Set(sc.events.map((e) => e.s))];
      const nx = dir > 0 ? ss.find((s) => s > t + 0.5) : [...ss].reverse().find((s) => s < t - 0.5);
      t = nx != null ? nx : dir > 0 ? +range.max : 0; render(true);
    };
    playBtn.addEventListener('click', () => (playing ? pause() : play()));
    stepBack.addEventListener('click', () => jump(-1));
    stepFwd.addEventListener('click', () => jump(1));
    range.addEventListener('input', () => { pause(); t = +range.value; render(true); });
    speedSel.addEventListener('change', () => { speed = +speedSel.value; });
    cleanups.push(() => cancelAnimationFrame(raf));

    el.append(h('section.sec', null,
      ui.secHead('Scenario player', 'Replay a scenario on its real timings',
        'Four scenarios fed to the board on 28-29 Nov 2026 (feeder5). Every line is the board incident timeline; agent votes and the report appear when they happened. Drag the timeline or press play.'),
      pills(d.items.map((x) => ({ id: x.id, label: x.label, color: x.verdict === 'wrong' ? 'var(--bad)' : 'var(--good)' })), sc.id, setScenario, 'Scenario'),
      kpiBox, verdictBox,
      h('div.sc-pl.sc-rv', null,
        h('div.sc-pl__bar', null, playBtn, stepBack, stepFwd, clock, h('label.sc-pl__spd', null, h('span.sc-muted', { text: 'speed' }), speedSel)),
        h('div.sc-pl__track', null, marks, range),
        h('div.sc-pl__grid', null,
          h('div.sc-pl__col', null, h('span.label', { text: 'Board timeline' }), evList),
          h('div.sc-pl__col', null, h('span.label', { text: 'Agent votes (NPU)' }), votes, h('span.label.sc-pl__lab2', { text: 'AI report' }), rep))),
      live,
      h('p.sc-hint', null, 'Scenario start uses the feeder laptop clock (board +2 s). ', fileChip('player'))));
    setScenario(sc.id);
  }

  /* ---------------- 3. AI report gallery ---------------- */
  async function reports(el) {
    const d = await load('reports');
    const order = { wrong: 0, flawed: 1, policy: 2, guard: 3, ok: 4 };
    const items = [...d.items].sort((a, b) => (order[a.flag] - order[b.flag]) || (b.capture - a.capture) || b.created.localeCompare(a.created));
    let f = 'all';
    const grid = h('div.sc-reps');
    const cards = items.map((it) => {
      const c = h('article.sc-rep.sc-rv', { 'data-flag': it.flag, style: `--c:${(FLAG[it.flag] || FLAG.ok).c}` },
        h('div.sc-rep__top', null, h('span.sc-mono', { text: it.id }), h('span.sc-muted.sc-small', { text: it.created.slice(0, 16) + (it.fast_path ? ' · fast path' : '') }), flagChip(it.flag, it.flag_title)),
        reportBlock(it.final, { short: it.flag === 'ok' }),
        it.flag_note ? h('p.sc-rep__note', { text: it.flag_note }) : null,
        it.guards.length ? h('details.sc-rep__g', null, h('summary', { text: `Guard lines in the timeline (${it.guards.length})` }), h('ul', null, it.guards.map((g) => h('li', { text: g })))) : null,
        h('div.sc-rep__foot', null, h('span.sc-muted.sc-small', { text: `${it.n_sensors} sensor(s) · ${it.domains.join(', ')} · ${it.npu_calls} NPU calls · ${it.approval}` }), ui.proof(it.src)));
      return c;
    });
    grid.append(...cards);
    const apply = () => cards.forEach((c) => { c.hidden = !(f === 'all' || c.dataset.flag === f || (f === 'bad' && ['wrong', 'flawed'].includes(c.dataset.flag))); });
    const cnt = d.counts || {};
    el.append(h('section.sec', null,
      ui.secHead('AI report gallery', 'Real reports, marked honestly',
        'Every incident report on the board at the end of the capture, as the reasoner wrote it. Where it was wrong, or a guard had to step in, the card says so.'),
      h('div.grid-4.sc-kpis', null,
        ui.stat('Reports', String(d.items.length), `${d.items.length - d.items.filter((x) => x.capture).length} older + ${d.items.filter((x) => x.capture).length} from the 28 Nov capture`, { source: d.meta.source_files }),
        ui.stat('Wrong', String(cnt.wrong || 0), 'sensor fault reported as critical CO2', { source: d.meta.source_files }),
        ui.stat('Right verdict, wrong reason', String(cnt.flawed || 0), 'pH: TDS read as a second pH meter', { source: d.meta.source_files }),
        ui.stat('Guard-repaired / policy-rejected', `${cnt.guard || 0} / ${cnt.policy || 0}`, 'severity or fault guard changed the AI output', { source: d.meta.source_files })),
      h('div.sc-bar', null, pills([{ id: 'all', label: 'All', count: d.items.length },
        { id: 'bad', label: 'Wrong or flawed', color: 'var(--bad)', count: (cnt.wrong || 0) + (cnt.flawed || 0) },
        { id: 'guard', label: 'Guard applied', color: 'var(--accent)', count: cnt.guard || 0 },
        { id: 'policy', label: 'Policy-rejected', color: 'var(--warn)', count: cnt.policy || 0 },
        { id: 'ok', label: 'As written', color: 'var(--good)', count: cnt.ok || 0 }], 'all', (id) => { f = id; apply(); }, 'Filter reports'), fileChip('reports')),
      grid));
  }

  /* ---------------- 4. Chat & voice ---------------- */
  async function chat(el) {
    const d = await load('chat');
    const shots = d.live.map((x) => ({ shot: x.shot, cap: 'Chat: ' + x.q, src: x.src }));
    const bubble = (q, a, meta) => h('div.sc-chat', null,
      h('p.sc-chat__q', { text: q }), h('div.sc-chat__a', null, h('p', { text: a }), meta ? h('div.sc-chat__meta', null, meta) : null));
    const GROUPS = [
      { id: 'hinglish', title: 'Hinglish', lead: 'Mixed Hindi-English questions, before and after the fixes. The night run answered the wrong incident; the fix says the id does not exist.' },
      { id: 'refusal', title: 'Refusals and prompt injection', lead: 'The assistant only reads data: actions, off-topic requests and injection attempts are refused.' },
      { id: 'fixed', title: 'Fixed overnight', lead: 'Same question, night run vs fixed build.' },
      { id: 'model', title: 'Model answers', lead: 'Questions the router cannot answer from one tool go to the model; it calls read-only tools.' },
    ];
    el.append(
      h('section.sec', null,
        ui.secHead('Chat', 'Asking the board, during a live critical',
          'Questions typed into the Campus Assistant on the board while the pH and heat scenarios were running (28-29 Nov). The answers are transcribed from the screenshots.'),
        h('div.sc-live', null, d.live.map((x, i) => h('article.sc-live__c.sc-rv', null,
          h('div.sc-live__shot', null, phone(x.shot, 'Chat screenshot: ' + x.q, shots, i)),
          h('div.sc-live__txt', null, h('span.sc-tag', { text: x.tag }), bubble(x.q, x.a), ui.proof(x.src)))))),
      ...GROUPS.map((g) => h('section.sec', null,
        ui.secHead(null, g.title, g.lead),
        h('div.grid-2', null, d.battery.filter((b) => b.group === g.id).map((b) => h('article.sc-tr.sc-rv', null,
          h('span.sc-tag', { text: b.build }),
          bubble(b.q, b.a, [h('span', { text: b.ms == null ? 'router' : `${b.ms < 1000 ? b.ms + ' ms' : (b.ms / 1000).toFixed(1) + ' s'}` }),
            ...(b.tools.length ? b.tools : ['no tool']).map((t) => h('code', { text: t }))]),
          ui.proof(b.src)))))),
      h('section.sec', null,
        ui.secHead('Voice', 'Voice in, voice out, all on the board',
          'Push-to-talk on the board mic; whisper transcribes, the chat answers, Piper speaks the answer. No network.'),
        h('div.grid-2', null,
          h('div.sc-voice.sc-rv', null, h('h3', { text: 'Voice in: whisper' }), d.voice.in.map((x) => kv(x.k, x.v, x.src))),
          h('div.sc-voice.sc-rv', null, h('h3', { text: 'Voice out: Piper' }), d.voice.out.map((x) => kv(x.k, x.v, x.src)))),
        ui.callout('muted', d.voice.no_clip),
        h('div.sc-vshots', null, d.voice.shots.map((s, i) => h('figure.sc-fig', null,
          phone(s.shot, s.cap, d.voice.shots, i), h('figcaption', null, s.cap, ' ', ui.proof(s.src)))))),
      h('section.sec', null,
        ui.secHead(null, `Chat sessions on the board (${d.sessions.length})`, 'Titles of the sessions stored on the board at the end of the capture (the messages themselves stay on the board).'),
        h('ul.sc-sess', null, d.sessions.map((s) => h('li', null, h('span.sc-mono', { text: s.id }), h('span', { text: s.title }), h('span.sc-muted', { text: s.when })))),
        h('p.sc-hint', null, fileChip('chat'))));
  }

  /* ---------------- 5. Before / after ---------------- */
  async function beforeAfter(el) {
    const d = await load('beforeafter');
    function slider(it) {
      let pos = 50;
      const after = h('div.sc-ba__after', null, pimg(it.after.shot, 'After: ' + it.after.cap, true));
      const handle = h('div.sc-ba__handle', { 'aria-hidden': 'true' }, h('span'));
      const box = h('div.sc-ba__box', {
        role: 'slider', tabindex: 0, 'aria-label': `${it.title}: before / after`, 'aria-valuemin': 0, 'aria-valuemax': 100,
        'aria-valuenow': 50, 'aria-valuetext': 'half before, half after',
      }, h('div.sc-ba__before', null, pimg(it.before.shot, 'Before: ' + it.before.cap, true)), after, handle,
      h('span.sc-ba__tag.sc-ba__tag--b', { text: 'Before' }), h('span.sc-ba__tag.sc-ba__tag--a', { text: 'After' }));
      const set = (p) => {
        pos = Math.max(0, Math.min(100, p));
        after.style.clipPath = `inset(0 0 0 ${pos}%)`;
        handle.style.left = pos + '%';
        box.setAttribute('aria-valuenow', String(Math.round(pos)));
        box.setAttribute('aria-valuetext', pos <= 2 ? 'after' : pos >= 98 ? 'before' : `${Math.round(pos)} % before`);
      };
      const fromEv = (e) => { const r = box.getBoundingClientRect(); set(((e.clientX - r.left) / r.width) * 100); };
      box.addEventListener('pointerdown', (e) => { box.setPointerCapture(e.pointerId); fromEv(e); box._drag = true; });
      box.addEventListener('pointermove', (e) => { if (box._drag) fromEv(e); });
      box.addEventListener('pointerup', () => { box._drag = false; });
      box.addEventListener('pointercancel', () => { box._drag = false; });
      box.addEventListener('keydown', (e) => {
        const step = e.shiftKey ? 25 : 5;
        if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') set(pos - step);
        else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') set(pos + step);
        else if (e.key === 'Home') set(0);
        else if (e.key === 'End') set(100);
        else return;
        e.preventDefault();
      });
      set(50);
      return h('article.sc-ba.sc-rv', null,
        h('h3.sc-ba__title', { text: it.title }),
        box,
        h('div.sc-ba__caps', null,
          h('p', null, h('b', { text: 'Before. ' }), it.before.cap, ' ', ui.proof(it.before.src)),
          h('p', null, h('b', { text: 'After. ' }), it.after.cap, ' ', ui.proof(it.after.src))),
        it.fix ? h('p.sc-ba__fix', null, h('span.label', { text: 'Fix' }), ' ', it.fix, ' ', ui.proof(it.src)) : null);
    }
    el.append(
      h('section.sec', null,
        ui.secHead('Before / after', 'What the night fixes changed, on the same board',
          'Screens from the 27 Nov night run next to the same screens after the 121 owner decisions were fixed. Drag the handle, or focus it and use the arrow keys.'),
        h('div.sc-bas', null, d.items.map(slider))),
      h('section.sec', null,
        ui.secHead(null, 'The numbers', 'Measured on the board before and after the fixes (same feeder scenario).'),
        h('div.sc-tbl-wrap.sc-rv', null, h('table.sc-tbl', null,
          h('thead', null, h('tr', null, ['Finding', 'Before', 'After', 'Source'].map((x) => h('th', { scope: 'col', text: x })))),
          h('tbody', null, d.numbers.map((r) => h('tr', null, h('td', { text: r.finding }), h('td.sc-tbl__b', { text: r.before }), h('td.sc-tbl__a', { text: r.after }), h('td', null, ui.proof(r.src))))))),
        h('p.sc-hint', null, fileChip('beforeafter'))));
  }

  /* ---------------- 6. Screenshot gallery ---------------- */
  async function screens(el) {
    const d = await load('gallery');
    const G = [{ id: 'all', label: 'All' }, { id: 'home', label: 'Home' }, { id: 'incidents', label: 'Incident list' },
      { id: 'incident', label: 'Incident detail' }, { id: 'pages', label: 'History, map, sensors' }, { id: 'chat', label: 'Chat' }];
    const grid = h('div.sc-gal');
    let cur = 'all';
    function draw() {
      const list = d.items.filter((x) => cur === 'all' || x.group === cur);
      grid.replaceChildren(...list.map((x, i) => h('figure.sc-gal__i', null,
        phone(x.shot, x.cap, list, i),
        h('figcaption', null, h('span', { text: x.cap }), h('span.sc-muted.sc-small', { text: x.minute != null ? `capture minute ${x.minute}` : 'chat' })))));
    }
    el.append(h('section.sec', null,
      ui.secHead('Screenshots', 'The app on the board, 28-29 Nov 2026',
        `${d.items.length} screens from the capture run (23:39 to 01:04 IST, 1080 x 2400, resized). Open one for full size; arrow keys move between screens.`),
      h('div.sc-bar', null, pills(G.map((g) => ({ ...g, count: g.id === 'all' ? d.items.length : d.items.filter((x) => x.group === g.id).length })), 'all', (id) => { cur = id; draw(); }, 'Screen group'), fileChip('gallery')),
      grid));
    draw();
  }

  /* ---------------- 7. Board site tree ---------------- */
  async function siteTree(el) {
    const d = await load('tree');
    const byId = new Map(d.items.map((n) => [n.id, n]));
    const kids = new Map();
    for (const n of d.items) if (n.parent) { if (!kids.has(n.parent)) kids.set(n.parent, []); kids.get(n.parent).push(n); }
    const ORDER = { campus: 0, building: 1, floor: 2, room: 3, equipment: 4, sensor: 5 };
    for (const l of kids.values()) l.sort((a, b) => (ORDER[a.kind] - ORDER[b.kind]) || String(a.name || a.id).localeCompare(String(b.name || b.id)));
    const links = new Map();
    for (const l of d.links) for (const id of [l.from, l.to]) { if (!links.has(id)) links.set(id, []); links.get(id).push(l); }
    const KC = { campus: 'var(--accent)', building: 'var(--t-timeline)', floor: 'var(--t-latency)', room: 'var(--dom-air)', equipment: 'var(--t-hardware)', sensor: 'var(--good)' };
    const label = (n) => n.kind === 'sensor' ? `${n.device} · ${n.metric}` : (n.name || n.id);
    const countBelow = (id) => (kids.get(id) || []).reduce((a, c) => a + 1 + countBelow(c.id), 0);
    const detail = h('aside.sc-tree__detail', { 'aria-live': 'polite' }, h('p.sc-muted', { text: 'Select a node to see what it is and how it is linked.' }));
    const nodeEls = new Map();
    function row(n) {
      const btn = h('button.sc-node', { type: 'button', style: `--c:${KC[n.kind]}`, onclick: () => select(n.id) },
        h('i', { 'aria-hidden': 'true' }), h('span.sc-node__n', { text: label(n) }),
        h('span.sc-node__k', { text: n.kind }), n.live ? h('span.sc-live-b', { text: 'live' }) : null);
      return btn;
    }
    function build(n, depth) {
      const ch = kids.get(n.id) || [];
      let el2;
      if (ch.length) {
        const det = h('details.sc-tn', { open: depth < 1 });
        const sum = h('summary', null, row(n), h('span.sc-node__c', { text: String(countBelow(n.id)) }));
        det.append(sum, h('div.sc-tn__kids', null, ch.map((c) => build(c, depth + 1))));
        el2 = det;
      } else el2 = h('div.sc-tn.sc-tn--leaf', null, row(n));
      el2.dataset.id = n.id;
      el2._search = [n.id, n.name, n.device, n.metric, n.location, n.kind, n.card].filter(Boolean).join(' ').toLowerCase();
      nodeEls.set(n.id, el2);
      return el2;
    }
    function select(id) {
      const n = byId.get(id);
      if (!n) return;
      tree.querySelectorAll('.sc-node.is-sel').forEach((b) => b.classList.remove('is-sel'));
      const e = nodeEls.get(id); if (e) e.querySelector('.sc-node').classList.add('is-sel');
      const path = []; let p = n; while (p) { path.unshift(p); p = byId.get(p.parent); }
      const ls = links.get(id) || [];
      detail.replaceChildren(...[
        h('span.sc-tag', { text: n.kind + (n.live ? ' · live in the capture' : '') }),
        h('h3', { text: label(n) }),
        h('p.sc-crumb', null, path.flatMap((x, i) => [i ? ' › ' : '', h('button.sc-crumb__b', { type: 'button', text: x.name || x.id, onclick: () => reveal(x.id) })])),
        n.location ? kv('Location', n.location) : null,
        n.etype ? kv('Equipment type', n.etype) : null,
        n.card ? kv('Limit card', n.card) : null,
        n.inferred ? kv('Inferred', n.why || 'yes') : null,
        kv('Below it', String(countBelow(id))),
        ls.length ? h('div', null, h('span.label', { text: `Links (${ls.length})` }), h('ul.sc-links', null, ls.slice(0, 30).map((l) => {
          const other = l.from === id ? l.to : l.from;
          const o = byId.get(other);
          return h('li', null, h('code', { text: l.type }), ' ', l.from === id ? '→ ' : '← ',
            h('button.sc-crumb__b', { type: 'button', text: o ? label(o) : other, onclick: () => reveal(other) }), l.why ? h('span.sc-muted.sc-small', { text: ' · ' + l.why }) : null);
        }))) : null,
        ui.proof(['proofs/2026-11-28_site_capture/api/site.json'])].filter(Boolean));
    }
    function reveal(id) {
      let p = byId.get(id);
      while (p) { const e = nodeEls.get(p.id); if (e && e.tagName === 'DETAILS' && p.id !== id) e.open = true; p = byId.get(p.parent); }
      const e = nodeEls.get(id);
      if (e) { e.hidden = false; const b = e.querySelector('.sc-node'); b.focus({ preventScroll: true }); b.scrollIntoView({ block: 'nearest' }); }
      select(id);
    }
    const rootNode = d.items.find((n) => n.kind === 'campus');
    const tree = h('div.sc-tree__list', { role: 'group', 'aria-label': 'Site tree' }, build(rootNode, 0));
    const status = h('span.sc-count');
    const search = h('input.sc-search', { type: 'search', placeholder: 'Search: KH, pH, AC-KH03, tank ...', 'aria-label': 'Search the site tree', autocomplete: 'off' });
    function filter(q) {
      q = q.trim().toLowerCase();
      if (!q) { nodeEls.forEach((e) => { e.hidden = false; }); status.textContent = `${d.items.length} nodes`; return; }
      const hit = new Set();
      for (const n of d.items) if (nodeEls.get(n.id)._search.includes(q)) { let p = n; while (p) { hit.add(p.id); p = byId.get(p.parent); } }
      nodeEls.forEach((e, id) => { e.hidden = !hit.has(id); if (hit.has(id) && e.tagName === 'DETAILS') e.open = true; });
      status.textContent = `${[...hit].filter((id) => nodeEls.get(id)._search.includes(q)).length} match(es)`;
    }
    search.addEventListener('input', () => filter(search.value));
    const setAll = (o) => nodeEls.forEach((e, id) => { if (e.tagName === 'DETAILS') e.open = o || id === rootNode.id; });
    const k = d.kinds;
    el.append(h('section.sec', null,
      ui.secHead('Board site tree', 'Campus → building → level → equipment and sensors',
        'The site model the board uses to group incidents and attach related sensors (saved on the board, ' + String(d.saved || '').slice(0, 10) + '). Links say which equipment serves, feeds or supplies what.'),
      h('div.grid-4.sc-kpis', null,
        ui.stat('Buildings', String(k.building || 0), `${k.floor || 0} levels, ${k.room || 0} rooms`, { source: d.meta.source_files }),
        ui.stat('Equipment', String(k.equipment || 0), 'meters, AC units, pumps, tanks', { source: d.meta.source_files }),
        ui.stat('Live devices', String(d.live_devices), 'fed during the capture', { source: d.meta.source_files }),
        ui.stat('Links', String(d.links.length), 'serves, outdoor-for, supplies, feeds', { source: d.meta.source_files })),
      h('div.sc-bar', null, h('label.sc-search-w', null, search), h('button.btn', { type: 'button', text: 'Expand all', onclick: () => setAll(true) }),
        h('button.btn', { type: 'button', text: 'Collapse', onclick: () => setAll(false) }), status, fileChip('tree')),
      h('div.sc-tree', null, tree, detail)));
    filter('');
    select(rootNode.id);
  }

  /* ---------------- 8. Q&A ---------------- */
  async function qa(el) {
    const d = await load('qa');
    el.append(h('section.sec', null,
      ui.secHead('Q&A', 'Answers refreshed against the latest evidence',
        'Questions whose old answers had stale numbers (or were missing), re-answered from the research and production data and the 28 Nov board capture. The full question bank stays on the Q&A page.'),
      h('div.sc-qas', null, d.items.map((x) => h('article.sc-qa.sc-rv', null,
        h('div.sc-qa__hd', null, h('h3', { text: x.q }), h('span.sc-flag', { style: `--c:${x.status === 'new' ? 'var(--accent)' : 'var(--good)'}`, text: x.status })),
        h('p.sc-qa__a', { text: x.answer }),
        x.old ? h('details.sc-qa__old', null, h('summary', { text: 'Previous answer' }), h('p', { text: x.old })) : null,
        ui.proof(x.src)))),
      h('div.sc-bar', null, h('a.btn', { href: '#/qa', text: 'Open the full Q&A →' }), fileChip('qa'))));
  }
}
