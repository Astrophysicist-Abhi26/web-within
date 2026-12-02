import sys, numpy as np
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
D = '/home/claude/incoming/p4/cf4/'
BoA = read(D + 'ws/CF4_new_128-z008_BoA.fits')[0][1].astype(np.int8)
BoR = read(D + 'ws/CF4_new_128-z008_BoR.fits')[0][1].astype(np.int8)
L, n = 1000.0, 128; c = L / n
ATT = {1: ('Laniakea', (-62, -8, 39)), 2: ('Apus', (-125, -23, -31)), 3: ('Hercules', (-39, 70, 78)), 4: ('Lepus', (-62, -39, -109)),
       5: ('Perseus-Pisces', (47, -23, -31)), 6: ('Shapley', (-141, 62, -16)), 7: ('SDSS-1a', (117, 227, -227)), 8: ('SDSS-2a', (-102, 297, 102)), 9: ('SDSS-2b', (31, 289, 156))}
REP = {1: ('Sculptor Void', (23, -109, -16)), 2: ('near Bootes Void', (-31, 125, 8)), 3: ('DR + CSR', (133, -133, 62))}
idx = lambda v: int(np.floor((v + L / 2) / c))
for name, order in [('[SGZ,SGY,SGX]', (2, 1, 0)), ('[SGX,SGY,SGZ]', (0, 1, 2))]:
    okA = sum(BoA[tuple(idx(p[o]) for o in order)] == k for k, (nm, p) in ATT.items())
    okR = sum(BoR[tuple(idx(p[o]) for o in order)] == k for k, (nm, p) in REP.items())
    print(name, 'attractors in own basin:', okA, '/ 9; repellers:', okR, '/ 3')
print('centre voxels BoA', BoA[63:65, 63:65, 63:65].ravel(), 'BoR', BoR[63:65, 63:65, 63:65].ravel())
for k in range(10): print(k, ATT.get(k, ('none',))[0], int((BoA == k).sum()), 'voxels =', round((BoA == k).sum() * c ** 3 / 1e6, 2), 'x10^6 (Mpc/h)^3')
