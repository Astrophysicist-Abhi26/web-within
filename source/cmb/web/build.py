"""Assemble the CMB module page (FEAT-01, redone after D16): page.html + the tile index + Planck's colour table + the
physics-and-tests text from the latest evidence. -> OUT/index.html, OUT/data/ (masks) and OUT/data/t/ (the tiles, from
build_tiles.py's output). Usage: python3 build.py [OUT] [--tiles DIR] [--site 'Build N'] [--no-tiles]"""
import glob, json, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
EV = REPO / 'science' / 'evidence'


def latest(check):
    fs = sorted(glob.glob(str(EV / check / '*_research.json')))
    return json.load(open(fs[-1])) if fs else None


def verdict_html(v):
    cls = {'PASS': 'pass', 'FAIL': 'fail'}.get(v, 'blk')
    return f'<span class="{cls}">{v}</span>'


def info():
    dp, mp, rp = latest('P2-CMB-DIPOLE'), latest('P2-CMB-MAP'), latest('P2-CMB-REDO')
    d1 = dp['results']['D1_frames'] if dp else None; d2 = dp['results']['D2_motion'] if dp else None
    m3 = mp['results'].get('M3_spectrum') if mp else None
    r = rp['results'] if rp else {}
    h = []
    h.append('<h3>What you see</h3><p>The cosmic microwave background over our whole sky, as the Planck satellite measured it (2018 release, the SMICA map, which removes the Galaxy’s own microwave light as well as it can). Its mean temperature is 2.72548 K (Fixsen 2009); the colours are the departures from that mean, a few hundred millionths of a kelvin, in Planck’s own colour scale. Label: <b>observed</b>.</p>')
    h.append('<h3>Two Planck maps</h3><p><b>Planck’s inpainted map</b> (shown first) is the one Planck’s team released for pictures like this: where the Galaxy’s band and bright point sources make the measurement unreliable (1.5% of the sky; “Show what Planck filled” marks it), the map is filled with a statistical estimate consistent with its surroundings, and its finest details, below about 10 arcminutes, are slightly smoother than in the measured map. <b>As measured</b> shows the measured map itself, at Planck’s full resolution (pixels 1.7 arcminutes across, a 5-arcminute beam), with the Galaxy’s leftovers along the plane. The two are the same at all scales larger than about half a degree; this page never mixes them.</p>')
    h.append('<h3>Resolution</h3><p>The map is cut into pieces of 256 × 256 pixels at three resolutions (6.9′, 3.4′ and 1.7′); the page loads the sharper pieces only where you look and as close as you zoom, so the sky never turns into blocks (the read-out says which resolution you are seeing).</p>')
    h.append('<p><b>Our motion (dipole).</b> Planck’s maps have the dipole removed. Switched on, it is added back from its measured amplitude and direction: 3,362.08 ± 0.99 µK toward Galactic (l, b) = (264.021°, 48.253°) (Planck 2018 I), the Doppler imprint of the Sun moving at ' + f'{299792.458 * 3362.08e-6 / 2.72548:.1f}' + ' km/s relative to the CMB. <b>Hide the Galaxy</b> greys out the 16% of the sky outside Planck’s confidence mask.</p>')
    h.append('<h3>Last scattering</h3><p>The light left the plasma at redshift 1,090. That surface is now 13.87 billion parsecs away (comoving: r<sub>*</sub>/θ<sub>*</sub> = 144.43 Mpc / 0.0104109, Planck 2018 VI), about 19 times the size of World 1’s simulated universe (742 Mpc), drawn to scale at the centre. The map on the shell is our sky: World 1 is a simulated universe that would have its own. Label: <b>modelled</b>.</p>')
    h.append('<h3>Tests</h3>')
    if 'R1_tiles' in r: h.append(f'<p>{verdict_html("PASS" if r["R1_pass"] else "FAIL")} <b>Every piece of the map</b> (P2-CMB-REDO, R1): each of the map’s pieces, at every resolution and in both versions, equals Planck’s map averaged the same way to within 0.05 µK.</p>')
    if 'R3_source' in r and not r.get('R3_pass', True): h.append('<p><span class="fail">FAIL</span> <b>R3</b>, then fixed: the first plan assumed Planck’s inpainted map differs from the measured one only where it was filled. It differs everywhere at the finest scales, so each map is now shipped whole and never mixed (FEAT-01, amendment 4).</p>')
    if d1: h.append(f'<p>{verdict_html("PASS" if d1["pass"] else "FAIL")} <b>Frames</b> (P2-CMB-DIPOLE, D1): the link between World 2’s supergalactic frame and the Galaxy’s agrees with the official definitions to better than 0.0001° (limit 0.1°).</p>')
    if d2: h.append(f'<p>{verdict_html("PASS" if d2["pass"] else "FAIL")} <b>Our motion</b> (P2-CMB-DIPOLE, D2, not blind): the Cosmicflows-4 flow at our position plus our motion in the Local Group and the Sun’s orbit predict {d2["|v_pred|"]:.0f} km/s, {d2["angle_pred_planck_deg"]:.0f}° from Planck’s {d2["|v_planck|"]:.0f} km/s (χ² {d2["chi2"]:.1f}, limit 7.81). Most of the miss, about 300 km/s, points to the supergalactic south pole, close to the Local Sheet’s motion away from the Local Void (Tully et al. 2008): a hypothesis, to be tested.</p>')
    if m3 and 'R_b' in m3: h.append(f'<p>{verdict_html(m3["verdict"])} <b>Power spectrum</b> (P2-CMB-MAP, M3): the measured map averaged to 6.9′ pixels keeps the full-resolution map’s angular power spectrum, each with its pixel smoothing taken out, to within {100 * m3["max_abs_dev"]:.2f}% in all 34 bands from multipole 2 to 341 (limit 2%).</p>')
    if 'R2_m' in r:
        h.append(f'<p>{verdict_html("PASS" if r["R2_m"]["pass"] and r["R2_i"]["pass"] else "FAIL")} <b>What the page reads</b> (R2): at 2,000 random pixel centres of each map, the value this page reads back off its graphics card equals Planck’s to within {max(r["R2_m"]["max_abs_diff_uK"], r["R2_i"]["max_abs_diff_uK"]):.2f} µK (limit 0.1 µK). Getting there took three failed runs, kept on record: the page’s own loading competed with the test, the graphics card’s arctangent was up to a pixel off at full resolution (now computed to single precision), and pixel centres on a piece’s edge could round into the neighbouring piece.</p>')
        h.append(f'<p>{verdict_html("PASS" if r["R4"]["pass"] else "FAIL")} <b>Colours</b> (R4): the page’s colour table is Planck’s, entry by entry, and −300 and +300 µK get its first and last colours exactly.</p>')
        h.append(f'<p>{verdict_html("PASS" if r["M2_again_m"]["pass"] and r["M2_again_i"]["pass"] else "FAIL")} <b>Orientation</b> (M2, again): with our motion added, a dipole fitted to what this page draws over the whole sky points {r["M2_again_m"]["angle_to_planck_deg"]:.3f}° (measured map) and {r["M2_again_i"]["angle_to_planck_deg"]:.3f}° (inpainted) from Planck’s direction, with its amplitude within {100 * max(abs(r["M2_again_m"]["amplitude_rel_dev"]), abs(r["M2_again_i"]["amplitude_rel_dev"])):.3f}% (limits 1° and 1%).</p>')
    else:
        h.append('<p><span class="blk">TO RUN</span> on this build: the page’s own read-back of the pieces (R2), its colour table (R4) and the dipole fitted to what it draws (M2 again).</p>')
    h.append('<h3>Credits</h3><p>Based on observations obtained with Planck (www.esa.int/Planck), an ESA science mission with instruments and contributions directly funded by ESA Member States, NASA, and Canada. Maps: Planck Collaboration 2020, A&amp;A 641, A4 (component separation), from the Planck Legacy Archive. Colour scale: the Planck style guide’s table for CMB maps (Planck_Parchment_RGB.txt). HEALPix scheme: Górski et al. 2005 (ApJ 622, 759), implemented here in numpy and GLSL and tested (science/checks/cmb_map.py, cmb_redo.py). Tests fixed beforehand in science/prereg/FEAT-01_cmb.json. AI assistance: built with Claude.</p>')
    return 'const CMB_INFO = ' + json.dumps(''.join(h)) + ';'


if __name__ == '__main__':
    args = sys.argv[1:]; tag = None; tiles = pathlib.Path('/home/claude/cmb_tiles'); copy_tiles = True
    if '--site' in args: i = args.index('--site'); tag = args[i + 1]; del args[i:i + 2]
    if '--tiles' in args: i = args.index('--tiles'); tiles = pathlib.Path(args[i + 1]); del args[i:i + 2]
    if '--no-tiles' in args: args.remove('--no-tiles'); copy_tiles = False
    out = pathlib.Path(args[0] if args else HERE / 'out'); (out / 'data').mkdir(parents=True, exist_ok=True)
    idx = json.loads((tiles / 't' / 'index.json').read_text())
    lut = [[int(v) for v in line.split()] for line in (HERE / 'data' / 'Planck_Parchment_RGB.txt').read_text().split('\n') if line.strip()]
    assert len(lut) == 256
    meta = {'tiles': {k: idx[k] for k in ('encoding', 'tile', 'border', 'sheet', 'levels', 'versions')}, 'lut': lut,
            'files': {'mask': 'smica_tmask_n512.png', 'fill': 'smica_tmaskinp_n1024.png'}}
    page = (HERE / 'page.html').read_text()
    page = page.replace('/*__CMB_META__*/', 'const CMB_META = ' + json.dumps(meta) + ';')
    page = page.replace('/*__CMB_INFO__*/', info())
    if tag: page = page.replace('<span class="tag">Research build · not reviewed</span>', f'<span class="tag">{tag}</span>').replace('<title>The cosmic microwave background · research build</title>', '<title>The cosmic microwave background · The Web Within II</title>')
    (out / 'index.html').write_text(page)
    for f in meta['files'].values(): shutil.copy(HERE / 'data' / f, out / 'data' / f)
    if copy_tiles:
        if (out / 'data' / 't').exists(): shutil.rmtree(out / 'data' / 't')
        shutil.copytree(tiles / 't', out / 'data' / 't', ignore=shutil.ignore_patterns('index.json'))
    print(out / 'index.html', len(page) // 1024, 'kB')
