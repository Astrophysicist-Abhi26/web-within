"""Saturn's north polar region (55-90 N planetocentric) from Cassini ISS wide-angle images of 25-26 April 2017
(observation ISS_271SA_NPOLMOV001_VIMS: RED, GRN, BL1 frames, CISSCAL-calibrated I/F from the PDS Ring-Moon Systems Node),
map-projected with SPICE geometry (NAIF Cassini kernels), Minnaert-normalised (k fitted per filter from overlapping
frames), mosaicked (finest resolution wins, soft seams), and turned into natural colour (natcol.py)."""
import sys, os, glob, json, re, time, numpy as np, spiceypy as sp
from scipy.ndimage import map_coordinates, gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, natcol

A_EQ, C_POL = 60268.0, 54364.0
LAM = {'BL1': 463.0, 'GRN': 568.0, 'RED': 647.0, 'VIO': 420.0}     # WAC effective wavelengths, nm (ISS WAC catalogue)
RAW = os.path.expanduser('~/web_within_tmp/saturn/hex/raw/')

def frames():
    out = []
    for f in sorted(glob.glob(RAW + 'W*_CALIB.IMG')):
        img, m = geom.read_calib(f)
        out.append((f, m))
    return out

def triplets(fr):
    """RED, GRN, BL1 taken within 150 s of each other"""
    geom.load_kernels()
    t = [(sp.str2et(m['mid']), f, m) for f, m in fr]
    t.sort(); groups = []
    for i, (et, f, m) in enumerate(t):
        if m['filt'][1] != 'RED': continue
        g = {'RED': (f, m)}
        for et2, f2, m2 in t:
            if abs(et2 - et) < 150 and m2['filt'][1] in ('GRN', 'BL1', 'VIO'): g.setdefault(m2['filt'][1], (f2, m2))
        if all(k in g for k in ('RED', 'GRN', 'BL1')): groups.append((et, g))
    return groups

class Frame:
    def __init__(self, path, meta, dl=0.0, ds=0.0):
        geom.load_kernels()
        self.img, self.m = geom.read_calib(path)
        self.path = path
        frame, self.f, self.p, self.lc, self.sc = geom.camera(self.m)
        et = sp.str2et(self.m['mid']); self.et = et
        pos, lt = sp.spkpos('SATURN', et, 'J2000', 'LT+S', 'CASSINI')
        M_c2j = sp.pxform(frame, 'J2000', et); M_j2s = sp.pxform('J2000', 'IAU_SATURN', et - lt)
        self.o = -(M_j2s @ np.array(pos)); self.M_s2c = (M_j2s @ M_c2j).T
        self.sun = np.array(sp.spkpos('SUN', et - lt, 'IAU_SATURN', 'LT+S', 'SATURN')[0])
        self.dl, self.ds = dl, ds
        self.sm = gaussian_filter(self.img, 1.0)
    def project(self, lat, lon):
        phi, lam = np.radians(lat), np.radians(lon)
        cp, spp = np.cos(phi), np.sin(phi)
        r = 1.0 / np.sqrt(cp ** 2 / A_EQ ** 2 + spp ** 2 / C_POL ** 2)
        P = np.stack([r * cp * np.cos(lam), r * cp * np.sin(lam), r * spp], -1)
        n = P / np.array([A_EQ ** 2, A_EQ ** 2, C_POL ** 2]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        toC = self.o - P; dC = np.linalg.norm(toC, axis=-1); mu = (n * toC).sum(-1) / dC
        toS = self.sun - P; mu0 = (n * toS).sum(-1) / np.linalg.norm(toS, axis=-1)
        v = (P - self.o) @ self.M_s2c.T
        x, y = v[..., 0] / v[..., 2], v[..., 1] / v[..., 2]
        s = self.sc - self.ds - x * self.f / self.p; l = self.lc - self.dl - y * self.f / self.p
        ok = (v[..., 2] > 0) & (mu > 0) & (l >= 2) & (l <= self.m['nl'] - 3) & (s >= 2) & (s <= self.m['ns'] - 3)
        res = dC * self.p / self.f / np.maximum(mu, 1e-3)            # km per pixel along the foreshortened direction
        return l, s, mu, mu0, ok, res
    def sample(self, l, s, smooth=False):
        return map_coordinates(self.sm if smooth else self.img, [l, s], order=1, mode='nearest')

def fit_minnaert(groups, filt, lat, lon, max_dt=3 * 3600, nsamp=40000, seed=1):
    """k from pairs of frames of one filter that see the same places: log(IF_i/IF_j) + log(mu_i/mu_j) = k log(mu0_i mu_i / mu0_j mu_j)"""
    rng = np.random.default_rng(seed)
    pts = rng.integers(0, lat.size, nsamp); la, lo = lat.ravel()[pts], lon.ravel()[pts]
    F = [Frame(*g[filt]) for et, g in groups]
    P = [fr.project(la, lo) for fr in F]
    X, Y = [], []
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            if abs(F[i].et - F[j].et) > max_dt: continue
            li, si, mui, m0i, oki, _ = P[i]; lj, sj, muj, m0j, okj, _ = P[j]
            ok = oki & okj & (mui > 0.25) & (muj > 0.25) & (m0i > 0.2) & (m0j > 0.2)
            if ok.sum() < 200: continue
            a = F[i].sample(li[ok], si[ok], True); b = F[j].sample(lj[ok], sj[ok], True)
            g = (a > 0.01) & (b > 0.01)
            x = np.log(m0i[ok] * mui[ok]) - np.log(m0j[ok] * muj[ok]); y = np.log(a / b) + np.log(mui[ok] / muj[ok])
            X.append(x[g]); Y.append(y[g])
    X, Y = np.concatenate(X), np.concatenate(Y)
    k = (X * Y).sum() / (X * X).sum()
    # robust re-fit (drop 5% largest residuals: moving cloud features)
    r = np.abs(Y - k * X); keep = r < np.quantile(r, 0.95)
    k2 = (X[keep] * Y[keep]).sum() / (X[keep] * X[keep]).sum()
    # bootstrap uncertainty
    ks = []
    for b in range(100):
        ii = rng.integers(0, keep.sum(), keep.sum()); xx, yy = X[keep][ii], Y[keep][ii]
        ks.append((xx * yy).sum() / (xx * xx).sum())
    return dict(k=float(k2), k_all=float(k), k_sd=float(np.std(ks)), n=int(keep.sum()), x_range=[float(np.quantile(X, 0.02)), float(np.quantile(X, 0.98))])

def build_frames(groups):
    return [(et, g, {f: Frame(*g[f]) for f in ('RED', 'GRN', 'BL1')}) for et, g in groups]

def mosaic(FR, kk, lats, lons, t_ref, dt_cost=4.0, T=2.0, chunk=40):
    """for every map point: soft minimum of a cost (km/px, worse when the Sun is low, plus dt_cost km per hour from t_ref).
    lats (H,) and lons (W,) define the grid; processed in chunks of rows"""
    H, W = len(lats), len(lons)
    A = np.full((H, W, 3), np.nan, np.float32); BEST = np.full((H, W), np.inf, np.float32); share = {}
    for y0 in range(0, H, chunk):
        la = np.repeat(lats[y0:y0 + chunk, None], W, 1); lo = np.repeat(lons[None, :], la.shape[0], 0)
        best = np.full(la.shape, np.inf); cache = []
        for et, g, F in FR:
            pr = {f: F[f].project(la, lo) for f in F}
            ok = pr['RED'][4] & pr['GRN'][4] & pr['BL1'][4]
            mu, mu0, res = pr['RED'][2], pr['RED'][3], pr['RED'][5]
            ok &= (mu > 0.2) & (mu0 > 0.1)
            if not ok.any(): continue
            cost = np.where(ok, res * (1 + 2 * np.clip(0.3 - mu0, 0, None) / 0.3) + dt_cost * abs(et - t_ref) / 3600, np.inf)
            best = np.minimum(best, cost); cache.append((et, g, F, pr, cost))
        acc = np.zeros(la.shape + (3,)); wsum = np.zeros(la.shape)
        for et, g, F, pr, cost in cache:
            w = np.where(np.isfinite(cost), np.exp(-(cost - best) / T), 0.0); w[w < 1e-3] = 0
            m = w > 0
            if not m.any(): continue
            share[et] = share.get(et, 0.0) + float(w.sum())
            for c, f in enumerate(('BL1', 'GRN', 'RED')):
                l, s, mu, mu0, ok, res = pr[f]
                v = F[f].sample(l[m], s[m]) / (np.maximum(mu0[m], 1e-3) ** kk[f] * np.maximum(mu[m], 1e-3) ** (kk[f] - 1))
                acc[..., c][m] += w[m] * v
            wsum += w
        a = acc / np.maximum(wsum, 1e-12)[..., None]; a[wsum == 0] = np.nan
        A[y0:y0 + chunk] = a; BEST[y0:y0 + chunk] = best
    used = [dict(utc=sp.et2utc(et, 'ISOC', 0), frames={f: os.path.basename(g[f][0]) for f in ('RED', 'GRN', 'BL1')}, share=share[et])
            for et, g, F in FR if et in share]
    return A, BEST, used
