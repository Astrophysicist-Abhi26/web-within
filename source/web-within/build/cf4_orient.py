import sys, numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
D = '/home/claude/incoming/p4/cf4/'; L = 1000.0
def sample(A, p, order):          # p: SG x,y,z Mpc/h; order: which SG axis each array axis is
    n = A.shape[0]; c = L / n
    ii = np.stack([(p[:, order[k]] + L / 2) / c - 0.5 for k in range(3)])
    return map_coordinates(A, ii, order=1)
# known structures (SG Mpc/h, from Tully et al. / Courtois et al.): Virgo, Coma, Perseus, Shapley core, Centaurus, Hydra, Norma
KN = {'Virgo': (-3.7, 13.4, -0.9), 'Coma': (0.0, 73.0, 10.0), 'Perseus': (50.0, -10.0, -12.0), 'Shapley': (-121.0, 73.0, -5.0),
      'Centaurus': (-34.0, 15.0, -7.0), 'Hydra': (-28.0, 22.0, -28.0), 'Norma': (-50.0, -7.0, 7.0), 'Local Void': (-5.0, 5.0, 25.0)}
P = np.array(list(KN.values()))
d = np.load(D + 'new_CF4pp_mean_std_grids.npz')['d_mean'].astype(np.float32)
d64 = read(D + 'CF4_new_64-z008_delta.fits')[0][1].astype(np.float32)
for nm, A in [('CF4++ d_mean', d), ('CF4 64^3 delta', d64)]:
    for lab, order in [('[SGZ,SGY,SGX]', (2, 1, 0)), ('[SGX,SGY,SGZ]', (0, 1, 2))]:
        s = sample(A, P, order)
        print(f'{nm:15s} {lab}: ' + ' '.join(f'{k}={v:+.2f}' for k, v in zip(KN, s)) + f'   sum(clusters)={s[:7].sum():+.2f}')
