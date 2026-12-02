"""Earth from NASA GIBS, fetched through the browser while the mission download is pending (data/raw/earth_live/):

  bm.webp       Blue Marble: Next Generation (GIBS 'BlueMarble_NextGeneration'), 8192 x 4096, surface reflectance (sRGB)
  water.webp    OpenStreetMap land/water (GIBS 'OSM_Land_Water_Map'), 8192 x 4096, 255 = water
  night.webp    VIIRS Black Marble 2016 (GIBS 'VIIRS_Black_Marble'), 8192 x 4096, the composite with its blue base
  g/cl.webp     cloud opacity from VIIRS true colour of 26 Nov 2026 (NOAA-20 + NOAA-21), 4096 x 2048, made in the browser:
                c = clip((brightness - 1.1 x Blue Marble brightness - 0.04) / 0.45) x clip(1 - 2.2 x saturation), per
                satellite; 0 where that satellite's snow product saw snow; over the ocean, where one satellite is brighter
                than the other over a wide area (sun glint, which falls in different places for the two), the dimmer one
  g/snow.webp   fractional snow cover seen that day (VIIRS NDSI snow cover, NOAA-20 and NOAA-21: FSC = 1.45 NDSI - 0.01)
  g/valid.webp  where VIIRS saw the ground in daylight that day, 1024 x 512 (255 = seen)

Writes three tile pyramids (prep/vt.py) and the manifest entry for Earth (399):
  albedo  the Blue Marble with the water mask in alpha. Alpha never reaches 0 (land 255, water 128) so no image encoder
          or decoder may drop or premultiply away the colour under it; the shader reads water = 2 - 2a (waterA: 2).
  night   city lights only: the Black Marble's blue base (a rendering of the land for context) is removed, because on the
          night side only the lights are emitted light.
  clouds  the clouds of 26 Nov 2026. North of ~58 N the Sun was too low for VIIRS that day: there the field is filled
          with a reflected copy of the clouds observed over the South Pacific (an exact reflection of the sphere, so
          nothing is stretched and the cyclones turn the northern way), which the page says in Earth's card."""
import sys, os, math, numpy as np, cv2
sys.path.insert(0, '/home/claude/solar/prep')
import vt
from texlib import manifest, save_manifest
cv2.setNumThreads(2)
RAW = '/home/claude/solar/data/raw/earth_live/'; VTO = '/home/claude/solar/out/data/vt/'
def lin(a8): x = a8.astype(np.float32) / 255; return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)
def srgb8(l): l = np.clip(l, 0, 1); return np.round(np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - 0.055) * 255).astype(np.uint8)
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

man = manifest(); E = man.setdefault('399', {})
def build(layer, img, nch=3, fmt='c', quality=86, **kw):
    q, top = vt.plan(img.shape[1]); out = VTO + '399_%s/' % layer
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(out + f)
    e = vt.build(vt.ArraySource(img), '399/' + layer, out, q, top, nch=nch, quality=quality, url_prefix='data/vt/399_%s/' % layer, fmt=fmt)
    e['mb'] = round(vt.size_of(e, out) / 1e6, 1); e['native'] = img.shape[1]
    d = E.setdefault(layer, {}); d.pop('levels', None); d.update(dict(lon0=-180, east=1, gray=False)); d.update(kw); d['vt'] = e
    print('399', layer, img.shape, 'q', q, 'top', top, e['mb'], 'MB', len(e['blocks']), 'blocks', flush=True)
    return e

# ---- albedo + water
bm = cv2.imread(RAW + 'bm.webp')[..., ::-1]
wa = cv2.imread(RAW + 'water.webp', cv2.IMREAD_GRAYSCALE)
assert bm.shape[:2] == wa.shape[:2] == (4096, 8192), (bm.shape, wa.shape)
w = cv2.GaussianBlur((wa >= 128).astype(np.float32), (0, 0), 0.6)          # a binary coastline, lightly anti-aliased
alpha = np.round(255 - 127 * w).astype(np.uint8)
# snow seen on 26 Nov 2026 (VIIRS NDSI snow cover, NOAA-20 and NOAA-21; fractional cover FSC = 1.45 NDSI - 0.01) on the
# summer Blue Marble: blended toward the colour of the Greenland ice sheet's interior in the same map. North of where
# VIIRS could see that day (~58 N), land is taken as 85% snow-covered, as it is there every late November.
fsc = cv2.imread(RAW + 'g8/snow8.webp', cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
v8 = cv2.resize(cv2.imread(RAW + 'g8/valid8.webp', cv2.IMREAD_GRAYSCALE), (8192, 4096), interpolation=cv2.INTER_NEAREST) >= 128
v8 = cv2.erode(v8.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
first8 = np.where(v8.any(0), v8.argmax(0), 2048).astype(np.float32)
kk = 121; pad8 = np.concatenate([first8[-kk:], first8, first8[:kk]]); yb8 = np.convolve(pad8, np.ones(kk) / kk, 'same')[kk:-kk] + 8
Y8 = np.arange(4096, dtype=np.float32)[:, None]
wo8 = (smoothstep(0, 72, Y8 - yb8[None, :]) * v8).astype(np.float32)
fsc = wo8 * fsc + (1 - wo8) * 0.85
del v8, wo8
fsc *= (1 - w)
gy0, gy1, gx0, gx1 = int((90 - 76) / 180 * 4096), int((90 - 70) / 180 * 4096), int((180 - 45) / 360 * 8192), int((180 - 35) / 360 * 8192)
snowc = lin(bm[gy0:gy1, gx0:gx1]).reshape(-1, 3).mean(0)
print('snow colour (linear)', snowc.round(3), 'snow-covered land fraction %.4f' % (fsc > 0.2).mean(), flush=True)
bl = lin(bm); bl += (snowc[None, None, :] - bl) * fsc[..., None]; bm = srgb8(bl); del bl, fsc
e = build('albedo', np.dstack([bm, alpha]), nch=4, quality=86, mean=0.08)
e['waterA'] = 2
del bm, wa, w, alpha

# ---- night lights
n8 = cv2.imread(RAW + 'night.webp')[..., ::-1]
n = lin(n8); del n8
d = n[..., 0] - 0.55 * n[..., 2]                       # lights are warm (R > B); the base is blue (R/B ~ 0.17 - 0.6 linear)
m = smoothstep(0.003, 0.03, d).astype(np.float32)
bw = (m < 0.01).astype(np.float32)                    # base-only pixels: estimate the base under each light from them
den = cv2.GaussianBlur(bw, (0, 0), 6)
light = np.empty_like(n)
for c in range(3):
    base = cv2.GaussianBlur(n[..., c] * bw, (0, 0), 6) / np.maximum(den, 1e-3)
    light[..., c] = m * np.maximum(n[..., c] - base, 0)
del n, d, bw, den
light = np.maximum(light - 0.0015, 0)                   # compression noise
print('night lights: lit fraction %.4f, max %.3f' % ((light.max(axis=2) > 0.01).mean(), light.max()), flush=True)
build('night', srgb8(light), quality=84)
del light, m

# ---- clouds of 26 Nov 2026 (g/: recomputed in the browser from NOAA-20 and NOAA-21 VIIRS true colour, with sun glint
# removed - where one satellite is brighter than the other over a wide stretch of ocean, the dimmer one is used - and
# snow (VIIRS NDSI snow cover, the same day) taken out of the clouds and put on the ground)
G = RAW + 'g8/'
c = cv2.imread(G + 'cl8.webp', cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
H, W = c.shape; sc = W // 4096
v = cv2.resize(cv2.imread(G + 'valid8.webp', cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_NEAREST) >= 128
v = cv2.erode(v.astype(np.uint8), np.ones((6 * sc + 1, 6 * sc + 1), np.uint8)).astype(bool)      # the swath edges at low sun are unreliable
first = np.where(v.any(0), v.argmax(0), H // 2).astype(np.float32)            # per column: the first observed row from the north
k = 60 * sc + 1; pad = np.concatenate([first[-k:], first, first[:k]])
yb = np.convolve(pad, np.ones(k) / k, 'same')[k:-k] + 4 * sc
print('edge rows: min %d max %d (lat %.1f .. %.1f)' % (yb.min(), yb.max(), 90 - (yb.max() + 0.5) * 180 / H, 90 - (yb.min() + 0.5) * 180 / H), flush=True)
# rare holes elsewhere: a local average of what was seen
small = cv2.resize(c * v, (W // (8 * sc), H // (8 * sc)), interpolation=cv2.INTER_AREA); sw = cv2.resize(v.astype(np.float32), (W // (8 * sc), H // (8 * sc)), interpolation=cv2.INTER_AREA)
loc = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6) / np.maximum(cv2.GaussianBlur(sw, (0, 0), 6), 1e-3), (W, H), interpolation=cv2.INTER_CUBIC)
obs = np.where(v, c, np.clip(loc, 0, 1)).astype(np.float32)
# the dark north: a reflected copy of the clouds observed over the South Pacific and Southern Ocean, centred at 50 S
# 150 W (an exact reflection of the sphere: no stretching, and the cyclones turn the northern way round)
ny = int(yb.max()) + 40 * sc
Y, X = np.mgrid[0:ny, 0:W].astype(np.float32)
lat = np.radians(90 - (Y + 0.5) * 180 / H); lon = np.radians((X + 0.5) * 360 / W - 180)
r = np.pi / 2 - lat; az = lon
p0, l0 = np.radians(-50.0), np.radians(-150.0)
ps = np.arcsin(np.clip(np.sin(p0) * np.cos(r) + np.cos(p0) * np.sin(r) * np.cos(az), -1, 1))
ls = l0 + np.arctan2(np.sin(az) * np.sin(r) * np.cos(p0), np.cos(r) - np.sin(p0) * np.sin(ps))
xs = ((ls + np.pi) / (2 * np.pi) * W - 0.5) % W; ysrc = (np.pi / 2 - ps) / np.pi * H - 0.5
fill = cv2.remap(obs, xs.astype(np.float32), ysrc.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
wo = (smoothstep(0, 36 * sc, Y - yb[None, :]) * v[:ny]).astype(np.float32)   # observed weight: 0 at the edge, 1 at 3.2 deg inside
cl = obs.copy(); cl[:ny] = wo * obs[:ny] + (1 - wo) * fill
edge = float(90 - (yb.mean() + 0.5) * 180 / H)
print('clouds: observed %.3f of the map; mean opacity %.3f; filled north of %.1f deg (mean edge)' % (v.mean(), cl.mean(), edge), flush=True)
c8 = np.round(np.clip(cl, 0, 1) * 255).astype(np.uint8)
cv2.imwrite(RAW + 'clouds_filled.png', c8)
build('clouds', np.dstack([c8] * 3), fmt='d', quality=86, date='2026-11-26', filledNorth=round(edge, 1))

E['credit'] = ('NASA Blue Marble: Next Generation (surface), VIIRS Black Marble 2016 (city lights), clouds and snow seen by VIIRS on '
               'NOAA-20 and NOAA-21 on 26 Nov 2026, all via NASA GIBS; coastlines from OpenStreetMap')
E['note'] = ('Clouds and snow: 26 Nov 2026 (VIIRS). North of about %d\u00b0N the Sun was too low for VIIRS that day; there the clouds are '
             'a stand-in: a mirror copy of the clouds seen over the South Pacific.' % round(edge))
save_manifest(man)
print('manifest saved')
