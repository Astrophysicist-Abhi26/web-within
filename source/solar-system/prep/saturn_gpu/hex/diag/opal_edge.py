"""OPAL northern coverage edge per longitude column, its lower envelope (the bases of the saw-teeth), and the mean profile
of each filter's value against distance from that envelope (normalised by the value 3-4 deg south of it)"""
import numpy as np, json
from astropy.io import fits
from scipy.ndimage import minimum_filter1d, binary_dilation
O='/home/user/web_within_tmp/saturn/opal/'; F=['f395n','f502n','f631n','f763m']
latg = 90 - (np.arange(900) + 0.5) * 0.2
out = {}
for ep in ['2026a', '2026b']:
    A = np.stack([fits.getdata(O + 'hlsp_opal_hst_wfc3-uvis_saturn-%s_%s_v1_globalmap.fits' % (ep, f)).astype(float) for f in F], -1)
    ok = np.all(np.isfinite(A) & (A > 0), -1)
    okt = ~binary_dilation(~ok, iterations=6)
    # northern edge: for each column, the northernmost row i such that rows i..(equator) are all valid (scan from the equator north)
    eq = int((90 - 40) / 0.2); edge = np.full(1800, np.nan)      # from 40 N (the band just north of the equator is behind the rings in 2026)
    for x in range(1800):
        col = okt[:eq, x][::-1]          # from the equator going north
        bad = np.nonzero(~col)[0]
        n = bad[0] if len(bad) else eq
        edge[x] = latg[eq - n] if n < eq else 90.0       # latitude of the northernmost valid row of the run
    out[ep] = dict(edge_min=float(np.nanmin(edge)), edge_median=float(np.nanmedian(edge)), edge_max=float(np.nanmax(edge)))
    for wdeg in (2, 4, 6):
        base = minimum_filter1d(edge, int(wdeg / 0.2) * 2 + 1, mode='wrap')
        out[ep]['base_w%d' % wdeg] = dict(min=float(base.min()), median=float(np.median(base)), max=float(base.max()), teeth_depth_median=float(np.median(edge - base)))
    base = minimum_filter1d(edge, int(4 / 0.2) * 2 + 1, mode='wrap')
    # profile: distance d = base - lat (deg, positive south of the base); values normalised per column by the median over d in [3,4]
    prof = {}
    D = base[None, :] - latg[:, None]
    ref = np.where(((D >= 3) & (D <= 4) & ok)[..., None], A, np.nan); refm = np.nanmedian(ref, 0)   # (1800, 4)
    for d0 in np.arange(-2.0, 3.01, 0.2):
        m = (D >= d0) & (D < d0 + 0.2) & ok & (latg[:, None] > 40)
        r = A[m] / refm[np.nonzero(m)[1]]
        prof['%.1f' % d0] = [float(np.nanmedian(r[:, k])) for k in range(4)] + [int(m.sum())]
    out[ep]['profile_value_over_ref_by_deg_south_of_base'] = prof
    np.save('diag/opal_edge_%s.npy' % ep, np.stack([edge, base]))
json.dump(out, open('diag/opal_edge.json', 'w'), indent=1)
for ep in out:
    print(ep, {k: v for k, v in out[ep].items() if k != 'profile_value_over_ref_by_deg_south_of_base'})
    for k, v in out[ep]['profile_value_over_ref_by_deg_south_of_base'].items(): print('  d=%5s' % k, ' '.join('%.3f' % x for x in v[:4]), v[4])
