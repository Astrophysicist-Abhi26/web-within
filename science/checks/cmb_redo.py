"""P2-CMB-REDO (task FEAT-01, D16): the CMB page's redo, tested as FEAT-01 amendments 3-5 fixed before the code.
Part 1 (first run, FAIL): R1 and R3 offline. Part 2 (PART=2): R1 on the rebuilt tiles (each version whole, amendment 4),
R2 (the page's read-back at pixel centres, headless Chromium), R3b, R4 (Planck's colour table) and M2 again on both
versions. The polarization and panel tests (R5-R9) follow in later parts.

Inputs: CW_CMB_DERIVED (the Nside 2048 SMICA arrays, extracted on the Mac) and CW_CMB_TILES (build_tiles.py's output).
Since 13 Dec 2026 (after part 2's fourth run) each PNG holds 2 x 2 tiles: an artifact version holds at most 512 files and
the single tiles were 1,248. R1 and R2 are re-run on the packed files; the tests and limits are unchanged."""
import functools, json, os, pathlib, sys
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


run('P2-CMB-REDO', ['FEAT-01'], {'2': main_part2, '3': main_part3}.get(os.environ.get('PART', ''), main_part1))
