import sys, numpy as np
from scipy.ndimage import map_coordinates
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
import cf4_flows as F
D = '/home/claude/incoming/p4/cf4/'; L = 1000.0
z = np.load(D + 'new_CF4pp_mean_std_grids.npz')
V = z['v_mean'].astype(np.float32)[::-1]
n = 128; c = L / n; x = (np.arange(n) + 0.5) * c - L / 2
Zg, Yg, Xg = np.meshgrid(x, x, x, indexing='ij'); R = np.sqrt(Xg ** 2 + Yg ** 2 + Zg ** 2)
rng = np.random.default_rng(2026)
g = np.arange(-180, 181, 14.0)
S = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + rng.uniform(-7, 7, (g.size ** 3, 3))
S = S[np.linalg.norm(S, axis=1) < 185]
b0 = F.basin(S)
for Rb in [100, 150, 200, 300]:
    m = R < Rb
    bulk = np.array([V[k][m].mean() for k in range(3)])
    Vb = V - bulk[:, None, None, None]
    F.vel = lambda p, Vb=Vb: np.stack([map_coordinates(Vb[k], F.idx(p), order=1, mode='nearest') for k in range(3)], 1)
    T = F.streamlines(S, step=1.5, nmax=400); b1 = F.basin(T[:, -1])
    lg = F.streamlines(np.zeros((1, 3)), step=0.5, nmax=1200)[0]
    print(f'bulk within {Rb}: {bulk.round(0)} |{np.linalg.norm(bulk):.0f}| ->', ' '.join(f'{k}:{np.mean(b1[b0 == k] == k) * 100:.0f}%' for k in range(1, 10)), '| LG ends', lg[-1].round(0), F.basin(lg[-1:]))
