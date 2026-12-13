"""P2-CMB-DIPOLE (task FEAT-01, decision D9 of 13 Dec 2026): The Web Within's frames and our motion against Planck's dipole.

Tests and tolerances are those of science/prereg/FEAT-01_cmb.json (committed in be0b29b, 13 Dec 2026 15:14 IST, before this file).

D1 (frames): the page's link between World 2 ('lan': supergalactic, Mpc, the observer at the origin) and World 3/4
('gal': kpc, x toward l = 270 deg, y toward the Galactic centre, z toward b = +90 deg) is read from index.html and
compared with the supergalactic definition (pole at l = 47.37, b = 6.32 deg; SGL = 0 at l = 137.37, b = 0 deg): each
'gal' axis, and Planck's dipole direction carried through the link, must agree within 0.1 deg.

D2 (motion): v_pred = v_LG,CMB (Cosmicflows-4 64^3 field at the observer, as World 2 reads it) + v_MW,LG (World 3's
model: -M31/(MW+M31) v_M31) + v_sun,MW (U, V_tot, W from the frame constants), against Planck's 369.82 km/s toward
(264.021, 48.253); chi2 over the three Galactic components with sigma_i^2 = sigma_CF4,i^2 + 100^2 + 20^2 + 1.5^2;
PASS if chi2 <= 7.81. Not blind (see the pre-registration's disclosure)."""
import json, math, pathlib
import numpy as np
from common import record, run, REPO, find, Blocked

C_KMS = 299792.458
PRE = json.load(open(REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'))


def u(l, b):
    l, b = math.radians(l), math.radians(b)
    return np.array([math.cos(b) * math.cos(l), math.cos(b) * math.sin(l), math.sin(b)])


def ang(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a, b)), float(np.dot(a, b))))


def lb(v):
    v = np.asarray(v, float); r = np.linalg.norm(v)
    return [round(math.degrees(math.atan2(v[1], v[0])) % 360, 3), round(math.degrees(math.asin(v[2] / r)), 3)]


# the supergalactic axes in Galactic Cartesian (X toward l = 0, Y toward l = 90, Z toward b = 90)
SGX = u(137.37, 0.0); SGZ = u(47.37, 6.32); SGY = np.cross(SGZ, SGX)
SG = np.stack([SGX, SGY, SGZ])                       # rows: SG axes; v_SG = SG @ v_gal, v_gal = SG.T @ v_SG
# the page's 'gal' axes in Galactic Cartesian: x -> l = 270, y -> l = 0, z -> b = 90
PAGE_GAL = np.stack([u(270, 0), u(0, 0), u(0, 90)])  # rows; v_galcart = PAGE_GAL.T @ v_page
PLANCK = {'A_uK': 3362.08, 'A_err': 0.99, 'l': 264.021, 'b': 48.253, 'T0': 2.72548}
V_PLANCK = C_KMS * PLANCK['A_uK'] * 1e-6 / PLANCK['T0']
D_PLANCK = u(PLANCK['l'], PLANCK['b'])


def page_manifest():
    h = (REPO / 'index.html').read_text()
    i = h.find('const M = {'); j = h.find('\n', i)
    if i < 0: raise Blocked('index.html: no manifest (const M = {...})')
    return json.loads(h[i + len('const M = '):j].rstrip(';'))


def d1():
    M = page_manifest(); keys = [s['key'] for s in M['spaces']]
    k = keys.index('lan')                            # the link from 'lan' to the next space ('gal')
    assert keys[k + 1] == 'gal', keys
    L = M['links'][k]; m = np.array(L['M'], float); door = np.array(L['door'], float); mult = float(L['mult'])
    # convention found from the page's own numbers: p_lan = door + R @ p_gal / mult with R's columns = the 'gal' axes in
    # 'lan' coordinates (column-major). Which reading is right is decided by the Sun, which must land at the observer.
    C = json.load(open(REPO / 'source' / 'constants' / 'galactic.json'))
    sun_gal = np.array([0.0, -C['R0_kpc'], C['z_sun_kpc']])
    cands = {'row-major': m.reshape(3, 3), 'column-major': m.reshape(3, 3).T}
    resid = {n: float(np.linalg.norm(door + R @ sun_gal / mult)) for n, R in cands.items()}
    name = min(resid, key=resid.get); R = cands[name]
    axes_page = {ax: R[:, i] for i, ax in enumerate('xyz')}          # each 'gal' axis in 'lan' (SG) coordinates
    axes_ref = {ax: SG @ PAGE_GAL[i] for i, ax in enumerate('xyz')}   # the same axes from the definitions
    dev = {ax: ang(axes_page[ax], axes_ref[ax]) for ax in 'xyz'}
    # Planck's dipole: Galactic -> page 'gal' -> 'lan' by the page, against Galactic -> SG by the definition
    d_gal_page = PAGE_GAL @ D_PLANCK
    d_lan_page = R @ d_gal_page; d_lan_ref = SG @ D_PLANCK
    dev['dipole'] = ang(d_lan_page, d_lan_ref)
    ortho = float(np.abs(R.T @ R - np.eye(3)).max())
    return {'reading': name, 'sun_to_observer_residual_Mpc': resid, 'deviation_deg': {k2: round(v, 5) for k2, v in dev.items()},
            'max_deviation_deg': round(max(dev.values()), 5), 'orthonormality_max_err': ortho,
            'dipole_in_SG_page': [round(float(x), 5) for x in d_lan_page], 'dipole_in_SG_definition': [round(float(x), 5) for x in d_lan_ref],
            'dipole_SGL_SGB_definition_deg': lb(d_lan_ref), 'pass': max(dev.values()) <= 0.1}


def trilinear_centre(grid):
    """the value at the exact centre of an even-sized grid whose cells are centred at (i + 0.5) c - L/2: the mean of
    the 8 central cells (trilinear interpolation there, whatever the axis order)"""
    n = grid.shape[-1]; s = slice(n // 2 - 1, n // 2 + 1)
    return grid[..., s, s, s].reshape(grid.shape[:-3] + (-1,)).mean(-1)


def d2():
    import sys
    sys.path.insert(0, str(find('fitsmini')))
    from fitsmini import read
    vfile = find('cf4', 'CF4_new_64-z008_velocity.fits'); sfile = find('cf4', 'new_CF4pp_mean_std_grids.npz')
    v64 = read(str(vfile))[0][1].astype(np.float64) * 52.0             # components (SGX, SGY, SGZ), km/s (cf4_w2.py)
    v_lg_sg = trilinear_centre(v64)
    z = np.load(sfile)
    std_sg = trilinear_centre(z['v_std']); mean_pp_sg = trilinear_centre(z['v_mean'])   # CF4++ (SGX, SGY, SGZ)
    v_lg = SG.T @ v_lg_sg                                                # Galactic Cartesian
    cov_cf4 = SG.T @ np.diag(std_sg ** 2) @ SG; sig_cf4 = np.sqrt(np.diag(cov_cf4))
    # World 3's model: masses and Andromeda's galactocentric velocity (page frame -> Galactic Cartesian)
    o = json.load(open(REPO / 'data' / 'w3_orbits.json')); P = o['potential']
    m31 = next(ob for ob in o['objs'] if ob['n'] == 'Andromeda (M31)')
    f = P['M_M31'] / (P['M_M31'] + P['M_MW_two_body'])
    v_mw_lg = PAGE_GAL.T @ (-f * np.array(m31['v'], float))
    C = json.load(open(REPO / 'source' / 'constants' / 'galactic.json'))
    U, V, W = C['sun_peculiar_UVW_kms']
    v_tot = C['kms_per_kpc_masyr'] * abs(C['sgra_pm_l_masyr']) * C['R0_kpc']
    v_sun = np.array([U, v_tot, W])
    v_pred = v_lg + v_mw_lg + v_sun
    v_obs = V_PLANCK * D_PLANCK
    sig = np.sqrt(sig_cf4 ** 2 + 100.0 ** 2 + 20.0 ** 2 + 1.5 ** 2)
    chi2 = float(np.sum(((v_pred - v_obs) / sig) ** 2))
    r = lambda a: [round(float(x), 1) for x in a]
    return {'v_LG_CMB_CF4_SG_kms': r(v_lg_sg), 'v_LG_CMB_CF4_gal_kms': r(v_lg), '|v_LG_CF4|': round(float(np.linalg.norm(v_lg)), 1),
            'v_LG_CF4_lb_deg': lb(v_lg), 'CF4pp_std_at_observer_SG_kms': r(std_sg), 'sigma_CF4_gal_kms': r(sig_cf4),
            'CF4pp_mean_at_observer_SG_kms_INFO': r(mean_pp_sg), 'CF4pp_mean_lb_deg_INFO': lb(SG.T @ mean_pp_sg),
            '|CF4pp_mean|_INFO': round(float(np.linalg.norm(mean_pp_sg)), 1),
            'M31_fraction': round(f, 4), 'v_MW_LG_gal_kms': r(v_mw_lg), '|v_MW_LG|': round(float(np.linalg.norm(v_mw_lg)), 1),
            'v_sun_MW_gal_kms': r(v_sun), 'v_pred_gal_kms': r(v_pred), '|v_pred|': round(float(np.linalg.norm(v_pred)), 1),
            'v_pred_lb_deg': lb(v_pred), 'v_planck_gal_kms': r(v_obs), '|v_planck|': round(V_PLANCK, 2),
            'angle_pred_planck_deg': round(ang(v_pred, v_obs), 2), 'sigma_i_kms': r(sig),
            'residual_over_sigma': [round(float(x), 2) for x in (v_pred - v_obs) / sig], 'chi2': round(chi2, 2),
            'chi2_limit_95': 7.81, 'pass': chi2 <= 7.81,
            '_inputs': [str(vfile), str(sfile), str(REPO / 'data' / 'w3_orbits.json'), str(REPO / 'source' / 'constants' / 'galactic.json')]}


def main():
    a = d1()
    try:
        b = d2(); inputs = b.pop('_inputs')
    except Blocked as e:
        b = {'blocked': str(e)}; inputs = []
    inputs = [str(REPO / 'index.html'), str(REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json')] + inputs
    d1p, d2p = a['pass'], b.get('pass')
    verdict = 'BLOCKED' if d2p is None and d1p else ('PASS' if d1p and d2p else 'FAIL')
    summary = (f"D1 frames {'PASS' if d1p else 'FAIL'} (worst axis or dipole {a['max_deviation_deg']} deg, limit 0.1); "
               + (f"D2 motion {'PASS' if d2p else 'FAIL'}: predicted {b['|v_pred|']} km/s toward (l, b) = {b['v_pred_lb_deg']}, "
                  f"Planck {round(V_PLANCK, 1)} km/s toward ({PLANCK['l']}, {PLANCK['b']}), angle {b['angle_pred_planck_deg']} deg, "
                  f"chi2 {b['chi2']} (limit 7.81)" if d2p is not None else 'D2 BLOCKED: ' + b['blocked']))
    record('P2-CMB-DIPOLE', ['FEAT-01', 'W2-01', 'NUM-01'], verdict, summary, {'D1_frames': a, 'D2_motion': b},
           inputs=inputs, tolerance={k: PRE['tests'][k] for k in ('D1_frames', 'D2_motion')},
           limitations=['D2 is not blind: the CF4 velocity at the observer was printed during World 2\'s build (cf4_vel_check.py, cf4_flows.py), not recorded',
                        'the 100 km/s term for the Local Group\'s motion relative to the smoothed flow is an estimate from the local Hubble flow\'s dispersion, not measured for this grid',
                        'World 3\'s masses (MW 7.4e11, M31 1.5e12) set the barycentre term; the published Milky Way-barycentre speed is 62.6 +- 2.6 km/s (Makarov et al. 2025), INFO'],
           notes=['first-order Doppler: v = c A / T0'])


if __name__ == '__main__':
    run('P2-CMB-DIPOLE', ['FEAT-01'], main)
