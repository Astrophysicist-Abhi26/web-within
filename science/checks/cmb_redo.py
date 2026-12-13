"""P2-CMB-REDO (task FEAT-01, D16): the CMB page's redo, tested as FEAT-01 amendments 3-5 fixed before the code.
Part 1 (first run, FAIL): R1 and R3 offline. Part 2 (PART=2): R1 on the rebuilt tiles (each version whole, amendment 4),
R2 (the page's read-back at pixel centres, headless Chromium), R3b, R4 (Planck's colour table) and M2 again on both
versions. The polarization and panel tests (R5-R9) follow in later parts.

Inputs: CW_CMB_DERIVED (the Nside 2048 SMICA arrays, extracted on the Mac) and CW_CMB_TILES (build_tiles.py's output).
Since 13 Dec 2026 (after part 2's fourth run) each PNG holds 2 x 2 tiles: an artifact version holds at most 512 files and
the single tiles were 1,248. R1 and R2 are re-run on the packed files; the tests and limits are unchanged."""
import functools, glob, json, os, pathlib, sys
import numpy as np
from PIL import Image
from common import REPO, record, run

sys.path.insert(0, str(REPO / 'source' / 'cmb'))
from healpix_nest import xyf2pix, pix2zphi
import sht

SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', REPO.parent / 'data' / 'CMB' / 'derived'))
TILES = pathlib.Path(os.environ.get('CW_CMB_TILES', '/home/claude/cmb_tiles')) / 't'
PRE = REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'


@functools.lru_cache(maxsize=64)
def _sheet(path):
    return np.array(Image.open(path)) if os.path.exists(path) else None


def tile_file(v, N, f, tx, ty, idx):
    """a tile's 258 x 258 values as the page gets them: cut out of the PNG that holds it (2 x 2 tiles per PNG since the
    files were packed for the artifact's 512-file limit; one tile per PNG before, when the index has no 'sheet')"""
    sh = idx.get('sheet', 1)
    a = _sheet(str(TILES / v / str(N) / f'{f}_{tx // sh}_{ty // sh}.png'))
    if a is None: return None
    ay, ax = ty % sh, tx % sh
    return a[ay * 258:(ay + 1) * 258, ax * 258:(ax + 1) * 258]


def r1_r3(m, i, keep, tm, idx):
    res = {}
    res['R3_source'] = {'max_abs_diff_uK_where_TMASKINP_1': float(np.abs(m - i)[keep == 1].max()),
                        'rms_diff_uK_where_TMASK_1': float((m - i)[tm == 1].std()),
                        'fraction_differing_by_more_than_1uK_where_TMASKINP_1': float(np.mean(np.abs(m - i)[keep == 1] > 1))}
    r1 = {}; wrong_inp = 0
    for N in idx['levels']:
        k = (2048 // N) ** 2; nt = N // idx['tile']
        ref = {'m': m.reshape(-1, k).mean(1), 'i': i.reshape(-1, k).mean(1)}; tmN = tm.reshape(-1, k).min(1); keepN = keep.reshape(-1, k).min(1)
        listed = {tuple(x) for x in idx['inpainted_tiles'][str(N)]}; mx = {'m': 0.0, 'i': 0.0}; clipped_in_tmask = 0; n = {'m': 0, 'i': 0}
        for f in range(12):
            for ty in range(nt):
                for tx in range(nt):
                    ix = np.clip(np.arange(256 * tx - 1, 256 * tx + 257), 0, N - 1); iy = np.clip(np.arange(256 * ty - 1, 256 * ty + 257), 0, N - 1)
                    IX, IY = np.meshgrid(ix, iy); pix = xyf2pix(N, IX, IY, np.full(IX.shape, f))
                    wrong_inp += int((not keepN[pix].all()) != ((f, tx, ty) in listed))
                    for v in ('m', 'i'):
                        t = tile_file(v, N, f, tx, ty, idx)
                        if t is None: continue
                        a = t.astype(np.float64) * 0.1 - 3276.8
                        r = ref[v][pix]; clip = (r < -3276.8) | (r > 65535 * 0.1 - 3276.8)
                        clipped_in_tmask += int((clip & (tmN[pix] == 1)).sum())
                        mx[v] = max(mx[v], float(np.abs(a - r)[~clip].max())); n[v] += 1
        r1[N] = {'tiles_checked': n, 'max_abs_diff_uK': mx, 'clipped_pixels_where_TMASK_1': clipped_in_tmask}
    res['R1_tiles'] = r1
    res['R1_pass'] = all(v['clipped_pixels_where_TMASK_1'] == 0 and max(v['max_abs_diff_uK'].values()) <= 0.05 + 1e-9 for v in r1.values())
    res['R3_inpainted_tiles_listed_wrongly'] = wrong_inp
    res['R3_pass'] = res['R3_source']['max_abs_diff_uK_where_TMASKINP_1'] <= 0.05 and wrong_inp == 0
    return res


def r1_v2(m, i, tm, idx):
    """amendment 4: every tile of each version, as listed in the index, against its own map averaged to its level"""
    out = {}; ok = True
    for v, src in (('m', m), ('i', i)):
        for N in idx['versions'][v]:
            k = (2048 // N) ** 2; nt = N // idx['tile']; ref = src.reshape(-1, k).mean(1); tmN = tm.reshape(-1, k).min(1)
            mx = 0.0; n = 0; clipped_in_tmask = 0; missing = 0
            for f in range(12):
                for ty in range(nt):
                    for tx in range(nt):
                        t = tile_file(v, N, f, tx, ty, idx)
                        if t is None: missing += 1; continue
                        ix = np.clip(np.arange(256 * tx - 1, 256 * tx + 257), 0, N - 1); iy = np.clip(np.arange(256 * ty - 1, 256 * ty + 257), 0, N - 1)
                        IX, IY = np.meshgrid(ix, iy); pix = xyf2pix(N, IX, IY, np.full(IX.shape, f))
                        a = t.astype(np.float64) * 0.1 - 3276.8; r = ref[pix]
                        clip = (r < -3276.8) | (r > 65535 * 0.1 - 3276.8); clipped_in_tmask += int((clip & (tmN[pix] == 1)).sum())
                        mx = max(mx, float(np.abs(a - r)[~clip].max())); n += 1
            out[f'{v}/{N}'] = {'tiles': n, 'missing': missing, 'max_abs_diff_uK': mx, 'clipped_pixels_where_TMASK_1': clipped_in_tmask}
            ok &= missing == 0 and clipped_in_tmask == 0 and mx <= 0.05 + 1e-9
    return out, ok


def page_tests(m, i):
    """R2, R4, M2 on the built page (source/cmb/web/build.py with the tiles), headless Chromium + SwiftShader"""
    import asyncio, base64, functools, http.server, shutil, socket, subprocess, tempfile, threading
    from playwright.async_api import async_playwright
    out = pathlib.Path(tempfile.mkdtemp(prefix='cmb_redo_'))
    subprocess.run([sys.executable, str(REPO / 'source' / 'cmb' / 'web' / 'build.py'), str(out), '--tiles', str(TILES.parent)], check=True, capture_output=True)
    page_text = (out / 'index.html').read_text()
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out)); h.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    rng = np.random.default_rng(20261213)
    lut_file = [[int(v) for v in l.split()] for l in (REPO / 'source' / 'cmb' / 'web' / 'data' / 'Planck_Parchment_RGB.txt').read_text().split('\n') if l.strip()]
    async def go():
        res = {}
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
            pg = await b.new_page(viewport={'width': 1440, 'height': 720}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            await pg.goto(f'http://127.0.0.1:{port}/index.html?test', wait_until='load')
            await pg.wait_for_function('() => window.__cmb && window.__cmb.ready()', timeout=300000)
            # R2: pixel centres, each version at its finest level
            for v, N, src in (('m', 2048, m), ('i', 1024, i)):
                await pg.evaluate(f"() => window.__cmb.set({{version: '{v}', level: {N}, hold: true}})")
                for _ in range(60):                          # let any tile already in flight land before the test's own loads
                    if (await pg.evaluate('() => window.__cmb.state()'))['inflight'] == 0: break
                    await pg.wait_for_timeout(250)
                pix = rng.choice(12 * N * N, 2000, replace=False); z, ph = pix2zphi(N, pix); st = np.sqrt(1 - z * z)
                dirs = np.stack([st * np.cos(ph), st * np.sin(ph), z], 1); ref = src.reshape(-1, (2048 // N) ** 2).mean(1)[pix]
                got = np.zeros(len(pix)); lv = np.zeros(len(pix))
                for a in range(0, len(pix), 50):
                    dd = dirs[a:a + 50].tolist()
                    await pg.evaluate('(d) => window.__cmb.ensure(d, %d)' % N, dd)
                    r = await pg.evaluate('(d) => window.__cmb.readDirs(d)', dd)
                    got[a:a + 50] = r['T']; lv[a:a + 50] = r['level']
                dev = np.abs(got - ref); res[f'R2_{v}'] = {'level': N, 'pixels': int(len(pix)), 'read_at_this_level': int((lv == N).sum()), 'max_abs_diff_uK': float(dev.max()),
                                                       'rms_diff_uK': float(np.sqrt(np.mean(dev ** 2))), 'over_0.1uK': int((dev > 0.1).sum())}
            # R4: Planck's colour table and its ends
            lut = await pg.evaluate('() => window.__cmb.lut()')
            Ts = [-300.0, 300.0, -1000.0, 1000.0] + [float(x) for x in rng.uniform(-300, 300, 60)]
            cols = await pg.evaluate('(t) => window.__cmb.colors(t)', Ts)
            L = np.array(lut_file, float); exp = []
            for t in Ts:
                u = (min(max(t / 300, -1), 1) * 0.5 + 0.5) * 255; j = min(int(np.floor(u)), 254); f = u - j; exp.append(L[j] * (1 - f) + L[j + 1] * f)
            exp = np.array(exp); got_c = np.array(cols, float)
            res['R4'] = {'table_equal': lut == lut_file, 'ends': {'-300': cols[0], '+300': cols[1], 'first': lut_file[0], 'last': lut_file[-1]},
                         'ends_exact': cols[0] == lut_file[0] and cols[1] == lut_file[-1] and cols[2] == lut_file[0] and cols[3] == lut_file[-1],
                         'interior_max_abs_diff_INFO': float(np.abs(got_c[4:] - exp[4:]).max())}
            # M2 again, on both versions: the dipole fitted to the rendered whole sky with "our motion" on
            for v in ('m', 'i'):
                await pg.evaluate(f"() => window.__cmb.set({{version: '{v}', level: 0, hold: false, view: 'moll', raw: true, mz: 1, mc: [0, 0]}})")
                for _ in range(60):
                    stt = await pg.evaluate('() => window.__cmb.state()')
                    if stt['queue'] == 0 and stt['inflight'] == 0: break
                    await pg.wait_for_timeout(500)
                await pg.wait_for_timeout(1000)
                r = await pg.evaluate('() => window.__cmb.readT()'); W, H = r['W'], r['H']
                c_moll = await pg.evaluate(f'() => window.__cmb.dirAt({W / 2 - 0.5}, {H / 2 - 0.5})')
                await pg.evaluate('() => window.__cmb.set({gc: true})'); await pg.wait_for_timeout(500)
                c_sky = await pg.evaluate(f'() => window.__cmb.dirAt({W / 2 - 0.5}, {H / 2 - 0.5})')
                res[f'M2_raw_{v}'] = (r, c_moll, c_sky)
                await pg.evaluate("() => window.__cmb.set({view: 'moll', raw: false})")
            res['page_errors'] = errs
            await b.close()
        return res
    res = asyncio.run(go()); srv.shutdown(); shutil.rmtree(out, ignore_errors=True)
    out_r = {}
    for v in ('m', 'i'):
        r2 = res[f'R2_{v}']; r2['pass'] = r2['read_at_this_level'] == r2['pixels'] and r2['max_abs_diff_uK'] <= 0.1; out_r[f'R2_{v}'] = r2
        r, c_moll, c_sky = res[f'M2_raw_{v}']; W, H = r['W'], r['H']
        T = np.frombuffer(base64.b64decode(r['T']), '<f4').reshape(H, W); A = np.frombuffer(base64.b64decode(r['A']), np.uint8).reshape(H, W)
        yy, xx = np.mgrid[0:H, 0:W]; x = (xx + 0.5) / W * 2 - 1; y = (yy + 0.5) / H * 2 - 1; a = W / H
        X = x * 2 * np.sqrt(2) * (a / 2 if a >= 2 else 1); Y = y * np.sqrt(2) * (1 if a >= 2 else 2 / a)
        inside = (X ** 2 / 8 + Y ** 2 / 2 <= 1) & (A > 0)
        th = np.arcsin(np.clip(Y / np.sqrt(2), -1, 1)); lat = np.arcsin(np.clip((2 * th + np.sin(2 * th)) / np.pi, -1, 1)); lon = -np.pi * X / (2 * np.sqrt(2) * np.cos(th))
        nv = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)[inside]; t = T[inside].astype(np.float64)
        G = np.column_stack([np.ones(len(t)), nv]); coef, *_ = np.linalg.lstsq(G, t, rcond=None); amp = float(np.linalg.norm(coef[1:])); dvec = coef[1:] / amp
        ref = np.array([np.cos(np.radians(48.253)) * np.cos(np.radians(264.021)), np.cos(np.radians(48.253)) * np.sin(np.radians(264.021)), np.sin(np.radians(48.253))])
        ang = float(np.degrees(np.arccos(np.clip(dvec @ ref, -1, 1))))
        off = lambda c: float(np.hypot(((c[0] + 180) % 360) - 180, c[1])) if c else None
        mm = {'pixels_fitted': int(inside.sum()), 'fit_amplitude_uK': amp, 'fit_l_b_deg': [round(float(np.degrees(np.arctan2(dvec[1], dvec[0])) % 360), 4), round(float(np.degrees(np.arcsin(dvec[2]))), 4)],
              'angle_to_planck_deg': ang, 'amplitude_rel_dev': amp / 3362.08 - 1, 'centre_offsets_deg': [off(c_moll), off(c_sky)]}
        mm['pass'] = bool(ang <= 1.0 and abs(mm['amplitude_rel_dev']) <= 0.01 and max(mm['centre_offsets_deg']) <= 0.1 and not res['page_errors'])
        out_r[f'M2_again_{v}'] = mm
    r4 = res['R4']; r4['pass'] = bool(r4['table_equal'] and r4['ends_exact']); out_r['R4'] = r4
    out_r['page_errors'] = res['page_errors']
    note_i = 'filled' in page_text and 'smoother' in page_text
    out_r['R3b'] = {'inpainted_note_says_filled_and_smoother': note_i}
    return out_r


def inp_transfer_INFO(m, i, tm):
    """the inpainted map against the measured one, harmonic space, at Nside 1024, on TMASK: power ratio, cross ratio, r"""
    N = 1024; k = 4; mN = m.reshape(-1, k).mean(1); iN = i.reshape(-1, k).mean(1); t = tm.reshape(-1, k).min(1).astype(bool)
    R = sht.Rings(N); L = 2000
    am = sht.map2alm(R, np.where(t, mN - mN[t].mean(), 0), L); ai = sht.map2alm(R, np.where(t, iN - iN[t].mean(), 0), L)
    def cl(a, b):
        p = (a * np.conj(b)).real; p[:, 1:] *= 2
        return np.array([p[l, :l + 1].sum() / (2 * l + 1) for l in range(L + 1)])
    cmm, cii, cmi = cl(am, am), cl(ai, ai), cl(am, ai); out = []
    for lo, hi in ((2, 30), (30, 100), (100, 300), (300, 600), (600, 900), (900, 1200), (1200, 1500), (1500, 1800), (1800, 2000)):
        s = slice(lo, hi)
        out.append({'l': [lo, hi], 'power_ratio_inp_over_measured': float(cii[s].sum() / cmm[s].sum()),
                    'cross_over_measured': float(cmi[s].sum() / cmm[s].sum()), 'r': float(cmi[s].sum() / np.sqrt(cii[s].sum() * cmm[s].sum()))})
    return out


def main_part1():
    m = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    i = np.load(SRC / 'smica_I_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6
    keep = np.load(SRC / 'smica_TMASKINP_nside2048_nest.npy'); tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy')
    idx = json.loads((TILES / 'index.json').read_text())
    res = r1_r3(m, i, keep, tm, idx)
    res['inpainted_vs_measured_INFO'] = inp_transfer_INFO(m, i, tm)
    for t in ('R2_page_lookup', 'R4_colours', 'R5_spin2', 'R6_smoothing', 'R7_drawing', 'R8_bands', 'R9_panel_data', 'M2_again'):
        res[t] = 'not run in this part'
    ok = res['R1_pass'] and res['R3_pass']
    s = res['R3_source']
    summary = (f"part 1 of the redo's tests. R1 {'PASS' if res['R1_pass'] else 'FAIL'}: every tile of both versions within "
               f"{max(max(v['max_abs_diff_uK'].values()) for v in res['R1_tiles'].values()):.3f} uK of the source, no clipping inside TMASK. "
               f"R3 {'PASS' if res['R3_pass'] else 'FAIL'}: Planck's inpainted map is not the measured map with holes filled: outside its "
               f"inpainting mask the two differ by up to {s['max_abs_diff_uK_where_TMASKINP_1']:.0f} uK ({s['rms_diff_uK_where_TMASK_1']:.1f} uK rms inside TMASK); "
               f"the same below l = 300, smoother above (cross-correlation {res['inpainted_vs_measured_INFO'][6]['r']:.2f} at l = 1200-1500)")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[SRC / 'smica_I_nside2048_nest.npy', SRC / 'smica_I_STOKES_INP_nside2048_nest.npy', SRC / 'smica_TMASKINP_nside2048_nest.npy',
                   SRC / 'smica_TMASK_nside2048_nest.npy', TILES / 'index.json', REPO / 'source' / 'cmb' / 'build_tiles.py'],
           tolerance={k: pre['amendments'][2]['tests'][k] for k in ('R1_tiles', 'R3_inpainting_confined')},
           limitations=['Only the offline tests of the temperature tiles; the page is not built yet.',
                        'The tiles checked are those build_tiles.py wrote on the assumption R3 tests (inpainted tiles only where the mask touches); if R3 fails, that assumption and the tiles built on it are wrong.'])


def main_part2():
    m = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    i = np.load(SRC / 'smica_I_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6
    tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy'); idx = json.loads((TILES / 'index.json').read_text())
    r1, r1ok = r1_v2(m, i, tm, idx)
    pt = page_tests(m, i)
    res = {'part': 2, 'R1_tiles': r1, 'R1_pass': r1ok, **pt}
    r3b = r1ok and pt['R2_m']['pass'] and pt['R2_i']['pass'] and pt['R3b']['inpainted_note_says_filled_and_smoother']
    res['R3b']['pass'] = bool(r3b)
    for t in ('R5_spin2', 'R6_smoothing', 'R7_drawing', 'R8_bands', 'R9_panel_data'): res[t] = 'not run in this part'
    ok = r1ok and pt['R2_m']['pass'] and pt['R2_i']['pass'] and r3b and pt['R4']['pass'] and pt['M2_again_m']['pass'] and pt['M2_again_i']['pass']
    summary = (f"part 2. R1 {'PASS' if r1ok else 'FAIL'}: all tiles of both versions (amendment 4) within {max(v['max_abs_diff_uK'] for v in r1.values()):.3f} uK of their own maps. "
               f"R2 {'PASS' if pt['R2_m']['pass'] and pt['R2_i']['pass'] else 'FAIL'}: the page's read-back at 2,000 pixel centres, measured at Nside 2048 max {pt['R2_m']['max_abs_diff_uK']:.3f} uK, "
               f"inpainted at 1024 max {pt['R2_i']['max_abs_diff_uK']:.3f} uK (limit 0.1). R3b {'PASS' if r3b else 'FAIL'}. R4 {'PASS' if pt['R4']['pass'] else 'FAIL'}: Planck's colour table, ends exact. "
               f"M2 again: measured {pt['M2_again_m']['angle_to_planck_deg']:.3f} deg, {100 * pt['M2_again_m']['amplitude_rel_dev']:+.3f}%; inpainted {pt['M2_again_i']['angle_to_planck_deg']:.3f} deg, "
               f"{100 * pt['M2_again_i']['amplitude_rel_dev']:+.3f}% ({'PASS' if pt['M2_again_m']['pass'] and pt['M2_again_i']['pass'] else 'FAIL'}). R5-R9 not yet run")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[SRC / 'smica_I_nside2048_nest.npy', SRC / 'smica_I_STOKES_INP_nside2048_nest.npy', SRC / 'smica_TMASK_nside2048_nest.npy', TILES / 'index.json',
                   REPO / 'source' / 'cmb' / 'build_tiles.py', REPO / 'source' / 'cmb' / 'web' / 'page.html', REPO / 'source' / 'cmb' / 'web' / 'build.py',
                   REPO / 'source' / 'cmb' / 'web' / 'data' / 'Planck_Parchment_RGB.txt'],
           tolerance={**{k: pre['amendments'][2]['tests'][k] for k in ('R1_tiles', 'R2_page_lookup', 'R4_colours', 'M2_again')},
                      'R3b': pre['amendments'][3]['tests_replaced']['R3_inpainting_confined'], 'R2_amendment_5': pre['amendments'][4]['what']},
           limitations=['Headless Chromium with SwiftShader (single precision, like phones and laptops).', 'R5-R9 (polarization, panel) are not part of this run.'])


# ---------------------------------------------------------------------------------------------------- part 3: R5, R6
# (FEAT-01 amendment 3, with amendment 6's details, written before this code)
def cross_cl(a, b):
    p = (a * np.conj(b)).real; p[:, 1:] *= 2
    return np.array([p[l, :l + 1].sum() / (2 * l + 1) for l in range(a.shape[0])])


def binned(cl, bins):
    return np.array([cl[a:b + 1] @ (2 * np.arange(a, b + 1) + 1) / (2 * np.arange(a, b + 1) + 1).sum() for a, b in bins])


def r5a():
    N = 64; R = sht.Rings(N); z, ph = pix2zphi(N, np.arange(12 * N * N)); s2 = 1 - z * z; amp = np.sqrt(15 / (32 * np.pi))
    out = {}
    for mode in ('E', 'B'):
        aE = np.zeros((5, 5), complex); aB = np.zeros((5, 5), complex); (aE if mode == 'E' else aB)[2, 0] = 1.0
        Q, U = sht.alm2map_spin(R, aE, aB, 4)
        expQ, expU = (-amp * s2, 0 * s2) if mode == 'E' else (0 * s2, -amp * s2)
        out[f'pure_{mode}_max_rel_dev'] = float(max(np.abs(Q - expQ).max(), np.abs(U - expU).max()) / amp)
    zr = R.z; sr = np.sqrt(1 - zr * zr); k = np.sqrt(5 / np.pi)
    expect = {0: ((1 / 4) * np.sqrt(15 / (2 * np.pi)) * sr ** 2, (1 / 4) * np.sqrt(15 / (2 * np.pi)) * sr ** 2),
              1: (-(1 / 4) * k * sr * (1 - zr), (1 / 4) * k * sr * (1 + zr)),
              2: ((1 / 8) * k * (1 - zr) ** 2, (1 / 8) * k * (1 + zr) ** 2)}
    ext = {}
    for m, F1, F2 in sht.spin2_rows(2, zr):
        p2, m2 = F1[2 - m] + F2[2 - m], F1[2 - m] - F2[2 - m]
        ext[f'm{m}'] = float(max(np.abs(p2 - expect[m][0]).max(), np.abs(m2 - expect[m][1]).max()))
    out['spin_harmonics_l2_max_abs_dev'] = ext
    out['pass'] = bool(max(out['pure_E_max_rel_dev'], out['pure_B_max_rel_dev']) <= 1e-10 and max(ext.values()) <= 1e-12)
    return out


def r5b(R2048):
    L = 682; LA = 341; l = np.arange(L + 1); clE = np.where(l >= 2, 1.0 / np.maximum(l * (l + 1), 1), 0.0)
    aE = sht.synalm(clE, L, np.random.default_rng(20261215)); aB = sht.synalm(0.5 * clE, L, np.random.default_rng(20261216))
    c = lambda x: x[:LA + 1, :LA + 1]
    own = {'EE': cross_cl(c(aE), c(aE)), 'BB': cross_cl(c(aB), c(aB)), 'EB': cross_cl(c(aE), c(aB))}
    bins = [(2 + 10 * k, 11 + 10 * k) for k in range(34)]
    B = {k: binned(v, bins) for k, v in own.items()}
    res = {}
    for N, R in ((512, sht.Rings(512)), (2048, R2048)):
        Q, U = sht.alm2map_spin(R, aE, aB, L); rE, rB = sht.map2alm_spin(R, Q, U, LA); del Q, U
        rec = {'EE': binned(cross_cl(rE, rE), bins), 'BB': binned(cross_cl(rB, rB), bins), 'EB': binned(cross_cl(rE, rB), bins)}
        res[N] = {'EE_max_abs_ratio_dev': float(np.abs(rec['EE'] / B['EE'] - 1).max()), 'BB_max_abs_ratio_dev': float(np.abs(rec['BB'] / B['BB'] - 1).max()),
                  'EB_max_abs_dev_over_sqrt_EEBB': float((np.abs(rec['EB'] - B['EB']) / np.sqrt(B['EE'] * B['BB'])).max())}
    return {'per_nside': res, 'limit': 0.002, 'bins': '34 bins 2-11 ... 332-341',
            'pass': bool(all(max(v.values()) <= 0.002 for v in res.values()))}


def r5c_info(R2048, PIXWIN, THEORY):
    I = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy'); pm = np.load(SRC / 'smica_PMASK_nside2048_nest.npy')
    w = ((tm == 1) & (pm == 1)).astype(np.float64); fsky = float(w.mean())
    T = (I - I[w == 1].mean()) * w; del I
    L = 1300; aT = sht.map2alm(R2048, T, L); del T
    Q = np.load(SRC / 'smica_Q_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * w
    U = np.load(SRC / 'smica_U_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * w
    aE, aB = sht.map2alm_spin(R2048, Q, U, L); del Q, U
    bins = [(30 + 30 * k, 59 + 30 * k) for k in range(39)]
    TE = binned(cross_cl(aT, aE) / fsky, bins); TB = binned(cross_cl(aT, aB) / fsky, bins)
    EE = binned(cross_cl(aE, aE) / fsky, bins); BB = binned(cross_cl(aB, aB) / fsky, bins)
    th = np.loadtxt(THEORY); lt = th[:, 0].astype(int); assert lt[0] == 2 and (np.diff(lt) == 1).all()
    clTE = np.zeros(L + 1); clTE[2:] = (2 * np.pi * th[:L - 1, 2] / (lt[:L - 1] * (lt[:L - 1] + 1.0)))
    clEE = np.zeros(L + 1); clEE[2:] = (2 * np.pi * th[:L - 1, 3] / (lt[:L - 1] * (lt[:L - 1] + 1.0)))
    wT, wP = sht.read_pixwin_cols(PIXWIN / 'pixel_window_n2048.fits'); b = sht.gauss_beam(np.radians(5 / 60), L, 0)
    win = b ** 2 * wT[:L + 1] * wP[:L + 1]
    mTE = binned(clTE * win, bins); mEE = binned(clEE * win, bins)
    r = float(np.corrcoef(TE, mTE)[0, 1]); A = float(TE @ mTE / (mTE @ mTE)); rTB = float(np.corrcoef(TB, mTE)[0, 1])
    r5c = {'region': 'TMASK x PMASK', 'f_sky': fsky, 'bins': '39 bins 30-59 ... 1170-1199', 'r_TE': r, 'amplitude_TE': A, 'r_TB_vs_TE_model': rTB,
           'binned_TE_uK2': TE.tolist(), 'binned_TE_model_uK2': mTE.tolist(), 'binned_TB_uK2': TB.tolist(),
           'limits': {'r_TE': '>= 0.9', 'amplitude': '0.7 - 1.3', '|r_TB|': '< 0.3'},
           'pass': bool(r >= 0.9 and 0.7 <= A <= 1.3 and abs(rTB) < 0.3)}
    info_EEBB = {'binned_EE_uK2': EE.tolist(), 'binned_EE_model_uK2_INFO': mEE.tolist(), 'binned_BB_uK2': BB.tolist(),
                 'EE_over_model_median': float(np.median(EE / mEE)), 'note': 'pseudo-spectra / f_sky with noise bias included (auto-spectra), binary mask'}
    del aT
    # Q_STOKES_INP's effective resolution: its EE pseudo-spectrum over Q_STOKES's, on PMASK, l 2-1199
    wp = (pm == 1).astype(np.float64)
    Qi = np.load(SRC / 'smica_Q_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6 * wp
    Ui = np.load(SRC / 'smica_U_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6 * wp
    iE, iB = sht.map2alm_spin(R2048, Qi, Ui, L); del Qi, Ui
    Qm = np.load(SRC / 'smica_Q_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * wp
    Um = np.load(SRC / 'smica_U_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * wp
    mE, mB = sht.map2alm_spin(R2048, Qm, Um, L); del Qm, Um
    bins2 = [(2, 9), (10, 29)] + bins
    eei, eem, cross = binned(cross_cl(iE, iE), bins2), binned(cross_cl(mE, mE), bins2), binned(cross_cl(iE, mE), bins2)
    info_res = {'bins': [list(x) for x in bins2], 'EE_inp_over_EE_measured': (eei / eem).tolist(), 'cross_over_measured': (cross / eem).tolist(),
                'r_inp_measured': (cross / np.sqrt(eei * eem)).tolist(), 'region': 'PMASK'}
    return r5c, info_EEBB, info_res


def pix_smooth(nv, eth, eph, Qp, Up, pts, sig):
    """amendment 6's pixel-space smoother: Gaussian weights within 4 sigma, each pixel's polarization tensor rotated
    along the great circle to the point (Rodrigues) and projected on the point's e_theta, e_phi"""
    out = np.zeros((len(pts), 2)); c4 = np.cos(4 * sig)
    for i, p in enumerate(pts):
        th = np.arccos(np.clip(p[2], -1, 1)); ph = np.arctan2(p[1], p[0])
        e0t = np.array([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), -np.sin(th)]); e0p = np.array([-np.sin(ph), np.cos(ph), 0.0])
        d = nv @ p; sel = d >= c4; n = nv[sel]; cg = np.clip(d[sel], -1, 1); g = np.arccos(cg); sg = np.sin(g)
        ax = np.cross(n, p); nrm = np.linalg.norm(ax, axis=1); ok = nrm > 1e-15
        ax[ok] /= nrm[ok, None]; ax[~ok] = 0.0
        def rot(v):
            kv = (ax * v).sum(1)[:, None]
            return v * cg[:, None] + np.cross(ax, v) * sg[:, None] + ax * kv * (1 - cg[:, None])
        a = rot(eth[sel]); b = rot(eph[sel]); q = Qp[sel]; u = Up[sel]
        xa, xb, ya, yb = a @ e0t, b @ e0t, a @ e0p, b @ e0p
        Ptt = q * (xa * xa - xb * xb) + u * (2 * xa * xb); Ppp = q * (ya * ya - yb * yb) + u * (2 * ya * yb)
        Ptp = q * (xa * ya - xb * yb) + u * (xa * yb + xb * ya)
        wgt = np.exp(-g * g / (2 * sig * sig)); wgt /= wgt.sum()
        out[i] = [wgt @ (0.5 * (Ptt - Ppp)), wgt @ Ptp]
    return out


def r6():
    sys.path.insert(0, str(REPO / 'source' / 'cmb')); import build_pol as bp
    N = bp.NSIDE; R = sht.Rings(N); z, ph = pix2zphi(N, np.arange(12 * N * N)); st = np.sqrt(1 - z * z)
    nv = np.stack([st * np.cos(ph), st * np.sin(ph), z], 1)
    eth = np.stack([z * np.cos(ph), z * np.sin(ph), -st], 1); eph = np.stack([-np.sin(ph), np.cos(ph), 0 * z], 1)
    sig = bp.FWHM / np.sqrt(8 * np.log(2))
    rng = np.random.default_rng(20261217); pz = rng.uniform(-1, 1, 300); pphi = rng.uniform(0, 2 * np.pi, 300); ps = np.sqrt(1 - pz * pz)
    pts = np.stack([ps * np.cos(pphi), ps * np.sin(pphi), pz], 1)
    # the gate: an analytic l = 2, m = 0 E mode, whose smoothing is the spin-2 beam at l = 2, exp(-sigma^2)
    amp = np.sqrt(15 / (32 * np.pi)); g = pix_smooth(nv, eth, eph, -amp * st * st, 0 * z, pts, sig)
    exp_ = np.exp(-sig * sig) * (-amp * (1 - pz * pz)); dev = np.hypot(g[:, 0] - exp_, g[:, 1]); rmsm = float(np.sqrt(np.mean(exp_ ** 2)))
    gate = {'max_dev_over_rms': float(dev.max() / rmsm), 'rms_dev_over_rms': float(np.sqrt(np.mean(dev ** 2)) / rmsm), 'limit': 1e-3}
    gate['pass'] = bool(gate['max_dev_over_rms'] <= 1e-3)
    out = {'gate_l2_E_mode': gate}
    if not gate['pass']:
        out['pass'] = False; out['note'] = 'gate failed: R6 not run'; return out
    Q = bp.downgrade(np.load(SRC / 'smica_Q_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6)
    U = bp.downgrade(np.load(SRC / 'smica_U_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6)
    a = bp.smoothed_alm(R, Q=Q, U=U)
    hQ, hU = sht.alm2points_spin(a['E'], a['B'], bp.LMAX, pz, pphi)
    px = pix_smooth(nv, eth, eph, Q, U, pts, sig)
    d = np.hypot(hQ - px[:, 0], hU - px[:, 1]); rmsP = float(np.sqrt(np.mean(hQ ** 2 + hU ** 2)))
    out.update({'points': 300, 'rms_P_harmonic_uK': rmsP, 'rms_dev_uK': float(np.sqrt(np.mean(d ** 2))), 'ratio': float(np.sqrt(np.mean(d ** 2)) / rmsP),
                'max_dev_uK': float(d.max()), 'limit': 0.03})
    out['pass'] = bool(out['ratio'] <= 0.03)
    return out


def smoothed_corr_INFO():
    """5-degree smoothed measured and inpainted Q, U (Nside 512, as the texture) correlated where PMASKINP = 1"""
    sys.path.insert(0, str(REPO / 'source' / 'cmb')); import build_pol as bp
    R = sht.Rings(bp.NSIDE); res = {}
    sm = {}
    for tag, (q, u) in (('measured', ('smica_Q_STOKES_nside2048_nest.npy', 'smica_U_STOKES_nside2048_nest.npy')),
                        ('inpainted', ('smica_Q_STOKES_INP_nside2048_nest.npy', 'smica_U_STOKES_INP_nside2048_nest.npy'))):
        Q = bp.downgrade(np.load(SRC / q).astype(np.float64) * 1e6); U = bp.downgrade(np.load(SRC / u).astype(np.float64) * 1e6)
        a = bp.smoothed_alm(R, Q=Q, U=U); sm[tag] = sht.alm2map_spin(R, a['E'], a['B'], bp.LMAX)
    keep = np.load(SRC / 'smica_PMASKINP_nside2048_nest.npy').reshape(-1, 16).min(1) == 1
    for i, k in enumerate(('Q', 'U')):
        x, y = sm['measured'][i][keep], sm['inpainted'][i][keep]
        res[f'r_{k}'] = float(np.corrcoef(x, y)[0, 1]); res[f'rms_{k}_measured_uK'] = float(x.std()); res[f'rms_{k}_inpainted_uK'] = float(y.std())
    res['region'] = 'PMASKINP = 1 (all 16 children)'; res['sky_fraction'] = float(keep.mean())
    return res


def main_part3():
    PIXWIN = pathlib.Path(os.environ.get('CW_PIXWIN', '/home/claude/healpy/healpy-data/pixel_window_functions'))
    THEORY = pathlib.Path(os.environ.get('CW_PLANCK_SPECTRA', '/home/claude/planck_spectra')) / 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt'
    res = {'part': 3}
    res['R5a'] = r5a(); print('R5a', res['R5a'], flush=True)
    R2048 = sht.Rings(2048)
    res['R5b'] = r5b(R2048); print('R5b', res['R5b'], flush=True)
    res['R5c'], res['EE_BB_pseudo_INFO'], res['Q_INP_resolution_INFO'] = r5c_info(R2048, PIXWIN, THEORY)
    print('R5c', {k: res['R5c'][k] for k in ('r_TE', 'amplitude_TE', 'r_TB_vs_TE_model', 'pass')}, flush=True)
    del R2048
    res['R6'] = r6(); print('R6', res['R6'], flush=True)
    res['smoothed_measured_vs_inpainted_INFO'] = smoothed_corr_INFO(); print('INFO', res['smoothed_measured_vs_inpainted_INFO'], flush=True)
    for t in ('R7_drawing', 'R8_bands', 'R9_panel_data'): res[t] = 'not run in this part'
    res['R5_pass'] = bool(res['R5a']['pass'] and res['R5b']['pass'] and res['R5c']['pass'])
    ok = res['R5_pass'] and res['R6']['pass']
    v = lambda b: 'PASS' if b else 'FAIL'
    r6s = (f"R6 {v(res['R6']['pass'])}: 5-deg smoothing, harmonic vs pixel space with parallel transport, RMS difference {100 * res['R6']['ratio']:.2f}% of the smoothed polarization (limit 3%), after its l = 2 gate ({res['R6']['gate_l2_E_mode']['max_dev_over_rms']:.1e})"
           if 'ratio' in res['R6'] else f"R6 FAIL: its l = 2 gate failed ({res['R6']['gate_l2_E_mode']['max_dev_over_rms']:.1e}, limit 1e-3)")
    summary = (f"part 3 (polarization). R5a {v(res['R5a']['pass'])}: l = 2 E and B modes {max(res['R5a']['pure_E_max_rel_dev'], res['R5a']['pure_B_max_rel_dev']):.1e}, spin-2 harmonics m = 0-2 {max(res['R5a']['spin_harmonics_l2_max_abs_dev'].values()):.1e}. "
               f"R5b {v(res['R5b']['pass'])}: EE, BB, EB round trip max {max(max(x.values()) for x in res['R5b']['per_nside'].values()):.1e} (limit 2e-3). "
               f"R5c {v(res['R5c']['pass'])}: Planck's measured T, Q, U give a TE pseudo-spectrum with r = {res['R5c']['r_TE']:.3f} against Planck's best fit, amplitude {res['R5c']['amplitude_TE']:.3f}, TB r = {res['R5c']['r_TB_vs_TE_model']:+.3f}. "
               + r6s + ". R7-R9 not yet run")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[SRC / f for f in ('smica_I_nside2048_nest.npy', 'smica_Q_STOKES_nside2048_nest.npy', 'smica_U_STOKES_nside2048_nest.npy',
                                     'smica_Q_STOKES_INP_nside2048_nest.npy', 'smica_U_STOKES_INP_nside2048_nest.npy', 'smica_TMASK_nside2048_nest.npy',
                                     'smica_PMASK_nside2048_nest.npy', 'smica_PMASKINP_nside2048_nest.npy')]
                  + [THEORY, PIXWIN / 'pixel_window_n2048.fits', REPO / 'source' / 'cmb' / 'sht.py', REPO / 'source' / 'cmb' / 'build_pol.py'],
           tolerance={'R5_spin2': pre['amendments'][2]['tests']['R5_spin2'], 'R6_smoothing': pre['amendments'][2]['tests']['R6_smoothing'],
                      'amendment_6': {k: pre['amendments'][5][k] for k in ('conventions', 'R5a_extended', 'R5b_details', 'R5c_details', 'R6_details')}},
           limitations=['The spin-2 transform is this project\'s own numpy code (healpy is not available here); its convention is fixed by R5a against hand-derived spin-weighted harmonics and by R5c against Planck\'s own TE measurement, not against healpy.',
                        'R5c uses a binary mask without apodisation and no mode-coupling correction (amendment 6); a pseudo-spectrum divided by f_sky.',
                        'R7 (the page\'s drawing direction) needs the page and runs in part 4.'])


# ---------------------------------------------------------------------------------------------------- part 4: R7
def r7_and_download_INFO(want_panel=False):
    """R7 (amendment 6): the direction the page's texture follows, read back off the graphics card, on two test fields;
    INFO (amendment 3): the bytes a first visit loads, and the files a standard zoom fetches"""
    import asyncio, functools, http.server, shutil, socket, subprocess, tempfile, threading
    from playwright.async_api import async_playwright
    out = pathlib.Path(tempfile.mkdtemp(prefix='cmb_r7_'))
    subprocess.run([sys.executable, str(REPO / 'source' / 'cmb' / 'web' / 'build.py'), str(out), '--tiles', str(TILES.parent)], check=True, capture_output=True)
    s_ = socket.socket(); s_.bind(('127.0.0.1', 0)); port = s_.getsockname()[1]; s_.close()
    class Hd(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Hd, directory=str(out))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    # the test fields at the texel centres (rows from b = +90, columns from l = 0.25)
    lon = np.radians((np.arange(720) + 0.5) * 0.5); lat = np.radians(90 - (np.arange(360) + 0.5) * 0.5); L, B = np.meshgrid(lon, lat)
    nN = np.stack([-np.sin(B) * np.cos(L), -np.sin(B) * np.sin(L), np.cos(B)], -1); nE = np.stack([-np.sin(L), np.cos(L), 0 * L], -1)
    nv = np.stack([np.cos(B) * np.cos(L), np.cos(B) * np.sin(L), np.sin(B)], -1); v = np.array([0.0, 1.0, 0.0])   # (l, b) = (90, 0)
    dB = v - (nv @ v)[..., None] * nv; psiB = np.arctan2((dB * nE).sum(-1), (dB * nN).sum(-1))
    fields = {'A': (np.full(L.shape, np.cos(np.radians(60))), np.full(L.shape, -np.sin(np.radians(60)))), 'B': (np.cos(2 * psiB), -np.sin(2 * psiB))}
    rng = np.random.default_rng(20261218); pts = []
    sing = np.array([[0, 1, 0], [0, -1, 0]], float)
    while len(pts) < 160:
        z = rng.uniform(-1, 1); ph = rng.uniform(0, 2 * np.pi); q = np.array([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z])
        if (sing @ q).max() < np.cos(np.radians(5)): pts.append(q)
    for sgn in (1, -1):
        for _ in range(20):
            cz = rng.uniform(np.cos(np.radians(5)), 1); ph = rng.uniform(0, 2 * np.pi); st = np.sqrt(1 - cz * cz)
            pts.append(np.array([st * np.cos(ph), st * np.sin(ph), sgn * cz]))
    pts = np.array(pts); pl = np.arctan2(pts[:, 1], pts[:, 0]); pb = np.arcsin(pts[:, 2])
    pN = np.stack([-np.sin(pb) * np.cos(pl), -np.sin(pb) * np.sin(pl), np.cos(pb)], 1); pE = np.stack([-np.sin(pl), np.cos(pl), 0 * pl], 1)
    expect = {'A': np.cos(np.radians(30)) * pN + np.sin(np.radians(30)) * pE}
    eB = v - (pts @ v)[:, None] * pts; expect['B'] = eB / np.linalg.norm(eB, axis=1)[:, None]
    async def go():
        res = {}
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'])
            # INFO: a first visit, then a standard zoom (whole sky at 4x around the Galactic centre)
            pg = await b.new_page(viewport={'width': 1440, 'height': 720}); got = []; errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            async def onresp(r):
                try:
                    if r.url.startswith(f'http://127.0.0.1:{port}/'): got.append((r.url.split(str(port))[1], len(await r.body())))
                except Exception: pass
            pg.on('response', lambda r: asyncio.ensure_future(onresp(r)))
            await pg.goto(f'http://127.0.0.1:{port}/index.html?test', wait_until='load')
            await pg.wait_for_function('() => window.__cmb && window.__cmb.ready()', timeout=300000); await pg.wait_for_timeout(1500)
            first = list(got); got.clear()
            await pg.evaluate("() => window.__cmb.set({view: 'moll', mz: 4, mc: [0, 0]})")
            for _ in range(240):
                st = await pg.evaluate('() => window.__cmb.state()')
                if st['queue'] == 0 and st['inflight'] == 0: break
                await pg.wait_for_timeout(500)
            await pg.wait_for_timeout(1500); zoom = list(got)
            res['download_INFO'] = {'first_visit_files': len(first), 'first_visit_MB': round(sum(x[1] for x in first) / 1e6, 2),
                                    'zoom_4x_files': len(zoom), 'zoom_4x_MB': round(sum(x[1] for x in zoom) / 1e6, 2), 'zoom_level_read': st['level']}
            await pg.close()
            # R7
            pg = await b.new_page(viewport={'width': 1440, 'height': 720}); pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            await pg.goto(f'http://127.0.0.1:{port}/index.html?test', wait_until='load')
            await pg.wait_for_function('() => window.__cmb && window.__cmb.ready()', timeout=300000)
            for k, (Qf, Uf) in fields.items():
                await pg.evaluate('([q, u]) => window.__cmb.polField(q, u)', [Qf.ravel().tolist(), Uf.ravel().tolist()])
                res[k] = await pg.evaluate('(d) => window.__cmb.polDirs(d)', pts.tolist())
            await pg.evaluate('() => window.__cmb.polRestore()')
            res['panel'] = await pg.evaluate('() => window.__cmb.panelData()')
            res['page_errors'] = errs
            await b.close()
        return res
    res = asyncio.run(go()); srv.shutdown(); shutil.rmtree(out, ignore_errors=True)
    r7 = {'points': len(pts), 'near_poles': 40}
    for k in ('A', 'B'):
        g = np.array(res[k], float); nrm = np.linalg.norm(g, axis=1); gn = g / nrm[:, None]
        err = np.degrees(np.arccos(np.clip(np.abs((gn * expect[k]).sum(1)), 0, 1)))
        tang = np.abs((gn * pts).sum(1)).max()
        r7[f'field_{k}'] = {'max_err_deg': float(err.max()), 'rms_err_deg': float(np.sqrt(np.mean(err ** 2))), 'max_err_near_poles_deg': float(err[160:].max()),
                            'norm_range': [float(nrm.min()), float(nrm.max())], 'max_radial_component': float(tang)}
    r7['limit_deg'] = 1.0; r7['page_errors'] = res['page_errors']
    r7['pass'] = bool(max(r7['field_A']['max_err_deg'], r7['field_B']['max_err_deg']) <= 1.0 and not res['page_errors'])
    return (r7, res['download_INFO'], res.get('panel')) if want_panel else (r7, res['download_INFO'])


def main_part4():
    r7, dl = r7_and_download_INFO()
    res = {'part': 4, 'R7': r7, 'download_INFO': dl}
    for t in ('R8_bands', 'R9_panel_data'): res[t] = 'not run in this part'
    summary = (f"part 4. R7 {'PASS' if r7['pass'] else 'FAIL'}: the direction the page's polarization texture follows, read back at 200 points (40 within 5 deg of the poles), "
               f"matches the test fields within {max(r7['field_A']['max_err_deg'], r7['field_B']['max_err_deg']):.3f} deg (limit 1 deg). "
               f"INFO: a first visit loads {dl['first_visit_files']} files, {dl['first_visit_MB']} MB; zooming the whole sky to 4x fetches {dl['zoom_4x_files']} more, {dl['zoom_4x_MB']} MB")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if r7['pass'] else 'FAIL', summary, res,
           inputs=[REPO / 'source' / 'cmb' / 'web' / 'page.html', REPO / 'source' / 'cmb' / 'web' / 'build.py', REPO / 'source' / 'cmb' / 'web' / 'data' / 'pol5.png', TILES / 'index.json'],
           tolerance={'R7_drawing': pre['amendments'][2]['tests']['R7_drawing'], 'R7_details': pre['amendments'][5]['R7_details']},
           limitations=['Headless Chromium with SwiftShader; the texture is stored as half floats (RGBA16F), as on any device.'])


# ------------------------------------------------------------------------------------- part 5: R5c again (amendment 8)
def synalm_TE(clTT, clTE, clEE, lmax, rng):
    """Gaussian a_T, a_E with the given auto and cross spectra (Cholesky per l; m = 0 real)"""
    aT = np.zeros((lmax + 1, lmax + 1), complex); aE = np.zeros_like(aT)
    for l in range(2, lmax + 1):
        g1 = np.r_[rng.normal(), (rng.normal(size=l) + 1j * rng.normal(size=l)) / np.sqrt(2)]
        g2 = np.r_[rng.normal(), (rng.normal(size=l) + 1j * rng.normal(size=l)) / np.sqrt(2)]
        a = np.sqrt(clTT[l]); b = clTE[l] / a if a > 0 else 0.0; c = np.sqrt(max(clEE[l] - b * b, 0.0))
        aT[l, :l + 1] = a * g1; aE[l, :l + 1] = b * g1 + c * g2
    return aT, aE


def te_tb(R2048, T, Q, U, w, L, bins, mTE):
    fsky = float(w.mean()); T = (T - T[w == 1].mean()) * w
    aT = sht.map2alm(R2048, T, L); aE, aB = sht.map2alm_spin(R2048, Q * w, U * w, L)
    TE = binned(cross_cl(aT, aE) / fsky, bins); TB = binned(cross_cl(aT, aB) / fsky, bins)
    return {'r_TE': float(np.corrcoef(TE, mTE)[0, 1]), 'A_TE': float(TE @ mTE / (mTE @ mTE)), 'r_TB': float(np.corrcoef(TB, mTE)[0, 1]),
            'A_TB': float(TB @ mTE / (mTE @ mTE)), 'binned_TE_uK2': TE.tolist(), 'binned_TB_uK2': TB.tolist()}


def main_part5():
    PIXWIN = pathlib.Path(os.environ.get('CW_PIXWIN', '/home/claude/healpy/healpy-data/pixel_window_functions'))
    THEORY = pathlib.Path(os.environ.get('CW_PLANCK_SPECTRA', '/home/claude/planck_spectra')) / 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt'
    R2048 = sht.Rings(2048); L = 1300; bins = [(30 + 30 * k, 59 + 30 * k) for k in range(39)]
    tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy'); pm = np.load(SRC / 'smica_PMASK_nside2048_nest.npy')
    w = ((tm == 1) & (pm == 1)).astype(np.float64); del tm, pm
    th = np.loadtxt(THEORY); lt = th[:, 0].astype(int); assert lt[0] == 2 and (np.diff(lt) == 1).all()
    cl = {}
    for k, col in (('TT', 1), ('TE', 2), ('EE', 3)):
        cl[k] = np.zeros(L + 1); cl[k][2:] = 2 * np.pi * th[:L - 1, col] / (lt[:L - 1] * (lt[:L - 1] + 1.0))
    wT, wP = sht.read_pixwin_cols(PIXWIN / 'pixel_window_n2048.fits'); b = sht.gauss_beam(np.radians(5 / 60), L, 0)
    mTE = binned(cl['TE'] * b ** 2 * wT[:L + 1] * wP[:L + 1], bins)
    # the data, with R5c's code path
    I = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    Q = np.load(SRC / 'smica_Q_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6
    U = np.load(SRC / 'smica_U_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6
    data = te_tb(R2048, I, Q, U, w, L, bins, mTE); del I, Q, U
    print('data', {k: data[k] for k in ('r_TE', 'A_TE', 'r_TB', 'A_TB')}, flush=True)
    sims = []
    for seed in (20261219, 20261220, 20261221):
        aT, aE = synalm_TE(cl['TT'], cl['TE'], cl['EE'], L, np.random.default_rng(seed))
        aT *= (b * wT[:L + 1])[:, None]; aE *= (b * wP[:L + 1])[:, None]
        Ts = sht.alm2map(R2048, aT, L); Qs, Us = sht.alm2map_spin(R2048, aE, np.zeros_like(aE), L)
        r = te_tb(R2048, Ts, Qs, Us, w, L, bins, mTE); del Ts, Qs, Us
        sims.append({'seed': seed, **{k: r[k] for k in ('r_TE', 'A_TE', 'r_TB', 'A_TB')}}); print('sim', sims[-1], flush=True)
    A_leak = float(np.mean([x['A_TB'] for x in sims])); dev = data['A_TB'] - A_leak
    te_ok = data['r_TE'] >= 0.9 and 0.7 <= data['A_TE'] <= 1.3; tb_ok = abs(dev) <= 0.017
    res = {'part': 5, 'R5c_again': {'data': data, 'simulations': sims, 'A_leak': A_leak, 'A_TB_data_minus_leak': dev, 'TB_limit': 0.017,
                                    'TE_pass': bool(te_ok), 'TB_pass': bool(tb_ok), 'pass': bool(te_ok and tb_ok),
                                    'implied_angle_deg_if_rest_is_rotation': float(np.degrees(np.arcsin(np.clip(dev, -1, 1))) / 2)}}
    ok = te_ok and tb_ok
    summary = (f"part 5, R5c again (amendment 8) {'PASS' if ok else 'FAIL'}: TE r = {data['r_TE']:.4f}, amplitude {data['A_TE']:.3f}; TB on the TE model A_TB = {data['A_TB']:+.4f} in the data, "
               f"{A_leak:+.4f} from the mask's E-to-B leakage in three noiseless LambdaCDM simulations with no B ({', '.join(f'{x['A_TB']:+.4f}' for x in sims)}); "
               f"difference {dev:+.4f} (limit +-0.017, a 0.5-deg polarization-angle offset)")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[SRC / f for f in ('smica_I_nside2048_nest.npy', 'smica_Q_STOKES_nside2048_nest.npy', 'smica_U_STOKES_nside2048_nest.npy',
                                     'smica_TMASK_nside2048_nest.npy', 'smica_PMASK_nside2048_nest.npy')] + [THEORY, PIXWIN / 'pixel_window_n2048.fits', REPO / 'source' / 'cmb' / 'sht.py'],
           tolerance={'R5c_TB_replaced': pre['amendments'][7]['R5c_TB_replaced'], 'R5c_TE': pre['amendments'][5]['R5c_details']},
           limitations=['Amendment 8 was written after the data\'s A_TB had been seen (part 3); the simulations\' leakage was not known then.',
                        'Three noiseless simulations give the leakage\'s mean, not its scatter with Planck\'s noise; the limit is a physical one (a 0.5-deg angle offset), not a statistical one.'])


# -------------------------------------------------- the final run: every test of the redo on the page as it will be shown
def r8():
    """amendment 7: each band map's finest level, decoded from the shipped PNGs (PIL), analysed again to 3 Nside - 1"""
    sys.path.insert(0, str(REPO / 'source' / 'cmb')); from build_tiles import read_map
    bands = json.loads((TILES.parent / 'bands.json').read_text())['bands']; out = []
    for b in bands:
        N = b['nside']; m = read_map(TILES.parent, b['key'], N); L = 3 * N - 1
        cl = sht.cl_from_alm(sht.map2alm(sht.Rings(N), m, L)); l = np.arange(L + 1); P = (2 * l + 1) * cl
        out.append({'key': b['key'], 'l1': b['l1'], 'l2': b['l2'], 'nside': N, 'lmax_analysis': L, 'fraction_in_band': float(P[b['l1']:b['l2'] + 1].sum() / P.sum()),
                    'rms_uK': float(m.std())})
        print('R8', out[-1], flush=True)
    return {'bands': out, 'limit': 0.97, 'pass': bool(all(x['fraction_in_band'] >= 0.97 for x in out))}


def r9(panel):
    """amendment 7: the panel's arrays (read from the page) against the released files, value by value, and the files' sha256"""
    import hashlib, re
    D = REPO / 'source' / 'cmb' / 'web' / 'data' / 'planck'
    pre = json.load(open(PRE)); want = json.loads(re.search(r'(\{.*?\})', pre['amendments'][6]['R9_details']).group(1))
    sha_ok = {f: hashlib.sha256((D / f).read_bytes()).hexdigest() == h for f, h in want.items()}
    files = {'TT': ('COM_PowerSpect_CMB-TT-full_R3.01.txt', 'COM_PowerSpect_CMB-TT-binned_R3.01.txt', 2500, 1),
             'TE': ('COM_PowerSpect_CMB-TE-full_R3.01.txt', 'COM_PowerSpect_CMB-TE-binned_R3.02.txt', 2000, 2),
             'EE': ('COM_PowerSpect_CMB-EE-full_R3.01.txt', 'COM_PowerSpect_CMB-EE-binned_R3.02.txt', 2000, 3)}
    th = np.loadtxt(D / 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt')
    n = 0; worst = 0.0; shape_ok = True
    def cmp(a, b):
        nonlocal n, worst, shape_ok
        a = np.asarray(a, float); b = np.asarray(b, float)
        if a.shape != b.shape: shape_ok = False; return
        n += a.size; worst = max(worst, float((np.abs(a - b) / np.maximum(np.abs(b), 1e-300)).max()) if a.size else 0.0)
    for k, (full, binned, lmax, col) in files.items():
        f = np.loadtxt(D / full); b = np.loadtxt(D / binned); lo = f[(f[:, 0] >= 2) & (f[:, 0] <= 29)]; m = th[th[:, 0] <= lmax]
        P = panel[k]
        for key, c in (('l', 0), ('D', 1), ('lo', 2), ('hi', 3)): cmp(P['low'][key], lo[:, c]); cmp(P['bin'][key], b[:, c])
        cmp(P['bin']['fit'], b[:, 4]); cmp(P['model']['l'], m[:, 0]); cmp(P['model']['D'], m[:, col])
    ok = all(sha_ok.values()) and shape_ok and worst <= 1e-9
    return {'files_sha256_match': sha_ok, 'values_checked': n, 'max_rel_diff': worst, 'shapes_match': shape_ok, 'limit_rel': 1e-9, 'pass': bool(ok)}


def main_final():
    m = np.load(SRC / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    i = np.load(SRC / 'smica_I_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6
    tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy'); idx = json.loads((TILES / 'index.json').read_text())
    r1, r1ok = r1_v2(m, i, tm, idx); print('R1', r1ok, flush=True)
    pt = page_tests(m, i); print('R2/R4/M2 done', flush=True); del m, i, tm
    r7, dl, panel = r7_and_download_INFO(want_panel=True); print('R7', r7['pass'], dl, flush=True)
    res = {'part': 'final', 'R1_tiles': r1, 'R1_pass': r1ok, **pt, 'R7': r7, 'download_INFO': dl}
    res['R3b']['pass'] = bool(r1ok and pt['R2_m']['pass'] and pt['R2_i']['pass'] and pt['R3b']['inpainted_note_says_filled_and_smoother'])
    res['R8'] = r8(); res['R9'] = r9(panel); print('R8', res['R8']['pass'], 'R9', res['R9']['pass'], flush=True)
    # R5 and R6 are offline and unchanged since their runs (parts 3 and 5): quoted here by record
    prev = {}
    for f in sorted(glob.glob(str(REPO / 'science' / 'evidence' / 'P2-CMB-REDO' / '*_research.json'))):
        r = json.load(open(f))['results']
        for k in ('R5a', 'R5b', 'R6', 'R5c_again'):
            if isinstance(r.get(k), dict): prev[k] = {'record': pathlib.Path(f).name, 'pass': r[k]['pass']}
    res['R5_R6_by_record'] = prev
    checks = {'R1': r1ok, 'R2': pt['R2_m']['pass'] and pt['R2_i']['pass'], 'R3b': res['R3b']['pass'], 'R4': pt['R4']['pass'],
              'M2_again': pt['M2_again_m']['pass'] and pt['M2_again_i']['pass'], 'R7': r7['pass'], 'R8': res['R8']['pass'], 'R9': res['R9']['pass'],
              'R5a': prev.get('R5a', {}).get('pass', False), 'R5b': prev.get('R5b', {}).get('pass', False), 'R5c (amendment 8)': prev.get('R5c_again', {}).get('pass', False),
              'R6': prev.get('R6', {}).get('pass', False)}
    res['all'] = {k: bool(v) for k, v in checks.items()}; ok = all(checks.values())
    summary = (f"final run on the page to be shown: {'all PASS' if ok else 'not all PASS: ' + ', '.join(k for k, v in checks.items() if not v)}. "
               f"R1 {max(v['max_abs_diff_uK'] for v in r1.values()):.3f} uK; R2 {pt['R2_m']['max_abs_diff_uK']:.3f}/{pt['R2_i']['max_abs_diff_uK']:.3f} uK; R4 table exact; "
               f"M2 {pt['M2_again_m']['angle_to_planck_deg']:.3f}/{pt['M2_again_i']['angle_to_planck_deg']:.3f} deg; R7 {max(r7['field_A']['max_err_deg'], r7['field_B']['max_err_deg']):.3f} deg; "
               f"R8 min {100 * min(b['fraction_in_band'] for b in res['R8']['bands']):.2f}% in band; R9 {res['R9']['values_checked']} values, max rel diff {res['R9']['max_rel_diff']:.1e}; "
               f"R5a, R5b, R5c (amendment 8), R6 by their records. First visit {dl['first_visit_MB']} MB")
    pre = json.load(open(PRE))
    record('P2-CMB-REDO', ['FEAT-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[SRC / 'smica_I_nside2048_nest.npy', SRC / 'smica_I_STOKES_INP_nside2048_nest.npy', SRC / 'smica_TMASK_nside2048_nest.npy', TILES / 'index.json',
                   TILES.parent / 'bands.json', REPO / 'source' / 'cmb' / 'build_tiles.py', REPO / 'source' / 'cmb' / 'build_bands.py', REPO / 'source' / 'cmb' / 'web' / 'page.html',
                   REPO / 'source' / 'cmb' / 'web' / 'build.py', REPO / 'source' / 'cmb' / 'web' / 'data' / 'pol5.png'] + sorted((REPO / 'source' / 'cmb' / 'web' / 'data' / 'planck').glob('*.txt')),
           tolerance={'amendment_3_tests': pre['amendments'][2]['tests'], 'amendment_5': pre['amendments'][4]['what'], 'amendment_7': {k: pre['amendments'][6][k] for k in ('R8_details', 'R9_details')}},
           limitations=['Headless Chromium with SwiftShader (single precision).', 'R5 and R6 are offline tests of the transform and the smoothing, quoted by record; they do not depend on the page.'])


# --------------------------------------------------- part 5b (INFO, post hoc): is the data's TB a rotation? EB says
def main_part5b():
    """Not a test (post hoc, after part 5): if Planck's maps carry a rotation alpha of the polarization angle, TB = sin(2 alpha)
    TE and EB = (1/2) sin(4 alpha) (EE - BB); EB, a cross-spectrum, has no noise bias. Same region, bins and code as R5c."""
    PIXWIN = pathlib.Path(os.environ.get('CW_PIXWIN', '/home/claude/healpy/healpy-data/pixel_window_functions'))
    THEORY = pathlib.Path(os.environ.get('CW_PLANCK_SPECTRA', '/home/claude/planck_spectra')) / 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt'
    R2048 = sht.Rings(2048); L = 1300; bins = [(30 + 30 * k, 59 + 30 * k) for k in range(39)]
    tm = np.load(SRC / 'smica_TMASK_nside2048_nest.npy'); pm = np.load(SRC / 'smica_PMASK_nside2048_nest.npy')
    w = ((tm == 1) & (pm == 1)).astype(np.float64); fsky = float(w.mean()); del tm, pm
    th = np.loadtxt(THEORY); lt = th[:, 0].astype(int)
    clEE = np.zeros(L + 1); clEE[2:] = 2 * np.pi * th[:L - 1, 3] / (lt[:L - 1] * (lt[:L - 1] + 1.0))
    wT, wP = sht.read_pixwin_cols(PIXWIN / 'pixel_window_n2048.fits'); b = sht.gauss_beam(np.radians(5 / 60), L, 0)
    mEE = binned(clEE * b ** 2 * wP[:L + 1] ** 2, bins)
    Q = np.load(SRC / 'smica_Q_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * w
    U = np.load(SRC / 'smica_U_STOKES_nside2048_nest.npy').astype(np.float64) * 1e6 * w
    aE, aB = sht.map2alm_spin(R2048, Q, U, L); del Q, U
    EB = binned(cross_cl(aE, aB) / fsky, bins)
    A_EB = float(EB @ mEE / (mEE @ mEE)); r_EB = float(np.corrcoef(EB, mEE)[0, 1])
    prev = None
    for f in sorted(glob.glob(str(REPO / 'science' / 'evidence' / 'P2-CMB-REDO' / '*_research.json'))):
        r = json.load(open(f))['results']
        if isinstance(r.get('R5c_again'), dict): prev = (pathlib.Path(f).name, r['R5c_again'])
    dTB = prev[1]['A_TB_data_minus_leak'] if prev else None
    res = {'part': '5b', 'INFO_post_hoc': {'A_EB_on_EE_model': A_EB, 'r_EB_vs_EE_model': r_EB, 'binned_EB_uK2': EB.tolist(), 'binned_EE_model_uK2': mEE.tolist(),
           'angle_from_EB_deg': float(np.degrees(np.arcsin(np.clip(2 * A_EB, -1, 1))) / 4), 'from_record': prev[0] if prev else None,
           'angle_from_TB_minus_leak_deg': float(np.degrees(np.arcsin(np.clip(dTB, -1, 1))) / 2) if dTB is not None else None,
           'note': 'EE - BB approximated by EE (BB << EE); a rotation predicts A_EB = (1/2) sin(4 alpha) and TB - leak = sin(2 alpha) TE'}}
    i = res['INFO_post_hoc']
    summary = (f"part 5b, INFO, post hoc: EB on the EE model, A_EB = {A_EB:+.4f} (r = {r_EB:.2f}), a polarization-angle rotation of {i['angle_from_EB_deg']:+.2f} deg if read as one; "
               f"TB minus the mask's leakage reads as {i['angle_from_TB_minus_leak_deg']:+.2f} deg" if i['angle_from_TB_minus_leak_deg'] is not None else f"part 5b, INFO: A_EB = {A_EB:+.4f}")
    record('P2-CMB-REDO', ['FEAT-01'], 'INFO', summary, res,
           inputs=[SRC / f for f in ('smica_Q_STOKES_nside2048_nest.npy', 'smica_U_STOKES_nside2048_nest.npy', 'smica_TMASK_nside2048_nest.npy', 'smica_PMASK_nside2048_nest.npy')] + [THEORY],
           limitations=['Post hoc and not pre-registered: a diagnostic of part 5\'s result, not a test.', 'No error bars; no foreground EB (dust has its own EB); SMICA only.'])


run('P2-CMB-REDO', ['FEAT-01'], {'2': main_part2, '3': main_part3, '4': main_part4, '5': main_part5, '5b': main_part5b, 'final': main_final}.get(os.environ.get('PART', ''), main_part1))
