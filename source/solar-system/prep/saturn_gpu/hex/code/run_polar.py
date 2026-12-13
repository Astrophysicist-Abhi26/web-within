import sys, os, json, time, numpy as np, spiceypy as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar, natcol
OUT = os.path.expanduser('~/web_within_tmp/saturn/hex/out/'); os.makedirs(OUT, exist_ok=True)
t0 = time.time()
fr = polar.frames(); groups = polar.triplets(fr)
print('frames', len(fr), 'RGB triplets', len(groups), flush=True)
# Minnaert k per filter: frames of the last three hours, overlapping places 60-89 N
geom.load_kernels(); t_ref = sp.str2et('2017-04-26T05:00:00')
late = [(et, g) for et, g in groups if et > t_ref - 3.5 * 3600]
la, lo = np.meshgrid(np.arange(60, 89, 0.1), np.arange(0, 360, 0.2), indexing='ij')
KK = {}
for f in ('RED', 'GRN', 'BL1'):
    KK[f] = polar.fit_minnaert(late, f, la, lo); print(f, KK[f], flush=True)
kk = {f: KK[f]['k'] for f in KK}
FR = polar.build_frames(groups)
lats = np.arange(55 + 0.0125, 90, 0.025); lons = np.arange(0.025, 360, 0.05)
A, best, used = polar.mosaic(FR, kk, lats, lons, t_ref)
np.save(OUT + 'polar_A.npy', A.astype(np.float32)); np.save(OUT + 'polar_cost.npy', best.astype(np.float32))
json.dump(dict(k=KK, lats=[float(lats[0]), float(lats[-1]), 0.025], lons=[float(lons[0]), float(lons[-1]), 0.05], used=used,
               t_ref='2017-04-26T05:00:00', minutes=(time.time() - t0) / 60), open(OUT + 'polar_meta.json', 'w'), indent=1)
print('done in %.1f min; valid fraction %.3f' % ((time.time() - t0) / 60, np.isfinite(A[..., 0]).mean()))
