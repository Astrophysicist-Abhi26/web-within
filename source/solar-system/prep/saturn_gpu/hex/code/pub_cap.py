"""The polar cap of the page's 'As NASA published' globe (used by compose_globe.py with PUB=...; it replaces
../../../saturn_pia/make_pub_cap.py, which mapped the finished globe and so also stretched Hubble's map in the hand-over).

  - within 15,500 km of the pole (~77 N planetographic): NASA's own natural-colour polar map PIA21611, 25 Apr 2017 (Cassini
    ISS WAC red/green/blue; NASA/JPL-Caltech/Space Science Institute/Hampton University), placed with the registration found
    against our mosaic (register_equi.json: centre, km per pixel, rotation, mirror), feathered out over 14,500-15,500 km;
  - outside it: our Cassini cap's colours mapped onto NASA's by a per-channel straight line in display-linear light, fitted
    to the two maps' radial profiles (medians in 250-km rings) 3,000-15,500 km from the pole, fading back to our measured
    cap over 16,000-21,000 km (~76-72 N planetographic).
Only the Cassini cap is changed; compose_globe.py hands it over to Hubble's map exactly as in the measured globe."""
import json, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
A, B = 60268.0, 54364.0; RC = A * A / B             # km; polar radius of curvature a^2/b
dec = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)

def pub_cap(capd, capok, latc_rows, W, pia_png, reg_json, r_nasa=15500.0, feather=1000.0, fade=(16000.0, 21000.0),
            fit_km=(3000.0, 15500.0)):
    """capd: (rows, W, 3) display-linear Cassini cap on planetocentric rows latc_rows, east longitude 0 E at the left edge.
    Returns the replacement cap (same shape) and a report."""
    PIA = np.asarray(Image.open(pia_png).convert('RGB'))
    P = dec(PIA[:, 1026:2048].astype(np.float32) / 255).astype(np.float32)                 # the 2017 panel
    R = json.load(open(reg_json))
    latg = np.degrees(np.arctan(np.tan(np.radians(latc_rows)) / (B / A) ** 2)); rkm = np.radians(90 - latg) * RC
    lonE = (np.arange(W) + 0.5) * 360 / W
    ang = np.radians((lonE[None, :] - R['rot_deg']) * R['mirror'])                         # panel angle = east longitude - rotation
    rp = rkm[:, None] / R['km_per_px']
    X = (R['cx'] + rp * np.cos(ang)).astype(np.float32); Y = (R['cy'] - rp * np.sin(ang)).astype(np.float32)
    inside = (X >= 1) & (X <= P.shape[1] - 2) & (Y >= 1) & (Y <= P.shape[0] - 2)
    NP = np.stack([map_coordinates(P[..., k], [Y, X], order=3, mode='reflect') for k in range(3)], -1).astype(np.float32)
    del X, Y                                         # (cubic spline; the first version used OpenCV's bicubic, not on the GPU)
    edges = np.arange(fit_km[0], fit_km[1] + 1, 250.0); po, pn = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (rkm >= a) & (rkm < b)
        if not m.any(): continue
        s = inside[m] & capok[m]
        if s.sum() < 100: continue
        po.append(np.median(capd[m][s], 0)); pn.append(np.median(NP[m][s], 0))
    po, pn = np.array(po), np.array(pn)
    fit = [np.polyfit(po[:, k], pn[:, k], 1) for k in range(3)]
    res = [float(np.sqrt(np.mean((np.polyval(fit[k], po[:, k]) - pn[:, k]) ** 2))) for k in range(3)]
    T = np.stack([np.clip(np.polyval(fit[k], capd[..., k]), 0, 1) for k in range(3)], -1).astype(np.float32)
    wn = (np.clip((r_nasa - rkm) / feather, 0, 1)[:, None] * inside).astype(np.float32)
    pub = T * (1 - wn[..., None]) + NP * wn[..., None]
    wt = np.clip((fade[1] - rkm) / (fade[1] - fade[0]), 0, 1).astype(np.float32)[:, None, None]
    out = capd * (1 - wt) + pub * wt
    rep = dict(nasa_radius_km=r_nasa, feather_km=feather, fade_km=list(fade), fit_km=list(fit_km), rings=len(po),
               colour_fit_linear=[[float(c) for c in f] for f in fit], colour_fit_rms=res, registration=R,
               note='NASA panel = PIA21611 right half (columns 1026-2047 of the 2048 x 1024 TIFF); only the Cassini cap is mapped')
    return out.astype(np.float32), rep
