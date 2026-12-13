"""S1 (W6-SAT pre-registration): limb-fit offsets of the 2017 polar frames with >= 200 predicted lit-limb pixels"""
import sys, os, glob, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
def one(f):
    import geom
    img, m = geom.read_calib(f)
    r = geom.limb_fit(img, m)
    if r is None: return dict(file=os.path.basename(f), n=0)
    return dict(file=os.path.basename(f), filt=m['filt'][1], dl=float(r['dl']), ds=float(r['ds']), n=int(r['n']), score=float(r['score']), zero=float(r['zero']))
if __name__ == '__main__':
    files = sorted(glob.glob(os.path.expanduser('~/web_within_tmp/saturn/hex/raw/W*_CALIB.IMG')))
    with Pool(3) as p: res = p.map(one, files)
    use = [r for r in res if r['n'] >= 200]
    mag = np.array([np.hypot(r['dl'], r['ds']) for r in use])
    out = dict(frames=len(files), used=len(use), median=float(np.median(mag)) if len(use) else None, p95=float(np.percentile(mag, 95)) if len(use) else None,
               max=float(mag.max()) if len(use) else None, at_search_edge=int((mag >= 11.9).sum()), rows=res)
    json.dump(out, open(os.path.expanduser('~/web_within_tmp/saturn/hex/out/check_s1.json'), 'w'), indent=1)
    print({k: v for k, v in out.items() if k != 'rows'})
