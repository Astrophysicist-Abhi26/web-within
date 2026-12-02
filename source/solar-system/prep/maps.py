"""Mission mosaics -> web textures (WebP ladders 1k..8k), normal maps from elevation models, and the manifest.
Run with the names of the bodies to process (default: all whose raw files are present in data/raw).
Longitude of each map's left edge comes from its GeoTIFF tags (ModelTiepoint, ModelPixelScale) when present."""
import sys, os, json, math, numpy as np, cv2, tifffile
sys.path.insert(0, '/home/claude/solar/prep')
from texlib import *
cv2.setNumThreads(2)
RAW = '/home/claude/solar/data/raw/'
def have(*f): return all(os.path.exists(RAW + x) for x in f)
def readtif(path):
    """image array (H, W[, C]) and the longitude of the left edge (deg, east-positive) when georeferenced"""
    lon0 = None
    try:
        with tifffile.TiffFile(path) as t:
            pg = t.pages[0]; tg = pg.tags
            if 33550 in tg and 33922 in tg:
                sx = tg[33550].value[0]; tp = tg[33922].value; x0 = tp[3]
                W = pg.shape[1]; R = W * sx / (2 * math.pi)            # sphere radius implied by a 360-degree map
                lon0 = round(math.degrees(x0 / R), 3) if R > 0 else None
    except Exception as e: print('  tags:', e)
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None: im = tifffile.imread(path)
    elif im.ndim == 3: im = im[..., ::-1] if im.shape[2] == 3 else im[..., [2, 1, 0, 3]]
    return im, lon0
def to8(a, lo=None, hi=None, p=(0.05, 99.95)):
    a = a.astype(np.float32)
    if lo is None: lo, hi = np.percentile(a[np.isfinite(a)], p)
    return np.clip((a - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)
def fit(im, W, H, interp=cv2.INTER_AREA): return cv2.resize(im, (W, H), interpolation=interp)
def normal_map(h, R_km, scale_m=1.0, strength=1.0, W=8192):
    """h: heights (metres) on an equirectangular grid; returns RGB8 tangent-space normals (east, north, up)"""
    H0, W0 = h.shape; Hn = W // 2
    hh = fit(h.astype(np.float32), W, Hn) * scale_m
    lat = (0.5 - (np.arange(Hn) + 0.5) / Hn) * math.pi
    dx = 2 * math.pi * R_km * 1000 / W; dy = math.pi * R_km * 1000 / Hn
    gx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) / (2 * dx * np.maximum(np.cos(lat), 0.02)[:, None])
    gy = (np.vstack([hh[:1], hh[:-1]]) - np.vstack([hh[1:], hh[-1:]])) / (2 * dy)
    n = np.dstack([-gx * strength, -gy * strength, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
def tint(gray8, rgb):            # grey mosaic x a measured colour (applied in linear light)
    g = srgb2lin(gray8.astype(np.float32)); c = np.array(rgb, np.float32) / max(rgb)
    lin = g[..., None] * c[None, None, :]
    return np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055) * 255, 0, 255).astype(np.uint8)
man = manifest()
todo = set(sys.argv[1:])
def want(n): return not todo or n in todo
LAD = (1024, 2048, 4096, 8192)

# ---------------- Sun: SDO/HMI flattened continuum intensitygram of today
if want('sun') and have('sun_sdo_hmi_flat_4096.jpg'):
    im = cv2.imread(RAW + 'sun_sdo_hmi_flat_4096.jpg', cv2.IMREAD_GRAYSCALE)
    im[:110] = np.median(im[1900:2200, 1900:2200]) if False else im[:110]
    # the disc fills the image less the margins; find it, crop to the disc's square
    m = im > 40; ys, xs = np.nonzero(m); cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2; r = ((ys.max() - ys.min()) + (xs.max() - xs.min())) / 4
    crop = im[int(cy - r):int(cy + r), int(cx - r):int(cx + r)]; crop = fit(crop, 2048, 2048)
    cv2.imwrite(OUT + '/tex/sun_hmi.webp', crop, [cv2.IMWRITE_WEBP_QUALITY, 92])
    ms = os.path.getmtime(RAW + 'sun_sdo_hmi_flat_4096.jpg') * 1000
    man['sun'] = dict(url='data/tex/sun_hmi.webp', ms=ms, credit='NASA SDO/HMI flattened continuum intensitygram')
    print('sun disc r=%.0f px' % r)

# ---------------- Mercury: MESSENGER MDIS 3-colour basemap (USGS), muted to true colour; USGS DEM for relief
if want('mercury') and have('mercury_messenger_md3color_64ppd.tif'):
    im, lon0 = readtif(RAW + 'mercury_messenger_md3color_64ppd.tif'); print('mercury', im.shape, im.dtype, lon0)
    im = fit(im, 8192, 4096).astype(np.float32)
    Y = 0.25 * im[..., 0] + 0.5 * im[..., 1] + 0.25 * im[..., 2]
    chroma = im / np.maximum(Y[..., None], 1); chroma = 1 + (chroma - 1) * 0.22
    out = np.clip(Y[..., None] * chroma * np.array([1.0, 0.95, 0.87]), 0, 255)
    out = to8(out, *np.percentile(out, (0.2, 99.8)))
    add_layer(man, 199, 'albedo', out, lon0=lon0 if lon0 is not None else -180, widths=LAD, credit='NASA/JHUAPL/Carnegie MESSENGER MDIS basemap (USGS Astrogeology), colour muted to true colour')
    if have('mercury_messenger_dem_665m.tif'):
        h, l2 = readtif(RAW + 'mercury_messenger_dem_665m.tif'); h = h.astype(np.float32); h[~np.isfinite(h)] = 0; h[np.abs(h) > 2e4] = 0
        nm = normal_map(h, 2439.4, 1.0, 1.0); add_layer(man, 199, 'normal', nm, lon0=l2 if l2 is not None else -180, widths=(2048, 4096, 8192), q=90)

# ---------------- Venus: the cloud tops are what the eye sees; Magellan radar kept as the 'surface' layer (false colour)
if want('venus') and have('venus_magellan_c3mdir_color_4641m.tif'):
    im, lon0 = readtif(RAW + 'venus_magellan_c3mdir_color_4641m.tif'); print('venus', im.shape, im.dtype, lon0)
    add_layer(man, 299, 'radar', fit(im[..., :3] if im.ndim == 3 else im, 8192, 4096), lon0=lon0 if lon0 is not None else -180, widths=(2048, 4096, 8192),
              credit='NASA/JPL Magellan SAR (USGS C3-MDIR colourised; radar, false colour). Visible light shows only the cloud deck.')

# ---------------- Earth: Blue Marble NG (November), VIIRS clouds of 26 Nov 2026, Black Marble lights, GEBCO relief and the water mask
if want('earth') and have('earth_bmng_200411_21600.jpg'):
    bm = cv2.imread(RAW + 'earth_bmng_200411_21600.jpg')[..., ::-1]; print('earth bmng', bm.shape)
    add_layer(man, 399, 'albedo', fit(bm, 8192, 4096), lon0=-180, widths=LAD, credit='NASA Blue Marble Next Generation (November), VIIRS clouds of 26 Nov 2026 (NASA GIBS), Black Marble 2016, GEBCO relief')
    man['399']['albedo']['mean'] = 0.08
    if have('earth_gebco_elev_21600.jpg'):
        el = cv2.imread(RAW + 'earth_gebco_elev_21600.jpg', cv2.IMREAD_GRAYSCALE)
        water = (el < 2).astype(np.uint8) * 255; water = fit(water, 8192, 4096, cv2.INTER_LINEAR)
        add_layer(man, 399, 'water', water, lon0=-180, gray=True, widths=(2048, 4096, 8192), q=85)
        h = fit(el, 8192, 4096, cv2.INTER_LINEAR).astype(np.float32) / 255 * 6400.0     # BMNG/GEBCO elevation scaled 0..6400 m
        add_layer(man, 399, 'normal', normal_map(h, 6371.0, 1.0, 1.6), lon0=-180, widths=(2048, 4096, 8192), q=90)
    if have('earth_blackmarble_2016_3km.jpg'):
        nl = cv2.imread(RAW + 'earth_blackmarble_2016_3km.jpg')[..., ::-1]
        add_layer(man, 399, 'night', fit(nl, 8192, 4096), lon0=-180, widths=(2048, 4096, 8192), q=85)
    vi = [RAW + f for f in ('earth_viirs_noaa20_20261126.jpg', 'earth_viirs_snpp_20261126.jpg') if os.path.exists(RAW + f)]
    if vi:
        base = fit(bm, 8192, 4096).astype(np.float32) / 255
        acc = np.zeros((4096, 8192), np.float32); cnt = np.zeros_like(acc)
        for f in vi:
            v = cv2.imread(f)[..., ::-1].astype(np.float32) / 255; v = fit(v, 8192, 4096)
            valid = v.max(axis=2) > 0.02
            bright = v.mean(axis=2); sat = v.max(axis=2) - v.min(axis=2)
            c = np.clip((bright - base.mean(axis=2) * 1.1 - 0.04) / 0.45, 0, 1) * np.clip(1 - sat * 2.2, 0, 1)
            acc += np.where(valid, c, 0); cnt += valid
        cl = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
        # where neither satellite saw (polar night, gaps): a smooth fill from the surroundings
        small = cv2.resize(np.nan_to_num(cl, nan=0.0), (1024, 512), interpolation=cv2.INTER_AREA); wts = cv2.resize((cnt > 0).astype(np.float32), (1024, 512), interpolation=cv2.INTER_AREA)
        fillv = cv2.GaussianBlur(small, (0, 0), 12) / np.maximum(cv2.GaussianBlur(wts, (0, 0), 12), 1e-3)
        fillv = cv2.resize(np.clip(fillv, 0, 1), (8192, 4096), interpolation=cv2.INTER_CUBIC)
        rng = np.random.default_rng(3); nz = cv2.resize(rng.random((256, 512)).astype(np.float32), (8192, 4096), interpolation=cv2.INTER_CUBIC)
        cl = np.where(np.isnan(cl), np.clip(fillv * (0.6 + 0.8 * nz), 0, 1), cl)
        add_layer(man, 399, 'clouds', (np.clip(cl, 0, 1) * 255).astype(np.uint8), lon0=-180, gray=True, widths=(2048, 4096, 8192), q=86)

# ---------------- Moon: Kaguya Terrain Camera (JAXA) mosaic, LOLA relief (LDEM_64 / LDEM_16)
if want('moon') and have('moon_kaguya_tc_ortho_64ppd.tif'):
    im, lon0 = readtif(RAW + 'moon_kaguya_tc_ortho_64ppd.tif'); print('moon tc', im.shape, im.dtype, lon0)
    g = to8(fit(im if im.ndim == 2 else im[..., 0], 8192, 4096), p=(0.5, 99.9))
    add_layer(man, 301, 'albedo', tint(g, [1.0, 0.96, 0.90]), lon0=lon0 if lon0 is not None else -180, widths=LAD,
              credit='JAXA/SELENE (Kaguya) Terrain Camera mosaic (USGS Astrogeology); relief: NASA LRO LOLA LDEM_64')
    ld = 'moon_lola_ldem_64.img' if have('moon_lola_ldem_64.img') else 'moon_lola_ldem_16.img' if have('moon_lola_ldem_16.img') else None
    if ld:
        ppd = 64 if '64' in ld else 16
        h = np.fromfile(RAW + ld, dtype='<i2').reshape(180 * ppd, 360 * ppd).astype(np.float32) * 0.5      # metres, LOLA GDR: 0.5 m units, map 0..360E
        h = np.roll(h, h.shape[1] // 2, axis=1)                                                         # -> -180..180
        add_layer(man, 301, 'normal', normal_map(h, 1737.4, 1.0, 1.0), lon0=-180, widths=(2048, 4096, 8192), q=90)

# ---------------- Mars: Viking colour mosaic (USGS), MOLA relief (MEGDR 32 ppd)
if want('mars') and have('mars_viking_color_925m.tif'):
    im, lon0 = readtif(RAW + 'mars_viking_color_925m.tif'); print('mars', im.shape, im.dtype, lon0)
    add_layer(man, 499, 'albedo', fit(im[..., :3], 8192, 4096), lon0=lon0 if lon0 is not None else -180, widths=LAD,
              credit='NASA/USGS Viking Orbiter colour mosaic (MDIM 2.1); relief: MGS MOLA MEGDR')
    if have('mars_mola_megt_32ppd.img'):
        h = np.fromfile(RAW + 'mars_mola_megt_32ppd.img', dtype='>i2').reshape(180 * 32, 360 * 32).astype(np.float32)   # metres, 0..360E
        h = np.roll(h, h.shape[1] // 2, axis=1)
        add_layer(man, 499, 'normal', normal_map(h, 3389.5, 1.0, 1.0), lon0=-180, widths=(2048, 4096, 8192), q=90)

# ---------------- Giant planets: Hubble OPAL global maps (2025-2026), white-balanced to each planet's disc colour
OPAL = {599: ('opal_jupiter_2025a.tif', [0.84, 0.77, 0.66]), 699: ('opal_saturn_2026a.tif', [0.89, 0.81, 0.64]), 799: ('opal_uranus_2026a.tif', [0.68, 0.84, 0.86]), 899: ('opal_neptune_2026a.tif', [0.58, 0.75, 0.86])}
for bid, (f, col) in OPAL.items():
    if not want('giants') or not have(f): continue
    im = tifffile.imread(RAW + f); print(f, im.shape, im.dtype)
    a = im.astype(np.float32)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4): a = np.moveaxis(a, 0, -1)
    a = a[..., :3]; valid = np.all(np.isfinite(a), -1) & (a.max(-1) > 0)
    mean = np.array([np.median(a[..., k][valid]) for k in range(3)])
    a = a / mean * np.array(col) / max(col) * 0.62                         # balance to the disc colour
    for k in range(3): a[..., k][~valid] = np.nan
    # fill polar regions not covered with the mean of the highest covered latitudes
    for y in range(a.shape[0]):
        if not np.isfinite(a[y]).any(): continue
        a[y][~np.isfinite(a[y]).all(-1)] = np.nanmean(a[y], axis=0)
    rows = np.where(np.isfinite(a).all(-1).any(-1))[0]
    if len(rows): a[:rows[0]] = np.nanmean(a[rows[0]], 0); a[rows[-1] + 1:] = np.nanmean(a[rows[-1]], 0)
    a = np.nan_to_num(a, nan=0.5)
    lin = np.clip(a, 0, 1); s8 = np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055) * 255, 0, 255).astype(np.uint8)
    W = s8.shape[1]
    add_layer(man, bid, 'albedo', s8, lon0=-180, east=-1, widths=(1024, 2048, 4096), q=90, credit='NASA/ESA/STScI Hubble OPAL global map (%s), white-balanced' % f.split('_')[2].replace('.tif', ''))
    man[str(bid)]['albedo']['final'] = True

# ---------------- Moons and dwarf planets from USGS global mosaics
MO = [  # body, file, width, colour (grey maps) or None (colour maps), credit
    (501, 'io_color_1km.tif', 8192, None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
    (502, 'europa_500m.tif', 8192, [1.0, 0.93, 0.82], 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted to Europa\'s colour'),
    (503, 'ganymede_color_1435m.tif', 8192, None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
    (504, 'callisto_1km.tif', 8192, [1.0, 0.92, 0.80], 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted'),
    (602, 'enceladus_110m.tif', 4096, [0.98, 0.99, 1.0], 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
    (603, 'tethys_293m.tif', 4096, [1.0, 0.99, 0.97], 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
    (604, 'dione_154m.tif', 4096, [1.0, 0.99, 0.97], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
    (605, 'rhea_417m.tif', 4096, [1.0, 0.98, 0.95], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
    (608, 'iapetus_783m.tif', 4096, [1.0, 0.90, 0.75], 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
    (606, 'titan_iss_4km.tif', 2048, [1.0, 1.0, 1.0], 'NASA/JPL/SSI Cassini ISS 938 nm (near-infrared surface map, USGS)', 'ir'),
    (801, 'triton_color_600m.tif', 8192, None, 'NASA/JPL Voyager 2 colour mosaic (USGS)'),
    (999, 'pluto_300m.tif', 8192, 'pluto', 'NASA/JHUAPL/SwRI New Horizons LORRI+MVIC mosaic (USGS), coloured from MVIC'),
    (901, 'charon_300m.tif', 4096, 'charon', 'NASA/JHUAPL/SwRI New Horizons mosaic (USGS), coloured from MVIC'),
    (2000001, 'ceres_dawn_20ppd.tif', 4096, [1.0, 0.98, 0.95], 'NASA/JPL Dawn FC mosaic (DLR/USGS)'),
    (2000004, 'vesta_dawn_74ppd.tif', 4096, [1.0, 0.96, 0.90], 'NASA/JPL Dawn FC mosaic (USGS)'),
    (401, 'phobos_viking_40ppd.tif', 4096, [1.0, 0.94, 0.86], 'NASA Viking mosaic (DLR control, USGS)'),
]
N3 = '/home/claude/solar/git/n3d/Images and Textures/'
for row in MO:
    bid, f, W, col, credit = row[:5]; lay = row[5] if len(row) > 5 else 'albedo'
    if not want(str(bid)) and not want('moons'): continue
    if not have(f): continue
    im, lon0 = readtif(RAW + f); print(bid, f, im.shape, im.dtype, lon0)
    if im.ndim == 3 and im.shape[2] >= 3 and col is None: out = fit(im[..., :3], W, W // 2)
    else:
        g = im if im.ndim == 2 else im[..., 0]
        g8 = to8(fit(g, W, W // 2), p=(0.3, 99.8)) if g.dtype != np.uint8 else fit(g, W, W // 2)
        if isinstance(col, str):              # colour from the low-resolution New Horizons colour map, detail from the mosaic
            ref = cv2.imread(N3 + ('Pluto/Pluto.jpg' if col == 'pluto' else 'Pluto - Charon/Pluto - Charon.jpg'))[..., ::-1].astype(np.float32)
            ref = fit(ref, W, W // 2, cv2.INTER_CUBIC); refY = ref.mean(-1, keepdims=True) + 1
            lin = srgb2lin(g8.astype(np.float32))[..., None] * (ref / refY)
            out = np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, None), 1 / 2.4) - 0.055) * 255, 0, 255).astype(np.uint8)
        else: out = tint(g8, col)
    add_layer(man, bid, lay, out, lon0=lon0 if lon0 is not None else -180, widths=tuple(w for w in LAD if w <= W), credit=credit if lay == 'albedo' else None)
    man[str(bid)][lay]['final'] = True
    if lay != 'albedo': man[str(bid)][lay]['credit'] = credit

# ---------------- the sky: ESA Gaia EDR3 'colour of the sky' (Galactic coordinates, plate carree)
if want('sky') and have('gaia_edr3_sky_16k.png'):
    im = cv2.imread(RAW + 'gaia_edr3_sky_16k.png')[..., ::-1]; print('gaia', im.shape)
    d = add_layer(man, 'sky', 'milkyway', fit(im, 8192, 4096), lon0=0, widths=(2048, 4096, 8192), q=88)
    man['sky']['milkyway']['gain'] = 6e-9; man['sky']['credit'] = 'ESA/Gaia/DPAC, EDR3 (CC BY-SA 3.0 IGO)'
save_manifest(man); print('manifest saved')
