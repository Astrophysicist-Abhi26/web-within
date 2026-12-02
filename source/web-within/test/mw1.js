// The Milky Way engine inside The Web Within: World 4 by its button, out to the Local Group, back in, down onto the Sun.
// node mw1.js OUTDIR   (env VW, VH, PORT)
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2] || '.';
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) } });
  const logs = [];
  page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels|swiftshader|GL Driver/i.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto(`http://127.0.0.1:${process.env.PORT || 8765}/index.html?test`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.MWMAIN, null, { timeout: 30000 });
  const st = () => page.evaluate(() => { const z = window.__z, x = z.mwx; return JSON.stringify({ st: x.st, api: !!x.api, failed: x.failed, s: z.cam.s, w: +z.cam.w.toPrecision(4), c: z.cam.c.map(v => +v.toFixed(2)), v: x.api && x.st !== 'off' ? (v => ({ w: +v.w.toPrecision(4), P: v.P.map(q => +q.toFixed(2)) }))(x.api.view()) : null }); });
  const shot = async (n) => { await page.screenshot({ path: `${out}/${n}.png` }); console.log(n, await st()); };
  const stNow = () => page.evaluate(() => window.__z.mwx.st);
  const waitSt = async (want, ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if ((await stNow()) === want) return true; await page.waitForTimeout(250); } console.log('timeout waiting for', want, await st()); return false; };
  await page.evaluate(() => window.__z.ensureLoaded(3));
  await page.waitForTimeout(2000);
  // 1) World 4 by its button
  await page.evaluate(() => window.__z.goWorld(4));
  await waitSt('on', 180000); await page.waitForTimeout(12000); await shot('a_world4');
  // 2) out with the wheel until it hands back (the Local Group)
  await page.mouse.move(640, 400);
  for (let i = 0; i < 80 && (await stNow()) === 'on'; i++) { await page.mouse.wheel(0, 400); await page.waitForTimeout(150); }
  await page.waitForTimeout(2500); await shot('b_localgroup');
  // 3) back in by wheel until the engine takes over again
  for (let i = 0; i < 60 && (await stNow()) !== 'on'; i++) { await page.mouse.wheel(0, -300); await page.waitForTimeout(200); }
  await waitSt('on', 60000); await page.waitForTimeout(8000); await shot('c_in_again');
  // 4) to the Sun: fly the engine's camera there, then wheel in until it hands back to World 5
  await page.evaluate(() => { const m = window.__mw; const s = m.sunAt(0); m.flyTo({ T: s, D: 3, yaw: 0.3, pitch: 1.2, roll: 0 }, 0.1); });
  await page.waitForTimeout(3000);
  for (let i = 0; i < 80 && (await stNow()) === 'on'; i++) { await page.mouse.wheel(0, -300); await page.waitForTimeout(150); }
  await page.waitForTimeout(3000); await shot('d_sun_world5');
  console.log(await page.evaluate(() => { const z = window.__z; return JSON.stringify({ s: z.cam.s, w: +z.cam.w.toFixed(3), world: z.mainWorld() }); }));
  // 5) World 4 again by its button from World 5, then World 6 from inside the engine
  await page.evaluate(() => window.__z.goWorld(4)); await waitSt('on', 60000); await page.waitForTimeout(6000); await shot('e_world4_again');
  await page.evaluate(() => window.__z.goWorld(6)); await page.waitForTimeout(9000); await shot('f_world6');
  console.log(logs.slice(0, 30).join('\n') || 'no console messages');
  await browser.close();
})();
