"""World 8, part 1: greater Bengaluru around the campus, and the campus terrain without the clamp at 13 N.
Terrain: SRTM 1-arcsecond N12E077 + N13E077 (kit v4). Ground colour: Sentinel-2 cloudless z14 (EOX, CC BY 4.0) over 28 km.
Street light: every road of OpenStreetMap (kit v4: major roads over 40 x 40 km; all streets over 24 x 24 km except the
south-east quarter, whose request failed) rasterised as the illuminance their lamps throw on the ground (one lamp every
~30 m, inverse-square from lamp height, as on the campus); lamps on the main roads also as points of light."""
import json, math, gzip, base64, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates
Image.MAX_IMAGE_PIXELS = None
B = '/home/claude/incoming/p4/bengaluru/'; O = '/home/claude/zoom/out4/data/'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
lat0, lon0, h0 = 13.01692, 77.56716, 947.6
mE = 111320.0 * math.cos(math.radians(lat0)); mN = 110574.0
# ---------------- SRTM: one height function over both tiles ----------------
t13 = np.load(B + 'srtm_N13E077.npz')['h'].astype(np.float64); t12 = np.load(B + 'srtm_N12E077.npz')['h'].astype(np.float64)
n = t13.shape[0]; st = 1.0 / (n - 1)
DEM = np.concatenate([t13, t12[1:]], 0)          # rows from 14 N down to 12 N; the shared 13 N row appears once
DEM[DEM < -1000] = np.nan
if np.isnan(DEM).any():                           # voids: fill from neighbours
    m = np.isnan(DEM); f = gaussian_filter(np.nan_to_num(DEM), 3); w = gaussian_filter((~m).astype(float), 3); DEM[m] = (f / np.maximum(w, 1e-6))[m]
def h_at(lat, lon):
    r = np.clip((14.0 - lat) / st, 0, DEM.shape[0] - 1.001); c = np.clip((lon - 77.0) / st, 0, DEM.shape[1] - 1.001)
    return map_coordinates(DEM, [r, c], order=1)
print('SRTM merged', DEM.shape, 'campus ground', round(float(h_at(np.array([lat0]), np.array([lon0]))[0]), 1), 'm (page uses 947.6)')
def grid(half, N):
    ys = np.linspace(half, -half, N); xs = np.linspace(-half, half, N); yy, xx = np.meshgrid(ys, xs, indexing='ij')
    return h_at(lat0 + yy / mN, lon0 + xx / mE) - h0
OFF = 256.0
Tc = grid(3200.0, 257)                            # the campus terrain, as before but without the clamp
Tb = grid(14000.0, 225)                           # greater Bengaluru, 125 m spacing
print('campus terrain', Tc.min().round(1), Tc.max().round(1), '; Bengaluru', Tb.min().round(1), Tb.max().round(1))
enc = lambda T: b64(np.clip(np.round((T + OFF) * 4), 0, 65535).astype('<u2'))
# ---------------- Sentinel-2 z14 in local metres ----------------
js = json.load(open(B + 'sentinel2_z14.json'))
def tile_ll(x, y, z):
    nn = 2 ** z; return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / nn)))), x / nn * 360 - 180
la1, lo1 = tile_ll(js['x'][0], js['y'][0], 14); la2, lo2 = tile_ll(js['x'][1] + 1, js['y'][1] + 1, 14)
s2box = [round((lo1 - lon0) * mE, 1), round((la2 - lat0) * mN, 1), round((lo2 - lon0) * mE, 1), round((la1 - lat0) * mN, 1)]   # W, S, E, N
im = Image.open(B + 'sentinel2_z14.jpg').convert('RGB')
# the mosaic is in Web Mercator: resample rows to a uniform local-metre grid (the difference is small over 28 km, but free to fix)
W2 = im.size[0]; arr = np.asarray(im).astype(np.float32)
ys = np.linspace(s2box[3], s2box[1], W2); lat = lat0 + ys / mN
ty = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * 2 ** 14 - js['y'][0]
rows = np.clip(ty * 256, 0, arr.shape[0] - 1.001)
res = np.stack([map_coordinates(arr[..., k], [np.repeat(rows[:, None], W2, 1), np.repeat(np.arange(W2)[None, :] + 0.0, W2, 0)], order=1) for k in range(3)], -1)
Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).resize((2560, 2560), Image.LANCZOS).save(O + 'blr_s2_z14.webp', 'WEBP', quality=80, method=6)
print('Sentinel-2 z14 box (m)', s2box)
# ---------------- street light ----------------
HALF = 14000.0; R = 3072; mpp = 2 * HALF / R
CLS = {'motorway': (1.25, 10.0), 'trunk': (1.3, 10.0), 'primary': (1.15, 9.0), 'secondary': (1.0, 9.0), 'tertiary': (0.85, 8.0), 'residential': (0.55, 7.0),
       'unclassified': (0.55, 7.0), 'living_street': (0.45, 6.5), 'service': (0.35, 6.5), 'road': (0.5, 7.0)}
img = np.zeros((R, R), np.float32)
canvas = Image.new('F', (R, R), 0.0); dr = ImageDraw.Draw(canvas)
sprites = []
rng = np.random.default_rng(14)
nways = 0
for f in ['roads_major.json.gz', 'roads_streets_q0.json.gz', 'roads_streets_q1.json.gz', 'roads_streets_q3.json.gz']:
    for w in json.load(gzip.open(B + f))['ways']:
        h = w['h'].replace('_link', '')
        if h not in CLS: continue
        I, hl = CLS[h]
        if w.get('lit') == 'no': I *= 0.15
        P = np.array([((p[1] - lon0) * mE, (p[0] - lat0) * mN) for p in w['g']])
        if np.all(np.abs(P) > HALF): continue
        px = [((x + HALF) / mpp, (HALF - y) / mpp) for x, y in P]
        dr.line(px, fill=I, width=1); nways += 1
        # lamps of the main roads as points of light, beyond the campus
        if h in ('motorway', 'trunk', 'primary', 'secondary') and w.get('lit') != 'no':
            seg = np.diff(P, axis=0); L = np.hypot(seg[:, 0], seg[:, 1]); cum = np.r_[0, np.cumsum(L)]
            for s in np.arange(rng.uniform(0, 36), cum[-1], 36.0):
                i = min(int(np.searchsorted(cum, s, side='right')) - 1, len(L) - 1)
                if L[i] < 1e-6: continue
                q = P[i] + seg[i] * (s - cum[i]) / L[i]
                if max(abs(q[0]), abs(q[1])) > 3000 and max(abs(q[0]), abs(q[1])) < HALF - 200: sprites.append((q[0], q[1], I, hl))
img = np.asarray(canvas, np.float32)
# lamps every ~30 m along a road, each throwing E = I h^3 / (h^2 + r^2)^1.5 on the ground: averaged along the road this is a
# ridge whose cross-section ~ h^2 / (h^2 + d^2) per metre of road; with ~9 m pixels a Gaussian of 1.1 px carries it
img = gaussian_filter(img, 1.1) * 2.2
cov = np.zeros((R, R), bool)              # where all streets are mapped (not the south-east quarter)
yy, xx = np.mgrid[0:R, 0:R]; X = (xx + 0.5) * mpp - HALF; Y = HALF - (yy + 0.5) * mpp
cov = ~((X > 0) & (Y < 0)) & (np.maximum(np.abs(X), np.abs(Y)) < 12000)
SCALE = 3.0
encL = (np.sqrt(np.clip(img / SCALE, 0, 1)) * 255 + 0.5).astype(np.uint8)
rgb = np.stack([encL, encL, (cov * 255).astype(np.uint8)], -1)          # B channel: 1 where every street is mapped
Image.fromarray(rgb).save(O + 'blr_light.webp', 'WEBP', quality=88, method=6)
S = np.array(sprites); print('ways drawn', nways, '; main-road lamps beyond the campus', len(S))
lam = np.zeros((len(S), 4), np.int16); lam[:, 0] = np.round(S[:, 0] / 0.5); lam[:, 1] = np.round(S[:, 1] / 0.5)
gz = (map_coordinates(Tb, [np.clip((14000 - S[:, 1]) / 125.0, 0, 224), np.clip((S[:, 0] + 14000) / 125.0, 0, 224)], order=1) + S[:, 3])
lam[:, 2] = np.round(gz / 0.25)
lb = lam.view(np.uint8).reshape(-1, 8); lb[:, 6] = 0; lb[:, 7] = np.round(S[:, 2] * 100).astype(np.uint8)
out = {'origin': [lat0, lon0, h0], 'campusTerrain': {'n': 257, 'half': 3200.0, 'q': 0.25, 'off': OFF, 'dem': enc(Tc)},
       'terrain': {'n': 225, 'half': 14000.0, 'q': 0.25, 'off': OFF, 'dem': enc(Tb)}, 's2': {'file': 'data/blr_s2_z14.webp', 'box': s2box},
       'light': {'file': 'data/blr_light.webp', 'box': [-HALF, -HALF, HALF, HALF], 'scale': SCALE, 'cov': 'blue channel: all streets mapped'},
       'lamps': b64(lb), 'lampUnit': 0.5}
json.dump(out, open(O + 'blr.json', 'w'), separators=(',', ':'))
import os
print({f: round(os.path.getsize(O + f) / 1e3) for f in ('blr.json', 'blr_s2_z14.webp', 'blr_light.webp')}, 'kB')
