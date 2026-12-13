"""Usable lit-face ring pixels of a frame from SPICE geometry alone (the extraction's mask without the image's values):
not behind or within 4 px of the planet, not in its shadow, 74,000-137,000 km, radial footprint < 500 km."""
import sys, os, glob, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar, ring_colour as rc
geom.KERNELS += sorted(k for k in os.listdir(geom.K) if k.endswith(('.bsp', '.bc')) and k not in geom.KERNELS)
out = {}
for d in sys.argv[1:]:
    for f in sorted(glob.glob(d.rstrip('/') + '/W*_CALIB.IMG')):
        try:
            img, m = geom.read_calib(f); F = polar.Frame(f, m); P = rc.ring_pixels(F)
            n = int((P['ok'] & (P['r'] > 74000) & (P['r'] < 137000) & np.isfinite(P['dr']) & (P['dr'] < 500)).sum())
            out[os.path.basename(f)] = dict(set=os.path.basename(d.rstrip('/')), filt=m['filt'][1] if m['filt'][0] == 'CL1' else m['filt'][0], mode=m['mode'], usable=n, of=int(m['nl'] * m['ns']))
        except Exception as e:
            out[os.path.basename(f)] = dict(set=os.path.basename(d.rstrip('/')), error=repr(e)[:200])
        print(os.path.basename(f), out[os.path.basename(f)], flush=True)
json.dump(out, open(os.path.expanduser('~/web_within_tmp/saturn/rings/out/geo_count_%s.json' % os.path.basename(sys.argv[1].rstrip('/'))), 'w'), indent=1)
