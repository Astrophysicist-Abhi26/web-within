"""Shared pieces for turning mission mosaics into tile pyramids (used by prep/worlds_vt.py; prep/maps_vt.py has its own copy)."""
import sys, os, json, math, time, numpy as np, cv2, tifffile
sys.path.insert(0, '/home/claude/solar/prep')
import vt
from texlib import manifest, save_manifest, srgb2lin
cv2.setNumThreads(2)
RAW = '/home/claude/solar/data/raw/'
VTO = '/home/claude/solar/out/data/vt/'
LOG = []
def log(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def have(*f): return all(os.path.exists(RAW + x) for x in f)

def readtif(path):
    """the image (H, W[, ch]), the longitude (deg east) of its left edge from the GeoTIFF keys, and the nodata value.
    Projected (equirectangular, metres): lon0 = central meridian + x0 / R (many USGS satellite mosaics are centred on 180 E
    and so start at 0 E); geographic (degrees): lon0 = x0. Planar (3, H, W) images become (H, W, 3). A map spanning a
    little over 360 deg (a repeated first column) is cropped to exactly 360 deg, and its rows to half its width."""
    lon0 = span = None
    with tifffile.TiffFile(path) as t:
        pg = t.pages[0]; g = t.geotiff_metadata or {}
        nod = pg.tags[42113].value if 42113 in pg.tags else None
        try: im = pg.asarray()
        except Exception as e:
            log('  tifffile:', str(e)[:80]); im = None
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
    if H > W // 2: im = im[:W // 2]
    if lon0 is not None: lon0 = ((lon0 + 180) % 360) - 180
    if nod is not None:
        try: nod = float(nod)
        except Exception: nod = None
    return im, lon0, nod

def to_west180(a, lon0):
    """roll an equirectangular map so its left edge is 180 W (the page's convention)"""
    if lon0 is None: return a
    shift = int(round(((lon0 + 180) % 360) / 360 * a.shape[1])) % a.shape[1]
    return np.roll(a, shift, axis=1) if shift else a

def to8(a, lo=None, hi=None, p=(0.05, 99.95), valid=None):
    a = a.astype(np.float32)
    if lo is None:
        s = a[::7, ::7]; m = np.isfinite(s) if valid is None else (np.isfinite(s) & valid[::7, ::7])
        lo, hi = np.percentile(s[m], p)
    return np.clip((a - lo) / (hi - lo) * 255 + 0.5, 0, 255).astype(np.uint8)

def fill_nodata(a, mask, work=4096):
    """fill the masked (never imaged) pixels with a smooth extension of their surroundings (push-pull, at reduced size)"""
    if not mask.any(): return a
    H, W = a.shape[:2]; sw = min(work, W); sh = sw // 2
    # the averages of the imaged pixels at reduced size, without a full-size float copy: masked pixels are zeroed in a
    # uint8 copy, both it and the mask are area-averaged band by band
    nch = 1 if a.ndim == 2 else a.shape[2]
    num = np.zeros((sh, sw, nch), np.float32); den = np.zeros((sh, sw), np.float32)
    step = max(1, int(round(H / sh)))
    for y0 in range(0, sh, 256):
        y1 = min(sh, y0 + 256); r0, r1 = int(y0 * H / sh), int(y1 * H / sh)
        blk = a[r0:r1].copy(); mm = mask[r0:r1]; blk[mm] = 0
        num[y0:y1] = cv2.resize(blk.astype(np.float32), (sw, y1 - y0), interpolation=cv2.INTER_AREA).reshape(y1 - y0, sw, nch)
        den[y0:y1] = cv2.resize((~mm).astype(np.float32), (sw, y1 - y0), interpolation=cv2.INTER_AREA)
    levels = [(num, den)]
    while levels[-1][1].shape[1] > 8:
        n, d = levels[-1]; w2, h2 = max(1, n.shape[1] // 2), max(1, n.shape[0] // 2)
        levels.append((cv2.resize(n, (w2, h2), interpolation=cv2.INTER_AREA).reshape(h2, w2, -1), cv2.resize(d, (w2, h2), interpolation=cv2.INTER_AREA)))
    n, d = levels[-1]
    gm = num.reshape(-1, num.shape[2]).sum(0) / max(den.sum(), 1e-6)
    filled = np.where(d[..., None] > 1e-4, n / np.maximum(d[..., None], 1e-6), gm[None, None, :])
    for n, d in reversed(levels[:-1]):
        up = cv2.resize(filled, (n.shape[1], n.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(n.shape)
        w = np.clip(d * 3, 0, 1)[..., None]
        filled = w * (n / np.maximum(d[..., None], 1e-6)) + (1 - w) * up
    out = a.copy()
    for y0 in range(0, H, 1024):                       # upsample band by band: a full-size float copy would not fit
        y1 = min(H, y0 + 1024); mm = mask[y0:y1]
        if not mm.any(): continue
        ys = ((np.arange(y0, y1) + 0.5) * sh / H - 0.5).astype(np.float32); xs = ((np.arange(W) + 0.5) * sw / W - 0.5).astype(np.float32)
        band = cv2.remap(filled.astype(np.float32), np.tile(xs, (y1 - y0, 1)), np.tile(ys[:, None], (1, W)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        band = np.clip(band + 0.5, 0, 255).astype(np.uint8).reshape((y1 - y0, W) + a.shape[2:])
        out[y0:y1][mm] = band[mm]
    return out

class Fn:
    """a row source with a function applied to each resampled band: f(band, y0, y1, Wt) -> uint8 band"""
    def __init__(self, src, f): self.src, self.f = src, f
    def rows(self, y0, y1, Wt): return self.f(self.src.rows(y0, y1, Wt), y0, y1, Wt)

class Normals:
    """tangent-space normals (east, north, up -> RGB) from an elevation grid in metres, computed band by band"""
    def __init__(self, h, R_km, strength=1.0): self.h = vt.ArraySource(h); self.R = R_km * 1000.0; self.s = strength
    def rows(self, y0, y1, Wt):
        Ht = Wt // 2; out = np.empty((y1 - y0, Wt, 3), np.uint8)
        dx = 2 * math.pi * self.R / Wt; dy = math.pi * self.R / Ht
        for c0 in range(y0, y1, 512):                    # in chunks of rows: the float temporaries stay small
            c1 = min(y1, c0 + 512); a0, a1 = max(0, c0 - 1), min(Ht, c1 + 1)
            hh = self.h.rows(a0, a1, Wt).astype(np.float32)
            if a0 > c0 - 1: hh = np.vstack([hh[:1], hh])
            if a1 < c1 + 1: hh = np.vstack([hh, hh[-1:]])
            lat = (0.5 - (np.arange(c0, c1) + 0.5) / Ht) * math.pi
            c = hh[1:-1]
            gx = (np.roll(c, -1, 1) - np.roll(c, 1, 1)); gx *= (self.s / (2 * dx)) / np.maximum(np.cos(lat), 0.02).astype(np.float32)[:, None]
            gy = (hh[:-2] - hh[2:]); gy *= self.s / (2 * dy)
            inv = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
            o = out[c0 - y0:c1 - y0]
            o[..., 0] = np.clip((-gx * inv * 0.5 + 0.5) * 255 + 0.5, 0, 255)
            o[..., 1] = np.clip((-gy * inv * 0.5 + 0.5) * 255 + 0.5, 0, 255)
            o[..., 2] = np.clip((inv * 0.5 + 0.5) * 255 + 0.5, 0, 255)
        return out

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
    e.pop('levels', None)
    if kw.get('credit'):
        if layer == 'albedo': b['credit'] = kw['credit']
        else: e['credit'] = kw['credit']
    save_manifest(man)
def pyramid(name, src, native_w, cap, bid, layer, nch=3, quality=82, fmt='c', bl=16, **kw):
    q, top = vt.plan(native_w, cap)
    t = time.time(); out = VTO + '%s_%s/' % (bid, layer)
    if os.path.isdir(out):
        for f in os.listdir(out): os.remove(out + f)
    entry = vt.build(src, name, out, q, top, nch=nch, quality=quality, url_prefix='data/vt/%s_%s/' % (bid, layer), fmt=fmt, log=lambda *a: None, bl=bl)
    sz = vt.size_of(entry, out)
    log('%s %s: %d px wide (native %d), %d blocks, %.1f MB, %.0f s' % (name, layer, vt.C * q << top, native_w, len(entry['blocks']), sz / 1e6, time.time() - t))
    entry['mb'] = round(sz / 1e6, 1); entry['native'] = native_w
    put(bid, layer, entry, **kw)
    return entry
def preview(name, a8, w=1024):
    """a small JPEG of a map for checking by eye"""
    s = cv2.resize(a8, (w, w // 2), interpolation=cv2.INTER_AREA)
    if s.ndim == 3: s = s[..., ::-1]
    os.makedirs('/home/claude/solar/data/previews', exist_ok=True)
    cv2.imwrite('/home/claude/solar/data/previews/%s.jpg' % name, s, [cv2.IMWRITE_JPEG_QUALITY, 85])
