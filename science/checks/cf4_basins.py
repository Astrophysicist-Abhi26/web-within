"""P2-CF4-MESH (task W2-02): World 2's six Cosmicflows-4 basin surfaces against the watershed grid they came from.

For each basin (Dupuy & Courtois 2023 watersheds, 128^3 cells over 1000 Mpc/h, indexed [SGZ, SGY, SGX]):
 1. rebuild the surface exactly as the build does (Gaussian filter sigma 1.3 cells, marching cubes at 0.5, 14 Taubin
    iterations) and check the shipped file reproduces it within its 0.05 Mpc packing;
 2. topology of the shipped surface: manifold and boundary edges, connected components, Euler characteristic, genus;
 3. enclosed volume (divergence theorem, closed pieces only) against the basin's voxel volume;
 4. what the Gaussian filter does to membership: Jaccard index and connected pieces of {filtered > 0.5} vs the basin voxels;
 5. how far the shipped surface lies from the basin's voxel boundary (signed distance, in Mpc).
Units: World 2 uses Mpc = (Mpc/h) / 0.681."""
import base64, json, sys
import numpy as np
from scipy import ndimage
from skimage.measure import marching_cubes, euler_number
from common import find, record, run, REPO

L, N, H = 1000.0, 128, 0.681
C = L / N                                                   # cell size, Mpc/h
NAMES = {1: 'Laniakea', 2: 'Apus', 3: 'Hercules', 4: 'Lepus', 5: 'Perseus-Pisces', 6: 'Shapley'}

def read_fits_cube(path):
    sys.path.insert(0, str(find('fitsmini')))
    from fitsmini import read
    return read(str(path))[0][1]

def taubin(xyz, f, iters=14, lam=0.55, mu=-0.58):           # identical to the build (cf4_w2.py)
    nbr = [set() for _ in range(len(xyz))]
    for a, b, c in f: nbr[a].update((b, c)); nbr[b].update((a, c)); nbr[c].update((a, b))
    rows = np.repeat(np.arange(len(xyz)), [len(q) for q in nbr]); cols = np.fromiter((j for q in nbr for j in q), int)
    deg = np.bincount(rows, minlength=len(xyz)).astype(float)
    for _ in range(iters):
        for l in (lam, mu):
            avg = np.zeros_like(xyz); np.add.at(avg, rows, xyz[cols]); avg /= np.maximum(deg, 1)[:, None]
            xyz = xyz + l * (avg - xyz)
    return xyz

def topology(V, F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    ue, cnt = np.unique(e, axis=0, return_counts=True)
    used = np.unique(F)
    # connected pieces through shared edges
    parent = np.arange(V.shape[0])
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b in ue:
        ra, rb = root(a), root(b)
        if ra != rb: parent[ra] = rb
    roots = np.array([root(i) for i in used]); comp_of = dict(zip(used, roots))
    pieces = []
    for r in np.unique(roots):
        vs = used[roots == r]; vset = set(vs.tolist())
        fm = np.array([comp_of[t[0]] == r for t in F]); Fc = F[fm]
        ec = np.sort(np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]]), axis=1)
        uec, cc = np.unique(ec, axis=0, return_counts=True)
        chi = len(vs) - len(uec) + len(Fc)
        closed = bool(np.all(cc == 2))
        vol = float(abs(np.einsum('ij,ij->i', V[Fc[:, 0]], np.cross(V[Fc[:, 1]], V[Fc[:, 2]])).sum()) / 6) if closed else None
        pieces.append({'faces': int(len(Fc)), 'vertices': int(len(vs)), 'euler': int(chi), 'closed': closed,
                       'genus': int((2 - chi) // 2) if closed else None, 'boundary_edges': int((cc == 1).sum()),
                       'nonmanifold_edges': int((cc > 2).sum()), 'volume': vol})
    pieces.sort(key=lambda p: -p['faces'])
    return {'vertices': int(len(used)), 'edges': int(len(ue)), 'faces': int(len(F)), 'euler': int(len(used) - len(ue) + len(F)),
            'boundary_edges': int((cnt == 1).sum()), 'nonmanifold_edges': int((cnt > 2).sum()), 'pieces': pieces}

def main():
    cf4 = find('cf4'); boa_path = find('cf4', 'ws/CF4_new_128-z008_BoA.fits')
    BoA = read_fits_cube(boa_path).astype(np.int8)
    app = find('appdata'); bfile = app / 'w2_basins.txt'; meta_file = app / 'w2_cf4.json'
    meta = json.loads(meta_file.read_text())
    a, b = bfile.read_text().split('|')
    rec = np.frombuffer(base64.b64decode(a), np.int16).reshape(-1, 6)
    T = np.frombuffer(base64.b64decode(b), np.uint32)
    VS = rec[:, :3].astype(float) * meta.get('pack', 0.05)              # World-2 Mpc
    res, worst_repro, all_ok = {}, 0.0, True
    for bas in meta['basins']:
        k = bas['k']; name = NAMES[k]
        F = T[bas['i0']:bas['i0'] + bas['ni']].reshape(-1, 3).astype(np.int64)
        V = VS                                                          # global vertex array, F indexes it
        top = topology(V, F)
        B = BoA == k
        nvox = int(B.sum()); vox_vol = nvox * C ** 3                     # (Mpc/h)^3
        mesh_vol = sum(p['volume'] for p in top['pieces'] if p['closed']) * H ** 3   # World-2 Mpc^3 -> (Mpc/h)^3
        # 1. rebuild as the build does
        m = ndimage.gaussian_filter(B.astype(np.float32), 1.3)
        v, f, _, _ = marching_cubes(m, 0.5, step_size=1 if k == 1 else 2)
        xyz = taubin((v[:, ::-1] + 0.5) * C - L / 2, f) / H                 # World-2 Mpc
        Vs = VS[bas['v0']:bas['v0'] + bas['nv']]
        repro = float(np.abs(xyz - Vs).max()) if xyz.shape == Vs.shape else None
        if repro is None or repro > 0.0251: all_ok = False
        worst_repro = max(worst_repro, repro if repro is not None else 1e9)
        # 4. Gaussian filter vs the voxels
        S = m > 0.5
        lb, nB = ndimage.label(B); ls, nS = ndimage.label(S)
        nB26 = ndimage.label(B, np.ones((3, 3, 3)))[1]; nS26 = ndimage.label(S, np.ones((3, 3, 3)))[1]
        big = np.bincount(lb.ravel())[1:]; main_frac = float(big.max() / big.sum())
        jac = float((B & S).sum() / (B | S).sum())
        # 5. distance of the shipped surface from the voxel boundary: signed distance (cells), + outside
        sd = ndimage.distance_transform_edt(~B) - ndimage.distance_transform_edt(B)
        idx = ((Vs * H + L / 2) / C - 0.5)[:, ::-1].T                     # fractional [z, y, x]
        d = ndimage.map_coordinates(sd.astype(np.float32), idx, order=1, mode='nearest') * C / H   # World-2 Mpc
        res[name] = {
            'voxels': nvox, 'voxel_volume_Mpch3': vox_vol, 'published_vol_field': bas.get('vol'),
            'mesh': top, 'mesh_volume_Mpch3_closed_pieces': mesh_vol,
            'mesh_to_voxel_volume_ratio': mesh_vol / vox_vol if vox_vol else None,
            'reproduced_max_abs_diff_Mpc': repro,
            'voxel_pieces_6conn': int(nB), 'filtered_pieces_6conn': int(nS), 'voxel_pieces_26conn': int(nB26), 'filtered_pieces_26conn': int(nS26),
            'largest_voxel_piece_fraction': main_frac,
            'euler_voxels': int(euler_number(B, connectivity=1)), 'euler_filtered': int(euler_number(S, connectivity=1)),
            'jaccard_filtered_vs_voxels': jac,
            'filtered_minus_voxels': {'gained': int((S & ~B).sum()), 'lost': int((B & ~S).sum())},
            'surface_signed_distance_Mpc': {'median': float(np.median(d)), 'p05': float(np.percentile(d, 5)), 'p95': float(np.percentile(d, 95)),
                                           'max_abs': float(np.abs(d).max())},
        }
        r = res[name]; mt = r['mesh']
        print(f"{name:15s} voxels {nvox:7d} ({vox_vol/1e6:6.2f}e6 (Mpc/h)^3; field 'vol' {bas.get('vol')}) | mesh pieces {len(mt['pieces'])}, "
              f"closed {sum(p['closed'] for p in mt['pieces'])}, boundary edges {mt['boundary_edges']}, non-manifold {mt['nonmanifold_edges']}, "
              f"genus of largest {mt['pieces'][0]['genus']} | mesh/voxel volume {r['mesh_to_voxel_volume_ratio'] and round(r['mesh_to_voxel_volume_ratio'], 3)} | "
              f"Jaccard {jac:.3f}, pieces {nB}->{nS} (26-conn {nB26}->{nS26}, largest {main_frac:.3f}), Euler {r['euler_voxels']}->{r['euler_filtered']} | surface distance median {r['surface_signed_distance_Mpc']['median']:+.2f} Mpc, "
              f"p95 {r['surface_signed_distance_Mpc']['p95']:+.2f} | rebuild diff {repro}")
    open_any = any(p['boundary_edges'] for r in res.values() for p in r['mesh']['pieces'])
    nonman = sum(r['mesh']['nonmanifold_edges'] for r in res.values())
    verdict = 'PASS' if all_ok else 'FAIL'
    summary = (f"shipped surfaces {'reproduce' if all_ok else 'do NOT reproduce'} the build within the 0.05 Mpc packing (worst {worst_repro:.4f} Mpc); "
               f"{'some surfaces are open' if open_any else 'all surfaces closed'}; non-manifold edges {nonman}; "
               "Gaussian filtering changes membership (see Jaccard) - measured, no acceptance threshold set")
    record('P2-CF4-MESH', ['W2-02'], verdict, summary, res,
           inputs=[boa_path, bfile, meta_file], tolerance='rebuild reproduces shipped vertices within 0.0251 Mpc (packing half-step)',
           limitations=['Voxel boundaries are uncertain by half a cell (3.9 Mpc/h = 5.7 Mpc); distances below that are not meaningful.',
                        'Volumes compare the displayed envelope with the watershed voxels of one CF4 reconstruction; no posterior spread.',
                        "The field 'vol' copied from the paper's table is shown as stored; its units are not stated in the build."])

run('P2-CF4-MESH', ['W2-02'], main)
