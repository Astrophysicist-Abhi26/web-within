"""Diagnostic polar views (azimuthal equidistant in planetocentric latitude, north of LAT0) of a globe PNG, its sources map
and the polar5 coverage, with latitude rings and longitude spokes. East longitude increases counterclockwise, 0 E to the right."""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
Image.MAX_IMAGE_PIXELS = None
H_ = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
glob_png, src_png, out_png = sys.argv[1], sys.argv[2], sys.argv[3]
LAT0 = float(os.environ.get('LAT0', '60')); N = int(os.environ.get('N', '800')); STRETCH = float(os.environ.get('STRETCH', '1'))
G = np.asarray(Image.open(glob_png).convert('RGB')).astype(np.float32) / 255; Hh, W = G.shape[:2]
S = np.asarray(Image.open(src_png)); A = np.load(H_ + 'polar5_A.npy', mmap_mode='r'); m = json.load(open(H_ + 'polar5_meta.json'))
u = (np.arange(N) + 0.5) / N * 2 - 1; U, V = np.meshgrid(u, -u)
r = np.hypot(U, V) * (90 - LAT0); lat = 90 - r; lon = np.degrees(np.arctan2(V, U)) % 360
ins = r <= (90 - LAT0)
y = (90 - lat) / 180 * Hh - 0.5; x = lon / 360 * W - 0.5
img = np.stack([map_coordinates(G[..., c], [y, x], order=1, mode='nearest') for c in range(3)], -1)
if STRETCH != 1:
    med = np.median(img[ins], 0); img = np.clip(med + (img - med) * STRETCH, 0, 1)
src = map_coordinates(S.astype(float), [y * S.shape[0] / Hh, x * S.shape[1] / W], order=0, mode='nearest')
la0, la1, dla = m['lats']; lo0, lo1, dlo = m['lons']
cov = map_coordinates(np.isfinite(A[..., 0]).astype(float), [(lat - la0) / dla, (lon - lo0) / dlo], order=0, mode='nearest')
img[~ins] = 0
pal = {0: (255, 0, 255), 60: (90, 90, 90), 120: (150, 150, 60), 180: (60, 140, 60), 240: (200, 120, 40), 300: (60, 60, 160)}
sm = np.zeros(src.shape + (3,), np.uint8)
for k, c in pal.items(): sm[np.abs(src - k) < 1] = c
edge = np.zeros_like(cov, bool); edge[1:-1, 1:-1] = (cov[1:-1, 1:-1] != cov[:-2, 1:-1]) | (cov[1:-1, 1:-1] != cov[1:-1, :-2])
sm[edge] = (255, 255, 255); sm[~ins] = 0
P = Image.new('RGB', (2 * N + 6, N)); P.paste(Image.fromarray((img * 255).astype(np.uint8)), (0, 0)); P.paste(Image.fromarray(sm), (N + 6, 0))
d = ImageDraw.Draw(P)
for x0 in (0, N + 6):
    for la in range(int(LAT0) + 2, 90, 2):
        rr = (90 - la) / (90 - LAT0) * N / 2; c = (x0 + N / 2, N / 2)
        d.ellipse([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], outline=(255, 0, 0) if la % 10 == 0 else (255, 255, 0) if la in (66, 72) else (90, 90, 140))
        d.text((c[0] + rr * 0.7071 + 2, c[1] + rr * 0.7071), '%d' % la, fill=(255, 255, 255))
    for lo in range(0, 360, 30):
        e = (x0 + N / 2 + np.cos(np.radians(lo)) * N / 2, N / 2 - np.sin(np.radians(lo)) * N / 2)
        d.line([(x0 + N / 2, N / 2), e], fill=(70, 70, 110)); d.text((e[0] * 0.93 + (x0 + N / 2) * 0.07, e[1] * 0.93 + N / 2 * 0.07), '%dE' % lo, fill=(255, 255, 255))
P.save(out_png); print('saved', out_png)
