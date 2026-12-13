"""Saturn's main rings, normal optical depth vs radius, from Cassini UVIS HSP stellar occultations (PDS Ring-Moon Systems
Node, COUVIS_8001; Colwell et al.). Base: beta Centauri, 2008 day 202 ingress (ring elevation 66.7 deg, 1 km bins).
Bins without data are filled from the other beta Cen profiles (2008-290 ingress, 2008-203 egress), then theta Carinae
(2013-141 ingress), at the same radius. Bins at or above the maximum detectable optical depth are lower limits: kept at
that limit and flagged. Values below the lowest detectable optical depth (0.01) are kept as measured (noise), clipped at 0."""
import sys, json, hashlib, numpy as np
D = sys.argv[1] if len(sys.argv) > 1 else '.'
FILES = ['UVIS_HSP_2008_202_BETCEN_I_TAU01KM', 'UVIS_HSP_2008_290_BETCEN_I_TAU01KM', 'UVIS_HSP_2008_203_BETCEN_E_TAU01KM',
         'UVIS_HSP_2013_141_THECAR_I_TAU01KM']
def load(name):
    d = np.genfromtxt('%s/%s.TAB' % (D, name), delimiter=',')
    return d[:, 0], d[:, 4], d[:, 5]
R0, R1 = 73267.0, 144890.0
grid = np.arange(R0, R1 + 0.5, 1.0)                     # 1 km
tau = np.full(grid.size, np.nan); tmax = np.full(grid.size, np.nan); src = np.full(grid.size, -1)
info = []
for k, name in enumerate(FILES):
    r, t, tm = load(name)
    sha = hashlib.sha256(open('%s/%s.TAB' % (D, name), 'rb').read()).hexdigest()
    ok = (t >= -0.5) & (t != -1) & (tm > 0)
    tt = np.interp(grid, r[ok], t[ok], left=np.nan, right=np.nan); mm = np.interp(grid, r[ok], tm[ok], left=np.nan, right=np.nan)
    # no interpolation across holes wider than 3 km in this profile
    rv = r[ok]; idx = np.searchsorted(rv, grid); idx = np.clip(idx, 1, len(rv) - 1)
    gap = (rv[idx] - rv[idx - 1]) > 3.0
    tt[gap] = np.nan; mm[gap] = np.nan
    fill = np.isnan(tau) & np.isfinite(tt)
    tau[fill] = tt[fill]; tmax[fill] = mm[fill]; src[fill] = k
    info.append(dict(file=name + '.TAB', sha256=sha, used_bins=int(fill.sum())))
sat = np.isfinite(tau) & np.isfinite(tmax) & (tau >= tmax)
tau = np.where(sat, tmax, tau)
tau = np.clip(tau, 0, None)
miss = np.isnan(tau)
res = dict(R0=R0, R1=R1, dr=1.0, n=int(grid.size), sources=info, saturated_bins=int(sat.sum()), missing_bins=int(miss.sum()),
           by_region={})
for nm, a, b in [('C', 74490, 91980), ('B', 91980, 117580), ('CassiniDiv', 117580, 122050), ('A', 122050, 136775), ('F', 140000, 140400)]:
    m = (grid >= a) & (grid < b)
    res['by_region'][nm] = dict(median=float(np.nanmedian(tau[m])), max=float(np.nanmax(tau[m])), saturated=float(sat[m].mean()),
                                missing=float(miss[m].mean()), from_base=float((src[m] == 0).mean()))
np.savez_compressed('tau_1km.npz', r=grid, tau=np.nan_to_num(tau, nan=0.0), sat=sat, miss=miss, src=src)
json.dump(res, open('tau_1km.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
