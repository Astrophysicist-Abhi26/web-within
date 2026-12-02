"""P2-RETINA (task BIO-02): how stars are placed on World 11's retina.

The build (eye10.py) places each star within 45 degrees of the line of sight at 0.2903 mm per degree of field angle
from the fovea (linear; "posterior nodal distance 16.6 mm, Drasdo & Fowler 1974"). Here the same eye model the page
renders in World 10, the wide-angle schematic eye of Escudero-Sanz & Navarro (1999, JOSA A 16, 1881, Table 1), is
ray-traced: chief rays from stars at field angle theta pass through the centre of the pupil and land on the spherical
retina; their arc distance from the axial point (the model's fovea) is compared with 0.2903 theta.
Model surfaces (radius mm, conic Q, thickness to next mm, index after): cornea 7.72/-0.26/0.55/1.3771, 6.50/0/3.05/1.3374;
pupil at the lens front; lens 10.2/-3.1316/4.0/1.42, -6.0/-1.0/16.3203/1.336; retina radius -12.0. The cornea values are
the ones the page's shader uses; the others are entered from the paper's table and should be checked against it."""
import numpy as np
from common import record, run

SURF = [(7.72, -0.26, 0.55, 1.3771), (6.50, 0.0, 3.05, 1.3374), (10.2, -3.1316, 4.0, 1.42), (-6.0, -1.0, 16.3203, 1.336)]
R_RET = -12.0
Z = np.cumsum([0.0] + [s[2] for s in SURF])          # vertex positions along the axis: 0, 0.55, 3.60, 7.60, 23.9203
STOP = Z[2]                                          # the pupil, at the front of the lens
LIN = 0.2903                                         # mm per degree used by the build

def sag(r, R, Q):
    c = 1 / R; return c * r * r / (1 + np.sqrt(np.maximum(1 - (1 + Q) * c * c * r * r, 0)))

def hit(p, d, z0, R, Q):
    """intersection of ray p + t d (2-D: (y, z)) with the conicoid vertex at z0; Newton on t."""
    t = (z0 - p[1]) / d[1]
    for _ in range(50):
        q = p + t * d; f = q[1] - z0 - sag(q[0], R, Q)
        h = 1e-7; g = ((p + (t + h) * d)[1] - z0 - sag((p + (t + h) * d)[0], R, Q) - f) / h
        dt = f / g; t -= dt
        if abs(dt) < 1e-12: break
    q = p + t * d
    c = 1 / R; r = q[0]; s = np.sqrt(max(1 - (1 + Q) * c * c * r * r, 1e-15))
    dzdr = c * r / s                                   # slope of the sag
    n = np.array([-dzdr, 1.0]); n /= np.linalg.norm(n)
    return q, n

def refract(d, n, n1, n2):
    if np.dot(d, n) < 0: n = -n
    eta = n1 / n2; ci = np.dot(d, n); k = 1 - eta * eta * (1 - ci * ci)
    return eta * d + (np.sqrt(k) - eta * ci) * n

def trace(theta_deg, y0):
    th = np.radians(theta_deg); d = np.array([np.sin(th), np.cos(th)]); p = np.array([y0, -5.0]) - 5.0 * d * 0
    n1 = 1.0; pts = []
    for (R, Q, t, n2), z0 in zip(SURF, Z[:-1]):
        p, nrm = hit(p, d, z0, R, Q); d = refract(d, nrm, n1, n2); d /= np.linalg.norm(d); n1 = n2; pts.append(p.copy())
    # retina: sphere through the axial point Z[-1], centre at Z[-1] + R_RET
    cz = Z[-1] + R_RET; oc = p - np.array([0.0, cz]); b = np.dot(oc, d); c = np.dot(oc, oc) - R_RET ** 2
    t = -b + np.sqrt(b * b - c); q = p + t * d
    return q, pts

def chief(theta):
    """the ray at field angle theta that crosses the axis at the pupil (front of the lens)."""
    lo, hi = -20.0, 20.0
    def miss(y0):
        _, pts = trace(theta, y0)
        # height where the ray crosses the stop plane, between surfaces 2 and 3 (pts[1] is on the cornea back)
        q, d2 = pts[1], None
        return q
    # find y0 such that the refracted ray after the cornea passes through (0, STOP)
    def f(y0):
        th = np.radians(theta); d = np.array([np.sin(th), np.cos(th)]); p = np.array([y0, -5.0]); n1 = 1.0
        for (R, Q, t, n2), z0 in list(zip(SURF, Z[:-1]))[:2]:
            p, nrm = hit(p, d, z0, R, Q); d = refract(d, nrm, n1, n2); d /= np.linalg.norm(d); n1 = n2
        return p[0] + (STOP - p[1]) / d[1] * d[0]
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0: hi = mid
        else: lo = mid
    return 0.5 * (lo + hi)

def main():
    cz = Z[-1] + R_RET; fov = np.array([0.0, Z[-1] - cz])
    rows = []
    for th in [0.5, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 45]:          # the build draws stars up to 45 deg
        q, _ = trace(th, chief(th))
        v = q - np.array([0.0, cz])
        arc = abs(R_RET) * np.arccos(np.clip(np.dot(v, fov) / np.linalg.norm(v) / np.linalg.norm(fov), -1, 1))
        rows.append({'field_deg': th, 'arc_mm_raytraced': float(arc), 'arc_mm_build': LIN * th,
                     'build_minus_raytraced_mm': LIN * th - float(arc), 'relative': (LIN * th - float(arc)) / float(arc)})
    for r in rows: print(f"{r['field_deg']:5.1f} deg: ray-traced {r['arc_mm_raytraced']:7.3f} mm, build {r['arc_mm_build']:7.3f} mm, diff {r['build_minus_raytraced_mm']:+.3f} mm ({100 * r['relative']:+.1f}%)")
    central = rows[0]['arc_mm_raytraced'] / rows[0]['field_deg']
    in45 = [r for r in rows if r['field_deg'] <= 45]
    worst = max(in45, key=lambda r: abs(r['build_minus_raytraced_mm']))
    ok = all(abs(r['relative']) < 0.05 for r in in45)
    record('P2-RETINA', ['BIO-02'], 'PASS' if ok else 'FAIL',
           f"central scale of the ray-traced model eye {central:.4f} mm/deg (build uses {LIN}); within 45 deg the linear mapping differs by at most "
           f"{abs(worst['build_minus_raytraced_mm']):.2f} mm ({100 * abs(worst['relative']):.1f}%) at {worst['field_deg']} deg",
           {'central_mm_per_deg': central, 'rows': rows, 'model': {'surfaces': SURF, 'retina_radius': R_RET, 'stop_z': STOP}},
           tolerance='|linear - ray-traced| < 5% of the arc for field angles up to 45 deg (the range the build draws)',
           limitations=['Centred model eye: the real fovea is about 5 deg off the optical axis; the comparison is in the model.',
                        'Lens and vitreous parameters entered from Escudero-Sanz & Navarro (1999) Table 1; verify against the paper.',
                        'Chief rays only (no pupil-size or aberration spread), monochromatic (indices at about 555 nm).',
                        'This simple tracer leaves the lens conic\'s valid aperture beyond about 47 deg, so wider fields are not tested.'])

run('P2-RETINA', ['BIO-02'], main)
