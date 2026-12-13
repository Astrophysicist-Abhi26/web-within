"""Ring particle albedo and colour vs radius from the same Cassini ISS WAC frames (25-26 Apr 2017, RED/GRN/BL1, CISSCAL I/F):
pixels on the lit face of the rings beyond Saturn's limb. For each pixel the classical single-scattering relation for a
many-particle-thick layer (Chandrasekhar 1960; Cuzzi et al. 1984; Dones et al. 1993),
    I/F = (w P(a) / 4) mu0/(mu+mu0) [1 - exp(-tau (1/mu + 1/mu0))],
is solved for w, the single-scattering albedo, with tau the measured UVIS profile averaged over the pixel's radial footprint
and P(a) = c_n (pi - a)^n, n = 3.301, c_n = 0.130 (Dones et al. 1993, Voyager A-ring phase function, like Callisto's).
w is the 'effective' albedo of this relation at this geometry (multiple scattering folded in)."""
import sys, os, json, numpy as np, spiceypy as sp
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code'))
import geom, polar, natcol
from scipy.ndimage import map_coordinates
A_EQ, C_POL = 60268.0, 54364.0
N_PF, C_PF = 3.301, 0.130
T = np.load(os.path.expanduser('~/web_within_tmp/saturn/rings/out/tau_1km.npz')); TR, TT = T['r'], T['tau']

def ring_pixels(F):
    """ring-plane intersection of every pixel ray that misses the planet; geometry at the ring point"""
    nl, ns = F.m['nl'], F.m['ns']
    L, S = np.meshgrid(np.arange(nl, dtype=float), np.arange(ns, dtype=float), indexing='ij')
    x = -(S - F.sc + F.ds) * F.p / F.f; y = -(L - F.lc + F.dl) * F.p / F.f
    v = np.stack([x, y, np.ones_like(x)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    d = v @ F.M_s2c                                       # camera -> body frame (M_s2c is body->camera)
    o = F.o
    oo = o / np.array([A_EQ, A_EQ, C_POL]); dd = d / np.array([A_EQ, A_EQ, C_POL])
    a = (dd * dd).sum(-1); b = 2 * (dd * oo).sum(-1); c = (oo * oo).sum() - 1
    hit = b * b - 4 * a * c > 0
    t = -o[2] / d[..., 2]
    Q = o + d * t[..., None]
    r = np.hypot(Q[..., 0], Q[..., 1])
    ok = (~hit) & (t > 0)
    sun = F.sun; Ls = sun - Q; Ls /= np.linalg.norm(Ls, axis=-1, keepdims=True)
    mu = np.abs(d[..., 2]); mu0 = np.abs(Ls[..., 2])
    lit_face = np.sign(sun[2]) == np.sign(o[2])
    cosph = (Ls * (-d)).sum(-1); alpha = np.arccos(np.clip(cosph, -1, 1))
    # planet's shadow: does the ray from Q toward the Sun hit the ellipsoid?
    qq = Q / np.array([A_EQ, A_EQ, C_POL]); ll = Ls / np.array([A_EQ, A_EQ, C_POL])
    a2 = (ll * ll).sum(-1); b2 = 2 * (ll * qq).sum(-1); c2 = (qq * qq).sum(-1) - 1
    disc = b2 * b2 - 4 * a2 * c2
    shadow = (disc > 0) & ((-b2 - np.sqrt(np.maximum(disc, 0))) > 0)
    # distance to the planet's limb in pixels (avoid the limb's glare): dilate the planet mask
    from scipy.ndimage import distance_transform_edt
    dist = distance_transform_edt(~hit)
    dr = np.hypot(*np.gradient(np.where(ok, r, np.nan)))
    return dict(r=r, mu=mu, mu0=mu0, alpha=alpha, ok=ok & ~shadow & (dist > 4) & lit_face, dr=dr)

def G(r, s, dr):
    """<1 - exp(-tau s)> over [r - dr/2, r + dr/2] (the measured 1-km profile)"""
    out = np.empty_like(r)
    qs = np.quantile(s, np.linspace(0, 1, 25)); lev = np.clip(np.searchsorted(qs, s), 0, 24)
    for k in np.unique(lev):
        m = lev == k; sv = np.median(s[m])
        f = 1 - np.exp(-TT * sv); cf = np.concatenate([[0], np.cumsum(f)])
        a = np.interp(r[m] - dr[m] / 2, TR - 0.5, cf[:-1]); b = np.interp(r[m] + dr[m] / 2, TR - 0.5, cf[:-1])
        out[m] = (b - a) / np.maximum(dr[m], 1.0)
    return out

NAV = os.environ.get('NAV', '1') == '1'; NAVLOG = []
def run():
    geom.load_kernels()
    groups = polar.triplets(polar.frames())
    rows = {f: [] for f in ('RED', 'GRN', 'BL1')}
    for et, g in groups:
        for f in ('RED', 'GRN', 'BL1'):
            F = polar.Frame(*g[f]); nav = ring_nav(F) if NAV else None
            if nav is not None and nav['corr'] > nav['corr0']: F = polar.Frame(*g[f], dl=nav['dl'], ds=nav['ds']); NAVLOG.append((os.path.basename(g[f][0]), nav['dl'], nav['ds'], nav['corr0'], nav['corr']))
            P = ring_pixels(F)
            m = P['ok'] & (P['r'] > 74000) & (P['r'] < 141000) & np.isfinite(P['dr']) & (P['dr'] < 200) & (F.img > -0.01)
            if m.sum() < 50: continue
            r, mu, mu0, al, dr, IF = P['r'][m], P['mu'][m], P['mu0'][m], P['alpha'][m], P['dr'][m], F.img[m]
            s = 1 / mu + 1 / mu0
            g_ = G(r, s, dr)
            Pa = C_PF * (np.pi - al) ** N_PF
            w = 4 * IF * (mu + mu0) / (mu0 * Pa * np.maximum(g_, 1e-4))
            rows[f].append(np.stack([r, w, IF, g_, mu, mu0, np.degrees(al), dr, np.full(r.size, et)], 1))
    out = {}
    for f in rows:
        a = np.concatenate(rows[f]); out[f] = a
        print(f, a.shape, 'phase %.1f-%.1f' % (a[:, 6].min(), a[:, 6].max()), 'mu %.2f-%.2f' % (a[:, 4].min(), a[:, 4].max()),
              'mu0 %.2f-%.2f' % (a[:, 5].min(), a[:, 5].max()), 'dr %.0f-%.0f' % (np.percentile(a[:, 7], 5), np.percentile(a[:, 7], 95)), flush=True)
    np.savez_compressed(os.path.expanduser('~/web_within_tmp/saturn/rings/out/ring_pixels%s.npz' % ('_nav' if NAV else '')), **out)
    import json; json.dump(NAVLOG, open(os.path.expanduser('~/web_within_tmp/saturn/rings/out/ring_nav_2017.json'), 'w'))


def ring_nav(F, search=8.0, step=0.5, fine=0.125):
    """pointing correction (dl, ds) in pixels from the rings themselves: the offset that best correlates the image with the
    radial structure of the measured optical depth, 1 - exp(-tau s) smoothed to the pixel footprint. Small offsets are
    treated as translations of the radius map."""
    from scipy.ndimage import map_coordinates, shift as nd_shift
    P = ring_pixels(F)
    r0, ok0 = P['r'], P['ok'] & (P['r'] > 74000) & (P['r'] < 137500)
    if ok0.sum() < 2000: return None
    s = np.median(1 / P['mu'][ok0] + 1 / P['mu0'][ok0]); dr = np.nanmedian(P['dr'][ok0])
    f = 1 - np.exp(-TT * s); k = max(int(round(dr)), 1)
    fs = np.convolve(f, np.ones(k) / k, mode='same')
    img = F.img
    L, S = np.nonzero(ok0)
    obs = img[L, S]; obs = (obs - obs.mean()) / obs.std()
    def score(dl, ds):
        rr = map_coordinates(r0, [L + dl, S + ds], order=1, mode="nearest")   # = the radius map of Frame(dl, ds)
        pred = np.interp(rr, TR, fs); pred = (pred - pred.mean()) / (pred.std() + 1e-9)
        return float((pred * obs).mean())
    best = (-9, 0, 0)
    for dl in np.arange(-search, search + 1e-9, step):
        for ds in np.arange(-search, search + 1e-9, step):
            sc = score(dl, ds)
            if sc > best[0]: best = (sc, dl, ds)
    b0 = best
    for dl in np.arange(b0[1] - step, b0[1] + step + 1e-9, fine):
        for ds in np.arange(b0[2] - step, b0[2] + step + 1e-9, fine):
            sc = score(dl, ds)
            if sc > best[0]: best = (sc, dl, ds)
    return dict(dl=best[1], ds=best[2], corr=best[0], corr0=score(0.0, 0.0), n=int(ok0.sum()))

if __name__ == '__main__':
    run()
