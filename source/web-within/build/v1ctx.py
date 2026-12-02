"""World 12: a block of human primary visual cortex (V1) at the occipital pole, where the foveola's image arrives,
filled with real reconstructed human neurons (NeuroMorpho.Org; fetched as standardized SWC and thinned to 0.3 um).

Space (micrometres): x along the cortical surface (screen right), y radial (toward the pia, screen up), z through
the block (toward the viewer). Origin: mid-depth in the column onto which Saturn's image (the foveola) maps; its signal arrives in layer 4C just below.

Layers: total thickness 2.1 mm (von Economo & Koskinas give 1.8-2.3 mm for area OC; BigBrain 1.67-2.86 mm in the
calcarine sulcus), layer IV broad and III thin (Wagstyl et al. 2020), the stria of Gennari (IVB) about halfway
down (Kleinnijenhuis et al. 2013). Sublayer fractions follow the primate pattern (Lund 1973)."""
import json, math, struct, sys, numpy as np
sys.path.insert(0, '/home/claude/v1data')
from morph import load_cells, chains, seglen
OUT = '/home/claude/zoom/out4/data/'
rng = np.random.default_rng(20261126)

T = 2100.0
LAY = [('1', 0, 168), ('2', 168, 294), ('3', 294, 798), ('4A', 798, 882), ('4B', 882, 1113), ('4Ca', 1113, 1281),
       ('4Cb', 1281, 1449), ('5', 1449, 1701), ('6', 1701, 2100)]
LD = {k: (a, b) for k, a, b in LAY}
DOOR_DEPTH = 1050.0                     # mid-depth (lower 4B, just above 4C): the column at x = 0 represents the foveola
RCURV = 30000.0                          # gentle curvature of the occipital surface
XH = 3000.0                              # half-width of the block
ZH = 150.0                               # half-thickness (a 300 um slab, cleared)
def y_of(depth, x): return DOOR_DEPTH - depth - x * x / (2 * RCURV)

cells = load_cells()
SEL = {s['id']: s for s in json.load(open('/home/claude/v1data/selection.json'))}

# ---------------- orientation: apical dendrite toward the pia (+y) ----------------
def rot_to_y(n):
    n = n / np.linalg.norm(n); y = np.array([0.0, 1.0, 0.0]); v = np.cross(n, y); s = np.linalg.norm(v); c = float(n @ y)
    if s < 1e-9: return np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / s; a = math.atan2(s, c)
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def oriented(c):
    chs = chains(c); tag = SEL[c['id']]['tag']
    ap = [P[:, :3] for t, P in chs if t == 4]
    R = np.eye(3)
    if ap:
        R = rot_to_y(np.vstack(ap).mean(0))
    elif 'pyr' in tag:
        D = np.vstack([P[:, :3] for t, P in chs if t in (3, 4)] or [np.zeros((1, 3))])
        if len(D) > 10:
            w, V = np.linalg.eigh(np.cov(D.T)); ax = V[:, -1]
            if (D @ ax).max() < -(D @ ax).min(): ax = -ax
            R = rot_to_y(ax)
    return [(t, np.c_[P[:, :3] @ R.T, P[:, 3]]) for t, P in chs]

def r90(chs, types):
    pts = [P for t, P in chs if t in types]
    if not pts: return 0.0
    A = np.vstack(pts); return float(np.quantile(np.hypot(A[:, 0], A[:, 2]), 0.9))
def apical_top(chs):
    pts = [P for t, P in chs if t == 4]
    return float(np.vstack(pts)[:, 1].max()) if pts else 0.0

def cut_axon(chs, maxlen):
    """keep an axon only up to maxlen of path from where it starts (a filled pyramidal cell's axon, as far as a slice keeps it)"""
    out = []; budget = maxlen
    for t, P in chs:
        if t != 2: out.append((t, P)); continue
        if budget <= 0: continue
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1))]
        k = int(np.searchsorted(d, budget)); keep = P[:max(2, min(len(P), k + 1))]
        budget -= float(d[min(len(d) - 1, k)]); out.append((t, keep))
    return out

# ---------------- the library ----------------
LIB = []
for i, c in cells.items():
    s = SEL[i]; tag = s['tag']; chs = oriented(c)
    kind = 'astro' if 'astro' in tag else ('in' if 'IN' in tag else 'pyr')
    e = dict(id=i, nm=c['nm'], ar=c['ar'], tag=tag, kind=kind, chs=chs, soma=float(c['soma'][3]),
             top=apical_top(chs), rb=r90(chs, (3,)), reg=s['reg'], ty=s['ty'], doi=s['doi'], stain=s['stain'])
    LIB.append(e)
def pool(f): return [e for e in LIB if f(e)]
V1 = pool(lambda e: e['tag'] == 'V1 L2/3 pyr')
V2 = pool(lambda e: e['tag'] == 'V2 L2/3 pyr')
V2deep = pool(lambda e: e['tag'] == 'V2 L5/6 pyr')
T23 = pool(lambda e: e['tag'] == 'L2/3 pyr')
L4p = pool(lambda e: e['tag'] == 'L4 pyr')
L5p = pool(lambda e: e['tag'] in ('L5 pyr', 'L5/6 pyr'))
L6p = pool(lambda e: e['tag'] == 'L6 pyr')
INs = pool(lambda e: e['kind'] == 'in' and e['tag'] in ('IN', 'occ IN', 'L1-3 IN') and 'rosehip' not in e['ty'] and 'neurogliaform' not in e['ty'])
L1in = pool(lambda e: e['tag'] == 'L1 IN' or 'rosehip' in e['ty'] or 'neurogliaform' in e['ty'] or 'layer 1' in e['reg'])
L4in = pool(lambda e: e['tag'] == 'L4 IN')
AST = pool(lambda e: e['kind'] == 'astro')
RB_V1 = float(np.median([e['rb'] for e in V1]))         # the human V1 cells' basal span sets the size of the others
print('library', len(LIB), 'V1 basal R90', round(RB_V1, 1))

# ---------------- spiny stellate stand-ins for 4C: basal arbors of human visual-cortex pyramids ----------------
def clip_ball(chs, R):
    out = []
    for t, P in chs:
        inside = np.linalg.norm(P[:, :3], axis=1) < R
        run = []
        for k in range(len(P)):
            if inside[k]: run.append(P[k])
            elif run:
                if len(run) > 1: out.append((t, np.array(run)))
                run = []
        if len(run) > 1: out.append((t, np.array(run)))
    return out
def stellate_from(e):
    chs = clip_ball([(3, P) for t, P in e['chs'] if t == 3], 1.35 * max(e['rb'], 60))
    ax = [(2, P) for t, P in e['chs'] if t == 2]
    chs += cut_axon(ax, 220.0)
    return chs

used = {}
def take(p, maxuse=4):
    for _ in range(40):
        e = p[rng.integers(len(p))]
        if used.get(e['id'], 0) < maxuse: used[e['id']] = used.get(e['id'], 0) + 1; return e
    return p[rng.integers(len(p))]

INST = []                     # placed cells
def place(e, layer, chs=None, scale=1.0, kind=None, label=None, depth=None, x=None, bright=None):
    a, b = LD[layer]
    for _ in range(200):
        d = depth if depth is not None else rng.uniform(a + 8, b - 8)
        xx = x if x is not None else rng.uniform(-XH, XH)
        z = rng.uniform(-ZH, ZH)
        ok = all((q['x'] - xx) ** 2 + (q['d'] - d) ** 2 + (q['z'] - z) ** 2 > 22.0 ** 2 for q in INST[-400:])
        if ok: break
    th = rng.uniform(-0.6, 0.6); mir = rng.random() < 0.5
    INST.append(dict(e=e, chs=chs if chs is not None else e['chs'], s=scale, x=xx, d=d, z=z, th=th, mir=mir, layer=layer,
                     kind=kind or e['kind'], label=label, b=bright if bright is not None else rng.uniform(0.55, 1.0)))

def fit_pyr(pl, layer, top_lo, top_hi, n, smin=0.62, smax=1.18, maxuse=4, axcut=420.0, basal_norm=True):
    placed = 0; tries = 0
    while placed < n and tries < n * 60:
        tries += 1; e = take(pl, maxuse)
        if e['top'] < 60: continue
        a, b = LD[layer]; d = rng.uniform(a + 8, b - 8); top = rng.uniform(top_lo, top_hi)
        s = (d - top) / e['top']                          # the apical tuft ends at 'top' below the pia
        if basal_norm and e['rb'] > 0 and s > 0: s = min(s, math.sqrt(s * min(1.25, RB_V1 / e['rb'] * 1.1)))
        if not (smin <= s <= smax): used[e['id']] -= 1; continue
        place(e, layer, chs=cut_axon(e['chs'], axcut), scale=s, depth=d); placed += 1
    return placed

n = {}
# layers 2 and 3: the human V1 cells, human V2 (area 18) cells, and human temporal-cortex cells scaled to V1's size
n['L2/3 V1'] = fit_pyr(V1, '3', 25, 90, 18, maxuse=7)
n['L2 V1'] = fit_pyr(V1, '2', 15, 60, 4, maxuse=6)
n['L2/3 V2'] = fit_pyr(V2, '3', 20, 110, 88, smin=0.6, smax=1.3, maxuse=4) + fit_pyr(V2, '2', 10, 60, 38, smin=0.5, smax=1.3, maxuse=4)
n['L2/3 temporal'] = fit_pyr(T23, '3', 20, 90, 42, maxuse=2)
n['4A'] = fit_pyr(V2 + V1, '4A', 30, 140, 13, smin=0.55, smax=1.3)
n['4B'] = fit_pyr(L4p + V1, '4B', 30, 160, 20, smin=0.5, smax=1.2)
n['5'] = fit_pyr(L5p + V2deep, '5', 30, 380, 52, smin=0.5, smax=1.25, maxuse=5)
n['6'] = fit_pyr(L6p + L5p + V2deep, '6', 1000, 1420, 58, smin=0.4, smax=1.3, maxuse=5)
# Meynert cells: the largest human layer-V pyramids, on the border of layers 5 and 6
big = sorted(L5p + L6p, key=lambda e: -e['soma'])[:4]
for k, e in enumerate(big):
    d = rng.uniform(1675, 1712); s = max(0.55, min(1.3, (d - rng.uniform(150, 500)) / max(e['top'], 300)))
    place(e, '5', chs=cut_axon(e['chs'], 600), scale=s, depth=d, label='meynert' if k == 0 else None, bright=1.0)
# 4C: spiny stellate stand-ins, densest where the image of the fovea arrives
ST = [stellate_from(e) for e in V1 + V2 + T23]
ST_src = V1 + V2 + T23
for layer, cnt in (('4Ca', 78), ('4Cb', 95), ('4B', 18)):
    for k in range(cnt):
        j = rng.integers(len(ST)); e = ST_src[j]
        s = min(1.1, max(0.45, rng.uniform(88, 108) / max(e['rb'], 40)))
        x = rng.normal(0, 900) if rng.random() < 0.45 else None
        if x is not None and abs(x) > XH: x = None
        place(e, layer, chs=ST[j], scale=s, kind='stel', x=x)
# interneurons
# (GABA cells are just under a fifth of the neurons in primate V1, fewer than the quarter found elsewhere in the cortex:
#  Hendry et al. 1987, J Neurosci 7, 1503; human temporal and frontal cortex, a quarter to a third: Loomba et al. 2022)
for layer, cnt in (('2', 11), ('3', 30), ('4A', 4), ('4B', 7), ('5', 14), ('6', 12)):
    for k in range(cnt): place(take(INs, 4), layer, chs=None, scale=1.0)
for layer, cnt in (('4Ca', 6), ('4Cb', 6)):
    for k in range(cnt): place(take(L4in, 2), layer, scale=1.0)
for k in range(20):
    e = take(L1in, 3); lab = 'rosehip' if ('rosehip' in e['ty'] and not any(q.get('label') == 'rosehip' for q in INST)) else None
    place(e, '1', scale=1.0, label=lab, x=rng.uniform(-450, 450) if lab else None)     # the labelled one near the column's middle
# protoplasmic astrocytes of human V1 (GFAP/vimentin; Mechawar lab), spread through the grey matter
for layer, cnt in (('1', 8), ('2', 5), ('3', 15), ('4B', 5), ('4Ca', 5), ('4Cb', 5), ('5', 8), ('6', 10)):
    for k in range(cnt): place(take(AST, 8), layer, scale=1.0, bright=rng.uniform(0.35, 0.6))
print('placed', len(INST), n)

# ---------------- into the block's coordinates ----------------
TYPE = {2: 0, 3: 1, 4: 2, 7: 3}
def transform(q):
    """-> list of (segtype, P[n,4]) in block coordinates, cut at the pia (nothing leaves the brain)"""
    best = None
    for flip in ((False, True) if q['kind'] in ('in', 'astro') else (False,)):
        segs = transform1(q, flip)
        over = max([float((P[:, 1] - (DOOR_DEPTH - P[:, 0] ** 2 / (2 * RCURV))).max()) for _, P in segs] or [0])
        if best is None or over < best[0]: best = (over, segs)
    out = []
    for ty, P in best[1]:
        ok = (P[:, 1] < DOOR_DEPTH - P[:, 0] ** 2 / (2 * RCURV) - 2.0) & (P[:, 1] > y_of(T + 900, 0.0))
        run = []
        for k in range(len(P)):
            if ok[k]: run.append(P[k])
            elif run:
                if len(run) > 1: out.append((ty, np.array(run)))
                run = []
        if len(run) > 1: out.append((ty, np.array(run)))
    return out
def transform1(q, flip):
    c, s_ = math.cos(q['th']), math.sin(q['th'])
    tilt = math.atan2(q['x'], RCURV)                       # follow the surface normal
    ct, st = math.cos(-tilt), math.sin(-tilt)
    y0 = y_of(q['d'], q['x'])
    out = []
    for t, P in q['chs']:
        X = P[:, 0] * q['s']; Y = P[:, 1] * q['s'] * (-1 if flip else 1); Z = P[:, 2] * q['s']
        if q['mir']: X = -X
        X, Z = c * X + s_ * Z, -s_ * X + c * Z
        X, Y = ct * X - st * Y, st * X + ct * Y
        R = P[:, 3] * (q['s'] ** 0.5)
        ty = TYPE.get(t, 1)
        if q['kind'] == 'stel' and ty == 1: ty = 4
        if q['kind'] == 'in' and ty in (1, 2): ty = 5
        out.append((ty, np.c_[X + q['x'], Y + y0, Z + q['z'], R]))
    return out

def rdp(P, eps):
    if len(P) < 3: return P
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); A = P[a, :3]; B = P[b, :3]; d = B - A; L2 = float(d @ d)
        Q = P[a + 1:b, :3] - A
        u = np.clip((Q @ d) / L2, 0, 1) if L2 > 0 else np.zeros(len(Q))
        e = np.linalg.norm(Q - u[:, None] * d, axis=1)
        if len(e) and e.max() > eps: k = a + 1 + int(e.argmax()); keep[k] = True; st += [(a, k), (k, b)]
    return P[keep]

LIM = 3270.0
def smooth_r(P):
    if len(P) < 4: return P
    r = P[:, 3].copy(); k = np.array([1, 2, 3, 2, 1], float); k /= k.sum()
    rp = np.r_[np.repeat(r[0], 2), r, np.repeat(r[-1], 2)]
    P = P.copy(); P[:, 3] = np.convolve(rp, k, 'valid'); return P
def pack(segs, bright, spiny):
    """points: int16 x,y,z (0.1 um), uint8 radius (x20), uint8 flag: bit7 segment to next, bits4-6 type, bit3 spiny, bits0-2 brightness"""
    rows = []
    for ty, P in segs:
        P = P[(np.abs(P[:, 0]) < LIM) & (np.abs(P[:, 1]) < LIM) & (np.abs(P[:, 2]) < LIM)]
        if len(P) < 2: continue
        for k in range(len(P)):
            nxt = 1 if k < len(P) - 1 else 0
            sp = 1 if (spiny and ty in (1, 2, 4)) else 0
            rows.append((int(round(P[k, 0] * 10)), int(round(P[k, 1] * 10)), int(round(P[k, 2] * 10)),
                         int(min(255, max(1, round(P[k, 3] * 20)))), (nxt << 7) | (ty << 4) | (sp << 3) | bright))
    return rows

order = sorted(range(len(INST)), key=lambda k: INST[k]['x'])
fine, coarse, somas, table, labels = [], [], [], [], []
for k in order:
    q = INST[k]; segs = transform(q); br = int(min(7, max(0, round(q['b'] * 7))))
    spiny = q['kind'] in ('pyr', 'stel')
    f0, c0 = len(fine), len(coarse)
    segs = [(ty, smooth_r(rdp(P, 0.8 if ty == 0 else 0.4))) for ty, P in segs]
    fine += pack(segs, br, spiny)
    cs = [(ty, rdp(P, 1.4 if ty != 0 else 2.5)) for ty, P in segs]
    coarse += pack(cs, br, spiny)
    xs = [P[:, 0] for _, P in segs]; xa = np.concatenate(xs) if xs else np.array([q['x']])
    y0 = y_of(q['d'], q['x'])
    sr = q['e']['soma'] * q['s'] ** 0.5 if q['kind'] != 'astro' else q['e']['soma'] * 0.8
    kind = {'pyr': 0, 'stel': 1, 'in': 2, 'astro': 3}[q['kind']]
    somas.append((int(round(q['x'] * 10)), int(round(y0 * 10)), int(round(q['z'] * 10)), int(min(255, round(sr * 5))), (kind << 4) | br))
    table.append((float(q['x']), f0, len(fine), c0, len(coarse), float(xa.min()), float(xa.max())))
    if q.get('label'): labels.append(dict(kind=q['label'], p=[round(q['x'], 1), round(y0, 1), round(q['z'], 1)], id=q['e']['id'], nm=q['e']['nm'], ar=q['e']['ar']))
print('points fine', len(fine), 'coarse', len(coarse), 'cells', len(somas))

# a labelled human V1 cell for the plate: the brightest V1 pyramid near the middle
v1i = [k for k in order if INST[k]['e']['tag'] == 'V1 L2/3 pyr']
if v1i:
    k = min(v1i, key=lambda k: abs(INST[k]['x']) + 0.3 * abs(INST[k]['d'] - 600)); q = INST[k]
    labels.append(dict(kind='v1pyr', p=[round(q['x'], 1), round(y_of(q['d'], q['x']), 1), round(q['z'], 1)], id=q['e']['id'], nm=q['e']['nm'], ar=q['e']['ar']))
for want in ('astro', 'stel'):
    ks = [k for k in order if INST[k]['kind'] == want and abs(INST[k]['x']) < 700]
    if ks:
        k = ks[len(ks) // 2]; q = INST[k]
        labels.append(dict(kind=want, p=[round(q['x'], 1), round(y_of(q['d'], q['x']), 1), round(q['z'], 1)], id=q['e']['id'], nm=q['e']['nm'], ar=q['e']['ar']))

# ---------------- nuclear counterstain: one optical section, 24 um thick ----------------
DENS = {'1': (8e3, 25e3), '2': (75e3, 40e3), '3': (55e3, 38e3), '4A': (80e3, 40e3), '4B': (40e3, 38e3), '4Ca': (95e3, 40e3),
        '4Cb': (130e3, 40e3), '5': (40e3, 40e3), '6': (65e3, 45e3)}         # neurons, glia per mm^3 (approximate)
NSZ = {'1': 8.5, '2': 9.0, '3': 10.5, '4A': 8.5, '4B': 9.5, '4Ca': 8.0, '4Cb': 7.4, '5': 11.0, '6': 9.5}
nuc = []
zt = 12.0
for L, a, b in LAY:
    nn, ng = DENS[L]; area = (2 * XH + 400) * (b - a) * (2 * zt) * 1e-9
    for cnt, isn in ((int(nn * area), True), (int(ng * area), False)):
        x = rng.uniform(-XH - 200, XH + 200, cnt); d = rng.uniform(a, b, cnt); z = rng.uniform(-zt, zt, cnt)
        for i in range(cnt):
            sz = rng.normal(NSZ[L], 1.1) if isn else rng.normal(5.6, 0.7)
            el = rng.uniform(0.0, 0.25) if isn else rng.uniform(0.1, 0.5)
            ang = rng.uniform(0, math.pi); br = rng.uniform(0.6, 1.0) if isn else rng.uniform(0.9, 1.3)
            nuc.append((x[i], y_of(d[i], x[i]), z[i], sz, el, ang, br))
# white matter: oligodendrocytes in rows along the fibres, below layer 6
for row in range(int(0.65 * 2 * XH * 2 * zt * 1e-9 * 55e3 / 6)):
    x0 = rng.uniform(-XH - 200, XH + 200); d0 = rng.uniform(T + 15, T + 650); z0 = rng.uniform(-zt, zt)
    for j in range(rng.integers(3, 9)):
        x = x0 + j * rng.uniform(9, 13)
        nuc.append((x, y_of(d0, x) + rng.normal(0, 1.5), z0 + rng.normal(0, 1.5), rng.normal(5.8, 0.6), rng.uniform(0.0, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(0.9, 1.25)))
nuc = [n_ for n_ in nuc if abs(n_[0]) < LIM]
print('nuclei', len(nuc))

# ---------------- write ----------------
def bytes_points(rows):
    a = np.zeros(len(rows), dtype=[('x', '<i2'), ('y', '<i2'), ('z', '<i2'), ('r', 'u1'), ('f', 'u1')])
    if rows:
        A = np.array(rows, dtype=np.int64); a['x'], a['y'], a['z'], a['r'], a['f'] = A[:, 0], A[:, 1], A[:, 2], A[:, 3], A[:, 4]
    return a.tobytes()
def bytes_nuc(rows):
    a = np.zeros(len(rows), dtype=[('x', '<i2'), ('y', '<i2'), ('z', '<i2'), ('s', 'u1'), ('f', 'u1')])
    A = np.array(rows)
    a['x'] = np.round(A[:, 0] * 10); a['y'] = np.round(A[:, 1] * 10); a['z'] = np.round(A[:, 2] * 10)
    a['s'] = np.clip(np.round(A[:, 3] * 10), 1, 255)
    a['f'] = (np.clip(np.round(A[:, 4] * 15 / 0.5), 0, 15).astype(int) << 4) | (np.clip(np.round(A[:, 5] / math.pi * 15), 0, 15).astype(int))
    return a.tobytes(), np.clip(np.round(A[:, 6] / 1.3 * 255), 0, 255).astype('u1').tobytes()
parts = {}
parts['fine'] = bytes_points(fine); parts['coarse'] = bytes_points(coarse)
parts['soma'] = bytes_points(somas)
tab = np.array(table, dtype=np.float64)
parts['tab'] = np.c_[tab[:, 0], tab[:, 5], tab[:, 6]].astype('<f4').tobytes() + tab[:, 1:5].astype('<u4').tobytes()
parts['nuc'], parts['nucb'] = bytes_nuc(nuc)
off = 0; idx = {}; blob = b''
for k in ('fine', 'soma', 'tab', 'nuc', 'nucb'):              # the lighter level is made at load time
    pad = (-len(blob)) % 8; blob += b'\0' * pad
    idx[k] = [len(blob), len(parts[k])]; blob += parts[k]
import base64
open(OUT + 'w12_ctx.txt', 'w').write(base64.b64encode(blob).decode())      # artifacts serve text, not raw binary

# credits: every reconstruction that appears, by archive and paper
used_ids = sorted({q['e']['id'] for q in INST})
arch = {}
for i in used_ids:
    s = SEL[i]; arch.setdefault(s['ar'], {'n': 0, 'doi': set(), 'reg': set(), 'stain': set()})
    a = arch[s['ar']]; a['n'] += 1; a['doi'].update([d for d in s['doi'].split(',') if d]); a['reg'].add(s['reg'].split('/')[1] if '/' in s['reg'] else s['reg']); a['stain'].add(s['stain'])
cred = [dict(ar=k, n=v['n'], doi=sorted(v['doi']), reg=sorted(v['reg']), stain=sorted(v['stain'])) for k, v in sorted(arch.items(), key=lambda kv: -kv[1]['n'])]
meta = dict(bin='data/w12_ctx.txt', idx=idx, nFine=len(fine), nCoarse=len(coarse), nCells=len(somas), nNuc=len(nuc),
            layers=[[k, a, b] for k, a, b in LAY], doorDepth=DOOR_DEPTH, rcurv=RCURV, xh=XH, zh=ZH, thick=T,
            labels=labels, credits=cred, nMorph=len(used_ids))
# provenance: the source reconstruction of every placed cell, in the order of the cell table (BIO-01)
meta['cellSource'] = [[q['e']['id'], q['e']['nm'], q['e']['ar'], round(float(q['s']), 3), bool(q.get('mir'))] for q in INST]
meta['cellSourceFields'] = ['neuromorpho_id', 'neuron_name', 'archive', 'scale_applied', 'mirrored']
json.dump(meta, open(OUT + 'w12_ctx.json', 'w'), separators=(',', ':'))
print('bin MB', round(len(blob) / 1e6, 2), 'morphologies used', len(used_ids))
for c in cred: print(' ', c['ar'], c['n'], c['reg'], c['doi'])
