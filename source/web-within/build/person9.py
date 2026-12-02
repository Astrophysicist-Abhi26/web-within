"""World 9: the stargazer. A young adult lying on a straw mat on the lawn in front of the Main Building, face up, looking at
Saturn (74 degrees up, almost overhead at 20:00 IST). Body: the MakeHuman base mesh (CC0, makehumancommunity/makehuman,
data/3dobjs/base.obj) shaped as a young man with MakeHuman's own CC0 targets (the mean of its African, Asian and Caucasian
young-male targets, MakeHuman's default mix). Clothes are regions of the body: a light cotton kurta with half sleeves and
dark trousers; bare feet; short black hair from the hair helper's cap. The eyes are the base mesh's eyeballs; World 10 takes
over from the right eye. Output: data/w9_person.json (mesh in the campus ENU frame, the eye's frame for World 10)."""
import json, math, base64, numpy as np
MH = '/home/claude/makehumancommunity/makehuman/makehuman/data/'
O = '/home/claude/zoom/out4/data/'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
# ---------------- base mesh and targets ----------------
V, F, G, cur = [], [], [], None
for line in open(MH + '3dobjs/base.obj'):
    if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith('g '): cur = line.split()[1]
    elif line.startswith('f '): F.append([int(x.split('/')[0]) - 1 for x in line.split()[1:]]); G.append(cur)
V = np.array(V, np.float64); F = np.array(F); G = np.array(G)
def target(name, w):
    for line in open(MH + 'targets/' + name):
        if line[0] == '#' or not line.strip(): continue
        a = line.split(); V[int(a[0])] += w * np.array([float(a[1]), float(a[2]), float(a[3])])
for eth in ('african', 'asian', 'caucasian'): target(f'macrodetails/{eth}-male-young.target', 1.0 / 3.0)
J = {}
for f, g in zip(F, G):
    if g.startswith('joint-'): J.setdefault(g, set()).update(f)
jp = lambda k: V[list(J[k])].mean(0)
print('height', round(float(V[:, 1].max() - V[:, 1].min()) * 0.1, 3), 'm')
# ---------------- which faces to keep, and what each is made of ----------------
keep = np.isin(G, ['body', 'helper-l-eye', 'helper-r-eye', 'helper-hair']) | np.char.startswith(G.astype(str), 'helper-l-eyelashes') | np.char.startswith(G.astype(str), 'helper-r-eyelashes')
SKIN, SHIRT, TROUSERS, HAIR, EYE, LASH, MAT = 20, 21, 22, 23, 24, 25, 26
def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t
segs = {'spine': (jp('joint-pelvis'), jp('joint-neck')), 'head': (jp('joint-neck'), jp('joint-head-2'))}
for s in 'lr':
    segs[f'{s}ua'] = (jp(f'joint-{s}-shoulder'), jp(f'joint-{s}-elbow')); segs[f'{s}fa'] = (jp(f'joint-{s}-elbow'), jp(f'joint-{s}-hand'))
    segs[f'{s}th'] = (jp(f'joint-{s}-upper-leg'), jp(f'joint-{s}-knee')); segs[f'{s}sh'] = (jp(f'joint-{s}-knee'), jp(f'joint-{s}-ankle'))
    segs[f'{s}ft'] = (jp(f'joint-{s}-ankle'), jp(f'joint-{s}-toe-3-1'))
names = list(segs); D = np.stack([seg_dist(V, *segs[n])[0] for n in names], 1); T = np.stack([seg_dist(V, *segs[n])[1] for n in names], 1)
near = D.argmin(1); tt = T[np.arange(len(V)), near]
vmat = np.full(len(V), SKIN)
for i, n in enumerate(names):
    m = near == i
    if n == 'spine': vmat[m & (V[:, 1] > 0.80)] = SHIRT; vmat[m & (V[:, 1] <= 0.80)] = TROUSERS
    elif n.endswith('ua'): vmat[m & (tt < 0.5)] = SHIRT
    elif n.endswith('th'): vmat[m] = TROUSERS
    elif n.endswith('sh'): vmat[m & (tt < 0.93)] = TROUSERS
# a T-shirt to the hips (the mesh is the body itself, so loose cloth cannot be drawn); the neckline dips in front
neck = jp('joint-neck'); vmat[(vmat == SHIRT) & (V[:, 1] > neck[1] - 0.75) & (V[:, 2] > 0.55) & (np.abs(V[:, 0]) < 0.75)] = SKIN
# short black hair, cropped close: the scalp above the hairline (front), above the ears, and the back of the head
eyeY = jp('joint-l-eye')[1]
hairV = (V[:, 1] > eyeY + 0.78) | ((V[:, 2] < 0.95) & (V[:, 1] > eyeY + 0.02)) | ((V[:, 2] < 0.2) & (V[:, 1] > neck[1] + 0.55))
hairV &= ~((np.abs(V[:, 0]) > 0.70) & (V[:, 1] < eyeY + 0.2) & (V[:, 2] > -0.35))           # not the ears
vmat[(near == names.index('head')) & hairV] = HAIR
# face details as vertex weights: eyebrows (a band over each eye) and lips
eL, eR, mouth = jp('joint-l-eye'), jp('joint-r-eye'), jp('joint-mouth')
def brow(c):
    d = V - (c + np.array([0.0, 0.32, 0.05])); return np.exp(-((d[:, 0] / 0.42) ** 2 + (d[:, 1] / 0.085) ** 2)) * (V[:, 2] > c[2] - 0.35)
browW = np.clip(brow(eL) + brow(eR), 0, 1)
lips = mouth + np.array([0.0, 0.0, 0.48])
dl = V - lips; lipW = np.exp(-((dl[:, 0] / 0.27) ** 2 + (dl[:, 1] / 0.085) ** 2 + (dl[:, 2] / 0.25) ** 2))
fmat = np.array([np.bincount(vmat[f]).argmax() if g == 'body' else 0 for f, g in zip(F, G)])
fmat[np.isin(G, ['helper-l-eye', 'helper-r-eye'])] = EYE
fmat[np.char.startswith(G.astype(str), 'helper-l-eyelashes') | np.char.startswith(G.astype(str), 'helper-r-eyelashes')] = LASH
# short hair: only the cap of the hair helper above the ears and around the back of the head
hc = V[F].mean(1)
keep &= G != 'helper-hair'
# ---------------- lie down on the lawn, head away from the building, face up ----------------
th = math.atan2(8.1 - 13.6, 46.7 + 45.2); ca, sa = math.cos(th), math.sin(th)
U_, V_ = np.array([ca, sa, 0.0]), np.array([-sa, ca, 0.0])      # along the facade, and toward the front (north)
spot = 10.0 * U_ + 30.0 * V_                                     # on the lawn, between the facade and the statue
P = 0.1 * (V[:, 0:1] * U_ + V[:, 1:2] * V_ + V[:, 2:3] * np.array([0, 0, 1.0]))
P[:, 2] -= P[F[keep].ravel(), 2].min()                           # the back rests on the mat
P += spot
BL = json.load(open(O + 'blr.json')); CT = BL['campusTerrain']; N = CT['n']; half = CT['half']; st = 2 * half / (N - 1)
Hg = np.frombuffer(base64.b64decode(CT['dem']), '<u2').astype(np.float64).reshape(N, N) * CT['q'] - CT['off']
def hat(x, y):
    c = np.clip((x + half) / st, 0, N - 1.001); r = np.clip((half - y) / st, 0, N - 1.001); c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0
    return (1 - fr) * ((1 - fc) * Hg[r0, c0] + fc * Hg[r0, c0 + 1]) + fr * ((1 - fc) * Hg[r0 + 1, c0] + fc * Hg[r0 + 1, c0 + 1])
g0 = hat(*spot[:2]); MATT = 0.012
P[:, 2] += g0 + MATT + 0.004
# vertex normals (area-weighted) from the kept quads
Fk = F[keep]; Mk = fmat[keep]
Nrm = np.zeros_like(P)
for a, b, c in ((0, 1, 2), (0, 2, 3)):
    n = np.cross(P[Fk[:, b]] - P[Fk[:, a]], P[Fk[:, c]] - P[Fk[:, a]])
    for k in (a, b, c): np.add.at(Nrm, Fk[:, k], n)
Nrm /= np.maximum(np.linalg.norm(Nrm, axis=1, keepdims=True), 1e-12)
# eyeballs: smooth sphere normals so the iris can be drawn from them
eyes = {}
for side, grp in (('l', 'helper-l-eye'), ('r', 'helper-r-eye')):
    idx = np.unique(F[G == grp].ravel()); c = P[idx].mean(0); r = float(np.linalg.norm(P[idx] - c, axis=1).mean())
    Nrm[idx] = (P[idx] - c) / np.linalg.norm(P[idx] - c, axis=1, keepdims=True); eyes[side] = (c, r)
# ---------------- vertices: one per (vertex, material) so materials do not bleed ----------------
VV, II, remap = [], [], {}
def vid(i, m):
    k = (i, m)
    if k not in remap:
        remap[k] = len(VV); VV.append([*P[i], *Nrm[i], float(browW[i]), float(lipW[i]), 91000.0, float(m), 1.75])
    return remap[k]
for f, m in zip(Fk, Mk):
    a, b, c, d = (vid(i, m) for i in f); II += [a, b, c, a, c, d]
# the mat: a woven straw (chatai) mat, 2.0 x 1.2 m, 12 mm thick; uv = metres along and across
mc = spot + V_ * (P[:, :2].mean(0) @ V_[:2] - spot[:2] @ V_[:2]) * 0
mid = (P[Fk.ravel(), :2].max(0) + P[Fk.ravel(), :2].min(0)) / 2
def W(u, v, z): q = mid + u * U_[:2] + v * V_[:2]; return [q[0], q[1], z]
z0, z1 = g0 - 0.01, g0 + MATT
corners = [(-0.6, -1.0), (0.6, -1.0), (0.6, 1.0), (-0.6, 1.0)]
k0 = len(VV)
for u, v in corners: VV.append([*W(u, v, z1), 0, 0, 1, u, v, 91000.0, float(MAT), 0.0])
II += [k0, k0 + 1, k0 + 2, k0, k0 + 2, k0 + 3]
for i in range(4):
    (ua, va), (ub, vb) = corners[i], corners[(i + 1) % 4]; nn = np.array(W(ub - ua, vb - va, 0)) - np.array(W(0, 0, 0)); nn = np.array([nn[1], -nn[0], 0.0]); nn /= np.linalg.norm(nn)
    k = len(VV)
    for (uu, vv, zz) in ((ua, va, z0), (ub, vb, z0), (ub, vb, z1), (ua, va, z1)): VV.append([*W(uu, vv, zz), *nn, uu, vv, 91000.0, float(MAT), 0.0])
    II += [k, k + 1, k + 2, k, k + 2, k + 3]
# a red torch on the mat by his right shoulder, as astronomers carry: deep red light leaves the eye's dark adaptation alone
sh = P[list(J['joint-r-shoulder'])].mean(0)
TORCH = np.array([sh[0], sh[1], g0 + MATT]) - 0.17 * U_ + 0.05 * V_ + np.array([0, 0, 0.018])
tax = np.array(P9_face := (P[list(J['joint-head'])].mean(0))) - TORCH; tax /= np.linalg.norm(tax)
def tbox(c, ax, L, rad, kind):
    a1 = np.cross(ax, [0, 0, 1.0]); a1 /= np.linalg.norm(a1); a2 = np.cross(ax, a1)
    corners = lambda e: [c + e * ax * L / 2 + s1 * rad * a1 + s2 * rad * a2 for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A, Bc = corners(-1), corners(1)
    for i in range(4):
        j = (i + 1) % 4; nn = (a1 * [(-1, 1, 1, -1)[i] + (-1, 1, 1, -1)[j]][0] + a2 * [(-1, -1, 1, 1)[i] + (-1, -1, 1, 1)[j]][0]); nn /= np.linalg.norm(nn)
        k = len(VV)
        for q in (A[i], A[j], Bc[j], Bc[i]): VV.append([*q, *nn, 0.0, 0.0, 91000.0, float(kind), 0.0])
        II.extend([k, k + 1, k + 2, k, k + 2, k + 3])
    for cs, sg, kd in ((A, -1, kind), (Bc, 1, 28)):
        k = len(VV)
        for q in cs: VV.append([*q, *(sg * ax), 0.0, 0.0, 91000.0, float(kd), 0.0])
        II.extend([k, k + 1, k + 2, k, k + 2, k + 3])
tbox(TORCH, tax, 0.13, 0.016, 27)
TLENS = TORCH + tax * 0.066
VV = np.array(VV, np.float32); II = np.array(II, np.uint32)
# ---------------- the gaze: the right eye looks at Saturn; the eye's frame for World 10 ----------------
SKY = json.load(open(O + 'iisc_sky.json'))
sat = np.array(next(p['u'] for p in SKY['planets'] if p['n'] == 'Saturn')); sat /= np.linalg.norm(sat)
ce, re_ = eyes['r']
apex = ce + sat * re_                                            # the cornea's apex sits on the line of sight
ye = V_ - (V_ @ sat) * sat; ye /= np.linalg.norm(ye); xe = np.cross(ye, sat)
Meye = np.array([xe, ye, sat])                                   # rows: the eye's x (to the nose side for this eye), y (toward the brow), z (out of the eye)
out = {'v': b64(VV), 'i': b64(II), 'stride': 11, 'n': len(VV), 'eyeR': [round(float(x), 5) for x in ce], 'eyeL': [round(float(x), 5) for x in eyes['l'][0]],
       'eyeRad': round(re_, 5), 'apex': [round(float(x), 5) for x in apex], 'gaze': [round(float(x), 6) for x in sat], 'M': [round(float(x), 9) for x in Meye.ravel()],
       'centre': [round(float(x), 3) for x in [*mid, g0 + 0.1]], 'head': [round(float(x), 3) for x in (P[list(J['joint-head-2'])].mean(0))],
       'torch': [round(float(x), 4) for x in TLENS], 'torchAx': [round(float(x), 5) for x in tax], 'torchCd': 0.18,
       'note': 'MakeHuman base mesh and targets (CC0); ENU metres from the Main Building; materials 20 skin, 21 kurta, 22 trousers, 23 hair, 24 eye, 25 lashes, 26 mat'}
json.dump(out, open(O + 'w9_person.json', 'w'), separators=(',', ':'))
import os
print('person: vertices', len(VV), 'triangles', len(II) // 3, '; right eye at', np.round(ce, 3), 'radius', round(re_ * 1000, 1), 'mm; gaze alt',
      round(math.degrees(math.asin(sat[2])), 1), '; ground', round(g0, 2), '; file', round(os.path.getsize(O + 'w9_person.json') / 1e3), 'kB')
