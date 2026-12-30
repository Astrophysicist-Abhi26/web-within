"""P2-PILOTB-EPH (task NOV-02): the Sun and Moon altitudes that pilot B's night selection uses (source/pilot_b/ephem.py
on the grid of source/pilot_b/ephem_grid.js, Astronomy Engine), against JPL Horizons, as pre-registered in
science/prereg/PB-EPH_sun_moon_altitudes.json (written 2026-12-30 20:05 IST, before the code and before any fetch).

    python3 pilot_b_eph.py --sample OUT_TSV     draw the sample (12 fitting stations x 10 instants, rng seed 20261230)
    python3 pilot_b_eph.py                      compare with the Horizons answers (pilot_B/derived/horizons_eph_ref.tsv)

Verdict: PASS if every |altitude_ours - elevation_Horizons| <= 0.05 deg (Sun and Moon), FAIL otherwise. Reads no
brightness value."""
import csv
import datetime
import hashlib
import sys

import numpy as np

from common import REPO, find, record, run

sys.path.insert(0, str(REPO / 'source' / 'pilot_b'))
import ephem  # noqa: E402

GRID = 'derived/ephem_2016_2021_30min'
TOL = 0.05


def group(name):
    return int(hashlib.sha256(name.encode('utf-8')).hexdigest(), 16) % 3


def sample(out):
    P = find('pilot_b')
    st = sorted((s for s in csv.DictReader(open(P / 'stations.csv')) if group(s['name']) in (1, 2)), key=lambda s: s['name'])
    rng = np.random.default_rng(20261230)
    pick = rng.choice(len(st), 12, replace=False)
    t0 = datetime.datetime(2016, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    t1 = datetime.datetime(2022, 1, 1, tzinfo=datetime.timezone.utc).timestamp()
    times = np.round(rng.uniform(t0, t1, size=(12, 10)))
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n')
        w.writerow(['station', 'lat', 'lon', 'unix', 'utc'])
        for k, i in enumerate(pick):
            s = st[i]
            for t in times[k]:
                w.writerow([s['name'], s['lat'], s['lon'], int(t),
                            datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')])
    print(f'wrote {out}: 12 stations x 10 instants')


def main():
    P = find('pilot_b')
    ref = list(csv.DictReader(open(P / 'derived' / 'horizons_eph_ref.tsv'), delimiter='\t'))
    g = ephem.Grid(P / GRID)
    t = np.array([float(r['unix']) for r in ref])
    la = np.array([float(r['lat']) for r in ref]); lo = np.array([float(r['lon']) for r in ref])
    sun, moon = g.altitudes(t, la, lo)
    ours = np.where(np.array([r['body'] for r in ref]) == 'sun', sun, moon)
    hz = np.array([float(r['el_deg']) for r in ref])
    d = ours - hz
    res = {}
    for body, cut in (('sun', -18.0), ('moon', -5.0)):
        m = np.array([r['body'] == body for r in ref])
        a = np.abs(d[m])
        res[body] = {'n': int(m.sum()), 'median_abs_deg': float(np.median(a)), 'max_abs_deg': float(a.max()),
                     'mean_deg': float(d[m].mean()), 'within_tolerance': int((a <= TOL).sum()),
                     'cut_deg': cut, 'cut_disagreements': int(((ours[m] < cut) != (hz[m] < cut)).sum()),
                     'altitude_range_deg': [float(hz[m].min()), float(hz[m].max())]}
    worst = int(np.argmax(np.abs(d)))
    res['worst'] = {k: ref[worst][k] for k in ('station', 'utc', 'body', 'el_deg')} | {'ours_deg': float(ours[worst])}
    res['grid'] = {k: g.meta[k] for k in ('start_utc', 'end_utc', 'step_minutes', 'rows', 'library_sha256', 'node', 'f64_sha256')}
    res['stations'] = sorted({r['station'] for r in ref})
    ok = all(res[b]['within_tolerance'] == res[b]['n'] for b in ('sun', 'moon')) and len(ref) == 240
    summary = (f"Sun and Moon altitudes from our Astronomy Engine grid against JPL Horizons at {len(ref) // 2} instants on "
               f"{len(res['stations'])} fitting stations, 2016-2021: Sun median |diff| {res['sun']['median_abs_deg']:.5f} deg, max "
               f"{res['sun']['max_abs_deg']:.5f}; Moon median {res['moon']['median_abs_deg']:.5f}, max {res['moon']['max_abs_deg']:.5f} "
               f"(tolerance {TOL} deg); cut disagreements: Sun {res['sun']['cut_disagreements']}, Moon {res['moon']['cut_disagreements']}")
    record('P2-PILOTB-EPH', ['NOV-02'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[P / 'derived' / 'horizons_eph_ref.tsv', P / 'derived' / 'eph_sample.tsv', P / (GRID + '.f64'), P / (GRID + '.json'),
                   P / 'stations.csv', REPO / 'source' / 'pilot_b' / 'ephem.py', REPO / 'source' / 'pilot_b' / 'ephem_grid.js',
                   REPO / 'source' / 'pilot_b' / 'horizons_fetch.py', REPO / 'source' / 'solar-system' / 'test' / 'verify' / 'ae.js',
                   REPO / 'science' / 'prereg' / 'PB-EPH_sun_moon_altitudes.json'],
           tolerance=f'|altitude_ours - elevation_Horizons| <= {TOL} deg for every one of the 240 comparisons (pre-registered)',
           limitations=['Station heights set to 0 km in both computations.',
                        'UTC used as UT1 in our code (under 0.9 s); Horizons is given the instants in UT.',
                        'Geometric altitudes (no refraction): right for the -18 and -5 deg cuts, not for altitudes near the horizon.',
                        'The sample covers 12 of the fitting stations; the method is the same for every station.'],
           notes=['Internal consistency (not validation): at five test points the grid interpolation agreed with Astronomy Engine\'s own Horizon() to 1e-5 deg.'])


if __name__ == '__main__' and '--sample' in sys.argv:
    sample(sys.argv[sys.argv.index('--sample') + 1])
else:
    run('P2-PILOTB-EPH', ['NOV-02'], main)
