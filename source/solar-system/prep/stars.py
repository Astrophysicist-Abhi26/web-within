"""HYG v4.1 (astronexus, CC BY-SA 4.0; Hipparcos, Yale Bright Star, Gliese) -> unit vectors in the J2000 ecliptic frame,
V magnitude and B-V colour index for every star; names for the bright ones."""
import csv, math, struct, json
EPS = math.radians(23.4392911)
ce, se = math.cos(EPS), math.sin(EPS)
rows, names = [], []
with open('/home/claude/solar/git/hyg/hyg/CURRENT/hygdata_v41.csv') as f:
    for r in csv.DictReader(f):
        if r['id'] == '0': continue                                   # the Sun
        try: mag = float(r['mag'])
        except ValueError: continue
        ra, dec = float(r['rarad']), float(r['decrad'])
        x, y, z = math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)   # ICRF equatorial
        ye, ze = y * ce + z * se, -y * se + z * ce                       # -> ecliptic J2000
        try: ci = float(r['ci'])
        except ValueError: ci = 0.65
        rows.append((x, ye, ze, mag, ci))
        if r['proper'] and mag < 2.6: names.append(dict(n=r['proper'], x=round(x, 5), y=round(ye, 5), z=round(ze, 5), m=mag))
rows.sort(key=lambda t: t[3])
with open('/home/claude/solar/data/stars.bin', 'wb') as f:
    for t in rows: f.write(struct.pack('<5f', *t))
json.dump(names, open('/home/claude/solar/data/star_names.json', 'w'), separators=(',', ':'))
print(len(rows), 'stars;', sum(1 for t in rows if t[3] < 6.5), 'naked-eye;', len(names), 'named; faintest', rows[-1][3])
