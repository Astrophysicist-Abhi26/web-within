"""Register NASA's PIA21611 2017 natural-colour polar map (Cassini ISS WAC, 25 Apr 2017, polar stereographic) to our
Saturn globe (saturn_globe_7936.png: equirectangular, planetocentric latitude, east longitude, the cap from mosaic polar5,
26 Apr 2017). Unknowns: the pole's pixel position in NASA's panel, its scale (km per pixel), its rotation and handedness.
Method: both unwrapped around the pole into (distance from the pole, angle); for each candidate centre, scale and
handedness the rotation comes from a circular cross-correlation along the angle (FFT); score = normalised correlation of
the high-passed green channel, 2,000-13,000 km from the pole."""
import sys, json, numpy as np, cv2
A, B = 60268.0, 54364.0; RC = A * A / B                    # radius of curvature at the pole (km)
G = cv2.imread(sys.argv[1], cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32)        # our globe, RGB
P = cv2.imread(sys.argv[2], cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32)        # NASA panel, RGB
H, W = G.shape[:2]
NR, NA = 220, 1440; rk = np.linspace(1000, 14000, NR)                                # km from the pole; angle samples
lam = np.arange(NA) * 360.0 / NA
# ours: planetographic colatitude from the distance, then planetocentric latitude -> map rows; east longitude -> columns
latg = 90 - np.degrees(rk / RC); latc = np.degrees(np.arctan((B / A) ** 2 * np.tan(np.radians(latg))))
row = (90 - latc)[:, None] / 180 * H - 0.5; col = (lam[None, :] / 360 * W - 0.5) % W
MX = np.ascontiguousarray(np.broadcast_to(col, (NR, NA)), dtype=np.float32); MY = np.ascontiguousarray(np.broadcast_to(row, (NR, NA)), dtype=np.float32)
def unwrap_ours(ch):
    return cv2.remap(G[..., ch], MX, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def hp(u, s=6):                                                # high-pass along both axes, then normalise each radius ring
    v = u - cv2.GaussianBlur(u, (0, 0), s)
    v = (v - v.mean(1, keepdims=True)) / (v.std(1, keepdims=True) + 1e-6); return v
OG = hp(unwrap_ours(1))
ang = np.radians(np.arange(NA) * 360.0 / NA)
best = (-9,)
STEP = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
import os
PROJ = os.environ.get('PROJ', 'equidistant')
C0 = json.loads(sys.argv[4]) if len(sys.argv) > 4 else None          # refine: {"cx":..,"cy":..,"s":..,"dc":..,"ds":..,"sstep":..}
CXS = np.arange(C0['cx'] - C0['dc'], C0['cx'] + C0['dc'] + 1e-9, STEP) if C0 else np.arange(P.shape[1] / 2 - 40, P.shape[1] / 2 + 41, STEP)
CYS = np.arange(C0['cy'] - C0['dc'], C0['cy'] + C0['dc'] + 1e-9, STEP) if C0 else np.arange(P.shape[0] / 2 - 40, P.shape[0] / 2 + 41, STEP)
SS = np.arange(C0['s'] - C0['ds'], C0['s'] + C0['ds'] + 1e-9, C0['sstep']) if C0 else np.arange(14.0, 40.01, 1.0)
alls = []
for cx in CXS:
    for cy in CYS:
        for s in SS:                  # km per pixel of NASA's panel
            rp = (2 * RC * np.tan(rk / RC / 2) if PROJ == 'stereographic' else rk) / s
            X = (cx + rp[:, None] * np.cos(ang[None, :])).astype(np.float32); Y = (cy - rp[:, None] * np.sin(ang[None, :])).astype(np.float32)
            N = hp(cv2.remap(P[..., 1], X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=float(np.nan)))
            if not np.isfinite(N).all(): continue
            for mirror in (1, -1):
                Nm = N if mirror == 1 else N[:, ::-1]
                c = np.fft.irfft(np.fft.rfft(OG, axis=1) * np.conj(np.fft.rfft(Nm, axis=1)), n=NA, axis=1).sum(0) / OG.size
                k = int(np.argmax(c)); alls.append((float(c[k]), mirror))
                if c[k] > best[0]: best = (float(c[k]), float(cx), float(cy), float(s), mirror, k * 360.0 / NA)
    print('cx %.0f done, best so far' % cx, best, flush=True)
a = np.array(alls); print('best per handedness', {m: float(a[a[:, 1] == m, 0].max()) for m in (1, -1)})
json.dump(dict(score=best[0], cx=best[1], cy=best[2], km_per_px=best[3], mirror=best[4], rot_deg=best[5], proj=PROJ), open(sys.argv[5] if len(sys.argv) > 5 else 'register_coarse.json', 'w'), indent=1)
print('BEST', best)
