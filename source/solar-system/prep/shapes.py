"""Small-body shape models (NASA 3D Resources, from the radar and spacecraft shape models) -> compact meshes for the GPU.
Itokawa and Eros come as two halves laid flat for 3-D printing: they are put back together (rotations only, so the
real handedness is kept, matched along the cut outline). Every model is welded, given smooth normals, decimated by
vertex clustering where it is very dense, scaled to the body's measured size and oriented with its long axis on x and
its shortest axis (the spin axis of a principal-axis rotator) on z.
Out: out/data/shapes/<id>.bin = int32 nv, int32 nt, float32 scale | int16 xyz (nv) | int8 normal xyz+pad (nv) | uint16/32 indices"""
import numpy as np, json, os, math
SRC = '/home/claude/solar/git/shapes/'; OUT = '/home/claude/solar/out/data/shapes/'; os.makedirs(OUT, exist_ok=True)
def load(name):
    b = open(SRC + name + '.stl', 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('attr', '<u2')]))
    return a['v'].astype(np.float64)                                    # (n, 3, 3)
def weld(T, tol):
    V = T.reshape(-1, 3); key = np.round(V / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1, 3); P = V[first]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return P, F
def signed_volume(P, F): return np.einsum('ij,ij->i', P[F[:, 0]], np.cross(P[F[:, 1]], P[F[:, 2]])).sum() / 6
def reassemble(T):
    """two halves side by side in y, cut faces down at z = zmin -> one body. Half A is turned up about x (a rotation);
    half B is turned the other way and then aligned to A by a 2-D rigid fit (ICP) of the outlines of the two cut faces"""
    from scipy.spatial import cKDTree
    c = T.mean(1); halves = [T[c[:, 1] > 0], T[c[:, 1] <= 0]]; out = []
    for H in halves:
        z0 = H[:, :, 2].min(); tol = 1e-3 * (H[:, :, 2].max() - z0)
        cut = np.all(np.abs(H[:, :, 2] - z0) < tol, axis=1)
        rim = H[~cut].reshape(-1, 3); rim = np.unique(np.round(rim[np.abs(rim[:, 2] - z0) < tol][:, :2], 6), axis=0)
        out.append((H[~cut], z0, rim))
    (A, zA, rimA), (B, zB, rimB) = out
    # A: (x, y, z) -> (X, Y, Z) = (x, z - zA, -y)            [rotation about x]
    # B: (x, y, z) -> (x, -(z - zB), y) or (-x, -(z - zB), -y) [rotations], then a rigid 2-D fit in the (X, Z) plane
    rA = np.stack([rimA[:, 0], -rimA[:, 1]], -1); tree = cKDTree(rA); best = None
    for v, (sx, sz) in enumerate([(1, 1), (-1, -1)]):
        rB = np.stack([sx * rimB[:, 0], sz * rimB[:, 1]], -1)
        Rm = np.eye(2); t = rA.mean(0) - rB.mean(0)
        for it in range(60):
            q = rB @ Rm.T + t; d, j = tree.query(q); m = d < np.percentile(d, 90)
            P1, P2 = rB[m], rA[j[m]]; c1, c2 = P1.mean(0), P2.mean(0)
            U, S, Vt = np.linalg.svd((P1 - c1).T @ (P2 - c2)); Rn = (U @ Vt).T
            if np.linalg.det(Rn) < 0: Vt[-1] *= -1; Rn = (U @ Vt).T
            Rm, t = Rn, c2 - c1 @ Rn.T
        err = tree.query(rB @ Rm.T + t)[0].mean()
        if best is None or err < best[0]: best = (err, sx, sz, Rm, t)
    err, sx, sz, Rm, t = best
    print('   halves matched along the cut: mean outline mismatch %.3f units' % err)
    VA = A.reshape(-1, 3); VB = B.reshape(-1, 3)
    PA = np.stack([VA[:, 0], VA[:, 2] - zA, -VA[:, 1]], -1)
    q = np.stack([sx * VB[:, 0], sz * VB[:, 1]], -1) @ Rm.T + t
    PB = np.stack([q[:, 0], -(VB[:, 2] - zB), q[:, 1]], -1)
    return np.concatenate([PA.reshape(-1, 3, 3), PB.reshape(-1, 3, 3)], 0)
def decimate(P, F, target):
    if len(F) <= target: return P, F
    ext = P.max(0) - P.min(0); cell = (np.prod(ext) / (target * 0.55)) ** (1 / 3) / 2.2
    for _ in range(12):
        key = np.floor((P - P.min(0)) / cell).astype(np.int64)
        _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        acc = np.zeros((cnt.size, 3)); np.add.at(acc, inv.ravel(), P); Pn = acc / cnt[:, None]
        Fn = inv.ravel()[F]; Fn = Fn[(Fn[:, 0] != Fn[:, 1]) & (Fn[:, 1] != Fn[:, 2]) & (Fn[:, 0] != Fn[:, 2])]
        _, keep = np.unique(np.sort(Fn, 1), axis=0, return_index=True); Fn = Fn[np.sort(keep)]
        if len(Fn) <= target * 1.05: return Pn, Fn
        cell *= 1.12
    return Pn, Fn
def normals(P, F):
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def principal(P, F):
    """volume centroid and inertia axes of the closed mesh: x = smallest moment (long axis), z = largest (spin)"""
    v0, v1, v2 = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; vol = np.einsum('ij,ij->i', v0, np.cross(v1, v2)) / 6
    cen = ((v0 + v1 + v2) / 4 * vol[:, None]).sum(0) / vol.sum()
    X = P - cen; C = X.T @ X / len(X); w, E = np.linalg.eigh(C)             # covariance: largest variance = long axis
    E = E[:, ::-1]                                                          # columns: long, middle, short
    if np.linalg.det(E) < 0: E[:, 2] *= -1
    return cen, E
MODELS = [  # NAIF-style id, file, name, volume-equivalent radius (km), how to orient
    (2101955, 'Asteroid 101955 Bennu', 0.24222, 'model', 'OSIRIS-REx (NASA/Goddard/University of Arizona) shape model'),
    (2025143, 'Asteroid 25143 Itokawa', 0.165, 'halves', 'Hayabusa (JAXA) shape model, via NASA 3D Resources'),
    (2000433, 'Asteroid 433 Eros', 8.42, 'halves', 'NEAR Shoemaker (NASA/JHUAPL) shape model'),
    (2000216, 'Asteroid 216 Kleopatra', 61.0, 'pca', 'radar shape model (Arecibo), NASA 3D Resources'),
    (2004179, 'Asteroid 4179 Toutatis', 1.225, 'pca', 'radar shape model (Goldstone/Arecibo), NASA 3D Resources'),
    (2001620, 'Asteroid 1620 Geographos', 1.28, 'pca', 'radar shape model, NASA 3D Resources'),
    (2006489, 'Asteroid 6489 Golevka', 0.265, 'pca', 'radar shape model, NASA 3D Resources'),
    (2004486, 'Asteroid 4486 Mithra', 0.887, 'pca', 'radar shape model, NASA 3D Resources'),
    (2008567, 'Asteroid 8567 1996 HW1', 1.04, 'pca', 'radar shape model, NASA 3D Resources'),
    (2000004, 'Asteroid 4 Vesta (A)', 261.4, 'model', 'Dawn (NASA/JPL/DLR) shape model'),
]
TARGET = {2000004: 60000, 2000433: 40000, 2025143: 40000, 2101955: 30000}
man = {}
for bid, f, Req, how, credit in MODELS:
    T = load(f); print(f, len(T), 'triangles')
    if how == 'halves': T = reassemble(T)
    ext = (T.reshape(-1, 3).max(0) - T.reshape(-1, 3).min(0)).max()
    P, F = weld(T, ext * 2e-5)
    if signed_volume(P, F) < 0: F = F[:, ::-1]
    P, F = decimate(P, F, TARGET.get(bid, 20000))
    if signed_volume(P, F) < 0: F = F[:, ::-1]
    cen, E = principal(P, F)
    P = P - cen
    if how in ('pca', 'halves'): P = P @ E
    vol = abs(signed_volume(P, F)); s = Req / ((3 * vol / (4 * math.pi)) ** (1 / 3)); P = P * s
    N = normals(P, F)
    lim = np.abs(P).max() * 1.0001
    q = np.round(P / lim * 32767).astype('<i2'); nq = np.zeros((len(N), 4), np.int8); nq[:, :3] = np.round(N * 127)
    idx = F.astype('<u2' if len(P) < 65536 else '<u4')
    with open(OUT + '%d.bin' % bid, 'wb') as o:
        o.write(np.array([len(P), len(F)], '<i4').tobytes()); o.write(np.array([lim], '<f4').tobytes())
        o.write(q.tobytes()); o.write(nq.tobytes()); o.write(idx.tobytes())
    ext3 = P.max(0) - P.min(0)
    man[str(bid)] = dict(url='data/shapes/%d.bin' % bid, nv=len(P), nt=len(F), idx32=len(P) >= 65536, extent=[round(x, 4) for x in ext3], credit=credit)
    print('   ->', len(P), 'vertices,', len(F), 'triangles; extent %.3f x %.3f x %.3f km;' % tuple(ext3), os.path.getsize(OUT + '%d.bin' % bid) // 1024, 'kB')
json.dump(man, open('/home/claude/solar/data/shapes.json', 'w'), indent=1)
