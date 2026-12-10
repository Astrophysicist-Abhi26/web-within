#!/usr/bin/env python3
"""Pilot B downloads that need an index first (decision D6, 3 Dec 2026; see science/pilot_B/PREREGISTRATION.md).

  python3 pilot_b_fetch.py tessw DATA_DIR   TESS-W monthly network files, STARS4ALL community on Zenodo (CC BY 4.0)
  python3 pilot_b_fetch.py ida DATA_DIR     list the UCM NextCloud share of TESS-W monthly IDA files (address in ~/.ida_url, private)
  python3 pilot_b_fetch.py ida-get DATA_DIR download the IDA files of the pre-registered stations, Aug 2020 to Dec 2025, gzipped
  python3 pilot_b_fetch.py viirs DATA_DIR   VIIRS Black Marble yearly tiles (VNP46A4, 2016-2025) within 300 km of a
                                            station, trimmed as science/pilot_B/VIIRS_PLAN.md says: each tile is
                                            downloaded, trimmed, read back and compared, then the full tile is deleted.
                                            Needs numpy and h5py, and a NASA Earthdata download token in
                                            $EARTHDATA_TOKEN or in the file ~/.earthdata_token

Safe to run again: finished files are skipped (TESS-W by size and checksum, VIIRS by data/pilot_B/viirs/index.csv).
Before downloading, the space needed is printed and compared with the free disk space. The TESS-W part needs only the
Python standard library. The token is sent only to LAADS and other nasa.gov hosts (on a redirect anywhere else it is
dropped) and is never written anywhere by this script.

Settings, for tests or a slow disk: PILOTB_WORKERS (parallel tiles, default 3), PILOTB_RESERVE_GB (free space kept,
default 8), PILOTB_YEARS (e.g. 2016-2025), PILOTB_LAADS (archive address)."""
import concurrent.futures, csv, glob, gzip, hashlib, io, json, math, os, re, shutil, ssl, sys, threading, time, traceback
import urllib.error, urllib.parse, urllib.request, http.cookiejar

UA = 'CosmicWeb-pilotB/1.0 (research use; IISc Bangalore)'


class AuthError(IOError):
    pass


class SameHostAuth(urllib.request.HTTPRedirectHandler):
    """follow redirects, but keep the Authorization header only for the same host or another NASA host (LAADS may hand
    downloads to its Earthdata Cloud server); any other host, such as a signed cloud-storage address, gets no token"""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urllib.parse.urlsplit(newurl).hostname or ''
        if host == 'urs.earthdata.nasa.gov' and '/oauth/' in newurl:
            # LAADS sends a request to the Earthdata login page when it does not accept the token
            raise AuthError('LAADS did not accept the Earthdata token and sent the request to the login page. Open '
                            'https://ladsweb.modaps.eosdis.nasa.gov in a browser, press Login, sign in with Earthdata and '
                            'approve LAADS once (or approve "LAADS DAAC" under Applications > Authorized Apps at '
                            'https://urs.earthdata.nasa.gov/profile); if that does not help, make a new token')
        new = urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)
        if new is not None and host != urllib.parse.urlsplit(req.full_url).hostname and not host.endswith('.nasa.gov'):
            for k in [k for k in new.headers if k.lower() == 'authorization']:
                del new.headers[k]
        return new


def _https():
    """certificates from certifi when it is installed (conda Pythons sometimes lack system ones), else the default"""
    try:
        import certifi
        return urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))
    except Exception:
        return urllib.request.HTTPSHandler()


# LAADS may answer a token request through a redirect that sets a session cookie (its own curl example uses -L -b),
# so all requests share one cookie jar
OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), SameHostAuth(), _https())
LAADS = os.environ.get('PILOTB_LAADS', 'https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200').rstrip('/')
PRODUCT = 'VNP46A4'
_y = re.match(r'^(\d{4})-(\d{4})$', os.environ.get('PILOTB_YEARS', '2016-2025'))
YEARS = range(int(_y.group(1)), int(_y.group(2)) + 1) if _y else range(2016, 2026)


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



# ---------------------------------------------------------------- VIIRS Black Marble, trimmed (science/pilot_B/VIIRS_PLAN.md)
def token():
    t = os.environ.get('EARTHDATA_TOKEN', '').strip()
    p = os.path.expanduser('~/.earthdata_token')
    if not t and os.path.exists(p):
        t = (open(p).read().strip().split() or [''])[0]
    return t


def laads_list(path, tok):
    """file names and sizes in a LAADS archive directory (the archive serves a .csv listing of each directory)"""
    raw = get(f'{LAADS}/{path}.csv', {'Authorization': f'Bearer {tok}'}).decode('utf-8', 'ignore')
    if raw.lstrip().startswith('<'):
        raise IOError('LAADS answered with a web page, not a listing')
    return [(r['name'], int(r.get('size') or 0)) for r in csv.DictReader(io.StringIO(raw))]


def fetch(url, dest, size, headers, tries=4):
    """download url to dest through dest + '.part', checking the size against the listing; returns the file's SHA-256"""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.part'
    try:
        for i in range(tries):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': UA, **headers})
                h = hashlib.sha256()
                with OPENER.open(req, timeout=600) as r, open(tmp, 'wb') as f:
                    if 'text/html' in (r.headers.get('Content-Type') or '').lower():
                        raise AuthError('LAADS sent a web page instead of the file: the Earthdata token is missing, expired or wrong')
                    for b in iter(lambda: r.read(1 << 20), b''):
                        h.update(b); f.write(b)
                if size and os.path.getsize(tmp) != size:
                    raise IOError(f'{os.path.getsize(tmp)} bytes, the listing says {size}')
                os.replace(tmp, dest)
                return h.hexdigest()
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    raise AuthError(f'HTTP {e.code}: the Earthdata token is missing, expired or wrong')
                if e.code == 404 or i == tries - 1:
                    try:
                        body = e.read(300).decode('utf-8', 'replace').replace('\n', ' ').strip()
                    except Exception:
                        body = ''
                    raise IOError(f'HTTP {e.code} from {e.geturl() or url}' + (f': {body}' if body else ''))
                wait = int(e.headers.get('Retry-After') or 0) if e.headers else 0
                print(f'  retry {i + 1} for {os.path.basename(dest)} after HTTP {e.code}', flush=True)
                time.sleep(max(wait, 15 * (i + 1)))
            except AuthError:
                raise
            except Exception as e:
                if i == tries - 1:
                    raise
                print(f'  retry {i + 1} for {os.path.basename(dest)}: {e}', flush=True); time.sleep(15 * (i + 1))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


INDEX_COLS = ['product', 'year', 'tile', 'source_file', 'source_bytes', 'source_sha256', 'trim_file', 'trim_bytes',
              'trim_sha256', 'zone1_pixels', 'zone2_blocks', 'masks_sha256', 'done_utc']


def read_index(work):
    p = os.path.join(work, 'index.csv'); out = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p)):
            out[(r['product'], int(r['year']), r['tile'])] = r          # a later row for the same tile-year wins
    return out


def viirs(data, monthly=False):
    if monthly:
        print('Monthly composites (VNP46A3) are not downloaded: as whole tiles they would be roughly half a terabyte for the\n'
              'stations\' tiles over ten years. Only the yearly composites are fetched (science/pilot_B/VIIRS_PLAN.md).')
    import fcntl                                                     # one run at a time, as for the IDA files (10 Dec)
    os.makedirs(os.path.join(data, 'viirs'), exist_ok=True)
    lock = open(os.path.join(data, 'viirs', '.viirs.lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print('another VIIRS download is already running; let it finish (or stop it) before starting a second one'); return 1
    tok = token()
    if not tok:
        print('VIIRS skipped: no NASA Earthdata token. Run scripts/get_pilot_b.sh, which asks for it once, or save the token\n'
              '(https://urs.earthdata.nasa.gov/profile, tab Generate Token) in a file called .earthdata_token in your home folder.')
        return 0
    try:
        import numpy as np
        import h5py
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import viirs_trim as vt
    except ImportError as e:
        print(f'VIIRS needs numpy and h5py, which this Python ({sys.executable}) lacks ({e}). get_pilot_b.sh looks for a\n'
              'Python that has both; set PILOTB_PYTHON to one if it finds none.')
        return 1
    stp = os.path.join(data, 'stations.csv')
    if not os.path.exists(stp):
        print('VIIRS skipped: no station coordinates yet (data/pilot_B/stations.csv is written by scripts/pilot_b_manifest.sh)')
        return 0
    rows = list(csv.DictReader(open(stp)))
    pts = [(float(r['lat']), float(r['lon'])) for r in rows]
    work = os.path.join(data, 'viirs'); incoming = os.path.join(work, '_incoming')
    os.makedirs(incoming, exist_ok=True)
    for p in glob.glob(os.path.join(incoming, '*')):                      # leftovers of an interrupted run
        os.remove(p)
    workers = max(1, int(os.environ.get('PILOTB_WORKERS', '3')))
    reserve = float(os.environ.get('PILOTB_RESERVE_GB', '8')) * 1e9

    print(f'VIIRS: checking the trim on a synthetic tile with this Python ({sys.executable}; numpy {np.__version__}, '
          f'h5py {h5py.__version__}) ...', flush=True)
    try:
        st = vt.self_test(os.path.join(work, '_selftest'))
    except Exception:
        print('the self-test failed, so nothing was downloaded. Please send this log to Claude:'); traceback.print_exc()
        return 1
    print(f"  passed in {st['seconds']} s: zone 1 and 2 read back bit for bit; the masks hold every pixel within range", flush=True)

    masks = vt.zone_masks(pts)
    me = {'fetch': sha256_file(os.path.abspath(__file__)), 'trim': sha256_file(vt.__file__)}
    plan = {'created_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'product': PRODUCT, 'collection': LAADS.rsplit('/', 1)[-1],
            'years': [YEARS[0], YEARS[-1]], 'stations_csv_sha256': sha256_file(stp), 'stations': len(pts),
            'r1_km': vt.R1_KM, 'r2_km': vt.R2_KM, 'block_px': vt.BLOCK, 'zone1_layers': vt.ZONE1_LAYERS,
            'zone2_layers': [a for a, b in vt.ZONE2_LAYERS], 'scripts_sha256': me,
            'tiles': {t: {'zone1_blocks': int(m1.sum()), 'zone2_blocks': int(m2.sum()), 'masks_sha256': vt.masks_sha256(m1, m2)}
                      for t, (m1, m2) in masks.items()}}
    with open(os.path.join(data, 'viirs_plan.json'), 'w') as f:
        json.dump(plan, f, indent=1)
    z1 = sum(int(m1.sum()) for m1, m2 in masks.values()) * vt.BLOCK ** 2
    z2 = sum(int(m2.sum()) for m1, m2 in masks.values())
    print(f'{len(pts)} stations: {len(masks)} tiles within {vt.R2_KM:.0f} km ({sum(1 for m1, m2 in masks.values() if m1.any())} within '
          f'{vt.R1_KM:.0f} km); kept per year: {z1 / 1e6:.1f} million full-resolution pixels and {z2 / 1e6:.2f} million blocks', flush=True)

    # NASA's archive sometimes answers 404 or 500 for a listing it served minutes before: retry, then fall back on the
    # listing saved by an earlier run (viirs/archive_listing.json), so one flaky answer cannot stop the run
    prev = {}
    lp = os.path.join(work, 'archive_listing.json')
    if os.path.exists(lp):
        try:
            for x in json.load(open(lp)).get('in_archive', []):
                y_, t_, n_ = x.split()[:3]
                sz = int(x.split()[3]) if len(x.split()) > 3 else 0
                prev.setdefault(int(y_), []).append((n_, sz))
        except Exception:
            prev = {}

    def listing(path):
        for i in range(4):
            try:
                return laads_list(path, tok)
            except Exception as e:
                last = e
                time.sleep(10 * (i + 1))
        raise last

    want = {}
    for y in YEARS:
        rows = []
        try:
            for d in [n for n, _ in listing(f'{PRODUCT}/{y}')]:
                rows += [(n, s_, d) for n, s_ in listing(f'{PRODUCT}/{y}/{d}')]
        except Exception as e:
            if y in prev:
                print(f'  {PRODUCT} {y}: the archive did not list it now ({str(e)[:80]}); using the listing of an earlier run', flush=True)
                rows = [(n, s_, '001') for n, s_ in prev[y]]
            else:
                print(f'  {PRODUCT} {y}: no listing now ({str(e)[:80]}); it will be tried on the next run', flush=True)
                continue
        for name, size, d in rows:
            m = re.match(r'^%s\.A(\d{4})\d{3}\.(h\d\dv\d\d)\.\d{3}\.(\d{13})\.h5$' % PRODUCT, name)
            if m and m.group(2) in masks:
                k = (int(m.group(1)), m.group(2))
                if k not in want or m.group(3) > want[k][3]:             # the latest production of a tile-year
                    want[k] = (name, size, f'{LAADS}/{PRODUCT}/{y}/{d}/{name}', m.group(3))
    absent = [f'{y} {t}' for y in YEARS for t in masks if (y, t) not in want]
    index = read_index(work)
    todo, kept = [], 0
    # year by year, so the first files come from many different tiles (one bad tile cannot stop the run)
    for (y, t), (name, size, url, _) in sorted(want.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        m1, m2 = masks[t]
        r = index.get((PRODUCT, y, t))
        dst = os.path.join(work, PRODUCT, str(y), name[:-3] + '.trim.h5')
        if r and r['source_file'] == name and os.path.exists(dst) and os.path.getsize(dst) == int(r['trim_bytes']):
            if r['masks_sha256'] == vt.masks_sha256(m1, m2):
                kept += 1; continue
            with h5py.File(dst, 'r') as f:                                   # stations added since: redo if the zone grew
                o1, o2 = f['mask/zone1'][()].astype(bool), f['mask/zone2'][()].astype(bool)
            if not ((m1.astype(bool) & ~o1).any() or (m2.astype(bool) & ~o2).any()):
                kept += 1; continue
        todo.append((y, t, name, size, url, dst))
    # bytes kept per tile-year, uncompressed (an upper bound): 27 bytes per zone-1 pixel (5 float32, 1 uint16, 5 uint8 layers),
    # the 300 x 300 block statistics and masks; the real size is measured after 5 and 20 tiles
    est = lambda t: int(masks[t][0].sum()) * vt.BLOCK ** 2 * 27 + vt.NB * vt.NB * (4 * 6 + 2)
    need = sum(est(t) for y, t, *_ in todo)
    print(f'{len(want)} tile-years in the archive ({len(absent)} absent, mostly open ocean); {kept} already trimmed; '
          f'{len(todo)} to fetch: {sum(s for y, t, n, s, u, d in todo) / 1e9:.1f} GB to transfer, at most {need / 1e9:.1f} GB kept', flush=True)
    with open(os.path.join(work, 'archive_listing.json'), 'w') as f:      # for the data check: what the archive holds
        json.dump({'listed_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'years': [YEARS[0], YEARS[-1]],
                   'in_archive': sorted(f'{y} {t} {v[0]} {v[1]}' for (y, t), v in want.items()), 'absent': absent}, f, indent=1)
    if not todo:
        print('VIIRS done'); return 0
    if not enough_space(work, need + workers * max(s for y, t, n, s, u, d in todo), reserve):
        return 1

    lock, stop = threading.Lock(), threading.Event()
    ip = os.path.join(work, 'index.csv')
    if not os.path.exists(ip):
        with open(ip, 'w', newline='') as f:
            csv.writer(f).writerow(INDEX_COLS)
    stats = {'done': 0, 'failed': 0, 'in_a_row': 0, 'got': 0, 'kept': 0, 'est': 0, 't0': time.time()}

    def one(item):
        y, t, name, size, url, dst = item
        if stop.is_set():
            return
        with lock:                                   # the next full tile must fit beside the reserve
            if shutil.disk_usage(work).free < reserve + workers * size:
                if not stop.is_set():
                    print('stopping: the free disk space fell to the reserve; finished tiles are kept', flush=True)
                stop.set(); return
        src = os.path.join(incoming, name)
        try:
            sha = fetch(url, src, size, {'Authorization': f'Bearer {tok}'})
            m1, m2 = masks[t]
            prov = vt.trim_file(src, dst, t, m1, m2, {
                'product': PRODUCT, 'year': y, 'source_file': name, 'source_url': url, 'source_bytes': size, 'source_sha256': sha,
                'downloaded_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'stations_csv_sha256': plan['stations_csv_sha256'],
                'scripts_sha256': me})
            os.remove(src)
            row = [PRODUCT, y, t, name, size, sha, os.path.relpath(dst, work), os.path.getsize(dst), sha256_file(dst),
                   prov['zone1_pixels'], prov['zone2_blocks'], prov['masks_sha256'], time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())]
            with lock:
                with open(ip, 'a', newline='') as f:
                    csv.writer(f).writerow(row)
                stats['done'] += 1; stats['in_a_row'] = 0; stats['got'] += size; stats['kept'] += row[7]; stats['est'] += est(t)
                rate = stats['got'] / max(time.time() - stats['t0'], 1)
                rest = sum(it[3] for it in todo) - stats['got']
                print(f"[{stats['done']}/{len(todo)}] {y} {t}: {size / 1e6:.0f} MB -> {row[7] / 1e6:.1f} MB kept "
                      f"({prov['zone1_pixels'] / 1e6:.2f} M pixels, {prov['zone2_blocks']} blocks); {stats['got'] / 1e9:.1f} GB fetched at "
                      f"{rate / 1e6:.1f} MB/s, about {rest / max(rate, 1) / 3600:.1f} h left", flush=True)
                if stats['done'] in (5, 20) and stats['est']:         # check the size estimate against what is written
                    proj = (need - stats['est']) * stats['kept'] / stats['est']
                    if shutil.disk_usage(work).free - workers * size < proj + reserve:
                        print(f'stopping: at the measured size the rest would need {proj / 1e9:.1f} GB plus the reserve', flush=True)
                        stop.set()
        except AuthError as e:
            if not stop.is_set():
                print(f'stopping: {e}. Then run the same command again: finished tiles are kept.', flush=True)
            stop.set()
        except vt.TrimError as e:
            bad = os.path.join(work, '_failed'); os.makedirs(bad, exist_ok=True)
            if os.path.exists(src):
                os.replace(src, os.path.join(bad, name))
            print(f'stopping: {y} {t} did not trim as expected ({e}); the source file is kept in viirs/_failed. '
                  'Please send this log to Claude.', flush=True)
            stop.set()
        except Exception as e:
            if os.path.exists(src):
                os.remove(src)
            with lock:
                stats['failed'] += 1; stats['in_a_row'] += 1
                print(f'  {y} {t} failed ({e}); it will be tried again on the next run', flush=True)
                if stats['in_a_row'] >= 12:
                    print('stopping: twelve tiles failed in a row; please send this log to Claude', flush=True); stop.set()

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, todo))
    shutil.rmtree(incoming, ignore_errors=True)
    print(f"VIIRS: {stats['done']} tile-years trimmed now, {kept} before, {stats['failed']} failed; "
          f"{stats['got'] / 1e9:.1f} GB fetched, {stats['kept'] / 1e9:.2f} GB kept; index in viirs/index.csv")
    if stats['done'] + kept < len(want):
        print('Not finished: run the same command again to continue.')
        return 1
    print('VIIRS done')
    return 0


# ---------------------------------------------------------------- TESS-W monthly IDA files, UCM NextCloud (NOV-03)
def ida_url(data):
    """the share address (IDA_URL) is private (its owner does not publish it, to avoid saturation attacks): it is read from
    $IDA_URL, ~/.ida_url or <Cosmic_Web>/.private/ida_url, is never printed in full and never written to data files"""
    u = os.environ.get('IDA_URL', '').strip()
    for f in (os.path.expanduser('~/.ida_url'), os.path.join(os.path.dirname(os.path.abspath(data.rstrip('/'))), '.private', 'ida_url'),
              os.path.join(data, '..', '..', '.private', 'ida_url')):
        if not u and os.path.exists(f):
            u = open(f).read().strip()
    if not u:
        raise SystemExit('IDA_URL not found: put the address from the UCM email in ~/.ida_url (or set $IDA_URL)')
    return u if u.endswith('/') else u + '/'


def propfind(url, tries=4):
    """one WebDAV directory listing (Depth 1): [(name, is_dir, size, modified)]; the first entry (the folder itself) is dropped"""
    import xml.etree.ElementTree as ET
    ns = {'d': 'DAV:'}
    last = None
    for i in range(tries):
        try:
            rq = urllib.request.Request(url, method='PROPFIND', headers={'Depth': '1', 'User-Agent': UA})
            with OPENER.open(rq, timeout=120) as r:
                root = ET.fromstring(r.read())
            out = []
            for resp in root.findall('d:response', ns):
                href = urllib.parse.unquote(resp.findtext('d:href', '', ns))
                isdir = resp.find('.//d:resourcetype/d:collection', ns) is not None
                size = resp.findtext('.//d:getcontentlength', '0', ns)
                mod = resp.findtext('.//d:getlastmodified', '', ns)
                out.append((href.rstrip('/').split('/')[-1], isdir, int(size or 0), mod, href))
            return out[1:]
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (401, 403, 404):
                break
        except Exception as e:
            last = e
        time.sleep(3 * (i + 1))
    raise IOError(f'listing failed: {last}')


def ida(data, fetch_files=False):
    """list the share (folders and file names only), save the listing to ida/listing.tsv, summarise its layout"""
    base = ida_url(data)
    dest = os.path.join(data, 'tess_ida'); os.makedirs(dest, exist_ok=True)
    rows, stack = [], [('', base)]
    while stack:
        rel, url = stack.pop()
        for name, isdir, size, mod, href in propfind(url):
            r = (rel + '/' + name).lstrip('/')
            if isdir:
                stack.append((r, url + urllib.parse.quote(name) + '/'))
            else:
                rows.append((r, size, mod))
        if len(rows) % 500 < 5:
            print(f'  listed {len(rows)} files so far', flush=True)
    rows.sort()
    with open(os.path.join(dest, 'listing.tsv'), 'w') as f:
        f.write('path\tbytes\tmodified\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    tot = sum(r[1] for r in rows)
    print(f'IDA share: {len(rows)} files, {tot / 1e9:.2f} GB; listing saved in tess_ida/listing.tsv')
    for r in rows[:12]:
        print('  ', r[0], r[1])
    if rows:
        print('  ...'); [print('  ', r[0], r[1]) for r in rows[-3:]]
    return 0



def ida_get(data):
    """download the IDA monthly files that pilot B needs: the pre-registered stations (data/pilot_B/stations.csv), August
    2020 to December 2025 (earlier months are on Zenodo), plus geolist.csv. One file at a time (the share is the UCM team's
    own server), each checked against the listed size, its SHA-256 taken, then gzipped; tess_ida/index.tsv records them.
    Safe to run again: files already in the index are skipped."""
    base = ida_url(data)
    dest = os.path.join(data, 'tess_ida')
    import fcntl                                                     # two copies at once race on the same files (10 Dec)
    os.makedirs(dest, exist_ok=True)
    lock = open(os.path.join(dest, '.ida_get.lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print('another get_ida.sh is already running; let it finish (or stop it) before starting a second one'); return 1
    lst = os.path.join(dest, 'listing.tsv')
    if not os.path.exists(lst):
        print('no tess_ida/listing.tsv: run get_ida_list.sh first'); return 1
    names = {r['name'].strip() for r in csv.DictReader(open(os.path.join(data, 'stations.csv')))}
    want = []
    for line in open(lst).read().splitlines()[1:]:
        path, b, mod = line.split('\t')
        m = re.match(r'([^/]+)/\1_(\d{4})-(\d{2})\.dat$', path)
        if path == 'geolist.csv' or (m and m.group(1) in names and (int(m.group(2)), int(m.group(3))) >= (2020, 8) and int(m.group(2)) <= 2025):
            want.append((path, int(b), mod))
    idx = os.path.join(dest, 'index.tsv')
    done = set(l.split('\t')[0] for l in open(idx).read().splitlines()[1:]) if os.path.exists(idx) else set()
    if not os.path.exists(idx):
        with open(idx, 'w') as f:
            f.write('path\tbytes\tsha256\tgz_bytes\tmodified_on_share\tdone_utc\n')
    todo = [w for w in want if w[0] not in done]
    raw = sum(w[1] for w in todo)
    on_share = {re.match(r'([^/]+)/', w[0]).group(1) for w in want if '/' in w[0]}
    print(f'IDA: {len(names)} pre-registered stations, {len(on_share)} on the share; {len(want)} files wanted, {len(done)} done, '
          f'{len(todo)} to fetch ({raw / 1e9:.2f} GB raw, kept gzipped)', flush=True)
    reserve = float(os.environ.get('PILOTB_RESERVE_GB', '8')) * 1e9
    if todo and not enough_space(dest, 0.3 * raw + max(w[1] for w in todo), reserve):
        return 1
    fails = 0
    for k, (path, size, mod) in enumerate(todo, 1):
        local = os.path.join(dest, *path.split('/'))
        try:
            download(base + urllib.parse.quote(path), local, size)
            sha = sha256_file(local)
            if path.endswith('.dat'):
                gzip_in_place(local); gzb = os.path.getsize(local + '.gz')
            else:
                gzb = os.path.getsize(local)
            with open(idx, 'a') as f:
                f.write('\t'.join([path, str(size), sha, str(gzb), mod, time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())]) + '\n')
            fails = 0
            if k % 50 == 0 or k == len(todo):
                print(f'[{k}/{len(todo)}] {path}', flush=True)
        except Exception as e:
            fails += 1
            print(f'  failed {path}: {e}', flush=True)
            if fails >= 12:
                print('stopping: 12 files failed in a row; run the same command again later'); return 1
        time.sleep(0.2)                                                  # gentle on the UCM server
    print('IDA done: index in tess_ida/index.tsv' if fails == 0 else 'IDA: some files failed; run the same command again')
    return 0

if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in ('tessw', 'viirs', 'ida', 'ida-get'):
        print(__doc__); sys.exit(2)
    data = os.path.abspath(sys.argv[2]); os.makedirs(data, exist_ok=True)
    sys.exit(tessw(data) if sys.argv[1] == 'tessw' else ida(data) if sys.argv[1] == 'ida' else ida_get(data) if sys.argv[1] == 'ida-get' else viirs(data, '--monthly' in sys.argv[3:]))
