"""P2-MOON (tasks W6-01, W6-02): the Solar System engine's moon positions against JPL Horizons.

 1. Reproduce the 24 existing comparison cases (12 moons, one year before and six months after the scene epoch;
    references in source/solar-system/test/verify/drift.json, planet-centred, J2000 ecliptic, km, TDB).
 2. Independent epochs: Horizons vectors for the same moons every 5 years from 2000 to 2040 and every 5 days around
    the scene (downloaded by scripts/get_everything.sh into data/06_solar_system/horizons_validation/). BLOCKED until
    those files exist.
The engine's own code is used: src/01_core.js is wrapped for Node exactly as the browser runs it (moonOffset with JPL
mean elements, or Astronomy Engine for the Galilean moons). Reported: position error (km), error as a fraction of the
orbit radius, and the angle between the two directions seen from the planet (orbital phase error)."""
import json, pathlib, tempfile
import numpy as np
from common import find, record, run, Blocked

from moon_engine import PLANET, node_core, engine_positions, compare, stats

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
