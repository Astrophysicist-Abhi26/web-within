"""Re-anchor the moons' mean elements to JPL Horizons.

JPL's mean elements (epoch 2000) carry precession periods to three or four digits, so after 27 years the phase of a fast
inner moon can be off by tens of degrees. Here each moon keeps its mean motion and precession rates, but its orbit plane,
phase (and, for eccentric orbits, e and periapsis) are re-fitted to the Horizons state vector at 2026-11-27 00:00 TDB:
positions are then right today and drift only slowly away from it.
In: data/moons.json, data/horizons_moons_*.json (planet-centred ecliptic J2000 r [km], v [km/s]).  Out: data/moons.json."""
import json, glob, math, numpy as np
D2R = math.pi / 180; EPS = 23.4392911 * D2R
E_JD = 2461371.5
moons = json.load(open('/home/claude/solar/data/moons.json'))
rot = json.load(open('/home/claude/solar/data/rot.json'))['bodies']
bodies = {b['id']: b for b in json.load(open('/home/claude/solar/data/bodies.json'))['bodies']}
HZ = {}
for f in sorted(x for x in glob.glob('/home/claude/solar/data/horizons_moons_*.json') if '_e2_' not in x): HZ.update({int(k): v for k, v in json.load(open(f)).items()})
PID = {'Mars': 499, 'Jupiter': 599, 'Saturn': 699, 'Uranus': 799, 'Neptune': 899, 'Pluto': 999}
def rotX(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rotZ(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
ECL_FROM_EQJ = rotX(-EPS)
def plane_matrix(m):
    if m['frame'] == 'ecliptic': return np.eye(3)
    ra, dec = m.get('poleRA'), m.get('poleDec')
    if ra is None or dec is None:
        r = rot[str(PID[m['planet']])]; ra, dec = r['POLE_RA'][0], r['POLE_DEC'][0]
    return ECL_FROM_EQJ @ rotZ((ra + 90) * D2R) @ rotX((90 - dec) * D2R)
def kepler(M, e):
    E = M if e < 0.8 else math.pi
    for _ in range(50):
        d = (E - e * math.sin(E) - M) / (1 - e * math.cos(E)); E -= d
        if abs(d) < 1e-14: break
    return E
GMP = bodies[999]['GM']; GMC = next(x for x in moons if x['id'] == 901).get('GM') or 106.1
n_fit = 0; worst = []
for m in moons:
    sv = HZ.get(m['id'])
    if not sv or not m.get('P') or not m.get('a'): continue
    sv = list(sv)
    # Pluto's small moons circle the Pluto-Charon barycentre (Pluto itself swings ~2,100 km around it): refer them to it
    if m['planet'] == 'Pluto' and m['id'] != 901 and 901 in HZ:
        fC = GMC / (GMP + GMC); sv = [sv[k] - fC * HZ[901][k] for k in range(6)]; m['bary'] = True
    R = plane_matrix(m); r = R.T @ np.array(sv[:3]); v = R.T @ np.array(sv[3:])
    h = np.cross(r, v); hn = h / np.linalg.norm(h)
    inc = math.degrees(math.acos(max(-1, min(1, hn[2]))))
    nvec = np.array([-h[1], h[0], 0.0]); nn = np.linalg.norm(nvec)
    node = math.degrees(math.atan2(h[0], -h[1])) % 360 if nn > 1e-12 else 0.0
    nh = nvec / nn if nn > 1e-12 else np.array([1.0, 0, 0])
    u = math.degrees(math.atan2(np.dot(r, np.cross(hn, nh)), np.dot(r, nh))) % 360          # argument of latitude
    dt = E_JD - m['epochJD']; ci = math.cos(math.radians(m['i'] or 0))
    dw = (math.copysign(1, 5 * ci * ci - 1) * 360 / (m['Pw'] * 365.25)) if m.get('Pw') else 0.0
    GM = bodies[PID[m['planet']]]['GM'] + (m.get('GM') or 0.0)
    e_t = m['e'] or 0.0
    if e_t >= 0.012 and m['planet'] != 'Pluto':              # eccentric: osculating e and periapsis from the state vector
        rr = np.linalg.norm(r); ev = np.cross(v, h) / GM - r / rr; e = float(np.linalg.norm(ev))
        w = (math.degrees(math.atan2(np.dot(ev, np.cross(hn, nh)), np.dot(ev, nh))) - 0.0) % 360
        nu = (u - w) % 360
    else:                                                   # near-circular: the mean e, periapsis precessed to today
        e = e_t; w = ((m['w'] or 0.0) + dw * dt) % 360; nu = (u - w) % 360
    # true -> eccentric -> mean anomaly
    nr = math.radians(nu); Ea = 2 * math.atan2(math.sqrt(1 - e) * math.sin(nr / 2), math.sqrt(1 + e) * math.cos(nr / 2))
    M = math.degrees(Ea - e * math.sin(Ea)) % 360
    # check: rebuild the position with these elements
    E2 = kepler(math.radians(M), e); xp = m['a'] * (math.cos(E2) - e); yp = m['a'] * math.sqrt(1 - e * e) * math.sin(E2)
    O, W, I = math.radians(node), math.radians(w), math.radians(inc)
    p = rotZ(O) @ rotX(I) @ rotZ(W) @ np.array([xp, yp, 0.0]); err = np.linalg.norm(R @ p - np.array(sv[:3]))
    worst.append((err / np.linalg.norm(sv[:3]) * 57.3, m['name'], err))
    m.update(epochJD=E_JD, M=round(M, 6), w=round(w, 6), node=round(node, 6), i=round(inc, 6), e=round(e, 7), anchor='Horizons 2026-11-27')
    n_fit += 1
json.dump(moons, open('/home/claude/solar/data/moons.json', 'w'), separators=(',', ':'))
worst.sort(reverse=True)
print(n_fit, 'moons anchored to Horizons; largest residuals at the epoch (deg, name, km):', [(round(a, 3), b, round(c)) for a, b, c in worst[:6]])

# ---- second pass: refine each moon's mean motion from later Horizons epochs (JPL's periods carry 4-6 digits; Phobos'
# 0.3187 d alone is 0.75 deg/day off). The epochs are used in order of distance from the anchor (3, 9, 90 days), each
# correcting the along-track phase error, so a fast moon's correction never wraps around a whole revolution.
EP = {}
for f in sorted(glob.glob('/home/claude/solar/data/horizons_e2_*.json')):
    for k, v in json.load(open(f)).items(): EP.setdefault(int(k), []).append([2461461.5] + v)
for f in sorted(glob.glob('/home/claude/solar/data/horizons_short_*.json')):
    for k, rows in json.load(open(f)).items(): EP.setdefault(int(k), []).extend(rows)
def model_pos(m, jd):
    dt = jd - m['epochJD']; ci = math.cos(math.radians(m['i']))
    dw = (math.copysign(1, 5 * ci * ci - 1) * 360 / (m['Pw'] * 365.25)) if m.get('Pw') else 0.0
    dN = (-math.copysign(1, ci) * 360 / (m['Pn'] * 365.25)) if m.get('Pn') else 0.0
    n = 360 / m['P'] - dw - ci * dN + m.get('dn', 0.0)
    M = math.radians((m['M'] + n * dt) % 360); w = math.radians(m['w'] + dw * dt); N = math.radians(m['node'] + dN * dt)
    E = kepler(M, m['e']); xp = m['a'] * (math.cos(E) - m['e']); yp = m['a'] * math.sqrt(1 - m['e'] ** 2) * math.sin(E)
    return plane_matrix(m) @ (rotZ(N) @ rotX(math.radians(m['i'])) @ rotZ(w) @ np.array([xp, yp, 0.0]))
cha = next(x for x in moons if x['id'] == 901)
nref = 0; big = []
for m in moons:
    rows = sorted(EP.get(m['id'], []), key=lambda r: abs(r[0] - E_JD))
    if not m.get('anchor') or not rows: continue
    sv = HZ[m['id']]; h = np.cross(sv[:3], sv[3:]); h = h / np.linalg.norm(h); m['dn'] = 0.0; tot = 0.0
    for jd, x, y, z in rows:
        v2 = np.array([x, y, z])
        if np.linalg.norm(v2) > 1.5e8: continue
        if m.get('bary'): v2 = v2 - GMC / (GMP + GMC) * model_pos(cha, jd)
        p = model_pos(m, jd); d = math.degrees(math.atan2(np.dot(h, np.cross(p, v2)), np.dot(p, v2)))
        m['dn'] = round(m['dn'] + d / (jd - E_JD), 9); tot = m['dn'] * (rows[-1][0] - E_JD)
    # keep the correction only where the period itself is off: below 1.5 deg in 90 days the phase error is the moon's own
    # periodic perturbations (resonances, the Sun), which a mean motion should not chase
    if abs(tot) < 1.5: m['dn'] = 0.0
    else: nref += 1
    big.append((abs(tot), m['name'], round(tot, 2)))
json.dump(moons, open('/home/claude/solar/data/moons.json', 'w'), separators=(',', ':'))
big.sort(reverse=True); print(nref, 'mean motions corrected; largest accumulated corrections (deg over the span):', [b[1:] for b in big[:10]])
