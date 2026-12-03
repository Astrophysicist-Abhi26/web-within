"""P2-BH-SUBK (task W4-06): the sub-Keplerian flow of Pu, Akiyama & Asada (2016) in the Sgr A* model, against the EHT.

Pre-registered in science/prereg/W4-06_subkeplerian.json (committed 866c8b6 before any code for this flow existed).
F1 checks the flow's code (normalization, the Keplerian and free-fall limits). E1: the 230 GHz image, normalized to
2.4 Jy and blurred to 20 microarcseconds, must have an m-ring diameter within 4.6 of the EHT's 51.8 microarcseconds.
E2 (INFO) the 86 and 345 GHz fluxes; E3 (INFO) the same measurements for pure free fall. Everything else is the W4-05
model of P2-BH-EHT. The images are saved for the GPU comparison (P2-BH-GPU)."""
import json, sys, time
import numpy as np
from scipy.optimize import brentq
from common import record, run, REPO
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import kerr as K
import riaf as RF

PRE = REPO / 'science' / 'prereg' / 'W4-06_subkeplerian.json'
NPZ = REPO / 'science' / 'evidence' / 'P2-BH-SUBK_reference_images.npz'
A, INC, EPS, FOV = 0.94, np.radians(150.0), 0.01, 20.0
F230, NU = 2.4, [8.6e10, 2.3e11, 3.45e11]
FLOW, FREE = (0.5, 0.5), (0.0, 0.0)


def f1():
    r = np.geomspace(K.horizon(A) + 0.05, 100, 200); th = np.linspace(0.05, np.pi - 0.05, 60)
    R, T = (m.ravel() for m in np.meshgrid(r, th))
    gtt, gtp, gpp, grr, S, D = K.bl_metric(R, T, A)
    norm = lambda u: gtt * u[0] ** 2 + 2 * gtp * u[0] * u[2] + gpp * u[2] ** 2 + grr * u[1] ** 2
    leg, one, sub, free = K.flow_u_bl(R, T, A), K.flow_u_bl(R, T, A, 1.0, 1.0), K.flow_u_bl(R, T, A, *FLOW), K.flow_u_bl(R, T, A, *FREE)
    out = {}
    for name, u in (('subkeplerian', sub), ('free_fall', free), ('alpha_beta_1', one)):
        out[f'max_abs_norm_plus_1_{name}'] = float(np.abs(norm(u)[u[3]] + 1).max()); out[f'timelike_fraction_{name}'] = float(u[3].mean())
    ok = leg[3] & one[3]
    out['alpha_beta_1_vs_w405_max_rel'] = float(max(np.max(np.abs(one[i][ok] - leg[i][ok]) / np.maximum(np.abs(leg[i][ok]), 1e-300)) for i in range(3)))
    ut, ur, up, okf = free
    out['free_fall_max_abs_E_minus_1'] = float(np.abs(-(gtt * ut + gtp * up) - 1)[okf].max())
    out['free_fall_max_abs_u_phi'] = float(np.abs(gtp * ut + gpp * up)[okf].max())
    out['pass'] = bool(max(out['max_abs_norm_plus_1_subkeplerian'], out['max_abs_norm_plus_1_free_fall'], out['max_abs_norm_plus_1_alpha_beta_1']) <= 1e-10
                       and out['alpha_beta_1_vs_w405_max_rel'] <= 1e-12 and out['free_fall_max_abs_E_minus_1'] <= 1e-9 and out['free_fall_max_abs_u_phi'] <= 1e-9)
    return out


def model_image(flow, nus, sgr, t0):
    cache = {}
    def flux(logn, npix=96):
        key = (round(logn, 6), npix)
        if key not in cache:
            cache[key] = RF.render(RF.RIAF(10 ** logn, a=A, flow=flow), sgr, INC, [2.3e11], fov=FOV, npix=npix, eps=EPS)['flux_Jy'][0]
        return cache[key]
    logn = brentq(lambda q: np.log(flux(q)) - np.log(F230), 6.0, 8.5, xtol=1e-4)
    fin = RF.render(RF.RIAF(10 ** logn, a=A, flow=flow), sgr, INC, nus, fov=FOV, npix=192, eps=EPS)
    i230 = list(nus).index(2.3e11)
    if abs(fin['flux_Jy'][i230] / F230 - 1) > 0.01:                 # the 96-pixel normalization, refined at 192 pixels
        f1_ = fin['flux_Jy'][i230]; logn2 = logn + 0.02
        f2_ = RF.render(RF.RIAF(10 ** logn2, a=A, flow=flow), sgr, INC, [2.3e11], fov=FOV, npix=192, eps=EPS)['flux_Jy'][0]
        logn = logn + (np.log(F230) - np.log(f1_)) * 0.02 / (np.log(f2_) - np.log(f1_))
        fin = RF.render(RF.RIAF(10 ** logn, a=A, flow=flow), sgr, INC, nus, fov=FOV, npix=192, eps=EPS)
    print(f'  flow {flow}: n0 = {10 ** logn:.4e}, {time.time() - t0:.0f} s', flush=True)
    return 10 ** logn, fin, i230


def rings(I, pix):
    out = {}
    for fw in (15.0, 20.0, 25.0):
        b = RF.gauss_blur(I, pix, fw)
        dm, par = RF.mring_fit(b, pix, fw)
        out[f'{fw:.0f}uas'] = {'mring_diameter_uas': dm, 'mring': par}
    b20 = RF.gauss_blur(I, pix, 20.0)
    d, sd, c = RF.ring_diameter(b20, pix)
    out['20uas_INFO_other'] = {'bhk_e1_estimator_uas': d, 'bhk_e1_centre_offset_uas': c, 'centre_fixed_at_hole_uas': RF.ring_diameter(b20, pix, fixed_centre=True)[0]}
    out['unblurred_ring_diameter_uas'] = RF.ring_diameter(I, pix)[0]
    return out


def main():
    t0 = time.time()
    sgr = RF.SgrA()
    F1 = f1()
    n0, fin, i230 = model_image(FLOW, NU, sgr, t0)
    R = rings(fin['I'][i230], fin['pix_uas'])
    d20 = R['20uas']['mring_diameter_uas']
    e1 = {'mring_diameter_uas': d20, 'eht_uas': 51.8, 'eht_sigma_uas': 2.3, 'difference_uas': d20 - 51.8, 'pass': bool(abs(d20 - 51.8) <= 4.6),
          'asymmetry_m_INFO': R['20uas']['mring']['m'], 'all': R}
    nf, finf, jf = model_image(FREE, [2.3e11], sgr, t0)
    Rf = rings(finf['I'][jf], finf['pix_uas'])
    np.savez_compressed(NPZ, I=fin['I'], nus=fin['nus'], pix_M=fin['pix_M'], pix_uas=fin['pix_uas'], fov_M=FOV, a=A, inc_deg=150.0, n0=n0, T0=3e11,
                        beta=10.0, eps=EPS, fate=fin['fate'], tau=fin['tau'], flow_alpha=FLOW[0], flow_beta=FLOW[1])
    res = {'F1_flow_code': F1, 'n0_cm3': n0, 'flux_Jy_86_230_345': [float(x) for x in fin['flux_Jy']],
           'image': {'npix': 192, 'fov_M': FOV, 'pix_uas': fin['pix_uas']}, 'nontimelike_density_fraction': fin['bad_fraction'],
           'peak_brightness_temperature_K_230GHz': float(RF.brightness_temperature(fin['I'][i230], 2.3e11).max()),
           'E1': e1, 'E2_INFO': {'flux_86GHz_Jy': float(fin['flux_Jy'][0]), 'flux_345GHz_Jy': float(fin['flux_Jy'][2])},
           'E3_free_fall_INFO': {'n0_cm3': nf, 'mring_diameter_20uas': Rf['20uas']['mring_diameter_uas'], 'asymmetry_m': Rf['20uas']['mring']['m'], 'rings': Rf},
           'W405_keplerian_for_comparison': 'P2-BH-EHT: m-ring 39.2 uas, m = 0.75 (INFO estimator there)', 'seconds': round(time.time() - t0, 1)}
    ok = F1['pass'] and e1['pass']
    summary = (f"F1 flow code {'PASS' if F1['pass'] else 'FAIL'}; n0 = {n0:.3e} cm^-3 gives {fin['flux_Jy'][1]:.3f} Jy; at 20 uas the m-ring is "
               f"{d20:.2f} uas vs EHT 51.8 +- 2.3 ({'PASS' if e1['pass'] else 'FAIL'}), asymmetry m = {e1['asymmetry_m_INFO']:.2f} (W4-05 Keplerian: 39.2, 0.75); "
               f"86/345 GHz {fin['flux_Jy'][0]:.2f}/{fin['flux_Jy'][2]:.2f} Jy (INFO); free fall {Rf['20uas']['mring_diameter_uas']:.1f} uas, m = {Rf['20uas']['mring']['m']:.2f} (INFO)")
    pre = json.loads(PRE.read_text())
    record('P2-BH-SUBK', ['W4-06'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[PRE, REPO / 'source/sgra/kerr.py', REPO / 'source/sgra/riaf.py'], tolerance=pre['tests']['F1_flow_code'] + ' | ' + pre['tests']['E1_ring'],
           limitations=['A time-averaged semi-analytic flow with parameters from Pu et al. (2016), not a GRMHD flow and not fitted to EHT data.',
                        'Unpolarized, isotropic thermal synchrotron; no non-thermal electrons.',
                        'The ring is measured on the model image with a Gaussian blur, not by imaging synthetic EHT data with the EHT pipelines.',
                        'Where the W4-05 Keplerian flow is not timelike the sub-Keplerian velocity is undefined and the point carries no emission (counted in nontimelike_density_fraction).'])


run('P2-BH-SUBK', ['W4-06'], main)
