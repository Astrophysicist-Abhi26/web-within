"""The sky over IISc at 20:00 IST, 24 November 2026: the stars brighter than V ~ 4.5 (the page's HYG v4.1 set, apparent
magnitudes from luminosity and distance), the planets (JPL Horizons positions of the page) and the Moon, as directions in the
campus's east-north-up frame (the page's F matrices: precession since J2000, ~0.37 deg, is not applied)."""
import json, base64, math, numpy as np
O = '/home/claude/zoom/out4/data/'; S = '/home/claude/zoom/src4/'
M = json.load(open(S + 'manifest.json'))
F = [np.array(f).reshape(3, 3) for f in M['F']]
F_SS, F_I = F[4], F[6]                                    # ecliptic -> D, ENU -> D
D2ENU = F_I.T
pal = np.frombuffer(base64.b64decode(open(S + 'palette.txt').read()), np.uint8).reshape(256, 3) / 255.0
b = np.frombuffer(base64.b64decode(open(O + 'w5_hyg3.txt').read()), np.uint8).reshape(-1, 8)
xyz = np.frombuffer(b[:, :6].tobytes(), np.int16).reshape(-1, 3) * 0.02
logL = b[:, 6] / 20.0 - 6; ci = b[:, 7]
d = np.linalg.norm(xyz, axis=1); ok = d > 0.1
Vmag = 4.83 - 2.5 * logL + 5 * np.log10(np.maximum(d, 1e-3) / 10)
sel = ok & (Vmag < 4.6)
u = (D2ENU @ (xyz[sel] / d[sel, None]).T).T
alt = np.degrees(np.arcsin(np.clip(u[:, 2], -1, 1)))
vis = alt > -3
stars = [[round(float(x), 5) for x in uu] + [round(float(m), 2)] + [round(float(c), 3) for c in pal[k]] for uu, m, k in zip(u[vis], Vmag[sel][vis], ci[sel][vis])]
print('stars V < 4.6:', int(sel.sum()), 'above the horizon:', len(stars), '; brightest:', sorted(Vmag[sel][vis])[:6])
W = json.load(open(O + 'w6v3.json'))
E = np.array(next(p['pos'] for p in W['planets'] if p['name'] == 'Earth'))
pl = []
VM = {'Mercury': -0.3, 'Venus': -4.2, 'Mars': 1.0, 'Jupiter': -2.6, 'Saturn': 0.9, 'Uranus': 5.7, 'Neptune': 7.8}
for p in W['planets']:
    if p['name'] in ('Earth', 'Pluto'): continue
    g = np.array(p['pos']) - E; dist = np.linalg.norm(g)
    uu = D2ENU @ (F_SS @ (g / dist))
    a = math.degrees(math.asin(uu[2])); az = (math.degrees(math.atan2(uu[0], uu[1])) + 360) % 360
    # rough magnitude with distance (phase effects ignored): V = V0 + 5 log10(r * delta / (r0 * delta0)) relative to a typical opposition value
    r = np.linalg.norm(p['pos'])
    pl.append({'n': p['name'], 'u': [round(float(x), 5) for x in uu], 'alt': round(a, 1), 'az': round(az, 1), 'dist_AU': round(float(dist), 3), 'col': p['col']})
    print(f"  {p['name']:8s} alt {a:6.1f} az {az:6.1f}  {dist:.2f} AU")
moon = np.array(M['iisc']['moon']); malt = math.degrees(math.asin(moon[2])); maz = (math.degrees(math.atan2(moon[0], moon[1])) + 360) % 360
print(f'  Moon     alt {malt:6.1f} az {maz:6.1f}')
json.dump({'stars': stars, 'planets': pl, 'moon': [round(float(x), 6) for x in moon], 'moonDeg': 0.552,
           'note': 'directions in the campus ENU frame (x east, y north, z up); V magnitudes'}, open(O + 'iisc_sky.json', 'w'), separators=(',', ':'))
