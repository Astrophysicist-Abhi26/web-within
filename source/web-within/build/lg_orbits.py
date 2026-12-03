"""World 3: measured motions of the Local Group, traced back in time.
6-D data: Local Volume Database (Pace 2024; positions, distances, line-of-sight velocities, Gaia/HST proper motions) for
80 dwarfs; M31 from Salomon et al. (2021, Gaia EDR3 blue sample) with v_los = -300 km/s; M33 from Brunthaler et al. (2005)
(motion in the Milky Way's frame, solar reflex added back). The Sun's position and motion come from the project's constants
file (decision D3, 3 Dec 2026): R0 = 8.277 kpc (GRAVITY 2022), 20.8 pc above the plane; (U, V + V_c, W) = (11.1, 251.55,
7.25) km/s, with U and W from Schoenrich et al. (2010) and V + V_c = 4.74047 x 6.411 mas/yr x R0 from Sgr A*'s proper motion
(Reid & Brunthaler 2020). (Build 17 used R0 = 8.15 kpc, the Sun in the plane and (10.6, 246.7, 7.6) km/s, Reid et al. 2019.) Orbits: leapfrog, 0.5 Myr steps, 2 Gyr back, in a static Milky Way: since 3 Dec 2026 (task W3-04) the refitted mass
model of task W4-02 (its NFW halo exactly; McMillan 2017's baryons approximated by a Miyamoto-Nagai disc and a Hernquist
bulge fitted to their circular speed on 1-30 kpc, total mass kept; science/prereg/W3-04_lg_potential.json). Before: NFW
1e12 Msun, c = 10, Miyamoto-Nagai 7.6e10, Hernquist 1.2e10, v_c(R0) = 232.6 km/s. Plus a moving LMC (Hernquist, 1.4e11 Msun)
and a moving M31 (NFW 1.5e12, c = 9), in the Milky Way's rest frame (its acceleration toward M31 and the LMC included).
No dynamical friction: the oldest parts of the LMC's and Sagittarius's paths are approximate."""
import csv, json, math, base64, os, numpy as np
LV = '/home/claude/apace7/local_volume_database/data/'
O = '/home/claude/zoom/out4/data/'
_C = json.load(open(next(p for p in ('/home/claude/constants/galactic.json', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'constants', 'galactic.json')) if os.path.exists(p))))
K = _C['kms_per_kpc_masyr']                                        # km/s per (mas/yr * kpc)
R0, ZSUN = _C['R0_kpc'], _C['z_sun_kpc']
VSUN = np.array([_C['sun_peculiar_UVW_kms'][0], K * abs(_C['sgra_pm_l_masyr']) * R0, _C['sun_peculiar_UVW_kms'][2]])
G = 4.30091e-6                                                     # kpc (km/s)^2 / Msun
T_EQ2GAL = np.array([[-0.0548755604, -0.8734370902, -0.4838350155], [0.4941094279, -0.4448296300, 0.7469822445], [-0.8676661490, -0.1980763734, 0.4559837762]])
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def phase(ra, dec, d, pmra, pmdec, vlos):
    """heliocentric -> Galactocentric position (kpc) and velocity (km/s) in the page's display frame (X = -y, Y = x, Z = z)"""
    a, de = math.radians(ra), math.radians(dec)
    n = np.array([math.cos(de) * math.cos(a), math.cos(de) * math.sin(a), math.sin(de)])
    e_a = np.array([-math.sin(a), math.cos(a), 0.0]); e_d = np.array([-math.sin(de) * math.cos(a), -math.sin(de) * math.sin(a), math.cos(de)])
    v_eq = vlos * n + K * d * (pmra * e_a + pmdec * e_d)
    xg = T_EQ2GAL @ (n * d); vg = T_EQ2GAL @ v_eq + VSUN
    P = np.array([-xg[1], xg[0] - R0, xg[2] + ZSUN]); V = np.array([-vg[1], vg[0], vg[2]])
    return P, V
def reflex_pm(ra, dec, d):
    """proper motion (mas/yr) produced by the Sun's own motion, to turn a Milky-Way-frame motion back into an observed one"""
    a, de = math.radians(ra), math.radians(dec)
    n = np.array([math.cos(de) * math.cos(a), math.cos(de) * math.sin(a), math.sin(de)])
    e_a = np.array([-math.sin(a), math.cos(a), 0.0]); e_d = np.array([-math.sin(de) * math.cos(a), -math.sin(de) * math.sin(a), math.cos(de)])
    vs_eq = T_EQ2GAL.T @ VSUN
    return -(vs_eq @ e_a) / (K * d), -(vs_eq @ e_d) / (K * d), -(vs_eq @ n)
objs = []
for r in csv.DictReader(open(LV + 'dwarf_all.csv')):
    ra, dec, dm, pa, pd, vl = (f(r[k]) for k in ('ra', 'dec', 'distance_modulus', 'pmra', 'pmdec', 'vlos_systemic'))
    if None in (ra, dec, dm, pa, pd, vl): continue
    d = 10 ** ((dm + 5) / 5) / 1000.0
    P, V = phase(ra, dec, d, pa, pd, vl)
    host = r['host']; cls = {'mw': 0, 'lmc': 1, 'smc': 1, 'm_031': 2}.get(host, 3)
    if r['name'] in ('LMC',): cls = 6
    objs.append({'name': r['name'], 'host': host, 'cls': cls, 'd': d, 'P': P, 'V': V})
# M31 and M33
P31, V31 = phase(10.684708, 41.268750, 785.0, 0.0489, -0.0369, -300.0)
ra33, de33, d33 = 23.462042, 30.660222, 840.0
ra_s, de_s, vr_s = reflex_pm(ra33, de33, d33)
P33, V33 = phase(ra33, de33, d33, -0.0293 + ra_s, 0.0452 + de_s, -180.0)
objs += [{'name': 'Andromeda (M31)', 'host': '', 'cls': 4, 'd': 785.0, 'P': P31, 'V': V31}, {'name': 'Triangulum (M33)', 'host': 'm_031', 'cls': 5, 'd': 840.0, 'P': P33, 'V': V33}]
for o in objs:
    r = np.linalg.norm(o['P']); o['vr'] = float(o['P'] @ o['V'] / r); o['vt'] = float(np.sqrt(max(o['V'] @ o['V'] - o['vr'] ** 2, 0)))
m31 = objs[-2]; print(f"M31: r = {np.linalg.norm(P31):.0f} kpc, v_rad = {m31['vr']:.1f}, v_tan = {m31['vt']:.1f} km/s (Salomon+2021: ~ -109 radial, 82 transverse)")
m33 = objs[-1]; print(f"M33: v_rad = {m33['vr']:.1f}, v_tan = {m33['vt']:.1f}, |v| = {np.linalg.norm(V33):.0f} km/s (Brunthaler+2005: 190 +- 59 relative to the Milky Way)")
lmc = next(o for o in objs if o['name'] == 'LMC'); print(f"LMC: r = {np.linalg.norm(lmc['P']):.1f} kpc, v_rad {lmc['vr']:.0f}, v_tan {lmc['vt']:.0f}, |v| {np.linalg.norm(lmc['V']):.0f} km/s (Kallivayalil+2013: ~321)")
# ---------------- potentials (accelerations in (km/s)^2 / kpc) ----------------
rhoc = 2.775e11 * 0.674 ** 2 / 1e9
def nfw_par(M200, c):
    R200 = (3 * M200 / (4 * math.pi * 200 * rhoc)) ** (1 / 3); return M200 / (math.log(1 + c) - c / (1 + c)), R200 / c
M31H = nfw_par(1.5e12, 9.0)
# the Milky Way of the refitted mass model (W4-02, W3-04)
_HERE = os.path.dirname(os.path.abspath(__file__))
GAL = next(p for p in ('/home/claude/galaxy', os.path.join(_HERE, '..', '..', 'milky-way')) if os.path.exists(os.path.join(p, 'halo_fit.json')))
HF = json.load(open(os.path.join(GAL, 'halo_fit.json'))); MOD = json.load(open(os.path.join(GAL, 'model.json')))
RHO0, RH = HF['halo']['rho0'], HF['halo']['rh']
MWH = (4 * math.pi * RHO0 * RH ** 3, RH)
def _m200():
    from scipy.optimize import brentq
    menc = lambda r: MWH[0] * (math.log(1 + r / RH) - (r / RH) / (1 + r / RH))
    r200 = brentq(lambda r: menc(r) - 200 * rhoc * 4 / 3 * math.pi * r ** 3, 10, 1000); return r200, menc(r200)
R200, M200 = _m200()
def _mbar(pp):
    from scipy.integrate import quad
    m = 0.0
    for k in ('thin', 'thick'): m += 2 * math.pi * pp[k]['S0'] * pp[k]['Rd'] ** 2
    for k in ('HI', 'H2'): m += 2 * math.pi * pp[k]['S0'] * quad(lambda R: R * math.exp(-pp[k]['Rm'] / max(R, 1e-9) - R / pp[k]['Rd']), 0, 200, limit=400)[0]
    b = pp['bulge']; m += quad(lambda q: 4 * math.pi * b['q'] * q * q * b['rho0'] / (1 + q / b['r0']) ** b['alpha'] * math.exp(-(q / b['rcut']) ** 2), 0, 50, limit=400)[0]
    return m
MBAR = _mbar(MOD['params'])
def _fit_baryons():
    """McMillan's baryons for 3-D orbits: three Miyamoto-Nagai discs with signed masses (as in Smith et al. 2015, MNRAS 448,
    2934) and a Hernquist bulge, fitted to the baryons' v_c^2 on 1-30 kpc with the total mass fixed (W3-04, amended)"""
    from scipy.optimize import least_squares
    T = MOD['table']; R = np.array(T['R']); sel = (R >= 1.0) & (R <= 30.0); R = R[sel]
    v2b = sum(np.sign(np.array(T['parts'][k])) * np.array(T['parts'][k]) ** 2 for k in ('thin', 'thick', 'HI', 'H2', 'bulge'))[sel]
    v2t = np.array(T['vc'])[sel] ** 2; bz = 0.3
    def unpack(p): return (p[0], p[1], 1 - p[0] - p[1] - p[2]), p[2], p[3:6], p[6]
    def v2(p, R):
        w, wb, a, ab = unpack(p); out = G * wb * MBAR * R / (R + ab) ** 2
        for wi, ai in zip(w, a): out = out + G * wi * MBAR * R * R / (R * R + (ai + bz) ** 2) ** 1.5
        return out
    best = None
    for seed in range(60):
        rng = np.random.default_rng(seed); p0 = np.r_[rng.uniform(-1, 2, 2), rng.uniform(0.02, 0.3), rng.uniform(0.5, 10, 3), rng.uniform(0.05, 2)]
        sol = least_squares(lambda p: (v2(p, R) - v2b) / v2t, p0, bounds=([-5, -5, 0.0, 0.1, 0.1, 0.1, 0.02], [5, 5, 0.5, 40, 40, 40, 5]))
        if best is None or sol.cost < best.cost: best = sol
    w, wb, a, ab = unpack(best.x)
    return dict(discs=[dict(M=float(wi * MBAR), a=float(ai), b=bz) for wi, ai in zip(w, a)], Mb=float(wb * MBAR), ab=float(ab))
BAR = _fit_baryons()
print(f"refitted Milky Way: halo rho0 = {RHO0:.4g} Msun/kpc^3, rh = {RH:.3f} kpc, M200 = {M200:.3g} at r200 = {R200:.1f} kpc; "
      f"baryons {MBAR:.3g} Msun -> MN discs " + ", ".join(f"{d['M']:.3g} (a = {d['a']:.3f})" for d in BAR['discs']) + f", Hernquist bulge {BAR['Mb']:.3g} (a = {BAR['ab']:.3f})")
M_MW = M200 + MBAR                     # M31's two-body pull on the Milky Way
def a_nfw(d, par):
    m0, rs = par; r = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-3; x = r / rs
    return -G * m0 * (np.log(1 + x) - x / (1 + x)) / r ** 3 * d
def a_hern(d, M, a):
    r = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-3; return -G * M / (r * (r + a) ** 2) * d
def a_mn(d, M, a, b):        # Miyamoto-Nagai disc in the display frame (Z = Galactic pole)
    R2 = d[..., 0:1] ** 2 + d[..., 1:2] ** 2; z = d[..., 2:3]; s = np.sqrt(z * z + b * b); D3 = (R2 + (a + s) ** 2) ** 1.5
    return -G * M * np.concatenate([d[..., 0:1] / D3, d[..., 1:2] / D3, z * (a + s) / (s * D3)], -1)
def a_mw(d): return a_nfw(d, MWH) + sum(a_mn(d, q['M'], q['a'], q['b']) for q in BAR['discs']) + a_hern(d, BAR['Mb'], BAR['ab'])
vc = lambda R: math.sqrt(-R * a_mw(np.array([[R, 0.0, 0.0]]))[0, 0])
print(f'model Milky Way: v_c(R0 = {R0} kpc) = {vc(R0):.1f} km/s, v_c(50) = {vc(50):.0f}, v_c(100) = {vc(100):.0f}; Sun V = {VSUN[1]:.2f} km/s')
M_LMC, A_LMC, M_M31 = 1.4e11, 15.0, 1.5e12
# ---------------- integrate backward: LMC and M31 move too ----------------
KC = 1.0227e-3              # kpc per (km/s * Myr)
dt, T = -0.5, 2000.0; nst = int(T / abs(dt)); every = 8
P = np.array([o['P'] for o in objs], float); V = np.array([o['V'] for o in objs], float)
iL = next(i for i, o in enumerate(objs) if o['name'] == 'LMC'); iA = next(i for i, o in enumerate(objs) if o['cls'] == 4)
def acc(P):
    pL, pA = P[iL], P[iA]
    a = a_mw(P)
    dL = P - pL; mL = np.ones((len(P), 1)); mL[iL] = 0; a += mL * a_hern(dL, M_LMC, A_LMC)
    dA = P - pA; mA = np.ones((len(P), 1)); mA[iA] = 0; a += mA * (a_nfw(dA, M31H) + a_hern(dA, 1.0e11, 1.0))
    # the Milky Way's own acceleration toward the LMC and M31 (the frame is centred on the Milky Way)
    aMW = G * M_LMC * pL / (np.linalg.norm(pL) * (np.linalg.norm(pL) + A_LMC) ** 2) + G * M_M31 * pA / np.linalg.norm(pA) ** 3
    a -= aMW[None]
    a[iA] = -G * (M_MW + M_M31) * pA / np.linalg.norm(pA) ** 3         # M31 relative to the Milky Way: two-body
    return a
tr = [P.copy()]
a = acc(P)
for k in range(nst):
    V = V + 0.5 * dt * a * KC
    P = P + dt * V * KC
    a = acc(P); V = V + 0.5 * dt * a * KC
    if (k + 1) % every == 0: tr.append(P.copy())
tr = np.stack(tr, 1)                                    # objects x samples x 3, sample 0 = today
print('samples per orbit', tr.shape[1], '; LMC 2 Gyr ago at', np.linalg.norm(tr[iL, -1]).round(0), 'kpc; M31 2 Gyr ago at', np.linalg.norm(tr[iA, -1]).round(0), 'kpc')
for nm in ('Sagittarius', 'Fornax', 'Leo I', 'SMC', 'Draco', 'Crater II'):
    i = next(j for j, o in enumerate(objs) if o['name'] == nm); r = np.linalg.norm(tr[i], axis=1)
    print(f'  {nm:12s} now {r[0]:6.1f} kpc, peri {r.min():6.1f}, apo {r.max():6.1f} (past 2 Gyr)')
# ---------------- pack: int16 (0.1 kpc), age u8 (0 = today, 255 = 2 Gyr ago), class u8 ----------------
recs, lens, meta = [], [], []
for i, o in enumerate(objs):
    Q = tr[i]; age = np.linspace(0, 255, len(Q))
    keep = np.r_[True, np.linalg.norm(np.diff(Q, axis=0), axis=1) > 0.15 + 0.004 * np.linalg.norm(Q[1:], axis=1)]
    Q, age = Q[keep], age[keep]
    r = np.zeros((len(Q), 4), np.int16); r[:, :3] = np.clip(np.round(Q / 0.1), -32767, 32767)
    b = r.view(np.uint8).reshape(-1, 8); b[:, 6] = np.round(age).astype(np.uint8); b[:, 7] = o['cls']
    recs.append(b); lens.append(len(Q))
    meta.append({'n': o['name'], 'c': o['cls'], 'p': [round(float(x), 5) for x in o['P']], 'v': [round(float(x), 4) for x in o['V']],
                 'vr': round(o['vr'], 1), 'vt': round(o['vt'], 1)})
B = np.concatenate(recs)
open(O + 'w3_orbits.txt', 'w').write(base64.b64encode(B.tobytes()).decode())
POT = {'source': 'refitted mass model (W4-02) for the Milky Way; science/prereg/W3-04_lg_potential.json', 'G': G, 'kpc_per_kms_Myr': KC,
       'dt_Myr': dt, 'every': every, 'mw_halo_nfw': {'Ms': MWH[0], 'rs': MWH[1], 'rho0': RHO0, 'rh': RH, 'M200': M200, 'r200': R200},
       'mw_discs_mn': BAR['discs'], 'mw_bulge_hernquist': {'M': BAR['Mb'], 'a': BAR['ab']}, 'M_baryons': MBAR,
       'M_MW_two_body': M_MW, 'lmc_hernquist': {'M': M_LMC, 'a': A_LMC}, 'm31_nfw': {'Ms': M31H[0], 'rs': M31H[1]},
       'm31_hernquist': {'M': 1.0e11, 'a': 1.0}, 'M_M31': M_M31, 'i_lmc': iL, 'i_m31': iA, 'softening_kpc': 1e-3}
json.dump({'objs': meta, 'lens': lens, 'pack': 0.1, 'T_Myr': T, 'potential': POT, 'note': 'Galactocentric, display frame (kpc, km/s); traced back 2 Gyr'}, open(O + 'w3_orbits.json', 'w'), separators=(',', ':'))
import os
print(len(objs), 'objects;', len(B), 'vertices;', round(os.path.getsize(O + 'w3_orbits.txt') / 1e3), 'kB')
