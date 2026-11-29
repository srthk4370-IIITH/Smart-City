// Research section (stream R). One view per sub-tab (ctx.sub), each rendered from data/site/research_*.json.
// Every chart block -> interactive ECharts card, every item block -> cards/table, every number -> a source chip.
export default function mount(ctx) {
  const { root, ui, h, data } = ctx;
  const tabs = ui.SECTIONS.research;
  ui.subtabs(root, tabs, ctx.sub);
  const tab = tabs.find((t) => t.id === ctx.sub) || tabs[0];
  const body = root.querySelector('[data-slot="body"]');
  body.dataset.tab = tab.id;

  const FILES = {
    journey: ['research_journey', 'research_paper'], accuracy: ['research_accuracy'], latency: ['research_latency'],
    datasets: ['research_datasets', 'research_paper'], hardware: ['research_hardware'], 'didnt-work': ['research_negatives'],
    safety: ['research_safety'], impact: ['research_impact'], decisions: ['research_decisions'],
  };

  // ---------- helpers ----------
  let nCharts = 0;
  const blk = (d, id) => (d.blocks || []).find((b) => b.meta && b.meta.id === id);
  const files = (b) => [].concat((b && b.meta && b.meta.source_files) || []);
  const fmtV = (v) => (typeof v === 'number' ? v.toLocaleString('en-US') : String(v));
  const sec = (eyebrow, title, lead, ...kids) => h('section.sec.rs-sec', null, ui.secHead(eyebrow, title, lead), ...kids);

  /** Intro: the question, what we found, why it matters. */
  const intro = (q, found, why, src) => h('div.rs-qfw', null,
    [['Question', q], ['What we found', found], ['Why it matters', why]].map(([k, v], i) =>
      h(`div.rs-qfw__cell${i === 1 ? '.is-found' : ''}`, null, h('span.label', { text: k }), h('p', { text: v }))),
    src ? h('div.rs-qfw__src', null, ui.proof(src)) : null);

  /** Chart card from a chart block. o = {type, span, claim, why, title, unit, series(fn), opts, chartMeta} */
  const chartCard = (b, o = {}) => {
    if (!b || !b.series) return null;
    const m = b.meta;
    const type = o.type || (typeof m.chart === 'string' ? m.chart : (m.chart && m.chart.type)) || 'bar';
    const series = o.series ? o.series(b.series) : b.series;
    const ds = { meta: { ...m, unit: o.unit ?? m.unit, chart: { type, ...(o.chartMeta || {}) } }, series };
    const opts = { ...(m.x && !o.chartMeta?.x ? { xName: m.x } : {}), ...(o.opts || {}) };
    const card = ui.card({ claim: o.claim || m.claim || m.title, why: o.why, span: o.span || 6,
      source: { files: o.files || files(b) }, chart: { type, data: ds, opts } });
    card.classList.add('rs-chart');
    card.prepend(h('span.label.rs-chart__title', { text: o.title || m.title }));
    if (m.caveat) card.append(h('p.rs-caveat', { text: m.caveat }));
    nCharts++;
    return card;
  };
  /** Inline dataset chart (built here from item blocks). */
  const inlineCard = (meta, series, o = {}) => chartCard({ meta, series }, o);

  /** Item block -> cards. o = {kind: good|bad|warn, cols: 2|3|4} */
  const itemCards = (b, o = {}) => !b ? null : h(`div.rs-items.grid-${o.cols || 3}`, null, b.items.map((it) =>
    h(`article.rs-item${o.kind ? '.rs-item--' + o.kind : ''}`, null,
      h('span.rs-item__label', { text: it.label }),
      it.value != null ? h('span.rs-item__value.num', { text: fmtV(it.value) }) : null,
      it.body ? h('p.rs-item__body', { text: it.body }) : null,
      h('div.rs-item__foot', null, ui.proof(it.source || files(b))))));

  /** Item block -> table (label | value | detail | source). */
  const itemTable = (b, head = ['', 'Value', 'Detail']) => !b ? null : h('div.rs-table-wrap', null, h('table.rs-table', null,
    h('thead', null, h('tr', null, [...head, 'Source'].map((t) => h('th', { text: t })))),
    h('tbody', null, b.items.map((it) => h('tr', null,
      h('th', { scope: 'row', text: it.label }),
      h('td.num.rs-strong', { text: it.value != null ? fmtV(it.value) : '' }),
      h('td', { text: it.body || '' }),
      h('td', null, ui.proof(it.source || files(b))))))));

  const stats = (list) => h('div.grid-4.rs-kpis', null, list.map(([label, value, note, src, accent]) =>
    ui.stat(label, value, note, { source: src, accent })));
  const grid = (...kids) => h('div.grid.rs-grid', null, ...kids.flat().filter(Boolean));
  const figure = (f) => ui.figure(String(f.src).replace(/^pages\//, ''), f.caption, { source: f.source });
  const link = (href, text) => h('a.btn-island.btn-island--ghost.rs-link', { href }, text,
    h('span.btn-island__icon', { 'aria-hidden': 'true', html: '<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M4 12 12 4M6 4h6v6"/></svg>' }));
  const hwSrc = (b, re) => (b && (b.items.find((it) => re.test(it.label)) || {}).source) || files(b);

  // ---------- views ----------
  const VIEWS = {};

  VIEWS.journey = ([J, P]) => {
    const ms = (blk(J, 'research_journey_milestones') || { items: [] }).items;
    const KEY = /94%|82\.6|Evaluation day|deployed|v5|79\.1|frozen|no shape/i;
    const byMonth = {};
    for (const it of ms) (byMonth[(it.date || '').slice(0, 7)] ||= []).push(it);
    const monthName = (ym) => new Date(ym + '-01T00:00:00Z').toLocaleString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });
    const tl = h('div.rs-tl', null, Object.entries(byMonth).map(([ym, its]) => h('div.rs-tl__month', null,
      h('h3.rs-tl__mhd', { text: monthName(ym) }),
      h('ol.tl', null, its.map((it) => h(`li.tl__item${KEY.test(it.label) ? '.is-key' : ''}`, null,
        h('span.tl__when', { text: new Date(it.date + 'T00:00:00Z').toLocaleString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' }) }),
        h('span.tl__title', { text: it.label.charAt(0).toUpperCase() + it.label.slice(1) }),
        h('span.rs-tl__src', null, ui.proof(it.source))))))));

    const rqs = blk(P, 'research_paper_rqs');
    const rqCards = !rqs ? null : h('div.rs-rq', null, rqs.items.map((it, i) => h(`article.rs-rq__card${i < 3 ? '.is-rq' : ''}`, null,
      h('span.rs-rq__tag', { text: i < 3 ? it.label.split(' ')[0] : 'Also' }),
      h('h3', { text: i < 3 ? it.label.split(' ').slice(1).join(' ') : it.label }),
      h('span.rs-rq__value.num', { text: fmtV(it.value) }),
      h('p', { text: it.body }), ui.proof(it.source))));

    const rq3 = blk(P, 'research_paper_rq3');
    const rq3Series = rq3 ? [{ name: 'trigger', role: 'alt', points: rq3.series[0].points.map((p) => ({
      ...p, label: p.x, x: +(p.esc_rate * 100).toFixed(1),
      role: p.x === 'domains>=2' ? 'ours' : p.x === 'oracle' ? 'ref' : undefined })) }] : [];

    return [
      sec('Journey', 'Ten weeks from a spec to a board-verified study',
        J.meta.claim + '. Every step below links to the file that records it.',
        intro('Can a small on-device system read a whole campus of sensors, decide what matters, and explain it, with no cloud?',
          'Yes. A fine-tuned 3B model per domain on the NPU plus a 4B cross-domain reasoner gets label and severity both right 79.1 % of the time (Set B, today\'s app logic, 29 Nov), three times the cheap path (25.5 %), with 97.4 % severity and 0/88 missed criticals.',
          'Privacy, offline operation and seconds-level response come from staying on the board; the study shows when the extra reasoner is worth its cost.',
          files(J).slice(0, 4)),
        h('div.rs-journey', null, tl)),
      sec('Paper', 'When should an edge system escalate to a reasoner?',
        P.meta.claim + '. Three research questions, answered on frozen test sets with no leakage.',
        rqCards,
        grid(
          chartCard(blk(P, 'research_paper_rq2'), { span: 12, opts: { xName: 'flagged domains N' },
            why: 'Bars are both-correct (label and severity); whiskers are bootstrap 95 % CIs; 2026-11-29 rerun with today\'s guards. "5+ old" is 30 cases from 2 heat families with one gold label, where Mode 2-fair (reasoner without agents) looked best; "5+ new" is 58 cases in 6 families, where it falls to 41.4 % vs 44.8 %. Over all 211 cases the gap is not significant (p = 0.32), and without agents sensor-fault labels drop to 9 % (vs 100 %) and false alarms rise to 24/50 (vs 16/50), so the agents stay.' }),
          chartCard(rq3 && { meta: rq3.meta, series: rq3Series }, { type: 'scatter', span: 12,
            opts: { xName: 'cases escalated (%)', yName: 'both-correct', labels: true, height: 420 },
            why: 'Up and left is better. "Two or more domains" sits on the frontier: near "always" accuracy at 74 % of the cost. Historical run (2026-11-26 logic); the trigger study was not rerun.' }),
          chartCard(blk(P, 'research_paper_rq1_host'), { span: 12, opts: { xName: 'flagged domains' },
            why: 'Host seconds per incident. On the board the full path costs 5-6x the cheap path (18-37 s per incident).' })),
        (P.figures || []).length ? h('div.grid-3.rs-figs', null, P.figures.map(figure)) : null),
    ];
  };

  VIEWS.accuracy = ([A]) => {
    const agents = blk(A, 'research_acc_agents'), rsn = blk(A, 'research_acc_reasoners'), tt = blk(A, 'research_acc_text_table');
    const ladder = (b, kind) => !b ? null : h('ol.rs-ladder', { 'data-kind': kind }, b.items.map((it, i) =>
      h(`li${i === b.items.length - 1 ? '.is-now' : ''}`, null,
        h('span.rs-ladder__n.num', { text: String(i + 1).padStart(2, '0') }),
        h('div.rs-ladder__main', null, h('span.rs-ladder__label', { text: it.label }), h('p', { text: it.body })),
        h('span.rs-ladder__value.num', { text: fmtV(it.value) }), ui.proof(it.source))));
    const cols = (tt && tt.meta.columns) || [];
    const colName = { report: 'Report B / R / C', chat_en: 'Chat B / R / C', tool_chain: 'Tools B / R / C', valid_json: 'Valid JSON', bertscore_report: 'BERTScore report', bertscore_chat: 'BERTScore chat' };
    const cell = (v) => (v == null ? '—' : Array.isArray(v) ? v.join(' / ') : fmtV(v));
    const cur = blk(A, 'research_acc_current'), hist = blk(A, 'research_acc_historical');
    const curTable = (b, head, key) => !b ? null : h('div.rs-table-wrap', null, h('table.rs-table', null,
      h('thead', null, h('tr', null, head.map((t) => h('th', { text: t })))),
      h('tbody', null, b.items.map((it, i) => h(`tr${key && i < 4 ? '.is-ours' : ''}`, null,
        h('th', { scope: 'row', text: it.label }),
        h('td.num.rs-strong', { text: it.value != null ? fmtV(it.value) : '' }),
        h('td', { text: it.body || '' }),
        h('td', { text: (key ? it.model : it.measure) || '' }),
        h('td', null, ui.proof(it.source || files(b))))))));
    const table = !tt ? null : h('div.rs-table-wrap', null, h('table.rs-table.rs-table--metrics', null,
      h('thead', null, h('tr', null, h('th', { text: 'Model' }), cols.map((c) => h('th', { text: colName[c] || c })), h('th', { text: 'Source' }))),
      h('tbody', null, tt.items.map((it) => h(`tr${/deployed/.test(it.label) ? '.is-ours' : ''}`, null,
        h('th', { scope: 'row', text: it.label }), cols.map((c) => h('td.num', { text: cell(it[c]) })), h('td', null, ui.proof(it.source)))))));
    return [
      sec('Accuracy', 'Agents and reasoner, version by version', A.meta.claim + '.',
        intro('How accurate are the on-board models, and did each new version really beat the last?',
          'On today\'s app logic (rerun 29 Nov) the full path gets label and severity both right in 79.1 % of Set B cases (cheap path 25.5 %), severity 97.4 %, label 81.0 %, 0/88 missed criticals. With 58 harder new 5+ cases it is 69.7 %. Agents reach 90.7 % on the NPU; reasoner v5 is best on every text metric.',
          'Each version had to pass a frozen gate before it shipped, so the deployed models are measured, not assumed.', files(A).slice(0, 3)),
        stats([
          ['Agents, pattern on NPU', '90.7 %', 'htpd Q4_0 on 54 board windows; 100 % valid JSON and policy.', hwSrc(agents, /htpd/), true],
          ['Reasoner v5, BLEU', '43.1', 'Report text vs gold on the frozen gate set (r3c1: 21.7).', files(blk(A, 'research_acc_text_metrics'))],
          ['Full path, both correct', '79.1 %', 'Set B, n = 153, today\'s app logic; severity 97.4 %, cheap path 25.5 %.', files(cur)],
          ['Valid reports on board', '48/50', 'Adaptive thinking vs 20/50 forced schema.', files(blk(A, 'research_acc_valid_rate'))],
        ])),
      sec('Current', 'Current numbers, one table', 'All end-to-end accuracy on this site comes from the 2026-11-29 rerun with today\'s app guards. Older figures are listed below them, each labelled by what it measured.',
        curTable(cur, ['Metric', 'Value', 'Test set', 'Model / date', 'Source'], true),
        ui.callout('warn', ['Mode 2-fair (reasoner without agents) is not a better system: its higher both-correct on the original 153 comes mostly from an old 5+ slice of 30 cases from 2 heat families with one gold label. On 211 cases the gap is not significant (p = 0.32); on 58 new 5+ cases it is lower (41.4 vs 44.8 %), sensor-fault labels drop to 9 % (vs 100 %) and false alarms rise to 24/50 (vs 16/50).']),
        h('h3.rs-sub', { text: 'Historical figures (different measures)' }),
        curTable(hist, ['Figure', 'Value', 'What it measured', 'Measure', 'Source'], false)),
      sec('Models', 'Two model families, each with a gate', 'Agents read one domain each; the reasoner reads all flagged domains and writes the report.',
        h('div.grid-2.rs-ladders', null,
          h('div.bezel', null, h('div.bezel__core', null, h('span.label', { text: 'Domain agents (3B)' }), ladder(agents, 'agents'))),
          h('div.bezel', null, h('div.bezel__core', null, h('span.label', { text: 'Reasoner (2B / 4B)' }), ladder(rsn, 'reasoner'))))),
      sec('Metrics', 'Text quality, severity, label and validity', 'BLEU, ROUGE-L and chrF compare the generated report with the gold one; BERTScore checks meaning.',
        grid(
          chartCard(blk(A, 'research_acc_text_metrics'), { span: 12, series: (ss) => {
            const models = [...new Set(ss.flatMap((x) => x.points.map((p) => p.x)))];
            return models.map((m) => ({ name: m, role: /deployed/.test(m) ? 'ours' : 'alt',
              points: ss.map((x) => ({ ...(x.points.find((p) => p.x === m) || {}), x: x.name.replace(' F1 (rescaled)', '') })) }));
          }, why: 'Each newer reasoner improves on the one before; whiskers are 95 % CIs over n = 70 gate cases.' }),
          chartCard(blk(A, 'research_acc_sev_label'), { span: 12, why: 'Full path = agents + reasoner. Mode 2-fair = reasoner without agents. (153) = original Set B, (211) = with 58 new 5+ cases. 2026-11-29 rerun.' }),
          chartCard(blk(A, 'research_acc_valid_rate'), { span: 12, opts: { xName: 'flagged sensors' }, why: 'A report that fails the schema cannot be shown; adaptive thinking fixed it at every N.' })),
        h('h3.rs-sub', { text: 'All text metrics (B / R / C = BLEU / ROUGE-L / chrF)' }), table,
        h('h3.rs-sub', { text: 'Test sets' }), itemTable(blk(A, 'research_acc_testsets'), ['Set', 'Size', 'What it holds'])),
    ];
  };

  VIEWS.latency = ([L]) => {
    const dom = blk(L, 'research_lat_dominates');
    const srcOf = (re) => (dom && (dom.items.find((it) => re.test(it.label)) || {}).source) || files(L);
    // where the time goes: seconds on a log axis
    const budget = [
      ['Sensor time (gate)', 2400, '40-55 min (lower bound shown)', /Sensor time/],
      ['AI report (warm)', 28, '~28 s warm, 78 s cold', /AI report/],
      ['Reasoner decode', 9.1, 'was 23.3 s', /decode/],
      ['Critical fast path', 5.6, 'no NPU', /fast path/],
      ['Reasoner swap-in', 2.8, 'was 3.67 s', /swap/],
      ['One agent call', 2.06, 'was 2.59 s', /agent request/],
    ];
    const budgetCard = inlineCard({ id: 'rs_lat_budget', title: 'Where the time goes (seconds, log scale)', unit: 's',
      claim: 'Waiting for 8 readings takes ~100x longer than all the AI compute',
      source_files: [...new Set(budget.map((b) => srcOf(b[3])))] },
    [{ name: 'time', role: 'ours', points: budget.map(([x, y, note], i) => ({ x, y, note, role: i === 0 ? 'alt' : 'ours' })) }],
    { span: 12, opts: { logY: true, horizontal: true, height: 300 }, why: 'Compute was cut many times over; the gate is a deliberate safety wait, not a bottleneck to optimise away.' });

    const skip = blk(L, 'research_lat_skip_rule');
    const ladderB = blk(L, 'research_lat_ladder');
    const waterfallLadder = !ladderB ? null : itemTable(ladderB, ['Change', 'Effect', 'Check']);
    return [
      sec('Latency', 'Why sensor time dominates', L.meta.claim + '.',
        intro('How fast does an operator get a trustworthy, explained alert, and where does the time actually go?',
          'A critical breach opens an incident in 5.6 s and the AI report follows in ~28 s warm. Ordinary events wait 40-55 min for the 4-of-8 reading gate, which dwarfs compute.',
          'Firing on 1-2 odd readings floods operators with false alarms; the gate trades minutes for trust, and the fast path keeps criticals fast.', files(L).slice(0, 3)),
        stats([
          ['Critical fast path', '5.6', 'Breach to incident, no NPU (2.6 s after a silent gap).', srcOf(/fast path/), true],
          ['AI report (warm)', '~28', 'Reasoner on the NPU; 78 s cold after 4 h idle.', srcOf(/AI report/)],
          ['12-agent incident', '20.7', 'One htpd NPU batch, was ~47 s on Genie.', files(blk(L, 'research_lat_htpd_batch'))],
          ['Sensor gate', '40-55', '4 abnormal of 8 readings at 5-min cadence.', srcOf(/Sensor time/)],
        ].map((r, i) => { r[1] = h('span', null, r[1], h('small', { text: i === 3 ? ' min' : ' s' })); return r; })),
        gateDiagram(srcOf)),
      sec('Budget', 'Compute is small next to the wait', null, grid(budgetCard)),
      sec('Batching', 'Batching and scaling on the board', 'htpd runs every flagged agent in one NPU batch; the reasoner then reads them all.',
        grid(
          chartCard(blk(L, 'research_lat_htpd_batch'), { span: 12, why: 'Same incidents, same models: only the runtime changed.' }),
          chartCard(blk(L, 'research_lat_board_n'), { span: 12, opts: { xName: 'flagged sensors N' },
            why: 'Agents scale ~10 s per flagged sensor; the reasoner grows slowly. ' + (blk(L, 'research_lat_board_n')?.meta.conditions || '') }),
          chartCard(skip, { span: 6, title: 'Skip rule: accuracy and false alarms', series: (s) => s.filter((x) => !/host s/.test(x.name)),
            why: 'Skipping the reasoner when everything says normal cuts false alarms and leaves Set B unchanged (75.2 % in this 2026-11-26 run; 79.1 % on today\'s logic).' }),
          chartCard(skip, { span: 6, title: 'Skip rule: host seconds per case', unit: 's', series: (s) => s.filter((x) => /host s/.test(x.name)).map((x) => ({ ...x, role: 'ours' })),
            claim: 'Skipping also saves time: 20.7 -> 18.9 s per case (host)' })),
        h('h3.rs-sub', { text: 'What made it faster' }), waterfallLadder),
    ];
  };

  /** Explanatory diagram: 8 readings, 4-of-8 gate, early look at k = 3, fast path, then the NPU work. */
  function gateDiagram(srcOf) {
    const bad = new Set([2, 4, 5, 7]); // illustrative abnormal readings
    let k = 0;
    const reads = Array.from({ length: 8 }, (_, i) => {
      const ab = bad.has(i + 1); if (ab) k++;
      const tag = ab && k === 3 ? 'early look' : ab && k === 4 ? 'gate: 4 of 8' : '';
      return h(`li.rs-read${ab ? '.is-bad' : ''}${tag ? '.has-tag' : ''}`, null,
        h('span.rs-read__dot', { 'aria-hidden': 'true' }), h('span.rs-read__t.num', { text: `${i * 5}′` }),
        tag ? h('span.rs-read__tag', { text: tag }) : null);
    });
    const step = (k2, v, t, cls = '') => h(`li.rs-step${cls}`, null, h('span.rs-step__k', { text: k2 }), h('span.rs-step__v', { text: v }), h('span.rs-step__t.num', { text: t }));
    return h('div.bezel.rs-diagram', { role: 'figure', 'aria-label': 'How an incident is opened: the reading gate, early look, fast path and NPU work' }, h('div.bezel__core', null,
      h('div.rs-lane', null,
        h('div.rs-lane__hd', null, h('span.label', { text: 'Normal path · one reading every 5 min' }), h('span.rs-lane__time.num', { text: '40-55 min of sensor time' })),
        h('ol.rs-reads', null, reads),
        h('p.rs-lane__note', { text: 'An incident opens only when 4 of the last 8 readings are abnormal. At 3 the app shows a provisional "early look" badge, but the verdict still waits for the full reading (early AI flipped 22-76 % of verdicts, so it stays off).' }),
        h('ol.rs-steps', null,
          step('Gate opens', 'incident created', 't₀'),
          step('Domain agents', 'all flagged sensors in one NPU batch', '~2 s each'),
          step('Reasoner', 'cross-domain report, grounded', '~28 s'),
          step('Operator', 'approves any action', 'human', '.is-human'))),
      h('div.rs-lane.rs-lane--fast', null,
        h('div.rs-lane__hd', null, h('span.label', { text: 'Fast path · critical limit' }), h('span.rs-lane__time.num', { text: '5.6 s' })),
        h('ol.rs-steps', null,
          step('2 readings', 'past the critical limit', '0 s'),
          step('Incident', 'opens at once, no NPU wait', '5.6 s', '.is-fast'),
          step('AI report', 'follows on the same incident', '+~28 s'))),
      h('div.rs-ratio', null,
        h('div.rs-ratio__bar', { 'aria-hidden': 'true' }, h('i.rs-ratio__sensor', { style: 'flex: 2400' }), h('i.rs-ratio__ai', { style: 'flex: 28' })),
        h('div.rs-ratio__legend', null,
          h('span', null, h('b.is-sensor'), 'sensor time ≥ 40 min'), h('span', null, h('b.is-ai'), 'AI compute ~28 s (≈ 1 %)'),
          ui.proof([srcOf(/Sensor time/), srcOf(/AI report/)].flat())))));
  }

  VIEWS.datasets = ([D, P]) => {
    const sizes = blk(D, 'research_ds_sizes');
    const get = (re) => sizes && sizes.items.find((it) => re.test(it.label));
    const S = (re, label, note, accent) => { const it = get(re) || {}; return [label, fmtV(it.value ?? '—'), note || it.body, it.source, accent]; };
    const leak = blk(D, 'research_ds_leakage');
    return [
      sec('Datasets', 'What the models learned from, and what they were tested on', D.meta.claim + '.',
        intro('Is there enough real data, and are the test numbers honest?',
          '163,567 training rows (mostly synthetic, injected on real campus windows), a year of real data from 174 sensors, and frozen test sets A-F with zero leakage.',
          'A model that saw its test cases would look better than it is; the leakage check makes every accuracy number on this site trustworthy.', files(D).slice(0, 3)),
        stats([
          S(/^Training rows/, 'Training rows', 'Agents + reasoner, deployed models.', true),
          S(/^Synthetic/, 'Synthetic rows', 'Injected / generated events on real windows.'),
          S(/^Real training/, 'Real rows', 'Derived: total minus synthetic.'),
          S(/^Campus/, 'Campus data', '8 domains, 12 months of IIIT-H sensors.'),
        ]),
        h('h3.rs-sub', { text: 'Splits and held-out data' }),
        itemCards(sizes && { ...sizes, items: sizes.items.filter((it) => !/^(Training rows|Synthetic|Real training|Campus)/.test(it.label)) }, { cols: 3 }),
        h('div.rs-cta', null, h('p', { text: 'Browse the real readings, breaches and training windows behind these numbers.' }), link('#/rawdata', 'Open the raw data explorer'))),
      sec('Leakage', 'Leakage check: test cases never seen in training', 'Checked across case ids, prompt hashes, dates and evidence blocks for sets A, B, D and F.',
        leak ? h('div.rs-checks', null, leak.items.map((it) => h(`div.rs-check${/PASS/.test(it.value) || it.value === 0 ? '.is-ok' : '.is-info'}`, null,
          h('span.rs-check__v.num', { text: fmtV(it.value) }), h('span.rs-check__l', null, h('b', { text: it.label }), ' ', it.body), ui.proof(it.source)))) : null,
        h('h3.rs-sub', { text: 'Frozen paper test sets' }), itemTable(blk(P, 'research_paper_sets'), ['Set', 'Cases', 'What it holds'])),
      sec('Studies', 'Window and placement studies', 'How much history should an agent read, and how early can it be trusted?',
        grid(
          chartCard(blk(D, 'research_ds_window_study'), { span: 12, chartMeta: { highlight_x: '4 h' },
            why: '4 h was chosen. Longer windows dilute the event; shorter ones lack context. Whiskers: Wilson 95 % CIs, n = 369.' }),
          chartCard(blk(D, 'research_ds_placement'), { span: 12, chartMeta: { highlight_x: '40 min' },
            why: 'Young events are hard to read: this is why the app refines its report at 1.5 h and 3 h, and why the gate waits.' }))),
    ];
  };

  VIEWS.hardware = ([H]) => {
    const SHORT = [[/laptop NF4/, 'Host fine-tune (NF4)'], [/first NPU/, '1st NPU export'], [/MSE/, '+ MSE clipping'], [/diagnostic/, 'Diag: int4 w, fp act'],
      [/^GPTQ int4, fp/, 'GPTQ, fp act (host)'], [/base activation/, 'GPTQ + base ranges'], [/Kaggle/, 'GPTQ + recalibrated'], [/recalibrated, BOS/, '+ BOS fix'],
      [/published/, 'Live, published ranges'], [/54 windows/, 'Live, 54 windows']];
    const shortQ = (x) => (SHORT.find(([re]) => re.test(x)) || [0, x])[1];
    const steps = blk(H, 'research_hw_steps');
    return [
      sec('Edge hardware', 'Making a fine-tuned model run right on the NPU', H.meta.claim + '.',
        intro('Does a model fine-tuned on a laptop keep its accuracy on the Qualcomm Hexagon NPU?',
          'The first device run fell from 94 % to 54-67 %. Most of the gap was a double-BOS prompt bug and the runtime, not 4-bit weights: htpd Q4_0 reaches 90.7 %, and the board matches the host 207/208.',
          'Once board = host is proven, cheap host runs can stand in for slow board runs, and every accuracy number transfers to the real device.', files(H).slice(0, 3)),
        stats([
          ['On the NPU now', '90.7 %', 'Pattern, htpd Q4_0, 54 board windows.', hwSrc(steps, /htpd/), true],
          ['First device run', '54-67 %', 'Genie w4a16, before the fixes.', hwSrc(steps, /First device/)],
          ['Board = host', '207/208', 'Rows agree, v2 agents, host Q4_0 vs board.', hwSrc(blk(H, 'research_hw_parity'), /Host Q4_0/)],
          ['Decode roof', '49.3 GB/s', '~84 % of the 59 GB/s NPU DMA ceiling.', hwSrc(blk(H, 'research_hw_parity'), /Decode roof/)],
        ]),
        steps ? h('ol.rs-path', null, steps.items.map((it, i) => h(`li${i === steps.items.length - 1 ? '.is-now' : ''}`, null,
          h('span.rs-path__v.num', { text: fmtV(it.value) }), h('span.rs-path__l', { text: it.label }), h('p', { text: it.body }), ui.proof(it.source)))) : null),
      sec('NPU', 'Quantisation and runtimes, measured', null,
        grid(
          chartCard(blk(H, 'research_hw_quant'), { span: 12, opts: { horizontal: true, height: 440 },
            series: (ss) => ss.map((x) => ({ ...x, role: 'alt', points: x.points.map((p) => ({ ...p, label: p.x, x: shortQ(p.x) })) })),
            why: 'Pattern accuracy per export step, with Wilson 95 % CIs. Blue = the deployed path; the other bars are steps and diagnostics on the way.' }),
          chartCard(blk(H, 'research_hw_engines'), { span: 12, why: 'Moving from Genie to llama.cpp Hexagon (htpd) unlocked batching without losing accuracy (n = 54, p = 0.45).' })),
        h('h3.rs-sub', { text: 'Board vs host, thermals, bandwidth' }), itemCards(blk(H, 'research_hw_parity'), { cols: 4 })),
    ];
  };

  VIEWS['didnt-work'] = ([N]) => [
    sec("What didn't work", 'Important negatives, kept on the record', N.meta.claim + '.',
      intro('Which promising ideas did the evidence reject?',
        'Early AI before the gate, retrieval of past incidents, a label-bias prompt, two reasoner fine-tunes, lookahead decoding and a local text judge all failed a pre-set bar. New 5+ event families remain weak (44.8 % both-correct), partly from ambiguous gold labels.',
        'Each rejection kept a worse or riskier model off the board; the bar was fixed before the run, so nothing was tuned to pass.', files(N).slice(0, 3)),
      itemCards(blk(N, 'research_neg_items'), { kind: 'bad', cols: 3 })),
    sec('Early AI', 'Early AI before the gate flips too many verdicts', 'Could the AI judge an event from the first 3-7 readings instead of waiting for 8?',
      grid(
        chartCard(blk(N, 'research_neg_early_ai'), { span: 12, opts: { xName: 'readings seen k' },
          why: 'Share of early verdicts that differ from the full 8-reading verdict, per event shape. The dashed line is the 15 % limit; no shape gets under it.' })),
      (N.figures || []).length ? h('div.grid-2.rs-figs', null, N.figures.map(figure)) : null,
      ui.callout('warn', ['Result: early AI stays off. The app shows an "early look" badge at 3 readings, and the full reading is made independently.'])),
  ];

  VIEWS.safety = ([S]) => {
    const items = blk(S, 'research_safe_items');
    const pg = blk(S, 'research_safe_policy_gate');
    return [
      sec('Safety', 'Grounded reports, guarded actions', S.meta.claim + '.',
        intro('How do we stop a small model from inventing facts or taking unsafe actions?',
          'A policy gate checks every report against the evidence; transparent repairs save 74 % of rejected reports; the skip rule cuts false alarms 42 -> 12 %; no action runs without a person.',
          'Operators can trust what they read, and a wrong report never turns into an automatic action.', files(S).slice(0, 3)),
        itemCards(items, { cols: 3 })),
      sec('Evidence', 'Guards, measured', null,
        grid(
          chartCard(pg, { span: 4, title: 'Repairs, not rejection', series: (s) => s.slice(0, 1),
            why: 'Mechanical slips are repaired in the open; nothing is invented.' }),
          chartCard(pg, { span: 4, title: 'Grounding after fine-tune (host)', claim: 'Evidence valid: 100 % fine-tuned vs 34.7 % base',
            series: (s) => s.slice(1).map((x) => ({ ...x, points: x.points.map((p) => ({ ...p, role: p.x === 'fine-tuned' ? 'ours' : 'alt' })) })),
            why: 'n = 150 windows; the base model cites evidence that is not there.' }),
          chartCard(blk(S, 'research_safe_agree'), { span: 4, why: 'Corroborated heat must read as critical; a guard remains as backstop.' })),
        ui.callout('good', ['Human in the loop: every suggested action needs operator approval. There is no actuation path from the model.'])),
    ];
  };

  VIEWS.impact = ([I]) => {
    const eo = blk(I, 'research_impact_edge_offline');
    const bytes = eo && eo.series.find((s) => /bytes/.test(s.name));
    return [
      sec('Impact', 'From thousands of breaches to a few explained incidents', I.meta.claim + '.',
        intro('What does this change for the people who run the campus?',
          '20,538 raw threshold breaches become 2,190 persistent critical ones; false alarms fall from 43 % to 27 % at the same detection, and each incident arrives explained, across domains, on the board.',
          'Operators stop drowning in alarms, see the cause in seconds, and keep raw data on campus.', files(I).slice(0, 3)),
        stats([
          ['Breaches -> critical', h('span', null, '2,190', h('small', { text: ' of 20,538' })), 'Persistent (>= 8 readings) and critical, 2025.', 'Website/data/use_case/uc_breaches_need_action.json', true],
          ['False alarms', h('span', null, '27 %', h('small', { text: ' vs 43 %' })), 'Agents vs threshold rules, same 78 % detection.', files(blk(I, 'research_impact_alert_reduction'))],
          ['Campus watched', '174', 'Sensors, 33.2 M readings, 8 domains.', files(blk(I, 'research_impact_coverage'))],
          ['Bytes off campus', h('span', null, bytes ? fmtV(bytes.points[0].y) : '0', h('small', { text: ' per incident' })), 'Inference, checks and storage stay on the board.', files(eo)],
        ])),
      sec('Evidence', 'Use cases, measured', null,
        grid(
          chartCard(blk(I, 'research_impact_breaches_need_action'), { span: 12, why: 'Most breaches are blips. Only lasting ones pass the gate; the critical ones take the fast path.' }),
          chartCard(blk(I, 'research_impact_alert_reduction'), { span: 6, opts: { horizontal: true }, why: 'Same real windows; whiskers are Wilson 95 % CIs.' }),
          chartCard(blk(I, 'research_impact_time_to_insight'), { span: 6, opts: { horizontal: true }, why: 'Seconds from alert to an explained, evidence-cited report.' }),
          chartCard(blk(I, 'research_impact_cross_domain'), { span: 6, opts: { horizontal: true }, why: 'One report connects power, air, HVAC and occupancy instead of four separate alarms.' }),
          chartCard(eo, { span: 6, opts: { horizontal: true }, series: (s) => s.filter((x) => !/bytes/.test(x.name)), why: 'Per agent call: the NPU with batching is ~9x faster than the board GPU.' }),
          chartCard(blk(I, 'research_impact_coverage'), { span: 12, series: (s) => s.slice(0, 1), why: 'HVAC units are half the sensors (87 of 174) and 79 % of the 33.2 M readings.' })),
        h('div.grid-3.rs-uses', null, [
          ['Facilities desk', 'A water pH drift and a pump power spike arrive as one incident with the likely cause and the evidence, not two alarms.'],
          ['Safety officer', 'Critical heat or air readings open an incident in seconds through the fast path, before the AI has finished.'],
          ['Offline campus', 'If the network is down the board keeps watching, reasoning and reporting; only reports go to the fog when it returns.'],
        ].map(([t, b]) => h('article.rs-use', null, h('span.label', { text: 'Example use case (illustrative, not a measured result)' }), h('h3', { text: t }), h('p', { text: b }))))),
    ];
  };

  VIEWS.decisions = ([R]) => {
    const b = blk(R, 'research_decisions_items');
    return [
      sec('Decisions', 'Research decisions and their evidence', R.meta.claim + '.',
        intro('Which model, data and method choices shaped the system?',
          `${b ? b.items.length : 0} project decisions, each taken on a measured result rather than a preference.`,
          'Anyone can check why the system looks the way it does, and what would make us change it.', files(R).slice(0, 3)),
        b ? h('ol.rs-dec', null, b.items.map((it, i) => h('li.rs-dec__item', null,
          h('span.rs-dec__n.num', { text: String(i + 1).padStart(2, '0') }),
          h('div.rs-dec__main', null, h('h3', { text: it.label }), h('p', null, h('span.rs-dec__ev', { text: 'Evidence' }), it.body)),
          ui.proof(it.source)))) : null,
        h('div.rs-cta', null, h('p', { text: 'The full decisions log also lists what was rejected and why.' }), link('#/decisions', 'Open the decisions log'))),
    ];
  };

  // ---------- render ----------
  body.append(h('div.rs-loading', { role: 'status', text: 'Loading…' }));
  let cleanup = () => {};
  let alive = true;
  Promise.all((FILES[tab.id] || []).map((f) => data.json(`site/${f}.json`)))
    .then((docs) => {
      if (!alive) return;
      let nodes;
      try { nodes = VIEWS[tab.id](docs); } catch (e) { nodes = [ui.callout('bad', 'This view could not be drawn: ' + e.message)]; }
      body.replaceChildren(...[].concat(nodes).filter(Boolean));
      body.dataset.charts = String(nCharts);
      cleanup = ui.reveal(body.querySelectorAll('.rs-qfw, .kpi, .card, .rs-item, .rs-rq__card, .tl__item, .rs-dec__item, .rs-diagram, .rs-path li, .rs-use, .figure'));
    })
    .catch((e) => { if (alive) body.replaceChildren(ui.callout('bad', 'Data for this view is missing: ' + e.message)); });
  return () => { alive = false; cleanup(); };
}
