"""P2-MW-FIT (tasks W4-02, NUM-01): does the refitted Milky Way model meet the targets pre-registered before the fit?

Reads the shipped model table (source/milky-way/model.json) and the pre-registration (science/prereg/W4-02_refit.json),
and recomputes every target from the table alone, with its own formulae, not with fit_halo.py's code:
  T1 v_c(R0)                       linear interpolation of the table at R0 from the constants file
  T2 slope over 5-25 kpc           straight-line fit to the tabulated v_c, uniform in R (as the measurements are defined)
  T3, T4 Oort A and B at R0        A = (v/R - dv/dR)/2, B = -(v/R + dv/dR)/2, dv/dR by central differences on the table
The verdict is PASS only if every target is within its pre-registered tolerance (2 sigma). Information only: the local
dark-matter density and the surface density within 1.1 kpc, for the refit and for McMillan's published halo."""
import json
import numpy as np
from common import find, record, run, REPO

def main():
    model_f = find('mw_model'); pre_f = REPO / 'science' / 'prereg' / 'W4-02_refit.json'
    const_f = REPO / 'source' / 'constants' / 'galactic.json'
    if not const_f.exists(): const_f = find('mw_physics').parent.parent / 'constants' / 'galactic.json'
    M = json.loads(model_f.read_text()); PRE = json.loads(pre_f.read_text()); C = json.loads(const_f.read_text())
    T = PRE['targets']; R0 = C['R0_kpc']
    R = np.array(M['table']['R']); v = np.array(M['table']['vc'])
    vc0 = float(np.interp(R0, R, v))
    w = (R >= 5) & (R <= 25); slope = float(np.polyfit(R[w], v[w], 1)[0])
    i = int(np.searchsorted(R, R0)); h = R[i] - R[i - 1]
    dv = float((np.interp(R0 + h, R, v) - np.interp(R0 - h, R, v)) / (2 * h))
    A = 0.5 * (vc0 / R0 - dv); B = -0.5 * (vc0 / R0 + dv)
    def judge(name, val):
        t = T[name]; d = (val - t['value']) / t['sigma']
        return {'model': round(val, 4), 'target': t['value'], 'sigma': t['sigma'], 'deviation_sigma': round(d, 2), 'pass': bool(abs(d) <= 2)}
    res = {'T1_vc_R0': judge('T1', vc0), 'T2_slope_5_25kpc': judge('T2', slope), 'T3_Oort_A': judge('T3', A), 'T4_Oort_B': judge('T4', B)}
    e = (slope + 1.7) / 0.47; res['T2_slope_5_25kpc']['eilers2019_deviation_sigma'] = round(e, 2)
    res['T2_slope_5_25kpc']['pass'] = res['T2_slope_5_25kpc']['pass'] and abs(e) <= 2
    # ---- information: local densities for the refit and the published halo (independent density formulae)
    P = M['params']; zz = np.linspace(-1.1, 1.1, 4401); dz = zz[1] - zz[0]
    def rho_baryons(Rr, z):
        b = P['bulge']; rp = np.sqrt(Rr ** 2 + (z / b['q']) ** 2)
        rho = b['rho0'] / (1 + rp / b['r0']) ** b['alpha'] * np.exp(-(rp / b['rcut']) ** 2)
        for k in ('thin', 'thick'):
            c = P[k]; rho = rho + c['S0'] / (2 * c['zd']) * np.exp(-np.abs(z) / c['zd'] - Rr / c['Rd'])
        for k in ('HI', 'H2'):
            c = P[k]; rho = rho + c['S0'] / (4 * c['zd']) * np.exp(-c['Rm'] / Rr - Rr / c['Rd']) / np.cosh(z / (2 * c['zd'])) ** 2
        return rho
    def nfw(r, rho0, rh): return rho0 / ((r / rh) * (1 + r / rh) ** 2)
    GEV = 0.026331                                      # Msun/pc^3 per GeV/cm^3
    dens = {}
    for name, hh in (('refit', P['halo']), ('mcmillan2017', {'rho0': 8.54e6, 'rh': 19.6})):
        Rs = R0 if name == 'refit' else 8.21
        dm = nfw(Rs, hh['rho0'], hh['rh']) / 1e9
        sig = float((rho_baryons(8.0, zz) + nfw(np.sqrt(64 + zz ** 2), hh['rho0'], hh['rh'])).sum() * dz / 1e6)
        dens[name] = {'rho_dm_at_R0_GeV_cm3': round(dm / GEV, 3), 'Sigma_within_1.1kpc_at_R8_Msun_pc2': round(sig, 1)}
    info = {'local_densities': dens, 'Bovy_Rix_2013_Sigma_1.1kpc': '68 +- 4 Msun/pc^2 at R = 8 kpc',
            'Eilers2019_rho_dm': '0.30 +- 0.03 GeV/cm^3', 'Zhou2023_rho_dm': '0.39 +- 0.03 GeV/cm^3',
            'dvdR_local_at_R0': round(dv, 3), 'halo': P['halo'], 'R0_kpc': R0}
    allpass = all(r['pass'] for r in res.values())
    failed = [k for k, r in res.items() if not r['pass']]
    summary = (f"refit model at R0 = {R0} kpc: v_c = {vc0:.2f} km/s ({res['T1_vc_R0']['deviation_sigma']:+.1f} sigma), 5-25 kpc slope = {slope:.3f} "
               f"({res['T2_slope_5_25kpc']['deviation_sigma']:+.1f} sigma Zhou, {e:+.1f} Eilers), Oort A = {A:.2f} ({res['T3_Oort_A']['deviation_sigma']:+.1f} sigma), "
               f"B = {B:.2f} km/s/kpc ({res['T4_Oort_B']['deviation_sigma']:+.1f} sigma from Bovy 2017)"
               + ('' if allpass else f"; outside tolerance: {', '.join(failed)}, as the pre-registration expected"))
    record('P2-MW-FIT', ['W4-02', 'NUM-01'], 'PASS' if allpass else 'FAIL', summary,
           {'targets': res, 'info': info}, inputs=[model_f, pre_f, const_f],
           tolerance='each target within 2 sigma of its pre-registered value (science/prereg/W4-02_refit.json, committed before the fit)',
           notes=['T4 was predicted to fail before the fit: with v_c(R0) and the slope fixed by measurements, B = -11.9 would need v_c(R0) of about 212 km/s. '
                  'Bovy (2017) also measured C = -3.2 +- 0.4 and K = -3.3 +- 0.6 km/s/kpc, which are zero in an axisymmetric Galaxy: the measured local B '
                  'includes non-axisymmetric streaming that this model does not contain. The page labels the deviation.'],
           limitations=['Only the halo was refitted; the baryonic components are McMillan (2017) as published.',
                        'T1 assumes Sgr A* is at rest at the dynamical centre and Schoenrich et al. (2010) V_sun; a larger V_sun lowers v_c(R0) one for one.',
                        'The 5-25 kpc slope is compared with a straight-line fit to the model curve, uniform in R; the measurements weight their own radial bins.'])

run('P2-MW-FIT', ['W4-02', 'NUM-01'], main)
