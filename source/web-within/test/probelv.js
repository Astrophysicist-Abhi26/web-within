const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(3));
  await page.waitForFunction(() => window.__z.D.lan && window.__z.D.gal, null, { timeout: 120000 });
  const out = await page.evaluate(() => {
    const lv = window.__z.D.lan.lv, r = [];
    for (const g of lv) { const d0 = Math.hypot(g[0], g[1], g[2]), d31 = Math.hypot(g[0] + 624.593, g[1] + 386.035, g[2] + 288.638), d33 = Math.hypot(g[0] + 519.514, g[1] + 503.052, g[2] + 436.78);
      if (d0 < 60 || d31 < 60 || d33 < 60) r.push([g.map(x => +(+x).toFixed(2)), +d0.toFixed(1), +d31.toFixed(1), +d33.toFixed(1)]); }
    return JSON.stringify({ n: lv.length, near: r });
  });
  console.log(out); await browser.close();
})();
