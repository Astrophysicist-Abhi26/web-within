"""P2-CMB-MAP (task FEAT-01, decision D9): the CMB map as shipped to the page, against the Planck PR3 source.

Pre-registered in science/prereg/FEAT-01_cmb.json (committed in be0b29b, 13 Dec 2026 15:14 IST):
  M1 fidelity: the shipped map, decoded the way the page samples it, against the same downgrade of the source FITS map:
     RMS of the difference <= 1% of the source's RMS inside the SMICA confidence mask.
  M2 orientation (on the page: the dipole view's hottest point within 1 deg of Planck's direction; the Galactic centre
     at (0, 0) within 0.1 deg) and M3 spectrum (needs a spherical-harmonic transform) are run when the page exists /
     when a transform is available; until then this check is BLOCKED with M1's result recorded.
Self-tests of the numpy HEALPix code (not pre-registered, INFO): G1 base pixels at Nside 1, G2 round trips, G3 equal
areas, G4 the confidence mask lies along the Galactic plane."""
import json, os, pathlib, sys
import numpy as np
from common import record, run, REPO, Blocked

sys.path.insert(0, str(REPO / 'source' / 'cmb'))
from healpix_nest import pix2zphi, zphi2pix, zphi2xyf_cont, pix2xyf

DATA = REPO / 'source' / 'cmb' / 'web' / 'data'
SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', REPO.parent / 'data' / 'CMB' / 'derived'))
NS = 512


def selftests():
    z, phi = pix2zphi(1, np.arange(12))
    g1 = bool(np.allclose(z, [2 / 3] * 4 + [0] * 4 + [-2 / 3] * 4) and np.allclose(phi / np.pi, [.25, .75, 1.25, 1.75, 0, .5, 1, 1.5, .25, .75, 1.25, 1.75]))
    g2 = {}
    for ns in (1, 2, 64, 512):
        p = np.arange(12 * ns * ns); zz, pp = pix2zphi(ns, p); g2[ns] = int((zphi2pix(ns, zz, pp) != p).sum())
    rng = np.random.default_rng(20261213); N = 12_000_000
    c = np.bincount(zphi2pix(16, rng.uniform(-1, 1, N), rng.uniform(0, 2 * np.pi, N)), minlength=3072); e = N / 3072
    g3 = float(((c - e) ** 2 / e).sum() / 3071)
    T = np.load(SRC / f'smica_TMASK_nside{NS}_nest.npy'); zc, _ = pix2zphi(NS, np.arange(12 * NS * NS))
    b = np.degrees(np.arcsin(zc)); masked = T < 0.5
    g4 = {'masked_fraction': float(masked.mean()), 'median_abs_b_of_masked_deg': float(np.median(np.abs(b[masked]))),
          'masked_fraction_within_5deg_of_plane': float(masked[np.abs(b) < 5].mean()), 'masked_fraction_beyond_30deg': float(masked[np.abs(b) > 30].mean())}
    return {'G1_base_pixels_exact': g1, 'G2_round_trip_mismatches': g2, 'G3_equal_area_chi2_per_dof': round(g3, 4), 'G4_mask_along_plane': g4}


def m1():
    src = np.load(SRC / f'smica_I_nside{NS}_nest.npy').astype(np.float64) * 1e6
    T = np.load(SRC / f'smica_TMASK_nside{NS}_nest.npy')
    from PIL import Image
    rgb = np.asarray(Image.open(DATA / f'smica_I_n{NS}.png').convert('RGB')).astype(np.float64)
    A = (rgb[..., 0] * 256 + rgb[..., 1]) * 0.1 - 2000.0                # the page's decoding (page.html: tex16)
    p = np.arange(12 * NS * NS); z, phi = pix2zphi(NS, p)
    x, y, f = zphi2xyf_cont(NS, z, phi)                       # what the shader computes for each pixel's centre
    ix = np.clip(np.floor(x).astype(int), 0, NS - 1); iy = np.clip(np.floor(y).astype(int), 0, NS - 1)
    got = A[(f // 4) * NS + iy, (f % 4) * NS + ix]
    m = T > 0.5
    d = got - src
    ratio = float(np.sqrt(np.mean(d[m] ** 2)) / np.std(src[m]))
    # the texel the shader reads must be the pixel's own texel (the packing and the lookup agree)
    ixp, iyp, fp = pix2xyf(NS, p)
    same = int(((ixp == ix) & (iyp == iy) & (fp == f)).sum())
    return {'rms_diff_uK': float(np.sqrt(np.mean(d[m] ** 2))), 'rms_source_uK': float(np.std(src[m])), 'ratio': ratio,
            'max_abs_diff_uK_all_sky': float(np.abs(d).max()), 'texel_is_the_pixels_own': f'{same} of {p.size}',
            'pass': ratio <= 0.01}


def m2():
    """the page as built (source/cmb/web/build.py), headless: a monopole + dipole fitted to the rendered raw-sky values of
    the whole-sky view (Mollweide is equal-area, so every rendered pixel has the same weight), and the page's own
    directions at the centre of the whole-sky view and of the sky view after 'look at the Galactic centre'."""
    import asyncio, base64, functools, http.server, shutil, socket, subprocess, tempfile, threading
    from playwright.async_api import async_playwright
    out = pathlib.Path(tempfile.mkdtemp(prefix='cmb_page_'))
    subprocess.run([sys.executable, str(REPO / 'source' / 'cmb' / 'web' / 'build.py'), str(out)], check=True, capture_output=True)
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out)); h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    chrome = os.environ.get('CHROME', '/usr/bin/google-chrome')
    async def go():
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=chrome, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
            pg = await b.new_page(viewport={'width': 1440, 'height': 720}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            await pg.goto(f'http://127.0.0.1:{port}/index.html?test&view=moll&raw=1', wait_until='load')
            for _ in range(120):
                if await pg.evaluate('() => !!(window.__cmb && window.__cmb.ready())'): break
                await pg.wait_for_timeout(500)
            await pg.wait_for_timeout(1000)
            r = await pg.evaluate('() => window.__cmb.readT()')
            W, H = await pg.evaluate('() => window.__cmb.size()')
            c_moll = await pg.evaluate(f'() => window.__cmb.dirAt({W / 2 - 0.5}, {H / 2 - 0.5})')
            await pg.evaluate('() => window.__cmb.set({gc: true})'); await pg.wait_for_timeout(500)
            c_sky = await pg.evaluate(f'() => window.__cmb.dirAt({W / 2 - 0.5}, {H / 2 - 0.5})')
            # INFO: the pinhole view at a high latitude, where the shader computes no projection trigonometry
            await pg.evaluate('() => window.__cmb.set({view: "sky", raw: false, yaw: 0.7, pitch: 0.96, fov: 0.7})'); await pg.wait_for_timeout(500)
            r_sky = await pg.evaluate('() => window.__cmb.readT()'); cam = await pg.evaluate('() => window.__cmb.cam()')
            await b.close()
            return r, c_moll, c_sky, errs, r_sky, cam
    r, c_moll, c_sky, errs, r_sky, cam = asyncio.run(go())
    srv.shutdown(); shutil.rmtree(out, ignore_errors=True)
    if 'error' in r: raise Blocked('page: ' + r['error'])
    W, H = r['W'], r['H']
    T = np.frombuffer(base64.b64decode(r['T']), '<f4').reshape(H, W); A = np.frombuffer(base64.b64decode(r['A']), np.uint8).reshape(H, W)
    yy, xx = np.mgrid[0:H, 0:W]                                   # GL rows: row 0 at the bottom
    x = (xx + 0.5) / W * 2 - 1; y = (yy + 0.5) / H * 2 - 1
    a = W / H; X = x * 2 * np.sqrt(2) * (a / 2 if a >= 2 else 1); Y = y * np.sqrt(2) * (1 if a >= 2 else 2 / a)
    inside = (X ** 2 / 8 + Y ** 2 / 2 <= 1) & (A > 0)
    th = np.arcsin(np.clip(Y / np.sqrt(2), -1, 1)); lat = np.arcsin(np.clip((2 * th + np.sin(2 * th)) / np.pi, -1, 1))
    lon = -np.pi * X / (2 * np.sqrt(2) * np.cos(th))
    n = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)[inside]
    t = T[inside].astype(np.float64)
    G = np.column_stack([np.ones(len(t)), n]); coef, *_ = np.linalg.lstsq(G, t, rcond=None)
    amp = float(np.linalg.norm(coef[1:])); d = coef[1:] / amp
    l_fit = float(np.degrees(np.arctan2(d[1], d[0])) % 360); b_fit = float(np.degrees(np.arcsin(d[2])))
    ref = np.array([np.cos(np.radians(48.253)) * np.cos(np.radians(264.021)), np.cos(np.radians(48.253)) * np.sin(np.radians(264.021)), np.sin(np.radians(48.253))])
    ang = float(np.degrees(np.arccos(np.clip(d @ ref, -1, 1))))
    # INFO: the page's rendered values against the shipped atlas, interpolated as the shader does (decoding and lookup on the GPU)
    from PIL import Image
    rgb = np.asarray(Image.open(DATA / f'smica_I_n{NS}.png').convert('RGB')).astype(np.float64)
    Aq = (rgb[..., 0] * 256 + rgb[..., 1]) * 0.1 - 2000.0
    zc = n[:, 2]; ph = np.arctan2(n[:, 1], n[:, 0]); xq, yq, fq = zphi2xyf_cont(NS, zc, ph)
    cx = np.clip(xq - 0.5, 0, NS - 1); cy = np.clip(yq - 0.5, 0, NS - 1); i0x = np.floor(cx).astype(int); i0y = np.floor(cy).astype(int)
    fx = cx - i0x; fy = cy - i0y; i1x = np.minimum(i0x + 1, NS - 1); i1y = np.minimum(i0y + 1, NS - 1); bx = (fq % 4) * NS; by = (fq // 4) * NS
    v = lambda ix, iy: Aq[by + iy, bx + ix]
    ref_T = (v(i0x, i0y) * (1 - fx) + v(i1x, i0y) * fx) * (1 - fy) + (v(i0x, i1y) * (1 - fx) + v(i1x, i1y) * fx) * fy
    dip = 3362.08 * (n @ ref)
    dd = t - dip - ref_T; page_vs_shipped = float(np.sqrt(np.mean(dd ** 2)))
    if os.environ.get('CMB_DUMP'): np.savez(os.environ['CMB_DUMP'], T=T, A=A, W=W, H=H)
    edge = np.minimum(np.minimum(xq, NS - xq), np.minimum(yq, NS - yq))          # texels from the face's edge
    big = np.abs(dd) > 10
    diag = {'median_abs_uK': float(np.median(np.abs(dd))), 'p99_abs_uK': float(np.percentile(np.abs(dd), 99)), 'frac_over_10uK': float(big.mean()),
            'median_edge_dist_of_big_texels': float(np.median(edge[big])) if big.any() else None, 'rms_within_2_texels_of_edge': float(np.sqrt(np.mean(dd[edge < 2] ** 2))) if (edge < 2).any() else None,
            'rms_elsewhere': float(np.sqrt(np.mean(dd[edge >= 2] ** 2))), 'rms_polar_caps': float(np.sqrt(np.mean(dd[np.abs(zc) > 2 / 3] ** 2))), 'rms_equatorial': float(np.sqrt(np.mean(dd[np.abs(zc) <= 2 / 3] ** 2)))}
    Ws, Hs = r_sky['W'], r_sky['H']; Ts = np.frombuffer(base64.b64decode(r_sky['T']), '<f4').reshape(Hs, Ws).astype(np.float64)
    ys, xs = np.mgrid[0:Hs, 0:Ws]; xs = (xs + 0.5) / Ws * 2 - 1; ys = (ys + 0.5) / Hs * 2 - 1; tf = np.tan(cam['fov'] / 2)
    dv = np.array(cam['F'])[None, None] + (xs * tf * Ws / Hs)[..., None] * np.array(cam['R'])[None, None] + (ys * tf)[..., None] * np.array(cam['U'])[None, None]
    nv = (dv / np.linalg.norm(dv, axis=-1, keepdims=True)).reshape(-1, 3)
    xq2, yq2, fq2 = zphi2xyf_cont(NS, nv[:, 2], np.arctan2(nv[:, 1], nv[:, 0]))
    cx = np.clip(xq2 - 0.5, 0, NS - 1); cy = np.clip(yq2 - 0.5, 0, NS - 1); i0x = np.floor(cx).astype(int); i0y = np.floor(cy).astype(int)
    fx = cx - i0x; fy = cy - i0y; i1x = np.minimum(i0x + 1, NS - 1); i1y = np.minimum(i0y + 1, NS - 1); bx = (fq2 % 4) * NS; by = (fq2 // 4) * NS
    v2 = lambda ix, iy: Aq[by + iy, bx + ix]
    ref_sky = (v2(i0x, i0y) * (1 - fx) + v2(i1x, i0y) * fx) * (1 - fy) + (v2(i0x, i1y) * (1 - fx) + v2(i1x, i1y) * fx) * fy
    sky_rms = float(np.sqrt(np.mean((Ts.reshape(-1) - ref_sky) ** 2)))
    def off(c): return float(np.hypot(((c[0] + 180) % 360) - 180, c[1])) if c else None
    res = {'pixels_fitted': int(inside.sum()), 'fit_monopole_uK': float(coef[0]), 'fit_amplitude_uK': amp, 'fit_l_b_deg': [round(l_fit, 4), round(b_fit, 4)],
           'angle_to_planck_deg': ang, 'amplitude_rel_dev': amp / 3362.08 - 1, 'centre_whole_sky_l_b': c_moll, 'centre_sky_view_after_gc_l_b': c_sky,
           'centre_offsets_deg': [off(c_moll), off(c_sky)], 'page_errors': errs,
           'page_minus_shipped_rms_uK_INFO': page_vs_shipped, 'page_minus_shipped_diag_INFO': diag,
           'sky_view_page_minus_shipped_rms_uK_INFO': sky_rms,
           'note_INFO': 'In the pinhole sky view (latitude ~55 deg) the page matches the shipped map to ~0.02 uK rms: decoding, HEALPix lookup and interpolation on the GPU are exact. The whole-sky view differs by ~6 uK rms at high latitudes because the software GPU (SwiftShader) computes the Mollweide projection\'s inverse trigonometry less precisely, displacing sample points by a fraction of a map pixel; float32 arithmetic alone does not reproduce it (checked 13 Dec).', 'residual_rms_after_dipole_uK_INFO': float(np.sqrt(np.mean((t - G @ coef) ** 2)))}
    res['pass'] = bool(ang <= 1.0 and abs(res['amplitude_rel_dev']) <= 0.01 and max(res['centre_offsets_deg']) <= 0.1 and not errs)
    return res


def main():
    for p in (SRC / f'smica_I_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.png'):
        if not p.exists(): raise Blocked(f'missing {p}')
    g = selftests(); a = m1(); b = m2()
    meta = json.load(open(DATA / 'cmb_meta.json'))
    summary = (f"M1 {'PASS' if a['pass'] else 'FAIL'}: shipped map against the source, RMS difference {a['rms_diff_uK']:.3f} uK = "
               f"{100 * a['ratio']:.3f}% of the map's {a['rms_source_uK']:.1f} uK (limit 1%); texel lookup {a['texel_is_the_pixels_own']}; "
               f"M2 {'PASS' if b['pass'] else 'FAIL'}: dipole fitted to the rendered raw sky {b['fit_amplitude_uK']:.1f} uK toward ({b['fit_l_b_deg'][0]:.2f}, {b['fit_l_b_deg'][1]:.2f}), {b['angle_to_planck_deg']:.3f} deg from Planck's, amplitude {100 * b['amplitude_rel_dev']:+.3f}%, view centres {b['centre_offsets_deg']} deg; "
               f"M3 BLOCKED (no spherical-harmonic transform here); self-tests: round trips "
               f"{g['G2_round_trip_mismatches']}, equal-area chi2/dof {g['G3_equal_area_chi2_per_dof']}, mask median |b| "
               f"{g['G4_mask_along_plane']['median_abs_b_of_masked_deg']:.1f} deg")
    verdict = 'BLOCKED' if (a['pass'] and b['pass']) else 'FAIL'
    record('P2-CMB-MAP', ['FEAT-01'], verdict, summary, {'M1_fidelity': a, 'M2_orientation': b,
           'M3_spectrum': 'BLOCKED: no spherical-harmonic transform available (healpy is not installed; installs are off)', 'selftests_INFO': g},
           inputs=[SRC / f'smica_I_nside{NS}_nest.npy', SRC / f'smica_TMASK_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.png', DATA / f'smica_tmask_n{NS}.png'],
           tolerance={k: json.load(open(REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'))['tests'][k] for k in ('M1_fidelity', 'M2_orientation', 'M3_spectrum')},
           limitations=['the downgrade to Nside 512 (downgrade_smica.py on the Mac) is the reference for M1; the 2048 map itself is checked only through it',
                        'the HEALPix geometry is this project\'s own numpy code, tested against the scheme\'s definitions (G1-G3), not against healpy'],
           notes=[f"assets: {meta['sha256']}"])


if __name__ == '__main__':
    run('P2-CMB-MAP', ['FEAT-01'], main)
