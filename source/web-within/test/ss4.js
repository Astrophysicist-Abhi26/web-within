// debug: World 6 -> out -> Earth at 13,000 km: what the engine has selected and labelled
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2] || '.';
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const logs = []; page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels|swiftshader/i.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z && window.SSMAIN, null, { timeout: 30000 });
  await page.evaluate(() => window.__z.ensureLoaded(5));
  await page.waitForFunction(() => window.__z.D.ss, null, { timeout: 120000 });
  await page.evaluate(() => { const z = window.__z; z.cam.s = 3; z.cam.c = [0, 0, 0]; z.cam.w = 2; z.settle(); z.draw(); });
  await page.waitForFunction(() => window.__z.ssx.api, null, { timeout: 120000 });
  const dump = (tag) => page.evaluate(tag => { const s = window.__ss, z = window.__z; const lbl = [...z.ssx.emb.root.querySelectorAll('.lb')].filter(e => e.style.display !== 'none').map(e => e.textContent + '@' + e.style.transform.replace(/translate|px/g, '')); return tag + ' ' + JSON.stringify({ st: z.ssx.st, tgt: s.cam.target && s.cam.target.name, sel: s.state.sel && s.state.sel.name, T: s.cam.T, dist: s.cam.dist, yaw: s.cam.yaw, pitch: s.cam.pitch, roll: s.cam.roll, pre: s.state.pre, lbl }); }, tag);
  for (const w of [13000, 25000]) {
    await page.evaluate(w => { const z = window.__z, d = z.M.dest.find(x => x.name === 'Bengaluru by night'); z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = w; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); }, w);
    await page.waitForFunction(() => window.__z.ssx.st === 'on', null, { timeout: 60000 }).catch(() => logs.push('not on'));
    await page.waitForTimeout(4000);
    await page.screenshot({ path: `${out}/e${w}.png` });
    console.log(await dump('w' + w));
    await page.evaluate(() => { const z = window.__z; z.ssx.emb.exitTo('nav'); });
    await page.waitForTimeout(1000);
  }
  console.log(logs.slice(0, 20).join('\n') || 'no console messages');
  await browser.close();
})();
