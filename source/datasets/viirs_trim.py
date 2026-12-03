"""Trim NASA Black Marble tiles (VNP46A4 yearly, Collection 2) to what pilot B needs. See science/pilot_B/VIIRS_PLAN.md.

A Black Marble tile is 10 x 10 degrees, 2400 x 2400 pixels of 15 arc seconds; tile hHHvVV starts at longitude
-180 + 10 HH and latitude 90 - 10 VV (Black Marble User Guide, Collection 2.0, 2024). The source file holds 28 layers,
about 100 MB. We keep two zones around the stations, both made of whole 8 x 8 pixel blocks (2 arc minutes):

  zone 1, R1 = 100 km: every pixel, at full resolution, of ZONE1_LAYERS. 100 km is the widest ring of baseline B0
          (pre-registration, section 5), which must be computed exactly.
  zone 2, R2 = 300 km: per block, the sum and count of valid pixels of the four radiance layers in ZONE2_LAYERS.
          300 km is the radius over which Duriscoe et al. (2018, JQSRT 214, 133, Method 1) sum VIIRS radiance for
          baseline B2; Falchi et al. (2016, Sci. Adv. 2, e1600377) integrate sources up to 195 km.

The zones are conservative: a block is kept if its centre is within R + 0.005 R + 0.5 km + h of a station, h being the
largest centre-to-corner distance of the block. By the triangle inequality every pixel within R of a station (on the
sphere, or on the ellipsoid, which differs by less than 0.5%) lies in a kept block.

The trimmed file (HDF5, one per source file):
  /mask/zone1, /mask/zone2   300 x 300 uint8 block masks; row 0 is the northern edge of the tile, column 0 the western
  /zone1/<layer>             the layer's values at the zone-1 pixels, in row-major order of the 2400 x 2400 tile
                             (absent when no zone-1 block falls in the tile); values are copied bit for bit
  /zone2/<layer>_sum         per block, the sum of valid pixels (finite, >= 0, not the fill value), float32
  /zone2/<layer>_n_valid     per block, the number of valid pixels (0-64), uint8
  /zone2/<layer>_n_good      per block, valid pixels whose quality flag is 0 ("more than 3 observations"), uint8
  /meta/provenance           JSON text: source file, URL, size, SHA-256, fill values, grid check, versions, radii
  /meta/layer_attrs          JSON text: the source layers' own attributes; the root attribute 'format' is this description
read_trim() rebuilds the full 2400 x 2400 layers, with the layer's fill value outside zone 1.

numpy is needed everywhere; h5py only to read and write files."""
import hashlib
import json
import math
import os
import time

import numpy as np

TILE = 2400                      # pixels per tile side
BLOCK = 8                        # pixels per block side (2 arc minutes)
NB = TILE // BLOCK               # blocks per tile side
DEG_PX = 10.0 / TILE             # degrees per pixel (15 arc seconds)
R1_KM, R2_KM = 100.0, 300.0
EARTH_KM = 6371.0088             # mean Earth radius (IUGG)

# zone 1: full resolution. Snow-free radiance at all angles with its count, quality and standard deviation; near-nadir
# (view zenith 0-20 deg) and off-nadir (40-60 deg) radiance for the emission angle; snow-covered radiance; land/water.
ZONE1_LAYERS = ['AllAngle_Composite_Snow_Free', 'AllAngle_Composite_Snow_Free_Num', 'AllAngle_Composite_Snow_Free_Quality',
                'AllAngle_Composite_Snow_Free_Std',
                'NearNadir_Composite_Snow_Free', 'NearNadir_Composite_Snow_Free_Quality',
                'OffNadir_Composite_Snow_Free', 'OffNadir_Composite_Snow_Free_Quality',
                'AllAngle_Composite_Snow_Covered', 'AllAngle_Composite_Snow_Covered_Quality',
                'Land_Water_Mask']
# zone 2: block statistics of these radiance layers, each with the quality layer that decides "good"
ZONE2_LAYERS = [('AllAngle_Composite_Snow_Free', 'AllAngle_Composite_Snow_Free_Quality'),
                ('NearNadir_Composite_Snow_Free', 'NearNadir_Composite_Snow_Free_Quality'),
                ('OffNadir_Composite_Snow_Free', 'OffNadir_Composite_Snow_Free_Quality'),
                ('AllAngle_Composite_Snow_Covered', 'AllAngle_Composite_Snow_Covered_Quality')]
SOURCE_LAYERS = list(ZONE1_LAYERS)
DEFAULT_FILL = {'f': -999.9, 'u2': 65535, 'u1': 255}      # Black Marble User Guide, Collection 2.0, Table 11

FORMAT = __doc__.split('The trimmed file')[1].split('numpy is needed')[0].strip()


class TrimError(Exception):
    """the source file is not what the trim expects (grid, tile, layers) or the written file does not read back"""


# ---------------------------------------------------------------- geometry
def tile_name(h, v):
    return 'h%02dv%02d' % (h, v)


def tile_hv(tile):
    return int(tile[1:3]), int(tile[4:6])


def gc_km(lat1, lon1, lat2, lon2):
    """great-circle distance in km (haversine, spherical Earth); degrees in, arrays broadcast; longitude wrap is automatic"""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(np.subtract(lon2, lon1)) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.minimum(1.0, np.sqrt(a)))


def block_centres(h, v):
    """latitudes of the block rows (north to south) and longitudes of the block columns (west to east) of tile hv"""
    step = BLOCK * DEG_PX
    return 90.0 - 10 * v - (np.arange(NB) + 0.5) * step, -180.0 + 10 * h + (np.arange(NB) + 0.5) * step


def half_diagonal_km(lat_c):
    """largest distance from a block centre to its corners, per block row"""
    d = BLOCK * DEG_PX / 2
    return np.maximum(gc_km(lat_c, 0.0, lat_c + d, d), gc_km(lat_c, 0.0, lat_c - d, d))


def pad_km(r):
    """the zone's test radius before the block half-diagonal: 0.5% for the ellipsoid, 0.5 km for rounding"""
    return r + 0.005 * r + 0.5


def zone_masks(stations, r1=R1_KM, r2=R2_KM):
    """{tile: (mask1, mask2)} block masks (300 x 300 uint8) for every tile with at least one zone-2 block.
    stations: iterable of (lat, lon) in degrees."""
    out = {}
    reach = pad_km(r2) + 3.0                                      # + the largest half-diagonal (2.6 km at the equator)
    for la, lo in stations:
        dlat = reach / 111.0 + 0.01                               # 111.0 km per degree: slightly wide, so conservative
        la0, la1 = la - dlat, la + dlat
        v0 = max(0, int(math.floor((90.0 - min(90.0, la1)) / 10)))
        v1 = min(17, int(math.floor((90.0 - max(-90.0, la0)) / 10)))
        cmin = math.cos(math.radians(min(89.9, max(abs(la0), abs(la1)))))
        if la1 >= 89.9 or la0 <= -89.9 or reach / (111.0 * cmin) >= 175:
            hs = range(36)
        else:
            dlon = reach / (111.0 * cmin) + 0.01
            hs = sorted({h % 36 for h in range(int(math.floor((lo - dlon + 180) / 10)), int(math.floor((lo + dlon + 180) / 10)) + 1)})
        for v in range(v0, v1 + 1):
            lat, lon = block_centres(0, v)
            hd = half_diagonal_km(lat)[:, None]
            for h in hs:
                lon = block_centres(h, v)[1]
                d = gc_km(la, lo, lat[:, None], lon[None, :])
                m2 = d <= pad_km(r2) + hd
                if not m2.any():
                    continue
                m1 = d <= pad_km(r1) + hd
                t = tile_name(h, v)
                if t in out:
                    out[t][0] |= m1; out[t][1] |= m2
                else:
                    out[t] = [m1, m2]
    return {t: (m[0].astype(np.uint8), m[1].astype(np.uint8)) for t, m in sorted(out.items())}


def masks_sha256(mask1, mask2):
    return hashlib.sha256(np.ascontiguousarray(mask1, np.uint8).tobytes() + np.ascontiguousarray(mask2, np.uint8).tobytes()).hexdigest()


def expand(mask):
    """300 x 300 block mask -> 2400 x 2400 pixel mask (bool)"""
    return np.repeat(np.repeat(np.asarray(mask, bool), BLOCK, axis=0), BLOCK, axis=1)


# ---------------------------------------------------------------- values
def jsonable(v):
    if isinstance(v, bytes):
        return v.decode('utf-8', 'replace')
    if isinstance(v, np.ndarray):
        return jsonable(v.ravel().tolist()) if v.size <= 64 else '<array %s %s>' % (v.shape, v.dtype)
    if isinstance(v, np.generic):
        return jsonable(v.item())
    if isinstance(v, (list, tuple)):
        return [jsonable(x) for x in v]
    if isinstance(v, float) and not math.isfinite(v):
        return str(v)
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    return str(v)


def fill_of(attrs, dtype):
    """the layer's fill value from its _FillValue attribute, else the User Guide's default for its type"""
    dt = np.dtype(dtype)
    for k in ('_FillValue', 'FillValue', '_fillvalue', 'fill_value'):
        if k in attrs:
            v = attrs[k]
            v = v[0] if isinstance(v, list) and v else v
            try:
                return np.asarray(float(v)).astype(dt).item()
            except (TypeError, ValueError):
                pass
    key = 'f' if dt.kind == 'f' else ('u2' if dt.itemsize == 2 else 'u1')
    return np.asarray(DEFAULT_FILL[key]).astype(dt).item()


def valid(x, fill):
    """pixels that carry a radiance: finite, >= 0 and not the fill value"""
    x = np.asarray(x)
    ok = np.isfinite(x) & (x >= 0) if x.dtype.kind == 'f' else np.ones(x.shape, bool)
    if fill is not None:
        ok &= x != np.asarray(fill, dtype=x.dtype)
    return ok


def block_sum(a):
    return a.reshape(NB, BLOCK, NB, BLOCK).sum(axis=(1, 3))


def same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.dtype != b.dtype:
        return False
    if a.dtype.kind == 'f':
        return bool(np.array_equal(a.view('u%d' % a.dtype.itemsize), b.view('u%d' % b.dtype.itemsize)))   # bit for bit
    return bool(np.array_equal(a, b))


def trim_arrays(layers, fills, mask1, mask2):
    """the arrays a trimmed file holds: zone-1 pixel vectors and zone-2 block statistics"""
    z1 = {}
    if np.asarray(mask1).any():
        pm = expand(mask1)
        z1 = {k: np.ascontiguousarray(layers[k][pm]) for k in ZONE1_LAYERS}
    keep = np.asarray(mask2, bool)
    z2 = {}
    for name, qname in ZONE2_LAYERS:
        x = layers[name]
        ok = valid(x, fills.get(name))
        good = ok & (layers[qname] == 0)
        s = block_sum(np.where(ok, x, 0).astype(np.float64)).astype(np.float32)
        z2[name + '_sum'] = np.where(keep, s, np.float32(0)).astype(np.float32)
        z2[name + '_n_valid'] = np.where(keep, block_sum(ok.astype(np.uint16)), 0).astype(np.uint8)
        z2[name + '_n_good'] = np.where(keep, block_sum(good.astype(np.uint16)), 0).astype(np.uint8)
    return z1, z2


# ---------------------------------------------------------------- files
def _text(v):
    return v.decode('utf-8') if isinstance(v, bytes) else str(v)


def read_source(path, names=SOURCE_LAYERS):
    """the named layers (found anywhere in the file by name), their attributes, the lat/lon arrays and the root attributes"""
    import h5py
    found = {}
    with h5py.File(path, 'r') as f:
        def visit(n, obj):
            if isinstance(obj, h5py.Dataset):
                found.setdefault(n.split('/')[-1], n)
        f.visititems(visit)
        missing = [n for n in names if n not in found]
        if missing:
            raise TrimError('%s lacks %s' % (os.path.basename(path), ', '.join(missing)))
        arrays, attrs = {}, {}
        for n in names:
            ds = f[found[n]]
            if tuple(ds.shape) != (TILE, TILE):
                raise TrimError('%s: %s has shape %s, not %d x %d' % (os.path.basename(path), n, ds.shape, TILE, TILE))
            arrays[n] = ds[()]
            a = {}
            for k in ds.attrs:
                try:
                    a[k] = jsonable(ds.attrs[k])
                except Exception as e:            # an attribute h5py cannot read is recorded, not fatal
                    a[k] = '<unreadable: %s>' % e
            attrs[n] = a
        lat = lon = None
        for k, p in found.items():
            if k.lower() in ('lat', 'latitude') and lat is None:
                lat = f[p][()]
            if k.lower() in ('lon', 'longitude') and lon is None:
                lon = f[p][()]
        root = {}
        for k in f.attrs:
            try:
                v = jsonable(f.attrs[k])
            except Exception:
                continue
            if len(json.dumps(v)) < 2000:
                root[k] = v
    return arrays, attrs, lat, lon, root


def check_grid(lat, lon, tile, root=None):
    """the file's own lat/lon arrays and tile numbers against the 15-arc-second grid of tile hHHvVV"""
    h, v = tile_hv(tile)
    for key, want in (('HorizontalTileNumber', h), ('VerticalTileNumber', v)):
        if root and key in root:
            try:
                got = int(float(_text(root[key][0] if isinstance(root[key], list) else root[key])))
            except (TypeError, ValueError):
                continue
            if got != want:
                raise TrimError('%s: the file says %s = %d' % (tile, key, got))
    if lat is None or lon is None:
        return {'checked': False}
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    lat = lat[:, 0] if lat.ndim == 2 else lat
    lon = lon[0, :] if lon.ndim == 2 else lon
    if lat.shape != (TILE,) or lon.shape != (TILE,):
        raise TrimError('%s: lat/lon arrays of shape %s and %s' % (tile, lat.shape, lon.shape))
    e_lat = 90.0 - 10 * v - (np.arange(TILE) + 0.5) * DEG_PX
    e_lon = -180.0 + 10 * h + (np.arange(TILE) + 0.5) * DEG_PX
    dl = float(np.max(np.abs(lat - e_lat))) / DEG_PX
    dn = float(np.max(np.abs(lon - e_lon))) / DEG_PX
    if dl > 0.6 or dn > 0.6:          # half a pixel would be a corner-versus-centre convention, still within the margins
        raise TrimError('%s: the lat/lon arrays are %.2f and %.2f pixels off the expected grid' % (tile, dl, dn))
    return {'checked': True, 'lat_max_offset_px': round(dl, 4), 'lon_max_offset_px': round(dn, 4)}


def write_trim(path, z1, z2, mask1, mask2, meta):
    """write to path + '.part', then rename; meta: dict of JSON-able values, stored as JSON text in /meta"""
    import h5py
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.part'
    kw = dict(compression='gzip', compression_opts=4, shuffle=True)
    with h5py.File(tmp, 'w') as f:
        g = f.create_group('mask')
        g.create_dataset('zone1', data=np.asarray(mask1, np.uint8), **kw)
        g.create_dataset('zone2', data=np.asarray(mask2, np.uint8), **kw)
        if z1:
            g = f.create_group('zone1')
            for k, a in z1.items():
                g.create_dataset(k, data=a, **kw)
        g = f.create_group('zone2')
        for k, a in z2.items():
            g.create_dataset(k, data=a, **kw)
        f.attrs['format'] = FORMAT
        g = f.create_group('meta')                 # datasets, not attributes: no 64 kB limit
        for k, v in meta.items():
            g.create_dataset(k, data=json.dumps(v, sort_keys=True))
    os.replace(tmp, path)


def read_trim(path, layers=None):
    """{'zone1': full 2400 x 2400 layers (fill value outside zone 1), 'zone2': block statistics, 'mask1', 'mask2',
    'provenance', 'layer_attrs'}"""
    import h5py
    with h5py.File(path, 'r') as f:
        m1, m2 = f['mask/zone1'][()], f['mask/zone2'][()]
        prov = json.loads(_text(f['meta/provenance'][()]))
        la = json.loads(_text(f['meta/layer_attrs'][()]))
        full = {}
        if 'zone1' in f:
            pm = expand(m1)
            for k in f['zone1']:
                if layers and k not in layers:
                    continue
                vec = f['zone1/' + k][()]
                a = np.full((TILE, TILE), np.asarray(prov['fill'][k]).astype(vec.dtype), dtype=vec.dtype)
                a[pm] = vec
                full[k] = a
        blocks = {k: f['zone2/' + k][()] for k in f['zone2']}
    return {'zone1': full, 'zone2': blocks, 'mask1': m1, 'mask2': m2, 'provenance': prov, 'layer_attrs': la}


def verify(path, layers, fills, mask1, mask2):
    """read the written file back: masks equal, zone-1 values bit for bit equal to the source, block statistics equal"""
    t = read_trim(path)
    if not (same(t['mask1'], np.asarray(mask1, np.uint8)) and same(t['mask2'], np.asarray(mask2, np.uint8))):
        raise TrimError('%s: masks do not read back' % os.path.basename(path))
    z1, z2 = trim_arrays(layers, fills, mask1, mask2)
    if bool(np.asarray(mask1).any()) != bool(t['zone1']):
        raise TrimError('%s: zone 1 present/absent mismatch' % os.path.basename(path))
    pm = expand(mask1) if z1 else None
    for k, vec in z1.items():
        if not same(t['zone1'][k][pm], vec):
            raise TrimError('%s: zone-1 layer %s does not read back' % (os.path.basename(path), k))
        out = t['zone1'][k][~pm]
        if out.size and not same(out, np.full(out.shape, np.asarray(fills[k]).astype(out.dtype), out.dtype)):
            raise TrimError('%s: %s is not the fill value outside zone 1' % (os.path.basename(path), k))
    for k, a in z2.items():
        if not same(t['zone2'][k], a):
            raise TrimError('%s: zone-2 statistic %s does not read back' % (os.path.basename(path), k))
    return {'zone1_pixels': int(pm.sum()) if z1 else 0, 'zone2_blocks': int(np.asarray(mask2, bool).sum())}


def trim_file(src, dst, tile, mask1, mask2, provenance):
    """read a source tile, write its trimmed file, read it back and compare; returns the provenance written"""
    arrays, attrs, lat, lon, root = read_source(src)
    grid = check_grid(lat, lon, tile, root)
    fills = {k: fill_of(attrs[k], arrays[k].dtype) for k in arrays}
    z1, z2 = trim_arrays(arrays, fills, mask1, mask2)
    import h5py
    prov = dict(provenance)
    prov.update({'tile': tile, 'grid_check': grid, 'fill': fills, 'source_root_attrs': root,
                 'zone1_pixels': int(expand(mask1).sum()) if z1 else 0, 'zone2_blocks': int(np.asarray(mask2, bool).sum()),
                 'r1_km': R1_KM, 'r2_km': R2_KM, 'block_px': BLOCK, 'masks_sha256': masks_sha256(mask1, mask2),
                 'trimmed_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                 'numpy': np.__version__, 'h5py': h5py.__version__, 'hdf5': h5py.version.hdf5_version})
    write_trim(dst, z1, z2, mask1, mask2, {'provenance': prov, 'layer_attrs': {k: attrs[k] for k in ZONE1_LAYERS}})
    prov['verify'] = verify(dst, arrays, fills, mask1, mask2)
    return prov


# ---------------------------------------------------------------- self-test (run before any download)
def synthetic_tile(path, tile, seed=20261204):
    """a file laid out like a VNP46A4 Collection 2 tile: HDF-EOS5 group, 28 layers with their types and fill values,
    lat/lon arrays of pixel centres, gzip chunks; the values are random"""
    import h5py
    h, v = tile_hv(tile)
    rng = np.random.default_rng(seed)
    shape = (TILE, TILE)
    rad = rng.lognormal(0.0, 2.0, shape).astype(np.float32)
    rad[rng.random(shape) < 0.05] = np.float32(-999.9)
    names = ['%s_Composite_%s%s' % (a, s, x) for a in ('AllAngle', 'NearNadir', 'OffNadir')
             for s in ('Snow_Covered', 'Snow_Free') for x in ('', '_Num', '_Quality', '_Std')]
    with h5py.File(path, 'w') as f:
        f.attrs['HorizontalTileNumber'] = np.bytes_('%02d' % h)
        f.attrs['VerticalTileNumber'] = np.bytes_('%02d' % v)
        g = f.create_group('HDFEOS/GRIDS/VIIRS_Grid_DNB_2d/Data Fields')
        kw = dict(chunks=(240, 240), compression='gzip', compression_opts=1)
        for n in names + ['DNB_Platform', 'Land_Water_Mask']:
            if n.endswith('_Num'):
                a = rng.integers(0, 400, shape).astype(np.uint16); fv = np.uint16(65535)
            elif n.endswith('_Quality') or n in ('DNB_Platform', 'Land_Water_Mask'):
                a = rng.integers(0, 8 if n == 'Land_Water_Mask' else 3, shape).astype(np.uint8); fv = np.uint8(255)
            else:
                a = (rad * np.float32(rng.uniform(0.5, 1.5))).astype(np.float32); fv = np.float32(-999.9)
                if 'Snow_Covered' in n:
                    a[rng.random(shape) < 0.9] = fv
            a[rad == np.float32(-999.9)] = fv
            ds = g.create_dataset(n, data=a, **kw)
            ds.attrs['_FillValue'] = np.array([fv])
            ds.attrs['units'] = np.bytes_('nWatts/(cm cm sr)' if a.dtype.kind == 'f' else 'none')
        g.create_dataset('lat', data=90.0 - 10 * v - (np.arange(TILE) + 0.5) * DEG_PX)
        g.create_dataset('lon', data=-180.0 + 10 * h + (np.arange(TILE) + 0.5) * DEG_PX)


def tile_lower_bound_km(la, lo, tile):
    """a lower bound on the distance from a point to any point of a tile: centre distance minus centre-to-corner distance"""
    h, v = tile_hv(tile)
    clat, clon = 90.0 - 10 * v - 5.0, -180.0 + 10 * h + 5.0
    corner = max(float(gc_km(clat, clon, clat + a, clon + b)) for a in (-5, 5) for b in (-5, 5))
    return float(gc_km(la, lo, clat, clon)) - corner


def brute_force_check(stations, tile, mask1, mask2, r1=R1_KM, r2=R2_KM, stride=1):
    """independent check of the masks: every pixel centre within R of a station must lie in the zone (every stride-th pixel)"""
    h, v = tile_hv(tile)
    lat = 90.0 - 10 * v - (np.arange(0, TILE, stride) + 0.5) * DEG_PX
    lon = -180.0 + 10 * h + (np.arange(0, TILE, stride) + 0.5) * DEG_PX
    p1, p2 = expand(mask1)[::stride, ::stride], expand(mask2)[::stride, ::stride]
    bad1 = bad2 = 0
    for la, lo in stations:
        if tile_lower_bound_km(la, lo, tile) > r2:             # no pixel of the tile can be in range
            continue
        d = gc_km(la, lo, lat[:, None], lon[None, :])
        bad1 += int(((d <= r1) & ~p1).sum()); bad2 += int(((d <= r2) & ~p2).sum())
    return bad1, bad2


def self_test(tmpdir, tile='h17v04'):
    """synthetic tile -> read -> trim -> write -> read back, and the masks against brute-force distances"""
    t0 = time.time()
    os.makedirs(tmpdir, exist_ok=True)
    src = os.path.join(tmpdir, 'VNP46A4.A2020001.%s.002.selftest.h5' % tile)
    dst = src.replace('.h5', '.trim.h5')
    h, v = tile_hv(tile)
    lat0, lon0 = 90.0 - 10 * v, -180.0 + 10 * h
    stations = [(lat0 - 5.0, lon0 + 5.0), (lat0 - 0.05, lon0 + 0.02), (lat0 - 9.99, lon0 + 9.99), (lat0 + 0.5, lon0 - 1.2)]
    masks = zone_masks(stations)
    m1, m2 = masks[tile]
    synthetic_tile(src, tile)
    prov = trim_file(src, dst, tile, m1, m2, {'source_file': os.path.basename(src), 'self_test': True})
    bad1, bad2 = brute_force_check(stations, tile, m1, m2, stride=3)
    if bad1 or bad2:
        raise TrimError('self-test: %d zone-1 and %d zone-2 pixels within range are outside the masks' % (bad1, bad2))
    back = read_trim(dst, layers=['AllAngle_Composite_Snow_Free'])['zone1']['AllAngle_Composite_Snow_Free']
    n_src, n_dst = os.path.getsize(src), os.path.getsize(dst)
    for p in (src, dst):
        os.remove(p)
    return {'tiles_touched': sorted(masks), 'zone1_pixels': prov['zone1_pixels'], 'zone2_blocks': prov['zone2_blocks'],
            'source_MB': round(n_src / 1e6, 1), 'trim_MB': round(n_dst / 1e6, 1), 'seconds': round(time.time() - t0, 1),
            'read_back_shape': list(back.shape)}
