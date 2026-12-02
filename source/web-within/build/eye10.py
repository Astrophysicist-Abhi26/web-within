"""Worlds 10 and 11, the data: the iris and the fundus of the stargazer's right eye, and the image of the sky on the retina.
Iris: MakeHuman's CC0 brown eye texture, unwrapped around the pupil into a strip (angle x radius) and darkened to the very
dark brown of most South Asian eyes; the page stretches it to a pupil dilated to 6.6 mm (Watson & Yellott 2012 for a young
adult at about 0.01 cd/m2). Fundus: an azimuthal map 26 mm across centred on the fovea, in millimetres along the retina.
Vessels are grown by space colonisation (Runions et al. 2005) from the optic disc (1.8 mm across, centre 15 degrees =
4.4 mm nasal and 0.4 mm above the fovea), avoiding a foveal avascular zone 0.5 mm across, and their radii follow Murray's
law (r^3 of a parent = sum of r^3 of its children) from 5 um tips up to arteries of 55 um and veins of 70 um radius at the disc.
Sky image: each star within 45 degrees of the line of sight lands on the retina inverted, 0.29 mm per degree (posterior
nodal distance 16.6 mm; Drasdo & Fowler 1974); Saturn, fixated, lands on the fovea."""
import json, math, base64, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
O = '/home/claude/zoom/out4/data/'; MH = '/home/claude/makehumancommunity/makehuman/makehuman/data/'
rng = np.random.default_rng(1922)
# ---------------- the iris strip ----------------
src = np.asarray(Image.open(MH + 'eyes/materials/brown_eye.png').convert('RGB')).astype(np.float32) / 255
cx, cy, r0, r1 = 724.0, 304.0, 34.0, 111.0              # the upper right eye of the texture: pupil and iris radii in pixels
NA, NR = 1024, 160
a = np.linspace(0, 2 * np.pi, NA, endpoint=False); rr = np.linspace(r0, r1, NR)
X = cx + np.outer(rr, np.cos(a)); Y = cy - np.outer(rr, np.sin(a))
strip = np.stack([map_coordinates(src[..., k], [Y, X], order=1) for k in range(3)], -1)      # rows: radius (pupil -> limbus)
lum = strip.mean(-1, keepdims=True); lum = (lum - lum.mean()) / (lum.std() + 1e-6)
base = np.array([0.105, 0.052, 0.024])                                                     # very dark brown (linear-ish sRGB)
t = np.linspace(0, 1, NR)[:, None, None]
iris = base * (1.0 + 0.55 * lum) * (0.85 + 0.35 * np.exp(-((t - 0.30) / 0.12) ** 2)) * (1 - 0.55 * t ** 6)
iris[:4] *= 0.4
Image.fromarray((np.clip(iris, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save(O + 'w10_iris.webp', 'WEBP', quality=90)
# ---------------- the fundus ----------------
HALF = 13.0; NP = 2048; mpp = 2 * HALF / NP                # mm per pixel
DISC = np.array([4.4, 0.4]); DISC_R = 0.9; FAZ = 0.25
def allowed(q):
    """which trunks may feed a place: vessels keep to their side of the horizontal raphe, temporal ones arch round the macula"""
    x, y = q; up = y > DISC[1] * (x - 0.0) / DISC[0] if x > 0 else y > 0
    if x < DISC[0] - 1.2: return (0,) if up else (1,)
    if x > DISC[0] + 0.6: return (2,) if y > DISC[1] else (3,)
    return (0, 2) if up else (1, 3)
def grow(roots, attr, step=0.07, kill=0.16, reach=2.2, iters=1100, seed=0, it0=420):
    """space colonisation (Runions et al. 2005): every free attractor pulls on the nearest node of a trunk allowed to reach it.
    The macula is grown last, as in development (the fovea stays avascular): for the first it0 rounds its targets are asleep and
    growth that strays into a wobbly ellipse about 2.4 by 2.6 mm round the fovea slides along its edge, so the big temporal
    vessels arch round it; then the targets wake and twigs grow in from the arcades, stopping at the avascular zone"""
    r_ = np.random.default_rng(seed)
    ph1, ph2 = r_.uniform(0, 2 * np.pi, 2)
    def ell(q):
        q = np.atleast_2d(q); th = np.arctan2(q[:, 1], q[:, 0]); m = 1 + 0.08 * np.sin(2 * th + ph1) + 0.05 * np.sin(3 * th + ph2)
        return ((q[:, 0] / 2.4) ** 2 + (q[:, 1] / 2.6) ** 2) / m ** 2
    P = [np.array(r[0], float) for r in roots]; par = [-1] * len(P); tag = [r[1] for r in roots]
    A = attr.copy(); At = [allowed(q) for q in A]
    it = -1
    while it < iters - 1:
        it += 1
        if len(A) == 0: break
        Pa = np.array(P); Ta = np.array(tag)
        grow_to = {}
        awake = np.ones(len(A), bool) if it >= it0 else ell(A) >= 1.0
        for tg in range(4):
            nodes = np.nonzero(Ta == tg)[0]
            if len(nodes) == 0: continue
            sel = np.array([tg in at for at in At]) & awake
            if not sel.any(): continue
            T = cKDTree(Pa[nodes]); d, j = T.query(A[sel], distance_upper_bound=reach)
            for ai, dd_, jj in zip(np.nonzero(sel)[0], d, j):
                if np.isfinite(dd_):
                    n = nodes[jj]; prev = grow_to.get(('best', ai))
                    if prev is None or dd_ < prev[0]: grow_to[('best', ai)] = (dd_, n)
        pulls = {}
        for (key, ai), (dd_, n) in grow_to.items(): pulls.setdefault(n, []).append(A[ai])
        if not pulls:
            if it < it0: it = it0 - 1; continue                         # nothing left outside: wake the macula
            break
        added = 0
        for n, tgt in pulls.items():
            v = np.mean([(q - P[n]) / max(np.linalg.norm(q - P[n]), 1e-9) for q in tgt], 0)
            if par[n] >= 0: v = v + 0.5 * (P[n] - P[par[n]]) / max(np.linalg.norm(P[n] - P[par[n]]), 1e-9)
            v = v + 0.18 * r_.standard_normal(2)                       # a little tortuosity
            nv = np.linalg.norm(v)
            if nv < 1e-6: continue
            q = P[n] + step * v / nv
            if it < it0:
                e = ell(q)[0]
                if e < 1.0: q = q / np.sqrt(e)                             # slide round the macula
            if np.linalg.norm(q) < FAZ + 0.02: continue
            P.append(q); par.append(n); tag.append(tag[n]); added += 1
        if not added:
            if it < it0: it = it0 - 1; continue
            break
        T = cKDTree(np.array(P)); dk, _ = T.query(A); keep = dk > kill; A = A[keep]; At = [a_ for a_, k_ in zip(At, keep) if k_]
    return np.array(P), np.array(par), np.array(tag)
def attractors(n, seed):
    r_ = np.random.default_rng(seed); A = []
    while len(A) < n:
        q = r_.uniform(-HALF, HALF, 2); d = np.linalg.norm(q)
        if d < FAZ + 0.08 or d > HALF * 1.02 or np.linalg.norm(q - DISC) < DISC_R: continue
        if abs(q[1]) < 0.12 and q[0] < -1.0: continue                    # the raphe itself stays clear
        if r_.random() < (0.5 if d < 2.4 else 1.0): A.append(q)           # the macula is fed only by small vessels, which point at the fovea
    k = 0
    while k < 110:                                                        # more targets in the ring round the avascular zone
        d = np.sqrt(r_.uniform(0.55 ** 2, 2.3 ** 2)); a = r_.uniform(0, 2 * np.pi); q = np.array([d * np.cos(a), d * np.sin(a)])
        if abs(q[1]) < 0.15 and q[0] < -0.3: continue                     # (none on the raphe)
        A.append(q); k += 1
    return np.array(A)
def tree(kind, seed):
    off = 0.12 if kind == 'v' else -0.12
    roots = [(DISC + [-0.35, 0.55 + off], 0), (DISC + [-0.35, -0.55 + off], 1), (DISC + [0.45, 0.55 + off], 2), (DISC + [0.45, -0.55 + off], 3)]
    A = attractors(1700, seed)
    P, par, tag = grow(roots, A, seed=seed)
    # prune twigs: terminal branches shorter than 0.35 mm from their fork are removed (space colonisation leaves many stubs)
    alive = np.ones(len(P), bool)
    for _ in range(3):
        nk = np.zeros(len(P), int)
        for i in range(len(P)):
            if alive[i] and par[i] >= 0: nk[par[i]] += 1
        for i in range(len(P)):
            if not alive[i] or nk[i] > 0 or par[i] < 0: continue
            chain, j, L = [i], i, 0.0
            while par[j] >= 0 and nk[par[j]] == 1 and alive[par[j]]: L += np.linalg.norm(P[j] - P[par[j]]); j = par[j]; chain.append(j)
            L += np.linalg.norm(P[j] - P[par[j]]) if par[j] >= 0 else 0
            if L < 0.35: alive[chain] = False
    idx = np.nonzero(alive)[0]; newi = -np.ones(len(P), int); newi[idx] = np.arange(len(idx))
    P = P[idx]; par = np.array([newi[par[i]] if par[i] >= 0 else -1 for i in idx]); tag = tag[idx]
    n = len(P); kids = [[] for _ in range(n)]
    for i in range(n):
        if par[i] >= 0: kids[par[i]].append(i)
    r3 = np.zeros(n); rt = 0.005
    for i in range(n - 1, -1, -1):
        r3[i] = rt ** 3 if not kids[i] else sum(r3[k] for k in kids[i])
    R = np.cbrt(r3)
    top = 0.055 if kind == 'a' else 0.070
    R *= top / np.cbrt(max(r3[i] for i in range(4)))
    return P, par, R
canvas = {k: np.zeros((NP, NP), np.float32) for k in ('a', 'v')}
segs = {}
for kind, seed in (('v', 7), ('a', 11)):
    P, par, R = tree(kind, seed)
    nb = [[] for _ in range(len(P))]
    for i in range(len(P)):
        if par[i] >= 0: nb[i].append(par[i]); nb[par[i]].append(i)
    for _ in range(6):                                                    # Laplacian smoothing along the tree (roots fixed)
        Q = P.copy()
        for i in range(len(P)):
            if par[i] < 0 or len(nb[i]) == 0: continue
            Q[i] = P[i] + 0.5 * (np.mean(P[nb[i]], 0) - P[i])
        P = Q
    segs[kind] = (P, par, R)
    im = Image.new('F', (NP, NP), 0.0); dr = ImageDraw.Draw(im)
    toPix = lambda q: ((q[0] + HALF) / mpp, (HALF - q[1]) / mpp)
    for i in np.nonzero(par < 0)[0]:                                    # the trunks emerge from the cup in the disc's middle
        c0 = DISC + np.array([0.06 if kind == 'a' else -0.06, 0.0]); a_, b_ = toPix(c0), toPix(P[i]); w = max(1.0, 2 * R[i] / mpp)
        dr.line([a_, b_], fill=float(R[i]), width=int(round(w))); dr.ellipse([a_[0] - w / 2, a_[1] - w / 2, a_[0] + w / 2, a_[1] + w / 2], fill=float(R[i]))
    for i in np.argsort(R):
        if par[i] < 0 or R[i] < (0.0062 if np.linalg.norm(P[i]) < 2.6 else 0.0085): continue   # a fundus camera resolves vessels wider than about 17 um, 12 um on the dark macula
        a_, b_ = toPix(P[par[i]]), toPix(P[i]); w = max(1.0, 2 * R[i] / mpp)
        dr.line([a_, b_], fill=float(R[i]), width=int(round(w)))
        if w > 1.5: dr.ellipse([b_[0] - w / 2, b_[1] - w / 2, b_[0] + w / 2, b_[1] + w / 2], fill=float(R[i]))
    canvas[kind] = np.asarray(im, np.float32)
    print(kind, 'segments', len(P), 'radius at disc', round(float(R[:4].max()) * 1000, 1), 'um')
# colour (sRGB, as a fundus camera records it): choroid orange-red, darker macula, pale disc with its cup, vessels
yy, xx = np.mgrid[0:NP, 0:NP]; X = (xx + 0.5) * mpp - HALF; Y = HALF - (yy + 0.5) * mpp; Rr = np.hypot(X, Y)
n1 = gaussian_filter(rng.standard_normal((NP, NP)), 6); n1 /= n1.std(); n2 = gaussian_filter(rng.standard_normal((NP, NP)), 1.5); n2 /= n2.std()
from scipy.ndimage import zoom as _zoom
cho = gaussian_filter(rng.standard_normal((NP // 4, NP // 4)), 2.2); cho = _zoom(cho / cho.std(), 4, order=3)               # choroidal mottling, smooth
rpe = gaussian_filter(rng.standard_normal((NP, NP)), 0.9); rpe /= rpe.std()                                                    # the pigment epithelium's grain
col = np.zeros((NP, NP, 3), np.float32)
base = np.array([0.66, 0.25, 0.10]); mac = np.array([0.38, 0.13, 0.06])
km = np.exp(-(Rr / 2.5) ** 2); kf = np.exp(-(Rr / 0.6) ** 2)
for k in range(3): col[..., k] = base[k] * (1 + 0.035 * n1 + 0.03 * cho + 0.012 * n2 + 0.02 * rpe) * (1 - km) + mac[k] * km * (1 + 0.03 * n1 + 0.015 * rpe)
col *= (1 - 0.35 * kf)[..., None]
col *= (1 - 0.22 * np.clip((Rr - 6) / 7, 0, 1))[..., None]                                                      # falls off toward the periphery
refl = np.exp(-(Rr / 0.06) ** 2) * 0.55 + np.exp(-((Rr - 0.75) / 0.12) ** 2) * 0.05                              # foveal light reflex and the pit's ring
col += refl[..., None] * np.array([1.0, 0.85, 0.7])
dd = np.hypot(X - DISC[0], Y - DISC[1]); ang = np.arctan2(Y - DISC[1], X - DISC[0])
discR = DISC_R * (1 + 0.04 * np.sin(2 * ang)); cup = 0.36 * DISC_R * (1 + 0.1 * np.sin(ang + 1))
kd = 1 / (1 + np.exp((dd - discR) / 0.03)); kc = 1 / (1 + np.exp((dd - cup) / 0.05))
rim = np.array([0.90, 0.52, 0.36]); cupc = np.array([0.97, 0.82, 0.64])
col = col * (1 - kd[..., None]) + (rim * (1 + 0.04 * n2[..., None]) * (1 - kc[..., None]) + cupc * kc[..., None]) * kd[..., None]
nfl = np.exp(-(np.clip(dd - DISC_R, 0, None) / 1.6)) * (0.5 + 0.5 * np.cos(ang * 40 + 4 * n1)) * 0.05                # nerve-fibre sheen near the disc
col += nfl[..., None] * np.array([1.0, 0.8, 0.6]) * (1 - kd[..., None])
for kind, c_in, c_ref in (('v', np.array([0.42, 0.06, 0.05]), 0.10), ('a', np.array([0.70, 0.14, 0.08]), 0.28)):
    Rm = canvas[kind]; m = np.clip(Rm / 0.02, 0.35, 1.0) * (Rm > 0)
    m = gaussian_filter(m.astype(np.float32), 1.0); m = np.clip(m * 1.35, 0, 1)
    # the light reflex: a bright stripe about a third of the vessel's width along its axis (from the distance to the edge)
    from scipy.ndimage import distance_transform_edt as _edt
    din = _edt(Rm > 0) * mpp; rad = np.maximum(Rm, 1e-6)
    core = np.clip((din / rad - 0.62) / 0.25, 0, 1) * (Rm > 0.02) * c_ref
    core = gaussian_filter(core.astype(np.float32), 0.8)
    col = col * (1 - m[..., None]) + (c_in + core[..., None] * np.array([1.0, 0.75, 0.6])) * m[..., None]
img = np.clip(col, 0, 1) ** (1 / 1.0)
Image.fromarray((img * 255).astype(np.uint8)).save(O + 'w11_fundus.webp', 'WEBP', quality=88, method=6)
# ---------------- the sky's image on this retina ----------------
P9 = json.load(open(O + 'w9_person.json')); Me = np.array(P9['M']).reshape(3, 3)
SKY = json.load(open(O + 'iisc_sky.json'))
NAMES = {'Algenib': (3.3, 15.18), 'Markab': (346.19, 15.21), 'Scheat': (345.94, 28.08), 'Alpheratz': (2.10, 29.09), 'Diphda': (10.90, -17.99),
         'Fomalhaut': (344.41, -29.62), 'Sheratan': (28.66, 20.81), 'Hamal': (31.79, 23.46), 'Enif': (326.05, 9.88), 'Mirach': (17.43, 35.62),
         'Menkar': (45.57, 4.09), 'Deneb Kaitos': (10.90, -17.99)}
lst = None
lat = math.radians(13.01692)
def radec(u):            # ENU direction -> (hour angle, dec) -> RA with the local sidereal time at 20:00 IST, 24 Nov 2026 (77.567 E)
    e, n, z = u; dec = math.asin(n * math.cos(lat) + z * math.sin(lat))
    ha = math.atan2(-e, z * math.cos(lat) - n * math.sin(lat)); return ha, dec
import datetime
t = datetime.datetime(2026, 11, 24, 14, 30); jd = (t - datetime.datetime(2000, 1, 1, 12)).total_seconds() / 86400.0
gmst = (280.46061837 + 360.98564736629 * jd) % 360; LST = (gmst + 77.56716) % 360
stars = []
for s in SKY['stars']:
    u = np.array(s[:3]); ue = Me @ u
    th = math.degrees(math.acos(max(-1, min(1, ue[2]))))
    if th > 45 or s[3] > 4.6: continue
    phi = math.atan2(ue[1], ue[0]); dmm = 0.2903 * th
    ha, dec = radec(u); ra = (LST - math.degrees(ha)) % 360
    nm = next((k for k, (r_, d_) in NAMES.items() if abs(((ra - r_ + 180) % 360) - 180) * math.cos(math.radians(d_)) < 1.2 and abs(math.degrees(dec) - d_) < 1.2), '')
    stars.append({'p': [round(-dmm * math.cos(phi), 4), round(-dmm * math.sin(phi), 4)], 'm': s[3], 'c': [round(x, 3) for x in s[4:7]], 'th': round(th, 2), 'n': nm})
sat = next(p for p in SKY['planets'] if p['n'] == 'Saturn')
stars.append({'p': [0.0, 0.0], 'm': 0.9, 'c': [1.0, 0.93, 0.78], 'th': 0.0, 'n': 'Saturn'})
moon = Me @ np.array(SKY['moon'][:3] if len(SKY['moon']) >= 3 else [0, 0, 1])
J4 = json.load(open(O + 'iisc4.json')); LB = J4['light']['box']; LI = np.asarray(Image.open(O + J4['light']['file'].split('/')[-1]).convert('RGB')).astype(np.float32) / 255
ex, ey = P9['eyeR'][0], P9['eyeR'][1]; u = (ex - LB[0]) / (LB[2] - LB[0]); v = 1 - (ey - LB[1]) / (LB[3] - LB[1])
tl = LI[int(v * LI.shape[0]), int(u * LI.shape[1])]; lampLux = float((tl ** 2 * J4['light']['scale'] * 0.24).max() * 20.0)
print('lamp light at the stargazer', round(lampLux, 2), 'lux')
meta = {'iris': 'data/w10_iris.webp', 'fundus': 'data/w11_fundus.webp', 'lampLux': round(lampLux, 3), 'half': HALF, 'disc': DISC.tolist(), 'discR': DISC_R, 'faz': FAZ,
        'stars': sorted(stars, key=lambda s: s['m']), 'moonEye': [round(float(x), 5) for x in moon], 'pupil': 6.6,
        'note': 'fundus map: mm along the retina from the fovea, x toward the nose (this is the right eye), y up'}
json.dump(meta, open(O + 'w10_eye.json', 'w'), separators=(',', ':'))
print('stars on the retina:', len(stars), [(s['n'], s['th']) for s in stars if s['n']])
import os; print({f: round(os.path.getsize(O + f) / 1e3) for f in ('w10_iris.webp', 'w11_fundus.webp', 'w10_eye.json')}, 'kB')
