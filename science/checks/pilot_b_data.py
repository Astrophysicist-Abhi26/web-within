"""P2-PILOTB-DATA (tasks DATA-04, NOV-02, NOV-03): pilot B's data, frozen by checksum before any fit
(pre-registration, section 7, step 1).

Reads what scripts/pilot_b_manifest.sh writes in Cosmic_Web/data/pilot_B: the SHA-256 of every file as stored, the md5
of every decompressed TESS-W file against the md5 Zenodo publishes, and the station list. Nothing here reads a
brightness value.

Verdict: FAIL if any TESS-W file differs from what Zenodo publishes; BLOCKED while a pre-registered data set is missing
(the VIIRS tiles; the TESS-W test years); PASS when everything is present and intact.

Since 13 Dec 2026 the months count the GUAIX archive's per-photometer IDA files (tess_ida/index.tsv, the pre-registration's
second TESS-W source, fetched 10 Dec and verified file by file by P2-PILOTB-IDA) as well as Zenodo's monthly files, which
end before the test years."""
import collections
import csv
import json
import re

from common import Blocked, REPO, find, record, run

MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
SHORT = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'sept': 9, 'oct': 10, 'nov': 11, 'dec': 12}


def month_of(name):
    """tess-october-2016.csv, tess-sept-2017.csv, stars4all-july-2020.csv -> (2016, 10)"""
    m = re.search(r'-([a-z]+)-(\d{4})\.csv', name)
    if not m:
        return None
    w = m.group(1); mo = MONTHS.index(w) + 1 if w in MONTHS else SHORT.get(w)
    return (int(m.group(2)), mo) if mo else None


def main():
    P = find('pilot_b')
    files = {k: P / v for k, v in (('md5', 'tess_w/md5_uncompressed.tsv'), ('sha256', 'SHA256SUMS.txt'), ('index', 'tess_w/index.tsv'),
                                   ('stations', 'stations.csv'), ('without_coordinates', 'stations_without_coordinates.csv'))}
    for k, f in files.items():
        if not f.exists():
            raise Blocked(f'{f} is missing: run scripts/pilot_b_manifest.sh on the Mac and stage data/pilot_B')
    rows = list(csv.DictReader(open(files['md5']), delimiter='\t'))
    mismatch = [r['file'] for r in rows if r['result'] == 'MISMATCH']
    csvs = [r for r in rows if r['result'] in ('match', 'MISMATCH')]
    zenodo = {month_of(r['file']) for r in csvs} - {None}
    ida_index = P / 'tess_ida' / 'index.tsv'; ida = collections.Counter()
    if ida_index.exists():
        for r in csv.DictReader(open(ida_index), delimiter='\t'):
            mm = re.search(r'_(\d{4})-(\d{2})\.dat$', r['path'])
            if mm: ida[(int(mm.group(1)), int(mm.group(2)))] += 1
    have = zenodo | set(ida)
    expected = [(y, m) for y in range(2016, 2026) for m in range(1, 13) if (y, m) >= (2016, 10)]   # Oct 2016 .. Dec 2025
    missing = [f'{y}-{m:02d}' for y, m in expected if (y, m) not in have]
    fit_missing = [m for m in missing if m < '2022-01']; test_missing = [m for m in missing if m >= '2022-01']
    hashed = [l.split(None, 1)[1].strip() for l in open(files['sha256']) if l.strip()]
    gan = [p for p in hashed if p.startswith('globe_at_night/')]
    stations = list(csv.DictReader(open(files['stations'])))
    noc = list(csv.DictReader(open(files['without_coordinates'])))
    moved = sorted({s['archive_name'] for s in stations if s['name'] != s['archive_name']})
    # VIIRS (science/pilot_B/VIIRS_PLAN.md): trimmed tile-years in viirs/index.csv against what the archive listed
    vx = P / 'viirs' / 'index.csv'; vl = P / 'viirs' / 'archive_listing.json'; vp = P / 'viirs_plan.json'
    vrows = {}
    if vx.exists():
        for r in csv.DictReader(open(vx)):
            vrows[(int(r['year']), r['tile'])] = r                     # a later row for the same tile-year wins
    listing = json.load(open(vl)) if vl.exists() else {'in_archive': [], 'absent': []}
    in_archive = {(int(x.split()[0]), x.split()[1]) for x in listing['in_archive']}
    not_trimmed = sorted(f'{y} {t}' for y, t in in_archive - set(vrows))
    hashed_viirs = {p for p in hashed if p.startswith('viirs/')}
    unhashed = sorted(r['trim_file'] for r in vrows.values() if 'viirs/' + r['trim_file'] not in hashed_viirs)
    res = {
        'T1_tess_w_integrity': {'zenodo_records': len(rows), 'csv_files': len(csvs), 'md5_match': len(csvs) - len(mismatch),
                                'md5_mismatch': mismatch, 'records_that_are_not_csv': [r['file'] for r in rows if r['result'] == 'not a CSV here']},
        'T2_checksums': {'files_hashed': len(hashed), 'tess_w': sum(p.startswith('tess_w/') for p in hashed), 'globe_at_night': len(gan),
                         'viirs': len(hashed_viirs)},
        'T3_months': {'expected_oct2016_to_dec2025': len(expected), 'present': len(have), 'missing_in_fitting_years': fit_missing,
                      'missing_in_test_years': len(test_missing), 'zenodo_months': len(zenodo), 'ida_months': len(ida),
                      'ida_files_per_test_year': {y: sum(n for (yy, m), n in ida.items() if yy == y) for y in range(2022, 2026)},
                      'fewest_ida_files_in_a_test_month': min([n for (y, m), n in ida.items() if y >= 2022] or [0])},
        'T4_stations': {'stations': len(stations), 'archive_names_with_coordinates': len({s['archive_name'] for s in stations}),
                        'moved_more_than_1km': moved, 'names_without_coordinates': len(noc),
                        'readings_without_coordinates': sum(int(r['readings']) for r in noc)},
        'T5_viirs': {'plan_tiles': len(json.load(open(vp))['tiles']) if vp.exists() else 0, 'tile_years_in_archive': len(in_archive),
                     'absent_from_archive': len(listing['absent']), 'trimmed': len(vrows), 'not_trimmed': not_trimmed,
                     'trimmed_without_sha256_in_manifest': unhashed,
                     'source_bytes': sum(int(r['source_bytes']) for r in vrows.values()),
                     'trim_bytes': sum(int(r['trim_bytes']) for r in vrows.values()),
                     'years': sorted({y for y, t in vrows}), 'tiles': len({t for y, t in vrows})},
        'globe_at_night_years': sorted(int(re.search(r'(\d{4})', p).group(1)) for p in gan if re.search(r'(\d{4})', p)),
    }
    blocked = []
    if not vrows:
        blocked.append('the VIIRS Black Marble tiles are not downloaded yet')
    elif not_trimmed or unhashed:
        blocked.append(f'{len(not_trimmed)} VIIRS tile-years of the archive are not trimmed yet and {len(unhashed)} trimmed ones are not in SHA256SUMS')
    if test_missing:
        blocked.append(f'{len(test_missing)} of the 48 test-year months of TESS-W are missing (UCM files on request, NOV-03)')
    verdict = 'FAIL' if mismatch else ('BLOCKED' if blocked else 'PASS')
    summary = (f"{len(csvs) - len(mismatch)}/{len(csvs)} TESS-W files identical to Zenodo after decompression; {len(hashed)} files hashed; "
               f"{len(have)} of {len(expected)} months present; {len(stations)} stations ({len(moved)} moved more than 1 km), "
               f"{len(noc)} names without coordinates" + (f"; missing: {'; '.join(blocked)}" if blocked else ''))
    record('P2-PILOTB-DATA', ['DATA-04', 'NOV-02', 'NOV-03'], verdict, summary, res,
           inputs=list(files.values()) + [f for f in (vx, vl, vp, ida_index) if f.exists()] + [REPO / 'science/pilot_B/PREREGISTRATION.md'],
           tolerance='every TESS-W file identical to Zenodo\'s published md5; every pre-registered data set present',
           limitations=['The md5 is taken on the decompressed stream, because the files are kept gzipped; SHA256SUMS.txt freezes them as stored.',
                        'Coordinates come only from the readings\' own latitude and longitude columns, which 34 of the 42 Zenodo files carry.',
                        'A photometer moved without its coordinates being updated in the archive cannot be detected here.',
                        'VIIRS tiles are kept trimmed (science/pilot_B/VIIRS_PLAN.md): full resolution within 100 km of a station, 2-arc-minute '
                        'block sums to 300 km; the full source tiles are deleted after a bit-for-bit read-back, their SHA-256 kept in viirs/index.csv.'],
           notes=['Produced on the Mac by scripts/pilot_b_manifest.sh and scripts/pilot_b_stations.py (source/datasets/ in the repository).',
                  'The IDA files\' integrity is P2-PILOTB-IDA\'s test (10 Dec 2026: 4,389 of 4,389 re-read on the Mac, size and SHA-256 match); here they count only towards the months present.'])


run('P2-PILOTB-DATA', ['DATA-04', 'NOV-02', 'NOV-03'], main)
