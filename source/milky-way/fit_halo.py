"""Refit the Milky Way's dark halo (task W4-02, decision D2 of 3 Dec 2026).

Everything except the halo is McMillan's (2017) published model, computed by physics.py exactly as before. The NFW halo's
density scale rho0 and scale radius rh are fitted to the two targets pre-registered in
science/prereg/W4-02_refit.json (committed before this script was first run):
  T1  v_c(R0) = 239.31 +- 2.32 km/s at R0 = 8.277 kpc (Sgr A*'s proper motion, Reid & Brunthaler 2020, minus the Sun's
      peculiar V = 12.24 km/s, Schoenrich et al. 2010)
  T2  the slope of a straight line fitted to v_c(R) over 5 <= R <= 25 kpc: -1.83 +- 0.073 km/s/kpc (Zhou et al. 2023)
Then Oort A and B at R0 are computed as predictions (T3, T4) and compared with Bovy (2017), with the tolerances written in
the pre-registration. Writes halo_fit.json, which physics.py reads to build model.json for the engines.
Run: python3 fit_halo.py   (then python3 physics.py)"""
import json, os, re, tempfile, pathlib
import numpy as np
from scipy.optimize import least_squares

HERE = pathlib.Path(__file__).resolve().parent
PRE = None
for c in (HERE.parent / 'web-within' / 'science' / 'prereg' / 'W4-02_refit.json', HERE.parent.parent / 'science' / 'prereg' / 'W4-02_refit.json'):
    if c.exists(): PRE = json.loads(c.read_text()); PRE_PATH = c; break
assert PRE, 'pre-registration not found'
T = PRE['targets']

# ---- baryons exactly as physics.py computes them (its halo replaced below); model.json is not touched
src = (HERE / 'physics.py').read_text()
tmp = pathlib.Path(tempfile.mkdtemp()) / 'model_tmp.json'
src = re.sub(r"open\('[^']*model\.json', 'w'\)", f"open('{tmp}', 'w')", src)
os.environ['MW_HALO'] = 'mcmillan2017'                 # the published model, for its components
ns = {'__name__': 'physics', '__file__': str(HERE / 'physics.py')}
exec(compile(src, str(HERE / 'physics.py'), 'exec'), ns)
del os.environ['MW_HALO']
Rt, vc2, G = ns['Rt'], ns['vc2'], ns['G']
BAR = sum(v for k, v in vc2.items() if k != 'halo')          # signed v_c^2 of bulge, stellar and gas discs
CONST = ns['CONST']; R0 = CONST['R0_kpc']
assert abs(R0 - PRE['fixed']['R0_kpc']) < 1e-9

def halo_vc2(rho0, rh):            # NFW, as physics.py: 4 pi G rho0 rh^3 [ln(1+x) - x/(1+x)] / R
    x = Rt / rh
    return 4 * np.pi * G * rho0 * rh ** 3 * (np.log1p(x) - x / (1 + x)) / Rt
win = (Rt >= 5.0) & (Rt <= 25.0)
def curve(p):
    return np.sqrt(np.maximum(BAR + halo_vc2(10 ** p[0], 10 ** p[1]), 0))
def stats(v):
    at = lambda a: float(np.interp(R0, Rt, a))
    slope = float(np.polyfit(Rt[win], v[win], 1)[0])            # straight line over 5-25 kpc, uniform in R
    dv = np.gradient(v, Rt)
    A = 0.5 * (v / Rt - dv); B = -0.5 * (v / Rt + dv)           # independent forms (not the code's Omega-based ones)
    return {'vc_R0': at(v), 'slope_5_25': slope, 'dvdR_local_R0': at(dv), 'A': at(A), 'B': at(B), 'Omega_R0': at(v / Rt)}
def resid(p):
    s = stats(curve(p))
    return [(s['vc_R0'] - T['T1']['value']) / T['T1']['sigma'], (s['slope_5_25'] - T['T2']['value']) / T['T2']['sigma']]

lo, hi = [6.0, np.log10(4.0)], [8.0, np.log10(60.0)]
best = None
for a in np.linspace(6.2, 7.8, 9):                              # several starts: the answer must not depend on one
    for b in np.linspace(np.log10(5), np.log10(50), 9):
        r = least_squares(resid, [a, b], bounds=(lo, hi), xtol=1e-12, ftol=1e-12)
        if best is None or r.cost < best.cost: best = r
p = best.x; v = curve(p); s = stats(v)
chi2 = float(2 * best.cost)
# uniqueness: how many starts reach the same minimum
sols = []
for a in np.linspace(6.2, 7.8, 5):
    for b in np.linspace(np.log10(5), np.log10(50), 5):
        r = least_squares(resid, [a, b], bounds=(lo, hi), xtol=1e-12, ftol=1e-12)
        sols.append((float(2 * r.cost), float(10 ** r.x[0]), float(10 ** r.x[1])))
good = [x for x in sols if x[0] < chi2 + 1e-6]
spread = {'starts': len(sols), 'reaching_best': len(good),
          'rho0_range': [min(x[1] for x in good), max(x[1] for x in good)], 'rh_range': [min(x[2] for x in good), max(x[2] for x in good)]}

def verdict(name, val):
    t = T[name]; d = (val - t['value']) / t['sigma']
    return {'model': round(val, 4), 'target': t['value'], 'sigma': t['sigma'], 'deviation_sigma': round(d, 2), 'pass': bool(abs(d) <= 2.0)}
res = {'T1': verdict('T1', s['vc_R0']), 'T2': verdict('T2', s['slope_5_25']), 'T3': verdict('T3', s['A']), 'T4': verdict('T4', s['B'])}
eil = (s['slope_5_25'] - (-1.7)) / 0.47
res['T2']['eilers2019_deviation_sigma'] = round(eil, 2); res['T2']['pass'] = res['T2']['pass'] and abs(eil) <= 2.0

# ---- information only (not targets)
rho0, rh = 10 ** p[0], 10 ** p[1]
rho_dm_R0 = rho0 / ((R0 / rh) * (1 + R0 / rh) ** 2) / 1e9          # Msun/pc^3
GEV = 0.026331                                                    # 1 GeV/cm^3 in Msun/pc^3
zz = np.linspace(-1.1, 1.1, 4401); dz = zz[1] - zz[0]
Pm = ns['P']
def sigma_11(R):                                                  # Msun/pc^2 within |z| < 1.1 kpc at R (all components)
    tot = ns['rho_bulge'](R, zz) + ns['rho_star'](R, zz, Pm['thin']) + ns['rho_star'](R, zz, Pm['thick']) \
        + ns['rho_gas'](R, zz, Pm['HI']) + ns['rho_gas'](R, zz, Pm['H2'])
    r = np.sqrt(R * R + zz * zz); tot = tot + rho0 / ((r / rh) * (1 + r / rh) ** 2)
    return float(tot.sum() * dz / 1e6)
def mass_within(r):                                               # spherical approximation for the halo, discs as total
    x = r / rh; return 4 * np.pi * rho0 * rh ** 3 * (np.log1p(x) - x / (1 + x))
H0 = 67.4; rhoc = 3 * (H0 / 1000) ** 2 / (8 * np.pi * G)          # Msun/kpc^3 (G in kpc (km/s)^2/Msun, H0 in km/s/kpc)
rr = np.geomspace(20, 600, 4000); Mb = 6.4e10                     # baryons ~6e10 Msun (McMillan 2017 discs + bulge)
mean = (np.array([mass_within(r) for r in rr]) + Mb) / (4 / 3 * np.pi * rr ** 3)
r200 = float(np.interp(-200 * rhoc, -mean, rr)); M200 = float(200 * rhoc * 4 / 3 * np.pi * r200 ** 3)
info = {'vc_R0_vs_Eilers2019_229.0': round(s['vc_R0'] - 229.0, 2), 'vc_R0_vs_Zhou2023_234.04': round(s['vc_R0'] - 234.04, 2),
        'dvdR_local_at_R0': round(s['dvdR_local_R0'], 3), 'Omega_R0': round(s['Omega_R0'], 3),
        'A_minus_B': round(s['A'] - s['B'], 3), 'Bovy2017_A_minus_B': 27.2,
        'rho_dm_R0_Msun_pc3': round(rho_dm_R0, 5), 'rho_dm_R0_GeV_cm3': round(rho_dm_R0 / GEV, 3),
        'Sigma_1.1kpc_at_8kpc_Msun_pc2': round(sigma_11(8.0), 1), 'Bovy_Rix_2013': '68 +- 4 at R = 8 kpc',
        'r200_kpc': round(r200, 1), 'M200_Msun': float('%.3g' % M200), 'M200_note': 'NFW halo + 6.4e10 Msun baryons, H0 = 67.4',
        'mcmillan2017_halo': {'rho0': 8.54e6, 'rh': 19.6}}
out = {'written_by': 'fit_halo.py', 'prereg': str(PRE_PATH.name), 'R0_kpc': R0,
       'halo': {'rho0': float(rho0), 'rh': float(rh), 'units': 'Msun/kpc^3, kpc'},
       'chi2': chi2, 'fit_to': ['T1', 'T2'], 'multi_start': spread, 'targets': res, 'info': info,
       'expectation_in_prereg': PRE['expectation_written_before_the_fit']}
(HERE / 'halo_fit.json').write_text(json.dumps(out, indent=1))
print(json.dumps({'halo': out['halo'], 'chi2': chi2, 'multi_start': spread, 'targets': res, 'info': info}, indent=1))
