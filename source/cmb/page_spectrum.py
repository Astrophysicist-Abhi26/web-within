"""The temperature power spectrum of the CMB page's own map (FEAT-01 amendment 7, 'page_spectrum_not_a_test'): the
inpainted map's Nside 1024 tiles decoded (PIL), full sky, map2alm to l_max 2000, C_l divided by b_l^2 (Gaussian, 5 arcmin
FWHM) and the Nside 1024 pixel window squared; D_l = l (l + 1) C_l / 2 pi for each l from 2 to 29 and in bins of width 30
from l = 30 ((2l + 1)-weighted). Approximate: one full-sky estimate, with noise, residual foregrounds and the inpainting's
smoothing in it. Writes OUT/page_spectrum.json. Usage: python3 page_spectrum.py TILES PIXWIN_DIR OUT"""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sht
from build_tiles import read_map

tiles, pixdir, out = (pathlib.Path(a) for a in sys.argv[1:4])
N, L = 1024, 2000
m = read_map(tiles, 'i', N)
cl = sht.cl_from_alm(sht.map2alm(sht.Rings(N), m - m.mean(), L))
w = sht.read_pixwin(pixdir / 'pixel_window_n1024.fits')[:L + 1]; b = sht.gauss_beam(np.radians(5 / 60), L, 0)
l = np.arange(L + 1); D = l * (l + 1) * cl / (b * b * w * w) / (2 * np.pi)
ls, Ds = list(range(2, 30)), [float(D[x]) for x in range(2, 30)]
for a in range(30, L - 29, 30):
    ll = np.arange(a, a + 30); wt = 2 * ll + 1; ls.append(float((ll * wt).sum() / wt.sum())); Ds.append(float((D[ll] * wt).sum() / wt.sum()))
out.mkdir(parents=True, exist_ok=True)
(out / 'page_spectrum.json').write_text(json.dumps({'l': ls, 'D_uK2': Ds, 'recipe': __doc__.split('Writes')[0].strip()}))
print(len(ls), 'points; D at l=220-ish:', [round(d) for x, d in zip(ls, Ds) if 200 < x < 260])
