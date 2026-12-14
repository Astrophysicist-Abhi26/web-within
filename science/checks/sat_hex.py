"""P2-SAT-HEX (pre-registration science/prereg/W6-SAT_saturn_data.json): Saturn's north polar mosaic from Cassini ISS.

S1  navigation: limb-fit offsets of the 2017 polar frames (computed on the GPU workstation with SPICE by
    ~/web_within_tmp/saturn/hex/code/check_s1.py; its output check_s1.json is this check's input)
S2  the hexagon's wavenumber along planetographic 77-79 N: m = 6 strongest of m = 2..12 and >= 5 x their median power
S3  the band (1 deg wide, 70-86 N planetographic, 0.5 deg steps) where m = 6 is relatively strongest lies in 76-80 N
S4  INFO: the six vertex longitudes (System III west) of the m = 6 fit, 26 April 2017
S5  INFO: natural-colour difference between the Cassini 2017 cap and OPAL 2026 in 62-72 N (computed by compose_globe.py;
    its report is the input)

usage: python3 sat_hex.py MOSAIC_DIR [s1|s2|s5]   (MOSAIC_DIR holds polar2_A.npy and polar2_meta.json)"""
import sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
TASKS = ['W6-SAT']
BA2 = (54364.0 / 60268.0) ** 2
def pc(g): return math.degrees(math.atan(BA2 * math.tan(math.radians(g))))

def spectrum(p):
    p = p - p.mean(); F = np.fft.rfft(p); P = np.abs(F) ** 2
    return P, F

def band_profile(A, lats, lo_g, hi_g, ch=1):
    m = (lats >= pc(lo_g)) & (lats < pc(hi_g))
    rows = A[m, :, ch].astype(float)
    good = np.isfinite(rows).mean(1) > 0.95
    rows = rows[good]
    if rows.shape[0] == 0: return None, 0, 1.0
    prof = np.nanmean(rows, 0)
    bad = ~np.isfinite(prof)
    if bad.any():                                     # short gaps: linear in longitude (reported)
        x = np.arange(prof.size); prof[bad] = np.interp(x[bad], x[~bad], prof[~bad], period=prof.size)
    return prof, int(good.sum()), float(bad.mean())

def s2(D):
    M = os.environ.get('MOSAIC', 'polar2'); f = os.path.join(D, M + '_A.npy'); mf = os.path.join(D, M + '_meta.json')
    A = np.load(f); meta = json.load(open(mf)); la0, la1, dla = meta['lats']; lats = la0 + dla * np.arange(A.shape[0])
    lo0, lo1, dlo = meta['lons']; lons = lo0 + dlo * np.arange(A.shape[1])
    prof, nrows, gap = band_profile(A, lats, 77, 79)
    P, F = spectrum(prof)
    Pm = P[1:13]; m6 = Pm[5]; others = np.concatenate([Pm[1:5], Pm[6:12]])
    ratio = float(m6 / np.median(Pm[1:12])); top = int(np.argmax(Pm[1:12]) + 2)
    ok = top == 6 and ratio >= 5
    common.record('P2-SAT-HEX', TASKS, 'PASS' if ok else 'FAIL',
                  'S2 along planetographic 77-79 N the strongest wavenumber of 2-12 is m = %d; m = 6 power is %.1f x the median of m = 2..12' % (top, ratio),
                  dict(test='S2', strongest_m=top, m6_over_median=ratio, power_m1_12=[float(x) for x in Pm], rows=nrows, longitude_gap_fraction=gap),
                  inputs=[f, mf], tolerance='m = 6 strongest of m = 2..12 and >= 5 x their median power')

def s3(D):
    M = os.environ.get('MOSAIC', 'polar2'); f = os.path.join(D, M + '_A.npy'); mf = os.path.join(D, M + '_meta.json')
    A = np.load(f); meta = json.load(open(mf)); la0, la1, dla = meta['lats']; lats = la0 + dla * np.arange(A.shape[0])
    lo0, lo1, dlo = meta['lons']
    prof, nrows, gap = band_profile(A, lats, 77, 79)
    P, F = spectrum(prof)
    # S3
    scan = []; skipped = []
    for c in np.arange(70.5, 85.6, 0.5):
        p, n, g = band_profile(A, lats, c - 0.5, c + 0.5)
        if n == 0: skipped.append(float(c)); continue
        Q, _ = spectrum(p); rel = float(Q[6] / Q[1:13].sum()); scan.append((float(c), rel, n))
    best = max(scan, key=lambda x: x[1])
    common.record('P2-SAT-HEX', TASKS, 'PASS' if 76 <= best[0] <= 80 else 'FAIL',
                  'S3 the m = 6 pattern is relatively strongest at planetographic %.1f N (reference 78 N, Fletcher et al. 2018)' % best[0],
                  dict(test='S3', best_band_centre_planetographic=best[0], best_relative_power=best[1], scan=scan, skipped_no_full_coverage=skipped), inputs=[f, mf],
                  tolerance='band centre within 76-80 N planetographic',
                  limitations=['bands without a row covering at least 95 per cent of longitudes were skipped (the mosaic stops near 68-70 N): ' + ', '.join('%.1f' % x for x in skipped)] if skipped else [])
    # S4: vertices = longitudes of the m = 6 maxima of the darkness (the dark interior reaching out at the corners)
    ph = np.angle(F[6]); lon_e_max = (-ph / 6) % (2 * np.pi)          # cos(6 lambda + ph) is largest at 6 lambda = -ph
    peaks_e = np.degrees((lon_e_max + np.arange(6) * 2 * np.pi / 6) % (2 * np.pi)) + lo0
    troughs_e = (peaks_e + 30) % 360
    common.record('P2-SAT-HEX', TASKS, 'INFO',
                  'S4 m = 6 extremes along 77-79 N on 26 Apr 2017 (System III west): brightest at %s; darkest at %s' %
                  (', '.join('%.1f' % ((360 - x) % 360) for x in sorted(peaks_e)), ', '.join('%.1f' % ((360 - x) % 360) for x in sorted(troughs_e))),
                  dict(test='S4', brightest_west=sorted([(360 - x) % 360 for x in peaks_e]), darkest_west=sorted([(360 - x) % 360 for x in troughs_e]),
                       amplitude_fraction=float(2 * np.abs(F[6]) / prof.size / prof.mean())), inputs=[f, mf],
                  notes=['which extreme marks a corner depends on whether the band lies inside or outside the hexagon\'s edge there; for the record only'])

def s1(D):
    f = os.path.join(D, 'check_s1.json'); d = json.load(open(f))
    ok = d['median'] is not None and d['median'] <= 1.0 and d['p95'] <= 2.0
    common.record('P2-SAT-HEX', TASKS, 'PASS' if ok else 'FAIL',
                  'S1 limb fits of %d 2017 polar frames with a lit limb (of %d): median offset %.2f px, 95th percentile %.2f px, largest %.2f px' % (d['used'], d['frames'], d['median'], d['p95'], d['max']),
                  {k: v for k, v in d.items() if k != 'rows'} | dict(test='S1'), inputs=[f], tolerance='median <= 1.0 px and 95th percentile <= 2.0 px (SUM2 pixels)',
                  notes=['computed on the GPU workstation (SPICE, NAIF Cassini kernels) by check_s1.py; the per-frame offsets are in the input file'])

def s5(D):
    f = os.path.join(D, 'seam_s5.json'); d = json.load(open(f))
    common.record('P2-SAT-HEX', TASKS, 'INFO', 'S5 Cassini 2017 cap vs OPAL 2026, CIE76 Delta E by latitude 62-72 N planetocentric: median %.1f (range %.1f-%.1f)' % (d['median'], min(d['by_lat'].values()), max(d['by_lat'].values())),
                  d | dict(test='S5'), inputs=[f], notes=['nine years and a season apart; no tolerance'])

def s2post(D):
    """post hoc, not a test (erratum 3): S2's spectrum without m = 1, 2, which carry the mosaic's illumination residual"""
    M = os.environ.get('MOSAIC', 'polar2'); f = os.path.join(D, M + '_A.npy'); mf = os.path.join(D, M + '_meta.json')
    A = np.load(f, mmap_mode='r'); meta = json.load(open(mf)); la0, la1, dla = meta['lats']; lats = la0 + dla * np.arange(A.shape[0])
    prof, nrows, gap = band_profile(A, lats, 77, 79); P, F = spectrum(prof); Pm = P[1:13]
    share12 = float(Pm[:2].sum() / Pm.sum()); sub = Pm[2:12]; top = int(np.argmax(sub) + 3); srt = np.sort(sub)[::-1]
    amp = lambda m: float(2 * np.abs(F[m]) / prof.size / prof.mean())
    common.record('P2-SAT-HEX', TASKS, 'INFO',
                  'S2 post hoc (erratum 3), %s: m = 1 and 2 hold %.0f%% of the power along 77-79 N; of m = 3..12 the strongest is m = %d, %.1f x the next; brightness amplitudes m = 1 %.1f%%, m = 2 %.1f%%, m = 6 %.1f%%' % (M, 100 * share12, top, srt[0] / srt[1], 100 * amp(1), 100 * amp(2), 100 * amp(6)),
                  dict(test='S2-posthoc', mosaic=M, share_m1_m2=share12, strongest_m3_12=top, ratio_to_next=float(srt[0] / srt[1]), amplitude_m1=amp(1), amplitude_m2=amp(2), amplitude_m6=amp(6),
                       power_m1_12=[float(x) for x in Pm]), inputs=[f, mf], limitations=['Post hoc: written after S2 failed; it does not change S2\'s verdict.'])

def nasa(D):
    """INFO, not pre-registered (14 Dec 2026, after Abhishek's review): our mosaic against the Cassini imaging team's own
    natural-colour polar map of 25 Apr 2017 (PIA21611), an independent processing of Cassini ISS data"""
    f = os.path.join(D, 'nasa_compare.json'); d = json.load(open(f)); r = d['registration']['equidistant']; c = d['contrast']; sp = d['spectrum_77_79N']
    common.record('P2-SAT-HEX', TASKS, 'INFO',
                  'NASA PIA21611 (25 Apr 2017, natural colour) vs our mosaic polar5: registered with correlation %.2f (high-passed green, 1,000-14,000 km from the pole; other handedness %.2f), %.1f km/px, rotation %.2f deg; interior/exterior brightness NASA %.2f-%.2f, ours %.2f-%.2f (calibrated I/F): NASA\'s release has ~3x the measured contrast; along 77-79 N NASA m = 6 %.1f%% (strongest, %.0fx median), m = 1 %.1f%%, m = 2 %.1f%%; ours m = 6 1.9%%, m = 1 5.2%%, m = 2 2.0%%' % (
                      r['score'], d['registration'].get('other_handedness_best_equidistant', float('nan')), r['km_per_px'], r['rot_deg'], min(c['nasa_linear_ratio_R_G_B']), max(c['nasa_linear_ratio_R_G_B']), min(c['ours_minnaert_IF_ratio_BL1_GRN_RED']), max(c['ours_minnaert_IF_ratio_BL1_GRN_RED']),
                      100 * sp['nasa']['amp_m6'], sp['nasa']['m6_over_median'], 100 * sp['nasa']['amp_m1'], 100 * sp['nasa']['amp_m2']),
                  d | dict(test='NASA-PIA21611'), inputs=[f],
                  limitations=['Post hoc and not pre-registered.', 'NASA\'s processing (stretch, colour balance, illumination correction) is not documented in the release; frames 25 Apr vs ours 26 Apr 01:31-05:41 UTC, so small storms moved.'])

def n1(D):
    """amendment 4, N1: the frames, with nav.json's offsets applied, measured again against the mosaic built with them (polar5)"""
    f = os.path.join(D, 'nav_N1.json'); d = json.load(open(f)); off = np.array([v[:2] for v in d['frames'].values()])
    m = np.hypot(*off.T); med, p95 = float(np.median(m)), float(np.percentile(m, 95)); ok = med <= 0.5 and p95 <= 1.0
    common.record('P2-SAT-HEX', TASKS, 'PASS' if ok else 'FAIL',
                  'N1 (amendment 4) %d frames with their map-registration offsets, measured again against the mosaic built with them (%s): residual offsets median %.2f px, 95th percentile %.2f px' % (len(m), d['reference'], med, p95),
                  dict(test='N1', frames=len(m), median_px=med, p95_px=p95, max_px=float(m.max()), mean_removed=d['mean_removed']), inputs=[f],
                  tolerance='median <= 0.5 px and 95th percentile <= 1.0 px', limitations=['Self-consistency, not an independent validation of the pointing (amendment 4).'])

def n2(D):
    """amendment 4, N2 (INFO): the polar vortex's centre, the darkest point within 1 deg of the pole in GRN, 3x3 smoothed"""
    from scipy.ndimage import uniform_filter
    M = os.environ.get('MOSAIC', 'polar5'); f = os.path.join(D, M + '_A.npy'); mf = os.path.join(D, M + '_meta.json')
    A = np.load(f, mmap_mode='r'); meta = json.load(open(mf)); la0, la1, dla = meta['lats']; lo0, lo1, dlo = meta['lons']
    lats = la0 + dla * np.arange(A.shape[0]); sel = np.nonzero(lats >= pc(89.0))[0]
    g = np.array(A[sel[0]:, :, 1], float); g = np.where(np.isfinite(g), g, np.nanmax(g))
    sm = uniform_filter(np.pad(g, ((1, 1), (0, 0)), mode='edge'), 3, mode='wrap')[1:-1]
    i, j = np.unravel_index(np.argmin(sm), sm.shape); latc = float(lats[sel[0] + i]); lon = float(lo0 + dlo * j)   # the map's latitudes are planetocentric
    latg = math.degrees(math.atan(math.tan(math.radians(latc)) / BA2))
    km = math.radians(90 - latg) * 60268.0 ** 2 / 54364.0                  # along the meridian; radius of curvature at the pole a^2/b
    common.record('P2-SAT-HEX', TASKS, 'INFO', 'N2 (amendment 4) the polar vortex centre in %s (darkest GRN point within 1 deg of the pole, 3x3 smoothed): %.3f deg planetographic from 90 N (%.3f planetocentric; about %.0f km), toward %.1f W' % (M, 90 - latg, 90 - latc, km, lon),
                  dict(test='N2', mosaic=M, lat_planetocentric=latc, lat_planetographic=latg, lon_west=lon, deg_from_pole_planetographic=90 - latg, km_from_pole=float(km)), inputs=[f, mf],
                  limitations=['The 3x3 smoothing is in the map grid (0.025 deg latitude x 0.05 deg longitude), so near the pole it is narrower in longitude than in latitude.'])

def fringe(D):
    """INFO, not pre-registered (14 Dec 2026, after Abhishek's review): colour fringes where Hubble's map ends and the Cassini
    cap takes over, before and after compose_globe.py's limb weights (fringe_metric.py; v1 = the globe of 13-14 Dec)"""
    files = [os.path.join(D, f) for f in ('fringe_metric.json', 'fringe_v1pub.json') if os.path.exists(os.path.join(D, f))]
    d = {}
    for f in files: d.update(json.load(open(f)))
    m1, m2 = d['v1_saturn_globe_15872.png'], d['saturn_globe_15872.png']
    p1, p2 = d.get('globe_pub_15872.png'), d.get('saturn_globe_pub_15872.png')
    s = lambda x, k='270-300 E': x['sectors'][k]['p999']
    txt = ('colour fringes, 60-78 N planetocentric (colour-only high-pass |c|, sigma 0.5 deg): measured globe before/after the '
           'limb weights: 99.9th percentile %.4f / %.4f, pixels above 0.04 %.3f%% / %.3f%%; in 270-300 E (the comb) %.4f / %.4f'
           % (m1['p999'], m2['p999'], 100 * m1['f_gt_004'], 100 * m2['f_gt_004'], s(m1), s(m2)))
    if p1 and p2:
        txt += ('; "As NASA published" globe %.4f / %.4f, above 0.04 %.3f%% / %.3f%%, in 270-300 E %.4f / %.4f'
                % (p1['p999'], p2['p999'], 100 * p1['f_gt_004'], 100 * p2['f_gt_004'], s(p1), s(p2)))
    common.record('P2-SAT-HEX', TASKS, 'INFO', txt, d | dict(test='FRINGE'), inputs=files,
                  limitations=['Post hoc and not pre-registered: a measure of a rendering defect Abhishek saw, not a test of the data.',
                               'Real clouds with colour (the small orange storms) also count; they are the same in both versions except where the source of a pixel changed.',
                               'The "As NASA published" globe of 13-14 Dec was made by make_pub_cap.py in the cloud container (OpenCV bicubic); the new one by pub_cap.py (scipy cubic spline).'])

D = sys.argv[1]; what = sys.argv[2] if len(sys.argv) > 2 else 's2'
common.run('P2-SAT-HEX', TASKS, {'s1': lambda: s1(D), 's2': lambda: s2(D), 's3': lambda: s3(D), 's5': lambda: s5(D), 's2post': lambda: s2post(D), 'n1': lambda: n1(D), 'nasa': lambda: nasa(D), 'n2': lambda: n2(D), 'fringe': lambda: fringe(D)}[what])
