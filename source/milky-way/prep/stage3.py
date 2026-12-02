"""Stage 3: where the engine's young stars and HII regions are born: a 1024^2 birth map over +-20.48 kpc (40 pc pixels;
R = young blue light, G = HII regions, sqrt-encoded), and the HII regions of the map one by one (position, brightness, size)."""
import json, numpy as np, cv2
from common import *
from PIL import Image
OUT = '/home/claude/galaxy/maps/'
img = np.load('work/out_lin.npy').astype(np.float32)          # de-dusted light, +-20.48 kpc at 4096^2 (10 pc)
n = img.shape[0]; kp = 40.96 / n
yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X = (xx - n/2 + 0.5) * kp; Y = -(yy - n/2 + 0.5) * kp; R = np.hypot(X, Y)
Rs, Gs, Bs = (cv2.GaussianBlur(img[..., k], (0, 0), 2.0) for k in range(3))
L = Rs * 0.2126 + Gs * 0.7152 + Bs * 0.0722
yf = np.clip((Bs / np.maximum(Rs, 1e-7) - 0.75) / 0.6, 0, 1)
young = L * yf ** 2 * smoothstep(2.4, 3.6, R) * (1 - smoothstep(18.5, 20.3, R))
# HII regions: pink-magenta knots (R/G > 2.4 and B/G > 1.0 in linear light) on the 8 pc grid of the original map
lin = np.load('work/top_lin.npy', mmap_mode='r')
spots = []
hii = np.zeros((n, n), np.float32)
T = 2500
for ty in range(0, 10000, T):
    for tx in range(0, 10000, T):
        t = np.asarray(lin[ty:ty + T, tx:tx + T]).astype(np.float32)
        t = cv2.resize(t, (T // 2, T // 2), interpolation=cv2.INTER_AREA)        # 125 px/kpc
        s = cv2.GaussianBlur(t, (0, 0), 0.8)
        r, gg, b = s[..., 0], s[..., 1], s[..., 2]
        m = ((r > 2.0 * gg) & (b > 0.85 * gg) & (r > 0.015)).astype(np.uint8)
        k, lab, st, cen = cv2.connectedComponentsWithStats(m, connectivity=8)
        for i in range(1, k):
            area = st[i, cv2.CC_STAT_AREA]
            if area < 3: continue
            cx, cy = cen[i]
            fx = (tx + (cx + 0.5) * 2) ; fy = (ty + (cy + 0.5) * 2)            # source px
            xk = (fx - CEN) / PPK; yk = -(fy - CEN) / PPK
            if np.hypot(xk, yk) > 19.5 or np.hypot(xk, yk) < 0.3: continue
            sel = lab == i
            flux = float((r[sel] - gg[sel]).sum()) * (8e-3 ** 2) * 1e6 * S0          # Lsun-ish (pc^2 * Lsun/pc^2)
            spots.append([round(xk, 4), round(yk, 4), round(flux, 1), round(float(np.sqrt(area / np.pi)) * 8.0, 1)])
print('HII regions', len(spots))
for x, y, f, rad in spots:
    i = int((20.48 - y) / kp); j = int((x + 20.48) / kp)
    if 0 <= i < n and 0 <= j < n: hii[i, j] += f
hii = cv2.GaussianBlur(hii, (0, 0), 1.5)
def enc(a, N=1024):
    a = cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
    return np.clip(np.round(np.sqrt(a / np.percentile(a[a > 0], 99.9)) * 255), 0, 255).astype(np.uint8)
Image.fromarray(np.dstack([enc(young), enc(hii), np.zeros((1024, 1024), np.uint8)])).save(OUT + 'mw_births.png', optimize=True)
spots.sort(key=lambda s: -s[2])
json.dump({'note': 'HII regions of the ESA/Gaia map (display kpc: x toward l=270, y Sun->centre), brightness (arb. Lsun), radius pc', 'hii': spots}, open(OUT + 'mw_hii.json', 'w'), separators=(',', ':'))
import os; print('births', os.path.getsize(OUT + 'mw_births.png') // 1024, 'kB; hii', os.path.getsize(OUT + 'mw_hii.json') // 1024, 'kB')
fl = np.array([s[2] for s in spots]); rad = np.array([s[3] for s in spots])
print('flux p10/50/90/99', np.percentile(fl, [10, 50, 90, 99]).round(1), 'radius p50/90/99 pc', np.percentile(rad, [50, 90, 99]).round(1))
