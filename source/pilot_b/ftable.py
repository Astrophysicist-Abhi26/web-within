"""Pilot B, procedure step 3 (science/pilot_B/PREREGISTRATION.md, sections 4 and 7): the fitting table F, one row per
fitting-station night. Built before any fit; no model is involved.

As pre-registered (section 4). A station-night is the median zenith brightness (mag/arcsec^2, TESS-W band) of its
readings that pass the selection, and needs at least 10 of them. Selection: Sun below -18 deg; Moon below -5 deg; the
TESS-W infrared sensor's ambient minus sky temperature at least 20 C (clear); readings the archive marks as faulty
removed. F = fitting stations (SHA-256 of the station name, as an integer, mod 3 = 1 or 2) x fitting years 2016-2021.
A station enters F if it has at least 30 station-nights in it (flagged here, not dropped).

Implementation choices, fixed on 30 Dec 2026 before any brightness value was read; none depends on a brightness value:
- Positions of the Sun and the Moon: source/pilot_b/ephem.py on the Astronomy Engine grid, validated against JPL Horizons
  by P2-PILOTB-EPH (largest difference 0.002 deg against a 0.05 deg tolerance). Topocentric geometric altitudes of the
  bodies' centres, station height 0.
- Night: the readings from local noon to the next local noon in local mean solar time (UTC + longitude / 15 h), named
  by the evening's date; a night's year is that date's year.
- Faulty readings: the archives write a brightness of 0 when there is no measurement (Zenodo 'mag'; IDA 'MSAS', where the
  frequency is then 0 too). A reading whose time, brightness or (IDA) frequency is not a number, or whose brightness or
  frequency is 0 or below, is faulty.
- Infrared temperatures: an ambient AND a sky temperature both exactly 0 means the infrared sensor gave no values (in the
  data such pairs sit between ordinary readings, while a sky temperature of exactly 0 alone occurs where the series
  crosses zero and is kept). Such readings, and readings with a temperature that is not a number, fail the clear-sky test.
- Station names: IDA files take their name and position from the frozen split (split_ida.tsv); a file whose header has
  no position uses its station's stations.csv position, and is skipped (counted) if the name has none. Zenodo rows take
  the stations.csv entry of their archive name whose position lies within 1 km of the row's position. The Zenodo files
  of Oct 2016 to May 2017 carry no positions at all: a row without a usable position is kept only if its date lies
  inside the first/last-seen dates of exactly one entry of its archive name, i.e. where the station is known to have
  been at that place before and after; otherwise it is dropped (counted). Photometers were often run elsewhere (for
  example at the calibration laboratory) before they were installed, so earlier rows are not assigned to a later place.
- Duplicate time stamps within a station are kept once.

Blinding: the script opens only stations.csv, split_ida.tsv, the ephemeris grid, the Zenodo monthly files and the IDA
files whose set is F. It never opens anything under sealed/. A Zenodo row of a held-out name is dropped on its name (and,
for a station that moved, its position) before any other field is converted; no statistic is formed from it.

Usage, on the Mac, from Cosmic_Web/data/pilot_B:
    python3 <scripts>/pilot_b/ftable.py --grid derived/ephem_2016_2021_30min [--out derived]
Writes OUT/F_station_nights.csv, OUT/F_stations.csv and OUT/F_report.json. Needs numpy and pandas."""
import argparse
import collections
import csv
import datetime
import glob
import gzip
import hashlib
import json
import math
import os
import platform
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ephem  # noqa: E402

SUN_CUT, MOON_CUT, CLEAR_DT, MIN_READINGS, MIN_NIGHTS = -18.0, -5.0, 20.0, 10, 30
YEARS = (2016, 2021)
R_KM = 6371.0088


def group(name):
    return int(hashlib.sha256(name.encode('utf-8')).hexdigest(), 16) % 3


def km(a, b):
    p1, l1, p2, l2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * R_KM * math.asin(min(1.0, math.sqrt(h)))


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


class Opened:
    """every file the script opens, for the blinding audit"""
    def __init__(self): self.paths = []
    def add(self, p):
        rp = os.path.relpath(p)
        if rp.split(os.sep)[0] == 'sealed': raise SystemExit(f'refusing to open {rp}: the sealed set is not to be read')
        self.paths.append(rp); return p


def load_stations(opened):
    st = list(csv.DictReader(open(opened.add('stations.csv'))))
    by = collections.defaultdict(list)
    for s in st:
        by[s['archive_name']].append({'name': s['name'], 'pos': (float(s['lat']), float(s['lon'])),
                                      'first': s['first_seen'], 'last': s['last_seen'], 'fit': group(s['name']) in (1, 2)})
    return st, by


def usable(lat_s, lon_s):
    try:
        la, lo = float(lat_s), float(lon_s)
    except ValueError:
        return False
    return math.isfinite(la) and math.isfinite(lo) and not (la == 0 and lo == 0) and abs(la) <= 90 and abs(lo) <= 180


def assign(entries, lat_s, lon_s, day):
    """the stations.csv entry of a Zenodo row, or None"""
    if usable(lat_s, lon_s):
        la, lo = float(lat_s), float(lon_s)
        best = min(entries, key=lambda e: km(e['pos'], (la, lo)))
        return best if km(best['pos'], (la, lo)) <= 1.0 else None
    inside = [e for e in entries if e['first'] <= day <= e['last']]
    return inside[0] if len(inside) == 1 else None


class Station:
    def __init__(self, name, archive, lat, lon):
        self.name, self.archive, self.lat, self.lon = name, archive, lat, lon
        self.t, self.mag, self.src = [], [], []


def select(st, t, mag, tamb, tsky, freq, source, cnt, grid):
    """apply the pre-registered selection to one batch of one station's readings; keep the passing ones"""
    n = len(t)
    cnt['readings_' + source] += n
    good_t = ~np.isnat(t)
    tt = np.where(good_t, t, np.datetime64('2018-01-01T00:00:00')).astype('datetime64[s]').astype(np.int64).astype(float)
    faulty = ~good_t | ~np.isfinite(mag) | (mag <= 0)
    if freq is not None:
        faulty |= ~np.isfinite(freq) | (freq <= 0)
    inside = good_t & (tt >= grid.t[0]) & (tt < grid.t[-1])             # the grid spans 2016-01-01 to 2022-01-02 UTC
    sun, moon = np.full(n, np.nan), np.full(n, np.nan)
    if inside.any():
        sun[inside], moon[inside] = grid.altitudes(tt[inside], st.lat, st.lon)
    ir_missing = ((tamb == 0) & (tsky == 0)) | ~np.isfinite(tamb) | ~np.isfinite(tsky)
    cloudy = ~ir_missing & ((tamb - tsky) < CLEAR_DT)
    sun_up = ~(sun < SUN_CUT)                                            # NaN (outside the years) counts as failing
    moon_up = ~(moon < MOON_CUT)
    for k, m in (('faulty', faulty), ('ir_missing', ir_missing), ('cloudy', cloudy), ('sun_above_-18', sun_up),
                 ('moon_above_-5', moon_up), ('outside_years', ~inside)):
        cnt['fail_' + k] += int(m.sum())
    keep = ~(faulty | ir_missing | cloudy | sun_up | moon_up | ~inside)
    cnt['pass'] += int(keep.sum())
    st.t.append(tt[keep]); st.mag.append(mag[keep]); st.src.append(np.full(int(keep.sum()), source == 'ida'))


def num(series):
    return pd.to_numeric(series, errors='coerce').to_numpy(dtype=float)


def read_zenodo(paths, by_archive, stations, cnt, grid, opened, file_log):
    fit_names = {e['name'] for es in by_archive.values() for e in es if e['fit']}
    any_fit = {a for a, es in by_archive.items() if any(e['fit'] for e in es)}
    memo, valid = {}, {}
    for p in paths:
        rows = collections.defaultdict(lambda: ([], [], [], []))
        n_lines = 0
        with gzip.open(opened.add(p), 'rt', encoding='utf-8', errors='replace') as fh:
            head = next(fh).strip().split(',')
            col = {c: i for i, c in enumerate(head)}
            if not {'name', 'tamb', 'tsky', 'mag', 'tstamp'} <= set(col):
                raise SystemExit(f'{p}: unexpected columns {head}')
            iN, iA, iS, iM, iT = (col[c] for c in ('name', 'tamb', 'tsky', 'mag', 'tstamp'))
            iLa, iLo = col.get('latitude'), col.get('longitude')
            nf = len(head)
            for line in fh:
                n_lines += 1
                f = line.rstrip('\n').split(',')
                if len(f) != nf:
                    cnt['zenodo_bad_lines'] += 1; continue
                lat_s = f[iLa] if iLa is not None else ''
                lon_s = f[iLo] if iLo is not None else ''
                a = f[iN]
                if a not in by_archive:
                    cnt['zenodo_rows_name_without_station'] += 1; continue
                if a not in any_fit:
                    cnt['zenodo_rows_heldout_dropped'] += 1; continue            # dropped on the name alone
                ts = f[iT]
                ok = valid.get((lat_s, lon_s))
                if ok is None:
                    ok = valid.setdefault((lat_s, lon_s), usable(lat_s, lon_s))
                if ok:
                    key = (a, lat_s, lon_s)                              # placements by position
                    e = memo[key] if key in memo else memo.setdefault(key, assign(by_archive[a], lat_s, lon_s, ts[:10]))
                else:
                    key = (a, ts[:10])                                   # placements by date
                    e = memo[key] if key in memo else memo.setdefault(key, assign(by_archive[a], '', '', ts[:10]))
                if e is None:
                    cnt['zenodo_rows_unplaced'] += 1; continue
                if e['name'] not in fit_names:
                    cnt['zenodo_rows_heldout_dropped'] += 1; continue            # a held-out name of a moved station
                r = rows[e['name']]
                r[0].append(ts[:19]); r[1].append(f[iA]); r[2].append(f[iS]); r[3].append(f[iM])
        file_log.append({'file': p, 'lines': n_lines, 'sha256': sha256_file(p)})
        for name, (ts, ta, tk, mg) in rows.items():
            st = stations[name]
            t = pd.to_datetime(pd.Series(ts), format='%Y-%m-%dT%H:%M:%S', errors='coerce').to_numpy(dtype='datetime64[s]')
            select(st, t, num(pd.Series(mg)), num(pd.Series(ta)), num(pd.Series(tk)), None, 'zenodo', cnt, grid)


def read_ida(split_rows, stations, cnt, grid, opened, file_log):
    for r in split_rows:
        base = os.path.join('tess_ida', r['path'])
        p = base + '.gz' if os.path.exists(base + '.gz') else base
        st = stations[r['name']]
        df = pd.read_csv(opened.add(p), sep=';', comment='#', header=None, usecols=[0, 2, 3, 4, 5],
                         names=['utc', 'tamb', 'tsky', 'freq', 'msas'], dtype=str, on_bad_lines='skip', engine='c')
        t = pd.to_datetime(df['utc'].str.strip(), format='ISO8601', errors='coerce', utc=True)
        t = t.dt.tz_localize(None).to_numpy(dtype='datetime64[s]')
        file_log.append({'file': p, 'lines': int(len(df)), 'sha256': sha256_file(p)})
        select(st, t, num(df['msas']), num(df['tamb']), num(df['tsky']), num(df['freq']), 'ida', cnt, grid)


def save_part(parts_dir, part, stations, cnt, opened, file_log, zspec, ispec, t0):
    """the passing readings of this part, per station, and its counts; the table is built later by --merge"""
    os.makedirs(parts_dir, exist_ok=True)
    names = sorted(n for n, st in stations.items() if st.t and sum(len(x) for x in st.t))
    idx = [np.full(sum(len(x) for x in stations[n].t), k, dtype=np.int32) for k, n in enumerate(names)]
    cat = lambda attr: np.concatenate([np.concatenate(getattr(stations[n], attr)) for n in names]) if names else np.array([])
    np.savez(os.path.join(parts_dir, part + '.npz'), names=np.array(names), idx=np.concatenate(idx) if idx else np.array([], np.int32),
             t=cat('t'), mag=cat('mag'), src=cat('src'))
    counts = {k: v for k, v in cnt.items() if k != 'ida_files_without_position'}     # a setup count, made once by --merge
    json.dump({'part': part, 'zenodo_slice': zspec, 'ida_slice': ispec, 'counts': counts, 'files': file_log,
               'opened': opened.paths, 'seconds': round(time.time() - t0, 1)}, open(os.path.join(parts_dir, part + '.json'), 'w'), indent=1)
    print(json.dumps({'part': part, 'files': len(file_log), 'pass': cnt['pass'], 'seconds': round(time.time() - t0, 1)}))


def merge_parts(parts_dir, stations, cnt, opened, file_log):
    info = []
    for j in sorted(glob.glob(os.path.join(parts_dir, '*.json'))):
        meta = json.load(open(opened.add(j)))
        z = np.load(opened.add(j[:-5] + '.npz'))
        names = list(z['names'])
        for k, n in enumerate(names):
            if n not in stations:
                raise SystemExit(f'part {j}: unknown station {n}')
            m = z['idx'] == k
            stations[n].t.append(z['t'][m]); stations[n].mag.append(z['mag'][m]); stations[n].src.append(z['src'][m])
        cnt.update(meta['counts']); file_log.extend(meta['files'])
        opened.paths.extend(p for p in meta['opened'] if p.startswith(('tess_w', 'tess_ida', 'sealed')))
        info.append({'part': meta['part'], 'zenodo_slice': meta['zenodo_slice'], 'ida_slice': meta['ida_slice'],
                     'files': len(meta['files']), 'seconds': meta['seconds']})
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grid', required=True)
    ap.add_argument('--out', default='derived')
    ap.add_argument('--quick', action='store_true', help='test run: 2 Zenodo files and 20 IDA files, written to OUT/quick')
    ap.add_argument('--zenodo', default=':', help='slice i:j of the sorted Zenodo files (with --part)')
    ap.add_argument('--ida', default=':', help='slice i:j of the F IDA files in split order (with --part)')
    ap.add_argument('--part', default=None, help='process the slices and save them as OUT/F_parts/PART.npz/.json, then stop')
    ap.add_argument('--merge', action='store_true', help='build the table from every OUT/F_parts/*.npz instead of reading data')
    a = ap.parse_args()
    t0 = time.time()
    opened = Opened()
    cnt = collections.Counter()
    grid = ephem.Grid(a.grid)
    opened.add(a.grid + '.f64'); opened.add(a.grid + '.json')
    st_rows, by_archive = load_stations(opened)
    split = list(csv.DictReader(open(opened.add('split_ida.tsv')), delimiter='\t'))
    f_split = [r for r in split if r['set'] == 'F']
    stations = {}
    for s in st_rows:
        if group(s['name']) in (1, 2):
            stations[s['name']] = Station(s['name'], s['archive_name'], float(s['lat']), float(s['lon']))
    for r in f_split:                                      # IDA names (including moves) at their header positions
        if r['name'] not in stations:
            if r['lat'] == '' or r['lon'] == '':
                cnt['ida_files_without_position'] += 1; continue
            stations[r['name']] = Station(r['name'], r['archive_name'], float(r['lat']), float(r['lon']))
    assert all(group(n) in (1, 2) for n in stations), 'a held-out name reached the station list'
    file_log = []
    zen_all = sorted(p for p in glob.glob('tess_w/*.csv.gz'))
    ida_all = [r for r in f_split if r['name'] in stations]
    cut = lambda spec, xs: xs[slice(*[int(v) if v else None for v in spec.split(':')])]
    zen, ida = cut(a.zenodo, zen_all), cut(a.ida, ida_all)
    if a.quick:
        zen, ida, a.out = zen_all[:2], ida_all[:20], os.path.join(a.out, 'quick')
    parts_dir = os.path.join(a.out, 'F_parts')
    if a.merge:
        part_info = merge_parts(parts_dir, stations, cnt, opened, file_log)
        want = set(zen_all) | {os.path.join('tess_ida', r['path']) for r in ida_all}
        got = [f['file'].removesuffix('.gz') if f['file'].startswith('tess_ida') else f['file'] for f in file_log]
        dup = sorted(x for x, k in collections.Counter(got).items() if k > 1)
        missing = sorted(want - set(got))
        if dup or missing:
            raise SystemExit(f'parts do not cover the inputs exactly once: duplicated {dup[:5]}, missing {missing[:5]}')
    else:
        read_zenodo(zen, by_archive, stations, cnt, grid, opened, file_log)
        read_ida(ida, stations, cnt, grid, opened, file_log)
        if a.part:
            save_part(parts_dir, a.part, stations, cnt, opened, file_log, a.zenodo, a.ida, t0)
            return

    rows, per_station = [], []
    for name in sorted(stations):
        st = stations[name]
        if not st.t:
            continue
        t = np.concatenate(st.t); mag = np.concatenate(st.mag); ida = np.concatenate(st.src)
        if t.size == 0:
            continue
        t, i = np.unique(t, return_index=True); mag = mag[i]; ida = ida[i]       # duplicate stamps kept once
        cnt['duplicates_dropped'] += int(sum(len(x) for x in st.t) - t.size)
        night = np.floor((t + st.lon * 240.0 - 43200.0) / 86400.0).astype(np.int64)
        order = np.argsort(night, kind='stable')
        t, mag, ida, night = t[order], mag[order], ida[order], night[order]
        cuts = np.flatnonzero(np.diff(night)) + 1
        n_ok = 0
        for s, e in zip(np.r_[0, cuts], np.r_[cuts, night.size]):
            d = datetime.date(1970, 1, 1) + datetime.timedelta(days=int(night[s]))
            if not (YEARS[0] <= d.year <= YEARS[1]):
                cnt['nights_outside_years'] += 1; continue
            n = e - s
            if n < MIN_READINGS:
                cnt['nights_below_10_readings'] += 1; continue
            m = mag[s:e]
            q16, q50, q84 = np.percentile(m, [16, 50, 84])
            src = 'ida' if ida[s:e].all() else ('zenodo' if not ida[s:e].any() else 'both')
            rows.append([name, st.archive, f'{st.lat:.6f}', f'{st.lon:.6f}', d.isoformat(), d.year, n, f'{q50:.4f}',
                         f'{q16:.4f}', f'{q84:.4f}',
                         datetime.datetime.fromtimestamp(t[s], datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                         datetime.datetime.fromtimestamp(t[e - 1], datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), src])
            n_ok += 1
        per_station.append([name, st.archive, f'{st.lat:.6f}', f'{st.lon:.6f}', n_ok, int(n_ok >= MIN_NIGHTS)])

    os.makedirs(a.out, exist_ok=True)
    out_nights = os.path.join(a.out, 'F_station_nights.csv')
    with open(out_nights, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['station', 'archive_name', 'lat', 'lon', 'night', 'year', 'n_readings', 'mag_median', 'mag_p16', 'mag_p84',
                    'utc_first', 'utc_last', 'source'])
        w.writerows(rows)
    out_st = os.path.join(a.out, 'F_stations.csv')
    with open(out_st, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['station', 'archive_name', 'lat', 'lon', 'station_nights', 'enters_F'])
        w.writerows(per_station)
    ida_opened = [p for p in opened.paths if p.startswith('tess_ida' + os.sep)]
    f_paths = {os.path.join('tess_ida', r['path']) for r in f_split}
    rep = {'built_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
           'script_sha256': sha256_file(os.path.abspath(__file__)), 'ephem_sha256': sha256_file(ephem.__file__),
           'grid': {k: grid.meta[k] for k in ('start_utc', 'end_utc', 'step_minutes', 'rows', 'library_sha256', 'f64_sha256')},
           'inputs_sha256': {'stations.csv': sha256_file('stations.csv'), 'split_ida.tsv': sha256_file('split_ida.tsv')},
           'rules': {'sun_cut_deg': SUN_CUT, 'moon_cut_deg': MOON_CUT, 'clear_min_tamb_minus_tsky_C': CLEAR_DT,
                     'min_readings_per_night': MIN_READINGS, 'min_nights_per_station': MIN_NIGHTS, 'years': YEARS},
           'counts': dict(cnt), 'station_nights': len(rows), 'stations_with_nights': len(per_station),
           'stations_entering_F': sum(s[5] for s in per_station),
           'nights_by_year': dict(collections.Counter(r[5] for r in rows)),
           'nights_by_source': dict(collections.Counter(r[12] for r in rows)),
           'audit': {'files_opened': len(opened.paths), 'sealed_opened': [p for p in opened.paths if p.startswith('sealed')],
                     'ida_files_opened': len(ida_opened), 'ida_opened_not_F': sorted(set(p.removesuffix('.gz') for p in ida_opened) - f_paths),
                     'zenodo_files_opened': sum(p.startswith('tess_w' + os.sep) for p in opened.paths)},
           'files': file_log, 'parts': part_info if a.merge else None,
           'outputs_sha256': {out_nights: sha256_file(out_nights), out_st: sha256_file(out_st)},
           'environment': {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__},
           'seconds': round(time.time() - t0, 1)}
    json.dump(rep, open(os.path.join(a.out, 'F_report.json'), 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in ('station_nights', 'stations_with_nights', 'stations_entering_F', 'nights_by_year',
                                          'nights_by_source', 'counts', 'audit', 'seconds')}, indent=1))


if __name__ == '__main__':
    main()
