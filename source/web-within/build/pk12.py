"""Power spectrum of the new World 12 at the loop hand-off: the projected fill around the door, 247 um across."""
import json, numpy as np
m = json.load(open('/home/claude/zoom/out4/data/w12_ctx.json')); b = open('/home/claude/zoom/out4/data/w12_ctx.bin', 'rb').read()
dt = np.dtype([('x', '<i2'), ('y', '<i2'), ('z', '<i2'), ('r', 'u1'), ('f', 'u1')])
o, n = m['idx']['fine']; P = np.frombuffer(b[o:o + n], dt)
X = P['x'] / 10.0; Y = P['y'] / 10.0; R = P['r'] / 20.0; seg = (P['f'] >> 7) == 1
L = 247.0; N = 512; img = np.zeros((N, N))
i = np.nonzero(seg[:-1])[0]
x0, y0, x1, y1, r0 = X[i], Y[i], X[i + 1], Y[i + 1], R[i]
keep = (np.maximum(x0, x1) > -L / 2) & (np.minimum(x0, x1) < L / 2) & (np.maximum(y0, y1) > -L / 2) & (np.minimum(y0, y1) < L / 2)
x0, y0, x1, y1, r0 = x0[keep], y0[keep], x1[keep], y1[keep], r0[keep]
ln = np.hypot(x1 - x0, y1 - y0); ns = np.maximum(1, (ln / 0.2).astype(int))
for a, bb, c, d, r, k in zip(x0, y0, x1, y1, r0, ns):
    t = (np.arange(k) + 0.5) / k; xs = a + t * (c - a); ys = bb + t * (d - bb)
    ix = ((xs + L / 2) / L * N).astype(int); iy = ((ys + L / 2) / L * N).astype(int)
    ok = (ix >= 0) & (ix < N) & (iy >= 0) & (iy < N)
    np.add.at(img, (iy[ok], ix[ok]), 2 * r * 0.2)
F = np.abs(np.fft.fft2(img - img.mean())) ** 2
kx = np.fft.fftfreq(N) * N; KX, KY = np.meshgrid(kx, kx); K = np.hypot(KX, KY)
kb = np.arange(4, 41); pk = np.array([F[(K >= k - 0.5) & (K < k + 0.5)].mean() for k in kb])
s, c = np.polyfit(np.log(kb), np.log(pk), 1)
print('segments in window', len(x0), 'P(k) slope over wavelengths L/4..L/40:', round(s, 2))
