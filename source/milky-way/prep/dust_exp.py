import numpy as np, cv2, time
from scipy import ndimage as ndi
from common import *
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/mw/'
g = np.load('work/g50.npy').astype(np.float32)      # 2048^2, 50 px/kpc, +-20.48 kpc
n = g.shape[0]; kp = 40.96 / n
L = g @ YW
t0 = time.time()
Ls = cv2.GaussianBlur(L, (0, 0), 0.7)
# the envelope: the 85th percentile over a disc of radius 200 pc, smoothed over ~80 pc
fp = (np.hypot(*np.mgrid[-10:11, -10:11]) <= 10)
E = ndi.percentile_filter(Ls, 85, footprint=fp)
E = cv2.GaussianBlur(E, (0, 0), 4)
print('envelope', time.time() - t0)
D = np.clip(Ls / np.maximum(E, 1e-6), 0.02, 1.0)
tau_dark = -np.log(D)
Rs = cv2.GaussianBlur(g[..., 0], (0, 0), 0.7); Bs = cv2.GaussianBlur(g[..., 2], (0, 0), 0.7)
Rl = cv2.GaussianBlur(g[..., 0], (0, 0), 10); Bl = cv2.GaussianBlur(g[..., 2], (0, 0), 10)
red_ex = np.log(np.maximum(Rs, 1e-6) / np.maximum(Bs, 1e-6)) - np.log(np.maximum(Rl, 1e-6) / np.maximum(Bl, 1e-6))
tau_red = np.maximum(red_ex, 0) / 0.38
np.save('work/dexp.npy', np.stack([Ls, E, tau_dark, red_ex]).astype(np.float32))
for name, arr, vmax in [('tau_dark', tau_dark, 2.0), ('tau_red', tau_red, 2.0), ('tau_min', np.minimum(tau_dark, tau_red), 1.5)]:
    v = np.clip(arr / vmax, 0, 1) ** 0.7
    cv2.imwrite(SP + f'dx_{name}.jpg', cv2.resize((v * 255).astype(np.uint8)[512:1536, 512:1536], (1024, 1024)))
# statistics in a ring around the Sun's radius
yy, xx = np.mgrid[0:n, 0:n]; R = np.hypot((xx - n/2 + 0.5)*kp, (yy - n/2 + 0.5)*kp)
for r0 in [3, 5, 8, 12]:
    m = (R > r0 - 0.5) & (R < r0 + 0.5)
    for nm, a in [('dark', tau_dark), ('red', tau_red), ('min', np.minimum(tau_dark, tau_red))]:
        print(r0, nm, 'p50 %.2f p90 %.2f p99 %.2f' % tuple(np.percentile(a[m], [50, 90, 99])))
