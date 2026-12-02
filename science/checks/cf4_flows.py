"""P2-CF4-FLOW (task W2-02): World 2's flow lines.

 1. Integrity of the shipped file w2_flows.txt: number of lines and vertices, labels, the 0.05 Mpc packing bound.
 2. Rebuild the lines exactly as the build does (cf4_w2.py: seeds on a jittered 17 Mpc/h grid inside 190 Mpc/h, CF4
    velocity field 64^3 x 52 km/s, midpoint steps of 1 Mpc/h, stop below 20 km/s or beyond 330 Mpc/h).
 3. Selection: the build keeps a line only if it starts in basins 1-6 and ends in the same basin. How many seeds are
    dropped, per basin? This is the "selected paths may hide ambiguous connections" question.
 4. Boundary crossings: how much of each kept line runs outside its own basin's voxels.
 5. Step-size convergence: end basin and end point with steps of 0.5 and 2 Mpc/h instead of 1.
 6. Whether the disagreement between lines and basins comes from the grid's axis order (it does not if the build's
    order agrees best) and whether the newer CF4++ mean field agrees better.
A streamline of today's velocity field is not the path a galaxy has travelled; that is a labelling issue, not tested here."""
import base64, json, sys
import numpy as np
from scipy.ndimage import map_coordinates
from common import find, record, run

L, H = 1000.0, 0.681

def main():
    sys.path.insert(0, str(find('fitsmini'))); from fitsmini import read
    app = find('appdata'); ffile = app / 'w2_flows.txt'; meta_file = app / 'w2_cf4.json'
    meta = json.loads(meta_file.read_text())
    raw = np.frombuffer(base64.b64decode(ffile.read_text()), np.uint8).reshape(-1, 8)
    pos = raw[:, :6].copy().view(np.int16).reshape(-1, 3).astype(float) * meta.get('pack', 0.05)
    lab = raw[:, 7]; lens = np.array(meta['lens'])
    starts = np.r_[0, np.cumsum(lens)[:-1]]
    line_lab = lab[starts]
    const = all(np.all(lab[s:s + n] == lab[s]) for s, n in zip(starts, lens))
    seg = np.concatenate([np.linalg.norm(np.diff(pos[s:s + n], axis=0), axis=1) for s, n in zip(starts, lens) if n > 1])
    integrity = {'lines_incl_local_group': int(len(lens)), 'flow_lines': int((line_lab != 10).sum()), 'vertices': int(len(raw)),
                 'lines_ending_in_own_basin_codes_1_6': int(((line_lab >= 1) & (line_lab <= 6)).sum()),
                 'lines_ending_in_another_basin_codes_21_26': int(((line_lab >= 21) & (line_lab <= 26)).sum()),
                 'sum_of_lens_equals_vertices': bool(lens.sum() == len(raw)), 'label_constant_along_each_line': bool(const),
                 'labels': {int(k): int(v) for k, v in zip(*np.unique(line_lab, return_counts=True))},
                 'finite': bool(np.isfinite(pos).all()), 'packing_bound_Mpc_per_coordinate': meta.get('pack', 0.05) / 2,
                 'segment_length_Mpc': {'min': float(seg.min()), 'median': float(np.median(seg)), 'max': float(seg.max())}}
    print('shipped:', integrity)
    # ---- rebuild ----
    cf4 = find('cf4'); vfile = find('cf4', 'CF4_new_64-z008_velocity.fits'); bfile = find('cf4', 'ws/CF4_new_128-z008_BoA.fits')
    v64 = read(str(vfile))[0][1].astype(np.float32) * 52.0
    BoA = read(str(bfile))[0][1].astype(np.int8)
    c2, c = L / 64, L / 128
    def vel(p): return np.stack([map_coordinates(v64[k], np.stack([(p[:, j] + L / 2) / c2 - 0.5 for j in range(3)]), order=1, mode='nearest') for k in range(3)], 1)
    def basin(p):
        ii = np.clip(np.floor(np.stack([(p[:, k] + L / 2) / c - 0.5 for k in range(3)]) + 0.5).astype(int), 0, 127); return BoA[ii[2], ii[1], ii[0]]
    def lines(S, step, nmax, vmin=20.0, rmax=330.0):
        P = S.copy(); out = [P.copy()]; alive = np.ones(len(P), bool)
        for _ in range(nmax):
            v1 = vel(P); s1 = np.linalg.norm(v1, axis=1); alive &= (s1 > vmin) & (np.linalg.norm(P, axis=1) < rmax)
            d1 = v1 / np.maximum(s1, 1e-6)[:, None]; Pm = P + 0.5 * step * d1
            v2 = vel(Pm); d2 = v2 / np.maximum(np.linalg.norm(v2, axis=1), 1e-6)[:, None]
            P = np.where(alive[:, None], P + step * d2, P); out.append(P.copy())
            if not alive.any(): break
        return np.stack(out, 1)
    rng = np.random.default_rng(20261126)
    g = np.arange(-190, 191, 17.0)
    S = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + rng.uniform(-8.5, 8.5, (g.size ** 3, 3))
    S = S[np.linalg.norm(S, axis=1) < 190]
    Tr = lines(S, 1.0, 520)
    b0, b1 = basin(S), basin(Tr[:, -1])
    # the build also drops lines with fewer than 6 distinct points
    npts = np.array([1 + np.any(np.abs(np.diff(Tr[i], axis=0)) > 1e-9, axis=1).sum() for i in range(len(S))])
    keep = (b1 == b0) & (b0 >= 1) & (b0 <= 6) & (npts >= 6)
    sel = {}
    for k in range(0, 10):
        m = b0 == k
        if not m.any(): continue
        sel[int(k)] = {'seeds': int(m.sum()), 'kept': int((keep & m).sum()), 'ended_elsewhere': int((m & (b1 != b0)).sum()),
                       'too_short': int((m & (b1 == b0) & (npts < 6)).sum()),
                       'end_basins_of_dropped': {int(e): int(n) for e, n in zip(*np.unique(b1[m & (b1 != b0)], return_counts=True))}}
    print('rebuild: seeds', len(S), 'kept', int(keep.sum()), '(shipped', integrity['flow_lines'], ')')
    for k, v in sel.items(): print('  basin', k, v)
    # ---- boundary crossings of kept lines ----
    outside, reenter = [], 0
    for i in np.where(keep)[0]:
        P = Tr[i][np.r_[True, np.any(np.abs(np.diff(Tr[i], axis=0)) > 1e-9, axis=1)]]
        bb = basin(P) == b0[i]
        outside.append(1 - bb.mean())
        if (~bb).any() and bb[-1]: reenter += 1
    outside = np.array(outside)
    cross = {'kept_lines': int(keep.sum()), 'lines_with_any_vertex_outside_own_basin': int((outside > 0).sum()),
             'lines_leaving_and_reentering': int(reenter), 'fraction_of_vertices_outside_median': float(np.median(outside)),
             'fraction_of_vertices_outside_p95': float(np.percentile(outside, 95)), 'fraction_of_vertices_outside_max': float(outside.max())}
    print('crossings:', cross)
    # ---- step-size convergence ----
    conv = {}
    for st, nm in ((0.5, 1040), (2.0, 260)):
        T2 = lines(S, st, nm); e2 = basin(T2[:, -1])
        d = np.linalg.norm(T2[:, -1] - Tr[:, -1], axis=1) / H
        conv[str(st)] = {'end_basin_changed_fraction': float(np.mean(e2 != b1)), 'end_point_shift_Mpc_median': float(np.median(d)),
                         'end_point_shift_Mpc_p95': float(np.percentile(d, 95))}
    print('step convergence vs 1 Mpc/h:', conv)
    # ---- 6. is the agreement limited by the velocity grid's axis order? (verify before blaming the field) ----
    def agree(velf):
        P = S.copy(); alive = np.ones(len(P), bool)
        for _ in range(520):
            v1 = velf(P); s1 = np.linalg.norm(v1, axis=1); alive &= (s1 > 20) & (np.linalg.norm(P, axis=1) < 330)
            v2 = velf(P + 0.5 * v1 / np.maximum(s1, 1e-6)[:, None])
            P = np.where(alive[:, None], P + v2 / np.maximum(np.linalg.norm(v2, axis=1), 1e-6)[:, None], P)
            if not alive.any(): break
        b1x = basin(P); m = (b0 >= 1) & (b0 <= 6)
        return {'all_basins': float(np.mean(b1x[m] == b0[m])), **{str(k): float(np.mean(b1x[b0 == k] == k)) for k in range(1, 7)}}
    def vel_zyx(p): return np.stack([map_coordinates(v64[k], np.stack([(p[:, j] + L / 2) / c2 - 0.5 for j in (2, 1, 0)]), order=1, mode='nearest') for k in range(3)], 1)
    conv_test = {'cube_indexed_[x,y,z]_as_built': agree(vel), 'cube_indexed_[z,y,x]': agree(vel_zyx)}
    try:
        V = np.load(find('cf4', 'new_CF4pp_mean_std_grids.npz'))['v_mean'].astype(np.float32)
        def vel_pp(p): return np.stack([map_coordinates(V[k], np.stack([(p[:, j] + L / 2) / c - 0.5 for j in range(3)]), order=1, mode='nearest') for k in range(3)], 1)
        conv_test['CF4++_mean_128^3_[x,y,z]'] = agree(vel_pp)
    except Exception as e:
        conv_test['CF4++_mean_128^3'] = 'not run: ' + str(e)
    print('agreement of end basin with start basin:', conv_test)
    # decision D1 (3 Dec 2026): every line that starts in basins 1-6 (and is long enough to draw) must be shipped, coded by
    # whether it ends in its own basin (1-6) or another (21-26), in seed order, with its end basin in meta['ends']
    allseed = (b0 >= 1) & (b0 <= 6) & (npts >= 6)
    want = np.where(b1[allseed] == b0[allseed], b0[allseed], 20 + b0[allseed])
    got = line_lab[line_lab != 10]
    shown = {'seeds_in_basins_long_enough': int(allseed.sum()), 'expected_own_basin': int((want <= 6).sum()), 'expected_other_basin': int((want > 20).sum()),
             'codes_match_rebuild_line_by_line': bool(len(got) == len(want) and np.array_equal(got, want)),
             'end_basins_in_meta_match': bool('ends' in meta and np.array_equal(np.array(meta['ends'][:-1]), b1[allseed]))}
    print('all lines shown:', shown)
    ok = integrity['sum_of_lens_equals_vertices'] and integrity['label_constant_along_each_line'] and integrity['finite'] \
        and shown['codes_match_rebuild_line_by_line'] and shown['end_basins_in_meta_match']
    dropped = int(((b0 >= 1) & (b0 <= 6) & ~keep).sum()); inb = int(((b0 >= 1) & (b0 <= 6)).sum())
    summary = (f"{'all lines shown and coded' if ok else 'NOT all lines shown'}: file has {integrity['flow_lines']} flow lines + the Local Group line "
               f"({integrity['lines_ending_in_own_basin_codes_1_6']} ending in their own basin, {integrity['lines_ending_in_another_basin_codes_21_26']} in another), "
               f"{integrity['vertices']} vertices; the rebuild expects {shown['expected_own_basin']} + {shown['expected_other_basin']} of {shown['seeds_in_basins_long_enough']} seeds; "
               f"{cross['lines_with_any_vertex_outside_own_basin']} own-basin lines run partly outside their basin")
    record('P2-CF4-FLOW', ['W2-02'], 'PASS' if ok else 'FAIL', summary,
           {'shipped_file': integrity, 'all_lines_shown': shown, 'selection_by_start_basin': sel, 'boundary_crossings': cross, 'step_convergence': conv,
            'seeds': int(len(S)), 'kept_in_rebuild': int(keep.sum()), 'axis_order_and_field_test': conv_test},
           inputs=[ffile, meta_file, vfile, bfile],
           tolerance='file integrity; every line seeded in basins 1-6 shipped with the code the rebuild gives it (decision D1); crossings are measured, no threshold',
           limitations=['One CF4 velocity field (64^3, Courtois et al. 2023); no posterior spread.',
                        'The velocity grid is indexed as the build assumes ([SGX, SGY, SGZ]); that assumption is checked elsewhere (cf4_vel_check.py), not here.',
                        "Streamlines of today's field are not galaxy trajectories."])

run('P2-CF4-FLOW', ['W2-02'], main)
