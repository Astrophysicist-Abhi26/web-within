// node pwa.js OUTDIR — the standalone app: installability, "Save for offline", then the server is stopped and the app is
// reloaded and flown through from the cache alone.  env: VW, VH
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const out = process.argv[2];
  const srv = spawn('python3', ['-m', 'http.server', '8766', '--bind', '127.0.0.1', '--directory', '/home/claude/zoom/app'], { stdio: 'ignore' });
  await sleep(1200);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) } });
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', m => { const t = m.text(); if (!/GPU stall|TUNNEL|ReadPixels|fonts\.g/.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 300)));
  page.on('requestfailed', r => { if (!/fonts\.g/.test(r.url())) logs.push('failed: ' + r.url().slice(0, 120) + ' ' + (r.failure() || {}).errorText); });
  const URL0 = 'http://127.0.0.1:8766/?test';
  await page.goto(URL0, { waitUntil: 'load' });
  await page.waitForFunction(() => !!(navigator.serviceWorker && navigator.serviceWorker.controller), null, { timeout: 30000 }).catch(() => logs.push('no controller'));
  const cdp = await ctx.newCDPSession(page);
  const ie = await cdp.send('Page.getInstallabilityErrors').catch(e => ({ err: e.message }));
  const am = await cdp.send('Page.getAppManifest').catch(e => ({ err: e.message }));
  console.log('installability errors:', JSON.stringify(ie.installabilityErrors || ie), '| manifest errors:', JSON.stringify(am.errors || am.err));
  await page.waitForTimeout(3000);
  await page.click('#appBtn'); await page.waitForTimeout(600);
  await page.screenshot({ path: `${out}/panel.png` });
  console.log('panel says:', await page.evaluate(() => document.getElementById('appMenu').innerText.replace(/\n+/g, ' | ')));
  const t0 = Date.now();
  await page.click('#appSave');
  await page.waitForFunction(() => /Saved for offline/.test(document.getElementById('appSaveT').textContent), null, { timeout: 240000 }).catch(() => logs.push('save timeout'));
  console.log('saved in', ((Date.now() - t0) / 1000).toFixed(1), 's; panel says:', await page.evaluate(() => document.getElementById('appMenu').innerText.replace(/\n+/g, ' | ')));
  const est = await page.evaluate(async () => { const e = await navigator.storage.estimate(); return [e.usage, e.quota]; });
  console.log('storage used', (est[0] / 1e6).toFixed(1), 'MB of quota', (est[1] / 1e9).toFixed(1), 'GB');
  await page.screenshot({ path: `${out}/saved.png` });
  // ---- no server any more: everything must come from the device ----
  srv.kill('SIGTERM'); await sleep(800);
  const down = await page.evaluate(async () => { try { await fetch('/not-in-the-app-' + Math.random(), { cache: 'no-store' }); return 'server still up?'; } catch (e) { return 'server is down'; } });
  console.log('check:', down);
  logs.length = 0; const net = { sw: 0, other: [] };
  page.on('response', r => { if (r.url().startsWith('http://127.0.0.1:8766')) { if (r.fromServiceWorker()) net.sw++; else net.other.push(r.url()); } });
  await page.reload({ waitUntil: 'load' });
  await page.waitForFunction(() => !!window.__z, null, { timeout: 30000 }).catch(() => logs.push('no __z after offline reload'));
  await page.evaluate(() => window.__z.ensureLoaded(10));
  await page.waitForFunction(() => { const D = window.__z.D; return D.eye && D.cell && D.ctx && D.iisc; }, null, { timeout: 240000 }).catch(() => logs.push('offline load timeout'));
  for (const n of [1, 9, 12]) {
    await page.evaluate(n => { const z = window.__z, h = z.homeT(n); z.cam.s = h.s; z.cam.c = h.p.slice(); z.cam.w = h.w; z.cam.qu = [0, 0, 0, 1]; z.settle(); z.draw(); }, n);
    await page.waitForTimeout(2500);
    await page.screenshot({ path: `${out}/offline_w${n}.png` });
  }
  console.log('after the reload: responses from the service worker', net.sw, '| from anywhere else', net.other.length, net.other.slice(0, 3).join(' '));
  console.log('offline reload messages:', logs.slice(0, 15).join(' || ') || 'none');
  await browser.close();
})();
