"""Streamlines of the Cosmicflows-4 peculiar-velocity field and their consistency with the CF4 basins of attraction.
Fields: CF4++ (Courtois et al. 2025, A&A 701, 187): mean of 10,000 HMC steps, 128^3 over 1000 Mpc/h, observer at the
centre, arrays indexed [SGX, SGY, SGZ] (as numpy reads them; checked on Shapley, Norma and the Local Void), velocity components (SGX, SGY, SGZ), km/s;
the watershed grid is indexed [SGZ, SGY, SGX] (every attractor of Table A.1 falls in its own basin).
Basins: Dupuy & Courtois (2023, A&A 678, 176) on the CF4 field of Courtois et al. (2023): 1 Laniakea, 2 Apus, 3 Hercules,
4 Lepus, 5 Perseus-Pisces, 6 Shapley, 7-9 SDSS basins."""
import sys, numpy as np, time
from scipy.ndimage import map_coordinates
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
D = '/home/claude/incoming/p4/cf4/'
L, n = 1000.0, 128; c = L / n
z = np.load(D + 'new_CF4pp_mean_std_grids.npz')
V = z['v_mean'].astype(np.float32)                # components (SGX, SGY, SGZ), each indexed [x, y, z]
BoA = read(D + 'ws/CF4_new_128-z008_BoA.fits')[0][1].astype(np.int8)
def idx(p):                                        # SG Mpc/h (N x 3) -> fractional indices of the velocity/density grids [x, y, z]
    return np.stack([(p[:, k] + L / 2) / c - 0.5 for k in range(3)])
def vel(p):
    ii = idx(p); return np.stack([map_coordinates(V[k], ii, order=1, mode='nearest') for k in range(3)], 1)
def basin(p):                                      # the watershed grid is indexed [z, y, x]
    ii = np.clip(np.floor(idx(p) + 0.5).astype(int), 0, n - 1); return BoA[ii[2], ii[1], ii[0]]
def streamlines(seeds, step=1.5, nmax=260, vmin=25.0, rmax=320.0, sign=1.0):
    P = seeds.copy(); out = [P.copy()]; alive = np.ones(len(P), bool)
    for k in range(nmax):
        v1 = vel(P); s1 = np.linalg.norm(v1, axis=1)
        alive &= (s1 > vmin) & (np.linalg.norm(P, axis=1) < rmax)
        d1 = sign * v1 / np.maximum(s1, 1e-6)[:, None]
        Pm = P + 0.5 * step * d1; v2 = vel(Pm); d2 = sign * v2 / np.maximum(np.linalg.norm(v2, axis=1), 1e-6)[:, None]
        Pn = P + step * d2
        P = np.where(alive[:, None], Pn, P); out.append(P.copy())
        if not alive.any(): break
    return np.stack(out, 1)                        # seeds x steps x 3
if __name__ == '__main__':
    rng = np.random.default_rng(2026)
    t0 = time.time()
    g = np.arange(-180, 181, 14.0)
    S = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + rng.uniform(-7, 7, (g.size ** 3, 3))
    S = S[np.linalg.norm(S, axis=1) < 185]
    T = streamlines(S)
    end = T[:, -1]; b0 = basin(S); b1 = basin(end)
    print(f'{len(S)} seeds, {T.shape[1]} steps, {time.time() - t0:.0f}s')
    for k in range(10):
        m = b0 == k
        if m.sum(): print(f'  basin {k}: {m.sum():4d} seeds, ends in same basin {np.mean(b1[m] == k) * 100:5.1f}%')
    # how far do lines travel before stopping, and where do Laniakea's lines end?
    lan = b0 == 1
    print('Laniakea line ends (median, Mpc/h):', np.median(end[lan], axis=0).round(1), 'spread', np.std(end[lan], axis=0).round(1))
    # the Local Group's own streamline
    lg = streamlines(np.zeros((1, 3)), step=0.5, nmax=900)[0]
    keep = np.r_[True, np.any(np.diff(lg, axis=0) != 0, axis=1)]
    lg = lg[keep]
    print('LG line: points', len(lg), 'ends at', lg[-1].round(1), 'basin', basin(lg[-1:]), 'path length', np.sum(np.linalg.norm(np.diff(lg, axis=0), axis=1)).round(1))
    print('velocity at origin (SGX,SGY,SGZ) km/s', vel(np.zeros((1, 3)))[0].round(0))
