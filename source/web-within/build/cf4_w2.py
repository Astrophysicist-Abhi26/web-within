"""World 2: Laniakea and its neighbours from Cosmicflows-4.
Basins of attraction (Dupuy & Courtois 2023, A&A 678, 176), watershed grid indexed [SGZ, SGY, SGX], 128^3 over
1000 Mpc/h, observer at the centre. Flow lines: the CF4 peculiar-velocity field (Courtois et al. 2023, A&A 670, L15),
64^3 grid indexed [SGX, SGY, SGZ], components (SGX, SGY, SGZ), x52 km/s. Positions are converted from Mpc/h (that is,
cz/100 for a galaxy in the Hubble flow) to World 2's Mpc (cz / 68.1): x / 0.681."""
import sys, json, base64, numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from skimage.measure import marching_cubes
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
import cf4_flows as F
D = '/home/claude/incoming/p4/cf4/'; O = '/home/claude/zoom/out4/data/'
L = 1000.0; H = 0.681; K = 1.0 / H                    # Mpc/h -> World 2 Mpc
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
BoA = read(D + 'ws/CF4_new_128-z008_BoA.fits')[0][1].astype(np.int8)
BoR = read(D + 'ws/CF4_new_128-z008_BoR.fits')[0][1].astype(np.int8)
v64 = read(D + 'CF4_new_64-z008_velocity.fits')[0][1].astype(np.float32) * 52.0
c2 = L / 64
F.vel = lambda p: np.stack([map_coordinates(v64[k], np.stack([(p[:, j] + L / 2) / c2 - 0.5 for j in range(3)]), order=1, mode='nearest') for k in range(3)], 1)
# ---------------- basins: smoothed envelopes by marching cubes ----------------
NAMES = {1: 'Laniakea', 2: 'Apus', 3: 'Hercules', 4: 'Lepus', 5: 'Perseus–Pisces', 6: 'Shapley'}
ATT = {1: (-62, -8, 39, 7412, 1.9), 2: (-125, -23, -31, 13096, 9.5), 3: (-39, 70, 78, 11213, 3.1), 4: (-62, -39, -109, 13189, 8.1),
       5: (47, -23, -31, 6102, 4.8), 6: (-141, 62, -16, 15468, 7.9)}
COL = {1: [1.0, 0.62, 0.22], 2: [0.36, 0.78, 0.86], 3: [0.62, 0.86, 0.42], 4: [0.70, 0.56, 1.0], 5: [0.40, 0.62, 1.0], 6: [1.0, 0.42, 0.62]}
c = L / 128
verts, norms, tris, bas = [], [], [], []
nv = 0
for k in range(1, 7):
    m = gaussian_filter((BoA == k).astype(np.float32), 1.3)
    step = 1 if k == 1 else 2
    v, f, nrm, _ = marching_cubes(m, 0.5, step_size=step)
    xyz = (v[:, ::-1] + 0.5) * c - L / 2               # [z, y, x] indices -> SG x, y, z (Mpc/h)
    # Taubin smoothing (lambda/mu) removes the voxel facets without shrinking the envelope
    nbr = [set() for _ in range(len(xyz))]
    for a_, b_, c_ in f: nbr[a_].update((b_, c_)); nbr[b_].update((a_, c_)); nbr[c_].update((a_, b_))
    rows = np.repeat(np.arange(len(xyz)), [len(q) for q in nbr]); cols = np.fromiter((j for q in nbr for j in q), int)
    deg = np.bincount(rows, minlength=len(xyz)).astype(float)
    for it in range(14):
        for lam in (0.55, -0.58):
            avg = np.zeros_like(xyz); np.add.at(avg, rows, xyz[cols]); avg /= np.maximum(deg, 1)[:, None]
            xyz = xyz + lam * (avg - xyz)
    fn = np.cross(xyz[f[:, 1]] - xyz[f[:, 0]], xyz[f[:, 2]] - xyz[f[:, 0]])
    n = np.zeros_like(xyz); [np.add.at(n, f[:, j], fn) for j in range(3)]
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    if np.mean(np.sum(n * (xyz - xyz.mean(0)), axis=1)) < 0: n = -n          # outward
    r = np.linalg.norm(xyz, axis=1)
    print(f'  {NAMES[k]:15s} {len(v):6d} vertices {len(f):6d} triangles, extent {np.round(xyz.min(0) * K)} .. {np.round(xyz.max(0) * K)} Mpc, max r {r.max() * K:.0f} Mpc')
    bas.append({'k': k, 'name': NAMES[k], 'col': COL[k], 'v0': nv, 'nv': len(v), 'i0': int(sum(len(t) for t in tris) * 3), 'ni': int(len(f) * 3),
                'att': [round(a * K, 1) for a in ATT[k][:3]], 'cz': ATT[k][3], 'vol': ATT[k][4]})
    verts.append(xyz * K); norms.append(n); tris.append(f + nv); nv += len(v)
V = np.concatenate(verts); N = np.concatenate(norms); T = np.concatenate(tris).astype(np.uint32)
rec = np.zeros((len(V), 6), np.int16); rec[:, :3] = np.clip(np.round(V / 0.05), -32767, 32767); rec[:, 3:] = np.round(N * 32000)
open(O + 'w2_basins.txt', 'w').write(b64(rec) + '|' + b64(T))
print('basins: vertices', len(V), 'triangles', len(T))
# ---------------- flow lines ----------------
rng = np.random.default_rng(20261126)
g = np.arange(-190, 191, 17.0)
S = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + rng.uniform(-8.5, 8.5, (g.size ** 3, 3))
S = S[np.linalg.norm(S, axis=1) < 190]
Tr = F.streamlines(S, step=1.0, nmax=520, vmin=20.0, rmax=330.0)
b0 = F.basin(S); b1 = F.basin(Tr[:, -1])
def simplify(P, tol):                     # Douglas-Peucker on a polyline
    if len(P) < 3: return P
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop(); seg = P[b] - P[a]; L2 = seg @ seg
        if b - a < 2: continue
        q = P[a + 1:b] - P[a]
        d = np.linalg.norm(q - np.outer(q @ seg / max(L2, 1e-12), seg), axis=1)
        i = int(np.argmax(d))
        if d[i] > tol: keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[keep]
recs, lens, nl, ends = [], [], 0, []
for i in range(len(S)):
    P = Tr[i]; mv = np.r_[True, np.any(np.abs(np.diff(P, axis=0)) > 1e-9, axis=1)]; P = P[mv]
    if len(P) < 6: continue
    if not 1 <= b0[i] <= 6: continue                                     # lines are seeded in the six named basins only
    # decision D1 (3 Dec 2026): every line that starts in one of the six basins is shipped. Code k (1-6): the line ends in the
    # basin it starts in; code 20 + k: it starts in basin k but the CF4 velocity field carries it into another basin, where
    # the published basins and the published velocity field disagree (Build 17 dropped these 1,149 lines)
    lab = int(b0[i]) if b1[i] == b0[i] else 20 + int(b0[i])
    ends.append(int(b1[i]))
    P = simplify(P * K, 0.6)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    r = np.zeros((len(P), 4), np.int16); r[:, :3] = np.clip(np.round(P / 0.05), -32767, 32767)
    bb = r.view(np.uint8).reshape(-1, 8); bb[:, 6] = (np.round(s / 4.0).astype(int) % 256); bb[:, 7] = lab
    recs.append(bb); lens.append(len(P)); nl += 1
# the Local Group's own line, flagged 10
lg = F.streamlines(np.zeros((1, 3)), step=0.25, nmax=4000, vmin=20.0)[0]; lg = lg[np.r_[True, np.any(np.abs(np.diff(lg, axis=0)) > 1e-9, axis=1)]]
P = simplify(lg * K, 0.15); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
r = np.zeros((len(P), 4), np.int16); r[:, :3] = np.round(P / 0.05); bb = r.view(np.uint8).reshape(-1, 8); bb[:, 6] = np.round(s / 4.0).astype(int) % 256; bb[:, 7] = 10
recs.append(bb); lens.append(len(P))
FL = np.concatenate(recs)
open(O + 'w2_flows.txt', 'w').write(b64(FL))
print(f'flow lines {nl} (+ the Local Group line), vertices {len(FL)}, mean {len(FL) / nl:.1f} per line; ending in their own basin {sum(1 for x in recs[:-1] if 1 <= x[0, 7] <= 6)}, ending in another {sum(1 for x in recs[:-1] if x[0, 7] > 20)}')
print('LG line: length', round(float(s[-1]), 1), 'Mpc, ends at', P[-1].round(1), 'basin', F.basin(lg[-1:] ))
# ---------------- repellers and the Local Group's motion ----------------
REP = [('Sculptor Void', (23, -109, -16), 1.3), ('Boötes Void region', (-31, 125, 8), 7.8), ('Dipole Repeller', (133, -133, 62), 163.0)]
v0 = F.vel(np.zeros((1, 3)))[0]
meta = {'basins': bas, 'rep': [{'name': n, 'p': [round(a * K, 1) for a in p], 'vol': v} for n, p, v in REP], 'lens': lens,
        'ends': ends + [int(F.basin(lg[-1:])[0])], 'codes': {'1-6': 'starts and ends in this basin', '21-26': 'starts in basin code-20, ends in the basin given in ends', '10': "the Local Group's line"},
        'lg': {'v': [round(float(x), 1) for x in v0], 'speed': round(float(np.linalg.norm(v0))), 'end': [round(float(x), 1) for x in P[-1]], 'len': round(float(s[-1]), 1)},
        'pack': 0.05, 'sunit': 4.0}
json.dump(meta, open(O + 'w2_cf4.json', 'w'), separators=(',', ':'), ensure_ascii=False)
import os
print({f: round(os.path.getsize(O + f) / 1e3) for f in ('w2_basins.txt', 'w2_flows.txt', 'w2_cf4.json')}, 'kB')
