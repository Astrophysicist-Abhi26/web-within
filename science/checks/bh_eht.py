"""P2-BH-EHT (task W4-05): the 1.3 mm image of the Sgr A* model against the Event Horizon Telescope's measurement.

Tolerances fixed before this check first ran: science/prereg/BH-K_kerr.json (E1, E2, K4).
The model (source/sgra/riaf.py on source/sgra/kerr.py): Kerr a = 0.94, inclination 150 deg, RIAF of Broderick et al.
(2009) with T0 = 3e11 K and beta = 10. Its one free number, n0, is set so that the 230 GHz flux is 2.4 Jy. Then:
E1 the image blurred to 20 uas FWHM must have a ring diameter within 4.6 uas of EHT's 51.8 uas (Sgr A* Paper I);
E2 (INFO) the fluxes at 86 and 345 GHz; K4 (INFO) the flux with the step factor halved and doubled.
The images are saved for the GPU comparison (P2-BH-GPU)."""
import json, sys, time
import numpy as np
from scipy.optimize import brentq
from common import record, run, REPO
sys.path.insert(0, str(REPO / 'source' / 'sgra'))
import riaf as RF

PRE = REPO / 'science' / 'prereg' / 'BH-K_kerr.json'
OUT = REPO / 'science' / 'evidence' / 'P2-BH-EHT'
A, INC, EPS, FOV = 0.94, np.radians(150.0), 0.01, 20.0
F230, NU = 2.4, [8.6e10, 2.3e11, 3.45e11]


def main():
    sgr = RF.SgrA()
    t0 = time.time()
    cache = {}
    def flux(logn, npix=96, eps=EPS, fov=FOV):
        key = (round(logn, 6), npix, eps, fov)
        if key not in cache:
            cache[key] = RF.render(RF.RIAF(10 ** logn, a=A), sgr, INC, [2.3e11], fov=fov, npix=npix, eps=eps)['flux_Jy'][0]
        return cache[key]
    logn = brentq(lambda q: np.log(flux(q)) - np.log(F230), 6.8, 7.4, xtol=1e-4)
    # the final image at full resolution, all three frequencies; one more secant step if it is off by more than 1%
    fin = RF.render(RF.RIAF(10 ** logn, a=A), sgr, INC, NU, fov=FOV, npix=192, eps=EPS)
    if abs(fin['flux_Jy'][1] / F230 - 1) > 0.01:
        f1 = fin['flux_Jy'][1]; logn2 = logn + 0.02
        f2 = RF.render(RF.RIAF(10 ** logn2, a=A), sgr, INC, [2.3e11], fov=FOV, npix=192, eps=EPS)['flux_Jy'][0]
        logn = logn + (np.log(F230) - np.log(f1)) * 0.02 / (np.log(f2) - np.log(f1))
        fin = RF.render(RF.RIAF(10 ** logn, a=A), sgr, INC, NU, fov=FOV, npix=192, eps=EPS)
    n0 = 10 ** logn
    I230 = fin['I'][1]
    # K4: convergence with the step factor; field-of-view check
    k4 = {f'eps_{e}': float(flux(logn, eps=e)) for e in (EPS / 2, EPS, EPS * 2)}
    k4['rel_change_half'] = k4[f'eps_{EPS / 2}'] / k4[f'eps_{EPS}'] - 1
    k4['rel_change_double'] = k4[f'eps_{EPS * 2}'] / k4[f'eps_{EPS}'] - 1
    k4['fov_30M_vs_20M'] = float(flux(logn, fov=30.0) / flux(logn, fov=FOV) - 1)
    # E1: ring diameter of the blurred image
    rings = {}
    for fw in (15.0, 20.0, 25.0):
        b = RF.gauss_blur(I230, fin['pix_uas'], fw)
        d, sd, c = RF.ring_diameter(b, fin['pix_uas'])
        rings[f'{fw:.0f}uas'] = {'diameter_uas': d, 'peak_radius_std_uas': sd, 'centre_offset_uas': c}
    d20 = rings['20uas']['diameter_uas']
    b20 = RF.gauss_blur(I230, fin['pix_uas'], 20.0)
    dfix = RF.ring_diameter(b20, fin['pix_uas'], fixed_centre=True)
    dm, mpar = RF.mring_fit(b20, fin['pix_uas'], 20.0)
    info_est = {'centre_fixed_at_hole_uas': dfix[0], 'mring_fit_diameter_uas': dm, 'mring_params': mpar}
    e1 = {'diameter_uas': d20, 'eht_uas': 51.8, 'eht_sigma_uas': 2.3, 'difference_uas': d20 - 51.8, 'pass': bool(abs(d20 - 51.8) <= 4.6), 'all_blurs': rings,
          'estimator': 'REX-like in the 15-45 uas annulus, centre within 10 uas of the hole (BH-K amendment 1)', 'other_estimators_INFO': info_est}
    unbl = RF.ring_diameter(I230, fin['pix_uas'])
    Tb = RF.brightness_temperature(I230, 2.3e11)
    np.savez_compressed(OUT.parent / 'P2-BH-EHT_reference_images.npz', I=fin['I'], nus=fin['nus'], pix_M=fin['pix_M'], pix_uas=fin['pix_uas'],
                        fov_M=FOV, a=A, inc_deg=150.0, n0=n0, T0=3e11, beta=10.0, eps=EPS, fate=fin['fate'], tau=fin['tau'])
    res = {'n0_cm3': n0, 'flux_Jy_86_230_345': [float(x) for x in fin['flux_Jy']], 'image': {'npix': 192, 'fov_M': FOV, 'pix_uas': fin['pix_uas']},
           'peak_brightness_temperature_K_230GHz': float(Tb.max()), 'max_optical_depth_230GHz': float(fin['tau'][1].max()),
           'nontimelike_density_fraction': fin['bad_fraction'], 'unblurred_ring_diameter_uas': unbl[0],
           'E1': e1, 'E2_INFO': {'flux_86GHz_Jy': float(fin['flux_Jy'][0]), 'flux_345GHz_Jy': float(fin['flux_Jy'][2]),
                                 'note': 'reported without a pass mark; published spectra to be compared when read in full'},
           'K4_INFO': k4, 'seconds': round(time.time() - t0, 1)}
    summary = (f"n0 = {n0:.3e} cm^-3 gives {fin['flux_Jy'][1]:.3f} Jy at 230 GHz; ring diameter at 20 uas blur {d20:.2f} uas vs EHT 51.8 +- 2.3 "
               f"({'PASS' if e1['pass'] else 'FAIL'}); 86/345 GHz {fin['flux_Jy'][0]:.2f}/{fin['flux_Jy'][2]:.2f} Jy (INFO); flux change with step x0.5/x2: "
               f"{k4['rel_change_half']:+.1e}/{k4['rel_change_double']:+.1e} (INFO)")
    record('P2-BH-EHT', ['W4-05'], 'PASS' if e1['pass'] else 'FAIL', summary, res,
           inputs=[PRE, REPO / 'source/sgra/kerr.py', REPO / 'source/sgra/riaf.py'], tolerance=json.loads(PRE.read_text())['tests']['E1_ring'],
           limitations=['A time-averaged semi-analytic RIAF, not a GRMHD flow: no turbulence, no MAD dynamics, no variability.',
                        'Unpolarized, isotropic thermal synchrotron; no non-thermal electrons.',
                        'The ring diameter is measured on our model image with a Gaussian blur, not by imaging synthetic EHT data with the EHT pipelines.'])

run('P2-BH-EHT', ['W4-05'], main)
