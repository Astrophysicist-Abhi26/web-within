"""Pilot B, procedure step 2 (science/pilot_B/PREREGISTRATION.md, sections 4 and 7): split the TESS-W stations and seal
the primary test set T1 before any brightness value is read.

Rules, as pre-registered (section 4): a station's name is its archive name, or the archive name + the date it moved by
more than 1 km; SHA-256 of the name, read as an integer, modulo 3: 0 = held-out, 1 or 2 = fitting. Years 2016-2021 fit,
2022-2025 test. F = fitting stations x fitting years; T1 = held-out x test years (sealed); T2 = held-out x fitting years;
T3 = fitting x test years. The test years exist only in the GUAIX IDA files (one file per photometer and month), so T1 is
a set of whole IDA files, moved to pilot_B/sealed/tess_ida/ with their SHA-256 recorded.

Positions: stations.csv holds the names and positions found in Zenodo's files (to July 2020). For the IDA months the
position is the one in each file's header ("# Position: lat, lon, height"); a month whose header position lies more than
1 km from the station's current position starts a new name, dated the first day of that month (a header gives one
position per file, so a move inside a month is dated to the month's start). Only headers are read: the script stops at
"# END OF HEADER" and never reads a measurement.

Usage, on the Mac, from Cosmic_Web/data/pilot_B:  python3 <repo>/source/datasets/pilot_b_seal.py [--move]
Without --move it writes split_ida.tsv and prints the counts; with --move it also moves the T1 files and writes
sealed/SEALED.tsv and sealed/seal_report.json. Standard library only."""
import csv, gzip, hashlib, json, math, os, re, sys, time

R_KM = 6371.0088                                            # mean Earth radius (IUGG); 1 km threshold, as pre-registered


def km(a, b):
    p1, l1, p2, l2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * R_KM * math.asin(min(1.0, math.sqrt(h)))


def group(name):
    return int(hashlib.sha256(name.encode('utf-8')).hexdigest(), 16) % 3        # 0 held-out, 1 or 2 fitting


def header(path):
    """the header's fields as a dict; reads lines only up to '# END OF HEADER'"""
    out = {}
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8', errors='replace') as f:
        for i, line in enumerate(f):
            if line.startswith('# END OF HEADER') or not line.startswith('#') or i > 80:
                break
            m = re.match(r'#\s*([^:]+):\s*(.*)$', line.rstrip('\n'))
            if m: out.setdefault(m.group(1).strip(), m.group(2).strip())
    return out


def position(h):
    try:
        lat, lon = [float(x) for x in h.get('Position', '').split(',')[:2]]
    except ValueError:
        return None
    if abs(lat) < 1e-9 and abs(lon) < 1e-9 or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main():
    move = '--move' in sys.argv[1:]
    t0 = time.time()
    stations = list(csv.DictReader(open('stations.csv')))
    last = {}                                                # archive name -> (name, (lat, lon)) at its latest Zenodo position
    for s in sorted(stations, key=lambda s: s['last_seen']):
        last[s['archive_name']] = (s['name'], (float(s['lat']), float(s['lon'])))
    index = [r for r in csv.DictReader(open('tess_ida/index.tsv'), delimiter='\t') if r['path'].endswith(('.dat', '.dat.gz'))]
    rows = []
    for r in index:
        m = re.match(r'([^/]+)/([^/]+)_(\d{4})-(\d{2})\.dat$', r['path'])
        if not m: raise SystemExit(f'unexpected IDA path {r["path"]}')
        stored = 'tess_ida/' + r['path'] + ('.gz' if os.path.exists('tess_ida/' + r['path'] + '.gz') else '')
        h = header(stored)
        rows.append({'path': r['path'], 'stored': stored, 'archive_name': m.group(1), 'instrument': h.get('Instrument ID', ''),
                     'year': int(m.group(3)), 'month': int(m.group(4)), 'pos': position(h), 'raw_sha256': r['sha256'], 'raw_bytes': r['bytes']})
    # names through time, per photometer
    out = []; moves = []; no_pos = 0
    for a in sorted({r['archive_name'] for r in rows}):
        cur_name, cur_pos = last.get(a, (a, None))
        for r in sorted((r for r in rows if r['archive_name'] == a), key=lambda r: (r['year'], r['month'])):
            if r['pos'] is None:
                no_pos += 1
            elif cur_pos is None:
                cur_pos = r['pos']
            elif km(cur_pos, r['pos']) > 1.0:
                new = f"{a}@{r['year']:04d}-{r['month']:02d}-01"
                moves.append({'archive_name': a, 'from': cur_name, 'to': new, 'km': round(km(cur_pos, r['pos']), 2)})
                cur_name, cur_pos = new, r['pos']
            g = group(cur_name); test = r['year'] >= 2022
            r.update(name=cur_name, group=g, set={(0, True): 'T1', (0, False): 'T2'}.get((g, test), 'T3' if test else 'F'))
            out.append(r)
    with open('split_ida.tsv', 'w', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['path', 'archive_name', 'name', 'year', 'month', 'lat', 'lon', 'group', 'set'])
        for r in out:
            w.writerow([r['path'], r['archive_name'], r['name'], r['year'], r['month'],
                        *(r['pos'] if r['pos'] else ('', '')), r['group'], r['set']])
    counts = {s: sum(r['set'] == s for r in out) for s in ('F', 'T1', 'T2', 'T3')}
    names = {s: len({r['name'] for r in out if r['set'] == s}) for s in ('F', 'T1', 'T2', 'T3')}
    rep = {'ida_files': len(out), 'files_per_set': counts, 'names_per_set': names, 'moves_in_ida_years': moves,
           'months_without_header_position': no_pos, 'archive_names': len({r['archive_name'] for r in out}),
           'zenodo_names_by_group': {g: sum(group(s['name']) == g for s in stations) for g in (0, 1, 2)},
           'split_ida_tsv_sha256': sha256_file('split_ida.tsv')}
    if move:
        os.makedirs('sealed', exist_ok=True)
        sealed = []
        for r in out:
            if r['set'] != 'T1': continue
            src = r['stored']; dst = os.path.join('sealed', src)
            if os.path.exists(dst): raise SystemExit(f'{dst} exists already: stop, nothing overwritten')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            size = os.path.getsize(src); os.rename(src, dst)             # a rename inside one folder: nothing is copied or deleted
            if os.path.exists(src) or os.path.getsize(dst) != size: raise SystemExit(f'move of {src} not clean')
            sealed.append([r['path'], dst, size, sha256_file(dst), r['raw_bytes'], r['raw_sha256'], r['name']])
        with open('sealed/SEALED.tsv', 'w', newline='') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(['path', 'stored_as', 'stored_bytes', 'stored_sha256', 'raw_bytes', 'raw_sha256', 'name'])
            w.writerows(sealed)
        open('sealed/README.txt', 'w').write('Pilot B primary test set T1 (held-out stations, 2022-2025), sealed on '
                                              + time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
                                              + ' by source/datasets/pilot_b_seal.py. Do not open, list into code or summarise beyond counts '
                                              'until the primary test (science/pilot_B/PREREGISTRATION.md, section 7, step 5).\n')
        left = [r['stored'] for r in out if r['set'] == 'T1' and os.path.exists(r['stored'])]
        rep.update(sealed_files=len(sealed), sealed_bytes=sum(s[2] for s in sealed), t1_left_outside=left,
                   sealed_tsv_sha256=sha256_file('sealed/SEALED.tsv'), sealed_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    rep['seconds'] = round(time.time() - t0, 1)
    json.dump(rep, open('sealed/seal_report.json' if move else 'split_report.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
