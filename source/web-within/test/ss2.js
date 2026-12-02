// Hand-off continuity: the same view just before and just after each switch between the two engines.
// node ss2.js OUTDIR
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
  const st = () => page.evaluate(() => { const z = window.__z, x = z.ssx; return JSON.stringify({ st: x.st, s: z.cam.s, w: +z.cam.w.toPrecision(4), world: x.api ? x.api.world() : 0, v: x.api && x.st !== 'off' ? (v => ({ sp: v.space, w: +v.w.toPrecision(4) }))(x.api.view()) : null }); });
  const shot = async (n) => { await page.screenshot({ path: `${out}/${n}.png` }); console.log(n, await st()); };
  const stNow = () => page.evaluate(() => window.__z.ssx.st);
  const waitSt = async (want, ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if ((await stNow()) === want) return true; await page.waitForTimeout(100); } console.log('timeout waiting for', want, await st()); return false; };
  await page.evaluate(() => window.__z.ensureLoaded(5));
  await page.waitForFunction(() => window.__z.D.ss && window.__z.ssx, null, { timeout: 120000 });
  await page.evaluate(() => { const z = window.__z; z.cam.s = 3; z.cam.c = [0, 0, 0]; z.cam.w = 2; z.settle(); z.draw(); });   // World 5: the engine boots
  await page.waitForFunction(() => window.__z.ssx.api, null, { timeout: 120000 });
  // World 6 from above at 230 AU (this page), then 190 AU (handed over)
  await page.evaluate(() => { const z = window.__z, h = z.homeT(6); z.cam.s = h.s; z.cam.c = h.p.slice(); z.cam.w = 230; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); });
  await page.waitForTimeout(2500); await shot('1_ww230');
  await page.evaluate(() => { const z = window.__z; z.cam.w = 190; z.settle(); z.draw(); });
  await page.waitForTimeout(600); await shot('2_ww190_warm');
  await waitSt('on', 60000); await page.waitForTimeout(800); await shot('3_ss190');
  // out with the wheel, one notch at a time, until it hands back
  await page.mouse.move(900, 300);
  for (let i = 0; i < 40 && (await stNow()) === 'on'; i++) { await page.mouse.wheel(0, 120); await page.waitForTimeout(250); }
  await shot('4_ww_after_out');
  // Earth: over Bengaluru, 3,500 km across, from above (this page), then handed over
  await page.evaluate(() => { const z = window.__z, d = z.M.dest.find(x => x.name === 'Bengaluru by night'); z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = 9000; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); });
  await page.waitForTimeout(3000); await shot('5_ww_e9000');
  await page.evaluate(() => { const z = window.__z; z.zoomAt(640, 400, 9000 / 13000); });
  await page.waitForTimeout(500); await shot('6_ww_e13000_warm');
  await waitSt('on', 60000); await page.waitForTimeout(1500); await shot('7_ss_e13000');
  // back down with the wheel until it hands back to this page's World 7
  await page.mouse.move(900, 300);
  for (let i = 0; i < 60 && (await stNow()) === 'on'; i++) { await page.mouse.wheel(0, -120); await page.waitForTimeout(250); }
  await page.waitForTimeout(300); await shot('8_ww_after_earth');
  console.log(await page.evaluate(() => { const z = window.__z; return JSON.stringify({ s: z.cam.s, c: z.cam.c.map(x => +x.toFixed(1)), w: +z.cam.w.toFixed(1), world: z.mainWorld() }); }));
  // the world button for IISc from here, then all the way back out to the engine by wheel
  await page.evaluate(() => window.__z.goWorld(8)); await page.waitForTimeout(6000); await shot('9_iisc');
  for (let i = 0; i < 90 && (await stNow()) === 'off'; i++) { await page.mouse.wheel(0, 600); await page.waitForTimeout(200); }
  await waitSt('on', 30000); await page.waitForTimeout(1500); await shot('10_back_to_engine');
  console.log(logs.slice(0, 30).join('\n') || 'no console messages');
  await browser.close();
})();
