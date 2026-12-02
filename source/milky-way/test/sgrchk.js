const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 400 } });
  await page.goto('http://127.0.0.1:8780/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__mw && window.__mw.MAP.ready, null, { timeout: 180000 });
  console.log(await page.evaluate(() => { const o = window.__sgr; if (!o) return 'no orbit'; const f = (a) => [0, 200, 400, 600, 800, 1000, 1200, 1500, 1800].map(i => a[i] ? a[i].map(v => +v.toFixed(1)).join(',') + ' r=' + Math.hypot(...a[i]).toFixed(1) : '-').join(' | '); return 'future: ' + f(o.fut) + '\npast: ' + f(o.past); }));
  await browser.close();
})();
