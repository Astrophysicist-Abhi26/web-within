// phone layout: the engine's controls above the row of world buttons. node ss5.js OUTDIR
const { chromium, devices } = require('playwright');
(async () => {
  const out = process.argv[2] || '.';
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();
  const logs = []; page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels|swiftshader/i.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.SSMAIN, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(5));
  await page.waitForFunction(() => window.__z.D.ss, null, { timeout: 120000 });
  await page.evaluate(() => window.__z.goWorld(6));
  await page.waitForFunction(() => window.__z.ssx.st === 'on', null, { timeout: 90000 }).catch(() => logs.push('not on'));
  await page.waitForTimeout(4000); await page.screenshot({ path: `${out}/phone_w6.png` });
  await page.evaluate(() => window.__z.goWorld(7)); await page.waitForTimeout(8000); await page.screenshot({ path: `${out}/phone_w7.png` });
  // the layers menu and the info card
  await page.evaluate(() => { const r = window.__z.ssx.emb.root; r.getElementById('layersBtn').click(); });
  await page.waitForTimeout(800); await page.screenshot({ path: `${out}/phone_layers.png` });
  console.log(logs.slice(0, 20).join('\n') || 'no console messages');
  await browser.close();
})();
