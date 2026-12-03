"""Tests of the VIIRS trim (viirs_trim.py) and its downloader (pilot_b_fetch.py viirs), without network or h5py:
a stand-in h5py (tests/fake_h5py) and a stand-in LAADS archive served on 127.0.0.1.

    PYTHONPATH=source/datasets/tests/fake_h5py python3 source/datasets/tests/test_viirs.py [stations.csv]

1. masks: every pixel centre within 100 / 300 km of a station lies in zone 1 / 2, checked by brute force for awkward
   stations (tile corners, the date line, 78 deg N, the southern hemisphere) and, given stations.csv, for every tile of the
   real plan; no tile with a pixel in range is missing.
2. the trim of a synthetic tile reads back bit for bit (viirs_trim.self_test).
3. the downloader against the stand-in archive: a wrong token stops before anything is kept; a file whose size differs
   from the listing fails alone and is fetched on the next run; a redirect to another host drops the token; the latest
   production of a tile-year is chosen; a second run fetches nothing; a new station refetches only the tiles whose zones
   grew; every trimmed file matches its source."""
import contextlib
import csv
import hashlib
import http.server
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import viirs_trim as vt  # noqa: E402

FAILS = []


def check(ok, msg):
    print(('  ok    ' if ok else '  FAIL  ') + msg, flush=True)
    if not ok:
        FAILS.append(msg)


# ---------------------------------------------------------------- 1. masks
def tiles_in_range(stations, r, stride=8):
    """brute force: tiles holding a pixel centre within r km of a station (every stride-th pixel, plus the tile edges)"""
    out = set()
    idx = np.unique(np.r_[np.arange(0, vt.TILE, stride), vt.TILE - 1])
    for la, lo in stations:
        for v in range(18):
            for h in range(36):
                if vt.tile_lower_bound_km(la, lo, vt.tile_name(h, v)) > r:
                    continue
                lat = 90.0 - 10 * v - (idx + 0.5) * vt.DEG_PX
                lon = -180.0 + 10 * h + (idx + 0.5) * vt.DEG_PX
                if (vt.gc_km(la, lo, lat[:, None], lon[None, :]) <= r).any():
                    out.add(vt.tile_name(h, v))
    return out


def test_masks(stations, label, stride):
    t0 = time.time()
    masks = vt.zone_masks(stations)
    bad1 = bad2 = 0
    for t, (m1, m2) in masks.items():
        b1, b2 = vt.brute_force_check(stations, t, m1, m2, stride=stride)
        bad1 += b1; bad2 += b2
    check(bad1 == 0 and bad2 == 0, f'{label}: {len(masks)} tiles; pixels in range but outside the zones: {bad1} (100 km), {bad2} (300 km)')
    need = tiles_in_range(stations, vt.R2_KM)
    check(need <= set(masks), f'{label}: every tile with a pixel within 300 km is planned ({len(need)} needed, {len(set(masks) - need)} extra)')
    # not wasteful: kept blocks lie within R + the margin of some station
    far = 0
    for t, (m1, m2) in masks.items():
        h, v = vt.tile_hv(t)
        lat, lon = vt.block_centres(h, v)
        d = np.min([vt.gc_km(la, lo, lat[:, None], lon[None, :]) for la, lo in stations], axis=0)
        far += int((m2.astype(bool) & (d > vt.pad_km(vt.R2_KM) + 3.0)).sum()) + int((m1.astype(bool) & (d > vt.pad_km(vt.R1_KM) + 3.0)).sum())
    check(far == 0, f'{label}: no block kept beyond the radius plus its margin ({far}); {time.time() - t0:.0f} s')
    return masks


# ---------------------------------------------------------------- 3. a stand-in LAADS archive
class Archive:
    def __init__(self, root, token):
        self.root, self.token = root, token
        self.files = {}            # name -> path
        self.listed = {}           # name -> size given in the listing
        self.redirect = set()      # names served through a redirect to another host name
        self.log = []
        self.lock = threading.Lock()

    def add(self, name, path=None, size=None):
        self.files[name] = path
        self.listed[name] = size if size is not None else os.path.getsize(path)

    def serve(self):
        arch = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, body=b'', ctype='text/plain', extra=()):
                self.send_response(code)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(body)))
                for k, v in extra:
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                p = self.path.split('?')[0]
                auth = self.headers.get('Authorization')
                with arch.lock:
                    arch.log.append((p, auth, self.headers.get('Host')))
                head = 'name,last_modified,size,mtime,cksum,md5sum,resourceType,downloadsLink\n'
                if p.endswith('/VNP46A4/2020.csv'):
                    return self.send(200, (head + '001,2026-12-03 20:41,0,0,,,Directory,\n').encode(), 'text/csv')
                if p.endswith('/VNP46A4/2020/001.csv'):
                    rows = ''.join(f'{n},2025-05-14 02:14,{s},0,,,File,https://x/{n}\n' for n, s in sorted(arch.listed.items()))
                    return self.send(200, (head + rows).encode(), 'text/csv')
                name = p.rsplit('/', 1)[-1]
                if p.startswith('/cdn/'):
                    if auth:
                        return self.send(400, b'Only one auth mechanism allowed')
                elif '/VNP46A4/2020/001/' in p:
                    if auth != 'Bearer ' + arch.token:
                        return self.send(401, b'<html>login</html>', 'text/html')
                    if name in arch.redirect:
                        port = self.server.server_address[1]
                        return self.send(302, b'', extra=[('Location', f'http://localhost:{port}/cdn/{name}')])
                else:
                    return self.send(404, b'not found')
                if name not in arch.files or arch.files[name] is None:
                    return self.send(404, b'not found')
                with open(arch.files[name], 'rb') as f:
                    body = f.read()
                return self.send(200, body, 'application/octet-stream')

        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv


def run_viirs(pbf, data, token):
    os.environ['EARTHDATA_TOKEN'] = token
    out = io.StringIO()

    class Tee:
        def write(self, s):
            out.write(s); sys.__stdout__.write('      | ' + s if s.strip() else s)

        def flush(self):
            sys.__stdout__.flush()

    with contextlib.redirect_stdout(Tee()):
        rc = pbf.viirs(data)
    return rc, out.getvalue()


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def test_downloader(tmp):
    data = os.path.join(tmp, 'pilot_B'); os.makedirs(data)
    st = [('madrid', 40.4246, -3.56028), ('corner', 40.03, 0.04)]        # Madrid; a point beside four tile corners

    def write_stations(rows):
        with open(os.path.join(data, 'stations.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['name', 'lat', 'lon'])
            for r in rows:
                w.writerow(r)
    write_stations(st)
    masks = vt.zone_masks([(a, b) for n, a, b in st])
    srcdir = os.path.join(tmp, 'archive'); os.makedirs(srcdir)
    arch = Archive(srcdir, 'TESTTOKEN')
    for i, t in enumerate(masks):
        name = f'VNP46A4.A2020001.{t}.002.2025134{i:06d}.h5'
        path = os.path.join(srcdir, name)
        vt.synthetic_tile(path, t, seed=i)
        arch.add(name, path)
    first = sorted(arch.files)[0]
    older = first.replace('.2025134', '.2024001')                         # an older production of the same tile-year
    arch.add(older, None, 123)
    arch.add('VNP46A4.A2020001.h30v10.002.2025134000000.h5', None, 456)   # a tile outside the plan
    redirected = sorted(arch.files)[1] if sorted(arch.files)[1] != older else sorted(arch.files)[2]
    arch.redirect.add(redirected)
    srv = arch.serve()
    os.environ['PILOTB_LAADS'] = f'http://127.0.0.1:{srv.server_address[1]}/archive/allData/5200'
    os.environ.update({'PILOTB_YEARS': '2020-2020', 'PILOTB_WORKERS': '2', 'PILOTB_RESERVE_GB': '1',
                       'NO_PROXY': '127.0.0.1,localhost', 'no_proxy': '127.0.0.1,localhost'})
    import pilot_b_fetch as pbf
    real_sleep = time.sleep
    pbf.time.sleep = lambda s: None                                        # no waiting between retries in the test
    planned = sorted(masks)
    print(f'  stand-in archive: {len(planned)} planned tiles {planned}; redirect for {redirected}')

    rc, out = run_viirs(pbf, data, 'WRONG')
    idx = os.path.join(data, 'viirs', 'index.csv')
    rows = list(csv.DictReader(open(idx))) if os.path.exists(idx) else []
    check(rc == 1 and 'token is missing, expired or wrong' in out and not rows, 'a wrong token stops the run and keeps nothing')

    bad = planned[-1]
    bad_name = [n for n in arch.files if f'.{bad}.' in n][0]
    arch.listed[bad_name] += 1                                              # the listing now disagrees with the file
    rc, out = run_viirs(pbf, data, 'TESTTOKEN')
    rows = list(csv.DictReader(open(idx)))
    check(rc == 1 and len(rows) == len(planned) - 1 and 'will be tried again' in out,
          f'a size mismatch fails that tile alone ({len(rows)} of {len(planned)} trimmed, rc {rc})')
    arch.listed[bad_name] -= 1
    n0 = len(arch.log)
    rc, out = run_viirs(pbf, data, 'TESTTOKEN')
    rows = list(csv.DictReader(open(idx)))
    got = [p for p, a, h in arch.log[n0:] if p.endswith('.h5')]
    check(rc == 0 and len(rows) == len(planned) and len(got) == 1 and got[0].endswith(bad_name), 'the next run fetches only the failed tile')
    check(not any(p.endswith(older) for p, a, h in arch.log), 'the latest production of a tile-year is chosen')
    check(not any('h30v10' in p and p.endswith('.h5') for p, a, h in arch.log), 'tiles outside the plan are not fetched')
    cdn = [(p, a) for p, a, h in arch.log if p.startswith('/cdn/')]
    check(bool(cdn) and all(a is None for p, a in cdn), 'the redirect to another host carried no token and succeeded')
    check(not os.path.exists(os.path.join(data, 'viirs', '_incoming')), 'no full tile is left on disk')

    # every trimmed file against its source
    ok = len(rows) == len(planned)
    for r in rows:
        src = arch.files[r['source_file']]
        t = vt.read_trim(os.path.join(data, 'viirs', r['trim_file']))
        arrays, attrs, lat, lon, root = vt.read_source(src)
        fills = {k: vt.fill_of(attrs[k], arrays[k].dtype) for k in arrays}
        m1, m2 = masks[r['tile']]
        pm = vt.expand(m1)
        for k in vt.ZONE1_LAYERS if m1.any() else []:
            ok &= vt.same(t['zone1'][k][pm], arrays[k][pm])
        for name, q in vt.ZONE2_LAYERS:
            x = arrays[name].astype(np.float64)
            good = vt.valid(arrays[name], fills[name])
            direct = np.zeros((vt.NB, vt.NB))
            for i in range(0, vt.NB, 37):                                  # every 37th block row, summed pixel by pixel
                for j in range(vt.NB):
                    blk = (slice(i * 8, i * 8 + 8), slice(j * 8, j * 8 + 8))
                    direct[i, j] = x[blk][good[blk]].sum() if m2[i, j] else 0.0
            rowsel = np.arange(0, vt.NB, 37)
            ok &= bool(np.allclose(t['zone2'][name + '_sum'][rowsel], direct[rowsel], rtol=1e-6, atol=1e-3))
        ok &= r['source_sha256'] == sha(src) and r['trim_sha256'] == sha(os.path.join(data, 'viirs', r['trim_file']))
        ok &= t['provenance']['source_sha256'] == r['source_sha256'] and t['provenance']['grid_check']['checked']
    check(ok, 'every trimmed file: zone 1 bit for bit, zone-2 sums against a pixel-by-pixel sum, checksums in the index')

    n0 = len(arch.log)
    rc, out = run_viirs(pbf, data, 'TESTTOKEN')
    check(rc == 0 and not [p for p, a, h in arch.log[n0:] if p.endswith('.h5')], 'a second run fetches nothing')

    st.append(('new', 44.5, 9.9))                                          # a station near the eastern edge of h18v04
    write_stations(st)
    new = vt.zone_masks([(a, b) for n, a, b in st])
    grown = sorted(t for t in masks if (new[t][0].astype(bool) & ~masks[t][0].astype(bool)).any()
                   or (new[t][1].astype(bool) & ~masks[t][1].astype(bool)).any())
    for t in sorted(set(new) - set(masks)):
        name = f'VNP46A4.A2020001.{t}.002.2025134999999.h5'
        vt.synthetic_tile(os.path.join(srcdir, name), t, seed=99); arch.add(name, os.path.join(srcdir, name))
    n0 = len(arch.log)
    rc, out = run_viirs(pbf, data, 'TESTTOKEN')
    got = sorted(p.split('.')[2] for p, a, h in arch.log[n0:] if p.endswith('.h5') and not p.startswith('/cdn/'))
    want = sorted(grown + sorted(set(new) - set(masks)))
    check(rc == 0 and got == want, f'a new station refetches only the grown and new tiles: {got} (expected {want})')
    plan = json.load(open(os.path.join(data, 'viirs_plan.json')))
    check(sorted(plan['tiles']) == sorted(new), 'viirs_plan.json lists the tiles of the current stations')
    pbf.time.sleep = real_sleep
    srv.shutdown()


if __name__ == '__main__':
    print('1. masks')
    awkward = [(40.4246, -3.56028), (50.0, 0.0), (40.03, 0.04), (-41.305029, 174.783092), (-38.7, 179.9), (65.0, -179.95),
               (78.148247, 16.036735), (0.02, 9.99), (-0.01, -0.01), (12.926417, 77.621583)]
    test_masks(awkward, 'awkward stations', stride=2)
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        real = [(float(r['lat']), float(r['lon'])) for r in csv.DictReader(open(sys.argv[1]))]
        test_masks(real, f'the {len(real)} stations', stride=6)
    print('2. trim of a synthetic tile')
    tmp = tempfile.mkdtemp(prefix='viirs_test_')
    try:
        r = vt.self_test(os.path.join(tmp, 'selftest'))
        check(r['read_back_shape'] == [2400, 2400], f'self-test: {json.dumps(r)}')
        print('3. downloader against a stand-in archive')
        test_downloader(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)
