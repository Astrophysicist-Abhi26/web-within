// node app17.js OUTDIR — the GitHub build (zoom/app): main page World 4 (Milky Way engine) and World 6 (Solar System
// engine) load their files from mw/ and ss/, and the two stand-alone pages load theirs through the shim.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const out = process.argv[2] || '.';
  const srv = spawn('python3', ['-m', 'http.server', '8770', '--bind', '127.0.0.1', '--directory', '/home/claude/zoom/app'], { stdio: 'ignore' });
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
  await page.goto('http://127.0.0.1:8770/?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.MWMAIN && window.SSMAIN, null, { timeout: 60000 });
  await page.evaluate(() => window.__z.ensureLoaded(3)); await page.waitForTimeout(1500);
  await page.evaluate(() => window.__z.goWorld(4));
  await page.waitForFunction(() => window.__z.mwx.st === 'on', null, { timeout: 240000 }).catch(() => logs.push('mw never on'));
  await page.waitForTimeout(10000); await page.screenshot({ path: `${out}/w4.png` });
  await page.evaluate(() => window.__z.goWorld(6));
  await page.waitForFunction(() => window.__z.ssx && window.__z.ssx.st === 'on', null, { timeout: 240000 }).catch(() => logs.push('ss never on'));
  await page.waitForTimeout(15000); await page.screenshot({ path: `${out}/w6.png` });
  console.log('main page states', await page.evaluate(() => JSON.stringify({ mw: window.__z.mwx.st, ss: window.__z.ssx && window.__z.ssx.st })));
  for (const [path, tag] of [['/solar-system/', 'ss-page'], ['/milky-way/', 'mw-page']]) {
    const p = await ctx.newPage(); watch(p, tag);
    await p.goto('http://127.0.0.1:8770' + path, { waitUntil: 'load' });
    await p.waitForTimeout(25000); await p.screenshot({ path: `${out}/${tag}.png` });
    console.log(tag, 'title', await p.title(), '| loading text', await p.evaluate(() => { const e = document.getElementById('loading') || document.getElementById('load'); return e ? (e.hidden ? 'hidden' : e.textContent.slice(0, 80)) : 'none'; }));
  }
  console.log('bad requests:', bad.length, bad.slice(0, 12).join(' || '));
  console.log('errors/warnings:', logs.slice(0, 15).join(' || ') || 'none');
  await browser.close(); srv.kill('SIGTERM');
})();
