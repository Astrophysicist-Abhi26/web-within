"""P2-BH-DISC-GPU (task W4-07): the page's thin disc on the GPU against the double-precision reference.

Tests fixed beforehand in science/prereg/W4-07_thin_disc.json:
  D2 (GPU) every disc pixel's redshift against g = 1/(u^t (1 - Omega lambda)), lambda = -alpha sin i, at i = 0.5 and 80 deg:
     99th percentile of |g/g_exact - 1| below 5e-3;
  D4 far observer at i = 80 deg, +-20 M, 192 x 192: disc-hit masks agree on >= 99% of pixels; for pixels both mark as hits,
     |r_gpu/r_cpu - 1| median < 1e-3 and 99th percentile < 1e-2, |T_gpu/T_cpu - 1| 99th percentile < 1e-2.
The page is built by source/sgra/web/build.py and rendered headless (Chromium, SwiftShader: IEEE single precision) with
?validate&disc=1&inc=..&mdot=log10(7.4e-8): far observer at 3000 M, one ray per pixel centre, eps = 0.01."""
import asyncio, functools, http.server, json, socket, subprocess, sys, threading, time, pathlib
import numpy as np
from common import record, REPO
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import disc as DS

PRE = REPO / 'science' / 'prereg' / 'W4-07_thin_disc.json'
WEB = REPO / 'source' / 'sgra' / 'web'
OUT = pathlib.Path('/home/claude/sgra_val')
MDOT = 7.4e-8


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(WEB / 'build.py'), str(OUT)], check=True, capture_output=True)
    return OUT / 'index.html'


async def grab(query):
    from playwright.async_api import async_playwright
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        pg = await b.new_page(viewport={'width': 400, 'height': 400})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f'http://127.0.0.1:{port}/index.html?{query}', wait_until='load')
        t0 = time.time()
        while time.time() - t0 < 900:
            v = await pg.evaluate('() => window.__val || null')
            if v: break
            await pg.wait_for_timeout(1000)
        await b.close()
    srv.shutdown()
    if not v:
        raise RuntimeError('no readback; page errors: ' + '; '.join(errs))
    return np.array(v['px'], np.float64).reshape(v['h'], v['w'], 4)


def main():
    page = build()
    disc = DS.Disc(mdot_edd=MDOT)
    res, ok = {}, True
    imgs = {}
    for inc in (0.5, 80.0):
        g = asyncio.run(grab(f'validate&disc=1&inc={inc}&mdot={np.log10(MDOT):.6f}'))
        r_g, Ef_g, fate_g, T_g = g[..., 0], g[..., 1], g[..., 2], g[..., 3]
        hit_g = fate_g == 2.0
        n = r_g.shape[0]
        s = (np.arange(n) + 0.5) / n * 2 - 1
        al, be = np.meshgrid(s * 20, s * 20)
        ut, Om = DS.ut_circ(r_g[hit_g], disc.a)
        gex = 1 / (ut * (1 - Om * (-al[hit_g] * np.sin(np.radians(inc)))))
        dev = np.abs((1 / Ef_g[hit_g]) / gex - 1)
        p99 = float(np.percentile(dev, 99))
        d2 = p99 < 5e-3
        ok &= d2
        res[f'D2_gpu_inc_{inc:g}'] = {'disc_pixels': int(hit_g.sum()), 'p99_rel_dev': p99, 'median_rel_dev': float(np.median(dev)), 'max_rel_dev': float(dev.max()), 'pass': d2}
        imgs[f'gpu_{inc:g}'] = g.astype(np.float32)
        if inc == 80.0:
            cpu = DS.render_far(disc, np.radians(inc), half=20.0, npix=n, R=3000.0, eps=0.01)
            hit_c = cpu['hit']
            agree = float(np.mean(hit_c == hit_g))
            both = hit_c & hit_g
            dr = np.abs(r_g[both] / cpu['r'][both] - 1)
            dT = np.abs(T_g[both] / cpu['T_obs'][both] - 1)
            d4 = agree >= 0.99 and np.median(dr) < 1e-3 and np.percentile(dr, 99) < 1e-2 and np.percentile(dT, 99) < 1e-2
            ok &= d4
            res['D4'] = {'mask_agreement': agree, 'pixels_both': int(both.sum()), 'only_gpu': int((hit_g & ~hit_c).sum()), 'only_cpu': int((hit_c & ~hit_g).sum()),
                         'r_median_rel': float(np.median(dr)), 'r_p99_rel': float(np.percentile(dr, 99)), 'T_p99_rel': float(np.percentile(dT, 99)),
                         'T_median_rel': float(np.median(dT)), 'pass': d4}
            for k in ('hit', 'r', 'g', 'T_obs'):
                imgs[f'cpu80_{k}'] = cpu[k]
    np.savez_compressed(REPO / 'science' / 'evidence' / 'P2-BH-DISC-GPU_images.npz', **imgs)
    record('P2-BH-DISC-GPU', ['W4-07'], 'PASS' if ok else 'FAIL',
           f"D2 on the GPU (i = 0.5, 80 deg) and D4 GPU vs CPU at i = 80 deg: " + ('PASS' if ok else 'FAIL') +
           f" (mask agreement {res['D4']['mask_agreement']:.4f}, r p99 {res['D4']['r_p99_rel']:.1e}, T p99 {res['D4']['T_p99_rel']:.1e})",
           res, inputs=[PRE, page, WEB / 'page.html', WEB / 'kerr_glsl.js', REPO / 'source/sgra/disc.py'],
           tolerance={k: json.load(open(PRE))['tests'][k] for k in ('D2_face_on_redshift', 'D4_gpu_vs_cpu')},
           limitations=['SwiftShader (IEEE single precision on the CPU); a phone GPU may differ in rounding',
                        'the far observer starts at 3000 M in both codes (not at infinity)'])


if __name__ == '__main__':
    main()
