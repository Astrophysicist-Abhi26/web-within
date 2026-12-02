// the live GitHub Pages site: does build 17 load, and do World 4 and the two sub-pages work?
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  const bad = [];
  p.on('response', r => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url().slice(0, 100)); });
  try {
    const r = await p.goto('https://astrophysicist-abhi26.github.io/web-within/', { waitUntil: 'load', timeout: 60000 });
    console.log('status', r.status(), 'title', await p.title());
    console.log('has engines', await p.evaluate(() => !!(window.MWMAIN || document.querySelector('script[type=module]'))));
    for (const u of ['solar-system/', 'milky-way/', 'mw/data/maps.json', 'ss/data/bodies.json', 'source/README.md']) {
      const q = await p.request.get('https://astrophysicist-abhi26.github.io/web-within/' + u); console.log(u, q.status());
    }
  } catch (e) { console.log('ERR', e.message.slice(0, 200)); }
  console.log('bad', bad.slice(0, 5));
  await b.close();
})();
