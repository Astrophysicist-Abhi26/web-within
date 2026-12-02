const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  page.on('console', m => console.log('console', m.type(), m.text().slice(0, 500)));
  page.on('pageerror', e => console.log('pageerror', e.message.slice(0, 800)));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForTimeout(6000);
  await browser.close();
})();
