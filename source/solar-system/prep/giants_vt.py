"""The giant planets from Hubble's OPAL programme (Outer Planet Atmospheres Legacy, STScI): the latest global maps.
OPAL maps are planetographic in latitude (10 px/deg for Jupiter), System III longitude, left edge = 0 W with west longitude
decreasing to the right (east longitude increasing). The page's shader looks maps up by planetocentric latitude, so the
rows are remapped: tan(lat_c) = (b/a)^2 tan(lat_g)."""
import sys
sys.path.insert(0, '/home/claude/solar/prep')
from vtlib import *

def pg2pc(img, ba):
    H, W = img.shape[:2]
    lat_c = 90 - (np.arange(H) + 0.5) * 180 / H
    lat_g = np.degrees(np.arctan(np.tan(np.radians(lat_c)) / (ba * ba)))
    sy = ((90 - lat_g) / 180 * H - 0.5).astype(np.float32)
    my = np.repeat(sy[:, None], W, 1); mx = np.repeat(np.arange(W, dtype=np.float32)[None, :], H, 0)
    return cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

def zonal_fill(img, extra_mask=None, feather=0):
    """never-observed parts (outside Hubble's view, behind the rings, the colour fringes at a map's edge) filled with the
    mean colour of their own latitude, or interpolated in latitude where a whole row is missing: these atmospheres are
    banded, so this is the least invented fill"""
    f = img.astype(np.float32); lum = f.mean(axis=2); sat = (f.max(axis=2) - f.min(axis=2)) / np.maximum(f.max(axis=2), 1)
    dark = lum < 0.25 * np.median(lum[lum > 5])
    near = cv2.dilate(dark.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)
    mask = dark | (near & (sat > 0.3))
    if extra_mask is not None: mask |= extra_mask
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    H, W = mask.shape; rowc = np.full((H, 3), np.nan, np.float32)
    for y in range(H):
        v = ~mask[y]
        if v.mean() > 0.05: rowc[y] = np.median(f[y][v], axis=0)
    ok = ~np.isnan(rowc[:, 0])
    for c in range(3): rowc[:, c] = np.interp(np.arange(H), np.where(ok)[0], rowc[ok, c])
    fill = np.repeat(rowc[:, None, :], W, 1)
    w = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3)[..., None]
    w = np.maximum(w, mask[..., None].astype(np.float32))
    if feather > 0:                                   # a wide, smooth hand-over into what was observed
        d = cv2.distanceTransform((~mask).astype(np.uint8), cv2.DIST_L2, 5)
        w = np.maximum(w, np.clip(1 - d / feather, 0, 1)[..., None] ** 2)
    log('  %.1f%% of the map unobserved, filled by latitude' % (100 * mask.mean()))
    return np.clip(f * (1 - w) + fill * w + 0.5, 0, 255).astype(np.uint8)

def decal(img, thr=7.0, max_area=4000):
    """moons and their shadows caught in the map (Hubble saw them in transit; a moon moving between the filter exposures
    leaves a rainbow streak): compact spots far from their latitude's typical colour, filled from either side along the
    same latitude (these atmospheres are banded, so the row is the right neighbourhood)"""
    f = img.astype(np.float32); H, W = f.shape[:2]
    med = np.median(f, axis=1, keepdims=True)
    mad = np.median(np.abs(f - med), axis=1, keepdims=True) * 1.4826 + 2.0
    dev = (np.abs(f - med) / mad).max(axis=2)
    cand = (dev > thr).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand, 8)
    m = np.zeros((H, W), bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] <= max_area: m |= lab == i
    m = cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    out = f.copy(); xs = np.arange(W)
    for y in np.where(m.any(1))[0]:
        ok = ~m[y]
        if ok.sum() < 2: continue
        xo = xs[ok]; xe = np.concatenate([xo - W, xo, xo + W])          # wrap around in longitude
        for c in range(3):
            v = f[y, ok, c]; out[y, m[y], c] = np.interp(xs[m[y]], xe, np.concatenate([v, v, v]))
    log('  %d moon or shadow spots removed (%.3f%% of the map)' % (int(n - 1), 100 * m.mean()))
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)

def polar_caps(img, edge, dark=0.82, tex=0.55):
    """beyond |lat| > edge (never seen well by Hubble): the zonal fill darkened toward the pole, as the polar hazes are
    darker than the mid-latitudes (Cassini, Juno), with the texture of the band just inside the edge reflected across it,
    so the caps are not flat. GENERATED, and said so in the credit."""
    f = img.astype(np.float32); H, W = f.shape[:2]
    latc = 90 - (np.arange(H) + 0.5) * 180 / H
    hp = f - cv2.GaussianBlur(f, (0, 0), 6)
    for y in range(H):
        a = abs(latc[y])
        if a <= edge: continue
        src_lat = np.sign(latc[y]) * (2 * edge - a)                      # reflected across the edge
        ys = int(np.clip(round((90 - src_lat) / 180 * H - 0.5), 0, H - 1))
        t = (a - edge) / (90 - edge)
        f[y] = f[y] * (1 - (1 - dark) * t) + tex * (1 - 0.5 * t) * hp[ys]
    return np.clip(f + 0.5, 0, 255).astype(np.uint8)

def recolour(a8, target, keep=0.35):
    """per-channel gains that make the map's mean colour the planet's measured colour; each pixel's colour deviation from
    that hue is kept x keep (the filter composites exaggerate them)"""
    l = srgb2lin(a8.astype(np.float32)); m = l.reshape(-1, 3).mean(0)
    lum = lambda c: 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    t = np.array(target, np.float32); t = t / lum(t)
    g = t / (m / lum(m)); L = lum(l)[..., None]
    base = L * t
    return lin2srgb8(base + keep * (l * g - base))

def load(f):
    im = tifffile.imread(RAW + f)
    if im.ndim == 3 and im.shape[0] in (3, 4): im = np.moveaxis(im, 0, -1)
    im = np.ascontiguousarray(im[..., :3])
    H, W = im.shape[:2]
    if W % 2: im = im[:, :W - 1]                           # a repeated first column
    if H > im.shape[1] // 2: im = im[:im.shape[1] // 2]
    return im

todo = set(sys.argv[1:]) or {'jupiter', 'saturn', 'uranus', 'neptune'}
EPOCH = {'jupiter': (2461021.37, '11-12 Dec 2025'), 'saturn': (None, '2026'), 'uranus': (None, '2026'), 'neptune': (None, '2026')}

if 'jupiter' in todo:
    j = pg2pc(load('opal_jupiter_2025b.tif'), 66854 / 71492)
    H, W = j.shape[:2]; latc = 90 - (np.arange(H) + 0.5) * 180 / H
    j = polar_caps(zonal_fill(j, np.repeat((np.abs(latc) > 72)[:, None], W, 1)), 72)
    # the Great Red Spot: the reddest region near 22 S (planetocentric ~20.5 S)
    H, W = j.shape[:2]; f = j.astype(np.float32)
    red = f[..., 0] - 0.5 * (f[..., 1] + f[..., 2])
    y0, y1 = int((90 + 15) / 180 * H), int((90 + 27) / 180 * H)
    band = cv2.blur(np.concatenate([red[y0:y1, -200:], red[y0:y1], red[y0:y1, :200]], 1), (91, 41))[:, 200:-200]
    yy, xx = np.unravel_index(np.argmax(band), band.shape)
    lonE = (xx + 0.5) * 360 / W                            # east longitude, System III, of the spot's centre
    latc = 90 - (y0 + yy + 0.5) * 180 / H
    log('GRS in OPAL 2025b at x=%d (System III %.1f W), planetocentric lat %.1f' % (xx, (360 - lonE) % 360, latc))
    cv2.imwrite('/home/claude/solar/data/previews/jupiter_grs.jpg', j[y0 - 60:y1 + 60, max(0, xx - 300):xx + 300][..., ::-1])
    # place it where it is on 2026-11-26 (System III 67 W, as in v5-v7) and let it drift -0.2923 deg/day in east longitude
    JD_REF, L3 = 2461371.5, 67.0
    lon0 = ((-L3) - lonE + 180) % 360 - 180               # left edge (east longitude) so that the spot sits at -L3 east
    preview('jupiter', j)
    pyramid('jupiter', vt.ArraySource(j), W, 3968, 599, 'albedo', quality=90, bl=8, gray=False, mean=mean_lin(j), final=True,
            lon0=lon0, east=1, drift=dict(jd=JD_REF, rate=-0.2923),
            credit='NASA/ESA/STScI Hubble WFC3, OPAL programme (A. Simon, M. Wong et al.): Jupiter as Hubble mapped it on 11 Dec 2025; '
                   'the Great Red Spot is moved to its present longitude, other features are where they were then; poleward of 72\u00b0, '
                 'never seen well from Earth, the caps are filled by latitude, darkened toward the poles (as Cassini and Juno saw them) '
                 'and given the texture of the band beside them (generated)')
    man['599']['albedo']['lon0'] = lon0; man['599']['albedo']['east'] = 1; save_manifest(man)

for name, bid, f, ba, cap, col, credit in [
        ('saturn', 699, 'opal_saturn_2026b.tif', 54364 / 60268, 1984, [0.89, 0.81, 0.64], 'NASA/ESA/STScI Hubble WFC3, OPAL programme: Saturn in 2026, its filter colours scaled to Saturn\'s measured colour; the parts hidden from Hubble (the north, and the band behind the edge-on rings) are filled by latitude, and moons caught in transit removed'),
        ('uranus', 799, 'opal_uranus_2026b_or_neptune.tif', 24973 / 25559, 744, [0.68, 0.84, 0.86], 'NASA/ESA/STScI Hubble WFC3, OPAL programme: Uranus in 2026, scaled to its measured colour; the south, turned away from the Sun and Earth, is filled by latitude'),
        ('neptune', 899, 'opal_neptune_2026b_or_uranus.tif', 24341 / 24764, 744, [0.58, 0.75, 0.86], 'NASA/ESA/STScI Hubble WFC3, OPAL programme: Neptune in 2026, scaled to its measured colour; north of 30\u00b0, turned away from Earth, is filled by latitude')]:
    if name not in todo: continue
    a = pg2pc(load(f), ba); H, W = a.shape[:2]; latc = 90 - (np.arange(H) + 0.5) * 180 / H
    if name == 'saturn': a = decal(a)
    lim = {'saturn': (75, -90), 'uranus': (90, -90), 'neptune': (30, -90)}[name]
    a = recolour(zonal_fill(a, np.repeat(((latc > lim[0]) | (latc < lim[1]))[:, None], W, 1), feather={'neptune': 22}.get(name, 0)), col, {'saturn': 0.35, 'uranus': 0.2, 'neptune': 0.0}[name])
    preview(name, a)
    pyramid(name, vt.ArraySource(a), a.shape[1], cap, bid, 'albedo', quality=90, bl=8, gray=False, mean=mean_lin(a), final=True,
            lon0=0.0, east=1, credit=credit)
log('done')
