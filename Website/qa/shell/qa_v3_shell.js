// v3 shell QA (stream S): gate, header nav, theme toggle, mobile sheet, sub-tab routing, kept pages, no h-scroll.
//   PUPPETEER=<path to node_modules/puppeteer-core> node qa_v3_shell.js [baseUrl]
// Screenshots + results.json go to qa/shell/v3/. Password: the throwaway test-only-pw.
const path = require('path');
const fs = require('fs');
const puppeteer = require(process.env.PUPPETEER || 'puppeteer-core');

const BASE = process.argv[2] || 'http://127.0.0.1:8080/';
const OUT = path.join(__dirname, 'v3');
fs.mkdirSync(OUT, { recursive: true });
const PW = 'test-only-pw';
const results = { base: BASE, when: new Date().toISOString(), checks: [], console: [] };
const check = (name, ok, detail) => { results.checks.push({ name, ok: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail != null ? '  ' + JSON.stringify(detail) : ''}`); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const SECTIONS = {
  research: ['journey', 'accuracy', 'latency', 'datasets', 'hardware', 'didnt-work', 'safety', 'impact', 'decisions'],
  production: ['architecture', 'features', 'reliability', 'roadmap', 'decisions'],
  showcase: ['incident', 'player', 'reports', 'chat', 'before-after', 'screens', 'site-tree', 'qa'],
};

(async () => {
  const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--no-first-run', '--disable-extensions'] });
  for (const [w, hgt, tag] of [[390, 844, 'phone'], [1366, 768, 'laptop']]) {
    const ctx = await browser.createBrowserContext();
    const page = await ctx.newPage();
    await page.setViewport({ width: w, height: hgt, deviceScaleFactor: 1 });
    page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) results.console.push(`[${tag}] ${m.type()}: ${m.text()}`); });
    page.on('pageerror', (e) => results.console.push(`[${tag}] pageerror: ${e.message}`));
    const settle = async (ms = 900) => { await page.waitForFunction(() => document.querySelector('#app .page') && !document.querySelector('#app .loading'), { timeout: 15000 }); await sleep(ms); };
    const noH = () => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1);

    await page.goto(BASE, { waitUntil: 'networkidle0' });
    check(`[${tag}] gate shown, nav hidden`, await page.evaluate(() => document.body.classList.contains('locked') && getComputedStyle(document.getElementById('nav')).display === 'none'));
    await page.screenshot({ path: path.join(OUT, `gate_${tag}.png`) });
    await page.type('#pw', 'wrong-one');
    await page.click('#gate button[type=submit]');
    await page.waitForFunction(() => /not right|Wait/.test(document.querySelector('.gate__msg').textContent), { timeout: 15000 });
    check(`[${tag}] wrong password rejected`, true);
    await sleep(1500);
    await page.evaluate(() => { localStorage.clear(); });
    await page.reload({ waitUntil: 'networkidle0' });
    await page.type('#pw', PW);
    await page.click('#gate button[type=submit]');
    await settle(1200);
    check(`[${tag}] unlock -> home`, await page.evaluate(() => document.querySelector('#app .page').dataset.page === 'home'));
    check(`[${tag}] home: 4 KPIs`, await page.evaluate(() => document.querySelectorAll('#page-home .kpi').length === 4));
    check(`[${tag}] home: 2 path cards, 9 steps`, await page.evaluate(() => document.querySelectorAll('.path-card').length === 2 && document.querySelectorAll('.mini li').length === 9));
    check(`[${tag}] home no h-scroll`, await noH());
    // scroll through to fire reveals, then full-page shots in both themes
    await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 100)); } window.scrollTo(0, 0); });
    await sleep(1000);
    const theme0 = await page.evaluate(() => document.documentElement.dataset.theme);
    await page.screenshot({ path: path.join(OUT, `home_${tag}_${theme0}.png`), fullPage: true });
    await page.click('#theme');
    await settle(1200);
    await page.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 100)); } window.scrollTo(0, 0); });
    await sleep(1000);
    const theme1 = await page.evaluate(() => document.documentElement.dataset.theme);
    check(`[${tag}] theme toggles`, theme0 !== theme1, { theme0, theme1 });
    await page.screenshot({ path: path.join(OUT, `home_${tag}_${theme1}.png`), fullPage: true });
    await page.reload({ waitUntil: 'networkidle0' });
    await settle();
    check(`[${tag}] theme persists after reload (still unlocked)`, (await page.evaluate(() => document.documentElement.dataset.theme)) === theme1);
    await page.click('#theme'); await settle();

    // header nav (desktop links / mobile sheet)
    if (w < 761) {
      await page.click('#menu'); await sleep(700);
      check(`[${tag}] menu sheet opens`, await page.evaluate(() => document.getElementById('nav-sheet').classList.contains('is-open') && document.getElementById('menu').getAttribute('aria-expanded') === 'true'));
      await page.screenshot({ path: path.join(OUT, `menu_${tag}.png`) });
      await page.click('#nav-sheet a[data-page="research"]'); await settle();
      check(`[${tag}] sheet link -> research, sheet closed`, await page.evaluate(() => location.hash === '#/research' && !document.getElementById('nav-sheet').classList.contains('is-open')));
    } else {
      await page.click('#nav a.nav__item[data-page="research"]'); await settle();
      check(`[${tag}] nav link -> research`, await page.evaluate(() => location.hash === '#/research'));
    }
    // sub-tabs
    for (const [sec, tabs] of Object.entries(SECTIONS)) {
      await page.evaluate((s) => { location.hash = '#/' + s; }, sec); await settle(500);
      const first = await page.evaluate(() => (document.querySelector('.subtabs a[aria-current]') || {}).dataset?.tab);
      check(`[${tag}] ${sec}: default tab = ${tabs[0]}`, first === tabs[0], first);
      check(`[${tag}] ${sec}: tab count ${tabs.length}`, (await page.evaluate(() => document.querySelectorAll('.subtabs a').length)) === tabs.length);
      check(`[${tag}] ${sec}: nav current`, await page.evaluate((s) => !!document.querySelector(`#nav a.nav__item[data-page="${s}"][aria-current="page"]`), sec));
      let ok = true;
      for (const t of tabs.slice(1)) {
        await page.click(`.subtabs a[data-tab="${t}"]`); await settle(250);
        const st = await page.evaluate(() => ({ hash: location.hash, cur: (document.querySelector('.subtabs a[aria-current]') || {}).dataset?.tab }));
        if (st.cur !== t || st.hash !== `#/${sec}/${t}`) { ok = false; console.log('  tab miss', st); }
      }
      check(`[${tag}] ${sec}: every tab routes`, ok);
      check(`[${tag}] ${sec} no h-scroll`, await noH());
      await page.screenshot({ path: path.join(OUT, `${sec}_${tag}.png`) });
    }
    await page.evaluate(() => { location.hash = '#/research/nope'; }); await settle(300);
    check(`[${tag}] unknown tab -> first tab`, (await page.evaluate(() => document.querySelector('.subtabs a[aria-current]').dataset.tab)) === 'journey');
    await page.evaluate(() => { location.hash = '#/today'; }); await settle(300);
    check(`[${tag}] dropped route -> home`, await page.evaluate(() => document.querySelector('#app .page').dataset.page === 'home'));
    // kept pages still load
    for (const p of ['deck', 'decisions', 'rawdata', 'qa']) {
      await page.evaluate((x) => { location.hash = '#/' + x; }, p); await settle(1500);
      const st = await page.evaluate(() => ({ page: document.querySelector('#app .page').dataset.page, failed: /failed to load|not in this build/.test(document.querySelector('#app').textContent) }));
      check(`[${tag}] ${p} loads`, st.page === p && !st.failed, st);
      check(`[${tag}] ${p} no h-scroll`, await noH());
      await page.screenshot({ path: path.join(OUT, `${p}_${tag}.png`) });
    }
    // proof chip opens modal
    await page.evaluate(() => { location.hash = '#/home'; }); await settle();
    await page.click('#page-home .chip--proof'); await sleep(400);
    check(`[${tag}] proof chip opens source modal`, await page.evaluate(() => !!document.querySelector('dialog.modal[open] .proof-list li')));
    await page.keyboard.press('Escape'); await sleep(300);
    // lock
    await page.click('#lock'); await page.waitForFunction(() => document.body.classList.contains('locked'), { timeout: 10000 });
    check(`[${tag}] lock returns to gate`, true);
    await ctx.close();
  }
  await browser.close();
  results.console = results.console.filter((c) => !/favicon/.test(c));
  check('no console errors', results.console.filter((c) => /error/.test(c)).length === 0, results.console.slice(0, 8));
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results, null, 2));
  const fails = results.checks.filter((c) => !c.ok).length;
  console.log(`\n${results.checks.length - fails}/${results.checks.length} passed`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
