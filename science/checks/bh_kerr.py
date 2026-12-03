"""P2-BH-KERR (task W4-05): the Kerr ray tracer of Sgr A* (source/sgra/kerr.py) against exact and independent results.

Tolerances were fixed before this check first ran: science/prereg/BH-K_kerr.json (tests K1-K3).
K1  the capture boundary (the shadow's edge) against Bardeen's (1973) exact critical curve, 16 cases;
K2  200 rays traced again by an independent code (Boyer-Lindquist coordinates, Carter's form, scipy DOP853);
K3  the invariants H, L_z and Carter's Q along those rays.
Production settings of the reference tracer: step factor eps = 0.005, camera at R = 1e5 M."""
import json, sys, time
import numpy as np
from common import record, run, REPO
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import kerr as K

PRE = REPO / 'science' / 'prereg' / 'BH-K_kerr.json'
EPS, R = 0.005, 1.0e5


def k1():
    spins, incs = [0.0, 0.5, 0.94, 0.998], [17.0, 60.0, 90.0, 150.0]
    ang = np.arange(72) * 5.0 * np.pi / 180
    cases = [(a, i) for a in spins for i in incs]
    A = np.repeat([c[0] for c in cases], ang.size); I = np.radians(np.repeat([c[1] for c in cases], ang.size))
    PS = np.tile(ang, len(cases))
    lo, hi = np.full(A.size, 0.3), np.full(A.size, 12.0)
    t0 = time.time()
    while np.max(hi - lo) > 1e-6:
        m = 0.5 * (lo + hi)
        X, P = K.far_rays(m * np.cos(PS), m * np.sin(PS), I, A, R=R)
        f = K.trace(X, P, A, eps=EPS, n_cross=0, max_steps=200000)['fate']
        if np.any(f < 0): raise RuntimeError('a ray ran out of steps during the bisection')
        lo, hi = np.where(f == 1, m, lo), np.where(f == 1, hi, m)
    rho = 0.5 * (lo + hi)
    out, worst = [], 0.0
    for k, (a, i) in enumerate(cases):
        al, be = K.bardeen_curve(a, np.radians(i))
        ps = np.mod(np.arctan2(be, al), 2 * np.pi); rr = np.hypot(al, be); o = np.argsort(ps)
        ps, rr = ps[o], rr[o]
        ex = np.interp(ang, np.concatenate([ps - 2 * np.pi, ps, ps + 2 * np.pi]), np.concatenate([rr, rr, rr]))
        num = rho[k * 72:(k + 1) * 72]
        dev = np.max(np.abs(num / ex - 1)); worst = max(worst, dev)
        out.append({'a': a, 'inclination_deg': i, 'max_rel_dev': float(dev), 'rho_exact_min_max': [float(ex.min()), float(ex.max())],
                    'rho_num_min_max': [float(num.min()), float(num.max())]})
    return {'cases': out, 'worst_rel_dev': float(worst), 'tolerance': 2e-3, 'pass': bool(worst <= 2e-3), 'seconds': round(time.time() - t0, 1)}


def k2_k3():
    a, inc = 0.94, np.radians(150.0)
    rng = np.random.default_rng(1)
    al, be = rng.uniform(-9, 9, 200), rng.uniform(-9, 9, 200)
    X0, P0 = K.far_rays(al, be, inc, a, R=R)
    t0 = time.time()
    res = K.trace(X0, P0, a, eps=EPS, n_cross=2, max_steps=200000)
    t_ks = time.time() - t0
    # distance of each ray from the critical curve (screen plane)
    ca, cb = K.bardeen_curve(a, inc)
    dcrit = np.min(np.hypot(al[:, None] - ca[None, :], be[:, None] - cb[None, :]), axis=1)
    # invariants (K3)
    H0, H1 = K.ks_H(X0, P0, -a), K.ks_H(res['X'], res['P'], -a)
    Lz0, Lz1 = X0[0] * P0[2] - X0[1] * P0[1], res['X'][0] * res['P'][2] - res['X'][1] * res['P'][1]
    r0, th0, Pb0 = K.ks_to_bl(X0, P0, a)
    Q0 = K.carter_Q(th0, Pb0, a)
    # Bardeen's constants for the arriving photon: L_z = -alpha sin i, Q = beta^2 + (alpha^2 - a^2) cos^2 i
    Lz_b, Q_b = -al * np.sin(inc), be ** 2 + (al ** 2 - a * a) * np.cos(inc) ** 2
    Qdrift, Ldrift = [], []
    for k in range(2):
        st = res['cross_state'][k]
        ok = ~np.isnan(st[0])
        if ok.any():
            rr, tt, Pb = K.ks_to_bl(st[0:3, ok], st[3:7, ok], a)
            Qdrift.append(np.abs(K.carter_Q(tt, Pb, a) / Q0[ok] - 1))
            Ldrift.append(np.abs((st[0, ok] * st[5, ok] - st[1, ok] * st[4, ok]) / Lz0[ok] - 1))
    Qd, Ld = np.concatenate(Qdrift), np.concatenate(Ldrift + [np.abs(Lz1 / Lz0 - 1)])
    k3 = {'max_abs_H_start': float(np.max(np.abs(H0))), 'max_abs_H_end': float(np.max(np.abs(H1))),
          'max_rel_drift_Lz': float(np.max(Ld)), 'max_rel_drift_Q_at_crossings': float(np.max(Qd)),
          'camera_vs_bardeen_Lz_max_rel': float(np.max(np.abs(-Lz0 / Lz_b - 1))),
          'camera_vs_bardeen_Q_max_abs': float(np.max(np.abs(Q0 - Q_b)))}
    k3['pass'] = bool(k3['max_abs_H_end'] <= 1e-8 and k3['max_rel_drift_Lz'] <= 1e-5 and k3['max_rel_drift_Q_at_crossings'] <= 1e-5)
    # the independent code (K2)
    t0 = time.time()
    fate_bl, cr_bl, g_bl = np.full(200, -9), np.full((2, 200), np.nan), np.full(200, np.nan)
    for j in range(200):
        f, ys = K.bl_trace(r0[j], th0[j], Pb0[:, j], a)
        fate_bl[j] = f
        for k in range(min(2, len(ys))):
            cr_bl[k, j] = ys[k][0]
        if len(ys):
            r, th, pr, pth = ys[0]
            ut, ur, up, okf = K.flow_u_bl(np.array([r]), np.array([np.pi / 2]), a)
            if okf[0]:
                g_bl[j] = 1.0 / (Pb0[0, j] * ut[0] + pr * ur[0] + Pb0[3, j] * up[0])
    t_bl = time.time() - t0
    st = res['cross_state'][0]
    ok = ~np.isnan(st[0])
    g_ks = np.full(200, np.nan)
    E, okf, _, _ = K.fluid_energy(st[0:3, ok], st[3:7, ok], a)
    g_ks[np.where(ok)[0]] = np.where(okf, 1 / E, np.nan)
    far = dcrit > 0.01
    same_fate = np.mean(res['fate'][far] == fate_bl[far])
    d1 = np.abs(res['cross_r'][0] / cr_bl[0] - 1); d2 = np.abs(res['cross_r'][1] / cr_bl[1] - 1)
    dg = np.abs(g_ks / g_bl - 1)
    both1 = ~np.isnan(d1); both2 = ~np.isnan(d2); bothg = ~np.isnan(dg)
    mism1 = int(np.sum(np.isnan(res['cross_r'][0]) != np.isnan(cr_bl[0])))
    k2 = {'rays': 200, 'rays_farther_than_0.01M_from_critical_curve': int(far.sum()), 'same_fate_fraction': float(same_fate),
          'fates_ks_captured_escaped_unfinished': [int(np.sum(res['fate'] == 1)), int(np.sum(res['fate'] == 0)), int(np.sum(res['fate'] < 0))],
          'first_crossing_pairs': int(both1.sum()), 'first_crossing_present_in_one_code_only': mism1,
          'first_crossing_max_rel_diff': float(np.max(d1[both1])), 'second_crossing_pairs': int(both2.sum()),
          'second_crossing_max_rel_diff': float(np.max(d2[both2])) if both2.any() else None,
          'redshift_pairs': int(bothg.sum()), 'redshift_max_rel_diff': float(np.max(dg[bothg])),
          'redshift_range': [float(np.nanmin(g_ks)), float(np.nanmax(g_ks))],
          'seconds_ks': round(t_ks, 1), 'seconds_bl': round(t_bl, 1)}
    k2['pass'] = bool(same_fate == 1.0 and k2['first_crossing_max_rel_diff'] <= 1e-4 and (k2['second_crossing_max_rel_diff'] or 0) <= 1e-4
                      and k2['redshift_max_rel_diff'] <= 1e-4)
    return k2, k3


def main():
    r1 = k1()
    r2, r3 = k2_k3()
    ok = r1['pass'] and r2['pass'] and r3['pass']
    summary = (f"K1 shadow edge vs Bardeen: worst {r1['worst_rel_dev']:.1e} (tol 2e-3) {'PASS' if r1['pass'] else 'FAIL'}; "
               f"K2 second code: fate {r2['same_fate_fraction']:.3f}, crossings {r2['first_crossing_max_rel_diff']:.1e}/"
               f"{(r2['second_crossing_max_rel_diff'] or 0):.1e}, g {r2['redshift_max_rel_diff']:.1e} {'PASS' if r2['pass'] else 'FAIL'}; "
               f"K3 |H| {r3['max_abs_H_end']:.1e}, L_z {r3['max_rel_drift_Lz']:.1e}, Q {r3['max_rel_drift_Q_at_crossings']:.1e} {'PASS' if r3['pass'] else 'FAIL'}")
    record('P2-BH-KERR', ['W4-05'], 'PASS' if ok else 'FAIL', summary, {'K1': r1, 'K2': r2, 'K3': r3, 'settings': {'eps': EPS, 'R': R}},
           inputs=[PRE, REPO / 'source/sgra/kerr.py'], tolerance=json.loads(PRE.read_text())['tests'],
           limitations=['The second code shares the camera set-up (initial states are transformed from the same Kerr-Schild ones); the camera itself is tested by Bardeen\'s constants (K3 camera_vs_bardeen) and by K1.',
                        'K1 tests rays from a distant observer (R = 1e5 M); cameras close to the hole are not covered by these tests.'])

run('P2-BH-KERR', ['W4-05'], main)
