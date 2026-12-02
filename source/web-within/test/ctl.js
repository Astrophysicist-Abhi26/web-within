// interaction checks for the travel controls
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2];
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) } });
  const logs = []; page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 300)));
  await page.goto('http://127.0.0.1:8765/index.html?test', { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  const st = () => page.evaluate(() => { const z = window.__z; return { s: z.cam.s, w: +z.cam.w.toPrecision(5), world: z.mainWorld(), loop: z.loopOn, toast: document.getElementById('toast').classList.contains('gone') ? '' : document.getElementById('toast').textContent.slice(0, 60) }; });
  // 1. loop off (default): zooming out of the cosmic web stops at the box
  await page.waitForTimeout(1500);
  for (let i = 0; i < 12; i++) { await page.mouse.move(640, 400); await page.mouse.wheel(0, 600); await page.waitForTimeout(60); }
  console.log('loop off, zoomed out at World 1:', JSON.stringify(await st()));
  await page.screenshot({ path: out + '/c1_loopoff.png' });
  // 2. loop on: the same zoom carries on into the neurons
  await page.click('#loopBtn'); await page.evaluate(() => window.__z.ensureLoaded(10));
  await page.waitForFunction(() => window.__z.done[9], null, { timeout: 120000 }).catch(() => logs.push('ctx load timeout'));
  await page.mouse.move(640, 400); for (let i = 0; i < 40; i++) { await page.mouse.wheel(0, 500); await page.waitForTimeout(60); }
  console.log('loop on, zoomed out past World 1:', JSON.stringify(await st()));
  await page.waitForTimeout(800); await page.screenshot({ path: out + '/c2_loopon.png' });
  // 3. jump from wherever we are to World 1 with the button
  await page.click('#rail button[data-n="1"]'); await page.waitForTimeout(1600);
  console.log('jump to World 1:', JSON.stringify(await st()));
  // 4. hold World 7 (Earth) and try to zoom in to the campus
  await page.click('#rail button[data-n="7"]'); await page.waitForTimeout(2500);
  await page.click('#holdBtn');
  for (let i = 0; i < 30; i++) { await page.mouse.move(640, 400); await page.mouse.wheel(0, -500); await page.waitForTimeout(50); }
  console.log('holding World 7 after zooming in:', JSON.stringify(await st()));
  await page.screenshot({ path: out + '/c3_hold.png' });
  await page.click('#holdBtn');
  // 5. fly-through mode still flies
  await page.click('#mFly'); await page.click('#rail button[data-n="6"]'); await page.waitForTimeout(400);
  console.log('fly mode, pilot running:', await page.evaluate(() => !!window.__z.pilot));
  console.log(logs.join('\n') || 'no errors');
  await browser.close();
})();
