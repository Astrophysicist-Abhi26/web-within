"""World 8, greater Bengaluru: the street-light raster again (replaces the one blr4.py wrote), now in three channels.
R: light from every mapped road; G: light from the main roads alone (motorway, trunk, primary, secondary), so the page
can tint arterials and side streets differently; B: where every street is mapped (the south-east quarter's request
failed in kit v4), feathered over ~1.5 km so the page can cross-fade to the satellite's average glow without a seam.
Same physics as blr4.py: one lamp every ~30 m, the road's light spread as a ridge ~ a 1.1 px Gaussian at 9.1 m/px."""
import json, gzip, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
B = '/home/claude/incoming/p4/bengaluru/'; O = '/home/claude/zoom/out4/data/'
lat0, lon0 = 13.01692, 77.56716
import math
mE = 111320.0 * math.cos(math.radians(lat0)); mN = 110574.0
HALF = 14000.0; R = 3072; mpp = 2 * HALF / R
CLS = {'motorway': 1.25, 'trunk': 1.3, 'primary': 1.15, 'secondary': 1.0, 'tertiary': 0.85, 'residential': 0.55,
       'unclassified': 0.55, 'living_street': 0.45, 'service': 0.35, 'road': 0.5}
MAIN = ('motorway', 'trunk', 'primary', 'secondary')
cA = Image.new('F', (R, R), 0.0); cM = Image.new('F', (R, R), 0.0)
dA, dM = ImageDraw.Draw(cA), ImageDraw.Draw(cM)
n = 0
for f in ['roads_major.json.gz', 'roads_streets_q0.json.gz', 'roads_streets_q1.json.gz', 'roads_streets_q3.json.gz']:
    for w in json.load(gzip.open(B + f))['ways']:
        h = w['h'].replace('_link', '')
        if h not in CLS: continue
        I = CLS[h] * (0.15 if w.get('lit') == 'no' else 1.0)
        P = np.array([((p[1] - lon0) * mE, (p[0] - lat0) * mN) for p in w['g']])
        if np.all(np.abs(P) > HALF): continue
        px = [((x + HALF) / mpp, (HALF - y) / mpp) for x, y in P]
        dA.line(px, fill=I, width=1); n += 1
        if h in MAIN: dM.line(px, fill=I, width=1)
A = gaussian_filter(np.asarray(cA, np.float32), 1.1) * 2.2
Mn = np.minimum(gaussian_filter(np.asarray(cM, np.float32), 1.1) * 2.2, A)
yy, xx = np.mgrid[0:R, 0:R]; X = (xx + 0.5) * mpp - HALF; Y = HALF - (yy + 0.5) * mpp
cov = (~((X > 0) & (Y < 0)) & (np.maximum(np.abs(X), np.abs(Y)) < 12000)).astype(np.float32)
covF = gaussian_filter(cov, 600.0 / mpp)
SCALE = 3.0
enc = lambda a: (np.sqrt(np.clip(a / SCALE, 0, 1)) * 255 + 0.5).astype(np.uint8)
Image.fromarray(np.stack([enc(A), enc(Mn), (np.clip(covF, 0, 1) * 255 + 0.5).astype(np.uint8)], -1)).save(O + 'blr_light.webp', 'WEBP', quality=90, method=6)
J = json.load(open(O + 'blr.json'))
J['light']['cov'] = 'R: all roads; G: main roads; B: every street mapped (feathered)'
json.dump(J, open(O + 'blr.json', 'w'), separators=(',', ':'))
import os
print('ways', n, '; blr_light.webp', round(os.path.getsize(O + 'blr_light.webp') / 1e3), 'kB; main-road share of light', round(float(Mn.sum() / A.sum()), 3))
