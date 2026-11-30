// Build-time search index: opens the freshly built (encrypted) dist in headless Chromium, unlocks it with SITE_PASSWORD,
// visits every page / sub-tab and harvests the rendered blocks with the SAME extractor the browser uses (src/js/search.js).
// Output: plain JSON (build.py encrypts it into dist/pages/_search.json.enc and deletes this temp file).
// usage: SITE_PASSWORD=... node build/make_index.js <dist dir> <out.json>
const http = require('http'), fs = require('fs'), path = require('path');

function loadPlaywright() {
  const tries = [process.env.PW_MODULE, 'playwright', 'playwright-core',
    path.join(__dirname, 'node_modules', 'playwright'), path.join(__dirname, 'node_modules', 'playwright-core'),
    'C:/Users/hp/Desktop/Personal-Projects/emailAgent/node_modules/playwright'].filter(Boolean);
  for (const t of tries) { try { return require(t); } catch (e) { /* next */ } }
  throw new Error('playwright not found: npm i playwright-core in Website/build, or set PW_MODULE');
}

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.enc': 'application/octet-stream', '.png': 'image/png' };

(async () => {
  let [dist, out] = process.argv.slice(2); dist = path.resolve(dist);
  const pw = process.env.SITE_PASSWORD;
  if (!dist || !out || !pw) { console.error('usage: SITE_PASSWORD=.. node make_index.js <dist> <out.json>'); process.exit(2); }
  const srv = http.createServer((req, res) => {
    let f = path.join(dist, decodeURIComponent(req.url.split('?')[0]));
    if (f.endsWith(path.sep) || !path.extname(f)) f = path.join(dist, 'index.html');
    if (!f.startsWith(path.resolve(dist))) { res.writeHead(403); return res.end(); }
    fs.readFile(f, (e, b) => { if (e) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); res.end(b); });
  });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const base = 'http://127.0.0.1:' + srv.address().port + '/';
  const { chromium } = loadPlaywright();
  let browser;
  for (const opt of [{}, { channel: 'chrome' }, { channel: 'msedge' }]) {
    try { browser = await chromium.launch(opt); break; } catch (e) { /* next */ }
  }
  if (!browser) { // any Chromium that Playwright downloaded earlier
    const root = path.join(process.env.LOCALAPPDATA || '', 'ms-playwright');
    const dirs = fs.existsSync(root) ? fs.readdirSync(root).filter((d) => /^chromium-\d+$/.test(d)).sort().reverse() : [];
    for (const d of dirs) { const exe = path.join(root, d, 'chrome-win64', 'chrome.exe'); if (fs.existsSync(exe)) { browser = await chromium.launch({ executablePath: exe }); break; } }
  }
  if (!browser) throw new Error('no Chromium/Chrome/Edge found for the search crawl');
  try {
    const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
    const errs = [];
    page.on('pageerror', (e) => errs.push(String(e)));
    await page.goto(base);
    await page.fill('#pw', pw);
    await page.click('.gate button[type=submit]');
    await page.waitForFunction(() => !document.body.classList.contains('locked') && window.SITE, null, { timeout: 90000 });
    const routes = await page.evaluate(() => {
      const { PAGES, SECTIONS } = window.SITE.ui;
      const r = [];
      for (const p of PAGES) {
        if (SECTIONS[p.id]) for (const t of SECTIONS[p.id]) r.push({ p: p.id, t: t.id, pt: p.title, tl: t.label });
        else r.push({ p: p.id, t: '', pt: p.title, tl: '' });
      }
      return r;
    });
    const entries = [];
    for (const r of routes) {
      await page.evaluate((h) => { location.hash = h; }, `#/${r.p}${r.t ? '/' + r.t : ''}`);
      await page.waitForFunction((r2) => { const el = document.querySelector('#app .page'); return el && el.dataset.page === r2.p && !document.querySelector('#app .loading'); }, r, { timeout: 30000 });
      // settle: no DOM mutations for 800 ms (async charts / lazy blocks), at most 10 s
      await page.evaluate(() => new Promise((res) => {
        let t = setTimeout(done, 800); const end = setTimeout(done, 10000);
        const mo = new MutationObserver(() => { clearTimeout(t); t = setTimeout(done, 800); });
        mo.observe(document.getElementById('app'), { childList: true, subtree: true, characterData: true });
        function done() { mo.disconnect(); clearTimeout(t); clearTimeout(end); res(); }
      }));
      const blocks = await page.evaluate(() => window.SITE.search.extractBlocks(document.querySelector('#app .page'))
        .map((b) => ({ id: b.id, x: b.text.slice(0, 600), h: b.h.slice(0, 120), k: b.k })));
      const seen = new Set();
      for (const b of blocks) {
        const key = b.id + '|' + b.x;
        if (seen.has(key)) continue;
        seen.add(key);
        entries.push({ p: r.p, t: r.t, pt: r.pt, tl: r.tl, ...b });
      }
      console.log(`  index ${r.p}/${r.t || '-'}: ${blocks.length} blocks`);
    }
    if (errs.length) console.warn('page errors while indexing: ' + errs.slice(0, 3).join(' | '));
    fs.writeFileSync(out, JSON.stringify(entries));
    console.log(`search index: ${entries.length} entries, ${(fs.statSync(out).size / 1024).toFixed(0)} KB`);
  } finally { await browser.close(); srv.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
