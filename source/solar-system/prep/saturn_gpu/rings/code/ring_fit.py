"""From the two-phase bins (ring_albedo.py) to the page's ring photometry: per filter the exponent n(r) and albedo w(r);
n smoothed by a 250-km running median (two phases give a noisy slope), both interpolated across bins without a solution
(gaps, where the optical depth is too small to solve: the value there hardly matters, little light comes from them),
w from the low-phase value with that n. Then natural colour (linear sRGB) from w at 463, 568, 647 nm, and one n per radius
(mean of the three filters) for the page."""
import sys, os, json, numpy as np
from scipy.ndimage import median_filter
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code'))
import natcol
O = os.path.expanduser('~/web_within_tmp/saturn/rings/out/')
B = np.load(O + 'ring_albedo_bins.npz'); r = B['r']
th = np.linspace(0, np.pi, 20001)
def cn(n): return 2 / np.trapezoid(th ** n * np.sin(th), th)
NG = np.linspace(0.5, 7, 131); CG = np.array([cn(x) for x in NG]); C0 = cn(3.301)
def fill(x):
    ok = np.isfinite(x)
    return np.interp(r, r[ok], x[ok])
res = {'r': r}; info = {}
for f in ('BL1', 'GRN', 'RED'):
    n = B[f + '_n'].copy(); lo, hi = B[f + '_lo'], B[f + '_hi']
    ok = np.isfinite(n) & (n > 0.5) & (n < 7) & (B[f + '_lo_n'] >= 50) & (B[f + '_hi_n'] >= 50)
    n[~ok] = np.nan
    n_s = median_filter(fill(n), size=5, mode='nearest')          # 5 x 50 km
    n_s = np.clip(n_s, 1.0, 6.0)
    al = np.radians(fill(B[f + '_lo_phase']))
    w = fill(lo) * C0 * (np.pi - al) ** 3.301 / (np.interp(n_s, NG, CG) * (np.pi - al) ** n_s)
    w = np.clip(w, 0.02, 2.0)              # an effective albedo: multiple scattering between particles is folded in, so it may exceed 1
    res['w_' + f] = w; res['n_' + f] = n_s
    info[f] = dict(n_solved_fraction=float(ok.mean()), n_median=float(np.median(n_s)), w_median=float(np.median(w)))
np.savez_compressed(O + 'ring_albedo_fit.npz', **res)
W = np.stack([res['w_BL1'], res['w_GRN'], res['w_RED']], -1)
rgb = np.clip(natcol.to_srgb_linear(W, [463.0, 568.0, 647.0]), 0.0, 2.0)
nn = (res['n_BL1'] + res['n_GRN'] + res['n_RED']) / 3
np.savez_compressed(O + 'ring_albedo.npz', r=r, w=rgb, n=nn)
for nm, a, b in [('C', 74490, 91980), ('B', 92000, 117580), ('CD', 117580, 122050), ('A', 122050, 136775)]:
    m = (r >= a) & (r < b)
    info[nm] = dict(rgb=[round(float(x), 3) for x in np.median(rgb[m], 0)], n=round(float(np.median(nn[m])), 2))
json.dump(info, open(O + 'ring_albedo_fit.json', 'w'), indent=1); print(json.dumps(info, indent=1))
