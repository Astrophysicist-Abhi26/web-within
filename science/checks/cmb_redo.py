"""P2-CMB-REDO (task FEAT-01, D16): the CMB page's redo, tested as FEAT-01 amendment 3 (and later amendments) fixed
before the code. This first part: R1 (the temperature tiles against the source maps, decoded with PIL) and R3 (the
inpainted version confined to Planck's inpainting mask), with the inpainted map's transfer relative to the measured one
as INFO. The page-side tests (R2, R4, R7, M2) and the polarization and panel tests (R5, R6, R8, R9) follow in later runs.

Inputs: CW_CMB_DERIVED (the Nside 2048 SMICA arrays, extracted on the Mac) and CW_CMB_TILES (build_tiles.py's output)."""
import json, os, pathlib, sys
import numpy as np
from PIL import Image
from common import REPO, record, run

sys.path.insert(0, str(REPO / 'source' / 'cmb'))
from healpix_nest import xyf2pix
import sht

SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', REPO.parent / 'data' / 'CMB' / 'derived'))
TILES = pathlib.Path(os.environ.get('CW_CMB_TILES', '/home/claude/cmb_tiles')) / 't'
PRE = REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'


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
                        p = TILES / v / str(N) / f'{f}_{tx}_{ty}.png'
                        if not p.exists(): continue
                        a = np.array(Image.open(p)).astype(np.float64) * 0.1 - 3276.8
                        r = ref[v][pix]; clip = (r < -3276.8) | (r > 65535 * 0.1 - 3276.8)
                        clipped_in_tmask += int((clip & (tmN[pix] == 1)).sum())
                        mx[v] = max(mx[v], float(np.abs(a - r)[~clip].max())); n[v] += 1
        r1[N] = {'tiles_checked': n, 'max_abs_diff_uK': mx, 'clipped_pixels_where_TMASK_1': clipped_in_tmask}
    res['R1_tiles'] = r1
    res['R1_pass'] = all(v['clipped_pixels_where_TMASK_1'] == 0 and max(v['max_abs_diff_uK'].values()) <= 0.05 + 1e-9 for v in r1.values())
    res['R3_inpainted_tiles_listed_wrongly'] = wrong_inp
    res['R3_pass'] = res['R3_source']['max_abs_diff_uK_where_TMASKINP_1'] <= 0.05 and wrong_inp == 0
    return res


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


def main():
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


run('P2-CMB-REDO', ['FEAT-01'], main)
