"""Full-resolution mission maps (fetched to the user's Mac through the browser, staged here) -> tile pyramids + manifest.
usage: worlds_vt.py name [name ...]   (moon_n mars mercury venus io europa ganymede callisto enceladus tethys dione rhea
                                       triton pluto charon vesta phobos)"""
import sys
sys.path.insert(0, '/home/claude/solar/prep')
from vtlib import *

todo = set(sys.argv[1:])
def want(n): return n in todo or 'all' in todo

def zero_mask(im):
    """never-imaged pixels: exactly 0 in every channel, in patches (isolated black pixels are kept)"""
    z = (im == 0) if im.ndim == 2 else (im[..., :3] == 0).all(axis=2)
    if not z.any(): return z
    z = cv2.morphologyEx(z.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return cv2.dilate(z, np.ones((5, 5), np.uint8)).astype(bool)

def lum_lin(rgb8):
    l = srgb2lin(rgb8.astype(np.float32)); return l, (0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2])

def recolour(rgb8, target, keep=1.0):
    """scale the channels so the map's mean colour is `target` (its variations kept, times `keep`); in linear light"""
    out = np.empty_like(rgb8); t = np.array(target, np.float32) / max(target)
    s = rgb8[::9, ::9].astype(np.float32); ls = srgb2lin(s).reshape(-1, 3)
    m = ls.mean(0); ml = 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]
    gain = t / (m / ml) / (0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2])
    for y0 in range(0, rgb8.shape[0], 1024):
        l, L = lum_lin(rgb8[y0:y0 + 1024]); C = l / np.maximum(L[..., None], 1e-5)
        Cg = C * gain[None, None, :]; Cm = (t / (0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2]))[None, None, :]
        out[y0:y0 + 1024] = lin2srgb8(L[..., None] * (Cm + keep * (Cg - Cm)))
    return out

def albedo(bid, name, f, cap, credit, tint=None, colour=None, keep=1.0, layer='albedo', note=None, quality=84):
    im, lon0, nod = readtif(RAW + f); log(name, im.shape, im.dtype, 'lon0 %.3f' % (lon0 if lon0 is not None else float('nan')))
    if im.dtype != np.uint8: im = to8(im)
    if im.ndim == 3: im = np.ascontiguousarray(im[..., :3])
    m = zero_mask(im); frac = float(m.mean())
    if frac > 1e-4:
        log('  %s: %.1f%% never imaged -> filled smoothly' % (name, 100 * frac)); im = fill_nodata(im, m)
    del m
    if im.ndim == 3 and colour is not None: im = recolour(im, colour, keep)
    im = to_west180(im, lon0)
    if im.ndim == 2:
        mean = mean_lin(im)
        src = Fn(vt.ArraySource(im), tintf(tint)) if tint else vt.ArraySource(np.dstack([im] * 3))
        preview(name, im)
    else:
        mean = mean_lin(im); src = vt.ArraySource(im); preview(name, im)
    kw = dict(gray=False, mean=mean, credit=credit)
    if note: kw['note'] = note
    e = pyramid(name, src, im.shape[1], cap, bid, layer, quality=quality, **kw)
    if note: man[str(bid)]['note'] = note; save_manifest(man)
    return frac

def normals(bid, name, h, R_km, cap, credit, strength=1.0):
    log(name, 'elevation', h.shape, h.dtype, 'range', float(np.nanmin(h[::9, ::9])), float(np.nanmax(h[::9, ::9])))
    pyramid(name, Normals(h, R_km, strength), h.shape[1], cap, bid, 'normal', fmt='d', quality=88, credit=credit)

N3 = '/home/claude/solar/git/n3d/Images and Textures/'

# ---------------------------------------------------------------- the Moon: relief from LRO's laser altimeter
if want('moon_n') and have('moon_lola_ldem_64.img'):
    h = np.roll(np.fromfile(RAW + 'moon_lola_ldem_64.img', dtype='<i2').reshape(11520, 23040), 11520, axis=1).astype(np.float32)
    h *= 0.5                                         # the file runs 0..360 E, in half metres
    normals(301, 'moon', h, 1737.4, 15872, 'NASA/GSFC LRO LOLA LDEM_64 (118 m vertical precision, 473 m grid)'); del h

# ---------------------------------------------------------------- Mars: Viking colour + MOLA relief
if want('mars') and have('mars_viking_color_925m.tif'):
    albedo(499, 'mars', 'mars_viking_color_925m.tif', 23808, 'NASA/JPL/USGS Viking Orbiter MDIM 2.1 colour mosaic (925 m), its colours scaled to Mars\'s measured colour; relief from MGS MOLA',
           colour=[0.72, 0.48, 0.32], keep=0.6)
    man['499']['albedo']['final'] = True; save_manifest(man)
if want('mars') and have('mars_mola_megdr_32ppd.img'):
    h = np.roll(np.fromfile(RAW + 'mars_mola_megdr_32ppd.img', dtype='>i2').reshape(5760, 11520), 5760, axis=1).astype(np.float32)
    normals(499, 'mars', h, 3396.19, 11904, 'NASA/GSFC MGS MOLA MEGDR, 32 pixels per degree'); del h

# ---------------------------------------------------------------- Mercury: MESSENGER colour (toned to its true colour) + USGS DEM
if want('mercury') and have('mercury_messenger_md3color_64ppd.tif'):
    albedo(199, 'mercury', 'mercury_messenger_md3color_64ppd.tif', 23808,
           'NASA/JHUAPL/CIW MESSENGER MDIS global colour mosaic (USGS), its enhanced colour toned down to Mercury\'s true colour; relief from the USGS MESSENGER DEM',
           colour=[0.55, 0.52, 0.48], keep=0.3)
if want('mercury') and have('mercury_messenger_dem_665m.tif'):
    h, lon0, nod = readtif(RAW + 'mercury_messenger_dem_665m.tif'); h = h.astype(np.float32)
    if nod is not None: h[h == nod] = np.nan
    if np.isnan(h).any(): h = np.where(np.isnan(h), np.nanmedian(h[::9, ::9]), h)
    h = to_west180(h, lon0)
    normals(199, 'mercury', h, 2439.4, 15872, 'USGS MESSENGER global DEM (665 m)'); del h

# ---------------------------------------------------------------- Venus: Magellan radar (the "under the clouds" view)
if want('venus') and have('venus_magellan_c3mdir.tif'):
    albedo(299, 'venus', 'venus_magellan_c3mdir.tif', 7936, 'NASA/JPL Magellan C3-MDIR radar mosaic (USGS); radar brightness in false colour', layer='radar')

# ---------------------------------------------------------------- moons and small worlds
MO = [(501, 'io', 'io_color_1km.tif', 11904, None, None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
      (502, 'europa', 'europa_500m.tif', 15872, [1.0, 0.93, 0.82], None, 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted to Europa\'s colour'),
      (503, 'ganymede', 'ganymede_color_1435m.tif', 11904, None, None, 'NASA/JPL Galileo SSI + Voyager colour mosaic (USGS)'),
      (504, 'callisto', 'callisto_1km.tif', 15872, [1.0, 0.92, 0.80], None, 'NASA/JPL Galileo SSI + Voyager mosaic (USGS), tinted to Callisto\'s colour'),
      (602, 'enceladus', 'enceladus_110m.tif', 15872, [0.98, 0.99, 1.0], None, 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
      (603, 'tethys', 'tethys_293m.tif', 11904, [1.0, 0.99, 0.97], None, 'NASA/JPL/SSI Cassini ISS mosaic (USGS)'),
      (604, 'dione', 'dione_154m.tif', 15872, [1.0, 0.99, 0.97], None, 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
      (605, 'rhea', 'rhea_417m.tif', 11904, [1.0, 0.98, 0.95], None, 'NASA/JPL/SSI Cassini + Voyager mosaic (USGS)'),
      (801, 'triton', 'triton_color_600m.tif', 15872, None, [1.0, 0.94, 0.90], 'NASA/JPL Voyager 2 colour mosaic (USGS), colour balanced to Triton\'s'),
      (999, 'pluto', 'pluto_300m.tif', 15872, [1.0, 0.86, 0.70], None, 'NASA/JHUAPL/SwRI New Horizons LORRI + MVIC mosaic (USGS)'),
      (901, 'charon', 'charon_300m.tif', 11904, [1.0, 0.97, 0.93], None, 'NASA/JHUAPL/SwRI New Horizons LORRI mosaic (USGS)'),
      (2000004, 'vesta', 'vesta_dawn_74ppd.tif', 15872, [1.0, 0.96, 0.90], None, 'NASA/JPL Dawn FC HAMO mosaic (USGS)'),
      (401, 'phobos', 'phobos_viking_40ppd.tif', 7936, [1.0, 0.94, 0.86], None, 'NASA Viking mosaic (DLR control, USGS)')]
UNSEEN = {'pluto': 'The south, in polar night when New Horizons flew past in 2015, was never imaged and is shown smooth.',
          'charon': 'The south, in polar night when New Horizons flew past in 2015, was never imaged and is shown smooth.',
          'triton': 'The north, in darkness when Voyager 2 flew past in 1989, was never imaged and is shown smooth.',
          'vesta': 'The far north, in darkness while Dawn orbited, was never imaged and is shown smooth.'}
for bid, name, f, cap, tint, colour, credit in MO:
    if not want(name) or not have(f): continue
    # Voyager's colour for Triton comes from filter composites with colour fringes at the edges of coverage: its
    # variations are kept at 35% around Triton's measured colour
    albedo(bid, name, f, cap, credit, tint=tint, colour=colour, keep={'triton': 0.35}.get(name, 1.0), note=UNSEEN.get(name))
    if name == 'vesta':                               # drawn as Dawn's shape model, which takes one texture: write it too
        prev = cv2.imread('/home/claude/solar/data/previews/vesta.jpg')
        im, lon0, nod = readtif(RAW + f); m = zero_mask(im)
        if m.any(): im = fill_nodata(im, m)
        im = to_west180(im, lon0); im = cv2.resize(im, (4096, 2048), interpolation=cv2.INTER_AREA)
        im = tintf(tint)(im, 0, 2048, 4096)[..., ::-1]
        fn = '/home/claude/solar/out/data/tex/2000004_albedo_4096.webp'; cv2.imwrite(fn, im, [cv2.IMWRITE_WEBP_QUALITY, 86])
        man['2000004']['albedo']['levels'] = [{'url': 'data/tex/2000004_albedo_4096.webp', 'w': 4096, 'kb': os.path.getsize(fn) // 1024}]
        save_manifest(man); log('vesta: single 4096 texture for the shape model')
log('done')
