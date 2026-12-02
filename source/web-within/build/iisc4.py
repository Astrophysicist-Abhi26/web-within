"""World 8, part 2: the campus. Terrain without the clamp at 13 N (blr4.py); the Main Building modelled from its OpenStreetMap
footprint and what the IISc archive and heritage notes describe (C. F. Stevens, 1908-1919: silver-grey granite, red tiles,
round-arched verandahs, a campanile-like clock tower planned at 150 feet); the Jamsetji Tata statue on its plinth; tree crowns
placed by canopy probability from the Sentinel-2 mosaic, sized like IISc's rain trees and gulmohars (crowns 8-22 m across)."""
import json, math, base64, numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter, map_coordinates
O = '/home/claude/zoom/out4/data/'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
J = json.load(open(O + 'iisc3.json')); BL = json.load(open(O + 'blr.json'))
rng = np.random.default_rng(1909)
# ---------------- terrain (campus): from blr4 ----------------
CT = BL['campusTerrain']; N = CT['n']; half = CT['half']; stp = 2 * half / (N - 1)
T = np.frombuffer(base64.b64decode(CT['dem']), '<u2').astype(np.float64).reshape(N, N) * CT['q'] - CT['off']
def hat(x, y):
    x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float))
    c = np.clip((x + half) / stp, 0, N - 1.001); r = np.clip((half - y) / stp, 0, N - 1.001)
    return map_coordinates(T, [r, c], order=1)
# ---------------- the Main Building ----------------
mb = next(b for b in J['buildings'] if b.get('n') == 'Main Building' and b['k'] == 2)
P = np.array(list(zip(mb['p'][0::2], mb['p'][1::2])))
th = math.atan2(8.1 - 13.6, 46.7 + 45.2)                    # the facade runs 3.4 deg south of east
ca, sa = math.cos(th), math.sin(th)
toL = lambda x, y: (ca * x + sa * y, -sa * x + ca * y)        # world -> (u along the facade, v toward the front)
toW = lambda u, v: (ca * u - sa * v, sa * u + ca * v)
Lp = np.array([toL(*p) for p in P]); print('footprint in the building frame: u', Lp[:, 0].min().round(1), Lp[:, 0].max().round(1), ' v', Lp[:, 1].min().round(1), Lp[:, 1].max().round(1))
g0 = float(hat(0.0, 0.0)[0])
V, I = [], []
ID = 90000
def quad(p0, p1, p2, p3, n, kind, uv):             # p: world xyz; uv: 4 (u, v) pairs
    k = len(V)
    for p, t in zip((p0, p1, p2, p3), uv): V.append([*p, *n, *t, ID, kind, 2.0])
    I.extend([k, k + 1, k + 2, k, k + 2, k + 3])
def tri(p0, p1, p2, kind, uv):
    n = np.cross(np.subtract(p1, p0), np.subtract(p2, p0)); n = n / np.linalg.norm(n); k = len(V)
    for p, t in zip((p0, p1, p2), uv): V.append([*p, *n, *t, ID, kind, 2.0])
    I.extend([k, k + 1, k + 2])
def W3(u, v, z): x, y = toW(u, v); return (x, y, g0 + z)
def box(u0, u1, v0, v1, z0, z1, kinds, top=None):
    """walls of a box in the building frame; kinds: dict side -> kind (n, s, e, w); uv: u from the wall's centre, v = height"""
    sides = {'n': ((u0, v1), (u1, v1), (0, 1)), 's': ((u1, v0), (u0, v0), (0, -1)), 'e': ((u1, v1), (u1, v0), (1, 0)), 'w': ((u0, v0), (u0, v1), (-1, 0))}
    for s, ((ua, va), (ub, vb), (nu, nv)) in sides.items():
        L = math.hypot(ub - ua, vb - va); nx, ny = toW(nu, nv)
        quad(W3(ua, va, z0), W3(ub, vb, z0), W3(ub, vb, z1), W3(ua, va, z1), (nx, ny, 0.0), kinds[s], [(-L / 2, z0), (L / 2, z0), (L / 2, z1), (-L / 2, z1)])
    if top is not None:
        quad(W3(u0, v0, z1), W3(u1, v0, z1), W3(u1, v1, z1), W3(u0, v1, z1), (0, 0, 1), top, [(0, z1)] * 4)
def hip(u0, u1, v0, v1, z0, rise, kind=15, along_u=True):
    """a hipped roof over a rectangle; ridge along the longer side"""
    du, dv = u1 - u0, v1 - v0
    if along_u and du >= dv:
        r = dv / 2; a, b = W3(u0 + r, (v0 + v1) / 2, z0 + rise), W3(u1 - r, (v0 + v1) / 2, z0 + rise)
        c00, c10, c11, c01 = W3(u0, v0, z0), W3(u1, v0, z0), W3(u1, v1, z0), W3(u0, v1, z0)
        tri(c00, c10, b, kind, [(0, z0)] * 3); tri(c00, b, a, kind, [(0, z0)] * 3)
        tri(c11, c01, a, kind, [(0, z0)] * 3); tri(c11, a, b, kind, [(0, z0)] * 3)
        tri(c10, c11, b, kind, [(0, z0)] * 3); tri(c01, c00, a, kind, [(0, z0)] * 3)
    else:
        apex = W3((u0 + u1) / 2, (v0 + v1) / 2, z0 + rise)
        c = [W3(u0, v0, z0), W3(u1, v0, z0), W3(u1, v1, z0), W3(u0, v1, z0)]
        for i in range(4): tri(c[i], c[(i + 1) % 4], apex, kind, [(0, z0)] * 3)
# kinds: 10 arcaded front wall, 11 plain wall with windows, 12 tower shaft, 13 clock stage, 14 belfry, 15 red tiles, 16 stone trim, 17 bronze, 18 porch front
EAVE, CORN = 11.6, 12.6
# the two end pavilions (full depth) and the two wings between them, then the central porch and the tower
uW0, uW1, uE0, uE1 = -45.6, -33.9, 34.6, 46.4
vS, vN, vNw, vSw = -11.0, 12.6, 8.6, -7.6
box(uW0, uW1, vS + 2.6, vN, 0, CORN, {'n': 11, 's': 11, 'e': 11, 'w': 11}, top=16)
box(uE0, uE1, vS, vN - 3.8, 0, CORN, {'n': 11, 's': 11, 'e': 11, 'w': 11}, top=16)
box(uW1, -6.0, vSw, vNw, 0, CORN, {'n': 10, 's': 11, 'e': 11, 'w': 11}, top=16)
box(4.4, uE0, vSw - 2.4, vNw - 1.0, 0, CORN, {'n': 10, 's': 11, 'e': 11, 'w': 11}, top=16)
box(-6.0, 4.4, vSw - 1.6, vNw, 0, CORN, {'n': 11, 's': 11, 'e': 11, 'w': 11}, top=16)
hip(uW0 - 0.6, uW1 + 0.6, vS + 2.0, vN + 0.6, CORN, 4.6, along_u=False)
hip(uE0 - 0.6, uE1 + 0.6, vS - 0.6, vN - 3.2, CORN, 4.6, along_u=False)
hip(uW1, -6.0, vSw - 0.6, vNw + 0.6, CORN, 4.2)
hip(4.4, uE0, vSw - 3.0, vNw - 0.4, CORN, 4.2)
# the porch: a projecting entrance bay under the tower, with a tall arch
box(-6.2, 4.6, vNw, 11.8, 0, 8.4, {'n': 18, 's': 16, 'e': 16, 'w': 16}, top=16)
# the tower (a campanile): shaft, clock stage, belfry, pyramidal tiled cap and a finial, 150 ft (45.7 m) to the top of the cap
tu0, tu1, tv0, tv1 = -5.6, 3.8, 1.6, 11.0
box(tu0, tu1, tv0, tv1, CORN, 31.0, {s: 12 for s in 'nsew'})
box(tu0 - 0.35, tu1 + 0.35, tv0 - 0.35, tv1 + 0.35, 31.0, 31.8, {s: 16 for s in 'nsew'}, top=16)          # string course
box(tu0 - 0.1, tu1 + 0.1, tv0 - 0.1, tv1 + 0.1, 31.8, 38.0, {s: 13 for s in 'nsew'})                       # clock stage
box(tu0 - 0.45, tu1 + 0.45, tv0 - 0.45, tv1 + 0.45, 38.0, 38.8, {s: 16 for s in 'nsew'}, top=16)          # cornice
box(tu0 + 0.5, tu1 - 0.5, tv0 + 0.5, tv1 - 0.5, 38.8, 42.4, {s: 14 for s in 'nsew'})                       # belfry
box(tu0 + 0.2, tu1 - 0.2, tv0 + 0.2, tv1 - 0.2, 42.4, 42.9, {s: 16 for s in 'nsew'}, top=16)
hip(tu0 + 0.2, tu1 - 0.2, tv0 + 0.2, tv1 - 0.2, 42.9, 2.8, along_u=False)                                   # cap to 45.7 m
cu, cv = (tu0 + tu1) / 2, (tv0 + tv1) / 2
box(cu - 0.12, cu + 0.12, cv - 0.12, cv + 0.12, 45.5, 47.4, {s: 17 for s in 'nsew'})                      # finial
# the statue: a granite plinth and the bronze figure (Gilbert Bayes, 1922), facing the building
sx, sy = J['poi'][0]['p']; su, sv = toL(sx, sy); gS = float(hat(sx, sy)[0]) - g0
box(su - 1.6, su + 1.6, sv - 1.6, sv + 1.6, gS, gS + 3.4, {s: 16 for s in 'nsew'}, top=16)
box(su - 0.45, su + 0.45, sv - 0.35, sv + 0.35, gS + 3.4, gS + 5.9, {s: 17 for s in 'nsew'}, top=17)
MBV = np.array(V, np.float32); MBI = np.array(I, np.uint32)
print('Main Building mesh:', len(MBV), 'vertices,', len(MBI) // 3, 'triangles; ground', round(g0, 2))
# ---------------- tree crowns ----------------
s2 = np.asarray(Image.open(O + 'iisc_s2_z17.webp').convert('RGB')).astype(float); n2 = s2.shape[0]
W_, S_, E_, N_ = J['s2']['z17']
r_, g_, b_ = s2[..., 0], s2[..., 1], s2[..., 2]; Lm = (r_ + g_ + b_) / 3; exg = 2 * g_ - r_ - b_
sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
pc = sm(68, 50, uniform_filter(Lm, 3)) * sm(8, 20, exg)
# not on buildings, roads (where the lamps are) or the Main Building's forecourt
from PIL import ImageDraw
occ = Image.new('L', (n2, n2), 0); dd = ImageDraw.Draw(occ)
px = lambda x: (x - W_) / (E_ - W_) * n2; py = lambda y: (N_ - y) / (N_ - S_) * n2
for b in J['buildings']:
    dd.polygon([(float(px(x)), float(py(y))) for x, y in zip(b['p'][0::2], b['p'][1::2])], fill=255)
lb = np.frombuffer(base64.b64decode(J['lamps']), np.uint8).reshape(-1, 8); lp = np.frombuffer(lb[:, :4].tobytes(), np.int16).reshape(-1, 2) * 0.25
for x, y in lp: dd.ellipse([px(x) - 3.2, py(y) - 3.2, px(x) + 3.2, py(y) + 3.2], fill=255)
dd.polygon([(px(x), py(y)) for x, y in [toW(-30, 13), toW(26, 13), toW(26, 58), toW(-30, 58)]], fill=255)       # the forecourt and lawn before the facade
occ = np.asarray(occ) > 0
pc = pc * ~occ
trees = []
taken = np.zeros_like(pc, bool)
cand = np.argwhere(pc > 0.15); rng.shuffle(cand)
mpp = (E_ - W_) / n2
grid = {}
def free(x, y, r):
    gx, gy = int(x // 24), int(y // 24)
    for i in range(gx - 1, gx + 2):
        for j in range(gy - 1, gy + 2):
            for (x2, y2, r2) in grid.get((i, j), []):
                if (x - x2) ** 2 + (y - y2) ** 2 < (0.78 * (r + r2)) ** 2: return False
    return True
for (iy, ix) in cand:
    if rng.random() > pc[iy, ix]: continue
    x = W_ + (ix + rng.random()) * mpp; y = N_ - (iy + rng.random()) * mpp
    r = float(np.clip(rng.lognormal(math.log(6.2), 0.32), 3.5, 12.0))
    if not free(x, y, r): continue
    grid.setdefault((int(x // 24), int(y // 24)), []).append((x, y, r)); trees.append((x, y, r))
trees = np.array(trees)
tx, ty, tr = trees[:, 0], trees[:, 1], trees[:, 2]
th_ = np.clip(1.55 * tr + rng.uniform(1.5, 6.5, len(tr)), 7.0, 25.0)
tz = hat(tx, ty)
print('tree crowns', len(tx), '; radius median', np.median(tr).round(1), 'max', tr.max().round(1), '; height median', np.median(th_).round(1))
tre = np.zeros((len(tx), 4), np.int16); tre[:, 0] = np.round(tx / 0.25); tre[:, 1] = np.round(ty / 0.25); tre[:, 2] = np.round(tz / 0.1)
tb = tre.view(np.uint8).reshape(-1, 8); tb[:, 6] = np.round(tr / 0.05).astype(np.uint8); tb[:, 7] = np.round(th_ / 0.1).astype(np.uint8)
# ---------------- pack ----------------
out = dict(J)
out['terrain'] = {'n': N, 'half': half, 'q': CT['q'], 'off': CT['off'], 'dem': CT['dem']}
out['buildings'] = [b for b in J['buildings'] if b['k'] < 2]
out['mb'] = {'v': b64(MBV), 'i': b64(MBI), 'stride': 11, 'tower': [round(x, 2) for x in toW(cu, cv)] + [round(g0 + 45.7, 1)]}
out['trees'] = b64(tb)
out['note'] = J['note'] + '; terrain from SRTM N12E077 + N13E077; Main Building modelled (see About)'
json.dump(out, open(O + 'iisc4.json', 'w'), separators=(',', ':'))
import os; print('iisc4.json', round(os.path.getsize(O + 'iisc4.json') / 1e6, 2), 'MB')
