// debug labels over Earth's disc after zooming out of IISc
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.SSMAIN, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(5));
  await page.waitForFunction(() => window.__z.D.ss, null, { timeout: 120000 });
  await page.evaluate(() => { const z = window.__z; z.cam.s = 3; z.cam.c = [0, 0, 0]; z.cam.w = 2; z.settle(); z.draw(); });
  await page.waitForFunction(() => window.__z.ssx.api, null, { timeout: 120000 });
  await page.evaluate(() => { const z = window.__z, d = z.M.dest.find(x => x.name === 'Bengaluru by night'); z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = 20000; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); });
  await page.waitForFunction(() => window.__z.ssx.st === 'on', null, { timeout: 60000 });
  await page.waitForTimeout(3000);
  console.log(await page.evaluate(() => {
    const s = window.__ss, E = s.BYID.get(399), S = s.BYID.get(10), U = s.BYID.get(799);
    const lbl = [...window.__z.ssx.emb.root.querySelectorAll('.lb')].filter(e => e.style.display !== 'none').map(e => e.textContent + ' ' + e.className + '@' + e.style.transform.replace(/translate|px/g, ''));
    return JSON.stringify({ E: [E.onScreen, E.pxR, E.dist], S: [S.onScreen, S.pxR, S.dist, S.rel && [...S.rel]], U: [U.onScreen, U.dist], sel: s.state.sel && s.state.sel.name, lbl }, null, 0);
  }));
  await browser.close();
})();
