// usage: node shot.js outdir 'name:body=399&dist=20000' ...   (renders /index.html?test&...)
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2], specs = process.argv.slice(3);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 960), height: +(process.env.VH || 600) } });
  if (process.env.INIT) await page.addInitScript(process.env.INIT);
  const logs = []; page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text().slice(0, 500)); }); page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 500)));
  for (const sp of specs) {
    const i = sp.indexOf(':'), name = sp.slice(0, i), q = sp.slice(i + 1);
    const t0 = Date.now();
    await page.goto('http://127.0.0.1:8781/index.html?' + (process.env.BASE ?? 'test&') + q, { waitUntil: 'load' });
    try { await page.waitForFunction(() => window.__ss, null, { timeout: 60000 }); } catch (e) { logs.push('no __ss'); }
    if (process.env.PRE) await page.evaluate(process.env.PRE);
    await page.waitForTimeout(+(process.env.WAIT || 5000));
    if (process.env.EVAL) console.log(name, await page.evaluate(process.env.EVAL));
    await page.screenshot({ path: `${out}/${name}.png` });
    console.log(name, ((Date.now() - t0) / 1000).toFixed(1) + 's');
  }
  console.log(logs.slice(0, 30).join('\n') || 'no console errors');
  await browser.close();
})();
