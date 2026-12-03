"""Moon ephemerides fitted to JPL Horizons for 2000-2050 TDB (task W6-02, decision D4; science/prereg/W6-02_moons.json).

  python3 moon_fit.py selftest                 synthetic perturbed orbits: the fitter must meet 10% of the tolerance
  python3 moon_fit.py fit DATA_DIR OUT_DIR     fit every moon found in DATA_DIR/horizons_fit/ (Horizons vector tables)

Representation: piecewise Chebyshev polynomials of the planet-centred geometric position (J2000 ecliptic, km) against TDB.
For each moon the segment length (in orbital periods) and the degree are chosen by cross-validation inside the fit data
(every 4th sample held out), as the smallest storage whose held-out error is below 10% of the tolerance 5.7e-4 a; then
the chosen form is refitted on all samples. The separate validation download (200 random epochs per moon) is never used
here; science/checks/moon_fits.py compares with it."""
import json, math, os, re, sys, glob
import numpy as np
from numpy.polynomial import chebyshev as C

TOL_FRAC = 5.7e-4
SEG_ORBITS = (1 / 16, 1 / 8, 1 / 4, 0.5, 1, 2, 4, 8)
DEGREES = tuple(range(6, 41, 2))


def parse_horizons(path):
    """JD (TDB) and planet-centred X, Y, Z (km) from a Horizons vector table in CSV form (rows between $$SOE and $$EOE)"""
    txt = open(path, errors='ignore').read()
    if '$$SOE' not in txt:
        raise ValueError(f'{path}: no $$SOE block (Horizons error or empty file): {txt[:200]!r}')
    body = txt.split('$$SOE', 1)[1].split('$$EOE', 1)[0]
    jd, xyz = [], []
    for line in body.strip().splitlines():
        f = [s.strip() for s in line.split(',')]
        if len(f) < 5: continue
        jd.append(float(f[0])); xyz.append([float(f[2]), float(f[3]), float(f[4])])
    return np.array(jd), np.array(xyz)


def load_moon(files):
    """the chunks of one moon, each evenly sampled, in time order (a chunk join need not lie on the other chunk's grid)"""
    chunks = []
    for fpath in sorted(files):
        jd, xyz = parse_horizons(fpath); o = np.argsort(jd); chunks.append((jd[o], xyz[o]))
    return sorted(chunks, key=lambda c: c[0][0])


def fit_pieces(jd, xyz, seg_days, deg, t0=None, t1=None):
    """piecewise Chebyshev fits. Horizons tables are evenly spaced, so segments are defined by sample index: segment j
    holds samples j*n .. j*n + n (n steps), and every evenly sampled segment shares one design matrix (one matrix product).
    The last segment ends at the last sample and may overlap the one before (evaluation picks the latest that started).
    A segment that spans a join between two downloads (where the step is broken by less than one step) is fitted by
    least squares at its actual sample times, so there is no gap, and no extrapolation, at a join."""
    d = np.diff(jd); step = float(np.median(d)); n = max(int(round(seg_days / step)), 1)
    if n + 1 < deg + 2 or len(jd) < n + 1: return None
    first = list(range(0, len(jd) - n, n))
    if first[-1] + n < len(jd) - 1: first.append(len(jd) - 1 - n)           # overlapping last segment
    first = np.array(first); idx = first[:, None] + np.arange(n + 1)[None, :]
    broken = np.concatenate([[0], np.cumsum(np.abs(d - step) > 1e-6 * max(step, 1.0))])
    uneven = broken[first + n] - broken[first] > 0
    coef = np.empty((len(first), 3, deg + 1))
    if (~uneven).any():
        Pinv = np.linalg.pinv(C.chebvander(np.linspace(-1, 1, n + 1), deg))
        coef[~uneven] = np.einsum('dn,snk->skd', Pinv, xyz[idx[~uneven]])
    for s in np.nonzero(uneven)[0]:
        i = first[s]; a, b = jd[i], jd[i + n]; u = 2 * (jd[i:i + n + 1] - a) / (b - a) - 1
        coef[s] = np.stack([C.chebfit(u, xyz[i:i + n + 1, j], deg) for j in range(3)])
    return [(jd[i], jd[i + n], c) for i, c in zip(first, coef)]


def join_chunks(chunks):
    """one series from the downloads of one moon: time order, exact duplicates at joins removed; joins wider than
    two steps are reported, because a segment spanning them would be poorly constrained"""
    jd = np.concatenate([c[0] for c in chunks]); xyz = np.concatenate([c[1] for c in chunks])
    o = np.argsort(jd, kind='stable'); jd, xyz = jd[o], xyz[o]
    keep = np.concatenate([[True], np.diff(jd) > 1e-5]); jd, xyz = jd[keep], xyz[keep]          # repeats within 0.86 s
    step = float(np.median(np.diff(jd))); wide = np.nonzero(np.diff(jd) > 2 * step)[0]
    return jd, xyz, {'duplicates_removed': int((~keep).sum()), 'joins_wider_than_2_steps': [float(jd[i]) for i in wide]}


def evaluate(segs, t):
    t = np.atleast_1d(t); out = np.empty((len(t), 3)); starts = np.array([s[0] for s in segs])
    idx = np.clip(np.searchsorted(starts, t, side='right') - 1, 0, len(segs) - 1)
    for i in np.unique(idx):
        a, b, c = segs[i]; m = idx == i; u = 2 * (t[m] - a) / (b - a) - 1
        out[m] = np.stack([C.chebval(u, c[k]) for k in range(3)], -1)
    return out


def fit_pieces_holdout(jd, xyz, hold, seg_days, deg):
    """the same segments as fit_pieces, each fitted without its held-out samples (so the design stays shared)"""
    d = np.diff(jd); step = float(np.median(d)); n = max(int(round(seg_days / step)), 1)
    if n + 1 < deg + 2 or len(jd) < n + 1: return None
    first = list(range(0, len(jd) - n, n))
    if first[-1] + n < len(jd) - 1: first.append(len(jd) - 1 - n)
    first = np.array(first); idx = first[:, None] + np.arange(n + 1)[None, :]
    if np.abs(d - step).max() >= 1e-6 * max(step, 1.0):                     # uneven (chunk joins): one fit per segment
        segs = []
        for i in first:
            a, b = jd[i], jd[i + n]; m = (jd >= a) & (jd <= b) & ~hold
            if m.sum() < deg + 2: return None
            u = 2 * (jd[m] - a) / (b - a) - 1; segs.append((a, b, np.stack([C.chebfit(u, xyz[m, j], deg) for j in range(3)])))
        return segs
    u = np.linspace(-1, 1, n + 1)
    # held-out pattern differs between segments (every 4th sample overall): group segments by their pattern
    pat = hold[idx]; segs = [None] * len(first)
    for key in np.unique(pat, axis=0):
        rows = np.where((pat == key).all(1))[0]; keep = ~key
        if keep.sum() < deg + 2: return None
        Pinv = np.linalg.pinv(C.chebvander(u[keep], deg))
        coef = np.einsum('dn,snk->skd', Pinv, xyz[idx[rows]][:, keep])
        for r, c in zip(rows, coef): segs[r] = (jd[first[r]], jd[first[r] + n], c)
    return segs


def choose(jd, xyz, period, tol_km):
    """smallest number of stored coefficients whose error on held-out samples stays below 10% of the tolerance"""
    hold = np.zeros(len(jd), bool); hold[2::4] = True
    t0, t1 = jd[0], jd[-1]; best = None; tried = []
    for k in SEG_ORBITS:
        for deg in DEGREES:
            segs = fit_pieces_holdout(jd, xyz, hold, k * period, deg)
            if segs is None: break
            err = float(np.linalg.norm(evaluate(segs, jd[hold]) - xyz[hold], axis=1).max())
            ncoef = len(segs) * (deg + 1) * 3; tried.append((k, deg, err, ncoef))
            if err <= 0.1 * tol_km:
                if best is None or ncoef < best[3]: best = (k, deg, err, ncoef)
                break                                                       # higher degree only costs more
    return best, tried


def fit_moon(jd, xyz, period, a_km, chunks=None):
    """choose segment length and degree on the longest evenly sampled chunk, then fit the joined series with them
    (segments run across the joins between downloads, see fit_pieces)"""
    chunks = chunks or [(jd, xyz)]
    tol = TOL_FRAC * a_km; ref = max(chunks, key=lambda c: len(c[0])); best, tried = choose(ref[0], ref[1], period, tol)
    if best is None:
        lowest = min(tried, key=lambda q: q[2]) if tried else None
        return None, {'tolerance_km': tol, 'chosen': None, 'tried': tried,
                      'lowest_heldout': None if lowest is None else {'segment_orbits': lowest[0], 'degree': lowest[1],
                                                                     'heldout_max_err_km': lowest[2], 'fraction_of_tolerance': lowest[2] / tol}}
    k, deg, err, _ = best
    J, X, joins = join_chunks(chunks)
    segs = fit_pieces(J, X, k * period, deg)
    if segs is None: return None, {'tolerance_km': tol, 'chosen': None, 'note': 'data too short for the chosen form'}
    return segs, {'tolerance_km': tol, 'segment_orbits': k, 'degree': deg, 'heldout_max_err_km': err,
                  'heldout_fraction_of_tolerance': err / tol, 'chunks': len(chunks), **joins,
                  'segments': len(segs), 'coefficients': len(segs) * (deg + 1) * 3, 'float32_bytes': len(segs) * (deg + 1) * 3 * 4}


def synthetic(period, a, e, years=50.0, seed=0, per_orbit=24):
    """a perturbed orbit with apsidal and nodal precession, a slow libration in longitude and a short-period term"""
    rng = np.random.default_rng(seed)
    n = 2 * math.pi / period; wdot, Odot = 2 * math.pi / (365.25 * 3), -2 * math.pi / (365.25 * 6)
    lib_amp, lib_per = math.radians(40), 365.25 * 70.6; sp_amp = 3e-5 * a; inc = math.radians(rng.uniform(0, 5))
    def pos(t):
        lam = n * t + lib_amp * np.sin(2 * math.pi * t / lib_per); w = wdot * t; O = Odot * t
        M = lam - w; E = M + e * np.sin(M) + 0.5 * e * e * np.sin(2 * M)
        for _ in range(40): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
        x = a * (np.cos(E) - e); y = a * math.sqrt(1 - e * e) * np.sin(E)
        r = np.hypot(x, y) + sp_amp * np.cos(2 * lam); f = np.arctan2(y, x)
        u = f + w - O
        X = r * (np.cos(O) * np.cos(u) - np.sin(O) * np.sin(u) * math.cos(inc))
        Y = r * (np.sin(O) * np.cos(u) + np.cos(O) * np.sin(u) * math.cos(inc))
        Z = r * np.sin(u) * math.sin(inc)
        return np.stack([X, Y, Z], -1)
    t = np.arange(0, years * 365.25, period / per_orbit); return t + 2451544.5, pos(t), (lambda T: pos(T - 2451544.5))


def selftest():
    out = {}
    for name, P, a, e, k in (('fast inner moon (Phobos-like)', 0.3189, 9376.0, 0.0151, 24), ('Mimas-like with libration', 0.9424, 185539.0, 0.0196, 24),
                             ('Titan-like', 15.945, 1221870.0, 0.0288, 24), ('Himalia-like, P/96', 250.56, 11461000.0, 0.16, 96),
                             ('Nereid-like, P/256', 360.13, 5513818.0, 0.7507, 256)):
        jd, xyz, f = synthetic(P, a, e, per_orbit=k)
        segs, info = fit_moon(jd, xyz, P, a)
        rng = np.random.default_rng(20261203); tv = rng.uniform(jd[0], jd[-1], 200)
        err = np.linalg.norm(evaluate(segs, tv) - f(tv), axis=1) if segs else np.array([np.inf])
        out[name] = {**{k: v for k, v in info.items() if k != 'tried'}, 'validation_max_err_km': float(err.max()),
                     'validation_max_over_tol': float(err.max() / info['tolerance_km']), 'pass': bool(err.max() < info['tolerance_km'])}
    # three downloads whose grids do not line up (joins 0.4 and 0.9 of a step wide) plus one duplicated sample at a join;
    # validation epochs are drawn inside the join gaps, where a chunk-by-chunk fit would have to extrapolate
    P, a, e = 0.9424, 185539.0, 0.0196
    jd, xyz, f = synthetic(P, a, e, years=6.0, seed=3)
    st = P / 24; t1, t2 = jd[0] + 2.0 * 365.25, jd[0] + 4.0 * 365.25
    pieces = [jd[jd < t1], np.arange(jd[jd < t1][-1] + 0.4 * st, t2, st), None]
    pieces[2] = np.arange(pieces[1][-1], jd[-1], st)[1:]; pieces[2] = np.concatenate([[pieces[1][-1] + 0.9 * st], pieces[2][1:] + 0.9 * st - st])
    pieces[2] = np.concatenate([[pieces[1][-1]], pieces[2]])                      # the duplicate sample at the second join
    chunks = [(p, f(p)) for p in pieces]
    segs, info = fit_moon(None, None, P, a, chunks)
    gaps = [(pieces[0][-1], pieces[1][0]), (pieces[1][-1], pieces[2][1])]
    tv = np.concatenate([np.linspace(g0, g1, 7)[1:-1] for g0, g1 in gaps] + [np.random.default_rng(7).uniform(pieces[0][0], pieces[2][-1], 200)])
    err = np.linalg.norm(evaluate(segs, tv) - f(tv), axis=1)
    out['Mimas-like, three downloads with off-grid joins'] = {**{k: v for k, v in info.items() if k != 'tried'},
        'validation_max_err_km': float(err.max()), 'validation_max_over_tol': float(err.max() / info['tolerance_km']),
        'pass': bool(err.max() < info['tolerance_km'])}
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        print(json.dumps(selftest(), indent=1))
    elif len(sys.argv) > 3 and sys.argv[1] == 'fit':
        data, outdir = sys.argv[2], sys.argv[3]; os.makedirs(outdir, exist_ok=True)
        moons = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'moons.json')))
        groups = {}
        for fpath in glob.glob(os.path.join(data, 'horizons_fit', '*.txt')):
            m = re.match(r'(\d+)_(.+)_\d+\.txt$', os.path.basename(fpath)); groups.setdefault((m.group(1), m.group(2)), []).append(fpath)
        report = {}
        W0, W1 = 2451544.5, 2470172.5                                       # pre-registered window 2000-01-01 .. 2051-01-01 TDB
        for (nid, nm), files in sorted(groups.items()):
            good, skipped = [], {}
            for fpath in files:                                             # a Horizons error reply holds no $$SOE block
                txt = open(fpath, errors='ignore').read(4000)
                if '$$SOE' in txt or os.path.getsize(fpath) > 4000: good.append(fpath)
                else: skipped[os.path.basename(fpath)] = ' '.join(txt.split('\n', 3)[-1].split())[:200]
            chunks = load_moon(good); jd = np.concatenate([c[0] for c in chunks]); xyz = np.concatenate([c[1] for c in chunks])
            mo = next((q for q in (moons if isinstance(moons, list) else moons.get('moons', [])) if str(q.get('id')) == nid), None)
            P = float(mo['P']) if mo and 'P' in mo else float(np.median(np.diff(jd))) * 24
            a = float(mo['a']) if mo and 'a' in mo else float(np.median(np.linalg.norm(xyz, axis=1)))
            segs, info = fit_moon(jd, xyz, P, a, chunks); report[f'{nid}_{nm}'] = {k: v for k, v in info.items() if k != 'tried'}
            report[f'{nid}_{nm}'].update({'P_days': P, 'a_km': a, 'samples': int(len(jd)), 'files': len(good),
                                          'data_jd': [float(jd.min()), float(jd.max())],
                                          'window_covered': bool(jd.min() <= W0 + 1e-6 and jd.max() >= W1 - 1e-6),
                                          'skipped_files': skipped})
            if segs:
                np.savez_compressed(os.path.join(outdir, f'{nid}_{nm}.npz'), starts=np.array([s[0] for s in segs]), ends=np.array([s[1] for s in segs]),
                                    coef=np.stack([s[2] for s in segs]).astype(np.float64))
            print(nid, nm, report[f'{nid}_{nm}'], flush=True)
        json.dump(report, open(os.path.join(outdir, 'fit_report.json'), 'w'), indent=1)
    else:
        print(__doc__)
