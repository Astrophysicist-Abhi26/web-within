"""W6-SAT amendment 5: the page's ring photometry from the R3b table - per 500-km bin (74,000-137,000 km) and per whole
degree of phase (0-180), A = w P/4 in each filter by r3b_model.predict (ln A linear in phase between the bin's knots,
constant beyond), then natural colour (linear sRGB) from A at 463, 568, 647 nm (natcol). Also the optical-depth-weighted
mean curve and a power law fitted to it (for the light the rings cast on the planet)."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import natcol, r3b_model as rm
O = os.path.expanduser('~/web_within_tmp/saturn/rings/out/')
Z = np.load(O + 'r3b_table.npz'); T = {f: dict(A=Z[f + '_A'], phase=Z[f + '_phase']) for f in rm.FILTS}
deg = np.arange(181.0); rc = rm.ER[:-1] + 250.0
tab = np.zeros((rm.NR, deg.size, 3))
for i, r in enumerate(rc):
    W = np.stack([rm.predict(T, f, np.full(deg.size, r), deg) for f in ('BL1', 'GRN', 'RED')], -1)
    tab[i] = natcol.to_srgb_linear(np.nan_to_num(W, nan=0.0), [463.0, 568.0, 647.0])
tab = np.clip(tab, 1e-5, None)
# the optical-depth-weighted mean (tau from the 1-km profile, averaged per bin, capped at 3) and a power law
# A = w c_n (pi - a)^n / 4 fitted to its luminance over 0-120 deg
TT = np.load(O + 'tau_1km.npz'); tr, tt = TT['r'], np.minimum(TT['tau'], 3.0)
wt = np.array([tt[(tr >= rm.ER[i]) & (tr < rm.ER[i + 1])].mean() for i in range(rm.NR)])
lum = tab @ np.array([0.2126, 0.7152, 0.0722]); mean = (lum * wt[:, None]).sum(0) / wt.sum()
th = np.linspace(0, np.pi, 20001)
def cn(n): return 2 / np.trapezoid(th ** n * np.sin(th), th)
sel = deg <= 120; x = np.log(np.pi - np.radians(deg[sel])); y = np.log(mean[sel])
n, b = np.polyfit(x, y, 1); w = float(np.exp(b) * 4 / cn(n))
np.savez_compressed(O + 'r3b_page.npz', tab=tab.astype(np.float32), r0=rm.ER[0], dr=500.0, deg=deg, mean=mean, ringW=[w, n])
print('table', tab.shape, 'mean A at 0, 5, 20, 60, 110 deg:', [round(float(mean[k]), 4) for k in (0, 5, 20, 60, 110)], 'power law w %.3f n %.3f' % (w, n))
