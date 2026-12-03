"""W4-05-ENGINE (INFO): the Milky Way engine with the Kerr black hole, rendered headless at six views.

No pass mark: this records that the patched research pages run (no page errors) and keeps the screenshots for
Abhishek's review. Views (milky-way/index.html?test&view=N&hq): 17 Sgr A*, 16 the S-stars, 15 the nuclear star cluster,
14 the Galactic centre, 0 the whole Galaxy face-on, 7 the bar and the centre. Chromium with SwiftShader, 1280 x 800."""
import asyncio, json, os, pathlib, socket, subprocess, sys, time
from common import record, run, REPO
OUT = REPO / 'science' / 'evidence' / 'W4-05-ENGINE'
STAMP = time.strftime('%Y%m%dT%H%M%S', time.gmtime())
VIEWS = {17: 'sgra', 16: 'sstars', 15: 'nuclear_cluster', 14: 'galactic_centre', 0: 'face_on', 7: 'bar'}


async def shoot(port, chrome):
    from playwright.async_api import async_playwright
    res = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        for v, name in VIEWS.items():
            pg = await b.new_page(viewport={'width': 1280, 'height': 800}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' and '404' not in m.text else None)
            await pg.goto(f'http://127.0.0.1:{port}/milky-way/index.html?test&view={v}&hq', wait_until='load', timeout=120000)
            await pg.wait_for_timeout(45000)
            await pg.screenshot(path=str(OUT / f'{STAMP}_view{v:02d}_{name}.png'))   # stamped: earlier runs keep theirs
            res[name] = {'view': v, 'errors': errs}
            await pg.close()
        await b.close()
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        res = asyncio.run(shoot(port, os.environ.get('CHROME', '/usr/bin/google-chrome')))
    finally:
        srv.terminate()
    nerr = sum(len(r['errors']) for r in res.values())
    record('W4-05-ENGINE', ['W4-05'], 'INFO', f"six views of the patched engine rendered headless; {nerr} page errors", res,
           inputs=[REPO / 'milky-way' / 'index.html', REPO / 'source' / 'milky-way' / 'src' / '11_gc.js'] + sorted(OUT.glob(f'{STAMP}_*.png')),
           limitations=['Screenshots for review, not a test: no pass mark was declared. SwiftShader, not a real GPU; the iPad must be checked by eye.',
                        'Near the hole the sky behind it is a sky map built from the engine\'s Galactic-centre particles plus a statistical star field (illustrative), not the engine\'s rendered scene.',
                        'Escaping rays leave the integration at 400 M; the outgoing chart\'s azimuth differs from the asymptotic one by about a/r = 0.002 rad there (up to ~2 pixels in the lensed background).'])

run('W4-05-ENGINE', ['W4-05'], main)
