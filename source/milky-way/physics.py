"""The Milky Way's mass model and orbital frequencies for the page.

Mass model: McMillan (2017, MNRAS 465, 76), best-fitting model (Table 3):
  bulge  rho = rho0 / (1 + r'/r0)^alpha * exp(-(r'/rcut)^2),  r' = sqrt(R^2 + (z/q)^2)
  stellar discs  rho = Sigma0 / (2 zd) * exp(-|z|/zd - R/Rd)                 (thin, thick)
  gas discs      rho = Sigma0 / (4 zd) * exp(-Rm/R - R/Rd) * sech^2(z / 2zd)  (HI, H2)
  NFW halo       rho = rho0h / (x (1 + x)^2),  x = r / rh
Radial force in the plane: the discs by Hankel transforms (Binney & Tremaine 2008, eqs. 2.170-2.171; Freeman's eq. 2.165 as a
check), the flattened bulge by eq. 2.132 (densities stratified on similar spheroids), the NFW halo analytically. Then:
  v_c^2 = R dPhi/dR                       (2.165 for a pure exponential disc, used as a check)
  Omega^2 = v_c^2 / R^2                   (3.79c)
  kappa^2 = R dOmega^2/dR + 4 Omega^2     (3.80)
  nu^2 = d^2Phi/dz^2 = 4 pi G rho(R, 0) - (1/R) d(v_c^2)/dR   (Poisson's equation in the plane, 2.3 cylindrical)
  Oort A = -R/2 dOmega/dR, B = A - Omega (3.83); sigma_phi^2 / sigma_R^2 = kappa^2 / (4 Omega^2) (3.100)
Writes model.json (tables on R = 0..30 kpc) for the page."""
import numpy as np, json, os
from scipy import special
# the frame constants (R0) come from the one constants file (decision D3, 3 Dec 2026); the halo from fit_halo.py when it
# has been run (decision D2: refit to the pre-registered targets in science/prereg/W4-02_refit.json)
_HERE = os.path.dirname(os.path.abspath(globals().get('__file__', '/home/claude/galaxy/physics.py')))
def _first(*paths):
    for q in paths:
        if os.path.exists(q): return q
    raise FileNotFoundError(paths)
CONST = json.load(open(_first(os.environ.get('CW_CONSTANTS', '/nonexistent'), os.path.join(_HERE, '..', 'constants', 'galactic.json'), '/home/claude/constants/galactic.json')))
_HFIT = os.path.join(_HERE, 'halo_fit.json')
HALO_FIT = json.load(open(_HFIT)) if os.path.exists(_HFIT) and os.environ.get('MW_HALO') != 'mcmillan2017' else None
G = 4.30091e-6                     # kpc (km/s)^2 / Msun
KMS_KPC_PER_MYR = 1.0227e-3        # 1 km/s/kpc in rad/Myr
P = dict(
    bulge=dict(rho0=98.4e9, r0=0.075, rcut=2.1, alpha=1.8, q=0.5),               # Msun/kpc^3, kpc
    thin=dict(S0=896e6, Rd=2.50, zd=0.300), thick=dict(S0=183e6, Rd=3.02, zd=0.900),
    HI=dict(S0=53.1e6, Rd=7.0, Rm=4.0, zd=0.085), H2=dict(S0=2180e6, Rd=1.5, Rm=12.0, zd=0.045),
    halo=dict(rho0=8.54e6, rh=19.6), R0=8.21, v0=233.1)            # McMillan (2017) as published (his R0 = 8.21 kpc)
if HALO_FIT:                                   # the refit halo and the project's R0 (D2, D3)
    P['halo'] = dict(rho0=HALO_FIT['halo']['rho0'], rh=HALO_FIT['halo']['rh']); P['R0'] = CONST['R0_kpc']; P['v0'] = None
    P['fit'] = dict(prereg='science/prereg/W4-02_refit.json', file='halo_fit.json', chi2=HALO_FIT['chi2'])
elif os.environ.get('MW_HALO') != 'mcmillan2017':
    P['R0'] = CONST['R0_kpc']; P['v0'] = None

def rho_bulge(R, z):
    b = P['bulge']; rp = np.sqrt(R * R + (z / b['q']) ** 2)
    return b['rho0'] / (1 + rp / b['r0']) ** b['alpha'] * np.exp(-(rp / b['rcut']) ** 2)
def rho_star(R, z, c): return c['S0'] / (2 * c['zd']) * np.exp(-np.abs(z) / c['zd'] - R / c['Rd'])
def rho_gas(R, z, c): return c['S0'] / (4 * c['zd']) * np.exp(-c['Rm'] / np.maximum(R, 1e-3) - R / c['Rd']) / np.cosh(z / (2 * c['zd'])) ** 2

# --- the radial force in the plane, component by component
Rt = np.arange(0.02, 30.0001, 0.02)
k = np.concatenate([np.linspace(1e-4, 2, 4000, endpoint=False), np.geomspace(2, 4000, 6000)])    # wavenumbers (1/kpc)
dk = np.gradient(k)
def vc2_disc_hankel(Sig_k, vert):
    """thick axisymmetric disc: g_R(R, 0) = -2 pi G int dk k J1(kR) S(k) V(k), S the Hankel transform of Sigma(R),
    V(k) = int rho(z)/Sigma e^{-k|z|} dz (Binney & Tremaine 2008, section 2.6.2, eqs. 2.170-2.171)"""
    out = np.zeros_like(Rt)
    for i in range(0, len(Rt), 100):
        J1 = special.j1(np.outer(Rt[i:i + 100], k))
        out[i:i + 100] = 2 * np.pi * G * Rt[i:i + 100] * (J1 * (k * Sig_k * vert * dk)[None, :]).sum(1)
    return out
vc2 = {}
for name in ('thin', 'thick'):
    c = P[name]
    Sk = c['S0'] * c['Rd'] ** 2 / (1 + (k * c['Rd']) ** 2) ** 1.5      # exponential disc, B&T eq. 2.165 derivation
    vc2[name] = vc2_disc_hankel(Sk, 1 / (1 + k * c['zd']))             # exponential vertical profile
Rg = np.linspace(1e-3, 80, 16000); dRg = Rg[1] - Rg[0]
zz = np.linspace(-1.5, 1.5, 3001); dzz = zz[1] - zz[0]
for name in ('HI', 'H2'):
    c = P[name]; Sig = c['S0'] * np.exp(-c['Rm'] / Rg - Rg / c['Rd'])
    Sk = np.array([(Sig * special.j0(kk * Rg) * Rg).sum() * dRg for kk in k])
    prof = 1 / np.cosh(zz / (2 * c['zd'])) ** 2; prof /= prof.sum() * dzz
    vert = np.array([(prof * np.exp(-kk * np.abs(zz))).sum() * dzz for kk in k])
    vc2[name] = vc2_disc_hankel(Sk, vert)
# the flattened bulge: a density stratified on similar spheroids, B&T eq. 2.132
b = P['bulge']; e = np.sqrt(1 - b['q'] ** 2)
def rho_m(m): return b['rho0'] / (1 + m / b['r0']) ** b['alpha'] * np.exp(-(m / b['rcut']) ** 2)
vb = np.zeros_like(Rt)
for i, R in enumerate(Rt):
    m = np.linspace(0, R, 4001)[:-1] + R / 8000
    vb[i] = 4 * np.pi * G * np.sqrt(1 - e ** 2) * (m ** 2 * rho_m(m) / np.sqrt(R ** 2 - m ** 2 * e ** 2)).sum() * (R / 4000)
vc2['bulge'] = vb
h = P['halo']; x = Rt / h['rh']
vc2['halo'] = 4 * np.pi * G * h['rho0'] * h['rh'] ** 3 * (np.log1p(x) - x / (1 + x)) / Rt
for nm, v in vc2.items(): print('%-5s v_c at R0: %.1f km/s' % (nm, np.sqrt(max(np.interp(P['R0'], Rt, v), 0))))
VC2 = sum(vc2.values()); vc = np.sqrt(np.maximum(VC2, 0))
Om = vc / Rt
kap2 = Rt * np.gradient(Om ** 2, Rt) + 4 * Om ** 2
kap = np.sqrt(np.maximum(kap2, 0))
rho_mid = rho_bulge(Rt, 0 * Rt) + rho_star(Rt, 0, P['thin']) + rho_star(Rt, 0, P['thick']) + rho_gas(Rt, 0, P['HI']) + rho_gas(Rt, 0, P['H2']) \
    + h['rho0'] / (x * (1 + x) ** 2)
nu2 = 4 * np.pi * G * rho_mid - np.gradient(VC2, Rt) / Rt
nu = np.sqrt(np.maximum(nu2, 0))

# checks
def at(a, R): return float(np.interp(R, Rt, a))
R0 = P['R0']
A = -0.5 * R0 * at(np.gradient(Om, Rt), R0); B = A - at(Om, R0)
P['v0'] = round(at(vc, R0), 3)
print('v_c(R0=%.3f) = %.1f km/s (McMillan 2017 at his R0 = 8.21: 233.1)' % (R0, at(vc, R0)))
print('Oort A = %.2f, B = %.2f km/s/kpc (Bovy 2017: 15.3, -11.9)' % (A, B))
print('Omega(R0) %.2f, kappa(R0) %.2f km/s/kpc, kappa/Omega %.3f; nu(R0) %.1f km/s/kpc -> vertical period %.0f Myr' %
      (at(Om, R0), at(kap, R0), at(kap, R0) / at(Om, R0), at(nu, R0), 2 * np.pi / (at(nu, R0) * KMS_KPC_PER_MYR)))
print('radial period at R0 %.0f Myr; orbital period %.0f Myr' % (2 * np.pi / (at(kap, R0) * KMS_KPC_PER_MYR), 2 * np.pi / (at(Om, R0) * KMS_KPC_PER_MYR)))
# Freeman (2.165) check for the thin disc alone (razor-thin limit; the 300-pc thickness lowers it slightly)
y = Rt / (2 * P['thin']['Rd'])
vF = np.sqrt(4 * np.pi * G * P['thin']['S0'] * P['thin']['Rd'] * y ** 2 * (special.i0(y) * special.k0(y) - special.i1(y) * special.k1(y)))
print('thin disc v_c at 2.2 Rd: Hankel sum %.1f, Freeman razor-thin %.1f km/s' % (at(np.sqrt(np.maximum(vc2['thin'], 0)), 5.5), at(vF, 5.5)))
for Op, nm in ((39.0, 'bar (Portail et al. 2017)'), (28.2, 'spiral (Dias et al. 2019)')):
    cr = float(np.interp(0, -(Om - Op), Rt))
    olr = float(np.interp(0, -(Om + kap / 2 - Op), Rt))
    ilr = Rt[np.argmin(np.abs(Om - kap / 2 - Op)[Rt > 0.3]) + np.sum(Rt <= 0.3)]
    print('%s Omega_p = %.1f: corotation %.2f kpc, OLR %.2f kpc, ILR ~%.2f kpc' % (nm, Op, cr, olr, ilr))
tab = dict(R=Rt[::5].round(4).tolist(), vc=vc[::5].round(3).tolist(), Om=Om[::5].round(4).tolist(), kap=kap[::5].round(4).tolist(), nu=nu[::5].round(4).tolist(),
           # each component's circular-speed contribution keeps its sign: sign(v_c^2) sqrt|v_c^2| (a gas disc with a central
           # hole pulls outward inside its ring, v_c^2 < 0); the total is sqrt(sum of signed v_c^2), never sqrt(sum of squares)
           parts={k: (np.sign(v) * np.sqrt(np.abs(v)))[::5].round(2).tolist() for k, v in vc2.items()}, parts_signed=True)
json.dump(dict(params=P, units='kpc, km/s, km/s/kpc', table=tab, checks=dict(vc_R0=at(vc, R0), A=A, B=B, nu_R0=at(nu, R0))), open('/home/claude/galaxy/model.json', 'w'))
print('table points', len(tab['R']))
