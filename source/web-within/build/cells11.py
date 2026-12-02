"""Worlds 11 and 12, the cells: the photoreceptor mosaic of the fovea and the retinal neurons beside it (micrometres, x toward
the nose, y up, origin at the foveola).
Photoreceptors: cone and rod densities against eccentricity follow Curcio et al. (1990, J Comp Neurol 292, 497): 199,000
cones/mm2 at the centre, a rod-free zone 0.35 mm across, rods rising outside it. Positions are variable-radius Poisson-disc
samples relaxed toward the near-hexagonal packing of the real mosaic. L:M = 2:1 at random; S cones about 7%, none within
0.1 mm of the centre (Curcio et al. 1991); sizes of inner segments from 2.0 um at the centre to 5 um at 0.5 mm.
Neurons: ganglion cells of the parafovea (densest 0.4-1 mm from the centre; none in the foveal pit), with a fluorescent
subset of 8% drawn, as a microscope would show a sparsely labelled retina. Each dendritic tree is grown by the rule of Cuntz
et al. (2010, PLoS Comput Biol 6, e1000877): a minimum spanning tree that weighs wiring length against path length to the
soma with a balancing factor (midget 0.55, parasol 0.4, starburst amacrine 0.7). Axons run toward the optic disc (nasal) in
bundles, as in the nerve-fibre layer. The result is drawn as a density map in World 1's colours, and its power spectrum is
compared with World 1's at the hand-off."""
import json, math, base64, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
O = '/home/claude/zoom/out4/data/'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
rng = np.random.default_rng(1990)
# ---------------- photoreceptors ----------------
E = np.array([0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0])
DC = np.array([199, 140, 95, 70, 52, 35, 26, 21, 15, 10.5]) * 1e3          # cones / mm2
DR = np.array([0, 0, 0, 0, 8, 30, 50, 65, 90, 110]) * 1e3                   # rods / mm2 (rod-free zone r < 0.175 mm)
dcone = lambda r_um: np.interp(r_um / 1000, E, DC); drod = lambda r_um: np.interp(r_um / 1000, E, DR)
spacing = lambda D: np.sqrt(2.0 / (math.sqrt(3) * np.maximum(D, 1.0))) * 1000.0      # hexagonal spacing in um for a density per mm2
RC = 520.0
def poisson(rmin, R, n_try=24, seed=0, avoid=None):
    """Bridson's dart throwing with a spatially varying radius rmin(p)"""
    r_ = np.random.default_rng(seed); cell = float(rmin(np.zeros(2))) / math.sqrt(2) * 0.999
    pts = [np.array([0.0, 0.0]) if avoid is None else r_.uniform(-R, R, 2)]
    T_pts = pts[:]; active = [0]
    from collections import defaultdict
    grid = defaultdict(list)
    def key(p): return (int(math.floor(p[0] / 1.0)), int(math.floor(p[1] / 1.0)))
    grid[key(pts[0])].append(0)
    def ok(q):
        rq = rmin(q)
        if np.hypot(*q) > R: return False
        if avoid is not None and avoid(q, rq): return False
        k0, k1 = key(q); s = int(math.ceil(rq)) + 1
        for i in range(k0 - s, k0 + s + 1):
            for j in range(k1 - s, k1 + s + 1):
                for m in grid.get((i, j), ()):
                    p = pts[m]
                    if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < (0.5 * (rq + rmin(p))) ** 2: return False
        return True
    while active:
        i = active[r_.integers(len(active))]; p = pts[i]; rp = rmin(p); found = False
        for _ in range(n_try):
            a = r_.uniform(0, 2 * math.pi); d = rp * (1 + r_.random())
            q = p + d * np.array([math.cos(a), math.sin(a)])
            if ok(q):
                pts.append(q); grid[key(q)].append(len(pts) - 1); active.append(len(pts) - 1); found = True; break
        if not found: active.remove(i)
    return np.array(pts)
cr = lambda p: 0.93 * float(spacing(dcone(math.hypot(*p))))
cones = poisson(cr, RC, seed=3)
# relax toward hexagonal packing: each cone is pushed by neighbours closer than the local spacing
for it in range(14):
    T = cKDTree(cones); a = spacing(dcone(np.hypot(*cones.T)))
    pairs = T.query_pairs(r=float(a.max()) * 1.05, output_type='ndarray')
    d = cones[pairs[:, 0]] - cones[pairs[:, 1]]; L = np.linalg.norm(d, axis=1) + 1e-9
    tgt = 0.5 * (a[pairs[:, 0]] + a[pairs[:, 1]])
    f = np.clip(tgt - L, 0, None) / L * 0.25
    mv = np.zeros_like(cones); np.add.at(mv, pairs[:, 0], d * f[:, None]); np.add.at(mv, pairs[:, 1], -d * f[:, None])
    cones += mv; cones = cones[np.hypot(*cones.T) < RC]
rc_ = np.hypot(*cones.T)
isz = np.interp(rc_ / 1000, [0, 0.1, 0.2, 0.3, 0.5, 1.0], [2.0, 2.6, 3.3, 3.9, 5.0, 6.0])        # inner-segment diameter, um
isz = np.minimum(isz, 0.98 * spacing(dcone(rc_)))
typ = np.where(rng.random(len(cones)) < 2 / 3, 1, 2)                                          # L or M
s_ok = rc_ > 100
sidx = np.nonzero(s_ok)[0]; rng.shuffle(sidx)
takenS = np.zeros(len(cones), bool); TS = []
for i in sidx:                                                                                # S cones: ~7%, semi-regular
    if rng.random() > 0.075 * 1.9: continue
    if TS and np.min(np.hypot(*(np.array(TS) - cones[i]).T)) < 2.6 * spacing(dcone(rc_[i])): continue
    TS.append(cones[i]); typ[i] = 3
print('cones', len(cones), '; S', int((typ == 3).sum()), '; L:M', round(float((typ == 1).sum() / max((typ == 2).sum(), 1)), 2))
# rods between the cones, outside the rod-free zone
Tc = cKDTree(cones)
def rod_avoid(q, rq):
    d, j = Tc.query(q); return d < 0.5 * (isz[j] + 1.9) + 0.15 or math.hypot(*q) < 175
rods = poisson(lambda p: max(1.95, float(spacing(drod(max(math.hypot(*p), 176.0))))), RC, seed=5, avoid=rod_avoid)
rods = rods[np.hypot(*rods.T) > 175]
print('rods', len(rods))
P = np.concatenate([cones, rods]); S = np.concatenate([isz, np.full(len(rods), 1.9)]); TY = np.concatenate([typ, np.zeros(len(rods), int)])
B = np.clip(rng.normal(0.8, 0.18, len(P)), 0.3, 1.0)                                             # waveguiding varies cell to cell
rec = np.zeros((len(P), 4), np.int16); rec[:, 0] = np.round(P[:, 0] / 0.02); rec[:, 1] = np.round(P[:, 1] / 0.02)
rb = rec.view(np.uint8).reshape(-1, 8); rb[:, 4] = np.round(S / 0.05).astype(np.uint8); rb[:, 5] = TY; rb[:, 6] = np.round(B * 255).astype(np.uint8); rb[:, 7] = 0
# ---------------- neurons of the parafovea ----------------
DOOR = np.array([650.0, 40.0])
HALF = 600.0                                                                 # the patch: 1.2 mm square around DOOR
def gc_density(r):                                                            # ganglion cells / mm2 against eccentricity (um)
    return np.interp(r / 1000, [0, 0.2, 0.3, 0.45, 0.7, 1.0, 1.5], [0, 0, 18e3, 36e3, 32e3, 22e3, 12e3])
# what a sparse fluorescent label shows here: starburst amacrine cells (their overlapping dendrites form the plexus of the inner
# plexiform layer, coverage ~6 in this label) and a few ganglion cells; densities per mm2 of the labelled cells
def sb_density(r): return np.interp(r / 1000, [0, 0.2, 0.3, 0.5, 1.0, 1.5], [0, 0, 380, 640, 560, 420])
def gc_lab(r): return gc_density(r) * 0.035
cells, kind = [], []
xs = np.arange(DOOR[0] - HALF - 90, DOOR[0] + HALF + 90, 6.0); ys = np.arange(DOOR[1] - HALF - 90, DOOR[1] + HALF + 90, 6.0)
for x in xs:
    for y in ys:
        r = math.hypot(x, y)
        for _ in range(rng.poisson(sb_density(r) * 36e-6)): cells.append([x + rng.uniform(0, 6), y + rng.uniform(0, 6)]); kind.append(3)
        for _ in range(rng.poisson(gc_lab(r) * 36e-6)): cells.append([x + rng.uniform(0, 6), y + rng.uniform(0, 6)]); kind.append(int(rng.choice(3, p=[0.72, 0.2, 0.08])))
cells = np.array(cells); kind = np.array(kind)
print('labelled neurons', len(cells), dict(zip(*np.unique(kind, return_counts=True))))
def cuntz(root, pts, bf):
    """greedy minimum spanning tree with the cost |p - n| + bf * (path length from the root to n + |p - n|)"""
    nodes = [root]; par = [-1]; plen = [0.0]
    free = list(range(len(pts)))
    PT = np.array(pts)
    while free:
        F = PT[free]; Nn = np.array(nodes)
        d = np.linalg.norm(F[:, None, :] - Nn[None, :, :], axis=2)
        c = d + bf * (np.array(plen)[None, :] + d)
        k = np.unravel_index(np.argmin(c), c.shape); fi, ni = k
        nodes.append(F[fi]); par.append(ni); plen.append(plen[ni] + d[fi, ni]); free.pop(fi)
    return np.array(nodes), np.array(par)
segs = []           # (x0, y0, x1, y1, width um, weight)
somas = []          # (x, y, radius, weight)
for (x, y), k in zip(cells, kind):
    ecc = math.hypot(x, y) / 1000
    if k == 0: R, n, bf, sr = 3.5 + 7 * ecc, 10, 0.55, 4.5
    elif k == 1: R, n, bf, sr = 12 + 22 * ecc, 42, 0.4, 7.0
    elif k == 2: R, n, bf, sr = 10 + 18 * ecc, 30, 0.5, 5.5
    else: R, n, bf, sr = 42 + 30 * ecc, 120, 0.75, 4.6
    ang = rng.uniform(0, 2 * np.pi, n)
    rad = R * (rng.uniform(0.02, 1, n) ** (0.62 if k == 3 else 0.5))
    pts = np.stack([x + rad * np.cos(ang), y + rad * np.sin(ang)], 1)
    N_, par = cuntz(np.array([x, y]), pts, bf)
    depth = np.zeros(len(N_))
    for i in range(1, len(N_)): depth[i] = depth[par[i]] + np.linalg.norm(N_[i] - N_[par[i]])
    dm = depth.max() + 1e-6
    for i in range(1, len(N_)):
        w = max(0.3, (1.2 if k == 1 else 0.85) * (1 - depth[i] / dm) + 0.3)
        segs.append((*N_[par[i]], *N_[i], w, 0.9 if k == 3 else 1.0))
        if k == 3 and depth[i] > 0.62 * dm:                         # varicosities on the distal third of starburst dendrites
            L = np.linalg.norm(N_[i] - N_[par[i]])
            for t in np.arange(rng.uniform(0, 3), L, 3.2): q = N_[par[i]] + (N_[i] - N_[par[i]]) * t / max(L, 1e-6); somas.append((q[0], q[1], 0.55, 0.9))
    somas.append((x, y, sr, 0.55 if k == 3 else 0.8))
    if k != 3:                                                              # the axon, faint: it runs in the nerve-fibre layer above, out of focus
        L = DOOR[0] + HALF + 90 - x; nseg = max(4, int(L / 25))
        yb = round((y - 40) / 22) * 22 + 40 + rng.normal(0, 2.0)
        px, py = x, y
        for i in range(nseg):
            nx = px + L / nseg; ny = py + (yb - py) * min(1, 0.35 + i * 0.25) + rng.normal(0, 0.6)
            segs.append((px, py, nx, ny, 0.55, 0.06)); px, py = nx, ny
segs = np.array(segs); somas = np.array(somas)
print('dendrite and axon segments', len(segs))
def raster(box, n, blur_um):
    x0, y0, size = box; px = size / n
    img = np.zeros((n, n), np.float32)
    # segments: sample along each one every quarter pixel
    for s in segs:
        L = math.hypot(s[2] - s[0], s[3] - s[1]); m = max(2, int(L / (px * 0.25)))
        t = np.linspace(0, 1, m); X = s[0] + t * (s[2] - s[0]); Y = s[1] + t * (s[3] - s[1])
        ix = ((X - x0) / px).astype(int); iy = ((y0 + size - Y) / px).astype(int)
        ok = (ix >= 0) & (ix < n) & (iy >= 0) & (iy < n)
        np.add.at(img, (iy[ok], ix[ok]), s[5] * s[4] * (px * 0.25) / px)
    for (x, y, r, w) in somas:
        cx_, cy_ = (x - x0) / px, (y0 + size - y) / px; rp = r / px
        if cx_ < -rp or cy_ < -rp or cx_ > n + rp or cy_ > n + rp: continue
        i0, i1 = max(0, int(cy_ - rp - 1)), min(n, int(cy_ + rp + 2)); j0, j1 = max(0, int(cx_ - rp - 1)), min(n, int(cx_ + rp + 2))
        yy, xx = np.mgrid[i0:i1, j0:j1]; d = np.hypot(xx + 0.5 - cx_, yy + 0.5 - cy_)
        img[i0:i1, j0:j1] += 1.6 * w * np.clip(rp + 0.5 - d, 0, 1) * (1 - 0.35 * (d / max(rp, 1e-6)) ** 2)
    img = gaussian_filter(img, blur_um / px)
    return img
L0 = raster((DOOR[0] - HALF, DOOR[1] - HALF, 2 * HALF), 2048, 0.7)
L1b = (DOOR[0] - 128, DOOR[1] - 128, 256.0); L1 = raster(L1b, 2048, 0.35)
bg = 0.004
lo, hi = -2.6, 1.0
enc = lambda img: (np.clip((np.log10(img + bg) - lo) / (hi - lo), 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(enc(L0)).save(O + 'w12_L0.webp', 'WEBP', quality=92, method=6)
Image.fromarray(enc(L1)).save(O + 'w12_L1.webp', 'WEBP', quality=92, method=6)
# ---------------- power spectra: the neurons at the hand-off against World 1 ----------------
def pk(img, size):
    f = np.abs(np.fft.fftshift(np.fft.fft2(img - img.mean()))) ** 2; n = img.shape[0]
    ky, kx = np.mgrid[-n // 2:n // 2, -n // 2:n // 2]; k = np.hypot(kx, ky) / size
    kb = np.logspace(np.log10(1 / size * 2), np.log10(n / size / 3), 24); idx = np.digitize(k.ravel(), kb)
    p = np.array([f.ravel()[idx == i].mean() if (idx == i).any() else np.nan for i in range(1, len(kb))])
    return np.sqrt(kb[1:] * kb[:-1]), p
w1 = np.asarray(Image.open(O + 'w1_L0.webp').convert('L')).astype(np.float32)
M = json.load(open('/home/claude/zoom/src4/manifest.json'))
e0, e1 = M['w1']['enc']; d1 = 10 ** (e0 + w1 / 255 * (e1 - e0))
kw, pw = pk(d1, 500.0)
kn, pn = pk(L0, 2 * HALF)
sl = lambda k, p, a, b: np.polyfit(np.log10(k[(k > a) & (k < b)]), np.log10(p[(k > a) & (k < b)]), 1)[0]
# compare over the same span of the picture: wavelengths 1/60 to 1/6 of the view at the hand-off (view ~700 Mpc/h ~ 160 um)
s_web = sl(kw, pw, 4 / 700, 40 / 700); s_neu = sl(kn, pn, 4 / 250, 40 / 250)
print('power-spectrum slopes (log P vs log k): web', round(float(s_web), 2), '; neurons', round(float(s_neu), 2))
meta = {'rec': b64(rb), 'n': len(P), 'cones': int(len(cones)), 'rods': int(len(rods)), 'S': int((typ == 3).sum()), 'pack': 0.02,
        'door': DOOR.tolist(), 'L0': 'data/w12_L0.webp', 'L1': 'data/w12_L1.webp', 'L0box': [DOOR[0] - HALF, DOOR[1] - HALF, 2 * HALF], 'L1box': list(L1b),
        'enc': [lo, hi], 'neurons': int(len(cells)), 'kinds': [int((kind == i).sum()) for i in range(4)], 'pkSlope': [round(float(s_web), 2), round(float(s_neu), 2)],
        'note': 'um from the foveola; x toward the nose; receptors: int16 x, y (0.02 um), u8 size (0.05 um), u8 type (0 rod, 1 L, 2 M, 3 S), u8 brightness'}
json.dump(meta, open(O + 'w11_cells.json', 'w'), separators=(',', ':'))
import os; print({f: round(os.path.getsize(O + f) / 1e3) for f in ('w11_cells.json', 'w12_L0.webp', 'w12_L1.webp')}, 'kB')
