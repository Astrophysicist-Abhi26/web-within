"""Minnaert exponent per filter from each frame's own spread of illumination and viewing angles along latitude circles
(72-86 N, 1-deg bands): y = log(I/F) + log(mu) = log B + k log(mu0 mu), slope per band per frame, median over all.
(The pairwise fit of polar.fit_minnaert had a lever arm of only -0.37..0.14 in log(mu0 mu); a wide-angle frame near the pole
spans ~0.25-0.6 in mu0 along one circle.) Assumes each 1-deg band is uniform in longitude apart from the hexagon's 2 %."""
import sys, os, json, numpy as np, spiceypy as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar
geom.load_kernels()
T_REF = sp.str2et('2017-04-26T04:40:00')
groups = [(et, g) for et, g in polar.triplets(polar.frames()) if abs(et - T_REF) <= 3.2 * 3600]
out = {}
for f in ('RED', 'GRN', 'BL1'):
    ks = []; spans = []
    for et, g in groups:
        img, m = geom.read_calib(g[f][0]); G = geom.geometry(m)
        mu0 = np.cos(np.radians(G['inc'])); mu = np.cos(np.radians(G['emi']))
        ok = G['hit'] & (mu0 > 0.15) & (mu > 0.3) & (img > 0.01)
        for a in np.arange(72, 86, 1.0):
            s = ok & (G['lat'] >= a) & (G['lat'] < a + 1)
            if s.sum() < 400: continue
            x = np.log(mu0[s] * mu[s]); y = np.log(img[s]) + np.log(mu[s])
            if np.ptp(x) < 0.4: continue
            A = np.vstack([x, np.ones_like(x)]).T; k, b = np.linalg.lstsq(A, y, rcond=None)[0]
            ks.append(k); spans.append(float(np.ptp(x)))
    ks = np.array(ks)
    out[f] = dict(k=float(np.median(ks)), k_iqr=[float(np.percentile(ks, 25)), float(np.percentile(ks, 75))], fits=int(ks.size), lever_median=float(np.median(spans)))
    print(f, out[f], flush=True)
json.dump(out, open(os.path.expanduser('~/web_within_tmp/saturn/hex/out/minnaert_bands.json'), 'w'), indent=1)
