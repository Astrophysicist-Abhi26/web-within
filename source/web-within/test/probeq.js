const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  const out = await page.evaluate(() => {
    const z = window.__z, r = {};
    for (const nm of ['Andromeda (M31)', 'Triangulum (M33)', 'The Milky Way, face-on', 'Andromeda, face-on']) {
      const d = z.M.dest.find(x => x.name === nm); if (!d) continue;
      z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = d.w; z.cam.qu = z.destQ(d).slice();
      const v = z.viewOf(d.s); r[nm] = { s: d.s, p: d.p, w: d.w, q: z.cam.qu, R: Array.from(v.R).map(x => +x.toFixed(5)) };
    }
    return JSON.stringify(r);
  });
  console.log(out); await browser.close();
})();
