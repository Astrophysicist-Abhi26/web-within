"""P2-MOON-FIT (task W6-02): the fitted moon ephemerides against JPL Horizons at epochs never used in the fit.

Pre-registered in science/prereg/W6-02_moons.json, amended before any comparison in W6-02_amendment_1.json.
 T0  the fit itself: which moons met the method rule (held-out error below 10% of the tolerance) and the storage.
 T1  the 264 existing epochs of horizons_validation/ (12 moons, every 5 years 2000-2040 and every 5 days around the scene).
 T2  the 200 random epochs per tier-1 moon (seed 20261203) in horizons_validation_w602/.
 Baseline: the Build 17 engine (mean elements; Astronomy Engine for the Moon and Galilean moons) on the same epochs.
Verdict (pre-registered): a moon passes if its largest error over all its validation epochs is below 5.7e-4 a.
The check is FAIL if any moon fails on any epoch available, BLOCKED while a tier-1 moon lacks a fit or its random epochs,
and PASS only when all 35 tier-1 moons are complete and pass. Positions are compared in TDB, planet-centred, J2000 ecliptic;
the page's UTC-to-TDB step is tested when the fits run in the engine."""
import importlib.util, json, pathlib, re, tempfile, urllib.parse
import numpy as np
from common import find, record, run, Blocked, REPO

TOL = 5.7e-4
TIER1 = [301, 401, 501, 502, 503, 504, 505, 506, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 65067,
         701, 702, 703, 704, 705, 712, 715, 801, 802, 805, 806, 807, 808, 901, 903]
AE_MOONS = {301, 501, 502, 503, 504}          # the engine uses Astronomy Engine for these: no fit, validated as they are
SRC = REPO / 'source' / 'solar-system' / 'moon_fit.py'


def load_fitter():
    spec = importlib.util.spec_from_file_location('moon_fit', SRC); mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)
    return mf


def read_vectors(path):
    t = path.read_text(errors='ignore')
    if '$$SOE' not in t: return None
    jd, v = [], []
    for line in t.split('$$SOE')[1].split('$$EOE')[0].strip().splitlines():
        p = [x.strip() for x in line.split(',')]
        if len(p) >= 5: jd.append(float(p[0])); v.append([float(p[2]), float(p[3]), float(p[4])])
    return np.array(jd), np.array(v)


def grids(fitdir, nid):
    """(first JD, step in days, last JD) of each fit download of one moon, read from the Horizons headers"""
    out = []
    for f in sorted(fitdir.glob(f'{nid}_*.txt')):
        head = f.open(errors='ignore').read(6000)
        m = re.search(r'Step-size\s*:\s*([\d.]+)\s*minutes', head); s = head.split('$$SOE', 1)
        if not m or len(s) < 2: continue
        t0 = float(s[1].strip().split(',')[0]); step = float(m.group(1)) / 1440.0
        out.append((t0, step))
    return out


def expected_random_epochs():
    """number of random validation epochs requested per moon, read from the download list (amendment 1 removed four)"""
    n = {}
    for line in (REPO / 'source' / 'datasets' / 'datasets.tsv').read_text().splitlines():
        f = line.split('\t')
        if len(f) > 1 and 'horizons_validation_w602/' in f[0] and 'TLIST' in f[1]:
            q = urllib.parse.unquote(f[1]); m = re.search(r"TLIST=(.*?)(&|$)", q)
            nid = int(f[0].split('/')[-1].split('_')[0]); n[nid] = n.get(nid, 0) + len(m.group(1).split())
    return n


def on_node(t, gr):
    """True where an epoch coincides (within 1 s) with a fit sample"""
    hit = np.zeros(len(t), bool)
    for t0, step in gr:
        k = np.round((t - t0) / step); hit |= (k >= 0) & (np.abs(t - (t0 + k * step)) < 1.2e-5)
    return hit


def main():
    mf = load_fitter()
    fits = find('moon_fits'); rep_file = fits / 'fit_report.json'
    if not rep_file.exists(): raise Blocked('no fit_report.json in ' + str(fits))
    rep = json.loads(rep_file.read_text())
    moons = {m['id']: m for m in json.loads(find('solar_data', 'moons.json').read_text())}
    a_of = {}
    for m in json.loads(find('solar_data', 'moons.json').read_text()): a_of.setdefault(m['id'], m['a'])   # first entry (Puck twice)
    try: fitdir = find('horizons_fit')
    except Blocked: fitdir = None
    # ---- T0: the fits
    t0 = {}
    for k, v in rep.items():
        nid = int(k.split('_')[0])
        t0[nid] = {'name': k, 'met_method_rule': v.get('segment_orbits') is not None, 'segment_orbits': v.get('segment_orbits'), 'degree': v.get('degree'),
                   'heldout_fraction_of_tolerance': v.get('heldout_fraction_of_tolerance'), 'float32_MB': v.get('float32_bytes', 0) / 1e6,
                   'data_jd': v.get('data_jd'), 'skipped_files': v.get('skipped_files', {})}
    # ---- validation epochs
    val_sets = {'T1_existing_264': [], 'T2_random_200': []}
    for f in sorted(find('horizons_val').glob('*.txt')): val_sets['T1_existing_264'].append(f)
    try: val_sets['T2_random_200'] = sorted(find('horizons_val_w602').glob('*_200random_*of8.txt'))
    except Blocked: pass
    inputs = [SRC, rep_file, REPO / 'science/prereg/W6-02_moons.json', REPO / 'science/prereg/W6-02_amendment_1.json']
    per, cases = {}, []
    for set_name, files in val_sets.items():
        for f in files:
            nid = int(f.name.split('_')[0]); r = read_vectors(f); inputs.append(f)
            if r is None: per.setdefault(nid, {}).setdefault('unreadable', []).append(f.name); continue
            jd, ref = r
            for j, x in zip(jd, ref): cases.append((set_name, nid, float(j), x))
    # ---- evaluate the fits
    out = {}
    for nid in sorted({c[1] for c in cases}):
        cs = [c for c in cases if c[1] == nid]; tol = TOL * a_of[nid]
        row = {'name': moons[nid]['name'], 'tolerance_km': tol}
        npz = next(iter(sorted(fits.glob(f'{nid}_*.npz'))), None)
        if nid in AE_MOONS and npz is None:
            row['fit'] = 'none (Astronomy Engine in the engine; compared in the baseline below)'
        elif npz is None:
            row['fit'] = 'none yet (' + ('method rule not met, new data requested' if nid in t0 and not t0[nid]['met_method_rule'] else 'no fit') + ')'
        else:
            z = np.load(npz); segs = list(zip(z['starts'], z['ends'], z['coef'])); inputs.append(npz)
            for set_name in val_sets:
                c2 = [c for c in cs if c[0] == set_name]
                if not c2: continue
                t = np.array([c[2] for c in c2]); ref = np.array([c[3] for c in c2])
                inside = (t >= z['starts'][0]) & (t <= z['ends'].max())
                err = np.linalg.norm(mf.evaluate(segs, t[inside]) - ref[inside], axis=1)
                node = on_node(t[inside], grids(fitdir, nid)) if fitdir else np.zeros(inside.sum(), bool)
                worst = int(np.argmax(err)) if len(err) else None
                row[set_name] = {'n': int(len(t)), 'n_inside_fit_span': int(inside.sum()),
                                 'n_on_fit_nodes': int(node.sum()),
                                 'max_km': float(err.max()) if len(err) else None, 'median_km': float(np.median(err)) if len(err) else None,
                                 'p95_km': float(np.percentile(err, 95)) if len(err) else None,
                                 'max_over_tol': float(err.max() / tol) if len(err) else None,
                                 'max_over_tol_off_nodes': float(err[~node].max() / tol) if (~node).any() else None,
                                 'worst_jd': float(t[inside][worst]) if worst is not None else None,
                                 'pass': bool(err.max() < tol) if len(err) else None}
        out[nid] = row
    # ---- baseline: the Build 17 engine on the same epochs
    base = {}
    try:
        spec = importlib.util.spec_from_file_location('moon_engine', REPO / 'science/checks/moon_engine.py')
        md = importlib.util.module_from_spec(spec); spec.loader.exec_module(md)
        tmp = pathlib.Path(tempfile.mkdtemp()); core_file, rot = md.node_core(tmp); inputs += [core_file, rot]
        rows = md.compare([(c[1], c[2]) for c in cases], [list(c[3]) for c in cases], tmp, None)
        for c, r in zip(cases, rows):
            b = base.setdefault(c[1], {}).setdefault(c[0], []); b.append(r['err_km'])
        base = {nid: {s: {'n': len(e), 'max_km': float(max(e)), 'median_km': float(np.median(e)), 'max_over_tol': float(max(e) / (TOL * a_of[nid])),
                          'pass': bool(max(e) < TOL * a_of[nid])} for s, e in d.items()} for nid, d in base.items()}
        for nid in base:
            if nid in AE_MOONS: out[nid]['astronomy_engine'] = base[nid]
    except Exception as e:                                                  # the baseline needs Node and the engine source
        base = {'error': str(e)[:300]}
    # ---- diagnostic (INFO, no verdict): amendment A3 says a planet-centred vector carries the planet's reflex motion about
    # its barycentre. For S/2004 S 31 (9-day step) the fit cannot follow Saturn's 15.95-day wobble due to Titan, so its
    # residuals should be close to (GM_Titan / GM_Saturn) x r_Titan(t), taken from the Titan fit.
    reflex = {}
    try:
        zs = {n: np.load(next(iter(sorted(fits.glob(f'{n}_*.npz'))))) for n in (65067, 606)}
        S31, TI = (list(zip(zs[n]['starts'], zs[n]['ends'], zs[n]['coef'])) for n in (65067, 606))
        q = 8978.14 / 37931206.0                                            # GM_Titan / GM_Saturn (km^3 s^-2, JPL)
        for set_name in val_sets:
            c2 = [c for c in cases if c[1] == 65067 and c[0] == set_name]
            if not c2: continue
            t = np.array([c[2] for c in c2]); res = np.array([c[3] for c in c2]) - mf.evaluate(S31, t); pred = q * mf.evaluate(TI, t)
            reflex[set_name] = {'n': len(t), 'rms_residual_km': float(np.sqrt((res ** 2).sum(1).mean())),
                                'rms_after_removing_titan_reflex_km': float(np.sqrt(((res - pred) ** 2).sum(1).mean())),
                                'correlation': float(np.sum(res * pred) / np.sqrt(np.sum(res ** 2) * np.sum(pred ** 2)))}
    except (StopIteration, KeyError, FileNotFoundError):
        reflex = {'note': 'needs the Titan and S/2004 S 31 fits'}
    # ---- verdict
    failed = [out[n]['name'] for n in out for s in val_sets if isinstance(out[n].get(s), dict) and out[n][s]['pass'] is False]
    # Astronomy Engine decides a moon's verdict only while that moon has no fit (amendment 2 moves the Galilean moons to fits)
    ae_method = {n for n in AE_MOONS if not any(fits.glob(f'{n}_*.npz'))}
    failed += [out[n]['name'] + ' (Astronomy Engine)' for n in out if n in ae_method and any(not v['pass'] for v in out[n].get('astronomy_engine', {}).values())]
    have_fit = {n for n in TIER1 if n in ae_method or (n in t0 and t0[n]['met_method_rule'])}
    expect = expected_random_epochs(); got = {}
    for c in cases:
        if c[0] == 'T2_random_200': got[c[1]] = got.get(c[1], 0) + 1
    for n in out: out[n]['T2_epochs_present_of_requested'] = [got.get(n, 0), expect.get(n, 0)]
    have_t2 = {n for n in TIER1 if expect.get(n, 0) > 0 and got.get(n, 0) == expect.get(n, 0)}
    missing_fit = [n for n in TIER1 if n not in have_fit]; missing_t2 = [n for n in TIER1 if n not in have_t2]
    tested = [n for n in out if any(isinstance(out[n].get(s), dict) for s in val_sets)]
    verdict = 'FAIL' if failed else ('BLOCKED' if (missing_fit or missing_t2) else 'PASS')
    t1 = [out[n]['T1_existing_264'] for n in out if isinstance(out[n].get('T1_existing_264'), dict)]
    worst = max(((out[n]['name'], out[n][s]['max_over_tol']) for n in out for s in val_sets if isinstance(out[n].get(s), dict)), key=lambda q: q[1], default=None)
    # counts come from the fit report and the comparisons themselves (the run of 2026-12-03T14:08:56Z printed a fixed
    # "/30" left from before amendment 2; its numbers were right, its summary miscounted the fits)
    n_rule = sum(1 for v in t0.values() if v['met_method_rule'])
    t2 = [out[n]['T2_random_200'] for n in out if isinstance(out[n].get('T2_random_200'), dict)]
    ae_used = [f"{out[n]['name']} at {100 * max(v['max_over_tol'] for v in out[n]['astronomy_engine'].values()):.2f}% of its tolerance"
               for n in sorted(ae_method) if n in out and out[n].get('astronomy_engine')]
    summary = (f"{n_rule}/{len(t0)} fitted moons met the method rule; {len(t2)} fitted moons compared on {sum(v['n_inside_fit_span'] for v in t2)} random epochs "
               f"and {len(t1)} on {sum(v['n_inside_fit_span'] for v in t1)} existing epochs" +
               (f", worst {worst[0]} at {100 * worst[1]:.2f}% of its tolerance" if worst else '') +
               (f"; on Astronomy Engine: {', '.join(ae_used)}" if ae_used else '') +
               (f"; failed: {', '.join(failed)}" if failed else '; none failed') +
               (f". Still missing: fits for {len(missing_fit)} moons, random epochs for {len(missing_t2)}" if verdict == 'BLOCKED' else ''))
    record('P2-MOON-FIT', ['W6-02'], verdict, summary,
           {'T0_fits': t0, 'per_moon': out, 'baseline_build17': base, 'reflex_diagnostic_S2004_S31': reflex, 'missing_fit': missing_fit, 'missing_random_epochs': missing_t2,
            'storage_float32_MB_total': sum(v['float32_MB'] for v in t0.values())},
           inputs=inputs, tolerance='per moon: largest error over its validation epochs below 5.7e-4 a (prereg/W6-02_moons.json)',
           limitations=['Compared in TDB; the page clock is UTC, so the UTC-to-TDB step is tested only when the fits run in the engine.',
                        'Horizons is both the fit source and the reference: this measures how faithfully the fits reproduce JPL\'s ephemeris, not JPL\'s own accuracy.',
                        'Storage is far above what a web page can load at once; the compact form for the engine must be validated on the same epochs.'])


run('P2-MOON-FIT', ['W6-02'], main)
