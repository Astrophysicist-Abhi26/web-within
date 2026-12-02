// The Solar System inside The Web Within: World 6 by its button, out past 400 AU, Earth (World 7), down onto Bengaluru.
// node ss1.js OUTDIR   (env VW, VH, PORT)
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2] || '.';
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) } });
  const logs = [];
  page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels|swiftshader/i.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto(`http://127.0.0.1:${process.env.PORT || 8765}/index.html?test`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.SSMAIN, null, { timeout: 30000 });
  const st = () => page.evaluate(() => { const z = window.__z, x = z.ssx; return JSON.stringify({ st: x.st, api: !!x.api, failed: x.failed, s: z.cam.s, w: +z.cam.w.toPrecision(4), world: x.api ? x.api.world() : 0 }); });
  const shot = async (n) => { await page.screenshot({ path: `${out}/${n}.png` }); console.log(n, await st()); };
  const waitSt = async (want, ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const s = await page.evaluate(() => window.__z.ssx.st); if (s === want) return true; await page.waitForTimeout(250); } console.log('timeout waiting for', want, await st()); return false; };
  await page.evaluate(() => window.__z.ensureLoaded(5));
  await page.waitForTimeout(3000);
  // 1) World 6 by its button
  await page.evaluate(() => window.__z.goWorld(6));
  await waitSt('on', 90000); await page.waitForTimeout(4000); await shot('a_world6');
  // 2) zoom out with the wheel until the view comes back here
  await page.mouse.move(640, 400);
  for (let i = 0; i < 60; i++) { await page.mouse.wheel(0, 600); await page.waitForTimeout(150); if ((await page.evaluate(() => window.__z.ssx.st)) !== 'on') break; }
  await page.waitForTimeout(1500); await shot('b_out');
  // 3) back in by wheel (the Web Within zooms toward the Sun) until it hands over again
  for (let i = 0; i < 40; i++) { await page.mouse.wheel(0, -500); await page.waitForTimeout(120); }
  await waitSt('on', 30000); await page.waitForTimeout(2500); await shot('c_in_again');
  // 4) Earth: World 7 by its button (the engine flies there itself)
  await page.evaluate(() => window.__z.goWorld(7));
  await page.waitForTimeout(9000); await shot('d_world7');
  // 5) down onto Bengaluru with the wheel until the view comes back here (World 7 of this page), then on toward IISc
  for (let i = 0; i < 80; i++) { await page.mouse.wheel(0, -400); await page.waitForTimeout(150); if ((await page.evaluate(() => window.__z.ssx.st)) !== 'on') break; }
  await page.waitForTimeout(2500); await shot('e_bengaluru');
  const cam = await page.evaluate(() => { const z = window.__z; return JSON.stringify({ s: z.cam.s, c: z.cam.c.map(x => +x.toFixed(1)), w: +z.cam.w.toFixed(1), world: z.mainWorld() }); });
  console.log('camera here', cam);
  // 6) zoom out again: above 3,000 km Earth goes back to the engine
  for (let i = 0; i < 20; i++) { await page.mouse.wheel(0, 400); await page.waitForTimeout(150); }
  await waitSt('on', 30000); await page.waitForTimeout(2500); await shot('f_earth_again');
  console.log(logs.slice(0, 30).join('\n') || 'no console messages');
  await browser.close();
})();
