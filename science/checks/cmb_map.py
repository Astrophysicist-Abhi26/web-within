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
import sht

DATA = REPO / 'source' / 'cmb' / 'web' / 'data'
SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', REPO.parent / 'data' / 'CMB' / 'derived'))
NS = 512
# M3 (amendment 2): HEALPix's pixel-window tables (healpy-data repository) and healpy's sample LambdaCDM spectrum
PIXWIN = pathlib.Path(os.environ.get('CW_PIXWIN', '/home/claude/healpy/healpy-data/pixel_window_functions'))
TOTCLS = pathlib.Path(os.environ.get('CW_TOTCLS', '/home/claude/healpy/healpy/lib/healpy/data/totcls.dat'))
LMAX3 = 341                                                     # 2 Nside_page / 3
BINS = [(2 + 10 * k, 11 + 10 * k) for k in range(34)]           # [2, 11] ... [332, 341]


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


def shipped_map():
    """the Nside 512 map as the page decodes it, in NESTED order (M1 found every texel to be its pixel's own)"""
    from PIL import Image
    rgb = np.asarray(Image.open(DATA / f'smica_I_n{NS}.png').convert('RGB')).astype(np.float64)
    A = (rgb[..., 0] * 256 + rgb[..., 1]) * 0.1 - 2000.0
    ix, iy, f = pix2xyf(NS, np.arange(12 * NS * NS))
    return A[(f // 4) * NS + iy, (f % 4) * NS + ix]


def remove_mono_dipole(nside, m, region, chunk=1 << 22):
    """subtract the monopole and dipole fitted by unweighted least squares over the region's pixels"""
    npix = 12 * nside * nside; A = np.zeros((4, 4)); b = np.zeros(4)
    def X(p):
        z, ph = pix2zphi(nside, p); s = np.sqrt(np.maximum(0, 1 - z * z))
        return np.column_stack([np.ones(p.size), s * np.cos(ph), s * np.sin(ph), z])
    for a in range(0, npix, chunk):
        p = np.arange(a, min(a + chunk, npix)); p = p[region[p]]
        if p.size: Xp = X(p); A += Xp.T @ Xp; b += Xp.T @ m[p]
    c = np.linalg.solve(A, b); out = np.empty(npix)
    for a in range(0, npix, chunk):
        p = np.arange(a, min(a + chunk, npix)); out[p] = m[p] - X(p) @ c
    return out, c


def binned_ratio(cl_ship, cl_src, w512, w2048):
    l = np.arange(LMAX3 + 1); num = (2 * l + 1) * cl_ship / w512[:LMAX3 + 1] ** 2; den = (2 * l + 1) * cl_src / w2048[:LMAX3 + 1] ** 2
    return np.array([num[a:b + 1].sum() / den[a:b + 1].sum() for a, b in BINS])


def m3_statistic(R512, R2048, ship, src, region512, w512, w2048, remove=True):
    """amendment 2: same region, monopole + dipole removed, quadrature pseudo-spectra, each map's pixel window out once"""
    region2048 = np.repeat(region512, 16)
    s1, c1 = remove_mono_dipole(512, ship, region512) if remove else (ship, None)
    s2, c2 = remove_mono_dipole(2048, src, region2048) if remove else (src, None)
    cl1 = sht.cl_from_alm(sht.map2alm(R512, np.where(region512, s1, 0.0), LMAX3))
    cl2 = sht.cl_from_alm(sht.map2alm(R2048, np.where(region2048, s2, 0.0), LMAX3))
    return binned_ratio(cl1, cl2, w512, w2048), cl1, cl2, (c1, c2)


def pixwin_definition_INFO(nside, w_table, n_pix=2000, n_pts=48, seed=7):
    """the pixel window from its definition: w_l^2 = mean over pixels of the mean of P_l(cos gamma) over pairs of points
    uniform in the pixel (the HEALPix projection is equal-area, so uniform in face coordinates is uniform on the sphere)"""
    rng = np.random.default_rng(seed); p = rng.integers(0, 12 * nside * nside, n_pix); ix, iy, f = pix2xyf(nside, p)
    x = ix[:, None] + rng.random((n_pix, n_pts)); y = iy[:, None] + rng.random((n_pix, n_pts))
    z, ph = sht.xyf2zphi_cont(nside, x, y, np.repeat(f[:, None], n_pts, 1)); s = np.sqrt(np.maximum(0, 1 - z * z))
    v = np.stack([s * np.cos(ph), s * np.sin(ph), z], -1)
    iu = np.triu_indices(n_pts, 1); c = np.einsum('pik,pjk->pij', v, v)[:, iu[0], iu[1]].ravel()
    W = np.empty(LMAX3 + 1); P0, P1 = np.ones_like(c), c.copy(); W[0] = 1; W[1] = P1.mean()
    for l in range(2, LMAX3 + 1):
        P0, P1 = P1, ((2 * l - 1) * c * P1 - (l - 1) * P0) / l; W[l] = P1.mean()
    w = np.sqrt(W); d = w / w_table[:LMAX3 + 1] - 1
    return {'nside': nside, 'pixels': n_pix, 'points_per_pixel': n_pts, 'max_abs_rel_diff_l_le_341': float(np.abs(d).max()),
            'at_l_341': {'definition': float(w[LMAX3]), 'table': float(w_table[LMAX3])}}


def transform_tests():
    """amendment 2's T1-T4 (gating M3), and T0 (INFO): synthesis and analysis against direct sums of scipy's Y_lm"""
    from scipy.special import sph_harm_y
    out = {}
    # T0 (INFO): the ring transforms against direct sums over the NESTED pixel centres (exercises the ring order and phases)
    N, L = 32, 90; R = sht.Rings(N); alm = sht.synalm(np.r_[0, np.ones(L)], L, np.random.default_rng(5))
    z, ph = pix2zphi(N, np.arange(12 * N * N)); th = np.arccos(z); direct = np.zeros(z.size); ad = np.zeros_like(alm)
    Y = {(l, m): sph_harm_y(l, m, th, ph) for l in range(L + 1) for m in range(l + 1)}
    for (l, m), y in Y.items(): direct += (alm[l, m] * y).real * (1 if m == 0 else 2)
    for (l, m), y in Y.items(): ad[l, m] = (direct * np.conj(y)).sum() * 4 * np.pi / z.size
    out['T0_direct_sums_INFO'] = {'nside': N, 'lmax': L, 'alm2map_max_abs_diff': float(np.abs(sht.alm2map(R, alm, L) - direct).max()),
                                  'map2alm_max_abs_diff': float(np.abs(sht.map2alm(R, direct, L) - ad).max()), 'map_rms': float(direct.std())}
    # T1: normalised associated Legendre functions against scipy, l <= 400, 50 random colatitudes
    th = np.random.default_rng(20261213).uniform(0, np.pi, 50); mx = 0.0
    for m, Lam in sht.legendre_rows(400, np.cos(th)):
        l = np.arange(m, 401); mx = max(mx, float(np.abs(Lam - np.real(sph_harm_y(l[:, None], m, th[None, :], 0.0))).max()))
    out['T1_legendre'] = {'max_abs_diff': mx, 'limit': 1e-10, 'pass': mx <= 1e-10}
    # T2: a pure dipole toward Planck's direction at the Nside 512 centres
    R512 = sht.Rings(512); z, ph = pix2zphi(512, np.arange(12 * 512 * 512)); s_ = np.sqrt(1 - z * z)
    lb = np.radians([264.021, 48.253]); d = np.array([np.cos(lb[1]) * np.cos(lb[0]), np.cos(lb[1]) * np.sin(lb[0]), np.sin(lb[1])])
    a = sht.map2alm(R512, 3362.08 * (s_ * np.cos(ph) * d[0] + s_ * np.sin(ph) * d[1] + z * d[2]), 2)
    dz = a[1, 0].real / np.sqrt(4 * np.pi / 3); dx = -a[1, 1].real / np.sqrt(2 * np.pi / 3); dy = a[1, 1].imag / np.sqrt(2 * np.pi / 3)
    v = np.array([dx, dy, dz]); amp = float(np.linalg.norm(v)); ang = float(np.degrees(np.arccos(np.clip(v @ d / amp, -1, 1))))
    out['T2_dipole'] = {'angle_deg': ang, 'amplitude_rel_dev': amp / 3362.08 - 1, 'limits': [0.01, 1e-4],
                        'pass': ang <= 0.01 and abs(amp / 3362.08 - 1) <= 1e-4}
    del z, ph, s_
    # T3: a band-limited Gaussian map (C_l = 1/(l(l+1)), 2 <= l <= 682) at Nside 512 and 2048; full-sky C_l for l <= 341
    L3 = 682; l = np.arange(L3 + 1); cl = np.where(l >= 2, 1.0 / np.maximum(l * (l + 1), 1), 0.0)
    alm = sht.synalm(cl, L3, np.random.default_rng(20261213)); own = sht.cl_from_alm(alm[:LMAX3 + 1, :LMAX3 + 1])
    R2048 = sht.Rings(2048); t3 = {}
    for nside, R in ((512, R512), (2048, R2048)):
        rec = sht.cl_from_alm(sht.map2alm(R, sht.alm2map(R, alm, L3), LMAX3))
        rb = np.array([rec[a:b + 1] @ (2 * np.arange(a, b + 1) + 1) / (own[a:b + 1] @ (2 * np.arange(a, b + 1) + 1)) for a, b in BINS])
        t3[nside] = float(np.abs(rb - 1).max())
    out['T3_band_limited'] = {'max_abs_bin_dev': t3, 'limit': 0.002, 'pass': max(t3.values()) <= 0.002}
    # T4: the whole statistic on a synthetic LambdaCDM sky with the real region
    tot = np.loadtxt(TOTCLS); L4 = 2000; l = tot[:L4 + 1, 0].astype(int); assert (l == np.arange(L4 + 1)).all()
    cl = np.where(l >= 2, 2 * np.pi * tot[:L4 + 1, 1] / np.maximum(l * (l + 1), 1), 0.0)
    syn = sht.alm2map(R2048, sht.synalm(cl, L4, np.random.default_rng(20261214)), L4)
    q = np.clip(np.round((syn.reshape(-1, 16).mean(1) + 2000.0) / 0.1), 0, 65535); ship_syn = q * 0.1 - 2000.0
    region512 = np.load(SRC / 'smica_TMASK_nside2048_nest.npy').reshape(-1, 16).all(1)
    w512 = sht.read_pixwin(PIXWIN / 'pixel_window_n0512.fits'); w2048 = sht.read_pixwin(PIXWIN / 'pixel_window_n2048.fits')
    rb, *_ = m3_statistic(R512, R2048, ship_syn, syn, region512, w512, w2048)
    out['T4_synthetic_sky'] = {'R_b_max_abs_dev': float(np.abs(rb - 1).max()), 'worst_bin': list(BINS[int(np.abs(rb - 1).argmax())]),
                               'R_b': [round(float(x), 5) for x in rb], 'limit': 0.005, 'pass': float(np.abs(rb - 1).max()) <= 0.005}
    del syn
    return out, (R512, R2048, region512, w512, w2048)


def m3():
    t, (R512, R2048, region512, w512, w2048) = transform_tests()
    gate = all(t[k]['pass'] for k in ('T1_legendre', 'T2_dipole', 'T3_band_limited', 'T4_synthetic_sky'))
    res = {'transform_tests': t, 'region': {'pixels_512': int(region512.sum()), 'fraction': float(region512.mean())},
           'pixel_window_definition_INFO': [pixwin_definition_INFO(512, w512), pixwin_definition_INFO(2048, w2048)]}
    if not gate:
        res['verdict'] = 'BLOCKED'; res['why'] = 'a transform test failed: the SMICA maps were not transformed (amendment 2)'
        return res
    ship = shipped_map(); src = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    rb, cl1, cl2, (c1, c2) = m3_statistic(R512, R2048, ship, src, region512, w512, w2048)
    dev = np.abs(rb - 1)
    res.update({'R_b': [round(float(x), 5) for x in rb], 'bins': BINS, 'max_abs_dev': float(dev.max()), 'worst_bin': list(BINS[int(dev.argmax())]),
                'mono_dipole_removed_uK': {'shipped': [round(float(x), 3) for x in c1], 'source': [round(float(x), 3) for x in c2]},
                'binned_Dl_source_uK2': [round(float(np.mean([l * (l + 1) * cl2[l] / w2048[l] ** 2 / (2 * np.pi) for l in range(a, b + 1)])), 2) for a, b in BINS]})
    # INFO: without the monopole and dipole removal; on the full sky
    rb_nr, *_ = m3_statistic(R512, R2048, ship, src, region512, w512, w2048, remove=False)
    rb_fs, *_ = m3_statistic(R512, R2048, ship, src, np.ones_like(region512), w512, w2048)
    res['INFO_no_mono_dipole_removal_max_abs_dev'] = float(np.abs(rb_nr - 1).max())
    res['INFO_full_sky_max_abs_dev'] = float(np.abs(rb_fs - 1).max())
    res['verdict'] = 'PASS' if dev.max() <= 0.02 else 'FAIL'
    return res


def main():
    for p in (SRC / f'smica_I_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.png'):
        if not p.exists(): raise Blocked(f'missing {p}')
    for p in (SRC / 'smica_I_nside2048_nest.npy', SRC / 'smica_TMASK_nside2048_nest.npy', PIXWIN / 'pixel_window_n0512.fits', TOTCLS):
        if not p.exists(): raise Blocked(f'missing {p}')
    g = selftests(); a = m1(); b = m2(); c = m3()
    meta = json.load(open(DATA / 'cmb_meta.json'))
    t = c['transform_tests']
    m3s = (f"M3 {c['verdict']}: " + (f"34 bins of the pseudo-spectrum ratio (shipped / w512^2 over source / w2048^2, l = 2-341, Planck's region at both resolutions), largest deviation {100 * c['max_abs_dev']:.2f}% in [{c['worst_bin'][0]}, {c['worst_bin'][1]}] (limit 2%)" if 'R_b' in c else c.get('why', ''))
           + f"; transform tests T1 {t['T1_legendre']['max_abs_diff']:.1e}, T2 {t['T2_dipole']['angle_deg']:.1e} deg, T3 {max(t['T3_band_limited']['max_abs_bin_dev'].values()):.1e}, T4 synthetic sky {100 * t['T4_synthetic_sky']['R_b_max_abs_dev']:.2f}%")
    summary = (f"M1 {'PASS' if a['pass'] else 'FAIL'}: shipped map against the source, RMS difference {a['rms_diff_uK']:.3f} uK = "
               f"{100 * a['ratio']:.3f}% of the map's {a['rms_source_uK']:.1f} uK (limit 1%); texel lookup {a['texel_is_the_pixels_own']}; "
               f"M2 {'PASS' if b['pass'] else 'FAIL'}: dipole fitted to the rendered raw sky {b['fit_amplitude_uK']:.1f} uK toward ({b['fit_l_b_deg'][0]:.2f}, {b['fit_l_b_deg'][1]:.2f}), {b['angle_to_planck_deg']:.3f} deg from Planck's, amplitude {100 * b['amplitude_rel_dev']:+.3f}%, view centres {b['centre_offsets_deg']} deg; "
               f"{m3s}; self-tests: round trips "
               f"{g['G2_round_trip_mismatches']}, equal-area chi2/dof {g['G3_equal_area_chi2_per_dof']}, mask median |b| "
               f"{g['G4_mask_along_plane']['median_abs_b_of_masked_deg']:.1f} deg")
    if not (a['pass'] and b['pass']) or c['verdict'] == 'FAIL': verdict = 'FAIL'
    elif c['verdict'] == 'BLOCKED': verdict = 'BLOCKED'
    else: verdict = 'PASS'
    pre = json.load(open(REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'))
    record('P2-CMB-MAP', ['FEAT-01'], verdict, summary, {'M1_fidelity': a, 'M2_orientation': b, 'M3_spectrum': c, 'selftests_INFO': g},
           inputs=[SRC / f'smica_I_nside{NS}_nest.npy', SRC / f'smica_TMASK_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.png', DATA / f'smica_tmask_n{NS}.png',
                   SRC / 'smica_I_nside2048_nest.npy', SRC / 'smica_TMASK_nside2048_nest.npy', PIXWIN / 'pixel_window_n0512.fits', PIXWIN / 'pixel_window_n2048.fits', TOTCLS],
           tolerance={**{k: pre['tests'][k] for k in ('M1_fidelity', 'M2_orientation', 'M3_spectrum')}, 'M2_amendment_1': pre['amendments'][0]['what'],
                      'M3_amendment_2': {k: pre['amendments'][1][k] for k in ('maps', 'region', 'preprocessing', 'estimator', 'pixel_windows', 'statistic', 'transform_tests_first')}},
           limitations=['the downgrade to Nside 512 (downgrade_smica.py on the Mac) is the reference for M1; M3 checks the shipped map against the Nside 2048 map read straight from the FITS (extract_smica_2048.py)',
                        'the HEALPix geometry and the spherical-harmonic transform are this project\'s own numpy code (healpy is not available), tested against the scheme\'s definitions (G1-G3), scipy\'s Y_lm (T0, T1), a dipole (T2) and synthetic skies (T3, T4); not against healpy',
                        'M3 compares pseudo-spectra on the same region (no mode-coupling correction): it tests that the two maps agree, not the sky\'s true spectrum',
                        'pixel windows from HEALPix\'s tables (healpy-data); the 2048 source map\'s own window is taken as w_2048'],
           notes=[f"assets: {meta['sha256']}"])


if __name__ == '__main__':
    run('P2-CMB-MAP', ['FEAT-01'], main)
