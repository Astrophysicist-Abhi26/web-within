"""Post-hoc (after S1 FAIL): is the limb-fit offset a pointing error or the height of the visible limb above the 1-bar
ellipsoid? Fit (h, dl, ds): the limb of the ellipsoid inflated by h km, translated by (dl, ds) px."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
def one(row):
    import geom, spiceypy as sp
    from scipy.ndimage import map_coordinates
    f = os.path.expanduser('~/web_within_tmp/saturn/hex/raw/' + row['file'])
    img, m = geom.read_calib(f)
    geom.load_kernels()
    R0 = sp.bodvrd('SATURN', 'RADII', 3)[1].copy()
    best = None; table = []
    for h in (0, 50, 100, 150, 200, 250, 300, 400):
        sp.pdpool('BODY699_RADII', [R0[0] + h, R0[1] + h, R0[2] + h])
        g = geom.geometry(m, sub=4)
        cov = g['cover']; inc4 = g['inc'].reshape(m['nl'], 4, m['ns'], 4)
        with np.errstate(all='ignore'): lit = np.nanmin(inc4, axis=(1, 3)) < 80
        edge = (cov > 0.05) & (cov < 0.95) & lit
        gy, gx = np.gradient(cov); nrm = np.hypot(gx, gy) + 1e-9
        ys, xs = np.nonzero(edge)
        if len(ys) < 50: continue
        ux, uy = -gx[ys, xs] / nrm[ys, xs], -gy[ys, xs] / nrm[ys, xs]
        for dl in np.arange(-6, 6.01, 0.25):
            for ds in np.arange(-6, 6.01, 0.25):
                a = map_coordinates(img, [ys + dl - uy, xs + ds - ux], order=1, mode='nearest'); b = map_coordinates(img, [ys + dl + uy, xs + ds + ux], order=1, mode='nearest')
                sc = float(np.mean(a - b))
                if best is None or sc > best[0]: best = (sc, h, float(dl), float(ds))
        table.append(h)
    sp.pdpool('BODY699_RADII', list(R0))
    return dict(file=row['file'], s1_dl=row['dl'], s1_ds=row['ds'], h=best[1], dl=best[2], ds=best[3], score=best[0]) if best else None
if __name__ == '__main__':
    d = json.load(open(os.path.expanduser('~/web_within_tmp/saturn/hex/out/check_s1.json')))
    rows = [r for r in d['rows'] if r.get('n', 0) >= 200]
    with Pool(3) as p: res = [x for x in p.map(one, rows) if x]
    json.dump(res, open(os.path.expanduser('~/web_within_tmp/saturn/hex/out/limb_h.json'), 'w'), indent=1)
    hs = np.array([r['h'] for r in res]); off = np.array([np.hypot(r['dl'], r['ds']) for r in res]); off0 = np.array([np.hypot(r['s1_dl'], r['s1_ds']) for r in res])
    print('frames', len(res), 'h median %.0f km (IQR %.0f-%.0f)' % (np.median(hs), np.percentile(hs, 25), np.percentile(hs, 75)),
          'offset with h: median %.2f px p95 %.2f' % (np.median(off), np.percentile(off, 95)), 'S1 offsets: median %.2f p95 %.2f' % (np.median(off0), np.percentile(off0, 95)))
