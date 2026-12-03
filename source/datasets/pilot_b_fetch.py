#!/usr/bin/env python3
"""Pilot B downloads that need an index first (decision D6, 3 Dec 2026; see science/pilot_B/PREREGISTRATION.md).

  python3 pilot_b_fetch.py tessw DATA_DIR              TESS-W monthly network files, STARS4ALL community on Zenodo (CC BY 4.0)
  python3 pilot_b_fetch.py viirs DATA_DIR [--monthly]  VIIRS Black Marble tiles holding a TESS-W station: yearly VNP46A4,
                                                       and with --monthly also VNP46A3; needs a NASA Earthdata download token
                                                       in $EARTHDATA_TOKEN or in the file ~/.earthdata_token

Safe to run again: files already complete (size and, where given, checksum) are skipped. Before downloading, the total
size is printed and compared with the free disk space. Python standard library only. The token is sent only to
ladsweb.modaps.eosdis.nasa.gov and is never written anywhere by this script."""
import csv, glob, gzip, hashlib, io, json, math, os, re, shutil, sys, time, urllib.error, urllib.parse, urllib.request, http.cookiejar

UA = 'CosmicWeb-pilotB/1.0 (research use; IISc Bangalore)'
# LAADS may answer a token request through a redirect that sets a session cookie (its own curl example uses -L -b),
# so all requests share one cookie jar
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
LAADS = 'https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200'
YEARS = range(2016, 2026)


def get(url, headers=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, **(headers or {})})
            with OPENER.open(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode('utf-8', 'ignore') if hasattr(e, 'read') else ''
            if e.code in (400, 401, 403, 404) or i == tries - 1:     # the request itself is wrong: retrying will not help
                raise IOError(f'HTTP {e.code} for {url[:120]}: {body}')
            print(f'  retry {i + 1} after HTTP {e.code}', flush=True); time.sleep(10 * (i + 1))
        except Exception as e:
            if i == tries - 1:
                raise
            print(f'  retry {i + 1} after: {e}', flush=True); time.sleep(10 * (i + 1))


def md5sum(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def download(url, dest, size=None, md5=None, headers=None):
    if os.path.exists(dest) and (size is None or os.path.getsize(dest) == size) and (md5 is None or md5sum(dest) == md5):
        return 'have'
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.part'
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, **(headers or {})})
            with OPENER.open(req, timeout=600) as r, open(tmp, 'wb') as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if size is not None and os.path.getsize(tmp) != size:
                raise IOError(f'size {os.path.getsize(tmp)} != {size}')
            if md5 is not None and md5sum(tmp) != md5:
                raise IOError('md5 mismatch')
            os.replace(tmp, dest)
            return 'new'
        except Exception as e:
            print(f'  retry {i + 1} for {os.path.basename(dest)}: {e}', flush=True); time.sleep(15 * (i + 1))
    raise IOError(f'could not download {url}')


def enough_space(where, need, reserve=8e9):
    free = shutil.disk_usage(where).free
    print(f'space needed: {need / 1e9:.1f} GB; free on disk: {free / 1e9:.1f} GB', flush=True)
    if free < need + reserve:
        print(f'not enough free space (keeping {reserve / 1e9:.0f} GB spare): stopping before any download'); return False
    return True


def gzip_in_place(path):
    """compress a downloaded CSV to path.gz (the TESS-W monthly files shrink several-fold) and remove the original"""
    with open(path, 'rb') as f, gzip.open(path + '.gz.part', 'wb', compresslevel=6) as g:
        shutil.copyfileobj(f, g, 1 << 20)
    os.replace(path + '.gz.part', path + '.gz'); os.remove(path)


# ---------------------------------------------------------------- TESS-W network files on Zenodo
def zenodo_hits(params):
    """all records of a Zenodo search. Since November 2025 Zenodo allows at most 25 results per page and 30 requests per
    minute without an account, so pages are 25 long and requests at least 2.5 s apart."""
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({**params, 'size': 25, 'page': page})
        d = json.loads(get('https://zenodo.org/api/records?' + q)); time.sleep(2.5)
        hits = d.get('hits', {}).get('hits', [])
        out += hits
        total = d.get('hits', {}).get('total', 0); total = total.get('value', 0) if isinstance(total, dict) else total
        if len(hits) < 25 or len(out) >= total:
            return out
        page += 1


def record_files(rec):
    files = rec.get('files')
    if not files:
        d = json.loads(get(f"https://zenodo.org/api/records/{rec['id']}/files")); time.sleep(2.5)
        files = d.get('entries', [])
    out = []
    for f in files:
        key = f.get('key') or f.get('filename')
        link = (f.get('links') or {}).get('content') or (f.get('links') or {}).get('self') or f"https://zenodo.org/records/{rec['id']}/files/{key}?download=1"
        ck = f.get('checksum') or ''
        out.append((key, int(f.get('size') or f.get('filesize') or 0), ck.split(':', 1)[1] if ck.startswith('md5:') else None, link))
    return out


def tessw(data):
    recs, how = [], ''
    for comm in ('stars4all', 'stars4all-project', 'stars4allproject'):
        try:
            recs = zenodo_hits({'communities': comm, 'sort': 'oldest'}); how = f'community "{comm}"'
        except Exception as e:
            print(f'  community "{comm}": {e}', flush=True); recs = []
        if recs:
            break
    if not recs:
        recs = zenodo_hits({'q': 'STARS4ALL AND (TESS OR photometer)', 'sort': 'oldest'}); how = 'search "STARS4ALL AND (TESS OR photometer)"'
    keep = []
    for r in recs:
        t = (r.get('metadata', {}).get('title') or r.get('title') or '')
        if not re.search(r'tess|photometer network|stars4all', t, re.I):
            continue
        for key, size, md5, link in record_files(r):
            if re.search(r'\.(csv|zip|gz|tar)$', key, re.I):
                keep.append((r['id'], t, key, size, md5, link))
    print(f'Zenodo, {how}: {len(recs)} records, {len(keep)} TESS-W files', flush=True)
    dest = os.path.join(data, 'tess_w'); os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, 'index.tsv'), 'w') as f:
        f.write('zenodo_id\ttitle\tfile\tbytes\tmd5\turl\n')
        for k in keep:
            f.write('\t'.join(map(str, k)) + '\n')
    def done(k):
        p = os.path.join(dest, f'{k[0]}_{k[2]}')
        return os.path.exists(p + '.gz') or (os.path.exists(p) and os.path.getsize(p) == k[3])
    todo = [k for k in keep if not done(k)]
    # CSV files are kept gzipped (md5 checked before compressing): the disk holds about a quarter of the raw size,
    # plus room for the largest file while it is being compressed
    raw = sum(k[3] for k in todo); est = 0.25 * raw + max([k[3] for k in todo] or [0])
    print(f'TESS-W: {len(todo)} of {len(keep)} files to fetch, {raw / 1e9:.1f} GB raw, kept gzipped', flush=True)
    if not enough_space(dest, est):
        return 1
    for i, (rid, t, key, size, md5, link) in enumerate(keep, 1):
        p = os.path.join(dest, f'{rid}_{key}')
        if os.path.exists(p + '.gz'):
            st = 'have'
        else:
            st = download(link, p, size or None, md5)
            if key.lower().endswith('.csv'):
                gzip_in_place(p)
        print(f'[{i}/{len(keep)}] {st:4s} {rid}_{key} ({size / 1e6:.0f} MB) {t}', flush=True)
    print('TESS-W (Zenodo, October 2016 to July 2020) done; file list in tess_w/index.tsv.\n'
          'The later TESS-W months (August 2020 onwards, including the test years 2022-2025) are not on Zenodo: STARS4ALL\n'
          'serves them as monthly IDA files from a NextCloud server at UCM whose address its team gives on request.')
    return 0


# ---------------------------------------------------------------- VIIRS Black Marble tiles holding a station
def token():
    t = os.environ.get('EARTHDATA_TOKEN', '').strip()
    p = os.path.expanduser('~/.earthdata_token')
    if not t and os.path.exists(p):
        t = open(p).read().strip().split()[0]
    return t


def stations(data):
    """station coordinates: data/pilot_B/stations.csv (name,lat,lon) if present, else any lat/lon columns in the TESS-W files"""
    p = os.path.join(data, 'stations.csv'); pts = {}
    if os.path.exists(p):
        for row in csv.DictReader(open(p)):
            pts[row['name']] = (float(row['lat']), float(row['lon']))
        return pts
    for f in sorted(glob.glob(os.path.join(data, 'tess_w', '*.csv'))):
        with open(f, newline='', errors='ignore') as fh:
            head = fh.readline(); sep = ';' if head.count(';') > head.count(',') else ','
            cols = [c.strip().lower() for c in head.split(sep)]
            ilat = next((i for i, c in enumerate(cols) if c in ('lat', 'latitude')), None)
            ilon = next((i for i, c in enumerate(cols) if c in ('lon', 'long', 'longitude')), None)
            inam = next((i for i, c in enumerate(cols) if c in ('name', 'tess', 'photometer', 'device', 'station')), None)
            if ilat is None or ilon is None:
                continue
            for n, line in enumerate(fh):
                v = line.split(sep)
                try:
                    pts[v[inam] if inam is not None else f'{float(v[ilat]):.3f},{float(v[ilon]):.3f}'] = (float(v[ilat]), float(v[ilon]))
                except (ValueError, IndexError):
                    pass
                if n > 2_000_000:
                    break
    return pts


def laads_list(path, tok):
    """file names and sizes in a LAADS archive directory (the archive serves a .csv listing of each directory)"""
    raw = get(f'{LAADS}/{path}.csv', {'Authorization': f'Bearer {tok}'}).decode('utf-8', 'ignore')
    if raw.lstrip().startswith('<'):
        raise IOError('LAADS answered with a web page: the Earthdata token is missing, expired or wrong')
    return [(r['name'], int(r.get('size') or 0)) for r in csv.DictReader(io.StringIO(raw))]


def viirs(data, monthly):
    tok = token()
    if not tok:
        print('VIIRS skipped: no NASA Earthdata token. Run scripts/get_pilot_b.sh, which asks for it once, or save the token\n'
              '(https://urs.earthdata.nasa.gov/profile, tab Generate Token) in a file called .earthdata_token in your home folder.')
        return 0
    pts = stations(data)
    if not pts:
        print('VIIRS skipped: no station coordinates yet (data/pilot_B/stations.csv is written in week 1 from the TESS-W files)')
        return 0
    if not os.path.exists(os.path.join(data, 'viirs_plan.json')):
        # 3 Dec 2026: the station list exists, but the model needs the tiles around each station too, and ten years of
        # whole tiles may not fit on the disk; the download waits for a plan that lists the tiles, layers and areas to keep
        print(f'VIIRS not yet: {len(pts)} stations are placed, and the download is being trimmed to fit the disk '
              '(it waits for data/pilot_B/viirs_plan.json); nothing was downloaded')
        return 0
    tiles = sorted({f'h{int(math.floor((lon + 180) / 10)):02d}v{int(math.floor((90 - lat) / 10)):02d}' for lat, lon in pts.values()})
    print(f'{len(pts)} stations in {len(tiles)} Black Marble tiles: {" ".join(tiles)}', flush=True)
    todo = []
    for prod in (['VNP46A4', 'VNP46A3'] if monthly else ['VNP46A4']):
        for y in YEARS:
            try:
                days = [n for n, _ in laads_list(f'{prod}/{y}', tok)]
            except Exception as e:
                print(f'  {prod} {y}: no listing ({e})'); continue
            for d in days:
                for name, size in laads_list(f'{prod}/{y}/{d}', tok):
                    if any(f'.{t}.' in name for t in tiles):
                        todo.append((f'{LAADS}/{prod}/{y}/{d}/{name}', os.path.join(data, 'viirs', prod, str(y), name), size))
    need = sum(s for u, p, s in todo if not (os.path.exists(p) and os.path.getsize(p) == s))
    if not enough_space(data, need):
        return 1
    for i, (u, p, s) in enumerate(todo, 1):
        st = download(u, p, s or None, None, {'Authorization': f'Bearer {tok}'})
        print(f'[{i}/{len(todo)}] {st:4s} {os.path.relpath(p, data)}', flush=True)
    print('VIIRS done')
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('tessw', 'viirs'):
        print(__doc__); sys.exit(2)
    data = os.path.abspath(sys.argv[2]); os.makedirs(data, exist_ok=True)
    sys.exit(tessw(data) if sys.argv[1] == 'tessw' else viirs(data, '--monthly' in sys.argv[3:]))
