const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
  const logs = []; page.on('console', m => logs.push(m.type() + ': ' + m.text().slice(0, 300))); page.on('pageerror', e => logs.push('pageerror: ' + e.message));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(3));
  await page.waitForFunction(() => window.__z.D.gal && window.__z.D.vols, null, { timeout: 120000 });
  await page.waitForTimeout(1500);
  const out = await page.evaluate(async () => {
    const z = window.__z, d = z.M.dest.find(x => x.name === 'Andromeda (M31)');
    z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = 3; z.cam.qu = z.destQ(d).slice(); z.settle(); z.draw();
    await new Promise(r => setTimeout(r, 6000));
    const g = z.D.vols[1];
    return JSON.stringify({ exp: g._exp, st: g._st ? g._st.n : String(g._st), cpu: !!(z.MAPS && z.MAPS.m31 && z.MAPS.m31._cpu), keys: Object.keys(z).slice(0, 40) });
  });
  console.log(out); console.log(logs.slice(0, 20).join('\n'));
  await browser.close();
})();
