"""Colour fringes in a globe PNG (14 Dec 2026, after Abhishek's review; an INFO measurement, no tolerance declared):
small-scale structure in colour alone, in the band LAT0-LAT1 N planetocentric where Hubble's map ends and the Cassini cap
takes over. For each pixel: the high-pass of R, G and B (the image minus a Gaussian blur of sigma SIG degrees on the
sphere, in display sRGB 0-1), less its mean over the three channels (brightness texture, which real clouds have, cancels);
|c| is the length of what is left. Reported: its 99th and 99.9th percentiles, and the fraction of pixels above 0.02 and
0.04, over the band and in 30-degree longitude sectors.

usage: python3 fringe_metric.py OUT.json GLOBE.png [GLOBE2.png ...]"""
import sys, os, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
Image.MAX_IMAGE_PIXELS = None
LAT0, LAT1, SIG = float(os.environ.get('LAT0', '60')), float(os.environ.get('LAT1', '78')), float(os.environ.get('SIG', '0.5'))
res = {}
for p in sys.argv[2:]:
    im = Image.open(p).convert('RGB'); W, H = im.size
    y0, y1 = int((90 - LAT1) / 180 * H), int(np.ceil((90 - LAT0) / 180 * H))
    pad = int(3 * SIG / (180.0 / H)) + 2; ya, yb = max(0, y0 - pad), min(H, y1 + pad)
    a = np.asarray(im.crop((0, ya, W, yb))).astype(np.float32) / 255
    lat = 90 - (np.arange(ya, yb) + 0.5) * 180 / H
    s_lat = SIG / (180.0 / H)
    b = gaussian_filter1d(a, s_lat, axis=0, mode='nearest')
    for i, la in enumerate(lat):
        b[i] = gaussian_filter1d(b[i], min(SIG / (360.0 / W) / max(np.cos(np.radians(la)), 1e-3), W / 6.0), axis=0, mode='wrap')
    hp = (a - b)[y0 - ya:y1 - ya]
    c = np.linalg.norm(hp - hp.mean(-1, keepdims=True), axis=-1)
    lon = (np.arange(W) + 0.5) * 360 / W
    sect = {}
    for s in range(0, 360, 30):
        m = (lon >= s) & (lon < s + 30); cs = c[:, m]
        sect['%d-%d E' % (s, s + 30)] = dict(p999=float(np.percentile(cs, 99.9)), f_gt_002=float((cs > 0.02).mean()), f_gt_004=float((cs > 0.04).mean()))
    res[os.path.basename(p)] = dict(size=[W, H], band_N=[LAT0, LAT1], sigma_deg=SIG, p99=float(np.percentile(c, 99)), p999=float(np.percentile(c, 99.9)),
                                    f_gt_002=float((c > 0.02).mean()), f_gt_004=float((c > 0.04).mean()), sectors=sect)
    print(os.path.basename(p), json.dumps({k: v for k, v in res[os.path.basename(p)].items() if k != 'sectors'}), flush=True)
json.dump(res, open(sys.argv[1], 'w'), indent=1)
