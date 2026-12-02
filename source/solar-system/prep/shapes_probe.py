import numpy as np, glob, os
for f in sorted(glob.glob('git/shapes/*.stl')):
    b = open(f, 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('attr', '<u2')]))
    V = a['v'].reshape(-1, 3).astype(np.float64)
    c = V.mean(0); lo, hi = V.min(0), V.max(0)
    # volume-weighted centroid and inertia from the closed triangle mesh (signed tetrahedra)
    v0, v1, v2 = a['v'][:, 0].astype(np.float64), a['v'][:, 1].astype(np.float64), a['v'][:, 2].astype(np.float64)
    vol = np.einsum('ij,ij->i', v0, np.cross(v1, v2)) / 6; Vt = vol.sum(); cen = ((v0 + v1 + v2) / 4 * vol[:, None]).sum(0) / Vt
    req = (3 * abs(Vt) / (4 * np.pi)) ** (1 / 3)
    X = V - cen; C = X.T @ X / len(X); w, E = np.linalg.eigh(C)
    print(os.path.basename(f)[:30].ljust(30), n, 'tris; bbox', np.round(lo, 2), np.round(hi, 2), 'centroid', np.round(cen, 2), 'Req %.3f' % req, 'axes var', np.round(w, 2), 'eig cols\n', np.round(E, 2))
