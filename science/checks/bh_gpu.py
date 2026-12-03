"""P2-BH-GPU (task W4-05): the Sgr A* page's WebGL2 shader against the double-precision reference.

Tolerances fixed before this check first ran: science/prereg/BH-K_kerr.json (G1): shadow boundary radius within 1%,
unblurred ring diameter within 1%, total flux within 5%, normalized cross-correlation of the images >= 0.98.
The page (source/sgra/web, built by build.py) is rendered headless (Chromium, SwiftShader: IEEE single precision) with
?validate: far observer, a = 0.94, i = 150 deg, 192 x 192 pixels over +-20 M, the reference n0, eps = 0.01, r_out = 100,
no turbulence, no stars, one sample per pixel centre - the settings of the reference image in P2-BH-EHT."""
import json, subprocess, sys, time, os, pathlib, socket
import numpy as np
from common import record, run, REPO, sha256
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import riaf as RF

PRE = REPO / 'science' / 'prereg' / 'BH-K_kerr.json'
EVD = REPO / 'science' / 'evidence' / 'P2-BH-GPU'
# FLOW=kepler: the W4-05 Keplerian flow against P2-BH-EHT's images; otherwise (default since W4-06) the sub-Keplerian
# flow of Pu et al. (2016) against P2-BH-SUBK's, pre-registered as G1 in science/prereg/W4-06_subkeplerian.json
FLOW = os.environ.get('FLOW', 'subk')
REFNPZ = REPO / 'science' / 'evidence' / ('P2-BH-EHT_reference_images.npz' if FLOW == 'kepler' else 'P2-BH-SUBK_reference_images.npz')
if FLOW != 'kepler':
    PRE = REPO / 'science' / 'prereg' / 'W4-06_subkeplerian.json'
WEB = REPO / 'source' / 'sgra' / 'web'
CAPTURE = '''
import asyncio, json, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=sys.argv[3], args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
        pg = await b.new_page(viewport={'width': 192, 'height': 192})
        await pg.goto(sys.argv[1], wait_until='load')
        for _ in range(900):
            if await pg.evaluate('() => window.__val ? 1 : 0'): break
            await pg.wait_for_timeout(1000)
        json.dump(await pg.evaluate('() => window.__val'), open(sys.argv[2], 'w'))
        await b.close()
asyncio.run(main())
'''


def capture():
    out = pathlib.Path('/tmp/sgra_val_build'); out.mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(WEB / 'build.py'), str(out)], check=True, capture_output=True)
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=out, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        cap = pathlib.Path('/tmp/sgra_capture.py'); cap.write_text(CAPTURE)
        (EVD / 'data').mkdir(parents=True, exist_ok=True)
        dst = EVD / 'data' / 'gpu_readback.json'          # in a subfolder: the registers read only evidence records
        subprocess.run([sys.executable, str(cap), f'http://127.0.0.1:{port}/index.html?validate&flow={FLOW}', str(dst), os.environ.get('CHROME', '/usr/bin/google-chrome')], check=True, timeout=1200)
    finally:
        srv.terminate()
    return dst, out / 'index.html'


def main():
    dst, page = capture()
    v = json.load(open(dst))
    g = np.array(v['px'], np.float64).reshape(v['h'], v['w'], 4)
    Tg, fate_g = g[..., 0] * 1e9, g[..., 1]
    d = np.load(REFNPZ)
    I = d['I'][1]; pix = float(d['pix_uas']); fate_r = d['fate']
    Tr = RF.brightness_temperature(I, 2.3e11)
    ncap_g, ncap_r = int(np.sum(fate_g > 0.5)), int(np.sum(fate_r == 1))
    rad_rel = np.sqrt(ncap_g / ncap_r) - 1
    flux_rel = Tg.sum() / Tr.sum() - 1
    dg, _, _ = RF.ring_diameter(Tg, pix); dr, _, _ = RF.ring_diameter(Tr, pix)
    a, b = Tg - Tg.mean(), Tr - Tr.mean()
    ncc = float(np.sum(a * b) / np.sqrt(np.sum(a * a) * np.sum(b * b)))
    res = {'shadow_pixels_gpu_ref': [ncap_g, ncap_r], 'shadow_radius_rel_diff': float(rad_rel),
           'ring_diameter_gpu_ref_uas': [dg, dr], 'ring_rel_diff': float(dg / dr - 1),
           'flux_rel_diff': float(flux_rel), 'flux_Jy_gpu': float(2.4 * (1 + flux_rel)), 'ncc': ncc,
           'peak_Tb_gpu_ref_K': [float(Tg.max()), float(Tr.max())], 'max_abs_pixel_diff_over_peak': float(np.max(np.abs(Tg - Tr)) / Tr.max())}
    ok = abs(rad_rel) <= 0.01 and abs(dg / dr - 1) <= 0.01 and abs(flux_rel) <= 0.05 and ncc >= 0.98
    summary = (f"shadow radius {rad_rel*100:+.2f}%, ring {dg:.2f} vs {dr:.2f} uas ({(dg/dr-1)*100:+.2f}%), flux {flux_rel*100:+.2f}%, "
               f"correlation {ncc:.4f}: {'PASS' if ok else 'FAIL'} (tolerances 1%, 1%, 5%, 0.98)")
    res['flow'] = 'W4-05 Keplerian' if FLOW == 'kepler' else 'W4-06 sub-Keplerian (Pu et al. 2016, alpha = beta = 0.5)'
    summary = ('[' + res['flow'] + '] ') + summary
    record('P2-BH-GPU', ['W4-05' if FLOW == 'kepler' else 'W4-06'], 'PASS' if ok else 'FAIL', summary, res, inputs=[PRE, REFNPZ, dst, page, WEB / 'kerr_glsl.js'],
           tolerance=json.loads(PRE.read_text())['tests']['G1_gpu'],
           limitations=['SwiftShader emulates the GPU on the CPU with IEEE single precision; real GPUs may differ in transcendental functions (exp, pow, log) at the 1e-6 level.',
                        'One view (the far observer). Cameras near the hole use the same integrator and emission code; their frame (the static observer) is tested only by construction.',
                        'The page starts rays at 3000 M, the reference at 10,000 M (an offset of about M b / R = 0.002 M).'])

run('P2-BH-GPU', ['W4-05'], main)
