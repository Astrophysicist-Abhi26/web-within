"""P2-SAT-RINGS (pre-registration science/prereg/W6-SAT_saturn_data.json): Saturn's ring profile from data.

R1  edges: the Encke and Keeler gap edges in the UVIS beta Cen 2008-202 profile (1-km bins) against French et al. 2016,
    within 5 km
R2  independent instrument: UVIS against Cassini RSS Rev 7 X43 (radio, 2005), at 10 km, in the A and C rings:
    Pearson r >= 0.8 and median tau ratio within 0.7-1.4
R4  INFO: the B ring's bins at the detection limit
(R3, the held-out photometry, is computed with the image geometry on the GPU workstation: sat_rings_photometry.py)

Inputs: tau_1km.npz (made by ~/web_within_tmp/saturn/rings/code/tau_profile.py from the PDS COUVIS_8001 files, kept in
Cosmic_Web/data/06_solar_system/rings/uvis/) and the RSS profile (data/06_solar_system/rings/)."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
common.PLACES['saturn_rings'] = [common.ROOT / 'data/06_solar_system/rings', '/mnt/user-data/uploads/Cosmic_Web/data/06_solar_system/rings']
common.PLACES['saturn_rings_uvis'] = [common.ROOT / 'data/06_solar_system/rings/uvis', '/mnt/user-data/uploads/GPU_Workstation/home/user/web_within_tmp/saturn/rings/out']
TASKS = ['W6-SAT']
REF = {'Encke inner': 133423.0, 'Encke outer': 133745.0, 'Keeler inner': 136485.0, 'Keeler outer': 136530.0}
# (ring-side window, gap-side window, search window) in km
WIN = {'Encke inner': ((133370, 133405), (133450, 133550), (133395, 133460)),
       'Encke outer': ((133765, 133800), (133620, 133720), (133700, 133770)),
       'Keeler inner': ((136440, 136475), (136495, 136520), (136470, 136500)),
       'Keeler outer': ((136545, 136580), (136495, 136520), (136515, 136550))}

def half_crossing(r, t, ring, gap, search):
    a = np.mean(t[(r >= ring[0]) & (r < ring[1])]); b = np.mean(t[(r >= gap[0]) & (r < gap[1])]); h = 0.5 * (a + b)
    m = (r >= search[0]) & (r <= search[1]); rr, tt = r[m], t[m]
    s = np.sign(tt - h); idx = np.nonzero(np.diff(s) != 0)[0]
    if len(idx) == 0: return None, a, b
    # the crossing nearest the middle of the search window's transition (first sign change)
    i = idx[0]; x = rr[i] + (h - tt[i]) * (rr[i + 1] - rr[i]) / (tt[i + 1] - tt[i])
    return float(x), float(a), float(b)

def bin10(r, t, lo, hi):
    e = np.arange(lo, hi + 10, 10.0); i = np.digitize(r, e) - 1; ok = (i >= 0) & (i < len(e) - 1)
    s = np.bincount(i[ok], weights=t[ok], minlength=len(e) - 1); n = np.bincount(i[ok], minlength=len(e) - 1)
    return 0.5 * (e[1:] + e[:-1]), np.where(n > 0, s / np.maximum(n, 1), np.nan)

def main():
    up = common.find('saturn_rings_uvis', 'tau_1km.npz'); rss = common.find('saturn_rings', 'rings_rss_rev007_x43_tau01km.tab')
    U = np.load(up); r, t, sat = U['r'], U['tau'], U['sat']
    # R1
    edges = {}
    for k, (ring, gap, search) in WIN.items():
        x, a, b = half_crossing(r, t, ring, gap, search)
        edges[k] = dict(measured_km=x, reference_km=REF[k], diff_km=None if x is None else round(x - REF[k], 2), ring_tau=round(a, 4), gap_tau=round(b, 4))
    ok1 = all(e['measured_km'] is not None and abs(e['diff_km']) <= 5 for e in edges.values())
    common.record('P2-SAT-RINGS', TASKS, 'PASS' if ok1 else 'FAIL',
                  'R1 Encke and Keeler gap edges in the UVIS beta Cen profile vs French et al. 2016: ' + ', '.join('%s %+.1f km' % (k, e['diff_km']) if e['diff_km'] is not None else '%s none' % k for k, e in edges.items()),
                  dict(test='R1', edges=edges), inputs=[up], tolerance='|measured - reference| <= 5 km for all four edges',
                  limitations=['one occultation (one longitude); the edges carry waves from Pan and Daphnis of a few km'])
    # R2
    d = np.loadtxt(rss, delimiter=',', usecols=(0, 2, 6, 8))
    rr = d[:, 0] + d[:, 1]; tr, thr = d[:, 2], d[:, 3]
    tr = np.where(tr >= thr, np.nan, tr)
    res = {}
    allok = True
    for nm, spans in [('A', [(122500, 133300), (133900, 136400)]), ('C', [(78000, 90000)])]:
        xu, xr = [], []
        for lo, hi in spans:
            c, bu = bin10(r, np.where(sat, np.nan, t), lo, hi); c2, br = bin10(rr[np.isfinite(tr)], tr[np.isfinite(tr)], lo, hi)
            xu.append(bu); xr.append(br)
        xu, xr = np.concatenate(xu), np.concatenate(xr)
        ok = np.isfinite(xu) & np.isfinite(xr) & (xu > 0.01) & (xr > 0.01)
        rho = float(np.corrcoef(xu[ok], xr[ok])[0, 1]); ratio = float(np.median(xu[ok] / xr[ok]))
        res[nm] = dict(pearson_r=round(rho, 4), median_ratio_uvis_over_rss=round(ratio, 4), bins=int(ok.sum()))
        allok &= rho >= 0.8 and 0.7 <= ratio <= 1.4
    common.record('P2-SAT-RINGS', TASKS, 'PASS' if allok else 'FAIL',
                  'R2 UVIS (2008) vs RSS X band (2005) at 10 km: A ring r = %.3f, ratio %.3f; C ring r = %.3f, ratio %.3f' % (res['A']['pearson_r'], res['A']['median_ratio_uvis_over_rss'], res['C']['pearson_r'], res['C']['median_ratio_uvis_over_rss']),
                  dict(test='R2', regions=res, rss_radius='column 1 + column 3 (timing and pole corrections, per the label)'), inputs=[up, rss],
                  tolerance='Pearson r >= 0.8 and median ratio within 0.7-1.4, in the A and the C ring',
                  limitations=['different wavelengths (UV vs 3.6 cm) and geometries (B = 66.7 vs 23.6 deg): self-gravity wakes and particle sizes make them differ'])
    # R4
    B = (r >= 91980) & (r < 117580)
    common.record('P2-SAT-RINGS', TASKS, 'INFO', 'R4 %.2f%% of the B ring\'s 1-km bins at the detection limit (drawn at it: lower limits)' % (100 * sat[B].mean()),
                  dict(test='R4', fraction=float(sat[B].mean()), bins=int(sat[B].sum())), inputs=[up])

def main_r2b():
    """amendment 1: UVIS against a VIMS stellar occultation (same physics: geometric optical depth)"""
    common.PLACES['saturn_rings_vims'] = [common.ROOT / 'data/06_solar_system/rings/vims', '/mnt/user-data/uploads/GPU_Workstation/home/user/web_within_tmp/saturn/vims']
    up = common.find('saturn_rings_uvis', 'tau_1km.npz'); vp = common.find('saturn_rings_vims', 'VIMS_2013_152_RCAR_I_TAU_01KM.TAB')
    U = np.load(up); r, t, sat = U['r'], U['tau'], U['sat']
    d = np.loadtxt(vp, delimiter=',', usecols=(0, 3, 4, 5))
    rv, tv, tmax, tmin = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
    okv = (tv < tmax) & (tv > -0.5)
    res = {}; allok = True
    for nm, spans in [('A', [(122500, 133300), (133900, 136400)]), ('C', [(78000, 90000)])]:
        xu, xv = [], []
        for lo, hi in spans:
            c, bu = bin10(r, np.where(sat, np.nan, t), lo, hi); c2, bv = bin10(rv[okv], tv[okv], lo, hi)
            xu.append(bu); xv.append(bv)
        xu, xv = np.concatenate(xu), np.concatenate(xv)
        ok = np.isfinite(xu) & np.isfinite(xv) & (xu > 0.01) & (xv > 0.01)
        rho = float(np.corrcoef(xu[ok], xv[ok])[0, 1]); ratio = float(np.median(xu[ok] / xv[ok]))
        res[nm] = dict(pearson_r=round(rho, 4), median_ratio_uvis_over_vims=round(ratio, 4), bins=int(ok.sum()))
        allok &= rho >= 0.8 and 0.7 <= ratio <= 1.4
    common.record('P2-SAT-RINGS', TASKS, 'PASS' if allok else 'FAIL',
                  'R2b (amendment 1) UVIS beta Cen 2008 vs VIMS R Car 2013 (both stellar) at 10 km: A ring r = %.3f, ratio %.3f; C ring r = %.3f, ratio %.3f' % (res['A']['pearson_r'], res['A']['median_ratio_uvis_over_vims'], res['C']['pearson_r'], res['C']['median_ratio_uvis_over_vims']),
                  dict(test='R2b', regions=res, vims='VIMS_2013_152_RCAR_I_TAU_01KM (PDS COVIMS_8001), ring elevation 63.48 deg'), inputs=[up, vp],
                  tolerance='Pearson r >= 0.8 and median ratio within 0.7-1.4, in the A and the C ring',
                  limitations=['different epochs (2008, 2013) and longitudes; self-gravity wakes in the A ring'])

def keeler_posthoc():
    """erratum 1: the measured Keeler outer edge against the corrected reference (post hoc, INFO)"""
    up = common.find('saturn_rings_uvis', 'tau_1km.npz'); U = np.load(up)
    x, a, b = half_crossing(U['r'], U['tau'], *WIN['Keeler outer'])
    common.record('P2-SAT-RINGS', TASKS, 'INFO', 'R1 post hoc (erratum 1): Keeler gap outer edge at %.1f km vs 136,522 km (PDS RMS Node table): %+.1f km' % (x, x - 136522),
                  dict(test='R1-posthoc', measured_km=x, reference_km=136522, diff_km=x - 136522), inputs=[up],
                  notes=['not a pass of R1: the reference was corrected after R1 was computed (see the prereg errata)'])

def r3(path):
    """R3: held-out photometry, computed on the GPU workstation (SPICE geometry) by check_r3.py; its output is the input"""
    d = json.load(open(path)); ok = True; parts = []
    for f in ('RED', 'GRN', 'BL1'):
        e = d[f]; ok &= e['A_ring'] is not None and e['B_ring'] is not None and e['A_ring'] <= 0.15 and e['B_ring'] <= 0.15
        parts.append('%s A %.3f B %.3f (C %s, CD %s)' % (f, e['A_ring'], e['B_ring'], 'n/a' if e['C_ring'] is None else '%.3f' % e['C_ring'], 'n/a' if e['Cassini_div'] is None else '%.3f' % e['Cassini_div']))
    common.record('P2-SAT-RINGS', TASKS, 'PASS' if ok else 'FAIL',
                  'R3 held-out photometry (28 Mar 2016, phase ~62 deg), median |predicted/observed - 1| in 500-km bins: ' + '; '.join(parts),
                  {f: {k: v for k, v in d[f].items() if k != 'bins'} for f in d} | dict(test='R3'), inputs=[path],
                  tolerance='median |pred/obs - 1| <= 0.15 in the A ring and the B ring, each filter',
                  notes=['computed on the GPU workstation (SPICE, NAIF Cassini kernels, ring navigation) by check_r3.py; per-bin values in the input file'])

if len(sys.argv) > 2 and sys.argv[1] == 'r3': r3(sys.argv[2])
elif len(sys.argv) > 1 and sys.argv[1] == 'r2b': common.run('P2-SAT-RINGS', TASKS, main_r2b)
elif len(sys.argv) > 1 and sys.argv[1] == 'keeler': common.run('P2-SAT-RINGS', TASKS, keeler_posthoc)
else: common.run('P2-SAT-RINGS', TASKS, main)
