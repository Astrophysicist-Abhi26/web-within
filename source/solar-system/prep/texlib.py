"""Shared helpers: write equirectangular maps as a ladder of WebP levels and record them in data/textures.json."""
import json, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
OUT = '/home/claude/solar/out/data'; TEXD = OUT + '/tex'; os.makedirs(TEXD, exist_ok=True)
MAN = '/home/claude/solar/data/textures.json'
def manifest():
    return json.load(open(MAN)) if os.path.exists(MAN) else {}
def save_manifest(m): json.dump(m, open(MAN, 'w'), indent=1)
def srgb2lin(x): x = x / 255.0; return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def add_layer(man, body, layer, img, lon0=-180, east=1, gray=False, widths=(1024, 2048, 4096, 8192), q=88, credit=None, extra=None, lossless=False):
    """img: HxWx3 (or HxW) uint8, sRGB for colour layers, linear-coded for normal/height layers"""
    im = Image.fromarray(img)
    if gray and im.mode != 'L': im = im.convert('L')
    H, W = img.shape[:2]; levels = []
    for w in widths:
        if w > W * 1.05 and levels: break
        w2 = min(w, W); h2 = w2 // 2
        r = im.resize((w2, h2), Image.LANCZOS) if (w2, h2) != (W, H) else im
        fn = 'tex/%s_%s_%d.webp' % (body, layer, w2)
        r.save(OUT + '/' + fn, 'WEBP', quality=q, method=5, lossless=lossless)
        levels.append(dict(url='data/' + fn, w=w2, kb=os.path.getsize(OUT + '/' + fn) // 1024))
        if w2 == W: break
    d = dict(lon0=lon0, east=east, gray=bool(gray), levels=levels)
    if layer == 'albedo':
        a = np.asarray(im.resize((512, 256)), dtype=np.float64)
        lin = srgb2lin(a); d['mean'] = round(float(lin.mean()), 5)
    if extra: d.update(extra)
    e = man.setdefault(str(body), {}); e[layer] = d
    if credit: e['credit'] = credit
    return d
