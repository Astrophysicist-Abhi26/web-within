"""P2-LG-POT (tasks W3-04, W3-03): World 3's Local Group orbits against the refitted Milky Way mass model, and their
integrator against an independent one. Targets fixed before the fit: science/prereg/W3-04_lg_potential.json.

T1 compares the circular speed of the orbit potential (parameters as shipped in data/w3_orbits.json) with the mass model's
table (source/milky-way/model.json). T2 compares enclosed masses (Gauss's law on a sphere for the orbit potential; the
model's densities integrated for the mass model). T3 re-implements the forces from the shipped parameters and integrates
the shipped initial conditions with the page's leapfrog and with scipy's DOP853; INFO compares pericentres and apocentres
with the potential used before (Build 17's: NFW 1e12 c = 10, MN 7.6e10, Hernquist 1.2e10, two-body mass 1e12)."""
import json, math
import numpy as np
from scipy.integrate import quad, solve_ivp
from common import record, run, REPO

PRE = REPO / 'science' / 'prereg' / 'W3-04_lg_potential.json'
ORB = REPO / 'data' / 'w3_orbits.json'
MOD = REPO / 'source' / 'milky-way' / 'model.json'
G = 4.30091e-6


def a_nfw(d, Ms, rs):
    r = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-3; x = r / rs
    return -G * Ms * (np.log(1 + x) - x / (1 + x)) / r ** 3 * d


def a_hern(d, M, a):
    r = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-3; return -G * M / (r * (r + a) ** 2) * d


def a_mn(d, M, a, b):
    R2 = d[..., 0:1] ** 2 + d[..., 1:2] ** 2; z = d[..., 2:3]; s = np.sqrt(z * z + b * b); D3 = (R2 + (a + s) ** 2) ** 1.5
    return -G * M * np.concatenate([d[..., 0:1] / D3, d[..., 1:2] / D3, z * (a + s) / (s * D3)], -1)


def mw_parts(P):
    """the Milky Way of the orbit file: a list of (kind, parameters)"""
    out = [('nfw', (P['mw_halo_nfw']['Ms'], P['mw_halo_nfw']['rs']))]
    for disc in P.get('mw_discs_mn', [P['mw_disc_mn']] if 'mw_disc_mn' in P else []):
        out.append(('mn', (disc['M'], disc['a'], disc['b'])))
    out.append(('hern', (P['mw_bulge_hernquist']['M'], P['mw_bulge_hernquist']['a'])))
    return out


def a_mw(d, parts):
    a = 0.0
    for k, p in parts:
        a = a + (a_nfw(d, *p) if k == 'nfw' else a_mn(d, *p) if k == 'mn' else a_hern(d, *p))
    return a


OLD = [('nfw', None), ('mn', (7.6e10, 3.0, 0.28)), ('hern', (1.2e10, 0.7))]


def old_parts():
    rhoc = 2.775e11 * 0.674 ** 2 / 1e9; M200, c = 1.0e12, 10.0
    R200 = (3 * M200 / (4 * math.pi * 200 * rhoc)) ** (1 / 3)
    return [('nfw', (M200 / (math.log(1 + c) - c / (1 + c)), R200 / c)), OLD[1], OLD[2]]


def model_baryon_mass_within(pp, r):
    """the mass model's baryons inside a sphere of radius r: discs by their surface density inside cylinder R < r (thin
    compared with r >= 50 kpc), bulge (q = 0.5 spheroid, cut off at 2.1 kpc) whole"""
    m = 0.0
    for k in ('thin', 'thick'):
        Rd = pp[k]['Rd']; x = r / Rd; m += 2 * math.pi * pp[k]['S0'] * Rd * Rd * (1 - (1 + x) * math.exp(-x))
    for k in ('HI', 'H2'):
        m += 2 * math.pi * pp[k]['S0'] * quad(lambda R: R * math.exp(-pp[k]['Rm'] / max(R, 1e-9) - R / pp[k]['Rd']), 0, r, limit=400)[0]
    b = pp['bulge']; m += quad(lambda q: 4 * math.pi * b['q'] * q * q * b['rho0'] / (1 + q / b['r0']) ** b['alpha'] * math.exp(-(q / b['rcut']) ** 2), 0, 50, limit=400)[0]
    return m


def gauss_mass(parts, r, n=4000):
    """enclosed mass of the orbit potential from Gauss's law: r^2 <-a.rhat> / G over a Fibonacci sphere"""
    i = np.arange(n) + 0.5; th = np.arccos(1 - 2 * i / n); ph = math.pi * (1 + 5 ** 0.5) * i
    u = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1)
    a = a_mw(u * r, parts); return float(-(a * u).sum(-1).mean() * r * r / G)


def forces(P, parts, M_MW):
    iL, iA = P['i_lmc'], P['i_m31']; L, A = P['lmc_hernquist'], P['m31_nfw']; H = P['m31_hernquist']; MA = P['M_M31']
    def acc(X):
        pL, pA = X[iL], X[iA]
        a = a_mw(X, parts)
        mL = np.ones((len(X), 1)); mL[iL] = 0; a = a + mL * a_hern(X - pL, L['M'], L['a'])
        mA = np.ones((len(X), 1)); mA[iA] = 0; a = a + mA * (a_nfw(X - pA, A['Ms'], A['rs']) + a_hern(X - pA, H['M'], H['a']))
        aMW = G * L['M'] * pL / (np.linalg.norm(pL) * (np.linalg.norm(pL) + L['a']) ** 2) + G * MA * pA / np.linalg.norm(pA) ** 3
        a = a - aMW[None]
        a[iA] = -G * (M_MW + MA) * pA / np.linalg.norm(pA) ** 3
        return a
    return acc


def leapfrog(X, V, acc, P, T):
    dt, every, KC = P['dt_Myr'], P['every'], P['kpc_per_kms_Myr']; n = int(T / abs(dt)); tr = [X.copy()]; a = acc(X)
    for k in range(n):
        V = V + 0.5 * dt * a * KC; X = X + dt * V * KC; a = acc(X); V = V + 0.5 * dt * a * KC
        if (k + 1) % every == 0: tr.append(X.copy())
    return np.stack(tr, 1)


def main():
    J = json.loads(ORB.read_text()); P = J['potential']; M = json.loads(MOD.read_text())
    parts = mw_parts(P); T = J['T_Myr']; res = {}
    # T1 rotation curve
    R = np.array(M['table']['R']); vc = np.array(M['table']['vc']); sel = (R >= 1.0) & (R <= 30.0)
    vfit = np.sqrt(np.maximum(-R[sel] * a_mw(np.stack([R[sel], 0 * R[sel], 0 * R[sel]], -1), parts)[:, 0], 0))
    rel = vfit / vc[sel] - 1; inner = R[sel] < 4.0
    t1 = bool(np.abs(rel[~inner]).max() <= 0.02 and np.abs(rel[inner]).max() <= 0.05)
    R0 = M['params']['R0']; vR0 = math.sqrt(-R0 * a_mw(np.array([[R0, 0.0, 0.0]]), parts)[0, 0])
    res['T1_rotation_curve'] = {'max_rel_4_30kpc': round(float(np.abs(rel[~inner]).max()), 4), 'max_rel_1_4kpc': round(float(np.abs(rel[inner]).max()), 4),
                                'v_c_R0_orbit_potential': round(vR0, 2), 'v_c_R0_mass_model': M['params']['v0'], 'pass': t1,
                                'curve': [[round(float(a), 2), round(float(b), 1), round(float(c), 1)] for a, b, c in zip(R[sel][::15], vfit[::15], vc[sel][::15])]}
    # T1b (added by the amendment): the summed disc density non-negative for R <= 300, |z| <= 300 kpc
    def rho_mn(Rg, z, M_, a_, b_):
        q = np.sqrt(z * z + b_ * b_); return b_ * b_ * M_ / (4 * math.pi) * (a_ * Rg * Rg + (a_ + 3 * q) * (a_ + q) ** 2) / ((Rg * Rg + (a_ + q) ** 2) ** 2.5 * q ** 3)
    Rg, zg = np.meshgrid(np.r_[0.0, np.geomspace(0.01, 300, 400)], np.r_[0.0, np.geomspace(0.001, 300, 400)])
    rho = sum(rho_mn(Rg, zg, *p) for k, p in parts if k == 'mn')
    t1b = bool((rho >= 0).all())
    res['T1b_density'] = {'min_density_Msun_kpc3': float(f'{rho.min():.4g}'), 'at_R_z_kpc': [round(float(Rg.flat[rho.argmin()]), 3), round(float(zg.flat[rho.argmin()]), 3)], 'pass': t1b}
    # T2 enclosed mass
    rows, t2 = [], True
    Ms, rs = P['mw_halo_nfw']['Ms'], P['mw_halo_nfw']['rs']
    for r in (50.0, 100.0, 200.0):
        mm = Ms * (math.log(1 + r / rs) - (r / rs) / (1 + r / rs)) + model_baryon_mass_within(M['params'], r)
        mf = gauss_mass(parts, r); ok = abs(mf / mm - 1) <= 0.02; t2 &= ok
        rows.append({'r_kpc': r, 'mass_model_Msun': float(f'{mm:.4g}'), 'orbit_potential_Msun': float(f'{mf:.4g}'), 'rel': round(mf / mm - 1, 4), 'pass': ok})
    res['T2_enclosed_mass'] = {'rows': rows, 'pass': t2}
    # T3 integrator: the shipped initial conditions, the page's leapfrog against DOP853
    X0 = np.array([o['p'] for o in J['objs']], float); V0 = np.array([o['v'] for o in J['objs']], float)
    acc = forces(P, parts, P['M_MW_two_body'])
    trL = leapfrog(X0, V0, acc, P, T)
    KC = P['kpc_per_kms_Myr']; n = len(X0)
    def rhs(t, y):
        X = y[:3 * n].reshape(n, 3); V = y[3 * n:].reshape(n, 3); return np.concatenate([(V * KC).ravel(), (acc(X) * KC).ravel()])
    ts = -np.arange(trL.shape[1]) * abs(P['dt_Myr']) * P['every']
    sol = solve_ivp(rhs, [0, ts[-1]], np.concatenate([X0.ravel(), V0.ravel()]), method='DOP853', t_eval=ts, rtol=1e-10, atol=1e-10)
    trD = sol.y[:3 * n].reshape(n, 3, -1).transpose(0, 2, 1)
    dev = np.linalg.norm(trL - trD, axis=2); dist = np.linalg.norm(trD, axis=2)
    okobj = (dev <= np.maximum(1.0, 0.01 * dist)).all(1); frac = float(okobj.mean()); t3 = frac >= 0.9
    names = [o['n'] for o in J['objs']]
    res['T3_integrator'] = {'fraction_within': round(frac, 3), 'pass': t3, 'dop853_status': sol.message,
                            'median_max_deviation_kpc': round(float(np.median(dev.max(1))), 4),
                            'outside': [{'name': names[i], 'max_dev_kpc': round(float(dev[i].max()), 2), 'at_distance_kpc': round(float(dist[i][dev[i].argmax()]), 1)} for i in np.where(~okobj)[0]]}
    # INFO: the potential used before, the same initial conditions
    trO = leapfrog(X0, V0, forces(P, old_parts(), 1.0e12), P, T)
    rN, rO = np.linalg.norm(trL, axis=2), np.linalg.norm(trO, axis=2)
    ch = [{'name': names[i], 'peri_old': round(float(rO[i].min()), 1), 'peri_new': round(float(rN[i].min()), 1),
           'apo_old': round(float(rO[i].max()), 1), 'apo_new': round(float(rN[i].max()), 1)} for i in range(n)]
    dper = np.array([c['peri_new'] / max(c['peri_old'], 1e-3) - 1 for c in ch]); dapo = np.array([c['apo_new'] / max(c['apo_old'], 1e-3) - 1 for c in ch])
    res['INFO_changes'] = {'median_rel_change_peri': round(float(np.median(dper)), 4), 'median_rel_change_apo': round(float(np.median(dapo)), 4),
                           'largest': sorted(ch, key=lambda c: -abs(c['apo_new'] - c['apo_old']))[:8], 'all': ch}
    ok = t1 and t1b and t2 and t3
    summary = (f"v_c of the orbit potential within {100 * np.abs(rel[~inner]).max():.1f}% (4-30 kpc) and {100 * np.abs(rel[inner]).max():.1f}% (1-4 kpc) "
               f"of the mass model, v_c(R0) {vR0:.1f} vs {M['params']['v0']} ({'pass' if t1 else 'FAIL'}); disc density {'non-negative' if t1b else 'NEGATIVE somewhere'}; enclosed mass {'pass' if t2 else 'FAIL'}; "
               f"DOP853 vs leapfrog: {100 * frac:.0f}% of objects within tolerance ({'pass' if t3 else 'FAIL'})")
    record('P2-LG-POT', ['W3-04', 'W3-03'], 'PASS' if ok else 'FAIL', summary, res, inputs=[PRE, ORB, MOD],
           tolerance='fixed in science/prereg/W3-04_lg_potential.json before the fit',
           limitations=["The model's baryons inside a sphere are counted by their surface density inside a cylinder (discs thin compared with r >= 50 kpc).",
                        'T3 tests the numerical integration with the same forces; it says nothing about the physics left out (dynamical friction, a moving and deforming halo).',
                        'The initial conditions are the catalogue values; their uncertainties are not sampled (task W3-02).'])

run('P2-LG-POT', ['W3-04', 'W3-03'], main)
