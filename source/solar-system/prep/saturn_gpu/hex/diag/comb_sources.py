"""The comb (about 288 E, 65 N planetocentric): the same crop from the globe (v1, current), and from each source alone in
natural colour: OPAL 2026a, OPAL 2026b (four filters, as compose_globe.py), and the Cassini cap polar5; x2 contrast"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code'))
import natcol
from astropy.io import fits
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates
Image.MAX_IMAGE_PIXELS = None
O = os.path.expanduser('~/web_within_tmp/saturn/opal/'); H = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
LO0, LO1, LA0, LA1 = [float(v) for v in os.environ.get('WIN', '268,308,60,70').split(',')]; NX, NY = 1000, 500
lon = np.linspace(LO0, LO1, NX); latc = np.linspace(LA1, LA0, NY); LA, LO = np.meshgrid(latc, lon, indexing='ij')
BA2 = (54364.0 / 60268.0) ** 2; latg = np.degrees(np.arctan(np.tan(np.radians(LA)) / BA2))
tiles = []
for name in ['v1_saturn_globe_15872.png', 'saturn_globe_15872.png', 'saturn_globe_pub_15872.png']:
    G = np.asarray(Image.open(H + name).convert('RGB')).astype(np.float32) / 255; h, w = G.shape[:2]
    t = np.stack([map_coordinates(G[..., c], [(90 - LA) / 180 * h - 0.5, LO / 360 * w - 0.5], order=1) for c in range(3)], -1)
    tiles.append((name, t))
SC = {'f395n': 0.00225, 'f502n': 0.00278, 'f631n': 0.00378, 'f763m': 0.00414}
scale = json.load(open(H + 'saturn_globe_15872.json'))['scale']
for ep in ['2026a', '2026b']:
    A = np.stack([fits.getdata(O + 'hlsp_opal_hst_wfc3-uvis_saturn-%s_%s_v1_globalmap.fits' % (ep, f)).astype(np.float64) * SC[f] for f in SC], -1)
    rgb = natcol.to_srgb_linear(np.nan_to_num(A, nan=0), [395.0, 502.0, 631.0, 763.0])
    t = np.stack([map_coordinates(rgb[..., c], [(90 - latg) / 0.2 - 0.5, LO / 0.2 - 0.5], order=1) for c in range(3)], -1)
    tiles.append(('OPAL ' + ep, np.clip(natcol.encode(np.clip(t * scale, 0, 1)), 0, 1)))
Ap = np.load(H + 'polar5_A.npy', mmap_mode='r'); m = json.load(open(H + 'polar5_meta.json')); la0, la1, dla = m['lats']; lo0, lo1, dlo = m['lons']
rgbp = natcol.to_srgb_linear(np.nan_to_num(np.array(Ap[int((LA0 - 1 - la0) / dla):int((LA1 + 1 - la0) / dla)], np.float64), nan=0), [463.0, 568.0, 647.0])
t = np.stack([map_coordinates(rgbp[..., c], [(LA - (la0 + dla * int((LA0 - 1 - la0) / dla))) / dla, (LO - lo0) / dlo], order=1) for c in range(3)], -1)
tiles.append(('Cassini polar5', np.clip(natcol.encode(np.clip(t * scale, 0, 1)), 0, 1)))
rows = []
for name, t in tiles:
    med = np.median(t.reshape(-1, 3), 0); s = np.clip(med + (t - med) * 2, 0, 1)
    im = Image.fromarray((s * 255).astype(np.uint8)); ImageDraw.Draw(im).text((6, 4), name, fill=(255, 0, 0)); rows.append(np.asarray(im))
out = np.concatenate([np.pad(r, ((0, 4), (0, 0), (0, 0)), constant_values=255) for r in rows], 0)
Image.fromarray(out).save(os.environ.get('OUTP', 'diag/comb_sources.png')); print(out.shape)
