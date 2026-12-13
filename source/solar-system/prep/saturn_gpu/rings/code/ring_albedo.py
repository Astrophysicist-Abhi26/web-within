"""Per radius: the particles' single-scattering albedo w (per filter) and an effective phase-function exponent n, from the
lit-face pixels at low phase (Cassini ISS WAC, 6 Aug and 11 Sep 2016, phase ~16-25 deg) and high phase (25-26 Apr 2017,
~100-118 deg). Each pixel's w3 was solved with n = 3.301 (Dones et al. 1993); if the true exponent is n, then
w3(phase) = w c_n (pi - phase)^n / (c_3.301 (pi - phase)^3.301), so two phases give n and w per radius bin."""
import os, json, numpy as np
O = os.path.expanduser('~/web_within_tmp/saturn/rings/out/')
th = np.linspace(0, np.pi, 20001)
def cn(n): return 2 / np.trapezoid(th ** n * np.sin(th), th)
C0 = cn(3.301)
HI = np.load(O + ('ring_pixels_nav.npz' if os.path.exists(O + 'ring_pixels_nav.npz') else 'ring_pixels.npz')); LO = np.load(O + 'ring_pixels_lowphase.npz')
edges = np.arange(74000, 141001, 50.0); mid = 0.5 * (edges[1:] + edges[:-1])
def binstat(a, gmin=0.02):
    r, w, g, al = a[:, 0], a[:, 1], a[:, 3], a[:, 6]
    ok = np.isfinite(w) & (g > gmin) & (w > 0) & (w < 5)
    idx = np.digitize(r[ok], edges) - 1; W = w[ok]; AL = al[ok]
    med = np.full(mid.size, np.nan); mad = np.full(mid.size, np.nan); num = np.zeros(mid.size, int); alm = np.full(mid.size, np.nan)
    order = np.argsort(idx); idx, W, AL = idx[order], W[order], AL[order]
    bounds = np.searchsorted(idx, np.arange(mid.size + 1))
    for i in range(mid.size):
        s = W[bounds[i]:bounds[i + 1]]
        if s.size >= 20:
            med[i] = np.median(s); mad[i] = 1.4826 * np.median(np.abs(s - med[i])) / np.sqrt(s.size); num[i] = s.size
            alm[i] = np.median(AL[bounds[i]:bounds[i + 1]])
    return med, mad, num, alm
out = dict(r=mid)
for f in ('RED', 'GRN', 'BL1'):
    mh, eh, nh, ah = binstat(HI[f]); ml, el, nl, al = binstat(LO[f])
    out[f + '_hi'], out[f + '_hi_err'], out[f + '_hi_n'], out[f + '_hi_phase'] = mh, eh, nh, ah
    out[f + '_lo'], out[f + '_lo_err'], out[f + '_lo_n'], out[f + '_lo_phase'] = ml, el, nl, al
    x = np.log((np.pi - np.radians(al)) / (np.pi - np.radians(ah)))
    n = 3.301 + np.log(ml / mh) / x
    out[f + '_n'] = n
np.savez_compressed(O + 'ring_albedo_bins.npz', **out)
# summary by region
def reg(a, b):
    m = (mid >= a) & (mid < b); d = {}
    for f in ('RED', 'GRN', 'BL1'):
        d[f] = dict(w3_lo=float(np.nanmedian(out[f + '_lo'][m])), w3_hi=float(np.nanmedian(out[f + '_hi'][m])), n=float(np.nanmedian(out[f + '_n'][m])),
                    phase_lo=float(np.nanmedian(out[f + '_lo_phase'][m])), phase_hi=float(np.nanmedian(out[f + '_hi_phase'][m])),
                    cover_lo=float(np.isfinite(out[f + '_lo'][m]).mean()), cover_hi=float(np.isfinite(out[f + '_hi'][m]).mean()))
    return d
S = {nm: reg(a, b) for nm, a, b in [('C', 74490, 91980), ('B_inner', 92000, 99000), ('B_core', 99000, 115000), ('B_outer', 115000, 117580),
                                     ('CassiniDiv', 117580, 122050), ('A_inner', 122050, 133400), ('A_outer', 133800, 136775)]}
json.dump(S, open(O + 'ring_albedo_summary.json', 'w'), indent=1)
for k, v in S.items(): print(k, {f: {kk: round(vv, 3) for kk, vv in d.items()} for f, d in v.items()})
