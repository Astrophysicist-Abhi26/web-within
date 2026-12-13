import sys, os, json, numpy as np
sys.path.insert(0, '.')
import natcol
from scipy.ndimage import map_coordinates
from PIL import Image
H = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
PP = sys.argv[2] if len(sys.argv) > 2 else 'polar2'; A = np.load(H + PP + '_A.npy'); meta = json.load(open(H + PP + '_meta.json'))
la0, la1, dla = meta['lats']; lo0, lo1, dlo = meta['lons']
rgb = natcol.to_srgb_linear(A.astype(np.float64), [463.0, 568.0, 647.0])
N = 1600; lim = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
# polar stereographic, north pole at the centre, 0 deg E longitude pointing down, east counter-clockwise (as seen from above)
x = (np.arange(N) + 0.5) / N * 2 - 1; X, Y = np.meshgrid(x, -x)
rmax = np.tan(np.radians(90 - lim) / 2)
rho = np.hypot(X, Y) * rmax
lat = 90 - 2 * np.degrees(np.arctan(rho)); lon = (np.degrees(np.arctan2(X, -Y))) % 360
yy = (lat - la0) / dla; xx = (lon - lo0) / dlo
out = np.stack([map_coordinates(np.nan_to_num(rgb[..., c], nan=0), [yy, xx], order=1, mode='nearest') for c in range(3)], -1)
ok = map_coordinates(np.isfinite(rgb[..., 0]).astype(float), [yy, xx], order=1) > 0.99
v = out[ok]; sc = 0.95 / np.percentile(v.max(-1), 99.5)
img = np.clip(natcol.encode(out * sc) * 255, 0, 255).astype(np.uint8); img[~ok] = 0; img[lat < lim] = 0
Image.fromarray(img).save('/tmp/polar_preview_%d.png' % int(lim))
print('scale', sc, 'valid', ok.mean())
