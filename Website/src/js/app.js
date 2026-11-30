// Shell: password gate, island nav (+ mobile sheet), theme toggle, hash router with sub-tabs, encrypted page loader.
import { unlock, lock, hasKey, lockoutRemaining, decryptText, decryptJSON, decryptBytes } from './crypto.js';
import * as charts from './charts.js';
import { createUI, h, PAGES, SECTIONS } from './ui.js';
import { createData } from './data.js';
import * as deck from './deck.js';
import * as search from './search.js';

// header pages + pages reused inside sections (reachable by hash)
const ROUTES = ['home', 'research', 'production', 'showcase', 'deck', 'rawdata', 'decisions', 'qa'];
const DEFAULT = 'home';
const app = document.getElementById('app');
const gate = document.getElementById('gate');
const nav = document.getElementById('nav');
const sheet = document.getElementById('nav-sheet');
const menuBtn = document.getElementById('menu');

let manifest = null;
let glossary = {};
let data = null;
let ui = null;
let current = { cleanup: null, token: 0 };
let palette = null;

// search entries = encrypted build-time index + one entry per page / sub-tab (so titles are findable too)
async function buildSearchEntries() {
  let idx = [];
  try { idx = await decryptJSON('pages/_search.json'); } catch (e) { console.warn('[search] no index in this build'); }
  const tabs = [];
  for (const p of PAGES) {
    if (SECTIONS[p.id]) for (const t of SECTIONS[p.id]) tabs.push({ p: p.id, t: t.id, pt: p.title, tl: t.label, k: 'tab', x: t.label, d: p.title + ' tab', id: '' });
    else tabs.push({ p: p.id, t: '', pt: p.title, tl: '', k: 'tab', x: p.title, d: p.sub || '', id: '' });
  }
  return tabs.concat(idx);
}

// ---------------------------------------------------------------- gate
function showGate(msg, isError) {
  document.body.classList.add('locked');
  const m = gate.querySelector('.gate__msg');
  m.textContent = msg || '';
  m.classList.toggle('is-error', !!isError);
  const input = gate.querySelector('input');
  input.value = '';
  setTimeout(() => input.focus(), 0);
}

gate.querySelector('form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const input = gate.querySelector('input');
  const btn = gate.querySelector('button');
  const msg = gate.querySelector('.gate__msg');
  const pw = input.value;
  if (!pw) return;
  const wait = lockoutRemaining();
  if (wait > 0) { msg.textContent = `Too many tries. Wait ${Math.ceil(wait / 1000)} s.`; msg.classList.add('is-error'); return; }
  btn.disabled = true; input.disabled = true;
  msg.classList.remove('is-error'); msg.textContent = 'Checking…';
  try {
    const r = await unlock(pw);
    if (r.ok) {
      msg.textContent = '';
      await enter();
      return;
    }
    msg.classList.add('is-error');
    if (r.reason === 'wrong') {
      const w = lockoutRemaining();
      msg.textContent = w > 0 ? `That password is not right. Try again in ${Math.ceil(w / 1000)} s.` : 'That password is not right.';
    } else if (r.reason === 'wait') msg.textContent = `Too many tries. Wait ${Math.ceil(r.wait / 1000)} s.`;
    else msg.textContent = 'The site files are from a different build. Reload the page.';
  } catch (err) {
    msg.classList.add('is-error');
    msg.textContent = 'Could not check the password (' + err.message + ').';
  } finally {
    btn.disabled = false; input.disabled = false;
    if (document.body.classList.contains('locked')) { input.select(); input.focus(); }
  }
});

document.getElementById('lock').addEventListener('click', () => {
  document.body.classList.add('locked'); // stops the router before the key goes away
  app.replaceChildren();
  lock();
  deck.forget();
  location.hash = '';
  location.reload();
});

// ---------------------------------------------------------------- theme + mobile menu
document.getElementById('theme').addEventListener('click', () => {
  const next = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', next);
  try { localStorage.setItem('site-theme', next); } catch (e) { /* storage blocked: theme lasts this visit */ }
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', next === 'light' ? '#f4f4f1' : '#0a0b0d');
  // charts read colours from CSS tokens at draw time: redraw the page in the new theme
  if (!document.body.classList.contains('locked')) route({ keepScroll: true });
});

function setMenu(open) {
  menuBtn.setAttribute('aria-expanded', String(open));
  menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  if (open) { sheet.hidden = false; requestAnimationFrame(() => sheet.classList.add('is-open')); document.body.style.overflow = 'hidden'; }
  else { sheet.classList.remove('is-open'); document.body.style.overflow = ''; setTimeout(() => { if (!sheet.classList.contains('is-open')) sheet.hidden = true; }, 360); }
}
menuBtn.addEventListener('click', () => setMenu(menuBtn.getAttribute('aria-expanded') !== 'true'));
sheet.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menuBtn.getAttribute('aria-expanded') === 'true') { setMenu(false); menuBtn.focus(); } });
matchMedia('(min-width: 761px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });

// ---------------------------------------------------------------- after unlock
async function enter() {
  try {
    [manifest, glossary] = await Promise.all([
      decryptJSON('pages/_manifest.json'),
      decryptJSON('pages/_glossary.json').catch(() => ({})),
    ]);
  } catch (err) {
    lock();
    showGate('Session expired. Enter the password again.', true);
    return;
  }
  data = createData();
  ui = createUI({ data, glossary });
  ui._asset = asset;
  if (!palette) {
    palette = search.createPalette({ loadIndex: buildSearchEntries, go: (hash) => { location.hash = hash; }, pages: PAGES });
    document.addEventListener('click', (e) => { const b = e.target.closest('[data-open-search]'); if (b) { e.preventDefault(); palette.show(); } });
    document.getElementById('search').addEventListener('click', () => palette.show());
  }
  setTimeout(() => palette.preload(), 1500);
  window.SITE = { charts, ui, data, deck, search }; // handy in the console
  document.body.classList.remove('locked');
  route();
}

// ---------------------------------------------------------------- router
function parseHash() {
  const raw = (location.hash || '').replace(/^#\/?/, '');
  const [pathPart, queryPart = ''] = raw.split('?');
  const parts = pathPart.split('/').filter(Boolean).map((x) => { try { return decodeURIComponent(x); } catch (e) { return x; } });
  const page = ROUTES.includes(parts[0]) ? parts[0] : DEFAULT;
  const params = page === parts[0] ? parts.slice(1) : [];
  // sections: first param is the sub-tab (unknown -> first tab)
  let sub = null;
  if (SECTIONS[page]) {
    const tabs = SECTIONS[page];
    sub = tabs.some((t) => t.id === params[0]) ? params[0] : tabs[0].id;
  }
  return { page, params, sub, query: Object.fromEntries(new URLSearchParams(queryPart)) };
}

function setNav(page) {
  const p = PAGES.find((x) => x.id === page);
  const navPage = (p && p.parent) || page;
  document.querySelectorAll('#nav a.nav__item, #nav-sheet a').forEach((a) => {
    if (a.dataset.page === navPage) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  document.title = (p && page !== 'home' ? p.title + ' · ' : '') + 'Edge AI evidence';
}

const MIME = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', svg: 'image/svg+xml', gif: 'image/gif', json: 'application/json', pdf: 'application/pdf' };
const assetUrls = new Map();
async function asset(path) {
  if (assetUrls.has(path)) return assetUrls.get(path);
  const bytes = await decryptBytes('pages/' + path);
  const url = URL.createObjectURL(new Blob([bytes], { type: MIME[path.split('.').pop().toLowerCase()] || 'application/octet-stream' }));
  assetUrls.set(path, url);
  return url;
}

async function route(opts) {
  if (document.body.classList.contains('locked')) return;
  const keepScroll = !!(opts && opts.keepScroll);
  const y = window.scrollY;
  const { page, params, sub, query } = parseHash();
  const token = ++current.token;
  // tear down the previous page
  if (typeof current.cleanup === 'function') { try { current.cleanup(); } catch (e) { console.error(e); } }
  current.cleanup = null;
  if (ui) ui._hideTip();
  charts.disposeIn(app);
  setNav(page);

  const entry = manifest.pages[page];
  const root = h('div.page', { id: 'page-' + page, 'data-page': page });
  if (!entry) {
    app.replaceChildren(root);
    root.append(ui.coming(page, 'This page is not in this build.'));
    return;
  }
  app.replaceChildren(h('div.loading', null, h('span.label', { text: 'Loading' })));
  try {
    const [html, js, css] = await Promise.all([
      entry.html ? decryptText(`pages/${page}.html`) : '',
      entry.js ? decryptText(`pages/${page}.js`) : null,
      entry.css ? decryptText(`pages/${page}.css`) : null,
    ]);
    if (token !== current.token) return; // user navigated away meanwhile
    root.innerHTML = html;
    if (css) root.prepend(h('style', { text: css }));
    app.replaceChildren(root);
    window.scrollTo(0, 0);
    const cleanups = [];
    const ctx = {
      root, page, params, sub, query, data, charts, ui, h, deck, glossary,
      asset, nav: (hash) => { location.hash = hash; },
      onCleanup: (fn) => cleanups.push(fn),
    };
    if (js) {
      const url = URL.createObjectURL(new Blob([js], { type: 'text/javascript' }));
      try {
        const mod = await import(url);
        if (token !== current.token) return;
        if (typeof mod.default === 'function') {
          const ret = await mod.default(ctx);
          if (typeof ret === 'function') cleanups.push(ret);
        }
      } finally { URL.revokeObjectURL(url); }
    }
    current.cleanup = () => cleanups.forEach((f) => f());
    if (keepScroll) requestAnimationFrame(() => window.scrollTo(0, y));
    ui.enhanceTerms(root);
    if (page !== 'home') {
      const tb = search.mountTabSearch(root, sub ? (SECTIONS[page].find((t) => t.id === sub) || {}).label : (PAGES.find((x) => x.id === page) || {}).title);
      current.cleanup = () => { cleanups.forEach((f) => f()); tb.destroy(); };
    }
    if (!keepScroll && (query.at || query.hl)) cleanups.push(search.jumpAfterRender(root, query, null));
    // move focus to the page for keyboard and screen-reader users (not on first load)
    const focusTarget = root.querySelector('h1, .statement, .anchor') || root;
    if (route._moved) { focusTarget.tabIndex = -1; focusTarget.focus({ preventScroll: true }); }
    route._moved = true;
  } catch (err) {
    if (token !== current.token || document.body.classList.contains('locked')) return;
    console.error('[router] ' + page + ': ' + (err && (err.stack || err.message)));
    if (String(err.message).includes('locked') || err.name === 'OperationError') { lock(); showGate('Enter the password again.', true); return; }
    root.replaceChildren(ui.coming(page, 'This page failed to load.'), h('p.muted', { text: err.message }));
    app.replaceChildren(root);
  }
}
window.addEventListener('hashchange', () => route());

// ---------------------------------------------------------------- boot
(async function boot() {
  if (hasKey()) await enter();
  else showGate('');
})();
