"""S5 (INFO): CIE76 Delta E between the Cassini 2017 cap (polar4) and OPAL 2026a (four filters) in natural colour, by 1-deg
planetocentric latitude, 62-72 N, where both have data; colours compared after scaling each to its own mean luminance over
the overlap? No: absolute, as both are calibrated Minnaert albedos (I/F at normal incidence and emission)."""
import sys, os, json, numpy as np, colour
from astropy.io import fits
from scipy.ndimage import map_coordinates, binary_dilation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import natcol
H = os.path.expanduser('~/web_within_tmp/saturn/hex/out/'); O = os.path.expanduser('~/web_within_tmp/saturn/opal/')
SC = {'f395n': 0.00225, 'f502n': 0.00278, 'f631n': 0.00378, 'f763m': 0.00414}; F4 = list(SC); L4 = [395.0, 502.0, 631.0, 763.0]
A = np.stack([fits.getdata(O + 'hlsp_opal_hst_wfc3-uvis_saturn-2026a_%s_v1_globalmap.fits' % f).astype(float) * SC[f] for f in F4], -1)
ok = np.all(A > 0, -1); ok = ~binary_dilation(~ok, iterations=6)
rgbO = natcol.to_srgb_linear(A, L4)
P = np.load(H + 'polar4_A.npy'); m = json.load(open(H + 'polar4_meta.json')); la0, la1, dla = m['lats']; lo0, lo1, dlo = m['lons']
rgbC = natcol.to_srgb_linear(P.astype(float), [463.0, 568.0, 647.0])
BA2 = (54364.0 / 60268.0) ** 2
def lab(rgb):
    XYZ = colour.RGB_to_XYZ(np.clip(rgb, 0, None), colour.RGB_COLOURSPACES['sRGB'], apply_cctf_decoding=False)
    return colour.XYZ_to_Lab(XYZ, colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65'])
out = {}
for a in range(62, 72):
    latc = np.arange(a + 0.0125, a + 1, 0.025); lon = np.arange(0.025, 360, 0.05)
    LA, LO = np.meshgrid(latc, lon, indexing='ij')
    latg = np.degrees(np.arctan(np.tan(np.radians(LA)) / BA2))
    yo = (90 - latg) * 5 - 0.5; xo = LO * 5 - 0.5
    o = np.stack([map_coordinates(rgbO[..., c], [yo, xo], order=1, mode='wrap') for c in range(3)], -1)
    oo = map_coordinates(ok.astype(float), [yo, xo], order=1, mode='wrap') > 0.999
    yc = (LA - la0) / dla; xc = (LO - lo0) / dlo
    c = np.stack([map_coordinates(np.nan_to_num(rgbC[..., k], nan=-1), [yc, xc], order=1, mode='nearest') for k in range(3)], -1)
    cc = c[..., 0] > 0
    both = oo & cc
    if both.sum() < 500: continue
    dE = np.linalg.norm(lab(np.median(o[both], 0)) - lab(np.median(c[both], 0)))
    out[str(a)] = float(dE)
res = dict(by_lat=out, median=float(np.median(list(out.values()))), note='CIE76 on the medians of each 1-deg band; colours as calibrated (no rescaling)')
json.dump(res, open(H + 'seam_s5.json', 'w'), indent=1); print(res)
