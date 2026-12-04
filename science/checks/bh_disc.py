"""P2-BH-DISC (task W4-07): the thin-disc counterfactual's physics, before it is drawn.

Tests and tolerances fixed beforehand in science/prereg/W4-07_thin_disc.json:
  D1 Page & Thorne's energy conservation: integral of 4 pi r F E dr = 1 - E_isco (relative 1e-6), F(r_isco) = 0,
     Newtonian limit at r = 1e5 (relative 1e-3), for a = 0, 0.5, 0.94, 0.998;
  D2 every disc pixel's redshift against the closed form g = 1/(u^t (1 - Omega lambda)), lambda = -alpha sin i,
     at i = 0.5 and 80 deg (CPU reference: 99th percentile within 2e-3);
  D3 the Planckian radiator at 2856 K (CIE illuminant A) at (0.44758, 0.40745) within 5e-4, with the page's 10 nm sums.
The GPU parts of D2 and D4 run in bh_disc_gpu.py once the page draws the disc."""
import sys, json
import numpy as np
from scipy import integrate
from common import record, REPO, sha256
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import kerr as K
import disc as DS

PRE = REPO / 'science' / 'prereg' / 'W4-07_thin_disc.json'
OUT = REPO / 'science' / 'evidence' / 'P2-BH-DISC_reference_images.npz'


def d1():
    rows = {}
    ok = True
    for a in (0.0, 0.5, 0.94, 0.998):
        ri = K.r_isco(a)
        E = lambda r: K.circ_EL(r, a)[0]
        f = lambda lr: 4 * np.pi * np.exp(lr) ** 2 * 3 / (8 * np.pi) * DS.phi_pt(np.exp(lr), a) * E(np.exp(lr))   # dr = r dlnr
        val, err = integrate.quad(f, np.log(ri), np.log(1e6), limit=400, epsabs=0, epsrel=1e-12)
        # the tail beyond 1e6: F ~ 3/(8 pi r^3), E ~ 1 -> integral of 4 pi r * 3/(8 pi r^3) dr = 1.5 / r
        val += 1.5 / 1e6
        eta = 1 - K.circ_EL(ri, a)[0]
        f_in = float(DS.phi_pt(ri, a))
        # amended after the first run (prereg 'amendments_after_runs'): the approach to the Newtonian flux is ~ r^-1/2
        newt = {f'{rr:.0e}': float(DS.phi_pt(rr, a) * rr ** 3) for rr in (1e5, 1e7, 1e9)}
        dev = [abs(v - 1) for v in newt.values()]
        rel = abs(val / eta - 1)
        good = rel < 1e-6 and abs(f_in) < 1e-12 and dev[2] < 1e-3 and dev[0] > dev[1] > dev[2]
        ok &= good
        rows[str(a)] = {'integral': val, 'one_minus_E_isco': eta, 'rel_dev': rel, 'F_at_isco': f_in, 'F_over_newtonian': newt, 'pass': good}
    return ok, rows


def d2():
    disc = DS.Disc()
    res, ok, imgs = {}, True, {}
    for inc_deg in (0.5, 80.0):
        im = DS.render_far(disc, np.radians(inc_deg), half=20.0, npix=96, R=3000.0, eps=0.01)
        h = im['hit']
        ut, Om = DS.ut_circ(im['r'][h], disc.a)
        lam = -im['alpha'][h] * np.sin(np.radians(inc_deg))
        g_ex = 1.0 / (ut * (1 - Om * lam))
        dev = np.abs(im['g'][h] / g_ex - 1)
        p99 = float(np.percentile(dev, 99))
        good = p99 < 2e-3 and h.sum() > 100
        ok &= good
        res[f'inc_{inc_deg:g}'] = {'disc_pixels': int(h.sum()), 'p99_rel_dev': p99, 'max_rel_dev': float(dev.max()), 'median_rel_dev': float(np.median(dev)), 'pass': good,
                                   'g_range': [float(np.nanmin(im['g'])), float(np.nanmax(im['g']))], 'T_obs_range_K': [float(np.nanmin(im['T_obs'])), float(np.nanmax(im['T_obs']))]}
        for k in ('hit', 'r', 'g', 'T_obs'):
            imgs[f'{k}_{inc_deg:g}'] = im[k]
    return ok, res, imgs, disc


def d3():
    lam, cm = DS.cmf(10)
    X, Y, Z = DS.xyz_blackbody(2856.0, step=10)[0]
    x, y = X / (X + Y + Z), Y / (X + Y + Z)
    X1, Y1, Z1 = DS.xyz_blackbody(2856.0, step=5)[0]
    Xi, Yi, Zi = DS.xyz_blackbody(1e9, step=10)[0]
    good = abs(x - 0.44758) < 5e-4 and abs(y - 0.40745) < 5e-4
    return good, {'xy_2856K_10nm': [x, y], 'xy_2856K_5nm_INFO': [X1 / (X1 + Y1 + Z1), Y1 / (X1 + Y1 + Z1)], 'reference': [0.44758, 0.40745],
                  'dx': x - 0.44758, 'dy': y - 0.40745, 'pass': good, 'xy_T_1e9K_INFO': [Xi / (Xi + Yi + Zi), Yi / (Xi + Yi + Zi)]}


def main():
    ok1, r1 = d1()
    ok3, r3 = d3()
    ok2, r2, imgs, disc = d2()
    np.savez_compressed(OUT, **imgs)
    info = {'Mdot_Edd_Msun_per_yr': disc.mdot_edd_gs * 3.15576e7 / DS.MSUN, 'default_Mdot_Msun_per_yr': disc.mdot * 3.15576e7 / DS.MSUN,
            'T_max_K_default': float(np.nanmax(disc.T(np.geomspace(disc.r_in, 50, 4000)))),
            'r_of_T_max': float(np.geomspace(disc.r_in, 50, 4000)[np.nanargmax(disc.T(np.geomspace(disc.r_in, 50, 4000)))]),
            'L_inf_erg_s_default': disc.luminosity(), 'r_isco': disc.r_in}
    for md in (1e-3, 0.1, 0.3):
        dd = DS.Disc(mdot_edd=md)
        info[f'T_max_K_at_{md:g}_Edd'] = float(np.nanmax(dd.T(np.geomspace(dd.r_in, 50, 4000))))
    verdict = 'PASS' if (ok1 and ok2 and ok3) else 'FAIL'
    record('P2-BH-DISC', ['W4-07'], verdict,
           f"D1 Page-Thorne energy identity {'PASS' if ok1 else 'FAIL'}; D2 redshift closed form (CPU) {'PASS' if ok2 else 'FAIL'}; "
           f"D3 illuminant A chromaticity {'PASS' if ok3 else 'FAIL'} ({r3['xy_2856K_10nm'][0]:.5f}, {r3['xy_2856K_10nm'][1]:.5f})",
           {'D1': r1, 'D2_cpu': r2, 'D3': r3, 'disc_INFO': info},
           inputs=[PRE, REPO / 'source/sgra/disc.py', REPO / 'source/sgra/kerr.py', REPO / 'source/sgra/cie1931_2deg.json', OUT],
           tolerance=json.load(open(PRE))['tests'],
           limitations=['D2 and D4 on the GPU run separately (bh_disc_gpu.py)', 'local blackbody without colour correction or limb darkening',
                        'the disc is a counterfactual: Sgr A* has no thin disc today'])


if __name__ == '__main__':
    main()
