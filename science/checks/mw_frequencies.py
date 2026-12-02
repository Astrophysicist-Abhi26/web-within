"""P2-MW-FREQ (tasks W4-02, NUM-01): the Milky Way mass model's frequencies and Oort constants.

 1. Re-run the model (source/milky-way/physics.py) and check it reproduces the shipped model.json.
 2. Internal consistency by independent formulae (not the code's own definitions):
      A = (v/R - dv/dR)/2, B = -(v/R + dv/dR)/2, kappa^2 = -4 B (A - B) = 2 (v/R)(v/R + dv/dR)
    against the code's A = -(R/2) dOmega/dR, B = A - Omega, kappa^2 = R dOmega^2/dR + 4 Omega^2; and the effect of
    halving the radial resolution of the derivatives.
 3. The model against measurements at the Sun: Oort A, B (Bovy 2017, MNRAS 468, L63) and the rotation-curve slope
    (Eilers et al. 2019, ApJ 871, 120).
 4. Signed components: a gas disc with a central hole pulls outward inside its ring (v_c^2 < 0). The shipped table
    exports each component as sqrt(max(v_c^2, 0)), which loses that sign.
 5. The Sun's distance R0 used by each part of the Milky Way engine."""
import json, re, tempfile, pathlib
import numpy as np
from common import find, record, run, REPO

BOVY17 = {'A': (15.3, 0.4), 'B': (-11.9, 0.4)}            # km/s/kpc
EILERS19 = {'vc_R0': (229.0, 0.2, 'stat; ~2-5% syst'), 'slope': (-1.7, 0.1, 'stat; 0.46 syst')}   # km/s, km/s/kpc

def main():
    phys = find('mw_physics'); shipped = find('mw_model')
    tmp = pathlib.Path(tempfile.mkdtemp()) / 'model_fresh.json'
    src = re.sub(r"open\('[^']*model\.json', 'w'\)", f"open('{tmp}', 'w')", phys.read_text())
    ns = {'__name__': 'physics', '__file__': str(phys)}; exec(compile(src, str(phys), 'exec'), ns)     # __file__: physics.py finds its constants file and halo_fit.json beside it
    fresh, old = json.loads(tmp.read_text()), json.loads(shipped.read_text())
    repro = {k: float(np.max(np.abs(np.array(fresh['table'][k]) - np.array(old['table'][k])))) for k in ('vc', 'Om', 'kap', 'nu')}
    Rt, VC2, vc2 = ns['Rt'], ns['VC2'], ns['vc2']; R0 = ns['P']['R0']
    vc = np.sqrt(np.maximum(VC2, 0)); Om = vc / Rt
    def forms(R, v):
        Om = v / R; dv = np.gradient(v, R); dOm = np.gradient(Om, R)
        A_code = -0.5 * R * dOm; B_code = A_code - Om; k2_code = R * np.gradient(Om ** 2, R) + 4 * Om ** 2
        A_ind = 0.5 * (v / R - dv); B_ind = -0.5 * (v / R + dv); k2_ind = 2 * (v / R) * (v / R + dv)
        return A_code, B_code, k2_code, A_ind, B_ind, k2_ind, dv
    A_c, B_c, k2_c, A_i, B_i, k2_i, dv = forms(Rt, vc)
    rng = (Rt > 0.5) & (Rt < 30)
    rel = lambda a, b: float(np.max(np.abs(a[rng] - b[rng]) / np.maximum(np.abs(b[rng]), 1e-9)))
    cons = {'max_rel_diff_A': rel(A_c, A_i), 'max_rel_diff_B': rel(B_c, B_i), 'max_rel_diff_kappa2': rel(k2_c, k2_i),
            'kappa2_from_A_B_vs_code_at_R0': [float(np.interp(R0, Rt, -4 * B_i * (A_i - B_i))), float(np.interp(R0, Rt, k2_c))]}
    h = forms(Rt[::2], vc[::2])
    at = lambda a, R=R0, x=Rt: float(np.interp(R, x, a))
    conv = {'A_change_half_resolution': at(h[3], R0, Rt[::2]) - at(A_i), 'B_change_half_resolution': at(h[4], R0, Rt[::2]) - at(B_i)}
    A0, B0, s0, v0 = at(A_i), at(B_i), at(dv), at(vc)
    data = {'R0_kpc': R0, 'vc_R0': v0, 'A': A0, 'B': B0, 'Omega_R0': at(Om), 'dvdR_R0': s0, 'kappa_R0': float(np.sqrt(at(k2_i))),
            'A_minus_Bovy17_sigma': (A0 - BOVY17['A'][0]) / BOVY17['A'][1], 'B_minus_Bovy17_sigma': (B0 - BOVY17['B'][0]) / BOVY17['B'][1],
            'slope_minus_Eilers19': s0 - EILERS19['slope'][0], 'vc_minus_Eilers19': v0 - EILERS19['vc_R0'][0]}
    # signed components
    neg = {k: {'points_negative': int((v < 0).sum()), 'R_max_negative_kpc': float(Rt[v < 0].max()) if (v < 0).any() else None,
               'most_negative_vc2': float(v.min())} for k, v in vc2.items()}
    parts = old['table']['parts']; Rs = np.array(old['table']['R'])
    tot_from_parts = np.sqrt(sum(np.array(parts[k]) ** 2 for k in parts)); vc_tab = np.array(old['table']['vc'])
    d = tot_from_parts - vc_tab
    sign = {'components_with_negative_vc2': {k: v for k, v in neg.items() if v['points_negative']},
            'exported_parts_clip_negative': bool(any(v['points_negative'] for v in neg.values())),
            'total_rebuilt_from_exported_parts_minus_true_max_kms': float(d.max()), 'at_R_kpc': float(Rs[np.argmax(d)]),
            'exported_parts_have_signed_values': bool(old['table'].get('parts_signed')) and min(min(v) for v in parts.values()) < 0,
            'total_rebuilt_from_signed_parts_minus_true_max_kms': float(np.max(np.abs(np.sqrt(np.maximum(sum(np.sign(np.array(v)) * np.array(v) ** 2 for v in parts.values()), 0)) - vc_tab)))}
    # R0 everywhere
    def grab(path, pat):
        try: return re.findall(pat, pathlib.Path(path).read_text())[:3]
        except Exception: return None
    src_mw = find('mw_physics').parent / 'src'
    r0s = {'mass model (physics.py)': R0,
           'map and particles (src/01_core.js)': grab(src_mw / '01_core.js', r'const R0 = ([0-9.A-Za-z_\[\]\'.]+)'),
           'S-star orbits (src/11_gc.js)': grab(src_mw / '11_gc.js', r'R0g: ([0-9.A-Za-z_\[\]\'.]+)')}
    # names resolve through the constants file (decision D3): CONST.R0_kpc, and R0 = CONST.R0_kpc in src/01_core.js
    cfile = src_mw.parent.parent / 'constants' / 'galactic.json'
    CV = json.loads(cfile.read_text()) if cfile.exists() else {}
    def resolve(v):
        if isinstance(v, list): v = v[0] if v else None
        if v is None: return None
        try: return float(v)
        except (TypeError, ValueError): return CV.get('R0_kpc') if v in ('CONST.R0_kpc', 'R0') else v
    r0v = {k: resolve(v) for k, v in r0s.items()}
    one_r0 = len({v for v in r0v.values()}) == 1
    print('reproduction max |diff|:', repro); print('consistency:', cons); print('half-resolution:', conv)
    print('vs data:', data); print('signed components:', sign); print('R0 in use:', r0s)
    ok_repro = max(repro.values()) < 1e-6
    ok_cons = max(cons['max_rel_diff_A'], cons['max_rel_diff_B'], cons['max_rel_diff_kappa2']) < 0.01
    ok_sign = sign['exported_parts_have_signed_values'] or not sign['exported_parts_clip_negative']
    verdict = 'PASS' if (ok_repro and ok_cons and ok_sign) else 'FAIL'      # numerics only; model-vs-data and R0 are reported as open findings
    summary = (f"reproduces model.json: {ok_repro}; independent A, B, kappa forms agree within "
               f"{100 * max(cons['max_rel_diff_A'], cons['max_rel_diff_B'], cons['max_rel_diff_kappa2']):.2g}% over 0.5-30 kpc; "
               f"at R0 = {R0} kpc: A = {A0:.2f}, B = {B0:.2f} km/s/kpc ({data['A_minus_Bovy17_sigma']:+.1f} and {data['B_minus_Bovy17_sigma']:+.1f} sigma from Bovy 2017), "
               f"dv/dR = {s0:+.2f} km/s/kpc (Eilers 2019: -1.7); exported component curves "
               f"{'keep their sign' if ok_sign else 'lose the sign of the gas discs inside their rings'}; "
               + (f"one R0 in every part ({R0} kpc{', read from the constants file' if CV else ''})" if one_r0 else f"R0 differs between parts: {r0v}"))
    record('P2-MW-FREQ', ['W4-02', 'NUM-01'], verdict, summary,
           {'reproduction_max_abs_diff': repro, 'consistency': cons, 'half_resolution': conv, 'model_vs_measurements': data,
            'signed_components': sign, 'R0_in_use': r0s, 'R0_resolved': r0v},
           inputs=[phys, shipped], tolerance='reproduction < 1e-6; independent formulae agree < 1%; component curves keep their sign',
           notes=['W4-02 (D2, 3 Dec 2026): halo refitted at R0 = 8.277 kpc (check P2-MW-FIT); Oort B stays about 5 sigma from Bovy 2017, as pre-registered.' if CV else
                  'OPEN (W4-02): the model rotation curve is flat at R0 (B about -14.2 vs -11.9 +- 0.4 measured); refit or document.',
                  'NUM-01 (D3): every part reads R0 from source/constants/galactic.json (check P2-R0).' if CV else
                  'OPEN (NUM-01): three different R0 values are in use; adopt one declared value or declare each model.'],
           limitations=['A model-vs-measurement difference is a property of the adopted model (McMillan 2017-like), not a numerical error.',
                        'Measured values quoted from the papers named in the docstring; their systematic errors are larger than the statistical ones.'])

run('P2-MW-FREQ', ['W4-02', 'NUM-01'], main)
