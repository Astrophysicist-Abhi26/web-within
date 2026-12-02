"""World 9, second version: the stargazer, posed, dressed and textured with MakeHuman's CC0 assets.

Body: the MakeHuman base mesh (hm08) shaped as a young man with MakeHuman's CC0 targets (the mean of its African, Asian
and Caucasian young-male targets, MakeHuman's default mix), posed with MakeHuman's default skeleton and skin weights
(linear blend skinning) so that he lies relaxed: arms down by his sides, feet falling outward. The head and neck keep
their rest pose, so his right eye stays exactly where Worlds 10-12 expect it.
Skin: MakeHuman's young male skins (lightskinned, darkskinned, lightskinned3), blended in the same 1/3 proportions as the
body's ethnic mix, as MakeHuman's skin blender does. Clothes: male_casualsuit06 (white T-shirt and jeans), fitted with its
.mhclo to the body's helper geometry, logo removed. Hair: short02. Eyebrows: eyebrow001. Eyelashes: eyelashes01. Eyes:
high-poly eyes with the brown iris texture, turned toward Saturn. All CC0 (makehumancommunity.org system assets).
Output: data/w9_person.json (same format as before: mesh in the campus ENU frame, the eye's frame for World 10)
plus the textures data/w9_skin.webp, data/w9_cloth.webp, data/w9_misc.webp."""
import json, math, base64, re, numpy as np
from PIL import Image, ImageFilter
MH = '/home/claude/makehumancommunity/makehuman/makehuman/data/'
AS = '/home/claude/mhassets/'
O = '/home/claude/zoom/out4/data/'
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()

# ---------------- base mesh with UVs, and targets ----------------
def read_obj(path):
    V, VT, F, FT, G, cur = [], [], [], [], [], None
    for line in open(path):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): cur = line.split()[1]
        elif line.startswith('f '):
            parts = [p.split('/') for p in line.split()[1:]]
            f = [int(p[0]) - 1 for p in parts]; t = [int(p[1]) - 1 if len(p) > 1 and p[1] else -1 for p in parts]
            if len(f) == 3: f.append(f[2]); t.append(t[2])
            F.append(f); FT.append(t); G.append(cur)
    return np.array(V, float), np.array(VT, float), np.array(F), np.array(FT), np.array(G, dtype=object)
V, VT, F, FT, G = read_obj(MH + '3dobjs/base.obj')
def target(name, w):
    for line in open(MH + 'targets/' + name):
        if line[0] == '#' or not line.strip(): continue
        a = line.split(); V[int(a[0])] += w * np.array([float(a[1]), float(a[2]), float(a[3])])
for eth in ('african', 'asian', 'caucasian'): target(f'macrodetails/{eth}-male-young.target', 1.0 / 3.0)
Vrest = V.copy()

# ---------------- skeleton, weights, pose ----------------
SK = json.load(open(MH + 'rigs/default.mhskel'))
JP = {k: Vrest[v].mean(0) for k, v in SK['joints'].items()}
B = SK['bones']; head = {b: JP[B[b]['head']] for b in B}; tail = {b: JP[B[b]['tail']] for b in B}
order, seen = [], set()
def visit(b):
    if b in seen: return
    p = B[b]['parent']
    if p: visit(p)
    seen.add(b); order.append(b)
for b in B: visit(b)
Wt = json.load(open(MH + 'rigs/default_weights.mhw'))['weights']
bidx = {b: i for i, b in enumerate(order)}
nb = len(order); WV = {}                       # vertex -> {bone index: weight}
for b, lst in Wt.items():
    for v, w in lst: WV.setdefault(v, {})[bidx[b]] = WV.get(v, {}).get(bidx[b], 0) + w
def rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); s = np.linalg.norm(v); c = float(a @ b)
    if s < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / s; ang = math.atan2(s, c)
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
def axis_rot(ax, ang):
    ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
# which side is +x? (MakeHuman's .L bones are on the character's left)
sideL = 1.0 if head['upperarm01.L'][0] > 0 else -1.0
POSE = {}                                       # bone -> (kind, value): 'dir' = point the bone along a rest-space direction
for s, sg in (('L', sideL), ('R', -sideL)):
    POSE[f'upperarm01.{s}'] = ('dir', np.array([0.20 * sg, -0.975, -0.06]))     # arms down by his sides, a little away
    POSE[f'lowerarm01.{s}'] = ('dir', np.array([0.13 * sg, -0.97, 0.10]))       # elbows nearly straight
    POSE[f'wrist.{s}'] = ('dir', np.array([0.10 * sg, -0.98, 0.0]))
    POSE[f'upperleg01.{s}'] = ('twist', -0.30 * sg)                               # legs roll outward when lying
    POSE[f'foot.{s}'] = ('dir', np.array([0.30 * sg, -0.42, 0.86]))               # feet fall into a relaxed point
for s in ('L', 'R'):                                                              # fingers curl a little at rest
    for b in B:
        if b.startswith('finger') and b.endswith('.' + s) and not b.startswith('finger1'): POSE[b] = ('curl', 0.20)
A = {}                                          # bone -> (R, t): posed x = R x + t (rest -> posed)
for b in order:
    p = B[b]['parent']; R0, t0 = A[p] if p else (np.eye(3), np.zeros(3))
    if b in POSE:
        kind, val = POSE[b]; h = R0 @ head[b] + t0; d = R0 @ (tail[b] - head[b])
        if kind == 'dir': Rl = rot_between(d, val)
        elif kind == 'twist': Rl = axis_rot(d, val)
        else:                                                                     # curl: bend about the axis across the palm
            Rl = axis_rot(np.cross(d, np.array([0.0, 0.0, 1.0])), val)
        A[b] = (Rl @ R0, Rl @ (t0 - h) + h)
    else: A[b] = (R0, t0)
Rs = np.stack([A[b][0] for b in order]); Ts = np.stack([A[b][1] for b in order])
def weights_of(vs):
    """sparse rows: list of dicts bone index -> weight for these mesh vertices (rest-pose weights, normalized)"""
    out = []
    for v in vs:
        d = WV.get(int(v)); s = sum(d.values()) if d else 0
        out.append({k: w / s for k, w in d.items()} if s > 0 else {bidx['root']: 1.0})
    return out
def skin(X, Wrows):
    Y = np.zeros_like(X)
    for i, (x, wr) in enumerate(zip(X, Wrows)):
        for k, w in wr.items(): Y[i] += w * (Rs[k] @ x + Ts[k])
    return Y
Wbody = weights_of(range(len(Vrest)))
Vpose = skin(Vrest, Wbody)
print('posed: shoulder', np.round(head['upperarm01.L'], 2), '-> hand L', np.round(A['wrist.L'][0] @ head['wrist.L'] + A['wrist.L'][1], 2))

# ---------------- proxies (clothes, hair, brows, lashes, eyes) fitted to the rest mesh, then skinned ----------------
def read_mhclo(path):
    sc, refs, dele, mode = {}, [], [], None
    for line in open(path):
        s = line.strip()
        if not s or s.startswith('#'): continue
        a = s.split()
        if a[0] in ('x_scale', 'y_scale', 'z_scale'): sc[a[0][0]] = (int(a[1]), int(a[2]), float(a[3])); continue
        if a[0] == 'verts': mode = 'v'; continue
        if a[0] == 'delete_verts': mode = 'd'; continue
        if a[0] in ('obj_file', 'name', 'uuid', 'basemesh', 'tag', 'z_depth', 'material', 'max_pole', 'special_pose', 'weights_file', 'vertexboneweights_file', 'offset_scale'):
            if mode == 'v' and a[0] not in ('weights_file',): mode = None
            continue
        if mode == 'v':
            if len(a) == 1: refs.append(((int(a[0]), int(a[0]), int(a[0])), (1.0, 0.0, 0.0), (0.0, 0.0, 0.0)))
            elif len(a) >= 9: refs.append(((int(a[0]), int(a[1]), int(a[2])), tuple(map(float, a[3:6])), tuple(map(float, a[6:9]))))
        elif mode == 'd':
            toks = s.replace('-', ' - ').split(); i = 0
            while i < len(toks):
                if i + 2 < len(toks) and toks[i + 1] == '-': dele += list(range(int(toks[i]), int(toks[i + 2]) + 1)); i += 3
                else: dele.append(int(toks[i])); i += 1
    return sc, refs, set(dele)
def fit_proxy(folder, name):
    sc, refs, dele = read_mhclo(f'{folder}/{name}.mhclo')
    PV, PT, PF, PFT, _ = read_obj(f'{folder}/{name}.obj')
    assert len(PV) == len(refs), (name, len(PV), len(refs))
    s = np.array([abs(Vrest[sc[k][0], i] - Vrest[sc[k][1], i]) / sc[k][2] for i, k in enumerate('xyz')])
    R = np.array([r[0] for r in refs]); Wr = np.array([r[1] for r in refs]); Of = np.array([r[2] for r in refs])
    X = (Vrest[R] * Wr[:, :, None]).sum(1) + Of * s
    Wrows = []
    for rr, ww in zip(R, Wr):
        acc = {}
        for v, w in zip(rr, ww):
            if w == 0: continue
            for k, x in Wbody[v].items(): acc[k] = acc.get(k, 0) + w * x
        t = sum(acc.values()) or 1; Wrows.append({k: x / t for k, x in acc.items()})
    return dict(X=X, Xp=skin(X, Wrows), T=PT, F=PF, FT=PFT, dele=dele)
SUIT = fit_proxy(AS + 'clothes/male_casualsuit06', 'male_casualsuit06')
HAIR = fit_proxy(AS + 'hair/short02', 'short02')
BROW = fit_proxy(AS + 'eyebrows/eyebrow001', 'eyebrow001')
LASH = fit_proxy(AS + 'eyelashes/eyelashes01', 'eyelashes01')
EYES = fit_proxy(MH + 'eyes/high-poly', 'high-poly')
print('suit verts', len(SUIT['X']), 'hair', len(HAIR['X']), 'brows', len(BROW['X']), 'lashes', len(LASH['X']), 'eyes', len(EYES['X']), 'deleted body verts', len(SUIT['dele']))

# ---------------- body faces: the skin that shows ----------------
body = np.array([g == 'body' for g in G])
dmask = np.zeros(len(V), bool); dmask[list(SUIT['dele'])] = True
hide = dmask[F].sum(1) >= 3
keepB = body & ~hide
# ---------------- lie down on the lawn, head away from the building, face up (as in the first version) ----------------
th = math.atan2(8.1 - 13.6, 46.7 + 45.2); ca, sa = math.cos(th), math.sin(th)
U_, V_ = np.array([ca, sa, 0.0]), np.array([-sa, ca, 0.0]); spot = 10.0 * U_ + 30.0 * V_
toW = lambda X: 0.1 * (X[:, 0:1] * U_ + X[:, 1:2] * V_ + X[:, 2:3] * np.array([0, 0, 1.0]))
PB, PS, PH, PBr, PL, PE = (toW(x) for x in (Vpose, SUIT['Xp'], HAIR['Xp'], BROW['Xp'], LASH['Xp'], EYES['Xp']))
zmin = min(PB[F[keepB].ravel(), 2].min(), PS[:, 2].min())
BL = json.load(open(O + 'blr.json')); CT = BL['campusTerrain']; N = CT['n']; half = CT['half']; st = 2 * half / (N - 1)
Hg = np.frombuffer(base64.b64decode(CT['dem']), '<u2').astype(np.float64).reshape(N, N) * CT['q'] - CT['off']
def hat(x, y):
    c = np.clip((x + half) / st, 0, N - 1.001); r = np.clip((half - y) / st, 0, N - 1.001); c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0
    return (1 - fr) * ((1 - fc) * Hg[r0, c0] + fc * Hg[r0, c0 + 1]) + fr * ((1 - fc) * Hg[r0 + 1, c0] + fc * Hg[r0 + 1, c0 + 1])
g0 = hat(*spot[:2]); MATT = 0.012
off = np.array([*spot[:2], g0 + MATT + 0.004 - zmin])
for P_ in (PB, PS, PH, PBr, PL, PE): P_ += off

# ---------------- the eyes, turned toward Saturn ----------------
SKY = json.load(open(O + 'iisc_sky.json'))
sat = np.array(next(p['u'] for p in SKY['planets'] if p['n'] == 'Saturn')); sat /= np.linalg.norm(sat)
# each eyeball turns about the centre of the base mesh's own eye helper (the head keeps its rest pose)
side = np.sign(EYES['Xp'][:, 0]) * sideL                      # +1 on the character's left
front = np.array([0, 0, 1.0])
eyes = {}
for nm, sg in (('l', 1), ('r', -1)):
    hv = np.unique(F[G == f'helper-{nm}-eye'].ravel()); c = PB[hv].mean(0)
    m = side == sg; Rg = rot_between(np.array([0, 0, 1.0]), sat)
    PE[m] = (PE[m] - c) @ Rg.T + c; eyes[nm] = (c, m)
ce = eyes['r'][0]
# World 10 takes over from this eye: its centre and radius are the base mesh's eye helper's, as in the first version
old = json.load(open(O + 'w9_person_v9.json'))
hv = np.unique(F[G == 'helper-r-eye'].ravel()); re_ = float(np.linalg.norm(PB[hv] - ce, axis=1).mean())
shift = np.zeros(3)
print('right eye centre moved by', np.round((ce - np.array(old['eyeR'])) * 1000, 2), 'mm (the jeans now rest on the mat); radius', round(re_ * 1000, 1), 'mm')
# ---------------- normals ----------------
def vnormals(P, Fq):
    Nn = np.zeros_like(P)
    for a, b, c in ((0, 1, 2), (0, 2, 3)):
        n = np.cross(P[Fq[:, b]] - P[Fq[:, a]], P[Fq[:, c]] - P[Fq[:, a]])
        for k in (a, b, c): np.add.at(Nn, Fq[:, k], n)
    return Nn / np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
NB = vnormals(PB, F[keepB])
# ---------------- textures and atlas ----------------
import cv2
def load_webp(name): return Image.open(AS + 'tex/' + name)
skin = np.asarray(load_webp('skin_mix_2k.webp').convert('RGB')).astype(np.float32)
skin *= np.array([0.95, 0.93, 0.92])                       # a touch deeper: the face's mean becomes sRGB ~(140, 99, 76), medium brown
Image.fromarray(np.clip(skin, 0, 255).astype(np.uint8)).save(O + 'w9_skin.webp', quality=86, method=6)
cloth = np.asarray(load_webp('suit06_diffuse_2k.webp').convert('RGB')).copy()
# the T-shirt's printed logos: masked by colour inside the shirt's half of the map, filled from the cloth around them
hsv = cv2.cvtColor(cloth, cv2.COLOR_RGB2HSV); Hh, Ss, Vv = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
mask = np.zeros(cloth.shape[:2], np.uint8)
top = np.zeros_like(mask, bool); top[:860, :] = True
mask[top & ((Ss > 60) | (Vv < 150))] = 255
for x0, y0, x1, y1 in ((900, 220, 1290, 440), (395, 220, 620, 340), (1000, 70, 1160, 140), (1495, 300, 1545, 360)):   # the grey parts of the prints
    sub = (Vv[y0:y1, x0:x1] < 228) | (Ss[y0:y1, x0:x1] > 30); mask[y0:y1, x0:x1][sub] = 255
mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
cloth = cv2.inpaint(cloth, mask, 9, cv2.INPAINT_TELEA)
ao = np.asarray(load_webp('suit06_ao_1k.webp').convert('L').resize((2048, 2048), Image.BILINEAR)).astype(np.float32) / 255
cl = cloth.astype(np.float32) * (0.55 + 0.45 * ao[..., None])
Image.fromarray(np.clip(cl, 0, 255).astype(np.uint8)).save(O + 'w9_cloth.webp', quality=86, method=6)
print('logo pixels painted over:', int((mask > 0).sum()))
# misc atlas 1024 x 1024: hair, brows, lashes, eyes (the eye map: very dark brown irises, pupils opened to 6.6 of 11.7 mm)
hair = load_webp('short02_diffuse_1k.webp').convert('RGBA')
ha = np.asarray(hair).astype(np.float32); hl = ha[..., :3].mean(-1, keepdims=True) / 255.0
ha[..., :3] = np.clip(hl * np.array([88.0, 78.0, 72.0]) + 6.0, 0, 255)          # black Indian hair, keeping the map's strands
hair = Image.fromarray(ha.astype(np.uint8), 'RGBA')
brow = Image.open(AS + 'eyebrows/eyebrow001/eyebrow001.png').convert('RGBA')
lash = Image.open(AS + 'eyelashes/eyelashes01/eyelashes01.png').convert('RGBA')
eyeA = np.asarray(Image.open(MH + 'eyes/materials/brown_eye.png').convert('RGBA')).astype(np.float32)
lum = eyeA[..., :3].mean(-1)
for (cy, cx) in ((690, 300), (290, 700)):                  # the two eyeball maps (centres read off the 1024 map)
    win = lum[cy - 160:cy + 160, cx - 160:cx + 160]; yy, xx = np.nonzero(win < 25)
    py, px = (cy - 160 + yy.mean(), cx - 160 + xx.mean()) if len(yy) else (cy, cx)
    Y, X = np.mgrid[0:1024, 0:1024]; r = np.hypot(Y - py, X - px)
    iris = (eyeA[..., 0] > eyeA[..., 2] + 25) & (r < 140)  # brownish ring
    R_iris = float(np.quantile(r[iris], 0.97)) if iris.any() else 110.0
    ring = r < R_iris * 1.02
    eyeA[ring, :3] *= 0.42                                 # very dark brown
    pup = np.clip((R_iris * 0.57 - r) / 3.0 + 0.5, 0, 1)
    eyeA[..., :3] = eyeA[..., :3] * (1 - pup[..., None]) + 4.0 * pup[..., None]
    print('eye map: pupil centre', round(px), round(py), 'iris radius', round(R_iris), 'px')
eyeT = Image.fromarray(np.clip(eyeA, 0, 255).astype(np.uint8), 'RGBA')
ATL = {'hair': (0, 0, 1024, 512), 'brow': (0, 512, 512, 256), 'lash': (512, 512, 512, 256), 'eye': (0, 768, 256, 256)}
atlas = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
for k, im in (('hair', hair), ('brow', brow), ('lash', lash), ('eye', eyeT)):
    x, y, w, h = ATL[k]; atlas.paste(im.resize((w, h), Image.LANCZOS), (x, y))
atlas.save(O + 'w9_misc.webp', quality=92, method=6)
print('textures: brow', brow.size, 'lash', lash.size, 'eye', eyeT.size, 'hair', hair.size)

# ---------------- vertices: [x y z nx ny nz u v 91000 kind 1.75] ----------------
SKIN, CLOTH, HAIRK, BROWK, LASHK, EYEK, MAT = 30, 31, 32, 33, 34, 35, 26
VV, II = [], []
def atl_uv(k, u, v):
    if k in ('skin', 'cloth'): return u, v
    x, y, w, h = ATL[k]; return (x + u * w) / 1024.0, (y + (1 - v) * h) / 1024.0     # atlas rows run down; flip v below
def emit(P, Nn, Fq, FTq, T, kind, atlas_key):
    remap = {}
    def vid(i, t):
        key = (i, t)
        if key not in remap:
            u, v = (T[t] if t >= 0 else (0.0, 0.0))
            if atlas_key in ('skin', 'cloth'): uu, vv = u, 1.0 - v
            else: uu, vv = atl_uv(atlas_key, u, v)
            remap[key] = len(VV); VV.append([*P[i], *Nn[i], uu, vv, 91000.0, float(kind), 1.75])
        return remap[key]
    for f, t in zip(Fq, FTq):
        a, b, c, d = (vid(i, j) for i, j in zip(f, t))
        if f[2] == f[3]: II.extend([a, b, c])
        else: II.extend([a, b, c, a, c, d])
emit(PB, NB, F[keepB], FT[keepB], VT, SKIN, 'skin')
emit(PS, vnormals(PS, SUIT['F']), SUIT['F'], SUIT['FT'], SUIT['T'], CLOTH, 'cloth')
OPQ = (VV, II); VV, II = [], []                              # the alpha-mapped parts: drawn after the scene, alpha-tested
for P_, PX, kind, key in ((PE, EYES, EYEK, 'eye'), (PH, HAIR, HAIRK, 'hair'), (PBr, BROW, BROWK, 'brow'), (PL, LASH, LASHK, 'lash')):
    emit(P_, vnormals(P_, PX['F']), PX['F'], PX['FT'], PX['T'], kind, key)
CARD = (np.array(VV, np.float32), np.array(II, np.uint32)); VV, II = OPQ
# the mat, as before: a woven straw (chatai) mat, 2.0 x 1.2 m, 12 mm thick
allP = np.vstack([PB[F[keepB].ravel()], PS])
mid = (allP[:, :2].max(0) + allP[:, :2].min(0)) / 2
def Wm(u, v, z): q = mid + u * U_[:2] + v * V_[:2]; return [q[0], q[1], z]
z0, z1 = g0 - 0.01, g0 + MATT
corners = [(-0.6, -1.0), (0.6, -1.0), (0.6, 1.0), (-0.6, 1.0)]
k0 = len(VV)
for u, v in corners: VV.append([*Wm(u, v, z1), 0, 0, 1, u, v, 91000.0, float(MAT), 0.0])
II += [k0, k0 + 1, k0 + 2, k0, k0 + 2, k0 + 3]
for i in range(4):
    (ua, va), (ub, vb) = corners[i], corners[(i + 1) % 4]; nn = np.array(Wm(ub - ua, vb - va, 0)) - np.array(Wm(0, 0, 0)); nn = np.array([nn[1], -nn[0], 0.0]); nn /= np.linalg.norm(nn)
    k = len(VV)
    for (uu, vv, zz) in ((ua, va, z0), (ub, vb, z0), (ub, vb, z1), (ua, va, z1)): VV.append([*Wm(uu, vv, zz), *nn, uu, vv, 91000.0, float(MAT), 0.0])
    II += [k, k + 1, k + 2, k, k + 2, k + 3]
# the red torch on the mat by his right shoulder (as before)
shR = toW((A['upperarm01.R'][0] @ head['upperarm01.R'] + A['upperarm01.R'][1])[None])[0] + off + shift
headC = toW(head['head'][None])[0] + off + shift
def tbox(c, ax, L, rad, kind):
    a1 = np.cross(ax, [0, 0, 1.0]); a1 /= np.linalg.norm(a1); a2 = np.cross(ax, a1)
    cs = lambda e: [c + e * ax * L / 2 + s1 * rad * a1 + s2 * rad * a2 for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A_, Bc = cs(-1), cs(1)
    for i in range(4):
        j = (i + 1) % 4; nn = (a1 * [(-1, 1, 1, -1)[i] + (-1, 1, 1, -1)[j]][0] + a2 * [(-1, -1, 1, 1)[i] + (-1, -1, 1, 1)[j]][0]); nn /= np.linalg.norm(nn)
        k = len(VV)
        for q in (A_[i], A_[j], Bc[j], Bc[i]): VV.append([*q, *nn, 0.0, 0.0, 91000.0, float(kind), 0.0])
        II.extend([k, k + 1, k + 2, k, k + 2, k + 3])
    for csd, sg, kd in ((A_, -1, kind), (Bc, 1, 28)):
        k = len(VV)
        for q in csd: VV.append([*q, *(sg * ax), 0.0, 0.0, 91000.0, float(kd), 0.0])
        II.extend([k, k + 1, k + 2, k, k + 2, k + 3])
# the torch lies on the mat beside his right shoulder, a hand's width out from the arm
outward = (shR[:2] - (headC[:2] + 0 * shR[:2])); outward = np.array([*outward, 0.0]); outward -= (outward @ V_) * V_; outward /= max(np.linalg.norm(outward), 1e-9)
TORCH = np.array([shR[0], shR[1], g0 + MATT]) + 0.13 * outward + 0.05 * V_ + np.array([0, 0, 0.018])
tax = headC - TORCH; tax /= np.linalg.norm(tax)
tbox(TORCH, tax, 0.13, 0.016, 27)
TLENS = TORCH + tax * 0.066
VV = np.array(VV, np.float32); II = np.array(II, np.uint32)
# ---------------- the gaze and the eye's frame for World 10: unchanged from the first version ----------------
ye = V_ - (V_ @ sat) * sat; ye /= np.linalg.norm(ye); xe = np.cross(ye, sat)
Meye = np.array([xe, ye, sat])
apex = ce + sat * re_
out = {'v': b64(VV), 'i': b64(II), 'stride': 11, 'n': len(VV), 'cv': b64(CARD[0]), 'ci': b64(CARD[1]), 'eyeR': [round(float(x), 5) for x in ce], 'eyeL': [round(float(x), 5) for x in eyes['l'][0] + shift],
       'eyeRad': round(re_, 5), 'apex': [round(float(x), 5) for x in apex], 'gaze': [round(float(x), 6) for x in sat], 'M': [round(float(x), 9) for x in Meye.ravel()],
       'centre': [round(float(x), 3) for x in [*mid, g0 + 0.1]], 'head': [round(float(x), 3) for x in headC],
       'torch': [round(float(x), 4) for x in TLENS], 'torchAx': [round(float(x), 5) for x in tax], 'torchCd': 0.18,
       'tex': {'skin': 'data/w9_skin.webp', 'cloth': 'data/w9_cloth.webp', 'misc': 'data/w9_misc.webp'},
       'note': 'MakeHuman base mesh, targets, default skeleton and weights, skins, male_casualsuit06, short02 hair, eyebrow001, eyelashes01, high-poly eyes (CC0); ENU metres from the Main Building; kinds 30 skin, 31 cloth, 32 hair, 33 brows, 34 lashes, 35 eyes, 26 mat, 27/28 torch'}
json.dump(out, open(O + 'w9_person.json', 'w'), separators=(',', ':'))
import os
print('person: vertices', len(VV), 'triangles', len(II) // 3, '; right eye', np.round(ce, 3), '; file', round(os.path.getsize(O + 'w9_person.json') / 1e3), 'kB')
