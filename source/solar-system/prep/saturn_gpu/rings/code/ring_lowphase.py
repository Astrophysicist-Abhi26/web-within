"""ring pixels from the low-phase lit-face RGB frames of 6 Aug and 11 Sep 2016 (same method as ring_colour.py)"""
import sys, os, glob, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar, ring_colour as rc
RAW = os.path.expanduser('~/web_within_tmp/saturn/rings/raw/')
geom.load_kernels()
rows = {f: [] for f in ('RED', 'GRN', 'BL1', 'VIO')}
for f in sorted(glob.glob(RAW + 'W*_CALIB.IMG')):
    img, m = geom.read_calib(f)
    flt = m['filt'][1] if m['filt'][0] == 'CL1' else m['filt'][0]
    if flt not in rows: continue
    F = polar.Frame(f, m)
    lf = rc.ring_nav(F)
    if lf is not None: F = polar.Frame(f, m, dl=lf['dl'], ds=lf['ds'])
    P = rc.ring_pixels(F)
    mm = P['ok'] & (P['r'] > 74000) & (P['r'] < 141000) & np.isfinite(P['dr']) & (P['dr'] < 300) & (img > -0.01)
    r, mu, mu0, al, dr, IF = P['r'][mm], P['mu'][mm], P['mu0'][mm], P['alpha'][mm], P['dr'][mm], img[mm]
    s = 1 / mu + 1 / mu0; g_ = rc.G(r, s, dr); Pa = rc.C_PF * (np.pi - al) ** rc.N_PF
    w = 4 * IF * (mu + mu0) / (mu0 * Pa * np.maximum(g_, 1e-4))
    rows[flt].append(np.stack([r, w, IF, g_, mu, mu0, np.degrees(al), dr, np.full(r.size, F.et)], 1))
    print(os.path.basename(f), flt, m['mode'], 'nav', None if lf is None else (round(float(lf['dl']), 3), round(float(lf['ds']), 3), round(lf['corr0'], 3), round(lf['corr'], 3)), 'n', int(mm.sum()),
          'phase %.1f-%.1f mu %.2f mu0 %.2f dr %.0f-%.0f' % (np.degrees(al).min(), np.degrees(al).max(), np.median(mu), np.median(mu0), np.percentile(dr, 5), np.percentile(dr, 95)), flush=True)
np.savez_compressed(os.path.expanduser('~/web_within_tmp/saturn/rings/out/ring_pixels_lowphase.npz'), **{k: np.concatenate(v) for k, v in rows.items() if v})
