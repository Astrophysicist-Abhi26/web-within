"""The Build 17 Solar System engine's moon positions, run in Node exactly as the browser runs them (shared by the moon checks)."""
import json, pathlib, re, subprocess
import numpy as np
from common import find

PLANET = {'Mars': 499, 'Jupiter': 599, 'Saturn': 699, 'Uranus': 799, 'Neptune': 899, 'Pluto': 999}

def node_core(tmp):
    src = find('solar_src'); ver = find('moon_ref')
    core = (src / '01_core.js').read_text()
    core = re.sub(r"const EMBED = .*?\n", '', core)
    core = re.sub(r"const Q = new URLSearchParams\(.*?\), TEST = .*?;", "const Q = new URLSearchParams(''), TEST = false;", core)
    rot = find('solar_data', 'rot.json')
    core += ("\nROT = JSON.parse(require('fs').readFileSync(" + json.dumps(str(rot)) + ", 'utf8')).bodies;\n"
             "function planetPole(id) { const rm = rotModel(id); return rm ? { ra: rm.ra[0], dec: rm.dec[0] } : { ra: 0, dec: 90 }; }\n"
             "module.exports = { moonOffset, planetPole, vlen, vsub, helioAE, eqj2ecl, AU, A };\n")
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
// as the engine draws them (02_bodies.js updatePositions): the Moon from Astronomy Engine's HelioVector, the Galilean moons
// from its JupiterMoons (L1.2), not from moonOffset; the epochs are TDB, taken as TT (they differ by < 2 ms)
const AEID = {{ 301: 'moon', 501: 'io', 502: 'europa', 503: 'ganymede', 504: 'callisto' }};
const out = JSON.parse(fs.readFileSync('cases.json', 'utf8')).map(([id, jd]) => {{
  if (AEID[id]) {{
    const at = C.A.AstroTime.FromTerrestrialTime(jd - 2451545.0);
    if (id === 301) {{ const mo = C.helioAE(301, at), ea = C.helioAE(399, at); return [[mo[0] - ea[0], mo[1] - ea[1], mo[2] - ea[2]], null]; }}
    const s = C.A.JupiterMoons(at)[AEID[id]]; return [C.eqj2ecl(s.x * C.AU, s.y * C.AU, s.z * C.AU), null];
  }}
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

