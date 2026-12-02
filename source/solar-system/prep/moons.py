"""All 461 known moons: JPL mean orbital elements (ssd.jpl.nasa.gov/sats/elem) + physical parameters
(ssd.jpl.nasa.gov/sats/phys_par) + IAU rotation (pck00011) -> data/moons.json"""
import json, re
rot = json.load(open('/home/claude/solar/data/rot.json'))['bodies']
phys = {}
for line in open('/home/claude/solar/data/sat_phys.txt').read().splitlines()[1:]:
    f = line.split('|')
    try: gm = float(f[3])
    except ValueError: gm = None
    try: rho = float(f[9])
    except ValueError: rho = None
    phys[f[2]] = dict(GM=gm, R=float(f[6]), rho=rho)
def num(s):
    try: return float(s)
    except ValueError: return None
moons = []
for line in open('/home/claude/solar/data/sat_elements.txt').read().splitlines():
    f = line.split('|')
    idx, planet, name, code, eph, frame, epoch = f[0], f[1], f[2], f[3], f[4], f[5], f[6]
    a, e, w, M, inc, node, P, Pw, Pn, ra, dec, tilt = [num(x) for x in f[7:19]]
    y, mo, d = epoch.split('-'); dd = float(d)
    # epoch -> JD (TDB): Gregorian calendar to JD
    Y, Mo = int(y), int(mo)
    if Mo <= 2: Y -= 1; Mo += 12
    A = Y // 100; B = 2 - A + A // 4
    jd = int(365.25 * (Y + 4716)) + int(30.6001 * (Mo + 1)) + dd + B - 1524.5
    p = phys.get(code, {})
    r = rot.get(code, {})
    radii = r.get('RADII')
    m = dict(id=int(code), name=name, planet=planet, frame=frame, epochJD=round(jd, 5), a=a, e=e, w=w, M=M, i=inc, node=node, P=P,
             Pw=Pw, Pn=Pn, poleRA=ra, poleDec=dec, eph=eph)
    if p: m['R'] = p['R']; m['GM'] = p['GM']; m['rho'] = p['rho']
    elif radii: m['R'] = round(sum(radii) / 3, 2)
    if radii: m['radii'] = radii
    if 'PM' in r: m['rot'] = {k: v for k, v in r.items() if k in ('POLE_RA', 'POLE_DEC', 'PM', 'NUT_PREC_RA', 'NUT_PREC_DEC', 'NUT_PREC_PM')}
    moons.append(m)
json.dump(moons, open('/home/claude/solar/data/moons.json', 'w'), separators=(',', ':'))
from collections import Counter
print(len(moons), Counter(m['planet'] for m in moons))
print('with radius', sum(1 for m in moons if 'R' in m), 'with rotation', sum(1 for m in moons if 'rot' in m))
print([ (m['name'], m['frame'], m['epochJD']) for m in moons if m['epochJD'] != 2451545.0][:10])
print(sorted(set(m['epochJD'] for m in moons)))
