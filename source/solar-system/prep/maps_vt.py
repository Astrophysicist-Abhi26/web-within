"""Mission mosaics -> full-resolution tile pyramids (prep/vt.py) for the page, one world at a time.

  python3 prep/maps_vt.py moon mars ...      (names below; default: every world whose raw files are present)

Each map is read once, its longitude origin moved to 180 W (from the GeoTIFF tags when present), calibrated (colour,
albedo), and streamed through vt.build in bands, so maps far larger than memory are fine. Normal maps come from the
elevation models at the albedo map's resolution (or the DEM's own, whichever is finer). Resolution caps keep the whole
set inside the artifact's 1 GiB asset store; see CAP."""
import sys, os, json, math, time, numpy as np, cv2, tifffile
sys.path.insert(0, '/home/claude/solar/prep')
import vt
from texlib import manifest, save_manifest, srgb2lin
cv2.setNumThreads(2)
RAW = '/home/claude/solar/data/raw/'
VTO = '/home/claude/solar/out/data/vt/'                  # blocks are written here, then uploaded to the asset store
def have(*f): return all(os.path.exists(RAW + x) for x in f)
LOG = []
def log(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)

# top-level widths (pixels) per map: the native resolution where the budget allows (C*q*2^top: 7936, 11904, 15872, 23808, 31744 ...)
CAP = {'earth': 31744, 'earth_n': 23808, 'earth_c': 7936, 'earth_l': 11904, 'moon': 23808, 'moon_n': 15872, 'mars': 23808, 'mars_n': 11904,
       'mercury': 23808, 'mercury_n': 15872, 'venus_r': 7936, 'venus_n': 7936, 'giant': 3968, 'io': 11904, 'europa': 15872, 'ganymede': 11904,
       'callisto': 15872, 'enceladus': 15872, 'tethys': 11904, 'dione': 15872, 'rhea': 11904, 'iapetus': 5952, 'titan': 3968, 'triton': 15872,
       'pluto': 23808, 'charon': 11904, 'ceres': 7936, 'vesta': 23808, 'phobos': 15872, 'sky': 15872}

def readtif(path):
    """the image (H, W[, ch]) and the longitude (deg east) of its left edge, from the GeoTIFF keys.
    Projected (equirectangular, metres): lon0 = central meridian + x0 / R, where the central meridian may be 180 (many USGS
    satellite mosaics run 0..360 E); geographic (degrees): lon0 = x0. Planar (3, H, W) images are made (H, W, 3). A map that
    spans a little over 360 deg (a repeated first column) is cropped to exactly 360 deg, and its rows to half its width."""
    lon0 = span = None
    with tifffile.TiffFile(path) as t:
        pg = t.pages[0]; g = t.geotiff_metadata or {}
        try: im = pg.asarray()
        except Exception as e:
            log('  tifffile:', e); im = None
        nod = pg.tags[42113].value if 42113 in pg.tags else None
    if im is None:
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is not None and im.ndim == 3: im = im[..., ::-1] if im.shape[2] == 3 else im[..., [2, 1, 0, 3]]
    if im.ndim == 3 and im.shape[0] in (3, 4) and im.shape[-1] not in (3, 4): im = np.moveaxis(im, 0, -1)
    H, W = im.shape[:2]
    sc, tp = g.get('ModelPixelScale'), g.get('ModelTiepoint')
    if sc and tp:
        sx, x0 = float(sc[0]), float(tp[3])
        if int(g.get('GTModelTypeGeoKey', 1)) == 2: lon0, span = x0, W * sx
        else:
            R = float(g.get('GeogSemiMajorAxisGeoKey') or 0)
            cm = float(g.get('ProjCenterLongGeoKey', g.get('ProjNatOriginLongGeoKey', 0.0)) or 0.0)
            if R > 0: lon0, span = cm + math.degrees(x0 / R), math.degrees(W * sx / R)
    if span and span > 360 * (1 + 0.5 / W):
        Wc = int(round(W * 360.0 / span)); im = im[:, :Wc]; W = Wc
    if H > W // 2 + 0: im = im[:W // 2]
    if lon0 is not None: lon0 = ((lon0 + 180) % 360) - 180
    readtif.nodata = nod
    return im, lon0
def to_west180(a, lon0):
    """roll an equirectangular map so its left edge is 180 W (the page's convention)"""
    if lon0 is None or abs(((lon0 + 180) % 360)) < 1e-6: return a
    shift = int(round(((lon0 + 180) % 360) / 360 * a.shape[1]))
    return np.roll(a, shift, axis=1)
def to8(a, lo=None, hi=None, p=(0.05, 99.95)):
    a = a.astype(np.float32)
    if lo is None:
        s = a[::7, ::7]; s = s[np.isfinite(s)]; lo, hi = np.percentile(s, p)
    return np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)

class Fn:
    """a row source with a function applied to each resampled band: f(band, y0, y1, Wt) -> uint8 band"""
    def __init__(self, src, f): self.src, self.f = src, f
    def rows(self, y0, y1, Wt): return self.f(self.src.rows(y0, y1, Wt), y0, y1, Wt)
class Normals:
    """tangent-space normals (east, north, up -> RGB) from an elevation grid in metres, computed band by band"""
    def __init__(self, h, R_km, strength=1.0): self.h = vt.ArraySource(h); self.R = R_km * 1000.0; self.s = strength
    def rows(self, y0, y1, Wt):
        Ht = Wt // 2; a0, a1 = max(0, y0 - 1), min(Ht, y1 + 1)
        hh = self.h.rows(a0, a1, Wt).astype(np.float32)
        if a0 > y0 - 1: hh = np.vstack([hh[:1], hh])
        if a1 < y1 + 1: hh = np.vstack([hh, hh[-1:]])
        lat = (0.5 - (np.arange(y0, y1) + 0.5) / Ht) * math.pi
        dx = 2 * math.pi * self.R / Wt; dy = math.pi * self.R / Ht
        c = hh[1:-1]
        gx = (np.roll(c, -1, 1) - np.roll(c, 1, 1)) / (2 * dx * np.maximum(np.cos(lat), 0.02)[:, None])
        gy = (hh[:-2] - hh[2:]) / (2 * dy)
        n = np.dstack([-gx * self.s, -gy * self.s, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        return np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
def lin2srgb8(lin):
    lin = np.clip(lin, 0, 1); return np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055) * 255 + 0.5, 0, 255).astype(np.uint8)
def tintf(rgb):
    c = np.array(rgb, np.float32) / max(rgb)
    def f(band, y0, y1, Wt):
        g = srgb2lin(band.astype(np.float32) if band.ndim == 2 else band[..., 0].astype(np.float32))
        return lin2srgb8(g[..., None] * c[None, None, :])
    return f
def mean_lin(a8):
    s = a8[::max(1, a8.shape[0] // 256), ::max(1, a8.shape[1] // 512)].astype(np.float32)
    return float(srgb2lin(s).mean())

man = manifest()
def put(bid, layer, entry, **kw):
    b = man.setdefault(str(bid), {}); e = b.setdefault(layer, {})
    e['vt'] = entry; e.update({k: v for k, v in kw.items() if v is not None and k != 'credit'})
    e['lon0'] = kw.get('lon0', -180); e['east'] = kw.get('east', 1)
    e.pop('levels', None)                     # the single-map ladder (other conventions, low resolution) is retired
    if kw.get('credit'):
        if layer == 'albedo': b['credit'] = kw['credit']
        else: e['credit'] = kw['credit']
    save_manifest(man)
def pyramid(name, src, native_w, cap_key, bid, layer, nch=3, quality=82, fmt='c', **kw):
    q, top = vt.plan(native_w, CAP.get(cap_key))
    t = time.time(); out = VTO + '%s_%s/' % (bid, layer)
    if os.path.isdir(out):
        for f in os.listdir(out): os.remove(out + f)
    entry = vt.build(src, name, out, q, top, nch=nch, quality=quality, url_prefix='data/vt/%s_%s/' % (bid, layer), fmt=fmt, log=log)
    sz = vt.size_of(entry, out)
    log('%s %s: %d px wide (native %d), %d blocks, %.1f MB, %.0f s' % (name, layer, vt.C * q << top, native_w, len(entry['blocks']), sz / 1e6, time.time() - t))
    entry['mb'] = round(sz / 1e6, 1); entry['native'] = native_w
    put(bid, layer, entry, **kw)
    return entry
todo = set(sys.argv[1:])
def want(n): return not todo or n in todo

# ---------------- Mercury: MESSENGER MDIS MD3 colour basemap, muted toward true colour; relief from the USGS DEM
if want('mercury') and have('mercury_messenger_md3color_64ppd.tif'):
    im, lon0 = readtif(RAW + 'mercury_messenger_md3color_64ppd.tif'); log('mercury', im.shape, im.dtype, lon0)
    im = to_west180(im[..., :3], lon0); W = im.shape[1]
    lo, hi = np.percentile(im[::9, ::9].reshape(-1, 3).astype(np.float32), (0.2, 99.8), axis=0)
    def merc(band, y0, y1, Wt):
        a = (band.astype(np.float32) - lo) / (hi - lo)
        Y = 0.25 * a[..., 0] + 0.5 * a[..., 1] + 0.25 * a[..., 2]
        chroma = a / np.maximum(Y[..., None], 1e-3); chroma = 1 + (chroma - 1) * 0.22        # MD3 exaggerates colour: keep a fifth of it
        out = np.clip(Y[..., None] * chroma * np.array([1.0, 0.95, 0.87], np.float32), 0, 1)
        return (out * 255 + 0.5).astype(np.uint8)
    pyramid('mercury', Fn(vt.ArraySource(im), merc), W, 'mercury', 199, 'albedo', gray=False, mean=None, final=True,
            credit='NASA/JHUAPL/Carnegie MESSENGER MDIS MD3 colour basemap (USGS Astrogeology), colour muted to true colour; relief: MESSENGER USGS DEM')
    man['199']['albedo']['mean'] = 0.5; save_manifest(man)
    del im
    if have('mercury_messenger_dem_665m.tif'):
        h, l2 = readtif(RAW + 'mercury_messenger_dem_665m.tif'); h = to_west180(h.astype(np.float32), l2)
        h[~np.isfinite(h)] = 0; h[np.abs(h) > 2e4] = 0; log('mercury dem', h.shape)
        pyramid('mercury', Normals(h, 2439.4, 1.0), h.shape[1], 'mercury_n', 199, 'normal', fmt='d', quality=88)
        del h

# ---------------- Venus: Magellan (radar, false colour) for 'under the clouds', relief from the Magellan topography
if want('venus') and have('venus_magellan_c3mdir_color_4641m.tif'):
    im, lon0 = readtif(RAW + 'venus_magellan_c3mdir_color_4641m.tif'); im = to_west180(im[..., :3] if im.ndim == 3 else np.dstack([im] * 3), lon0)
    log('venus', im.shape, lon0)
    pyramid('venus', vt.ArraySource(im), im.shape[1], 'venus_r', 299, 'radar', credit='NASA/JPL Magellan SAR (USGS C3-MDIR colourised; radar, false colour). Visible light shows only the cloud deck.')
    if have('venus_magellan_topo_4641m.tif'):
        h, l2 = readtif(RAW + 'venus_magellan_topo_4641m.tif'); h = to_west180(h.astype(np.float32), l2); h[~np.isfinite(h)] = 0; h[np.abs(h) > 2e4] = 0
        pyramid('venus', Normals(h, 6051.8, 1.0), h.shape[1], 'venus_n', 299, 'radarnormal', fmt='d', quality=88)

# ---------------- Earth: Blue Marble NG (November) at 500 m, the ocean mask in its alpha; GEBCO relief; Black Marble lights;
# the clouds of 26 Nov 2026 from VIIRS (NOAA-20 and Suomi NPP, NASA GIBS)
if want('earth') and have(*['earth_bmng_200411_%s%d.jpg' % (c, r) for c in 'ABCD' for r in (1, 2)]):
    t = time.time(); parts = []
    for r in (1, 2):
        row = []
        for c in 'ABCD':
            im = cv2.imread(RAW + 'earth_bmng_200411_%s%d.jpg' % (c, r), cv2.IMREAD_REDUCED_COLOR_2); row.append(im[..., ::-1]); log('  bmng', c, r, im.shape)
        parts.append(np.hstack(row)); del row
    bm = np.vstack(parts); del parts; log('earth bmng', bm.shape, '%.0f s' % (time.time() - t))
    water = None
    if have('earth_gebco_bath_21600.jpg') and have('earth_gebco_elev_21600.jpg'):
        el = cv2.imread(RAW + 'earth_gebco_elev_21600.jpg', cv2.IMREAD_GRAYSCALE)
        water = vt.ArraySource(((el < 2).astype(np.uint8) * 255))
    def earth(band, y0, y1, Wt):
        if water is None: return band
        a = water.rows(y0, y1, Wt)                       # alpha = 1 - water/2: never 0, so no encoder drops the colour under it
        return np.dstack([band, (255 - (a.astype(np.uint16) * 127 + 127) // 255).astype(np.uint8)])
    pyramid('earth', Fn(vt.ArraySource(bm), earth), bm.shape[1], 'earth', 399, 'albedo', nch=4 if water is not None else 3, quality=80,
            credit='NASA Blue Marble Next Generation (November 2004, 500 m), VIIRS clouds of 26 Nov 2026 (NASA GIBS), Black Marble 2016, GEBCO relief', final=True)
    man['399']['albedo']['mean'] = 0.08; man['399']['albedo']['vt']['waterA'] = 2 if water is not None else 0; save_manifest(man)
    del bm
    if have('earth_gebco_elev_21600.jpg') and have('earth_gebco_bath_21600.jpg'):
        el = cv2.imread(RAW + 'earth_gebco_elev_21600.jpg', cv2.IMREAD_GRAYSCALE).astype(np.float32)
        h = el / 255 * 6400.0                                      # the BMNG elevation image spans 0..6400 m; oceans flat
        pyramid('earth', Normals(h, 6371.0, 1.4), h.shape[1], 'earth_n', 399, 'normal', fmt='d', quality=86)
        del el, h
    if have('earth_blackmarble_2016_3km.jpg'):
        nl = cv2.imread(RAW + 'earth_blackmarble_2016_3km.jpg')[..., ::-1]
        pyramid('earth', vt.ArraySource(nl), nl.shape[1], 'earth_l', 399, 'night', quality=80); del nl
    vi = [RAW + f for f in ('earth_viirs_noaa20_20261126.jpg', 'earth_viirs_snpp_20261126.jpg') if os.path.exists(RAW + f)]
    if vi:
        Wc, Hc = 8192, 4096
        base = cv2.resize(cv2.imread(RAW + 'earth_bmng_200411_21600.jpg')[..., ::-1], (Wc, Hc), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        acc = np.zeros((Hc, Wc), np.float32); cnt = np.zeros_like(acc)
        for f in vi:
            v = cv2.resize(cv2.imread(f)[..., ::-1].astype(np.float32) / 255, (Wc, Hc), interpolation=cv2.INTER_AREA)
            valid = v.max(axis=2) > 0.02; bright = v.mean(axis=2); sat = v.max(axis=2) - v.min(axis=2)
            c = np.clip((bright - base.mean(axis=2) * 1.1 - 0.04) / 0.45, 0, 1) * np.clip(1 - sat * 2.2, 0, 1)
            acc += np.where(valid, c, 0); cnt += valid
        cl = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
        small = cv2.resize(np.nan_to_num(cl, nan=0.0), (1024, 512), interpolation=cv2.INTER_AREA); wts = cv2.resize((cnt > 0).astype(np.float32), (1024, 512), interpolation=cv2.INTER_AREA)
        fillv = cv2.resize(np.clip(cv2.GaussianBlur(small, (0, 0), 12) / np.maximum(cv2.GaussianBlur(wts, (0, 0), 12), 1e-3), 0, 1), (Wc, Hc), interpolation=cv2.INTER_CUBIC)
        rng = np.random.default_rng(3); nz = cv2.resize(rng.random((256, 512)).astype(np.float32), (Wc, Hc), interpolation=cv2.INTER_CUBIC)
        cl = np.where(np.isnan(cl), np.clip(fillv * (0.6 + 0.8 * nz), 0, 1), cl)
        c8 = (np.clip(cl, 0, 1) * 255).astype(np.uint8)
        pyramid('earth', vt.ArraySource(np.dstack([c8] * 3)), Wc, 'earth_c', 399, 'clouds', fmt='d', quality=84)

# ---------------- Moon: Kaguya Terrain Camera mosaic (JAXA/SELENE), tinted with the Moon's colour; LOLA relief (LDEM_64)
if want('moon') and have('moon_kaguya_tc_ortho_64ppd.tif'):
    im, lon0 = readtif(RAW + 'moon_kaguya_tc_ortho_64ppd.tif'); log('moon tc', im.shape, im.dtype, lon0)
    g = im if im.ndim == 2 else im[..., 0]; g8 = to8(g, p=(0.5, 99.9)) if g.dtype != np.uint8 else g; del im, g
    g8 = to_west180(g8, lon0)
    man.setdefault('301', {}).setdefault('albedo', {})['mean'] = mean_lin(g8)
    pyramid('moon', Fn(vt.ArraySource(g8), tintf([1.0, 0.96, 0.90])), g8.shape[1], 'moon', 301, 'albedo', gray=False, final=True,
            credit='JAXA/SELENE (Kaguya) Terrain Camera mosaic (USGS Astrogeology); relief: NASA LRO LOLA LDEM_64')
    del g8
    ld = 'moon_lola_ldem_64.img' if have('moon_lola_ldem_64.img') else 'moon_lola_ldem_16.img' if have('moon_lola_ldem_16.img') else None
    if ld:
        ppd = 64 if '64' in ld else 16
        h = np.fromfile(RAW + ld, dtype='<i2').reshape(180 * ppd, 360 * ppd).astype(np.float32) * 0.5   # metres (0.5 m units), map 0..360 E
        h = np.roll(h, h.shape[1] // 2, axis=1)
        pyramid('moon', Normals(h, 1737.4, 1.0), h.shape[1], 'moon_n', 301, 'normal', fmt='d', quality=88); del h

# ---------------- Mars: Viking MDIM 2.1 colour mosaic (USGS); MOLA relief (MEGDR 32 ppd)
if want('mars') and have('mars_viking_color_925m.tif'):
    im, lon0 = readtif(RAW + 'mars_viking_color_925m.tif'); log('mars', im.shape, im.dtype, lon0)
    im = to_west180(im[..., :3], lon0)
    man.setdefault('499', {}).setdefault('albedo', {})['mean'] = mean_lin(im)
    pyramid('mars', vt.ArraySource(im), im.shape[1], 'mars', 499, 'albedo', final=True, credit='NASA/USGS Viking Orbiter colour mosaic (MDIM 2.1); relief: MGS MOLA MEGDR')
    del im
    if have('mars_mola_megt_32ppd.img'):
        h = np.fromfile(RAW + 'mars_mola_megt_32ppd.img', dtype='>i2').reshape(180 * 32, 360 * 32).astype(np.float32)
        h = np.roll(h, h.shape[1] // 2, axis=1)
        pyramid('mars', Normals(h, 3389.5, 1.0), h.shape[1], 'mars_n', 499, 'normal', fmt='d', quality=88); del h

# ---------------- giant planets: Hubble OPAL global maps (2025-2026), white-balanced to each planet's disc colour
OPAL = {599: ('opal_jupiter_2025a.tif', [0.84, 0.77, 0.66]), 699: ('opal_saturn_2026a.tif', [0.89, 0.81, 0.64]), 799: ('opal_uranus_2026a.tif', [0.68, 0.84, 0.86]), 899: ('opal_neptune_2026a.tif', [0.58, 0.75, 0.86])}
for bid, (f, col) in OPAL.items():
    if not want('giants') or not have(f): continue
    im = tifffile.imread(RAW + f); log(f, im.shape, im.dtype)
    a = im.astype(np.float32)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4): a = np.moveaxis(a, 0, -1)
    a = a[..., :3]; valid = np.all(np.isfinite(a), -1) & (a.max(-1) > 0)
    mean = np.array([np.median(a[..., k][valid]) for k in range(3)])
    a = a / mean * np.array(col) / max(col) * 0.62
    for k in range(3): a[..., k][~valid] = np.nan
    for y in range(a.shape[0]):
        if not np.isfinite(a[y]).any(): continue
        a[y][~np.isfinite(a[y]).all(-1)] = np.nanmean(a[y], axis=0)
    rows = np.where(np.isfinite(a).all(-1).any(-1))[0]
    if len(rows): a[:rows[0]] = np.nanmean(a[rows[0]], 0); a[rows[-1] + 1:] = np.nanmean(a[rows[-1]], 0)
    s8 = lin2srgb8(np.nan_to_num(a, nan=0.5))
    man.setdefault(str(bid), {}).setdefault('albedo', {})['east'] = -1
    pyramid(f.split('_')[1], vt.ArraySource(s8), s8.shape[1], 'giant', bid, 'albedo', quality=88, final=True, east=-1,
            credit='NASA/ESA/STScI Hubble OPAL global map (%s), white-balanced' % f.split('_')[2].replace('.tif', ''))

# ---------------- moons and dwarf planets: USGS global mosaics
MO = [(501, 'io', 'io_color_1km.tif', None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
      (502, 'europa', 'europa_500m.tif', [1.0, 0.93, 0.82], 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted to Europa\'s colour'),
      (503, 'ganymede', 'ganymede_color_1435m.tif', None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
      (504, 'callisto', 'callisto_1km.tif', [1.0, 0.92, 0.80], 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted'),
      (602, 'enceladus', 'enceladus_110m.tif', [0.98, 0.99, 1.0], 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
      (603, 'tethys', 'tethys_293m.tif', [1.0, 0.99, 0.97], 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
      (604, 'dione', 'dione_154m.tif', [1.0, 0.99, 0.97], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
      (605, 'rhea', 'rhea_417m.tif', [1.0, 0.98, 0.95], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
      (608, 'iapetus', 'iapetus_783m.tif', [1.0, 0.90, 0.75], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
      (606, 'titan', 'titan_iss_4km.tif', [1.0, 1.0, 1.0], 'NASA/JPL/SSI Cassini ISS 938 nm (near-infrared surface map, USGS)', 'ir'),
      (801, 'triton', 'triton_color_600m.tif', None, 'NASA/JPL Voyager 2 colour mosaic (USGS)'),
      (999, 'pluto', 'pluto_300m.tif', 'pluto', 'NASA/JHUAPL/SwRI New Horizons LORRI + MVIC mosaic (USGS), coloured from MVIC'),
      (901, 'charon', 'charon_300m.tif', 'charon', 'NASA/JHUAPL/SwRI New Horizons mosaic (USGS), coloured from MVIC'),
      (2000001, 'ceres', 'ceres_dawn_20ppd.tif', [1.0, 0.98, 0.95], 'NASA/JPL Dawn FC mosaic (DLR/USGS)'),
      (2000004, 'vesta', 'vesta_dawn_74ppd.tif', [1.0, 0.96, 0.90], 'NASA/JPL Dawn FC mosaic (USGS)'),
      (401, 'phobos', 'phobos_viking_40ppd.tif', [1.0, 0.94, 0.86], 'NASA Viking mosaic (DLR control, USGS)')]
N3 = '/home/claude/solar/git/n3d/Images and Textures/'
for row in MO:
    bid, name, f, col, credit = row[:5]; lay = row[5] if len(row) > 5 else 'albedo'
    if not (want(name) or want('moons')) or not have(f): continue
    im, lon0 = readtif(RAW + f); log(name, im.shape, im.dtype, lon0)
    if im.ndim == 3 and im.shape[2] >= 3 and col is None:
        a8 = im[..., :3] if im.dtype == np.uint8 else to8(im[..., :3], p=(0.1, 99.9))
        a8 = to_west180(a8, lon0); src = vt.ArraySource(a8); mean = mean_lin(a8)
    else:
        g = im if im.ndim == 2 else im[..., 0]
        g8 = to8(g, p=(0.3, 99.8)) if g.dtype != np.uint8 else g
        g8 = to_west180(g8, lon0); mean = mean_lin(g8)
        if isinstance(col, str):                      # detail from the mosaic, colour from New Horizons' MVIC (low resolution)
            ref = cv2.imread(N3 + ('Pluto/Pluto.jpg' if col == 'pluto' else 'Pluto - Charon/Pluto - Charon.jpg'))[..., ::-1].astype(np.float32)
            refsrc = vt.ArraySource(cv2.GaussianBlur(ref, (0, 0), 1.5).astype(np.uint8))
            def pan(band, y0, y1, Wt, refsrc=refsrc):
                r = refsrc.rows(y0, y1, Wt).astype(np.float32); rY = r.mean(-1, keepdims=True) + 1
                return lin2srgb8(srgb2lin(band.astype(np.float32))[..., None] * (r / rY))
            src = Fn(vt.ArraySource(g8), pan)
        else: src = Fn(vt.ArraySource(g8), tintf(col))
        a8 = g8
    man.setdefault(str(bid), {}).setdefault(lay, {})['mean'] = mean
    pyramid(name, src, a8.shape[1], name, bid, lay, final=True, credit=credit)
    if lay != 'albedo': man[str(bid)][lay]['credit'] = credit
    if lay == 'albedo': man[str(bid)]['credit'] = credit
    save_manifest(man); del im, a8

# ---------------- the sky: ESA Gaia EDR3 'colour of the sky' (Galactic coordinates, plate carree)
if want('sky') and have('gaia_edr3_sky_16k.png'):
    im = cv2.imread(RAW + 'gaia_edr3_sky_16k.png')[..., ::-1]; log('gaia', im.shape)
    pyramid('sky', vt.ArraySource(im), im.shape[1], 'sky', 'sky', 'milkyway', quality=84, lon0=0)
    man['sky']['milkyway']['gain'] = 6e-9; man['sky']['credit'] = 'ESA/Gaia/DPAC, EDR3 (CC BY-SA 3.0 IGO)'
save_manifest(man)
open('/home/claude/solar/prep/maps_vt.log', 'a').write('\n'.join(LOG) + '\n')
log('done')
