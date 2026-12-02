"""Interim full-resolution maps already in hand, as tile pyramids, until the mission download arrives:
Jupiter - Cassini ISS global map of December 2000 (NASA/JPL/SSI PIA07782, 3600 px);
Mars - Viking MDIM 2.1 colour mosaic (USGS, 2.5 km, 8192 px); the Moon - LROC WAC (4096 px) as before, now tiled."""
import sys, os, cv2, numpy as np
sys.path.insert(0, '/home/claude/solar/prep')
import vt
from texlib import manifest, save_manifest, srgb2lin
P = '/home/claude/refs/planets/planets/'; VTO = '/home/claude/solar/out/data/vt/'
man = manifest()
def build(bid, layer, img, cap=None, fmt='c', quality=86, **kw):
    q, top = vt.plan(img.shape[1], cap); out = VTO + '%s_%s/' % (bid, layer)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(out + f)
    e = vt.build(vt.ArraySource(img), '%s/%s' % (bid, layer), out, q, top, nch=3, quality=quality, url_prefix='data/vt/%s_%s/' % (bid, layer), fmt=fmt)
    e['mb'] = round(vt.size_of(e, out) / 1e6, 1); e['native'] = img.shape[1]
    d = man.setdefault(str(bid), {}).setdefault(layer, {}); d['vt'] = e; d.update(kw); d.pop('levels', None)
    print(bid, layer, img.shape, 'q', q, 'top', top, e['mb'], 'MB', len(e['blocks']), 'blocks')
def mean_lin(a8): s = a8[::8, ::8].astype(np.float32); return float(srgb2lin(s).mean())
# Jupiter: Cassini Dec 2000; west longitude increases to the right (east = -1); planetocentric latitude. The Great Red
# Spot's longitude is set to today's (System III) and drifts with it.
j = cv2.imread(P + 'jupiter.jpg')[..., ::-1]
g = j[:, :, :].astype(np.float32)
build(599, 'albedo', j, quality=90, lon0=65.5, east=-1, gray=False, mean=mean_lin(j), final=True, drift=dict(jd=2461371.5, rate=-0.2923))
man['599']['credit'] = 'NASA/JPL/Space Science Institute: Cassini ISS global map of Jupiter, December 2000 (PIA07782); the Great Red Spot placed at its 2026 longitude'
# Mars: Viking MDIM 2.1 colour mosaic, 2.5 km
m = cv2.imread(P + 'mars.jpg')[..., ::-1]
build(499, 'albedo', m, quality=86, lon0=-180, east=1, gray=False, mean=mean_lin(m), final=True)
man['499']['credit'] = 'NASA/USGS Viking Orbiter MDIM 2.1 colour mosaic (2.5 km)'
# the Moon: LROC WAC Hapke-normalised albedo (4096 px) and the normal map, tiled
mo = cv2.imread('/home/claude/solar/out/data/tex/301_albedo_4096.webp', cv2.IMREAD_GRAYSCALE)
build(301, 'albedo', np.dstack([mo] * 3), quality=88, lon0=-180, east=1, gray=True)
nm = cv2.imread('/home/claude/solar/out/data/tex/301_normal_2048.webp')[..., ::-1]
build(301, 'normal', nm, fmt='d', quality=92, lon0=-180, east=1)
save_manifest(man)
