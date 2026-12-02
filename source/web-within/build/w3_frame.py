"""World 3 (w3.json) in the project's Galactic frame (decision D3, 3 Dec 2026).

w3.json was built in Build 17 with R0 = 8.15 kpc and the Sun in the Galactic plane (z = 0): every object placed from its
heliocentric direction and distance sits at Sun + (heliocentric vector). The script that built it is not in the repository
(found 3 Dec 2026: task REP-01). Moving the Sun is a pure translation, so each Sun-relative object moves by exactly the
change of the Sun's position, Sun_new - Sun_old = (0, -(R0 - 8.15), z_sun - 0) kpc, which keeps every heliocentric distance
and direction unchanged (checked below to 1e-9 kpc).
Moved: dwarf galaxies ('gal'), globular clusters ('gcs'), the halos and volumes of Andromeda, Triangulum and the LMC, and
the galaxy groups. Not moved: the Milky Way itself (the frame's origin) and 'subs' (subhalo positions defined about the
Milky Way's centre, not observed from the Sun). Idempotent: the frame used is recorded in the file.
Run: python3 build/w3_frame.py  (reads and rewrites out4/data/w3.json)"""
import json, numpy as np
C = json.load(open('/home/claude/constants/galactic.json'))
F = '/home/claude/zoom/out4/data/w3.json'
g = json.load(open(F))
OLD = {k: g['frame'][k] for k in ('R0_kpc', 'z_sun_kpc')} if 'frame' in g else {'R0_kpc': 8.15, 'z_sun_kpc': 0.0}
NEW = {'R0_kpc': C['R0_kpc'], 'z_sun_kpc': C['z_sun_kpc']}
if OLD == NEW:
    print('w3.json already in the frame', NEW); raise SystemExit
sun0 = np.array([0.0, -OLD['R0_kpc'], OLD['z_sun_kpc']]); sun1 = np.array([0.0, -NEW['R0_kpc'], NEW['z_sun_kpc']]); D = sun1 - sun0
def mv(p):
    q = np.array(p[:3], float) + D
    assert abs(np.linalg.norm(q - sun1) - np.linalg.norm(np.array(p[:3], float) - sun0)) < 1e-9
    return [round(float(x), 4) for x in q]
n = 0
for d in g['gal']: d[0:3] = mv(d[0:3]); n += 1
for i, c in enumerate(g['gcs']): g['gcs'][i] = mv(c) + list(c[3:]); n += 1
for h in g['halos']:
    if h['name'] != 'Milky Way': h['pos'] = mv(h['pos']); n += 1
for s in g['spirals']:
    if s['name'] != 'Milky Way': s['pos'] = mv(s['pos']); n += 1
    else: s['d'] = NEW['R0_kpc']
for gr in g['groups']: gr['pos'] = mv(gr['pos']); n += 1
g['frame'] = NEW | {'moved_from': OLD, 'shift_kpc': [round(float(x), 4) for x in D], 'note': 'Sun-relative objects moved by the change of the Sun position; subs not moved'}
json.dump(g, open(F, 'w'), separators=(',', ':'), ensure_ascii=False)
print(f'moved {n} objects by {D.round(4)} kpc; LMC now', next(d for d in g['gal'] if d[5] == 'LMC')[:3])
