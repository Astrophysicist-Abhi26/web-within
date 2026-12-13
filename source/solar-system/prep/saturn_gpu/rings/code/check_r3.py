"""R3 (W6-SAT pre-registration): predict the lit-face ring I/F in the held-out Cassini ISS WAC frames of 28 Mar 2016
17:57-17:58 UTC (RED, GRN, BL1; phase ~62 deg) from the UVIS optical depth and the per-filter albedo and exponent solved
from the other frames (ring_albedo_bins.npz -> ring_albedo_fit.npz), with the page's formula; compare in 500-km bins."""
import sys, os, glob, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar, ring_colour as rc
O = os.path.expanduser('~/web_within_tmp/saturn/rings/out/')
FIT = np.load(O + 'ring_albedo_fit.npz')                  # r (bin centres), w_<F>, n_<F> (filled, smoothed)
th = np.linspace(0, np.pi, 20001)
def cn(n): return 2 / np.trapezoid(th ** n * np.sin(th), th)
geom.KERNELS += ['160608R_SCPSE_16041_16088.bsp', '160718R_SCPSE_16088_16115.bsp', '16083_16088ra.bc', '16088_16093ra.bc']
geom.load_kernels()
out = {}
for f in sorted(glob.glob(os.path.expanduser('~/web_within_tmp/saturn/rings/raw_test/W*_CALIB.IMG'))):
    img, m = geom.read_calib(f); flt = m['filt'][1] if m['filt'][0] == 'CL1' else m['filt'][0]
    F = polar.Frame(f, m); nav = rc.ring_nav(F)
    if nav is not None: F = polar.Frame(f, m, dl=nav['dl'], ds=nav['ds'])
    P = rc.ring_pixels(F)
    mm = P['ok'] & (P['r'] > 74000) & (P['r'] < 137000) & np.isfinite(P['dr']) & (P['dr'] < 800)
    r, mu, mu0, al, dr, IF = P['r'][mm], P['mu'][mm], P['mu0'][mm], P['alpha'][mm], P['dr'][mm], img[mm]
    s = 1 / mu + 1 / mu0; g_ = rc.G(r, s, dr)
    w = np.interp(r, FIT['r'], FIT['w_' + flt]); n = np.interp(r, FIT['r'], FIT['n_' + flt])
    cns = np.array([cn(x) for x in np.round(n, 2)]) if n.size < 50 else np.interp(n, np.linspace(0.5, 7, 131), [cn(x) for x in np.linspace(0.5, 7, 131)])
    pred = w * cns * (np.pi - al) ** n / 4 * mu0 / (mu + mu0) * g_
    e = np.arange(74000, 137001, 500.0); i = np.digitize(r, e) - 1
    rows = []
    for k in range(len(e) - 1):
        q = i == k
        if q.sum() < 30: continue
        o = np.median(IF[q]); p = np.median(pred[q]); rows.append((float(0.5 * (e[k] + e[k + 1])), float(o), float(p), float(p / o - 1)))
    rows = np.array(rows)
    def stat(a, b):
        q = (rows[:, 0] >= a) & (rows[:, 0] < b); return float(np.median(np.abs(rows[q, 3]))) if q.any() else None
    out[flt] = dict(file=os.path.basename(f), nav=None if nav is None else dict(dl=float(nav['dl']), ds=float(nav['ds']), corr=nav['corr'], corr0=nav['corr0']),
                    phase_deg=[float(np.degrees(al).min()), float(np.degrees(al).max())], mu=float(np.median(mu)), mu0=float(np.median(mu0)),
                    A_ring=stat(122500, 136700), B_ring=stat(99000, 117000), C_ring=stat(74490, 91980), Cassini_div=stat(117580, 122050), bins=rows.tolist())
    print(flt, {k: v for k, v in out[flt].items() if k != 'bins'}, flush=True)
json.dump(out, open(O + 'check_r3.json', 'w'), indent=1)
