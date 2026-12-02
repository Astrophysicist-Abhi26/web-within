"""The standalone app: turns the page built for claude.ai (out4/) into an installable, offline-capable web app (app/).

What it adds, without touching the engine:
  manifest.webmanifest   name, icons, colours, full-screen display: lets phones and desktop browsers install it as an app
  sw.js                  a service worker: the page itself network-first (updates arrive when online, the saved copy opens
                         when not), every data file cache-first under a key with its content hash, so a new version
                         re-downloads only the files that changed; Google Fonts kept as they are used
  icons/                 from World 1's cosmic web (build/appicon.py)
  a "Use as an app" panel  Install (where the browser offers it), Save for offline (all files, with progress), and how to
                         add it to the home screen on iPhone/iPad or the Dock in Safari on a Mac
Run: python3 build/appicon.py && python3 build/app5.py   (optional env BASE_URL=https://.../ adds link-preview tags)
"""
import os, json, hashlib, shutil, re
SRC = '/home/claude/zoom/out4'; DST = '/home/claude/zoom/app'; ICONS = '/home/claude/zoom/app_icons'
VERSION = '17.0'
SS_DATA = '/home/claude/solar/out/data'      # the Solar System engine's files (World 6 and Earth), served under ss/data/
NAME, SHORT = 'The Web Within II', 'Web Within'
DESC = ('An endless zoom through twelve worlds, from the cosmic web to a stargazer at IISc, '
        'into his eye and the neurons of his visual cortex, and back.')
BASE = os.environ.get('BASE_URL', '').rstrip('/') + '/' if os.environ.get('BASE_URL') else ''

if os.path.exists(DST): shutil.rmtree(DST)
os.makedirs(DST + '/icons')
shutil.copytree(SRC + '/data', DST + '/data', ignore=shutil.ignore_patterns('*_v9.json', '*_backup*'))
shutil.copytree(SRC + '/mw/data', DST + '/mw/data')            # the Milky Way engine's files (World 4)
shutil.copytree(SS_DATA, DST + '/ss/data')
for f in ('icon-192.png', 'icon-512.png', 'icon-maskable-512.png', 'apple-touch-icon.png', 'favicon-32.png'):
    shutil.copy(f'{ICONS}/{f}', f'{DST}/icons/{f}')

# ---------------- manifest ----------------
man = {'id': './', 'name': NAME, 'short_name': SHORT, 'description': DESC, 'lang': 'en', 'dir': 'ltr',
       'start_url': './', 'scope': './', 'display': 'fullscreen', 'display_override': ['fullscreen', 'standalone'],
       'orientation': 'any', 'background_color': '#000000', 'theme_color': '#000000', 'categories': ['education', 'science'],
       'icons': [{'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
                 {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
                 {'src': 'icons/icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}]}
json.dump(man, open(DST + '/manifest.webmanifest', 'w'), indent=1, ensure_ascii=False)

# ---------------- the two engines as stand-alone pages: solar-system/ and milky-way/ ----------------
# Each is the engine's own stand-alone build; a two-line shim sends its data requests to the copies this app already
# serves (ss/data/, mw/data/), so nothing is stored twice.
def subpage(src, folder, share, favicon=True):
    h = open(src).read()
    a = '<meta charset="utf-8">'
    assert h.startswith('<!doctype html>') and h.count(a) >= 1, src
    shim = ('<script>/* stand-alone page on the same site as The Web Within: its data files are the ones the app keeps under '
            + share + ' */(function(){var f=window.fetch.bind(window);window.fetch=function(u,o){if(typeof u==="string"&&u.indexOf("data/")===0)u="' + share + '"+u;return f(u,o);};})();</script>')
    extra = '<link rel="icon" type="image/png" sizes="32x32" href="../icons/favicon-32.png"><link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">' if favicon else ''
    h = h.replace(a, a + shim + extra, 1)
    os.makedirs(DST + '/' + folder, exist_ok=True)
    open(DST + '/' + folder + '/index.html', 'w').write(h)
subpage('/home/claude/solar/out/index.html', 'solar-system', '../ss/')
subpage('/home/claude/galaxy/out/index.html', 'milky-way', '../mw/')

# ---------------- the file table: every file the page can ask for, with a content hash and size ----------------
FILES = {}
for root, _, names in os.walk(DST):
    for n in sorted(names):
        full = os.path.join(root, n); rel = os.path.relpath(full, DST).replace(os.sep, '/')
        if rel in ('index.html', 'sw.js', 'README.md', '.nojekyll'): continue
        FILES[rel] = [hashlib.sha256(open(full, 'rb').read()).hexdigest()[:12], os.path.getsize(full)]
FILES = dict(sorted(FILES.items()))
TOTAL = sum(v[1] for v in FILES.values())
FJS = json.dumps(FILES, separators=(',', ':'))

# ---------------- service worker ----------------
SW = r"""/* The Web Within II, service worker (build %VERSION%). The page is network-first; every other file is kept under
   a key carrying its content hash, so a new version fetches only what changed. */
const VERSION = '%VERSION%';
const FILES = %FILES%;
const CORE = 'webwithin-core', DATA = 'webwithin-data';
const SCOPE = self.registration.scope, SP = new URL(SCOPE).pathname;
const keyOf = p => SCOPE + p + '?h=' + FILES[p][0];
function keyFor(url) {
  const u = new URL(url);
  if (u.origin !== self.location.origin || !u.pathname.startsWith(SP)) return null;
  const p = decodeURIComponent(u.pathname.slice(SP.length));
  return FILES[p] ? keyOf(p) : null;
}
const isPage = url => { const p = new URL(url).pathname; return p === SP || p === SP + 'index.html'; };
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const core = await caches.open(CORE);
    try { const r = await fetch(SCOPE, { cache: 'no-cache' }); if (r.ok) await core.put(SCOPE, r); } catch (x) {}
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith('webwithin-') && k !== CORE && k !== DATA) await caches.delete(k);
    const d = await caches.open(DATA), want = new Set(Object.keys(FILES).map(keyOf));
    for (const r of await d.keys()) if (!want.has(r.url)) await d.delete(r);     // files of older versions
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  if (r.mode === 'navigate' && r.url.startsWith(SCOPE)) {
    if (isPage(r.url)) { e.respondWith(page(e)); return; }
    let p = decodeURIComponent(new URL(r.url).pathname.slice(SP.length)); if (p === '' || p.endsWith('/')) p += 'index.html';
    if (FILES[p]) e.respondWith(file(new Request(SCOPE + p), keyOf(p)));
    return;
  }
  const k = keyFor(r.url);
  if (k) { e.respondWith(file(r, k)); return; }
  const h = new URL(r.url).hostname;
  if (h === 'fonts.googleapis.com' || h === 'fonts.gstatic.com') e.respondWith(font(r));
});
async function page(e) {
  const core = await caches.open(CORE);
  const net = fetch(e.request).then(res => { if (res.ok && isPage(e.request.url)) core.put(SCOPE, res.clone()); return res; });
  e.waitUntil(net.then(() => {}, () => {}));
  const saved = await core.match(SCOPE);
  if (!saved) return net.catch(() => new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="background:#000;color:#ddd;font:16px sans-serif;padding:24px">The Web Within needs a connection the first time it opens.', { headers: { 'content-type': 'text/html; charset=utf-8' } }));
  // a slow or absent network: the saved copy after 3.5 s (the fresh one is still stored when it arrives)
  return Promise.race([net.catch(() => saved), new Promise(ok => setTimeout(() => ok(saved), 3500))]);
}
async function file(r, k) {
  const d = await caches.open(DATA);
  const hit = await d.match(k);
  if (hit) return hit;
  const res = await fetch(r);
  if (res.status === 200) d.put(k, res.clone());
  return res;
}
async function font(r) {
  const hit = await caches.match(r, { ignoreVary: true });
  if (hit) return hit;
  try { const res = await fetch(r); if (res.ok || res.type === 'opaque') (await caches.open(CORE)).put(r, res.clone()); return res; }
  catch (x) { return Response.error(); }
}
"""
open(DST + '/sw.js', 'w').write(SW.replace('%VERSION%', VERSION).replace('%FILES%', FJS))

# ---------------- the page ----------------
html = open(SRC + '/index.html').read()
head0 = '<!doctype html><html><head><meta charset=utf8>'
assert html.startswith(head0)
og = (f'<meta property="og:type" content="website"><meta property="og:title" content="{NAME}"><meta property="og:description" content="{DESC}">'
      + (f'<meta property="og:url" content="{BASE}"><meta property="og:image" content="{BASE}icons/icon-512.png"><meta name="twitter:card" content="summary">' if BASE else ''))
head = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>{NAME}</title><meta name="description" content="{DESC}">'
        '<meta name="theme-color" content="#000000"><link rel="manifest" href="manifest.webmanifest">'
        '<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png"><link rel="apple-touch-icon" href="icons/apple-touch-icon.png">'
        '<meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">'
        f'<meta name="apple-mobile-web-app-title" content="{SHORT}"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">' + og)
html = head + html[len(head0):]
for dup in ('<meta charset="utf-8">\n<title>The Web Within II</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n',):
    assert html.count(dup) == 1, 'skeleton changed'; html = html.replace(dup, '', 1)
html = html.replace('body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}',
                    'body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#000;color:#eee}', 1)

btn_anchor = '<span class="long">Data and methods</span><span class="short">About</span></button>'
assert html.count(btn_anchor) == 1
html = html.replace(btn_anchor, btn_anchor + '\n    <button class="btn" id="appBtn" aria-expanded="false" aria-controls="appMenu"><span class="long">Use as an app</span><span class="short">App</span></button>', 1)

panel = """<div class="menu" id="appMenu" hidden role="dialog" aria-label="Use The Web Within as an app">
  <h3>Use it as an app</h3>
  <p id="appWhere"></p>
  <button type="button" id="appInstall" hidden><span>Install</span><em>Adds it to your home screen or apps; it then opens full screen</em></button>
  <button type="button" id="appSave"><span id="appSaveT">Save for offline</span><em id="appSaveE">Keeps all twelve worlds on this device (%MB% MB) so it opens with no connection</em></button>
  <div class="abar" id="appBar" hidden><i id="appFill"></i></div>
  <p id="appStatus"></p>
</div>""".replace('%MB%', str(round(TOTAL / 1e6)))
menu_anchor = '<div class="menu" id="menu" hidden role="menu" aria-label="Destinations"></div>'
assert html.count(menu_anchor) == 1
html = html.replace(menu_anchor, menu_anchor + '\n' + panel, 1)

css = """<style>
#appMenu { width: min(330px, calc(100% - 32px)); }
#appMenu p { margin: 4px 8px 8px; font: 400 12.5px/1.45 var(--f-text); color: var(--ink-2); }
#appMenu p:empty { display: none; }
#appMenu p b { color: var(--ink); font-weight: 500; }
#appMenu button[disabled] { opacity: 0.65; cursor: default; }
#appMenu button[disabled]:hover { background: none; }
#appMenu .abar { height: 3px; margin: 2px 8px 8px; border-radius: 2px; background: var(--line); overflow: hidden; }
#appMenu .abar i { display: block; height: 100%; width: 0; background: var(--ember); transition: width 0.25s; }
</style>"""

js = r"""<script>
/* The standalone app: install, save for offline, updates. */
(() => {
  const FILES = %FILES%, TOTAL = %TOTAL%, CORE = 'webwithin-core', DATA = 'webwithin-data';
  const $ = id => document.getElementById(id);
  const btn = $('appBtn'), panel = $('appMenu'), where = $('appWhere'), inst = $('appInstall'), save = $('appSave');
  const saveT = $('appSaveT'), saveE = $('appSaveE'), bar = $('appBar'), fill = $('appFill'), stat = $('appStatus');
  const mb = b => (b / 1e6).toFixed(b < 1e7 ? 1 : 0);
  const standalone = () => matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: fullscreen)').matches || navigator.standalone === true;
  const ua = navigator.userAgent, iOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const macSafari = !iOS && /Macintosh/.test(ua) && /Safari\//.test(ua) && !/Chrome|Chromium|Edg\/|Firefox/.test(ua);
  const android = /Android/.test(ua), firefox = /Firefox\//.test(ua);
  const scope = new URL('./', document.baseURI).href, keyOf = p => scope + p + '?h=' + FILES[p][0];
  const canSave = 'serviceWorker' in navigator && 'caches' in window && window.isSecureContext;
  let deferred = null, saving = false;
  function toast(msg, ms) { const t = $('toast'); if (!t) return; t.textContent = msg; t.classList.remove('gone'); clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.add('gone'), ms || 6000); }
  function howTo() {
    if (standalone()) return 'You are in the installed app.';
    if (deferred) return '';
    if (iOS) return 'On iPhone or iPad: open this page in Safari, tap <b>Share</b>, then <b>Add to Home Screen</b>.';
    if (macSafari) return 'In Safari on a Mac: <b>File → Add to Dock</b>.';
    if (android) return 'On Android: open the browser menu (⋮) and choose <b>Install app</b> or <b>Add to Home screen</b>.';
    if (firefox) return 'Firefox on a computer cannot install sites as apps; Chrome, Edge or Safari can. You can still save it for offline use here.';
    return 'In Chrome or Edge: the install icon at the right of the address bar, or menu → <b>Install</b>.';
  }
  async function counts() {
    const c = await caches.open(DATA); let n = 0, b = 0;
    for (const p in FILES) if (await c.match(keyOf(p))) { n++; b += FILES[p][1]; }
    return { n, b, all: Object.keys(FILES).length };
  }
  async function refresh() {
    where.innerHTML = howTo();
    if (!canSave) { save.hidden = true; stat.textContent = 'This browser cannot keep it for offline use.'; return; }
    if (saving) return;
    const k = await counts();
    if (k.n === k.all) { saveT.textContent = 'Saved for offline ✓'; saveE.textContent = `All twelve worlds are on this device (${mb(k.b)} MB)`; save.disabled = true; stat.textContent = ''; }
    else { save.disabled = false; saveT.textContent = k.n ? 'Finish saving for offline' : 'Save for offline'; stat.textContent = k.n ? `${mb(k.b)} of ${mb(TOTAL)} MB already kept from the worlds you visited.` : ''; }
  }
  async function saveAll() {
    if (saving) return; saving = true; save.disabled = true; bar.hidden = false;
    let b = 0;
    try {
      const core = await caches.open(CORE), page = await fetch(scope, { cache: 'no-cache' });
      if (page.ok) await core.put(scope, page);
      const c = await caches.open(DATA);
      for (const p in FILES) {
        const k = keyOf(p);
        if (!(await c.match(k))) { const r = await fetch(p, { cache: 'no-cache' }); if (!r.ok) throw new Error(p + ': ' + r.status); await c.put(k, r); }
        b += FILES[p][1]; fill.style.width = (100 * b / TOTAL).toFixed(1) + '%';
        saveT.textContent = `Saving… ${Math.floor(100 * b / TOTAL)}%`; stat.textContent = `${mb(b)} of ${mb(TOTAL)} MB`;
      }
      try {                                                    // the typefaces, if the browser can fetch them
        const css = document.querySelector('link[rel=stylesheet][href*="fonts.googleapis"]');
        if (css) { const r = await fetch(css.href, { mode: 'cors' }); if (r.ok) { const t = await r.clone().text(); await core.put(css.href, r);
          for (const u of new Set(t.match(/https:\/\/fonts\.gstatic\.com\/[^)'"]+/g) || [])) { const f = await fetch(u, { mode: 'cors' }); if (f.ok) await core.put(u, f); } } }
      } catch (x) {}
      if (navigator.storage && navigator.storage.persist) { try { await navigator.storage.persist(); } catch (x) {} }
      saving = false; bar.hidden = true; await refresh(); toast('Saved: The Web Within now opens without a connection.');
    } catch (x) {
      saving = false; bar.hidden = true; save.disabled = false; saveT.textContent = 'Save for offline';
      stat.textContent = 'Saving stopped (' + (navigator.onLine ? x.message : 'no connection') + '). Try again; what is saved stays saved.';
    }
  }
  function open(v) { panel.hidden = !v; btn.setAttribute('aria-expanded', v ? 'true' : 'false'); if (v) refresh(); }
  btn.addEventListener('click', e => { e.stopPropagation(); open(panel.hidden); });
  document.addEventListener('pointerdown', e => { if (!panel.hidden && !panel.contains(e.target) && !btn.contains(e.target)) open(false); }, true);
  addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) open(false); });
  save.addEventListener('click', saveAll);
  inst.addEventListener('click', async () => { if (!deferred) return; deferred.prompt(); try { await deferred.userChoice; } catch (x) {} deferred = null; inst.hidden = true; refresh(); });
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); deferred = e; inst.hidden = false; if (!panel.hidden) refresh(); });
  addEventListener('appinstalled', () => { deferred = null; inst.hidden = true; toast('Installed. Open “Web Within” from your apps or home screen.'); });
  if (canSave) {
    const hadController = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.register('sw.js').catch(() => {});
    navigator.serviceWorker.addEventListener('controllerchange', () => { if (hadController) toast('A newer version has arrived: reload to see it.', 9000); });
    if (standalone()) {                                          // first launch of the installed app: suggest saving it
      let seen = null; try { seen = localStorage.getItem('webWithinAppTip'); } catch (x) {}
      if (!seen) counts().then(k => { if (k.n < k.all) setTimeout(() => toast('Tip: “App” → Save for offline keeps every world on this device.', 8000), 4000); try { localStorage.setItem('webWithinAppTip', '1'); } catch (x) {} });
    }
  }
})();
</script>""".replace('%FILES%', FJS).replace('%TOTAL%', str(TOTAL))
tail = '</body></html>'
assert html.rstrip().endswith(tail)
html = html.rstrip()[:-len(tail)] + css + '\n' + js + '\n' + tail + '\n'
open(DST + '/index.html', 'w').write(html)

open(DST + '/.nojekyll', 'w').write('')
open(DST + '/README.md', 'w').write(f"""# {NAME}

{DESC}

Twelve worlds, each drawn from measurements or from physics run for it: the cosmic web (an N-body simulation), Laniakea,
the Local Group, the Milky Way, the Sun's neighbourhood, the Solar System at 20:00 IST on 24 November 2026, Earth, the
Indian Institute of Science at night, a stargazer on the lawn, his eye, his retina, and the neurons of his primary visual
cortex, which open back onto the cosmic web. Sources, methods and caveats are in the app under "Data and methods".

**Open it:** https://astrophysicist-abhi26.github.io/web-within/

**New in build 17**
- *World 4, the Milky Way*, is a 3-D engine built on ESA's Gaia-based map of the Galaxy: its light and dust in measured
  layers, the bar, bulge and warp, stars on orbits with time controls, the Magellanic Clouds, the Sagittarius stream,
  globular clusters and dwarf galaxies, and the Galactic centre down to the S-stars and a ray-traced black hole, Sgr A*.
- *Worlds 6 and 7, the Solar System and Earth*, run in the full Solar System engine: planets and moons from mission maps,
  positions from JPL ephemerides, Earth's clouds from NASA satellite imagery.
- Both engines also open on their own: [solar-system/](solar-system/) and [milky-way/](milky-way/).

**Use it as an app.** Open the site, then "Use as an app": *Install* (Chrome, Edge, Android) or, on iPhone/iPad, Safari's
Share → Add to Home Screen; on a Mac in Safari, File → Add to Dock. "Save for offline" keeps all {round(TOTAL / 1e6)} MB on the
device so it opens with no connection.

**Run it locally.** Any static web server, from this folder: `python3 -m http.server 8000`, then open http://localhost:8000.
(Opening index.html directly from the disk does not work: browsers do not let a file:// page load its data files.)

**What is in this repository**
- `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`: the app
- `data/`: the files of the twelve worlds; `mw/data/`: the Milky Way engine; `ss/data/`: the Solar System engine
- `solar-system/`, `milky-way/`: the two engines as stand-alone pages (they share the files above)
- `source/`: the code that builds all of it (see `source/README.md`); the raw datasets are not in the repository

**Requirements.** A browser with WebGL 2 (current Chrome, Edge, Firefox, Safari 15+ on Mac, iPhone and iPad).

Build {VERSION}. Made with Claude.
""")

print('app:', DST, '| files', len(FILES) + 3, '| data + icons', round(TOTAL / 1e6, 1), 'MB | index.html', round(os.path.getsize(DST + '/index.html') / 1e3), 'kB')
