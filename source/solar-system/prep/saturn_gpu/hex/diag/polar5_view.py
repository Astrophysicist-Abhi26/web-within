"""polar5 (Minnaert albedo, BL1/GRN/RED) in natural colour, polar view north of LAT0, contrast x STRETCH about the median, with the
number of triplets that see each pixel (recomputed from the frames' footprints) in a second panel."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code'))
import natcol
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
H_ = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
NAME = os.environ.get('NAME', 'polar5'); LAT0 = float(os.environ.get('LAT0', '62')); N = int(os.environ.get('N', '900')); ST = float(os.environ.get('STRETCH', '4'))
A = np.load(H_ + NAME + '_A.npy'); m = json.load(open(H_ + NAME + '_meta.json'))
la0, la1, dla = m['lats']; lo0, lo1, dlo = m['lons']
u = (np.arange(N) + 0.5) / N * 2 - 1; U, V = np.meshgrid(u, -u)
r = np.hypot(U, V) * (90 - LAT0); lat = 90 - r; lon = np.degrees(np.arctan2(V, U)) % 360; ins = r <= 90 - LAT0
rgb = natcol.to_srgb_linear(np.nan_to_num(A.astype(np.float64), nan=0), [463.0, 568.0, 647.0])
img = np.stack([map_coordinates(rgb[..., c], [(lat - la0) / dla, (lon - lo0) / dlo], order=1, mode='nearest') for c in range(3)], -1)
fin = map_coordinates(np.isfinite(A[..., 0]).astype(float), [(lat - la0) / dla, (lon - lo0) / dlo], order=0, mode='nearest') > 0.5
ok = ins & fin; med = np.median(img[ok], 0); s = np.clip((med + (img - med) * ST) / (2 * med.max()), 0, 1)
s = natcol.encode(s) if hasattr(natcol, 'encode') else s ** (1 / 2.2); s[~ok] = 0
P = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(P)
for la in range(int(LAT0) + 2, 90, 2):
    rr = (90 - la) / (90 - LAT0) * N / 2; d.ellipse([N / 2 - rr, N / 2 - rr, N / 2 + rr, N / 2 + rr], outline=(255, 0, 0) if la % 10 == 0 else (255, 255, 0) if la in (66, 72) else (60, 60, 120))
for lo in range(0, 360, 30):
    e = (N / 2 + np.cos(np.radians(lo)) * N / 2, N / 2 - np.sin(np.radians(lo)) * N / 2); d.line([(N / 2, N / 2), e], fill=(60, 60, 120)); d.text((e[0] * 0.93 + N / 2 * 0.07, e[1] * 0.93 + N / 2 * 0.07), '%dE' % lo, fill=(255, 255, 255))
P.save(sys.argv[1]); print('saved', sys.argv[1])
