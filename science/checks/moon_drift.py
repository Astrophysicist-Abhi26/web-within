"""P2-MOON (tasks W6-01, W6-02): the Solar System engine's moon positions against JPL Horizons.

 1. Reproduce the 24 existing comparison cases (12 moons, one year before and six months after the scene epoch;
    references in source/solar-system/test/verify/drift.json, planet-centred, J2000 ecliptic, km, TDB).
 2. Independent epochs: Horizons vectors for the same moons every 5 years from 2000 to 2040 and every 5 days around
    the scene (downloaded by scripts/get_everything.sh into data/06_solar_system/horizons_validation/). BLOCKED until
    those files exist.
The engine's own code is used: src/01_core.js is wrapped for Node exactly as the browser runs it (moonOffset with JPL
mean elements, or Astronomy Engine for the Galilean moons). Reported: position error (km), error as a fraction of the
orbit radius, and the angle between the two directions seen from the planet (orbital phase error)."""
import json, pathlib, re, subprocess, tempfile
import numpy as np
from common import find, record, run, Blocked

PLANET = {'Mars': 499, 'Jupiter': 599, 'Saturn': 699, 'Uranus': 799, 'Neptune': 899, 'Pluto': 999}

def node_core(tmp):
    src = find('solar_src'); ver = find('moon_ref')
    core = (src / '01_core.js').read_text()
    core = re.sub(r"const EMBED = .*?\n", '', core)
    core = re.sub(r"const Q = new URLSearchParams\(.*?\), TEST = .*?;", "const Q = new URLSearchParams(''), TEST = false;", core)
    rot = find('solar_data', 'rot.json')
    core += ("\nROT = JSON.parse(require('fs').readFileSync(" + json.dumps(str(rot)) + ", 'utf8')).bodies;\n"
             "function planetPole(id) { const rm = rotModel(id); return rm ? { ra: rm.ra[0], dec: rm.dec[0] } : { ra: 0, dec: 90 }; }\n"
             "module.exports = { moonOffset, planetPole, vlen, vsub };\n")
    (tmp / 'core_node.js').write_text("global.window = globalThis; global.location = { search: '' }; globalThis.Astronomy = require(" + json.dumps(str(ver / 'ae.js')) + ");\n" + core)
    return src / '01_core.js', rot

def engine_positions(cases, tmp):
    """cases: list of (moon_id, jd); returns planet-centred engine vectors (km, J2000 ecliptic)."""
    moons = find('solar_data', 'moons.json')
    (tmp / 'cases.json').write_text(json.dumps(cases))
    js = f"""
const C = require('./core_node.js'); const fs = require('fs');
const moons = JSON.parse(fs.readFileSync({json.dumps(str(moons))}, 'utf8'));
const PID = {json.dumps(PLANET)};
const out = JSON.parse(fs.readFileSync('cases.json', 'utf8')).map(([id, jd]) => {{
  const m = moons.find(x => x.id === id), e = C.moonOffset(m, jd, C.planetPole(PID[m.planet]));
  if (!m.bary) return [e, null];
  const ch = moons.find(q => q.id === 901);           // as drift.js: Horizons' Pluto-centred vector -> the engine's barycentric one
  return [e, C.moonOffset(ch, jd, C.planetPole(999)).map(x => x * ch.GM / (869.6 + ch.GM))]; }});
console.log(JSON.stringify(out));"""
    (tmp / 'run.js').write_text(js)
    r = subprocess.run(['node', 'run.js'], cwd=tmp, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout), moons

def compare(cases, ref, tmp, moons_meta):
    eng, moons = engine_positions([(int(i), float(j)) for i, j in cases], tmp)
    M = {m['id']: m for m in json.loads(pathlib.Path(moons).read_text())}
    rows = []
    for (i, jd), (e, corr), v in zip(cases, eng, ref):
        m = M[int(i)]; v = np.array(v, float); e = np.array(e, float)
        if corr is not None: v = v - np.array(corr)        # Pluto-system moon: compare barycentric vectors, as drift.js does
        d = float(np.linalg.norm(e - v)); r = float(np.linalg.norm(v))
        ang = float(np.degrees(np.arccos(np.clip(np.dot(e, v) / np.linalg.norm(e) / r, -1, 1))))
        rows.append({'id': int(i), 'name': m['name'], 'jd': float(jd), 'err_km': d, 'err_over_radius': d / r, 'angle_deg': ang})
    return rows

def stats(rows, key):
    a = np.array([r[key] for r in rows]); return {'median': float(np.median(a)), 'p95': float(np.percentile(a, 95)), 'max': float(a.max())}

def main():
    tmp = pathlib.Path(tempfile.mkdtemp())
    core_file, rot = node_core(tmp)
    ref_file = find('moon_ref', 'drift.json'); ref = json.loads(ref_file.read_text())
    cases, vecs = [], []
    for i, rows in ref.items():
        for jd, x, y, z in rows: cases.append((int(i), jd)); vecs.append([x, y, z])
    rows = compare(cases, vecs, tmp, None)
    print(f"{'id':>6} {'moon':10} {'JD':>11} {'error km':>12} {'err/r':>8} {'angle deg':>9}")
    for r in rows: print(f"{r['id']:6d} {r['name']:10} {r['jd']:11.1f} {r['err_km']:12.1f} {r['err_over_radius']:8.4f} {r['angle_deg']:9.3f}")
    res = {'cases': rows, 'angle_deg': stats(rows, 'angle_deg'), 'err_over_radius': stats(rows, 'err_over_radius')}
    record('P2-MOON-24', ['W6-01', 'W6-02'], 'INFO',
           f"24 cases reproduced: phase error median {res['angle_deg']['median']:.2f} deg, 95th pct {res['angle_deg']['p95']:.2f}, max {res['angle_deg']['max']:.2f} deg "
           f"(worst {max(rows, key=lambda r: r['angle_deg'])['name']}); no tolerance was declared for these mean-element orbits",
           res, inputs=[ref_file, core_file, rot], tolerance=None,
           limitations=['Two epochs per moon only; see P2-MOON-NEW for independent epochs.'])
    # independent epochs
    def new():
        d = find('horizons_val'); files = sorted(d.glob('*.txt'))
        if not files: raise Blocked('no Horizons validation files yet in ' + str(d))
        cases, vecs, bad = [], [], []
        for f in files:
            mid = int(f.name.split('_')[0]); t = f.read_text()
            if '$$SOE' not in t: bad.append(f.name); continue
            for line in t.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines():
                p = [x.strip() for x in line.split(',')]
                cases.append((mid, float(p[0]))); vecs.append([float(p[2]), float(p[3]), float(p[4])])
        rows = compare(cases, vecs, tmp, None)
        by = {}
        for r in rows: by.setdefault(r['name'], []).append(r)
        per = {k: {'n': len(v), 'angle_deg': stats(v, 'angle_deg'), 'err_over_radius': stats(v, 'err_over_radius'),
                   'angle_vs_year': [[round(2000 + (r['jd'] - 2451544.5) / 365.25, 2), round(r['angle_deg'], 4)] for r in sorted(v, key=lambda r: r['jd'])]}
               for k, v in by.items()}
        for k, v in per.items(): print(f"{k:10} n={v['n']:3d} angle median {v['angle_deg']['median']:8.3f} max {v['angle_deg']['max']:8.3f} deg")
        record('P2-MOON-NEW', ['W6-01', 'W6-02'], 'INFO',
               f"{len(rows)} independent Horizons epochs (2000-2040 and the scene +-30 d): phase error median {stats(rows, 'angle_deg')['median']:.2f} deg, "
               f"max {stats(rows, 'angle_deg')['max']:.1f} deg; unreadable files: {len(bad)}",
               {'per_moon': per, 'unreadable_files': bad}, inputs=files + [core_file], tolerance=None,
               limitations=['Mean-element orbits drift by design; this measures over which interval they stay usable.'])
    run('P2-MOON-NEW', ['W6-01', 'W6-02'], new)

run('P2-MOON-24', ['W6-01', 'W6-02'], main)
