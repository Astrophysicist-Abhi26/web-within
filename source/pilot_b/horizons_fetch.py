"""Pilot B, P2-PILOTB-EPH reference (science/prereg/PB-EPH_sun_moon_altitudes.json): JPL Horizons apparent, airless
elevations of the Sun and the Moon for the sampled stations and instants.

    python3 horizons_fetch.py SAMPLE_TSV OUT_TSV

SAMPLE_TSV (from science/checks/pilot_b_eph.py --sample) has station, lat, lon, unix, utc. One Horizons request per
station and body: observer table, quantity 4 (azimuth and elevation, apparent, airless), observer at the station's
geodetic longitude and latitude with height 0 km, the instants as a list of Julian dates in UT. Standard library only;
a plain urllib request (no disguised client)."""
import csv
import sys
import time
import urllib.parse
import urllib.request

API = 'https://ssd.jpl.nasa.gov/api/horizons.api'
BODIES = {'sun': '10', 'moon': '301'}


def query(body, lat, lon, jds):
    p = {'format': 'text', 'COMMAND': f"'{BODIES[body]}'", 'OBJ_DATA': 'NO', 'MAKE_EPHEM': 'YES', 'EPHEM_TYPE': 'OBSERVER',
         'CENTER': "'coord@399'", 'COORD_TYPE': 'GEODETIC', 'SITE_COORD': f"'{lon % 360:.6f},{lat:.6f},0'",
         'TLIST': "'" + ' '.join(f'{j:.8f}' for j in jds) + "'", 'TLIST_TYPE': 'JD', 'TIME_TYPE': 'UT',
         'QUANTITIES': "'4'", 'ANG_FORMAT': 'DEG', 'EXTRA_PREC': 'YES', 'CSV_FORMAT': 'YES', 'APPARENT': 'AIRLESS',
         'CAL_FORMAT': 'JD'}
    url = API + '?' + urllib.parse.urlencode(p)
    for attempt in range(4):
        try:
            txt = urllib.request.urlopen(url, timeout=120).read().decode()
            break
        except Exception as e:                                      # network hiccup: wait and retry
            if attempt == 3: raise
            time.sleep(10 * (attempt + 1))
    if '$$SOE' not in txt:
        raise RuntimeError(f'no ephemeris in the Horizons answer for {body} at {lat},{lon}:\n{txt[:2000]}')
    rows = []
    for line in txt.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines():
        f = [x.strip() for x in line.strip().rstrip(',').split(',')]  # 'JD, sun flag, moon flag, az, el,'
        rows.append((float(f[0]), float(f[-2]), float(f[-1])))        # JD (UTC), azimuth, elevation
    return rows, txt.split('$$SOE')[0][-600:]


def main(sample, out):
    S = list(csv.DictReader(open(sample), delimiter='\t'))
    by = {}
    for r in S:
        by.setdefault((r['station'], r['lat'], r['lon']), []).append(r)
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n')
        w.writerow(['station', 'lat', 'lon', 'unix', 'utc', 'body', 'jd_ut_horizons', 'az_deg', 'el_deg'])
        for (st, la, lo), rs in by.items():
            rs = sorted(rs, key=lambda r: float(r['unix']))
            jds = [float(r['unix']) / 86400.0 + 2440587.5 for r in rs]
            for body in BODIES:
                got, _ = query(body, float(la), float(lo), jds)
                if len(got) != len(rs):
                    raise RuntimeError(f'{st} {body}: asked {len(rs)} instants, got {len(got)}')
                for r, j, (jh, az, el) in zip(rs, jds, got):
                    if abs(jh - j) * 86400 > 1.0:
                        raise RuntimeError(f'{st} {body}: instant mismatch {jh} vs {j}')
                    w.writerow([st, la, lo, r['unix'], r['utc'], body, f'{jh:.8f}', f'{az:.6f}', f'{el:.6f}'])
                time.sleep(1.0)                                     # be gentle with the API
    print(f'wrote {out}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
