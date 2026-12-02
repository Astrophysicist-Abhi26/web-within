// node flight.js OUTDIR FROM TO   — fly-through filmstrip between two worlds' home views, with the camera state per frame
// env: VW, VH, STEP (ms between frames)
const { chromium } = require('playwright');
(async () => {
  const [out, from = '10', to = '12'] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) } });
  const logs = [];
  page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels/.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(10));
  await page.waitForFunction(() => { const D = window.__z.D; return D.eye && D.cell && D.ctx && D.iisc; }, null, { timeout: 240000 }).catch(() => logs.push('load timeout'));
  await page.evaluate(n => { const z = window.__z; z.setTravel('fly'); const h = z.homeT(n); z.cam.s = h.s; z.cam.c = h.p.slice(); z.cam.w = h.w; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); }, +from);
  await page.waitForTimeout(2500);
  const st = () => page.evaluate(() => {
    const z = window.__z, P = z.project ? null : null;
    return { s: z.cam.s, c: z.cam.c.map(x => +x.toPrecision(4)), w: +z.cam.w.toPrecision(4), world: z.mainWorld(), pilot: !!z.pilot };
  });
  const rec = [];
  rec.push(await st()); await page.screenshot({ path: `${out}/f00.png` });
  await page.evaluate(n => { const z = window.__z; z.go(z.homeT(n)); }, +to);
  for (let i = 1; i < 80; i++) {
    await page.waitForTimeout(+(process.env.STEP || 200));
    const s = await st(); rec.push(s);
    await page.screenshot({ path: `${out}/f${String(i).padStart(2, '0')}.png` });
    if (!s.pilot) break;
  }
  await page.waitForTimeout(2000); await page.screenshot({ path: `${out}/fend.png` }); rec.push(await st());
  rec.forEach((r, i) => console.log(i, JSON.stringify(r)));
  console.log(logs.slice(0, 20).join('\n') || 'no console messages');
  await browser.close();
})();
