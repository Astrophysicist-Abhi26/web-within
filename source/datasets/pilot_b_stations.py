"""Pilot B, week 1: the station list and the checksum files, from what pilot_b_manifest.sh gathered.

    python3 pilot_b_stations.py DATA_DIR WORK_DIR      (DATA_DIR = Cosmic_Web/data/pilot_B; called by pilot_b_manifest.sh)

Rules (pre-registration, section 4): a photometer's archive name is its identity; a move of more than 1 km starts a new
station, named name@first-date-at-the-new-place. Coordinates that are not numbers, are (0, 0) or are out of range are
skipped and counted. Nothing here reads a brightness value."""
import collections
import csv
import json
import math
import sys


def km(a, b):
    """great-circle distance in km between two (lat, lon) points in degrees"""
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(h)))


def main(P, W):
    # 1. md5 of each decompressed TESS-W file against the md5 Zenodo publishes (index.tsv, written by the downloader)
    zen = {r['file']: r['md5'] for r in csv.DictReader(open(f'{P}/tess_w/index.tsv'), delimiter='\t')}
    md5 = dict(l.rstrip('\n').split('\t') for l in open(f'{W}/md5.tsv') if l.strip())
    local = {k.split('_', 1)[1]: k for k in md5}              # 321291_tess-october-2016.csv -> tess-october-2016.csv
    rows = []
    for f, m in sorted(zen.items()):
        k = local.get(f)
        rows.append((f, m, md5.get(k, ''), 'match' if k and md5[k] == m else ('not a CSV here' if not k else 'MISMATCH')))
    with open(f'{P}/tess_w/md5_uncompressed.tsv', 'w') as fh:
        fh.write('file\tzenodo_md5\tlocal_md5_of_decompressed\tresult\n')
        for r in rows: fh.write('\t'.join(r) + '\n')
    # 2. stations
    pos = collections.defaultdict(dict); bad = collections.Counter()
    for name, lat, lon, day, f, nf in csv.reader(open(f'{W}/coords.tsv'), delimiter='\t'):
        try: la, lo = float(lat), float(lon)
        except ValueError: bad[name] += 1; continue
        if (la == 0 and lo == 0) or abs(la) > 90 or abs(lo) > 180: bad[name] += 1; continue
        key = (round(la, 6), round(lo, 6)); d = pos[name].get(key)
        pos[name][key] = (min(d[0], day), max(d[1], day)) if d else (day, day)
    counts = collections.Counter(); months = collections.defaultdict(set)
    for name, c, f in csv.reader(open(f'{W}/names.tsv'), delimiter='\t'):
        counts[name] += int(c); months[name].add(f.split('_', 1)[1].replace('.csv.gz', ''))
    out, moved = [], []
    for name in sorted(pos):
        clusters = []
        for (la, lo), (d0, d1) in sorted(pos[name].items(), key=lambda kv: kv[1][0]):
            for c in clusters:
                if km(c['ref'], (la, lo)) <= 1.0:
                    c['first'] = min(c['first'], d0); c['last'] = max(c['last'], d1); c['n'] += 1; break
            else:
                clusters.append({'ref': (la, lo), 'first': d0, 'last': d1, 'n': 1})
        for i, c in enumerate(clusters):
            out.append({'name': name if i == 0 else f"{name}@{c['first']}", 'lat': c['ref'][0], 'lon': c['ref'][1],
                        'first_seen': c['first'], 'last_seen': c['last'], 'archive_name': name, 'positions_within_1km': c['n']})
        if len(clusters) > 1: moved.append(name)
    with open(f'{P}/stations.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    nocoord = sorted(n for n in counts if n not in pos)
    with open(f'{P}/stations_without_coordinates.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['name', 'readings', 'months'])
        for n in nocoord: w.writerow([n, counts[n], ' '.join(sorted(months[n]))])
    # 3. SHA-256 of every pilot B file as stored
    with open(f'{P}/SHA256SUMS.txt', 'w') as fh:
        for l in sorted(open(f'{W}/sha256.txt')): fh.write(l)
    tiles = sorted({f"h{int(math.floor((r['lon'] + 180) / 10)):02d}v{int(math.floor((90 - r['lat']) / 10)):02d}" for r in out})
    print(json.dumps({'tess_w_files_listed_on_zenodo': len(zen), 'md5': dict(collections.Counter(r[3] for r in rows)),
                      'photometer_names_with_coordinates': len(pos), 'stations': len(out), 'moved_more_than_1km': moved,
                      'names_without_coordinates': len(nocoord), 'readings_without_coordinates': sum(counts[n] for n in nocoord),
                      'readings_total': sum(counts.values()), 'names_with_skipped_coordinate_rows': len(bad),
                      'black_marble_tiles_holding_a_station': len(tiles)}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
