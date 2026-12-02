import sys, numpy as np, time
from scipy.ndimage import map_coordinates
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
import cf4_flows as F
D = '/home/claude/incoming/p4/cf4/'
L = 1000.0
for name in ['CF4_new_64-z008_velocity.fits', 'CF4gp_new_64-z008_velocity.fits']:
    v64 = read(D + name)[0][1].astype(np.float32) * 52.0
    n2 = 64; c2 = L / n2
    V2 = v64[::-1]                                   # components -> (SGX, SGY, SGZ)
    def vel(p, V2=V2, c2=c2):
        ii = np.stack([(p[:, 2] + L / 2) / c2 - 0.5, (p[:, 1] + L / 2) / c2 - 0.5, (p[:, 0] + L / 2) / c2 - 0.5])
        return np.stack([map_coordinates(V2[k], ii, order=1, mode='nearest') for k in range(3)], 1)
    F.vel = vel
    rng = np.random.default_rng(2026)
    g = np.arange(-180, 181, 14.0)
    S = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3) + rng.uniform(-7, 7, (g.size ** 3, 3))
    S = S[np.linalg.norm(S, axis=1) < 185]
    T = F.streamlines(S, step=1.5, nmax=400)
    b0 = F.basin(S); b1 = F.basin(T[:, -1])
    print(name)
    print('  ', ' '.join(f'{k}:{np.mean(b1[b0 == k] == k) * 100:.0f}%' for k in range(1, 10) if (b0 == k).sum()))
    lg = F.streamlines(np.zeros((1, 3)), step=0.5, nmax=1200)[0]
    print('   LG line ends at', lg[-1].round(1), 'basin', F.basin(lg[-1:]), ' v(0) =', vel(np.zeros((1, 3)))[0].round(0))
