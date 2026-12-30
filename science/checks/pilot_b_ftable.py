"""P2-PILOTB-FTABLE (task NOV-02): pilot B's fitting table F (source/pilot_b/ftable.py, run on the Mac), checked
independently of the script that built it, against the pre-registered rules (science/pilot_B/PREREGISTRATION.md,
section 4) and the blinding.

Recomputes from the outputs: every station's group (SHA-256 of the name mod 3 must be 1 or 2); every night's year
(2016-2021); at least 10 readings per night; one row per station and night; each night's first and last readings lying
within that night (local noon to local noon, mean solar time at the station's longitude); finite brightness with
p16 <= median <= p84; the stations entering F (at least 30 nights); and, from the build report, that nothing under
sealed/ and no IDA file outside F was opened, and that the outputs are the files the report describes.

Verdict: PASS if every rule holds, FAIL otherwise. The counts are reported as INFO."""
import collections
import csv
import datetime
import hashlib
import json

from common import REPO, find, record, run


def group(name):
    return int(hashlib.sha256(name.encode('utf-8')).hexdigest(), 16) % 3


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main():
    P = find('pilot_b')
    D = P / 'derived'
    rows = list(csv.DictReader(open(D / 'F_station_nights.csv')))
    sts = list(csv.DictReader(open(D / 'F_stations.csv')))
    rep = json.load(open(D / 'F_report.json'))
    split = list(csv.DictReader(open(P / 'split_ida.tsv'), delimiter='\t'))
    stations = list(csv.DictReader(open(P / 'stations.csv')))
    known = {s['name'] for s in stations} | {r['name'] for r in split if r['set'] == 'F'}
    bad = collections.defaultdict(list)
    seen = set()
    for r in rows:
        k = (r['station'], r['night'])
        if k in seen: bad['duplicate_station_night'].append(k)
        seen.add(k)
        if group(r['station']) not in (1, 2): bad['heldout_station'].append(r['station'])
        if r['station'] not in known: bad['unknown_station'].append(r['station'])
        d = datetime.date.fromisoformat(r['night'])
        if not (2016 <= d.year <= 2021) or int(r['year']) != d.year: bad['year'].append(k)
        if int(r['n_readings']) < 10: bad['fewer_than_10_readings'].append(k)
        q16, q50, q84 = float(r['mag_p16']), float(r['mag_median']), float(r['mag_p84'])
        if not (q16 <= q50 <= q84) or not all(map(lambda x: x == x and abs(x) < 1e9, (q16, q50, q84))): bad['quantiles'].append(k)
        lon = float(r['lon'])
        noon = datetime.datetime.combine(d, datetime.time(12), datetime.timezone.utc) - datetime.timedelta(hours=lon / 15)
        for c in ('utc_first', 'utc_last'):
            t = datetime.datetime.strptime(r[c], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
            if not (noon - datetime.timedelta(seconds=1) <= t < noon + datetime.timedelta(days=1, seconds=1)): bad['reading_outside_its_night'].append((k, c))
    nights = collections.Counter(r['station'] for r in rows)
    st_bad = [s['station'] for s in sts if int(s['station_nights']) != nights.get(s['station'], 0)
              or int(s['enters_F']) != int(nights.get(s['station'], 0) >= 30)]
    audit = rep.get('audit', {})
    out_sha_ok = all(sha(D / pathlib_name(p)) == h for p, h in rep['outputs_sha256'].items())
    res = {'station_nights': len(rows), 'stations': len(nights), 'stations_entering_F': sum(n >= 30 for n in nights.values()),
           'nights_by_year_INFO': dict(sorted(collections.Counter(r['year'] for r in rows).items())),
           'nights_by_source_INFO': dict(collections.Counter(r['source'] for r in rows)),
           'readings_per_night_median_INFO': sorted(int(r['n_readings']) for r in rows)[len(rows) // 2] if rows else None,
           'violations': {k: (len(v), v[:5]) for k, v in bad.items()}, 'station_table_mismatches': st_bad,
           'audit': audit, 'outputs_match_report_sha256': out_sha_ok, 'build_counts_INFO': rep.get('counts'),
           'build_seconds_INFO': rep.get('seconds'), 'build_environment_INFO': rep.get('environment'),
           'grid_INFO': rep.get('grid'), 'script_sha256_INFO': rep.get('script_sha256')}
    ok = (not bad and not st_bad and not audit.get('sealed_opened') and not audit.get('ida_opened_not_F') and out_sha_ok
          and len(rows) > 0)
    c = rep.get('counts', {})
    summary = (f"F table: {len(rows)} clear, moonless, dark station-nights at {len(nights)} fitting stations, "
               f"{res['stations_entering_F']} of them with at least 30 nights (the pre-registered entry rule); every rule "
               f"re-checked from the outputs: {'no violation' if not bad and not st_bad else 'VIOLATIONS'}; nothing sealed and no non-F IDA file "
               f"opened; {c.get('pass', 0):,} of {c.get('readings_zenodo', 0) + c.get('readings_ida', 0):,} fitting readings pass the selection")
    record('P2-PILOTB-FTABLE', ['NOV-02'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[D / 'F_station_nights.csv', D / 'F_stations.csv', D / 'F_report.json', P / 'split_ida.tsv', P / 'stations.csv',
                   REPO / 'source' / 'pilot_b' / 'ftable.py', REPO / 'source' / 'pilot_b' / 'ephem.py',
                   REPO / 'science' / 'pilot_B' / 'PREREGISTRATION.md'],
           tolerance='every row: fitting station (SHA-256 mod 3 in {1, 2}), year 2016-2021, at least 10 readings, one row per station '
                     'and night, readings inside their night; station table consistent (enters F at 30 nights); no sealed or non-F '
                     'IDA file opened (pre-registration, section 4)',
           limitations=['The selection itself (Sun, Moon, clear sky, faulty readings) is applied by the build script; this check verifies '
                        'its outputs and the altitudes are validated separately (P2-PILOTB-EPH), but it does not re-read the raw readings.',
                        'Zenodo rows without a usable position are kept only inside a station\'s known first/last-seen dates; the files of '
                        'Oct 2016 to May 2017 carry no positions, so their rows are dropped (counted in build_counts_INFO).',
                        'Nights are noon to noon in local mean solar time; a night of 31 Dec 2021 loses its readings after midnight UTC, '
                        'which lie in a test-year file.'],
           notes=['Fits may start on F only (decision D15); T1 stays sealed.'])


def pathlib_name(p):
    import pathlib
    return pathlib.Path(p).name


run('P2-PILOTB-FTABLE', ['NOV-02'], main)
