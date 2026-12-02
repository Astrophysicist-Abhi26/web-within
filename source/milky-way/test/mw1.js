// node mw1.js OUTDIR 'name:query' ...  waits for the maps, then lets still frames refine
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2], specs = process.argv.slice(3);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 960), height: +(process.env.VH || 600) } });
  const logs = []; page.on('console', m => { const t = m.text(); if (!/GPU stall|swiftshader|ReadPixels/i.test(t)) logs.push(m.type() + ': ' + t.slice(0, 400)); }); page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  for (const sp of specs) {
    const [name, q] = sp.split(':');
    const t0 = Date.now();
    await page.goto('http://127.0.0.1:8780/index.html?test&' + q, { waitUntil: 'load' });
    try { await page.waitForFunction(() => window.__mw && window.__mw.MAP.ready, null, { timeout: 180000 }); } catch (e) { logs.push('maps not ready'); }
    if (process.env.PRE) await page.evaluate(process.env.PRE);
    await page.waitForTimeout(+(process.env.WAIT || 8000));
    if (process.env.EVAL) console.log(name, await page.evaluate(process.env.EVAL));
    await page.screenshot({ path: `${out}/${name}.png` });
    console.log(name, ((Date.now() - t0) / 1000).toFixed(1) + 's');
  }
  console.log(logs.slice(0, 30).join('\n') || 'no console messages');
  await browser.close();
})();
