import sys, numpy as np
sys.path.insert(0, '/home/claude/zoom/build')
from fitsmini import read
D = '/home/claude/incoming/p4/cf4/'
z = np.load(D + 'new_CF4pp_mean_std_grids.npz')
v = z['v_mean'].astype(np.float32); vr = z['vr_mean'].astype(np.float32)
n, L = 128, 1000.0; c = L / n
x = (np.arange(n) + 0.5) * c - L / 2
Z, Y, X = np.meshgrid(x, x, x, indexing='ij')       # array index order [SGZ, SGY, SGX]
R = np.sqrt(X ** 2 + Y ** 2 + Z ** 2) + 1e-6
m = (R > 30) & (R < 300)
for name, comps in [('v[0]=SGX,v[1]=SGY,v[2]=SGZ', (0, 1, 2)), ('v[0]=SGZ,v[1]=SGY,v[2]=SGX', (2, 1, 0))]:
    vx, vy, vz = v[comps[0]], v[comps[1]], v[comps[2]]
    pr = (vx * X + vy * Y + vz * Z) / R
    for sub in ['', '-']:
        p = -pr if sub else pr
        print(f'{sub}{name}: rms(vr - v.rhat) = {np.sqrt(np.mean((p[m] - vr[m]) ** 2)):.1f}  corr {np.corrcoef(p[m], vr[m])[0, 1]:.3f}')
# Local Group motion: velocity at the observer (average of the 8 central voxels)
cen = (slice(63, 65),) * 3
for comps in [(0, 1, 2), (2, 1, 0)]:
    vc = np.array([v[k][cen].mean() for k in comps])
    print('centre velocity (SGX,SGY,SGZ) with comps', comps, vc.round(0), '|v| =', round(float(np.linalg.norm(vc))))
def u(l, b):
    l, b = np.radians(l), np.radians(b); return np.array([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)])
SGX = u(137.37, 0.0); SGZ = u(47.37, 6.32); SGY = np.cross(SGZ, SGX); M = np.stack([SGX, SGY, SGZ])
lg = M @ u(276.4, 29.3)
print('LG CMB dipole direction in SG (Kogut+1993, l=276.4 b=29.3):', lg.round(3))
# 64^3 file
v64 = read(D + 'CF4_new_64-z008_velocity.fits')[0][1].astype(np.float32) * 52
n2 = 64; c2 = L / n2; x2 = (np.arange(n2) + 0.5) * c2 - L / 2
Z2, Y2, X2 = np.meshgrid(x2, x2, x2, indexing='ij')
cen2 = (slice(31, 33),) * 3
for comps in [(0, 1, 2), (2, 1, 0)]:
    vc = np.array([v64[k][cen2].mean() for k in comps]); print('64^3 centre velocity comps', comps, vc.round(0), round(float(np.linalg.norm(vc))))
# compare 64^3 field with the CF4++ field downsampled
vd = v.reshape(3, 64, 2, 64, 2, 64, 2).mean(axis=(2, 4, 6))
for comps in [(0, 1, 2), (2, 1, 0)]:
    cc = [np.corrcoef(vd[k].ravel(), v64[j].ravel())[0, 1] for k, j in zip((0, 1, 2), comps)]
    print('CF4++ vs 64^3 component correlations, 64 comps', comps, np.round(cc, 3))
