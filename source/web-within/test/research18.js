// node research18.js OUTDIR — the research branch worktree (/home/claude/web-within) after decisions D1-D4:
// World 2 shows every flow line (grey where a line leaves its basin), the frame uses R0 from the constants file,
// World 4's volume hands over to the Milky Way engine, and the Solar System engine shows its moon accuracy row.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const out = process.argv[2] || '.';
  const srv = spawn('python3', ['-m', 'http.server', '8771', '--bind', '127.0.0.1', '--directory', '/home/claude/web-within'], { stdio: 'ignore' });
  await sleep(1200);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const bad = [], logs = [];
  const watch = (page, tag) => {
    page.on('console', m => { const t = m.text(); if (m.type() === 'error' || m.type() === 'warning') if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels|swiftshader|GL Driver|WebGL/i.test(t)) logs.push(tag + ' ' + m.type() + ': ' + t.slice(0, 200)); });
    page.on('pageerror', e => logs.push(tag + ' pageerror: ' + e.message.slice(0, 300)));
    page.on('requestfailed', r => { if (!/fonts\.g/.test(r.url())) bad.push(tag + ' failed ' + r.url().slice(0, 140)); });
    page.on('response', r => { if (r.status() >= 400) bad.push(tag + ' ' + r.status() + ' ' + r.url().slice(0, 140)); });
  };
  const page = await ctx.newPage(); watch(page, 'main');
  await page.goto('http://127.0.0.1:8771/?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.MWMAIN && window.SSMAIN, null, { timeout: 60000 });
  await page.waitForFunction(() => window.__z.D.flows && window.__z.D.cf4, null, { timeout: 120000 });
  const w2 = await page.evaluate(() => {
    const z = window.__z, m = z.D.cf4, codes = m.codes || null;
    return { indices: z.D.flows.n, lines: m.lens.length, vertices: m.lens.reduce((a, b) => a + b, 0), codes,
             R0: z.M.R0, door12: z.M.links[1].door, door23: z.M.links[2].door };
  });
  console.log('World 2 and frame:', JSON.stringify(w2));
  for (const [n, wait] of [[2, 9000], [3, 9000]]) {
    await page.evaluate(n => window.__z.goWorld(n), n); await page.evaluate(n => window.__z.ensureLoaded(n - 1), n);
    await page.waitForTimeout(wait); await page.screenshot({ path: `${out}/w${n}.png` });
    console.log(`world ${n}:`, await page.evaluate(() => JSON.stringify(window.__z.currentPlace ? window.__z.currentPlace() : null)).catch(e => 'n/a ' + e.message));
  }
  await page.evaluate(() => window.__z.goWorld(4));
  await page.waitForTimeout(2500); await page.screenshot({ path: `${out}/w4_before.png` });
  await page.waitForFunction(() => window.__z.mwx.st === 'on', null, { timeout: 300000 }).catch(() => logs.push('mw never on'));
  await page.waitForTimeout(12000); await page.screenshot({ path: `${out}/w4_engine.png` });
  const mwv = await page.evaluate(() => { try { return JSON.stringify(window.__z.mwViewOut()); } catch (e) { return 'n/a ' + e.message; } });
  console.log('World 4 hand-over view:', mwv.slice(0, 300));
  await page.evaluate(() => window.__z.goWorld(6));
  await page.waitForFunction(() => window.__z.ssx && window.__z.ssx.st === 'on', null, { timeout: 300000 }).catch(() => logs.push('ss never on'));
  await page.waitForTimeout(15000); await page.screenshot({ path: `${out}/w6.png` });
  console.log('main page states', await page.evaluate(() => JSON.stringify({ mw: window.__z.mwx.st, ss: window.__z.ssx && window.__z.ssx.st })));
  for (const [path, tag] of [['/solar-system/', 'ss-page'], ['/milky-way/', 'mw-page']]) {
    const p = await ctx.newPage(); watch(p, tag);
    await p.goto('http://127.0.0.1:8771' + path, { waitUntil: 'load' });
    await p.waitForTimeout(25000); await p.screenshot({ path: `${out}/${tag}.png` });
    const txt = await p.evaluate(() => { const all = [document.body.innerText]; document.querySelectorAll('*').forEach(e => { if (e.shadowRoot) all.push(e.shadowRoot.textContent); }); return all.join(' '); });
    console.log(tag, 'title', await p.title(), '| moon accuracy row:', /Moon accuracy/.test(txt), '| R0 8.277 in text:', /8\.277/.test(txt));
  }
  console.log('bad requests:', bad.length, bad.slice(0, 12).join(' || '));
  console.log('errors/warnings:', logs.slice(0, 15).join(' || ') || 'none');
  await browser.close(); srv.kill('SIGTERM');
})();
