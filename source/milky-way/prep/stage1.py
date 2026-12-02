"""Stage 1: the face-on map in linear light, the bar twisted to the measured angle, the Sagittarius dwarf removed.
Writes /home/claude/galaxy/prep/work/top_lin.npy (10000 x 10000 x 3 float16) and a 50 px/kpc preview grid."""
import os, time, numpy as np, cv2
from common import *
os.makedirs('work', exist_ok=True)
t0 = time.time()
lin = load_lin('top.jpg')                          # (10000, 10000, 3) float32
print('loaded', time.time() - t0)
H = lin.shape[0]
# ---- 1) twist the bar region: output at angle th samples the input at th - d(R), d = (BAR0 - BAR_MAP) inside 3 kpc, 0 beyond 5.5
r = int(5.8 * PPK); c0 = int(CEN) - r; sz = 2 * r
yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
X = xx + c0 + 0.5 - CEN; Y = yy + c0 + 0.5 - CEN            # image px (y down) relative to the centre
R = np.hypot(X, Y) / PPK
d = np.radians(BAR0 - BAR_MAP) * (1 - smoothstep(3.0, 5.5, R)) * SIGN if (SIGN := float(os.environ.get('TWIST_SIGN', '1'))) else 0
c, s = np.cos(-d), np.sin(-d)
mx = (X * c - Y * s + CEN - 0.5).astype(np.float32); my = (X * s + Y * c + CEN - 0.5).astype(np.float32)
del X, Y, R, xx, yy
sub = lin[c0 - 8:c0 + sz + 8, c0 - 8:c0 + sz + 8]
tw = cv2.remap(sub, mx - (c0 - 8), my - (c0 - 8), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
lin[c0:c0 + sz, c0:c0 + sz] = tw; del tw, sub, mx, my
print('twisted', time.time() - t0)
# ---- 2) the Sagittarius dwarf (centred at (-2.6, +17.7) kpc in the map, its glow out to ~1.5 kpc) -> the disc at the same
#         radius 12 deg either side (its texture, arms and grain), matched in brightness, blended through a soft mask
sx, sy = CEN - 2.6 * PPK, CEN - 17.7 * PPK
rr = int(2.2 * PPK); x0, y0 = int(sx - rr), max(int(sy - rr), 0); y1 = int(sy + rr)
yy, xx = np.mgrid[y0:y1, x0:x0 + 2 * rr].astype(np.float32) + 0.5
dk = np.hypot(xx - sx, yy - sy) / PPK
m = 1 - smoothstep(1.4, 2.0, dk)
fills = []
for deg in (12, -12):
    a = np.radians(deg); ca, sa = np.cos(a), np.sin(a)
    qx = ((xx - CEN) * ca - (yy - CEN) * sa + CEN - 0.5).astype(np.float32); qy = ((xx - CEN) * sa + (yy - CEN) * ca + CEN - 0.5).astype(np.float32)
    fills.append(cv2.remap(lin, qx, qy, cv2.INTER_LINEAR))
fill = 0.5 * (fills[0] + fills[1])
reg = lin[y0:y1, x0:x0 + 2 * rr]
ring = (dk > 2.0) & (dk < 2.2)
k = (reg[ring].mean(0) / np.maximum(fill[ring].mean(0), 1e-9)).astype(np.float32)
lin[y0:y1, x0:x0 + 2 * rr] = reg * (1 - m[..., None]) + fill * k * m[..., None]
print('sgr removed', time.time() - t0)
np.save('work/top_lin.npy', lin.astype(np.float16))
# ---- 3) a 50 px/kpc grid over +-20.48 kpc (2048^2) for the envelope and previews
pad = int(round((20.48 - 20.0) * PPK))
big = cv2.copyMakeBorder(lin, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
g50 = cv2.resize(big, (2048, 2048), interpolation=cv2.INTER_AREA)
np.save('work/g50.npy', g50)
print('done', time.time() - t0)
