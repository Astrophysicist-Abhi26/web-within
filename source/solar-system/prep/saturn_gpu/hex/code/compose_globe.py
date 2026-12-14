"""Saturn's globe in natural colour from data (decision D18):
  - Hubble OPAL, 14 Sep 2026, rotation 1 (2026a): F395N, F502N, F631N, F763M Minnaert-normalised maps x the I/F scale
    factors of the OPAL README (F467M left out: its normalised values rise above F502N's toward the limb, k 0.86 against
    0.65, so the spectrum is not monotonic in the blue and high latitudes turn lavender; without it the hue at 62-72 N matches
    Cassini's 2017 images); pixels where a moon or its shadow crossed (2026a differs from 2026b by > 6 sigma in a compact
    spot) taken from rotation 2 (2026b, same filters)
  - 0-16 N planetographic where 2026 has nothing (behind the rings as seen from Earth): OPAL 29 Aug 2025 rotation 1, then
    OPAL 22 Aug 2024 rotation 1 (Earth north of the ring plane, so the band just north of the equator was in view)
  - north of 70 N planetocentric (OPAL.s view ends near there), blended over 66-72 N: the Cassini ISS mosaic of 25-26 Apr 2017 (polar2.py)
Natural colour: natcol.py (piecewise-linear reflectance through the filters, CIE 1931 2-deg x D65 -> linear sRGB).
Output: equirectangular, planetocentric latitude, east longitude with 0 E at the left edge, W x W/2, 8-bit sRGB PNG, plus
a mask PNG of the sources (1 OPAL 2026a, 2 OPAL 2026b, 3 OPAL 2025a, 4 Cassini 2017).

OPAL's northern edge (14 Dec 2026, after Abhishek's review; LIMB=teeth, the default; LIMB=none gives the earlier globe):
each OPAL map ends in the north in saw-teeth, one tooth per Hubble frame (each frame's limb lands at its own longitude).
Inside the teeth the values fall steeply toward the tips (to ~25-36% of the value 3 deg further south, 2 deg north of the
teeth's bases), and differently in each filter, whose teeth also sit at slightly different longitudes: in natural colour
this drew a comb of blue and orange teeth (64-66 N planetocentric, 270-300 E, where 2026a's edge dips to 69 N
planetographic) and hairy streaks where the Cassini cap takes over (~70-72 N). Measured in diag/opal_edge.py: the edge
per longitude column (median 74.7 N planetographic, 69 N at the dip) and its lower envelope, the teeth's bases (minimum over
+-TEETH_W deg of longitude; median 74 N). At 2026a's dip its teeth also trail streaks of colour 3-4 deg further south
(diag/comb_sources.py), where 2026b is clean. So, north of 40 N only (elsewhere unchanged): 2026a is used, except within
TEETH_PREF_FROM + TEETH_PREF (2 + 4) deg of its teeth at longitudes where 2026b's view reaches clearly further north (its
teeth's bases 0.5-1.5 deg or more beyond 2026a's), where 2026b takes over in proportion (2026b is not mixed in elsewhere: it carries a moon's
colour-split streak at 85-95 E); and the Cassini cap takes over where the OPAL value used comes from within TEETH_RAMP (3) deg
of its teeth. No pixel value is changed, only which source is used.

PUB=PIA21611_full.png:register_equi.json also writes saturn_globe_pub_W.png, the page's 'As NASA published' globe:
pub_cap.py's polar cap (NASA's map within 15,500 km of the pole, our Cassini cap in NASA's colours outside it, fading
back) in place of the Cassini cap, with the same hand-over to Hubble's map as the measured globe."""
import sys, os, json, numpy as np
from astropy.io import fits
from scipy.ndimage import map_coordinates, binary_dilation, label, gaussian_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import natcol
from PIL import Image
O = os.path.expanduser('~/web_within_tmp/saturn/opal/'); H = os.path.expanduser('~/web_within_tmp/saturn/hex/out/')
W = int(sys.argv[1]) if len(sys.argv) > 1 else 7936
BA2 = (54364.0 / 60268.0) ** 2
SC = {'f395n': 0.00225, 'f467m': 0.00496, 'f502n': 0.00278, 'f631n': 0.00378, 'f763m': 0.00414}       # 2026 README
SC25 = {'f395n': 0.00231, 'f467m': 0.00507, 'f502n': 0.00285, 'f631n': 0.00362, 'f763m': 0.00376}     # 2025 README
LAM = {'f395n': 395.0, 'f467m': 467.0, 'f502n': 502.0, 'f631n': 631.0, 'f763m': 763.0}
def load(epoch, filters, sc):
    a = np.stack([fits.getdata(O + 'hlsp_opal_hst_wfc3-uvis_saturn-%s_%s_v1_globalmap.fits' % (epoch, f)).astype(np.float64) * sc[f] for f in filters], -1)
    a = a[::-1] if False else a
    ok = np.all(np.isfinite(a) & (a > 0), -1)
    ok = ~binary_dilation(~ok, iterations=6)          # OPAL's map edges carry colour fringes: 6 px (1.2 deg) trimmed
    return a, ok
F5 = ['f395n', 'f467m', 'f502n', 'f631n', 'f763m']; F4 = ['f395n', 'f502n', 'f631n', 'f763m']
SC24 = {'f395n': 0.00236, 'f467m': 0.00518, 'f502n': 0.00291, 'f631n': 0.00371, 'f763m': 0.00385}     # 2024 README
A26, ok26 = load('2026a', F4, SC); B26, okb = load('2026b', F4, SC); A25, ok25 = load('2025a', F4, SC25); A24, ok24 = load('2024a', F4, SC24)
L4 = [LAM[f] for f in F4]
rgb26 = natcol.to_srgb_linear(A26, L4); rgb26b = natcol.to_srgb_linear(B26, L4); rgb25 = natcol.to_srgb_linear(A25, L4); rgb24 = natcol.to_srgb_linear(A24, L4)
Hm, Wm = ok26.shape
# moons and shadows in 2026a: compact spots where the F631N map differs from 2026b's by > 6 robust sigma
d = np.where(ok26 & okb, A26[..., 2] - B26[..., 2], 0.0)
s = 1.4826 * np.median(np.abs(d[ok26 & okb])); spot = np.abs(d) > 6 * s
lab, n = label(binary_dilation(spot, iterations=2)); sizes = np.bincount(lab.ravel()); small = (sizes < 400); small[0] = False
moon = small[lab] & okb
latg = 90 - (np.arange(Hm) + 0.5) * 180 / Hm
LIMB = os.environ.get('LIMB', 'teeth'); TW = float(os.environ.get('TEETH_W', '2.0'))
TR = float(os.environ.get('TEETH_RAMP', '3.0')); TP = float(os.environ.get('TEETH_PREF', '4.0')); TO = float(os.environ.get('TEETH_PREF_FROM', '2.0'))
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
def teeth_base(ok):
    """the latitude (planetographic) of the bases of the map's northern saw-teeth, per map column, and the edge itself"""
    dl = 180.0 / Hm; i40 = int(round((90 - 40) / dl)); edge = np.empty(Wm)
    for x in range(Wm):
        col = ok[:i40, x][::-1]                      # from 40 N going north
        bad = np.nonzero(~col)[0]; n = bad[0] if len(bad) else i40
        edge[x] = latg[i40 - n] if n > 0 else 40.0    # the northernmost valid row of the unbroken run from 40 N
    base = minimum_filter1d(edge, 2 * int(round(TW / (360.0 / Wm))) + 1, mode='wrap')
    return np.minimum(base, gaussian_filter1d(base, 1.0 / (360.0 / Wm), mode='wrap')), edge
def trust(ok, base, ramp, start=0.0):
    """0 north of 'start' deg south of the teeth's bases, rising to 1 'ramp' deg further south; 1 (where valid) south of 40 N"""
    w = np.clip((base[None, :] - latg[:, None] - start) / ramp, 0, 1)
    return np.where((latg > 40)[:, None], w, 1.0) * ok
src = np.zeros((Hm, Wm), np.uint8)
if LIMB == 'teeth':
    base_a, edge_a = teeth_base(ok26); base_b, edge_b = teeth_base(okb)
    wa, wb = trust(ok26, base_a, TR), trust(okb, base_b, TR)          # for the hand-over to the Cassini cap
    # 2026a or 2026b: near 2026a's teeth (within TEETH_PREF deg) 2026b is used only where its own view reaches clearly further
    # north (its teeth's bases 1-2 deg or more beyond 2026a's: 2026a's dip at 270-300 E, whose teeth trail streaks of colour
    # 3-4 deg south; diag/comb_sources.py). Elsewhere 2026b is not mixed in: it has a moon's colour-split streak at
    # 85-95 E, 64-73 N planetocentric (diag/streak95.png) that a wider mixing put into the globe.
    pa = trust(ok26, base_a, TP, TO); g = np.clip((base_b - base_a - 0.5) / 1.0, 0, 1)[None, :]
    both = ok26 & okb
    sa = np.where(both, 1 - g * (1 - pa), ok26.astype(float))       # 2026a's share
    sa[moon] = 0.0
    ra, rb = np.where(ok26[..., None], rgb26, 0.0), np.where(okb[..., None], rgb26b, 0.0)    # (no NaN from outside a map)
    rgb = np.where((ok26 | okb)[..., None], sa[..., None] * ra + (1 - sa[..., None]) * rb, 0.0)
    src[ok26 & (sa >= 0.5)] = 1; src[okb & (sa < 0.5)] = 2
    wO = sa * wa + (1 - sa) * wb                       # how far inside Hubble's view the OPAL value used comes from
else:                                                # the earlier globe (13-14 Dec): hard switches
    src[ok26] = 1
    rgb = np.where(ok26[..., None], rgb26, 0.0)
    rgb[moon] = rgb26b[moon]; src[moon] = 2
    rot2 = ~ok26 & okb                               # where rotation 1 saw nothing (its edges) but rotation 2 did: the same day
    rgb[rot2] = rgb26b[rot2]; src[rot2] = 2
    wO = None
band = (latg > -1) & (latg < 16)
fill = (~ok26 & ~okb & ok25) & band[:, None]
rgb[fill] = rgb25[fill]; src[fill] = 3
fill24 = (~ok26 & ~okb & ~ok25 & ok24) & band[:, None]
rgb[fill24] = rgb24[fill24]; src[fill24] = 5
# to planetocentric rows on the output grid
Ho = W // 2
latc_o = 90 - (np.arange(Ho) + 0.5) * 180 / Ho
latg_o = np.degrees(np.arctan(np.tan(np.radians(latc_o)) / BA2))
yy = (90 - latg_o) / 180 * Hm - 0.5
xx = (np.arange(W) + 0.5) * Wm / W - 0.5          # OPAL left edge = 360 W = 0 E, east increasing to the right
Y, X = np.meshgrid(yy, xx, indexing='ij')
out = np.zeros((Ho, W, 3), np.float32)
for c in range(3): out[..., c] = map_coordinates(rgb[..., c], [Y, X], order=3, mode='wrap')
srco = map_coordinates(src.astype(float), [Y, X], order=0, mode='wrap').astype(np.uint8)
valid = map_coordinates((src > 0).astype(float), [Y, X], order=1, mode='wrap') > 0.999
# the Cassini 2017 polar cap (planetocentric, east longitude), north of 69 N, feathered over 68-70 N
PP = os.environ.get('POLAR', 'polar2'); meta = json.load(open(H + PP + '_meta.json')); Ap = np.load(H + PP + '_A.npy')            # (lat, lon, [BL1, GRN, RED] Minnaert albedo)
la0, la1, dla = meta['lats']; lo0, lo1, dlo = meta['lons']
rgbp = natcol.to_srgb_linear(Ap.astype(np.float64), [463.0, 568.0, 647.0])
sel = latc_o >= 64
ly = (latc_o[sel] - la0) / dla; lx = ((np.arange(W) + 0.5) * 360.0 / W - lo0) / dlo
YY, XX = np.meshgrid(ly, lx, indexing='ij')
cap = np.stack([map_coordinates(np.nan_to_num(rgbp[..., c], nan=-1), [YY, XX], order=1, mode='nearest') for c in range(3)], -1)
capok = map_coordinates(np.isfinite(rgbp[..., 0]).astype(float), [YY, XX], order=1, mode='nearest') > 0.999
# the cap's own coverage edge (the outline of the frames' footprints) is feathered as well, or it shows as a saw-tooth where
# it falls inside the hand-over: a weight from 0 at the edge to 1 about 1 deg inside, from the coverage mask blurred by
# sigma 0.5 deg on the sphere (along longitude the same distance: sigma / cos(latitude) in map pixels)
from scipy.ndimage import gaussian_filter1d
sig = 0.5 / (180.0 / Ho); cvb = gaussian_filter1d(capok.astype(float), sig, axis=0, mode='nearest')
for i, la in enumerate(latc_o[sel]): cvb[i] = gaussian_filter1d(cvb[i], min(sig / max(np.cos(np.radians(la)), 1e-3), W / 6.0), mode='wrap')
wedge = np.clip(2.0 * cvb - 1.0, 0, 1) * capok
wcap = np.clip((latc_o[sel] - 66.0) / 6.0, 0, 1)[:, None] * wedge      # a hand-over over 66-72 N: the two epochs differ (S5)
sub = out[sel]; vs = valid[sel]
# where OPAL has nothing, the cap alone - but OPAL's limb is ragged pixel by pixel (its map ends where Hubble's view grazed
# the planet), and switching on that ragged edge drew saw-teeth: the switch uses OPAL's validity smoothed over ~1 deg
if wO is None:
    vsm = gaussian_filter1d(vs.astype(float), sig, axis=0, mode='nearest')
    for i, la in enumerate(latc_o[sel]): vsm[i] = gaussian_filter1d(vsm[i], min(sig / max(np.cos(np.radians(la)), 1e-3), W / 6.0), mode='wrap')
    vsm = np.clip(2.0 * vsm - 1.0, 0, 1) * vs
else:                                                # LIMB=teeth: OPAL's weight (see the top), on the output grid
    vsm = np.clip(map_coordinates(wO, [Y[sel], X[sel]], order=1, mode='wrap'), 0, 1) * vs
wcap = np.where(capok, 1.0 - (1.0 - wcap) * vsm, 0.0)
sub = sub * (1 - wcap[..., None]) + cap * wcap[..., None]
out[sel] = sub; s2 = srco[sel]; s2[wcap > 0.5] = 4; srco[sel] = s2
valid[sel] = vs | capok
miss = ~valid
# gaps narrower than the coarser data's resolution (OPAL's ~0.2 deg pixels; the point-spread is larger) are closed along
# latitude: runs of missing rows up to 0.5 deg tall, between valid pixels of the same column; at a pole, the nearest valid
# row's mean (the pole is a point). Larger gaps stay empty (none expected; reported)
dl = 180.0 / Ho; maxrun = int(0.5 / dl); filled = 0; big = []
for x in range(W):
    col = miss[:, x]
    if not col.any(): continue
    idx = np.nonzero(col)[0]; runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
    for r_ in runs:
        a, b = r_[0], r_[-1]
        if len(r_) > maxrun: big.append((x, float(latc_o[a]), float(latc_o[b]))); continue
        if a == 0 or b == Ho - 1:
            ref = b + 1 if a == 0 else a - 1
            out[r_, x] = np.nanmean(np.where(valid[ref][:, None], out[ref], np.nan), 0); filled += len(r_); continue
        t = (r_ - (a - 1)) / (b + 1 - (a - 1))
        out[r_, x] = out[a - 1, x] * (1 - t)[:, None] + out[b + 1, x] * t[:, None]; filled += len(r_)
miss2 = miss.copy()
for x, la, lb in big: miss2[(latc_o <= la) & (latc_o >= lb), x] = True
miss = np.zeros_like(miss); 
for x, la, lb in big: miss[(latc_o <= la) & (latc_o >= lb), x] = True
rep_fill = dict(closed_pixels=int(filled), closed_fraction=float(filled / miss2.size), runs_too_large=len(big))
rep = dict(gap_fill=rep_fill, W=W, H=Ho, missing_fraction=float(miss.mean()), moon_pixels_replaced=int(moon.sum()), fill_2025_pixels=int(fill.sum()), fill_2024_pixels=int(fill24.sum()),
           sources={k: float((srco == v).mean()) for k, v in [('opal_2026a', 1), ('opal_2026b', 2), ('opal_2025a', 3), ('cassini_2017', 4), ('opal_2024a', 5)]},
           missing_rows_north=[float(x) for x in latc_o[miss.mean(1) > 0.01][:5]], missing_rows_south=[float(x) for x in latc_o[miss.mean(1) > 0.01][-5:]])
# 8-bit sRGB: scale so the 99.95th percentile of valid pixels is 0.98
scale = 0.98 / np.percentile(out[valid].max(-1), 99.95)
img = np.clip(natcol.encode(out * scale) * 255 + 0.5, 0, 255).astype(np.uint8)
img[miss] = 0      # only gaps too large to close (expected none)
Image.fromarray(img).save(H + 'saturn_globe_%d.png' % W)
Image.fromarray(srco * 60).save(H + 'saturn_globe_sources_%d.png' % W)
np.save(H + 'saturn_globe_missing_%d.npy' % W, miss)
rep['scale'] = float(scale); rep['limb'] = LIMB
if LIMB == 'teeth':
    rep['opal_north_edge_planetographic'] = {ep: dict(edge_median=float(np.median(e)), edge_min=float(e.min()), teeth_base_median=float(np.median(b)), teeth_base_min=float(b.min()))
                                             for ep, e, b in (('2026a', edge_a, base_a), ('2026b', edge_b, base_b))}
    rep['teeth_window_deg'] = TW; rep['teeth_ramp_deg'] = TR; rep['teeth_pref_deg'] = [TO, TP]
json.dump(rep, open(H + 'saturn_globe_%d.json' % W, 'w'), indent=1); print(json.dumps(rep, indent=1))
if os.environ.get('PUB'):                            # the 'As NASA published' globe: the Cassini cap replaced, nothing else
    import pub_cap
    pia, regj = os.environ['PUB'].split(':')
    capd = (cap * scale).astype(np.float32)          # display-linear, as in the measured globe's PNG
    cpub, prep_ = pub_cap.pub_cap(capd, capok, latc_o[sel], W, pia, regj)
    osel = out[sel] * np.float32(scale) + wcap[..., None].astype(np.float32) * (cpub - capd)
    imgp = img.copy(); imgp[sel] = np.clip(natcol.encode(osel) * 255 + 0.5, 0, 255).astype(np.uint8); imgp[miss] = 0
    Image.fromarray(imgp).save(H + 'saturn_globe_pub_%d.png' % W)
    prep_.update(scale=float(scale), limb=LIMB, base='saturn_globe_%d.png' % W, polar=PP)
    json.dump(prep_, open(H + 'saturn_globe_pub_%d.json' % W, 'w'), indent=1); print(json.dumps(prep_, indent=1)[:1500])
