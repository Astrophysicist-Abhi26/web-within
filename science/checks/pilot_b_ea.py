"""P2-PILOTB-EA (task NOV-02): pilot B's experiment E-A (pre-registration, section 7, step 3): the H1 model's single-
scattering kernel (source/pilot_b/skyglow.py) against four exact solutions in a uniform atmosphere over flat ground,
before any fit. Cases, grid and tolerance: science/prereg/PB-EA_single_scattering.json (fixed before the kernel existed).
Reads no data."""
import json, sys

import numpy as np
from scipy.special import exp1

from common import REPO, record, run

sys.path.insert(0, str(REPO / 'source' / 'pilot_b'))
import skyglow as sg

H = 100.0; DS = np.array([0.5, 2, 10, 50, 150, 300.0]); SIG = 0.1; TOL = 1e-3


def analytic(case, D, beta=None):
    if case == 'A1': return SIG / (4 * np.pi) * np.arctan(H / D) / D
    if case == 'A2': return SIG / (4 * np.pi) * 0.75 / D * (1.5 * np.arctan(H / D) - 0.5 * D * H / (D * D + H * H))
    if case == 'A4': return SIG / (4 * np.pi) * (1 - D / np.sqrt(D * D + H * H)) / D
    if case == 'A3':
        a = beta * D; U = H / D + np.sqrt(1 + (H / D) ** 2); sig = 0.9 * beta
        return sig / (4 * np.pi) * (2 / D) * np.imag(np.exp(-1j * a) * (exp1(a * (1 - 1j)) - exp1(a * (U - 1j))))


def model(case, D, beta=None, grid=None):
    if case == 'A3':
        atm = sg.Atmosphere([{'beta0': beta, 'H': np.inf, 'ssa': 0.9, 'phase': 'iso'}], H)
        return sg.zenith_kernel(D, atm, sg.isotropic, grid)
    atm = sg.Atmosphere([{'beta0': SIG, 'H': np.inf, 'ssa': 1.0, 'phase': 'rayleigh' if case == 'A2' else 'iso'}], H)
    return sg.zenith_kernel(D, atm, sg.lambertian if case == 'A4' else sg.isotropic, grid, transmission=False)


def main():
    pre = json.load(open(REPO / 'science' / 'prereg' / 'PB-EA_single_scattering.json'))
    res = {}; worst = 0.0; fine = sg.height_grid(H, panels=120, q=8)
    for case, betas in (('A1', [None]), ('A2', [None]), ('A4', [None]), ('A3', [0.01, 0.1, 0.5])):
        for beta in betas:
            k = model(case, DS, beta); ka = analytic(case, DS, beta); dev = k / ka - 1
            kd = model(case, DS, beta, fine)
            key = case + ('' if beta is None else f'_beta{beta}')
            res[key] = {'D_km': DS.tolist(), 'K_model': k.tolist(), 'K_analytic': ka.tolist(), 'rel_dev': dev.tolist(),
                        'max_abs_rel_dev': float(np.abs(dev).max()), 'grid_doubled_change_INFO': float(np.abs(kd / k - 1).max())}
            worst = max(worst, float(np.abs(dev).max()))
    ok = worst <= TOL
    summary = (f"single-scattering kernel against four exact solutions (isotropic, Rayleigh, Lambertian lamp; extinction "
               f"0-0.5 per km), D = 0.5-300 km: largest relative deviation {worst:.1e} (limit {TOL:g}); doubling the height grid "
               f"changes K by at most {max(v['grid_doubled_change_INFO'] for v in res.values()):.1e}")
    record('P2-PILOTB-EA', ['NOV-02'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[REPO / 'science' / 'prereg' / 'PB-EA_single_scattering.json', REPO / 'source' / 'pilot_b' / 'skyglow.py'],
           tolerance=pre['tolerance'],
           limitations=[pre['not_tested_here'], 'A1, A2 and A4 switch the transmission off (scattering without extinction) to reach their exact forms.'],
           notes=['The height grid is the kernel\'s production default (60 panels x 8 nodes in ln s from 0.1 m to 100 km).'])


run('P2-PILOTB-EA', ['NOV-02'], main)
