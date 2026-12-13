"""Assemble the Sgr A* module page: page.html + kerr_glsl.js + the numbers of the latest reference runs.
-> out/index.html (single file). Usage: python3 build.py [out_dir]"""
import glob, json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
EV = REPO / 'science' / 'evidence'


def latest(check):
    fs = sorted(glob.glob(str(EV / check / '*_research.json')))
    return json.load(open(fs[-1])) if fs else None


def reference():
    k, e, g = latest('P2-BH-KERR'), latest('P2-BH-EHT'), latest('P2-BH-GPU')
    r = e['results']
    oth = r['E1']['other_estimators_INFO']
    blur = [r['E1']['diameter_uas'], oth['centre_fixed_at_hole_uas'], oth['mring_fit_diameter_uas']]
    ref = {'n0': r['n0_cm3'], 'flux230': r['flux_Jy_86_230_345'][1], 'k1': k['results']['K1']['worst_rel_dev'],
           'k2': max(k['results']['K2']['first_crossing_max_rel_diff'], k['results']['K2']['second_crossing_max_rel_diff']),
           'ring_unbl': r['unblurred_ring_diameter_uas'], 'ring_blur_lo': min(blur), 'ring_blur_hi': max(blur), 'gpu': None}
    sk = latest('P2-BH-SUBK')
    if sk:
        rs = sk['results']
        ref.update({'n0_subk': rs['n0_cm3'], 'flux230_subk': rs['flux_Jy_86_230_345'][1], 'ring_subk': rs['E1']['mring_diameter_uas'],
                    'm_subk': rs['E1']['asymmetry_m_INFO'], 'pass_subk': bool(rs['E1']['pass']), 'm_kepler': e['results']['E1']['other_estimators_INFO']['mring_params']['m']})
    if g:
        gr = g['results']
        ref['gpu'] = (('<span class="pass">PASS</span> ' if g['verdict'] == 'PASS' else '<span class="fail">FAIL</span> ') +
                      f"ring {gr['ring_rel_diff']*100:.2f}% , flux {gr['flux_rel_diff']*100:.2f}%, correlation {gr['ncc']:.4f}")
    return ref


def for_site(page, tag):
    """The page as published on the site (Build 18 on): its build's tag instead of 'research build', a way back to The Web
    Within, and the site's icons. Everything else, the physics and the tests included, is byte for byte the research page."""
    reps = [('<title>Sgr A* · research build</title>', '<title>Sgr A* · The Web Within II</title>\n'
             '<link rel="icon" type="image/png" sizes="32x32" href="../icons/favicon-32.png"><link rel="apple-touch-icon" href="../icons/apple-touch-icon.png">'),
            ('<span class="tag">Research build · not reviewed</span></h1>',
             f'<span class="tag">{tag}</span></h1>\n  <p class="home"><a href="../">← The Web Within</a> · the black hole of World 4, on its own</p>'),
            ('  #hud p { margin: 4px 0;', '  #hud .home a { pointer-events: auto; color: var(--acc); text-decoration: none; }\n  #hud p { margin: 4px 0;'),
            ('science/evidence (P2-BH-KERR, P2-BH-EHT, P2-BH-SUBK, P2-BH-GPU) on the research branch',
             'science/evidence (P2-BH-KERR, P2-BH-EHT, P2-BH-SUBK, P2-BH-GPU) in the repository')]
    for a, b in reps:
        if page.count(a) != 1: raise SystemExit(f'site build: expected the text once, found {page.count(a)}: {a[:60]}')
        page = page.replace(a, b)
    return page


if __name__ == '__main__':
    # python3 build.py [out_dir] [--site 'Build 18']   (--site: the version published on GitHub Pages under sgr-a/)
    args = sys.argv[1:]; tag = None
    if '--site' in args:
        i = args.index('--site'); tag = args[i + 1]; del args[i:i + 2]
    sys.argv = sys.argv[:1] + args
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / 'out')
    out.mkdir(parents=True, exist_ok=True)
    page = (HERE / 'page.html').read_text()
    glsl = (HERE / 'kerr_glsl.js').read_text()
    cie = [r for r in json.load(open(HERE.parent / 'cie1931_2deg.json')) if 380 <= r[0] <= 780 and r[0] % 10 == 0]   # W4-07 colours
    page = page.replace('/*__KERR_GLSL__*/', glsl).replace('/*__REFERENCE__*/', 'const SGRA_REF = ' + json.dumps(reference()) + ';')
    page = page.replace('/*__CMF10__*/', 'const CMF10 = ' + json.dumps([r[1:] for r in cie]) + ';')
    if tag: page = for_site(page, tag)
    (out / 'index.html').write_text(page)
    print(out / 'index.html', len(page) // 1024, 'kB', json.dumps(reference()))
