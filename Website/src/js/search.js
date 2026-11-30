// Site search: fuzzy engine + block extractor (shared by the build-time crawl and the browser) + per-tab bar + global palette.
// The global index (pages/_search.json.enc) is produced by build/make_index.js from the rendered pages with extractBlocks(),
// then encrypted like every other page file. Nothing here ships protected text in plain.
import { h } from './ui.js';

// ------------------------------------------------------------------ fuzzy engine
export const norm = (s) => s.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
const WORD = /\p{N}+(?:[.,]\p{N}+)+|[\p{L}\p{N}]+/gu;
/** [{w: normalised word, i: offset, n: length}] */
export function wordsOf(s) {
  const out = [];
  let m;
  WORD.lastIndex = 0;
  while ((m = WORD.exec(s))) out.push({ w: norm(m[0]), i: m.index, n: m[0].length });
  return out;
}
export const tokensOf = (q) => wordsOf(q).map((x) => x.w);

/** Optimal-string-alignment distance, bails out above max. */
function osa(a, b, max) {
  const la = a.length, lb = b.length;
  if (Math.abs(la - lb) > max) return max + 1;
  let p2 = null, p1 = new Array(lb + 1), cur = new Array(lb + 1);
  for (let j = 0; j <= lb; j++) p1[j] = j;
  for (let i = 1; i <= la; i++) {
    cur[0] = i;
    let rowMin = i;
    for (let j = 1; j <= lb; j++) {
      const c = a.charCodeAt(i - 1) === b.charCodeAt(j - 1) ? 0 : 1;
      let v = Math.min(p1[j] + 1, cur[j - 1] + 1, p1[j - 1] + c);
      if (p2 && i > 1 && j > 1 && a.charCodeAt(i - 1) === b.charCodeAt(j - 2) && a.charCodeAt(i - 2) === b.charCodeAt(j - 1)) v = Math.min(v, p2[j - 2] + 1);
      cur[j] = v;
      if (v < rowMin) rowMin = v;
    }
    if (rowMin > max) return max + 1;
    p2 = p1; p1 = cur; cur = new Array(lb + 1);
  }
  return p1[lb];
}

/** How well does word w satisfy query token t (0 = no match). */
export function wordScore(t, w, last) {
  if (w === t) return 3;
  const L = t.length;
  if (L >= 2 && w.startsWith(t) && (last || L >= 3)) return 2.2;
  if (L >= 3 && w.includes(t)) return 1.4;
  if (L < 4 || /\d/.test(t)) return 0;
  const max = L >= 8 ? 2 : 1;
  if (Math.abs(w.length - L) <= max) {
    const d = osa(t, w, max);
    if (d <= max) return 1.7 - 0.35 * d;
  }
  if (last && w.length > L && L >= 5 && osa(t, w.slice(0, L), 1) <= 1) return 1;
  return 0;
}

/** Build a searchable index over entries {x: text, h: heading, ...}. */
export function buildIndex(entries) {
  const vocab = new Map(); // word -> [[entry, inHeading], ...]
  entries.forEach((e, k) => {
    const seen = new Set();
    const add = (text, hd) => {
      for (const { w } of wordsOf(text)) {
        const key = w + (hd ? '#h' : '');
        if (seen.has(key)) continue;
        seen.add(key);
        let a = vocab.get(w);
        if (!a) vocab.set(w, (a = []));
        a.push(hd ? k + 0.5 : k); // fractional marks "in heading"
      }
    };
    add((e.x || '') + ' ' + (e.d || ''), false);
    add(e.h || '', true);
    if (e.k === 'tab') add(e.x || '', true);
  });
  const words = [...vocab.keys()];
  return { entries, vocab, words };
}

export function search(index, query, limit = 80) {
  const toks = tokensOf(query);
  if (!toks.length) return [];
  const { entries, vocab, words } = index;
  const perTok = toks.map((t, ti) => {
    const last = ti === toks.length - 1;
    const m = new Map(); // entry -> best weight
    for (const w of words) {
      const s = wordScore(t, w, last);
      if (!s) continue;
      for (const v of vocab.get(w)) {
        const k = Math.floor(v), hd = v !== k;
        const sc = s * (hd ? 1.8 : 1);
        if (!m.has(k) || m.get(k) < sc) m.set(k, sc);
      }
    }
    return m;
  });
  const need = toks.length >= 3 ? toks.length - 1 : toks.length;
  const cand = new Map();
  perTok.forEach((m) => { for (const k of m.keys()) cand.set(k, (cand.get(k) || 0) + 1); });
  const nq = norm(query).trim();
  const out = [];
  for (const [k, c] of cand) {
    if (c < need) continue;
    let sc = 0;
    for (const m of perTok) sc += m.get(k) || 0;
    const e = entries[k];
    if (c === toks.length) sc += 1.5;
    if (toks.length > 1 && norm(e.x || '').includes(nq)) sc += 3;
    if (e.k === 'h') sc += 1.2;
    if (e.k === 'tab') sc += 1.5;
    sc -= Math.min(1, (e.x || '').length / 2500);
    out.push({ e, k, score: sc });
  }
  out.sort((a, b) => b.score - a.score || a.k - b.k);
  return out.slice(0, limit);
}

/** Split text into [string, isHit] parts around the best window for the query tokens. */
export function snippet(text, query, span = 150) {
  const toks = tokensOf(query);
  const ws = wordsOf(text);
  const hits = ws.filter((x) => toks.some((t, ti) => wordScore(t, x.w, ti === toks.length - 1)));
  if (!hits.length) return [[text.length > span ? text.slice(0, span).trimEnd() + '…' : text, false]];
  let start = Math.max(0, hits[0].i - 45);
  if (start > 0) { const sp = text.indexOf(' ', start); if (sp > -1 && sp < hits[0].i) start = sp + 1; }
  const end = Math.min(text.length, start + span);
  const parts = [];
  let pos = start;
  if (start > 0) parts.push(['…', false]);
  for (const x of hits) {
    if (x.i < start) continue;
    if (x.i + x.n > end) break;
    if (x.i > pos) parts.push([text.slice(pos, x.i), false]);
    parts.push([text.slice(x.i, x.i + x.n), true]);
    pos = x.i + x.n;
  }
  if (pos < end) parts.push([text.slice(pos, end), false]);
  if (end < text.length) parts.push(['…', false]);
  return parts;
}

// ------------------------------------------------------------------ block extraction (DOM -> searchable blocks, with anchors)
const BLOCKY = 'div,section,article,ul,ol,table,thead,tbody,p,li,tr,h1,h2,h3,h4,h5,h6,header,figure,nav,details,dl,dd,dt,aside,form,main,footer,pre,blockquote,summary,figcaption';
const SKIP_TAG = new Set(['SCRIPT', 'STYLE', 'SVG', 'CANVAS', 'NOSCRIPT', 'TEMPLATE', 'SELECT', 'OPTION', 'INPUT', 'TEXTAREA', 'IFRAME', 'BUTTON', 'IMG', 'VIDEO']);
const FORCE_LEAF = new Set(['P', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'TR', 'FIGCAPTION', 'SUMMARY', 'DT']);
const HEADING = new Set(['H1', 'H2', 'H3', 'H4']);
const clean = (s) => s.replace(/\s+/g, ' ').trim();
const TIGHT = new Set(['SUB', 'SUP', 'MARK', 'ABBR', 'WBR']);
/** textContent with a space at element boundaries (so <b>Data</b><span>163k</span> does not glue words). */
function textOf(el) {
  let out = '';
  for (const c of el.childNodes) {
    if (c.nodeType === 3) out += c.nodeValue;
    else if (c.nodeType === 1) {
      const t = c.tagName.toUpperCase();
      if (SKIP_TAG.has(t) || c.getAttribute('aria-hidden') === 'true' || c.classList.contains('sr-only')) continue;
      out += TIGHT.has(t) ? textOf(c) : ' ' + textOf(c) + ' ';
    }
  }
  return out;
}
const tidy = (s) => clean(s).replace(/\s+([,.;:%)\]])/g, '$1');
const alnum = /[\p{L}\p{N}]/u;
function fnv(s) { let x = 2166136261; for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return (x >>> 0).toString(36); }

/** Walk root, return [{el, id, text, h, k}] and give every block element a stable id (hash of its text) if it has none. */
export function extractBlocks(root) {
  const out = [];
  const used = new Map();
  let heading = '';
  const claim = (el, text) => {
    if (el.id) return el.id;
    const base = 'sx-' + fnv(norm(text).slice(0, 200));
    const n = used.get(base) || 0;
    used.set(base, n + 1);
    el.id = n ? base + '-' + n : base;
    return el.id;
  };
  const push = (el, text, k) => {
    text = tidy(text);
    if (text.length < 2 || !alnum.test(text)) return;
    out.push({ el, id: claim(el, text), text, h: heading, k });
  };
  const leafText = (el) => {
    if (el.tagName === 'TR') return [...el.children].map((c) => tidy(textOf(c))).filter(Boolean).join(' · ');
    return textOf(el);
  };
  const visit = (el) => {
    if (SKIP_TAG.has(el.tagName.toUpperCase()) || el.hidden) return;
    if (el.classList && (el.classList.contains('tsb') || el.classList.contains('subtabs') || el.classList.contains('sr-only'))) return;
    if (el.getAttribute('aria-hidden') === 'true') return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const tag = el.tagName;
    if (HEADING.has(tag)) { const t = tidy(textOf(el)); if (t) heading = t; push(el, t, 'h'); return; }
    if (FORCE_LEAF.has(tag) || !el.querySelector(BLOCKY)) { push(el, leafText(el), 'p'); return; }
    // container: own text nodes, then children in order
    let buf = '';
    const flush = () => { if (tidy(buf).length >= 3) push(el, buf, 'p'); buf = ''; };
    for (const c of el.childNodes) {
      if (c.nodeType === 3) buf += c.nodeValue;
      else if (c.nodeType === 1) { flush(); visit(c); }
    }
    flush();
  };
  visit(root);
  return out;
}

/** Find the element for a stored entry: by id, else by text prefix. */
export function findBlock(root, id, text) {
  const blocks = extractBlocks(root);
  const hit = blocks.find((b) => b.id === id);
  if (hit) return hit.el;
  if (text) {
    const t = norm(text).slice(0, 60);
    const b = blocks.find((x) => norm(x.text).startsWith(t));
    if (b) return b.el;
  }
  return null;
}

// ------------------------------------------------------------------ highlighting (CSS Custom Highlight API: no DOM changes)
const HL = typeof CSS !== 'undefined' && CSS.highlights && typeof Highlight !== 'undefined';
export function clearHighlights() { if (HL) { CSS.highlights.delete('srch'); CSS.highlights.delete('srch-cur'); } }
export function highlight(rootEl, query, curEl) {
  if (!HL) return 0;
  clearHighlights();
  const toks = tokensOf(query);
  if (!toks.length || !rootEl) return 0;
  const all = [], cur = [];
  const cache = new Map();
  const ok = (w) => {
    let v = cache.get(w);
    if (v === undefined) { v = toks.some((t, ti) => wordScore(t, w, ti === toks.length - 1) > 0); cache.set(w, v); }
    return v;
  };
  const tw = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => {
      const p = n.parentElement;
      if (!p || SKIP_TAG.has(p.tagName.toUpperCase()) || p.closest('.tsb,.subtabs,[aria-hidden="true"]')) return NodeFilter.FILTER_REJECT;
      return n.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
    },
  });
  let n;
  while ((n = tw.nextNode())) {
    for (const x of wordsOf(n.nodeValue)) {
      if (!ok(x.w)) continue;
      const r = new Range();
      r.setStart(n, x.i); r.setEnd(n, x.i + x.n);
      all.push(r);
      if (curEl && curEl.contains(n)) cur.push(r);
    }
  }
  if (all.length) CSS.highlights.set('srch', new Highlight(...all));
  if (cur.length) CSS.highlights.set('srch-cur', new Highlight(...cur));
  return all.length;
}

// ------------------------------------------------------------------ jumping
function openAncestors(el) { for (let p = el; p; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true; }
export function reveal(el) {
  if (!el) return;
  openAncestors(el);
  el.classList.add('sx-target');
  el.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  setTimeout(() => el.classList.remove('sx-target'), 2600);
}

/** After a route renders: scroll to #at / hint, highlight the query. Waits for async content (up to ~6 s). */
export function jumpAfterRender(root, query, onDone) {
  const at = query.at, hl = query.hl || '', hint = query.hint || '';
  if (!at && !hl) return () => {};
  let done = false, tries = 0, timer = 0;
  const attempt = () => {
    if (done) return;
    tries++;
    const el = at ? findBlock(root, at, hint) : null;
    if (el || tries > 24) {
      done = true;
      mo.disconnect();
      if (el) { reveal(el); highlight(root, hl, el); } else if (hl) highlight(root, hl, null);
      if (onDone) onDone(el);
    }
  };
  const mo = new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(attempt, 250); });
  mo.observe(root, { childList: true, subtree: true });
  setTimeout(attempt, 120);
  const iv = setInterval(() => { if (done) clearInterval(iv); else attempt(); }, 250);
  return () => { done = true; mo.disconnect(); clearInterval(iv); clearTimeout(timer); };
}

// ------------------------------------------------------------------ per-tab search bar
const ICON = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>';
const isTyping = (e) => { const t = e.target; return t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)); };

export function mountTabSearch(root, tabLabel) {
  const input = h('input', { type: 'search', autocomplete: 'off', spellcheck: 'false', 'aria-label': 'Search this tab', placeholder: `Search ${tabLabel || 'this page'}` });
  const count = h('span.tsb__count', { 'aria-live': 'polite' });
  const prev = h('button.tsb__nav', { type: 'button', 'aria-label': 'Previous match', title: 'Previous (Shift+Enter)', html: '&#8593;' });
  const next = h('button.tsb__nav', { type: 'button', 'aria-label': 'Next match', title: 'Next (Enter)', html: '&#8595;' });
  const kbd = h('kbd.tsb__kbd', { text: '/' });
  const bar = h('div.tsb', { role: 'search' }, h('span.tsb__ic', { html: ICON }), input, count, prev, next, kbd);
  const sub = root.querySelector(':scope > .subtabs');
  if (sub) sub.after(bar); else { const hd = root.querySelector(':scope > .page-hd'); if (hd) hd.after(bar); else root.prepend(bar); }

  let hits = [], pos = -1, blocks = [], idx = null, timer = 0;
  const run = () => {
    const q = input.value.trim();
    bar.classList.toggle('is-active', !!q);
    if (!q) { hits = []; pos = -1; count.textContent = ''; clearHighlights(); return; }
    blocks = extractBlocks(root);
    idx = buildIndex(blocks.map((b) => ({ x: b.text, h: '', k: b.k })));
    const res = search(idx, q, 400);
    // document order is friendlier than score order inside one tab
    hits = res.map((r) => blocks[r.k]).sort((a, b) => (a.el.compareDocumentPosition(b.el) & 4 ? -1 : 1));
    pos = hits.length ? 0 : -1;
    paint(true);
  };
  const paint = (scroll) => {
    const cur = hits[pos] ? hits[pos].el : null;
    count.textContent = hits.length ? `${pos + 1} / ${hits.length}` : 'No match';
    bar.classList.toggle('is-empty', !hits.length);
    highlight(root, input.value, cur);
    document.querySelectorAll('.sx-cur').forEach((x) => x.classList.remove('sx-cur'));
    if (cur) { cur.classList.add('sx-cur'); if (scroll) { openAncestors(cur); cur.scrollIntoView({ block: 'center', behavior: 'auto' }); } }
  };
  const step = (d) => { if (!hits.length) return; pos = (pos + d + hits.length) % hits.length; paint(true); };
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 120); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); if (input.value.trim() && !hits.length) run(); else step(e.shiftKey ? -1 : 1); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); step(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); step(-1); }
    else if (e.key === 'Escape') { e.preventDefault(); if (input.value) { input.value = ''; run(); } else input.blur(); }
  });
  prev.addEventListener('click', () => step(-1));
  next.addEventListener('click', () => step(1));
  const onKey = (e) => {
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !isTyping(e) && !document.querySelector('.sxp.is-open')) {
      e.preventDefault(); bar.scrollIntoView({ block: 'center' }); input.focus(); input.select();
    }
  };
  document.addEventListener('keydown', onKey);
  return {
    el: bar, input,
    set(q) { input.value = q; run(); },
    destroy() { document.removeEventListener('keydown', onKey); clearTimeout(timer); clearHighlights(); document.querySelectorAll('.sx-cur').forEach((x) => x.classList.remove('sx-cur')); },
  };
}

// ------------------------------------------------------------------ global palette
export function createPalette({ loadIndex, go, pages }) {
  let index = null, loading = null, results = [], sel = -1, open = false, lastFocus = null;
  const input = h('input', { type: 'search', autocomplete: 'off', spellcheck: 'false', 'aria-label': 'Search the whole site', placeholder: 'Search the whole site (typos are fine)', role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'sxp-list' });
  const list = h('div.sxp__list', { id: 'sxp-list', role: 'listbox' });
  const status = h('div.sxp__status', { 'aria-live': 'polite' });
  const foot = h('div.sxp__foot', { html: '<span><kbd>&uarr;</kbd><kbd>&darr;</kbd> move</span><span><kbd>Enter</kbd> open</span><span><kbd>Esc</kbd> close</span>' });
  const box = h('div.sxp__box', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Site search' },
    h('div.sxp__bar', null, h('span.tsb__ic', { html: ICON }), input), status, list, foot);
  const wrap = h('div.sxp', { hidden: true }, h('div.sxp__veil'), box);
  document.body.append(wrap);

  const ensure = () => {
    if (index) return Promise.resolve(index);
    if (!loading) loading = loadIndex().then((entries) => { index = buildIndex(entries); return index; }).catch((e) => { loading = null; throw e; });
    return loading;
  };
  const label = (e) => `${e.pt}${e.tl ? ' · ' + e.tl : ''}`;
  const hashFor = (e) => {
    const q = [];
    if (e.k !== 'tab' && e.id) q.push('at=' + encodeURIComponent(e.id));
    const term = input.value.trim();
    if (term && e.k !== 'tab') q.push('hl=' + encodeURIComponent(term));
    if (e.k !== 'tab') q.push('hint=' + encodeURIComponent((e.x || '').slice(0, 60)));
    return `#/${e.p}${e.t ? '/' + encodeURIComponent(e.t) : ''}${q.length ? '?' + q.join('&') : ''}`;
  };
  const render = () => {
    list.replaceChildren();
    sel = -1;
    const q = input.value.trim();
    if (!q) { status.textContent = 'Type to search sections, tables, datasets, decisions and Q&A.'; results = []; return; }
    if (!index) { status.textContent = 'Loading the index…'; return; }
    const res = search(index, q, 120);
    results = [];
    if (!res.length) { status.textContent = 'No results. Try fewer or simpler words.'; return; }
    status.textContent = `${res.length}${res.length === 120 ? '+' : ''} result${res.length === 1 ? '' : 's'}`;
    const groups = new Map();
    for (const r of res) {
      const key = label(r.e);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(r);
    }
    let shown = 0;
    for (const [key, rs] of groups) {
      const g = h('div.sxp__group', { role: 'presentation' }, h('div.sxp__ghd', { text: key }));
      for (const r of rs.slice(0, 6)) {
        if (shown >= 60) break;
        const e = r.e;
        const title = e.k === 'tab' ? e.x : (e.h && e.h !== e.x ? e.h : '');
        const sn = h('span.sxp__sn');
        for (const [s, hit] of snippet(e.k === 'tab' ? (e.d || '') : e.x, q)) sn.append(hit ? h('mark', { text: s }) : document.createTextNode(s));
        const row = h('a.sxp__row', { href: hashFor(e), role: 'option', id: 'sxp-r' + results.length }, title ? h('span.sxp__t', { text: title }) : null, sn);
        const i = results.length;
        row.addEventListener('mouseenter', () => choose(i, false));
        row.addEventListener('click', (ev) => { ev.preventDefault(); activate(i); });
        results.push({ e, row });
        g.append(row);
        shown++;
      }
      list.append(g);
    }
    choose(0, false);
  };
  const choose = (i, scroll) => {
    if (!results.length) return;
    sel = (i + results.length) % results.length;
    results.forEach((r, k) => { r.row.setAttribute('aria-selected', String(k === sel)); r.row.classList.toggle('is-sel', k === sel); });
    input.setAttribute('aria-activedescendant', 'sxp-r' + sel);
    if (scroll) results[sel].row.scrollIntoView({ block: 'nearest' });
  };
  const activate = (i) => { const r = results[i]; if (!r) return; const hash = hashFor(r.e); close(true); go(hash); };
  let timer = 0;
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(render, 90); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); choose(sel + 1, true); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); choose(sel - 1, true); }
    else if (e.key === 'Enter') { e.preventDefault(); if (sel >= 0) activate(sel); }
    else if (e.key === 'Escape') { e.preventDefault(); close(); }
    else if (e.key === 'Tab') e.preventDefault();
  });
  wrap.querySelector('.sxp__veil').addEventListener('click', () => close());
  function close(noRefocus) {
    if (!open) return;
    open = false; wrap.classList.remove('is-open'); wrap.hidden = true; document.body.classList.remove('sxp-lock');
    if (!noRefocus && lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function show(q) {
    lastFocus = document.activeElement;
    open = true; wrap.hidden = false; document.body.classList.add('sxp-lock');
    requestAnimationFrame(() => wrap.classList.add('is-open'));
    if (typeof q === 'string') input.value = q;
    status.textContent = 'Loading the index…';
    input.focus(); input.select();
    ensure().then(render).catch(() => { status.textContent = 'Could not load the search index.'; });
  }
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === 'k') {
      if (document.body.classList.contains('locked')) return;
      e.preventDefault(); open ? close() : show();
    } else if (e.key === '/' && !e.ctrlKey && !e.metaKey && !isTyping(e) && !open && !document.body.classList.contains('locked') && document.querySelector('#page-home')) {
      e.preventDefault(); show();
    }
  });
  return { show, close, preload: () => ensure().catch(() => {}), isOpen: () => open };
}
