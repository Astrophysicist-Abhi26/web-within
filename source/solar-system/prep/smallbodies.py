"""JPL Small-Body Database (SBDB query API) -> compact binary for the GPU.
Per object 16 bytes: a [AU] float32 | e, i/pi, node/2pi, peri/2pi as unorm16 | M at JD0 /2pi unorm16 | H*8 uint8 | class uint8.
All mean anomalies are advanced to one common epoch JD0 with the two-body mean motion n = k / a^1.5.
Comets: q, e, i, node, peri, tp -> JSON for the CPU (elliptic ones also on the GPU path)."""
import json, glob, math, os, struct, numpy as np
RAW = '/home/claude/solar/data/raw/'; OUT = '/home/claude/solar/out/data/'
K = 0.01720209895; JD0 = 2461200.5
CLASSES = ['MBA', 'IMB', 'OMB', 'MCA', 'APO', 'ATE', 'AMO', 'IEO', 'HYA', 'TJN', 'CEN', 'TNO', 'PAA', 'AST']
SKIP = {r[1] for r in json.load(open('/home/claude/solar/data/sbdb_targets.json'))['data']}
rows = []
for f in sorted(glob.glob(RAW + 'sbdb_numbered_*.json')) + sorted(glob.glob(RAW + 'sbdb_unnumbered_*.json')):
    d = json.load(open(f)); F = {k: i for i, k in enumerate(d['fields'])}
    for r in d['data']:
        try:
            a = float(r[F['a']]); e = float(r[F['e']]); i = float(r[F['i']]); om = float(r[F['om']]); w = float(r[F['w']]); ma = float(r[F['ma']]); ep = float(r[F['epoch']])
            H = float(r[F['H']]) if r[F['H']] not in (None, '') else 18.0
        except (TypeError, ValueError): continue
        if not (0 < a < 2000) or not (0 <= e < 1): continue
        cc = r[F['condition_code']] if 'condition_code' in F else None
        if cc not in (None, '') and cc.isdigit() and int(cc) > 7: continue
        n = K / a ** 1.5
        M = math.radians(ma) + n * (JD0 - ep)
        if r[F['pdes']] in SKIP: continue                    # drawn as worlds of their own
        cls = CLASSES.index(r[F['class']]) if r[F['class']] in CLASSES else len(CLASSES) - 1
        rows.append((a, e, i, om, w, M % (2 * math.pi), H, cls))
print(len(rows), 'asteroids, Trojans, centaurs and TNOs')
arr = np.array(rows, dtype=np.float64)
rec = np.zeros(len(rows), dtype=[('a', '<f4'), ('e', '<u2'), ('i', '<u2'), ('om', '<u2'), ('w', '<u2'), ('M', '<u2'), ('H', 'u1'), ('c', 'u1')])
rec['a'] = arr[:, 0]
rec['e'] = np.clip(np.round(arr[:, 1] * 65535), 0, 65535)
rec['i'] = np.clip(np.round(arr[:, 2] / 180 * 65535), 0, 65535)
rec['om'] = np.round((arr[:, 3] % 360) / 360 * 65535) % 65536
rec['w'] = np.round((arr[:, 4] % 360) / 360 * 65535) % 65536
rec['M'] = np.round(arr[:, 5] / (2 * math.pi) * 65535) % 65536
rec['H'] = np.clip(np.round(arr[:, 6] * 8), 0, 255)
rec['c'] = arr[:, 7]
# brightest first, so a partial draw shows the important ones
rec = rec[np.argsort(rec['H'], kind='stable')]
chunk = 800000; files = []
for k in range(0, len(rec), chunk):
    fn = 'smallbodies_%d.bin' % (k // chunk); rec[k:k + chunk].tofile(OUT + fn); files.append('data/' + fn)
    print(fn, os.path.getsize(OUT + fn) // 1024, 'kB')
# comets
def fixname(n): return {'C/2025 N1 (ATLAS)': '3I/ATLAS (C/2025 N1)', 'C/2019 Q4 (Borisov)': '2I/Borisov'}.get(n, n)
com = []
p = RAW + 'sbdb_comets.json'
if os.path.exists(p):
    d = json.load(open(p)); F = {k: i for i, k in enumerate(d['fields'])}
    for r in d['data']:
        try: q = float(r[F['q']]); e = float(r[F['e']]); i = float(r[F['i']]); om = float(r[F['om']]); w = float(r[F['w']]); tp = float(r[F['tp']])
        except (TypeError, ValueError): continue
        m1 = r[F['M1']]; k1 = r[F['K1']] if 'K1' in F else None
        com.append([fixname(r[F['full_name']].strip()), round(q, 9), round(e, 9), round(i, 6), round(om, 6), round(w, 6), round(tp, 6), float(m1) if m1 else 15.0, float(k1) if k1 else 10.0])
    json.dump(dict(fields=['name', 'q', 'e', 'i', 'om', 'w', 'tp', 'M1', 'K1'], data=com), open(OUT + 'comets.json', 'w'), separators=(',', ':'))
    print(len(com), 'comets')
import sys; sys.path.insert(0, '/home/claude/solar/prep'); from texlib import manifest, save_manifest
man = manifest(); man['smallbodies'] = dict(files=files, jd0=JD0, n=int(len(rec)), classes=CLASSES, comets='data/comets.json' if com else None); save_manifest(man)
