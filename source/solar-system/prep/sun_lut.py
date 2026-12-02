"""SDO's colour tables for the AIA channels, read back from today's images: the mean colour (linear RGB per unit
luminance) at each brightness, 32 steps in log2(luminance) from 2^-14 to 2^1. The page colours the modelled coronal
loops with them, so a loop looks as SDO would show it at that brightness."""
import sys, glob, json, numpy as np, cv2
sys.path.insert(0, '/home/claude/solar/prep')
from texlib import manifest, save_manifest
man = manifest(); S = man['10']; L = {}
for key, code in [('a171', '0171'), ('a193', '0193'), ('a211', '0211'), ('a304', '0304')]:
    f = sorted(glob.glob('/home/claude/solar/data/raw/sun_live/*_%s.webp' % code))[-1]
    im = cv2.imread(f)[..., ::-1].astype(np.float32) / 255; lin = im ** 2.2
    lum = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    t = np.clip((np.log2(np.maximum(lum, 1e-6)) + 14) / 15, 0, 1) * 31
    lut = np.zeros((32, 3)); have = np.zeros(32, bool)
    for i in range(32):
        sel = np.abs(t - i) < 0.5
        if sel.sum() > 30: lut[i] = (lin[sel] / np.maximum(lum[sel], 1e-6)[:, None]).mean(0); have[i] = True
    for c in range(3): lut[:, c] = np.interp(np.arange(32), np.where(have)[0], lut[have, c])
    L[key] = [[round(float(v), 4) for v in row] for row in lut]
    print(key, 'bins with data', int(have.sum()), 'dim', np.round(lut[4], 2), 'bright', np.round(lut[28], 2))
S.setdefault('field', {})['lut'] = L; save_manifest(man); print('ok')
