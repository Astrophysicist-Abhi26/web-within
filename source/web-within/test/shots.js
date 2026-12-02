// node shots.js OUTDIR spec...   spec = label:dest=<name> | label:world=<n> | label:cam=s,cx,cy,cz,w[,qx,qy,qz,qw]
// env: VW, VH (viewport), DPR (default 1), WAIT (ms after settling), PORT
const { chromium } = require('playwright');
(async () => {
  const [out, ...specs] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +(process.env.VW || 1280), height: +(process.env.VH || 800) }, deviceScaleFactor: +(process.env.DPR || 1) });
  const logs = [];
  page.on('console', m => { const t = m.text(); if (!/fonts\.g|GPU stall|TUNNEL|ReadPixels/.test(t)) logs.push(m.type() + ': ' + t.slice(0, 300)); });
  page.on('pageerror', e => logs.push('pageerror: ' + e.message.slice(0, 400)));
  await page.goto(`http://127.0.0.1:${process.env.PORT || 8765}/index.html?test`, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__z, null, { timeout: 30000 });
  const need = +(process.env.LOAD || 6);
  await page.evaluate(n => window.__z.ensureLoaded(n), need);
  await page.waitForFunction(n => { const D = window.__z.D; const want = [D.lan, D.gal, D.gaia, D.ss, true, true, D.iisc, D.eye, D.cell, D.ctx, true]; for (let i = 1; i <= n; i++) if (!want[i]) return false; return true; }, need, { timeout: 180000 }).catch(() => logs.push('load wait timed out'));
  await page.waitForTimeout(1500);
  for (const sp of specs) {
    const i = sp.indexOf(':'), label = sp.slice(0, i), how = sp.slice(i + 1);
    const t0 = Date.now();
    const info = await page.evaluate(async how => {
      const z = window.__z; const [k, val] = how.split('=');
      if (k === 'dest') { const d = z.M.dest.find(x => x.name === val); if (!d) return 'no dest ' + val; z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = d.w; z.cam.qu = z.destQ(d).slice(); }
      else if (k === 'destoff') { const [nm, ww, dx, dy] = val.split(','); const d = z.M.dest.find(x => x.name === nm); if (!d) return 'no dest ' + nm; z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = +ww; z.cam.qu = z.destQ(d).slice(); const R = z.viewOf(d.s).R; z.cam.c = z.cam.c.map((c, i) => c + (+dx) * R[i] + (+dy) * R[3 + i]); }
      else if (k === 'destw') { const [nm, ww] = val.split(','); const d = z.M.dest.find(x => x.name === nm); if (!d) return 'no dest ' + nm; z.cam.s = d.s; z.cam.c = d.p.slice(); z.cam.w = +ww; z.cam.qu = z.destQ(d).slice(); }
      else if (k === 'world') { const h = z.homeT(+val); z.cam.s = h.s; z.cam.c = h.p.slice(); z.cam.w = h.w; z.cam.qu = [0, 0, 0, 1]; }
      else if (k === 'fly') { const d = z.M.dest.find(x => x.name === val); z.flyTo({ s: d.s, p: d.p, w: d.w, q: z.destQ(d) }); }
      else { const a = val.split(',').map(Number); z.cam.s = a[0]; z.cam.c = a.slice(1, 4); z.cam.w = a[4]; z.cam.qu = a.length >= 9 ? a.slice(5, 9) : [0, 0, 0, 1]; }
      if (k !== 'fly') z.eyeInside = z.cam.s > 7 || (z.cam.s === 7 && z.cam.c[2] < -12);
      z.settle(); z.draw();
      return JSON.stringify({ s: z.cam.s, c: z.cam.c.map(x => +x.toFixed(3)), w: +z.cam.w.toFixed(4), al: z.alphas().map(x => +x.toFixed(2)) });
    }, how);
    if (how.startsWith('fly=')) await page.waitForFunction(() => !window.__z.pilot, null, { timeout: 60000 }).catch(() => logs.push('pilot timeout'));
    await page.waitForTimeout(+(process.env.WAIT || 2500));
    await page.screenshot({ path: `${out}/${label}.png` });
    console.log(label, info, `${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }
  console.log(logs.slice(0, 25).join('\n') || 'no console messages');
  await browser.close();
})();
