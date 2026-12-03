"""P2-BH-RAY (task W4-04): the Milky Way engine's ray tracing of Sgr A* against exact Schwarzschild results.

Targets and tolerances were fixed before this check first ran: science/prereg/W4-04_raytrace.json.
The engine's GLSL loop (source/milky-way/src/11_gc.js, FS_BH) is re-implemented step for step in float32, the
precision of the GPU's highp float, and compared with the exact deflection integral and the critical impact parameter."""
import json, math, re
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from common import record, run, REPO

PRE = REPO / 'science' / 'prereg' / 'W4-04_raytrace.json'
SRC = REPO / 'source' / 'milky-way' / 'src' / '11_gc.js'
F = np.float32
BC = 3 * math.sqrt(3)                       # critical impact parameter, units of M


def loop_params():
    """read the loop from the shader source itself, so the check follows the code. Version 1 (Build 17): straight lines
    outside 80 M, steps capped at 2.5 M. Version 2 (W4-04 fix, 3 Dec 2026): integration from max(80, 3b) M, uncapped
    steps outside 40 M, and the bending outside the integrated region added to first order in M."""
    s = SRC.read_text()
    nmax = int(re.search(r'for \(int i = 0; i < (\d+); i\+\+\)', s).group(1))
    rcap = float(re.search(r'if \(r < ([0-9.]+)\) \{ cap = true', s).group(1))
    m1 = re.search(r'float dl = clamp\(([0-9.]+) \* r, ([0-9.]+), ([0-9.]+)\);', s)
    m2 = re.search(r'float dl = r > ([0-9.]+) \? ([0-9.]+) \* r : clamp\(([0-9.]+) \* r, ([0-9.]+), ([0-9.]+)\);', s)
    if m2 and 'Rin = max(' in s and 'float dOut = (2.0 - 3.0 * cO + cO * cO * cO) / bb;' in s:
        rin, kb = map(float, re.search(r'Rin = max\(([0-9.]+), ([0-9.]+) \* b\)', s).groups())
        rfree, k, k2, lo, hi = map(float, m2.groups())
        return dict(version=2, nmax=nmax, k=k, lo=lo, hi=hi, rfree=rfree, rin=rin, kb=kb, rcap=rcap)
    m3 = re.search(r'if \(r > ([0-9.]+)\) \{ float tc', s)
    if m1 and m3:
        k, lo, hi = map(float, m1.groups())
        rout = float(re.search(r'if \(r > ([0-9.]+) && dot\(x, v\) > 0\.0\) break;', s).group(1))
        return dict(version=1, nmax=nmax, k=k, lo=lo, hi=hi, rin=float(m3.group(1)), rout=rout, rcap=rcap)
    raise RuntimeError('the shader loop matches neither known version: update this check before trusting it')


def engine_trace(b, P, D=1.0e4):
    """the shader's loop for a ray from x = (-D, b, 0) going +x; returns capture flag, total turning angle of the
    direction (rad, positive towards the hole), steps used and whether the loop ran out of steps"""
    x = np.array([-D, b, 0.0], F); d = np.array([1.0, 0.0, 0.0], F); v = d.copy()
    r = F(np.linalg.norm(x)); r0 = r
    Rin = F(max(P['rin'], P['kb'] * b)) if P['version'] == 2 else F(P['rin'])
    if r > Rin:
        tc = -F(np.dot(x, d)); s = F(math.sqrt(max(float(Rin) ** 2 - b * b, 0.0)))
        x = (x + d * F(max(tc - s, 0.0))).astype(F)
    hv = np.cross(x, v).astype(F); h2 = F(np.dot(hv, hv))
    rout = float(Rin) + 2.0 if P['version'] == 2 else P['rout']
    ang, prev, cap, used, ranout = 0.0, math.atan2(float(v[1]), float(v[0])), False, 0, True
    for i in range(P['nmax']):
        r = F(np.linalg.norm(x))
        if r < P['rcap']:
            cap = True; ranout = False; break
        if r > rout and F(np.dot(x, v)) > 0:
            ranout = False; break
        if P['version'] == 2 and r > P['rfree']:
            dl = F(P['k'] * float(r))
        else:
            dl = F(min(max(P['k'] * float(r), P['lo']), P['hi']))
        a = (F(-3.0) * h2 * x / F(r) ** 5).astype(F)
        v = (v + a * (F(0.5) * dl)).astype(F); x = (x + v * dl).astype(F); r = F(np.linalg.norm(x))
        a = (F(-3.0) * h2 * x / F(r) ** 5).astype(F); v = (v + a * (F(0.5) * dl)).astype(F)
        cur = math.atan2(float(v[1]), float(v[0])); dang = cur - prev
        dang -= 2 * math.pi * round(dang / (2 * math.pi)); ang += dang; prev = cur; used = i + 1
    ang = -ang
    if P['version'] == 2 and not cap:
        rx = float(np.linalg.norm(x)); bb = max(b, 1e-3)
        cO, cR, c0 = (math.sqrt(max(1 - bb * bb / q ** 2, 0.0)) for q in (rx, float(Rin), float(r0)))
        ang += (2 - 3 * cO + cO ** 3) / bb
        if r0 > Rin:
            ang += (3 * (c0 - cR) - (c0 ** 3 - cR ** 3)) / bb
    return cap, ang, used, ranout


def exact_alpha(b):
    """exact deflection angle (rad) of a light ray of impact parameter b > 3 sqrt(3) in Schwarzschild, G = c = M = 1"""
    r0 = brentq(lambda r: r ** 3 / (r - 2.0) - b * b, 3.0 + 1e-12, b + 10)
    u0 = 1.0 / r0
    f = lambda u: 1.0 / b ** 2 - u * u + 2.0 * u ** 3
    g = lambda y: 2.0 * u0 * y / math.sqrt(max(f(u0 * (1.0 - y * y)), 1e-300))
    val, err = quad(g, 0.0, 1.0, limit=400, epsabs=1e-13, epsrel=1e-12)
    return 2.0 * val - math.pi


def main():
    pre = json.loads(PRE.read_text()); P = loop_params()
    res = {'loop_read_from_shader': P}
    tol = lambda ex: max(0.01 * abs(ex), 1e-3)
    # T1 the shadow edge
    lo, hi = 4.8, 5.8
    assert engine_trace(lo, P)[0] and not engine_trace(hi, P)[0]
    while hi - lo > 1e-5:
        mid = 0.5 * (lo + hi)
        if engine_trace(mid, P)[0]: lo = mid
        else: hi = mid
    edge = 0.5 * (lo + hi); t1 = abs(edge / BC - 1) <= 0.005
    res['T1_shadow_edge'] = {'engine_b_M': round(edge, 6), 'exact_b_M': round(BC, 6), 'relative_error': round(edge / BC - 1, 6), 'pass': t1}
    # T2, T3 deflection
    px = 2 * math.tan(math.radians(25)) / 800
    def row(b):
        cap, a, used, ranout = engine_trace(b, P); ex = exact_alpha(b)
        return {'b_M': b, 'engine_rad': round(a, 6), 'exact_rad': round(ex, 6), 'error_rad': round(a - ex, 6),
                'relative_error': round((a - ex) / ex, 5), 'error_pixels_1280x800': round(abs(a - ex) / px, 2),
                'steps': used, 'ran_out_of_steps': ranout, 'captured': cap, 'pass': (not cap) and abs(a - ex) <= tol(ex)}
    t2rows = [row(b) for b in (5.5, 6.0, 7.0, 8.0, 10.0)]
    t3rows = [row(b) for b in (12.0, 15.0, 20.0, 30.0, 40.0, 60.0, 80.0)]
    t2, t3 = all(r['pass'] for r in t2rows), all(r['pass'] for r in t3rows)
    res['T2_strong'] = {'rows': t2rows, 'pass': t2}; res['T3_weak'] = {'rows': t3rows, 'pass': t3}
    # INFO (not in the pre-registration): larger impact parameters, the reference corrected for the camera's finite distance
    def row_far(b, D=1.0e4):
        cap, a, used, ranout = engine_trace(b, P, D); ex = exact_alpha(b) - (2 / b) * (1 - math.sqrt(1 - b * b / D ** 2))
        return {'b_M': b, 'engine_rad': round(a, 7), 'exact_rad_observer_at_1e4M': round(ex, 7), 'relative_error': round((a - ex) / ex, 5),
                'error_pixels_1280x800': round(abs(a - ex) / px, 2), 'steps': used}
    res['INFO_beyond_80M'] = [row_far(b) for b in (120.0, 200.0, 400.0, 1000.0, 3000.0)]
    # rays the shader does not trace at all (b > uBmax >= 12): the deflection dropped is exactly the whole exact value
    res['not_traced_beyond_uBmax_note'] = 'uBmax = max(12, min(camera distance, 8 x focal length in pixels)) M: beyond it the dropped deflection is below half a pixel, or the ray cannot reach the hole'
    res['not_traced_beyond_uBmax'] = [{'b_M': b, 'dropped_rad': round(exact_alpha(b), 6), 'dropped_pixels_1280x800': round(exact_alpha(b) / px, 2)} for b in (12.0, 24.0, 48.0, 96.0)]
    # T4 step budget just outside the shadow
    bs = BC + np.geomspace(1e-7, 0.5, 60); band = [float(b) for b in bs if engine_trace(float(b), P)[3]]
    res['T4_step_budget'] = {'impact_parameters_tested': len(bs), 'ran_out': len(band), 'band_M': [min(band) - BC, max(band) - BC] if band else None}
    # what the label says: the photon ring seen from Earth
    C = json.loads((REPO / 'source' / 'constants' / 'galactic.json').read_text())
    rg = 6.67430e-11 * C['sgra_mass_msun'] * 1.98847e30 / 299792458.0 ** 2; dist = C['R0_kpc'] * 3.0856775814913673e19
    th = rg / dist * 206264.806247e6
    res['photon_ring_from_earth'] = {'theta_g_uas': round(th, 3), 'diameter_uas': round(2 * BC * th, 2), 'engine_label': '52 uas (EHT 2022 ring 51.8 +- 2.3)'}
    ok = t1 and t2 and t3
    worst3 = max(t3rows, key=lambda r: abs(r['relative_error']))
    summary = (f"shadow edge {edge:.5f} M vs {BC:.5f} ({'pass' if t1 else 'FAIL'}); strong deflection b = 5.5-10 M {'pass' if t2 else 'FAIL'}; "
               f"weak deflection b = 12-80 M {'pass' if t3 else 'FAIL'} (worst b = {worst3['b_M']:.0f} M: {100 * worst3['relative_error']:+.1f}%, "
               f"{worst3['error_pixels_1280x800']:.1f} px)")
    record('P2-BH-RAY', ['W4-04'], 'PASS' if ok else 'FAIL', summary, res, inputs=[PRE, SRC, REPO / 'source' / 'constants' / 'galactic.json'],
           tolerance='fixed in science/prereg/W4-04_raytrace.json before the first run: shadow edge within 0.5%; deflection within max(1%, 1e-3 rad)',
           limitations=['The loop is re-implemented in numpy float32; GPU rounding (fused multiply-add, pow) can differ in the last bits.',
                        'Only the geometry of the rays is tested; the accretion-flow emission is a model sized to the EHT measurement, not tested here.',
                        'The camera is placed far away (10^4 M); a camera inside 80 M starts its rays where it is.'])

run('P2-BH-RAY', ['W4-04'], main)
