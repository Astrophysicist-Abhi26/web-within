"""Saturn's map in the look of NASA's published photographs (the page's 'As NASA published' view): the measured globe
(compose_globe.py) with its Cassini polar cap replaced as follows.

  - within 15,500 km of the pole (~77 N): NASA's own natural-colour polar map PIA21611, 25 Apr 2017 (Cassini ISS WAC
    red/green/blue; NASA/JPL-Caltech/Space Science Institute/Hampton University), placed with the registration found
    against our mosaic (register_equi.json: centre, km per pixel, rotation), feathered out over 14,500-15,500 km;
  - 15,500-21,000 km (~77-72 N): our mosaic's colours mapped onto NASA's by a per-channel straight line in linear light,
    fitted to the two maps' radial profiles 3,000-15,500 km from the pole, fading back to the measured map from 16,000 km;
  - everything else: the measured globe, unchanged (Hubble OPAL, and the Cassini cap's hand-over to it at 66-72 N).


usage: python3 make_pub_cap.py GLOBE.png - PIA21611_full.png register_equi.json OUT.png"""
import sys, json, numpy as np, cv2
A, B = 60268.0, 54364.0; RC = A * A / B
dec = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
enc = lambda v: np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.clip(v, 0, None) ** (1 / 2.4) - 0.055)
G8 = cv2.imread(sys.argv[1], cv2.IMREAD_COLOR)[..., ::-1]; H, W = G8.shape[:2]
PIA = cv2.imread(sys.argv[3], cv2.IMREAD_COLOR)[..., ::-1]; P = dec(PIA[:, 1026:2048].astype(np.float32) / 255)   # the 2017 panel
R = json.load(open(sys.argv[4]))
rows = int(np.ceil((90 - 60) / 180 * H))                      # work north of 60 N (planetocentric rows)
latc = 90 - (np.arange(rows) + 0.5) * 180 / H
latg = np.degrees(np.arctan(np.tan(np.radians(latc)) / (B / A) ** 2)); rkm = np.radians(90 - latg) * RC
lonE = (np.arange(W) + 0.5) * 360 / W
G = dec(G8[:rows].astype(np.float32) / 255)
# where is NASA's panel? angle in the panel = east longitude - rotation (registration: lambda = angle + rot)
ang = np.radians((lonE[None, :] - R['rot_deg']) * R['mirror'])
rp = rkm[:, None] / R['km_per_px']
X = (R['cx'] + rp * np.cos(ang)).astype(np.float32); Y = (R['cy'] - rp * np.sin(ang)).astype(np.float32)
inside = (X >= 1) & (X <= P.shape[1] - 2) & (Y >= 1) & (Y <= P.shape[0] - 2)
NP = np.stack([cv2.remap(P[..., k], X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) for k in range(3)], -1)
# the colour mapping for the rest of the cap: radial profiles (medians in 250-km rings) of both maps, 3,000-15,500 km
edges = np.arange(3000, 15501, 250.0); po, pn = [], []
for a, b in zip(edges[:-1], edges[1:]):
    m = (rkm >= a) & (rkm < b)
    if not m.any(): continue
    sel = inside[m]
    po.append(np.median(G[m][sel], 0)); pn.append(np.median(NP[m][sel], 0))
po, pn = np.array(po), np.array(pn)
fit = [np.polyfit(po[:, k], pn[:, k], 1) for k in range(3)]
res = [float(np.sqrt(np.mean((np.polyval(fit[k], po[:, k]) - pn[:, k]) ** 2))) for k in range(3)]
T = np.stack([np.clip(np.polyval(fit[k], G[..., k]), 0, 1) for k in range(3)], -1)
# NASA's panel inside 15,500 km, feathered from 14,500
wn = np.clip((15500 - rkm) / 1000, 0, 1)[:, None] * inside
pub = T * (1 - wn[..., None]) + NP * wn[..., None]
# only around the hexagon, where NASA's map exists: the matched colours fade back into the measured map between 16,000 and
# 21,000 km from the pole (~76-72 N), so the rest of the planet, and its hand-over to Hubble, is the measured globe
wt = np.repeat(np.clip((21000 - rkm) / 5000, 0, 1)[:, None], W, 1)
out = G * (1 - wt[..., None]) + pub * wt[..., None]
O8 = G8.copy(); O8[:rows] = np.clip(np.round(enc(out) * 255), 0, 255).astype(np.uint8)
cv2.imwrite(sys.argv[5], O8[..., ::-1])
rep = dict(fade_km=[16000, 21000], colour_fit_linear=[[float(c) for c in f] for f in fit], colour_fit_rms=res, rings=len(po), nasa_radius_km=15500, feather_km=1000,
           registration=R, note='NASA panel = PIA21611 right half (columns 1026-2047 of the 2048 x 1024 TIFF)')
json.dump(rep, open(sys.argv[5].replace('.png', '.json'), 'w'), indent=1); print(json.dumps(rep, indent=1)[:900])
