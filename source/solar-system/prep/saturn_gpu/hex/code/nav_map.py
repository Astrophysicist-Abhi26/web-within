"""Re-navigation of the polar frames (W6-SAT amendment 4): each frame's pointing offset (dl, ds) in pixels is the one that
best correlates the frame (high-passed in image space, Minnaert-normalised) with a reference mosaic (high-passed in map
space) over 70-88 N, searching +-6 px; the reference is the mosaic built with SPICE pointing (polar4). The mean offset over
all frames is then removed (SPICE's absolute pointing is kept on average: only the frame-to-frame scatter is corrected).
Output nav.json {frame: [dl, ds, corr0, corr]}.
N1 (amendment 4): REF=polar5 APPLY=nav.json NAVOUT=nav_N1.json measures the frames, with their offsets applied, against the
mosaic built with them."""
import sys, os, json, numpy as np, spiceypy as sp
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar
OUT = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
REF = os.environ.get('REF', 'polar4')
APPLY = json.load(open(OUT + os.environ['APPLY']))['frames'] if os.environ.get('APPLY') else {}
A = np.load(OUT + REF + '_A.npy'); meta = json.load(open(OUT + REF + '_meta.json'))
la0, la1, dla = meta['lats']; lo0, lo1, dlo = meta['lons']; kk = meta['k']
lats = la0 + dla * np.arange(A.shape[0]); lons = lo0 + dlo * np.arange(A.shape[1])
CH = {'BL1': 0, 'GRN': 1, 'RED': 2}
sel = (lats >= 70) & (lats <= 88)
HP = {}
for f, c in CH.items():
    a = A[..., c].astype(float); m = np.isfinite(a); a0 = np.where(m, a, np.nanmean(a))
    hp = a0 - gaussian_filter(a0, (8, 4)); hp[~m] = np.nan; HP[f] = hp
geom.load_kernels()
T_REF = sp.str2et(meta['t_ref']); WIN = meta['window_h'] * 3600
groups = [(et, g) for et, g in polar.triplets(polar.frames()) if abs(et - T_REF) <= WIN]
rows = np.nonzero(sel)[0][::4]; cols = np.arange(A.shape[1])[::4]
LA = lats[rows][:, None].repeat(cols.size, 1); LO = lons[cols][None, :].repeat(rows.size, 0)
def nav_one(job):
    et, g, f = job
    if True:
        v0 = APPLY.get(os.path.basename(g[f][0]))
        F = polar.Frame(*g[f], dl=v0[0], ds=v0[1]) if v0 else polar.Frame(*g[f]); l, s, mu, mu0, ok, _ = F.project(LA, LO)
        ok &= (mu > 0.3) & (mu0 > 0.15)
        ref = HP[f][rows][:, cols]
        ok &= np.isfinite(ref)
        if ok.sum() < 2000: return None
        img_hp = F.img - gaussian_filter(F.img, 4.0)
        norm = 1.0 / (np.maximum(mu0[ok], 1e-3) ** kk[f] * np.maximum(mu[ok], 1e-3) ** (kk[f] - 1))
        L, S, R = l[ok], s[ok], ref[ok]; R = (R - R.mean()) / R.std()
        def score(dl, ds):
            v = map_coordinates(img_hp, [L - dl, S - ds], order=1, mode='nearest') * norm
            v = (v - v.mean()) / (v.std() + 1e-12); return float((v * R).mean())
        best = (-9, 0.0, 0.0)
        for dl in np.arange(-6, 6.01, 1.0):
            for ds in np.arange(-6, 6.01, 1.0):
                sc = score(dl, ds)
                if sc > best[0]: best = (sc, dl, ds)
        b0 = best
        for dl in np.arange(b0[1] - 1.0, b0[1] + 1.001, 0.25):
            for ds in np.arange(b0[2] - 1.0, b0[2] + 1.001, 0.25):
                sc = score(dl, ds)
                if sc > best[0]: best = (sc, dl, ds)
        # Frame(dl, ds) samples the image at (l - dl, s - ds) for a given place: the same offsets apply
        r = [float(best[1]), float(best[2]), score(0.0, 0.0), float(best[0])]
        print(os.path.basename(g[f][0]), f, r, flush=True)
        return os.path.basename(g[f][0]), r
from multiprocessing import Pool
with Pool(3) as pool: out = pool.map(nav_one, [(et, g, f) for et, g in groups for f in CH])
res = {k: v for k, v in [o for o in out if o]}
off = np.array([v[:2] for v in res.values()]); mean = off.mean(0)
for k in res: res[k][0] -= float(mean[0]); res[k][1] -= float(mean[1])
json.dump(dict(reference=REF, mean_removed=[float(mean[0]), float(mean[1])], frames=res), open(OUT + os.environ.get('NAVOUT', 'nav.json'), 'w'), indent=1)
m = np.hypot(*(off - mean).T); print('frames %d; offsets after removing the mean (%.2f, %.2f): median %.2f px, p95 %.2f' % (len(res), mean[0], mean[1], np.median(m), np.percentile(m, 95)))
