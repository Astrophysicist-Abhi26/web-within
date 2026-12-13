"""Second mosaic (the first showed frame-by-frame photometric seams): triplets within 1.6 h of 04:40 UTC 26 Apr 2017 only;
each pixel a weighted mean of the frames that see it, weights = (1/resolution)^2 x feathering toward the frame edges
(20 px) x exp(-|dt| / 0.5 h) x mu; then per-triplet, per-channel gains solved by least squares on the overlaps (log gains,
mean fixed to 0), applied, and the mean recomputed. Minnaert exponents as fitted (polar_meta.json)."""
import sys, os, json, time, numpy as np, spiceypy as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar
OUT = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
t0 = time.time()
geom.load_kernels()
mb = json.load(open(OUT + 'minnaert_bands.json')); kk = {f: mb[f]['k'] for f in ('RED', 'GRN', 'BL1')}   # per-frame latitude-band fits (minnaert_bands.py)
T_REF = sp.str2et('2017-04-26T04:40:00'); WIN = float(os.environ.get('WIN_H', '1.6')) * 3600; TAU = float(os.environ.get('TAU_H', '0.5')) * 3600
groups = [(et, g) for et, g in polar.triplets(polar.frames()) if abs(et - T_REF) <= WIN]
NAVJ = json.load(open(OUT + os.environ.get('NAVFILE', 'nav.json')))['frames']
def frame_nav(path, meta):
    v = NAVJ.get(os.path.basename(path)); return polar.Frame(path, meta, dl=v[0], ds=v[1]) if v else polar.Frame(path, meta)
FR = [(et, g, {f: frame_nav(*g[f]) for f in ('RED', 'GRN', 'BL1')}) for et, g in groups]
print('triplets', len(FR), 'frames with a navigation offset', sum(os.path.basename(g[f][0]) in NAVJ for et, g in groups for f in ('RED', 'GRN', 'BL1')), flush=True)
CH = ('BL1', 'GRN', 'RED')
def contrib(F, et, la, lo):
    """normalised albedo (3 ch) and weight for one triplet on a lat/lon grid"""
    pr = {f: F[f].project(la, lo) for f in CH}
    ok = pr['RED'][4] & pr['GRN'][4] & pr['BL1'][4]
    l, s, mu, mu0, _, res = pr['RED']
    ok &= (mu > 0.3) & (mu0 > 0.15)
    nl, ns = F['RED'].m['nl'], F['RED'].m['ns']
    edge = np.minimum(np.minimum(l, nl - 1 - l), np.minimum(s, ns - 1 - s))
    w = np.where(ok, (1.0 / res) ** 2 * np.clip(edge / 60.0, 0, 1) * np.exp(-abs(et - T_REF) / TAU) * mu, 0.0)
    v = np.zeros(la.shape + (3,))
    m = w > 0
    for c, f in enumerate(CH):
        L, S, MU, MU0 = pr[f][0], pr[f][1], pr[f][2], pr[f][3]
        v[..., c][m] = F[f].sample(L[m], S[m]) / (np.maximum(MU0[m], 1e-3) ** kk[f] * np.maximum(MU[m], 1e-3) ** (kk[f] - 1))
    return v, w
# 1) gains on a coarse grid
cl = np.arange(62, 90, 0.1); co = np.arange(0, 360, 0.5)
LA, LO = np.meshgrid(cl, co, indexing='ij')
V, Wt = [], []
for et, g, F in FR:
    v, w = contrib(F, et, LA, LO); V.append(v); Wt.append(w)
n = len(FR); rows, rhs = [], []
for i in range(n):
    for j in range(i + 1, n):
        m = (Wt[i] > 0) & (Wt[j] > 0)
        if m.sum() < 300: continue
        for c in range(3):
            a, b = V[i][..., c][m], V[j][..., c][m]; ok = (a > 0.02) & (b > 0.02)
            if ok.sum() < 300: continue
            rows.append((i, j, c, int(ok.sum()))); rhs.append(np.median(np.log(a[ok] / b[ok])))
G = np.zeros((n, 3))
for c in range(3):
    idx = [k for k, r in enumerate(rows) if r[2] == c]
    A = np.zeros((len(idx) + 1, n)); y = np.zeros(len(idx) + 1)
    for q, k in enumerate(idx):
        i, j, _, cnt = rows[k]; wq = np.sqrt(cnt)
        A[q, i] = wq; A[q, j] = -wq; y[q] = wq * rhs[k]          # log a_i - log a_j = g_i - g_j (g: the frame's excess)
    A[-1, :] = 1.0; y[-1] = 0.0
    G[:, c] = np.linalg.lstsq(A, y, rcond=None)[0]
gain = np.exp(-G)                                            # multiply each triplet by this
print('log gains: median |g| %.3f, max |g| %.3f' % (np.median(np.abs(G)), np.abs(G).max()), flush=True)
# 2) full-resolution mosaic
lats = np.arange(55 + 0.0125, 90, 0.025); lons = np.arange(0.025, 360, 0.05)
H, Wd = len(lats), len(lons)
A = np.full((H, Wd, 3), np.nan, np.float32)
for y0 in range(0, H, 50):
    la = np.repeat(lats[y0:y0 + 50, None], Wd, 1); lo = np.repeat(lons[None, :], la.shape[0], 0)
    acc = np.zeros(la.shape + (3,)); ws = np.zeros(la.shape)
    for k, (et, g, F) in enumerate(FR):
        v, w = contrib(F, et, la, lo)
        if not (w > 0).any(): continue
        acc += w[..., None] * v * gain[k][None, None, :]; ws += w
    a = acc / np.maximum(ws, 1e-30)[..., None]; a[ws == 0] = np.nan
    A[y0:y0 + 50] = a
np.save(OUT + os.environ.get('NAME', 'polar2') + '_A.npy', A)
json.dump(dict(k=kk, lats=[float(lats[0]), float(lats[-1]), 0.025], lons=[float(lons[0]), float(lons[-1]), 0.05], t_ref='2017-04-26T04:40:00',
               window_h=WIN / 3600, tau_h=TAU / 3600, triplets=[dict(utc=sp.et2utc(et, 'ISOC', 0), frames={f: os.path.basename(g[f][0]) for f in CH}, log_gain=[float(x) for x in G[k]]) for k, (et, g, F) in enumerate(FR)],
               minutes=(time.time() - t0) / 60), open(OUT + os.environ.get('NAME', 'polar2') + '_meta.json', 'w'), indent=1)
print('done %.1f min, valid %.3f' % ((time.time() - t0) / 60, np.isfinite(A[..., 0]).mean()))
