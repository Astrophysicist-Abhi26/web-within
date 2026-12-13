"""Assemble the CMB module page (FEAT-01, redone after D16): page.html + the tile index (temperature and band versions)
+ Planck's colour table + the polarization layer's data + Planck's spectra (data/planck) and the page's own spectrum
+ the physics-and-tests text from the evidence. -> OUT/index.html, OUT/data/ (masks) and OUT/data/t/ (the tiles, from
build_tiles.py's output). Usage: python3 build.py [OUT] [--tiles DIR] [--site 'Build N'] [--no-tiles]"""
import glob, json, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
EV = REPO / 'science' / 'evidence'


def latest(check):
    fs = sorted(glob.glob(str(EV / check / '*_research.json')))
    return json.load(open(fs[-1])) if fs else None


def latest_with(check, key):
    """the newest record of a check whose results hold key (as a result, not 'not run in this part')"""
    for f in sorted(glob.glob(str(EV / check / '*_research.json')), reverse=True):
        r = json.load(open(f)); v = r['results'].get(key)
        if isinstance(v, dict): return r
    return None


def verdict_html(v):
    cls = {'PASS': 'pass', 'FAIL': 'fail'}.get(v, 'blk')
    return f'<span class="{cls}">{v}</span>'


PF = lambda b: verdict_html('PASS' if b else 'FAIL')


def spectra(tiles):
    """Planck's released spectra as the panel draws them (amendment 7, R9) and the page's own spectrum"""
    D = HERE / 'data' / 'planck'; out = {}
    files = {'TT': ('COM_PowerSpect_CMB-TT-full_R3.01.txt', 'COM_PowerSpect_CMB-TT-binned_R3.01.txt', 2500),
             'TE': ('COM_PowerSpect_CMB-TE-full_R3.01.txt', 'COM_PowerSpect_CMB-TE-binned_R3.02.txt', 2000),
             'EE': ('COM_PowerSpect_CMB-EE-full_R3.01.txt', 'COM_PowerSpect_CMB-EE-binned_R3.02.txt', 2000)}
    import numpy as np
    th = np.loadtxt(D / 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt')
    for k, (full, binned, lmax) in files.items():
        f = np.loadtxt(D / full); b = np.loadtxt(D / binned); lo = f[(f[:, 0] >= 2) & (f[:, 0] <= 29)]
        col = {'TT': 1, 'TE': 2, 'EE': 3}[k]; m = th[th[:, 0] <= lmax]
        out[k] = {'low': {'l': lo[:, 0].tolist(), 'D': lo[:, 1].tolist(), 'lo': lo[:, 2].tolist(), 'hi': lo[:, 3].tolist()},
                  'bin': {'l': b[:, 0].tolist(), 'D': b[:, 1].tolist(), 'lo': b[:, 2].tolist(), 'hi': b[:, 3].tolist(), 'fit': b[:, 4].tolist()},
                  'model': {'l': m[:, 0].tolist(), 'D': m[:, col].tolist()}, 'files': [full, binned, 'COM_PowerSpect_CMB-base-plikHM-TTTEEE-lowl-lowE-lensing-minimum-theory_R3.01.txt']}
    ps = tiles / 'page_spectrum.json'
    if ps.exists():
        j = json.loads(ps.read_text()); out['page'] = {'l': j['l'], 'D': j['D_uK2']}
    return 'const CMB_SPECTRA = ' + json.dumps(out) + ';'


def info():
    C = 'P2-CMB-REDO'
    dp, mp = latest('P2-CMB-DIPOLE'), latest('P2-CMB-MAP')
    d1 = dp['results']['D1_frames'] if dp else None; d2 = dp['results']['D2_motion'] if dp else None
    m3 = mp['results'].get('M3_spectrum') if mp else None
    g = lambda key: (latest_with(C, key) or {'results': {}})['results']
    h = []
    h.append('<h3>What you see</h3><p>The cosmic microwave background over our whole sky, as the Planck satellite measured it (2018 release, the SMICA map, which removes the Galaxy’s own microwave light as well as it can). Its mean temperature is 2.72548 K (Fixsen 2009); the colours are the departures from that mean, a few hundred millionths of a kelvin, in Planck’s own colour scale. Label: <b>observed</b>.</p>')
    h.append('<h3>Two Planck maps</h3><p><b>Planck’s inpainted map</b> (shown first) is the one Planck’s team released for pictures like this: where the Galaxy’s band and bright point sources make the measurement unreliable (1.5% of the sky; “Show what Planck filled” marks it), the map is filled with a statistical estimate consistent with its surroundings, and its finest details, below about 10 arcminutes, are slightly smoother than in the measured map. <b>As measured</b> shows the measured map itself, at Planck’s full resolution (pixels 1.7 arcminutes across, a 5-arcminute beam), with the Galaxy’s leftovers along the plane. The two are the same at all scales larger than about half a degree; this page never mixes them.</p>')
    h.append('<h3>Resolution</h3><p>The map is cut into pieces of 256 × 256 pixels at three resolutions (6.9′, 3.4′ and 1.7′); the page loads the sharper pieces only where you look and as close as you zoom, so the sky never turns into blocks (the read-out says which resolution you are seeing).</p>')
    h.append('<p><b>Our motion (dipole).</b> Planck’s maps have the dipole removed. Switched on, it is added back from its measured amplitude and direction: 3,362.08 ± 0.99 µK toward Galactic (l, b) = (264.021°, 48.253°) (Planck 2018 I), the Doppler imprint of the Sun moving at ' + f'{299792.458 * 3362.08e-6 / 2.72548:.1f}' + ' km/s relative to the CMB. <b>Hide the Galaxy</b> greys out the 16% of the sky outside Planck’s confidence mask.</p>')
    h.append('<h3>Polarization</h3><p>The light from last scattering is also slightly polarized: where the plasma saw more light coming from one direction than another, the scattered light came out with a preferred direction of vibration. <b>Polarization (5°)</b> draws that direction as streaks, the way Planck’s team pictured it in 2015: Planck’s inpainted Stokes Q and U (SMICA 2018), smoothed to 5°, over the temperature smoothed to the same 5°. The streaks’ direction and strength are the data (<b>observed</b>); their fine grain is drawn noise (<b>illustrative</b>), a line-integral convolution (Cabral &amp; Leedom 1993). At 5° the polarization is about 0.4 µK: a hundred times fainter than the temperature’s spots. Planck filled 4% of the sky in the polarization maps; “Show what Planck filled” marks it.</p>')
    h.append('<h3>The power spectra</h3><p>The plot above is how cosmologists read this map: how much the temperature varies on each angular scale. A multipole l corresponds to features about 180°/l across. The peaks are sound waves in the plasma before it released this light: the first (l ≈ 220, about 0.8°) is the sound horizon seen across the sky; the following peaks record how the waves rebounded and how heavily baryons and dark matter weighed on them. Blue: Planck 2018’s measured points with their errors; grey line: the best-fitting ΛCDM model (Planck 2018 VI); dashed orange (TT): the spectrum of this page’s own map, measured here and only approximate (one full-sky estimate with noise and foreground leftovers; above l ≈ 1200 it falls below Planck’s because the inpainted map is smoother there). TE and EE are the polarization spectra. The six shaded bands can be seen on the sky: each keeps only one range of l.</p>')
    h.append('<h3>Last scattering</h3><p>The light left the plasma at redshift 1,090. That surface is now 13.87 billion parsecs away (comoving: r<sub>*</sub>/θ<sub>*</sub> = 144.43 Mpc / 0.0104109, Planck 2018 VI), about 19 times the size of World 1’s simulated universe (742 Mpc), drawn to scale at the centre. The map on the shell is our sky: World 1 is a simulated universe that would have its own. Label: <b>modelled</b>.</p>')
    fin = g('all'); fails = [k for k, v in fin.get('all', {}).items() if not v] if fin else []
    h.append('<h3>Tests</h3><p>Every test was fixed in advance (science/prereg/FEAT-01_cmb.json, amendments 1–8); failures stay on record.' + (f' On this build {len(fin["all"]) - len(fails)} of {len(fin["all"])} pass; ' + ', '.join(fails) + ' fails (below).' if fin else '') + '</p>')
    r = g('R1_tiles')
    if r: h.append(f'<p>{PF(r["R1_pass"])} <b>Every piece of the map</b> (P2-CMB-REDO, R1): each of the map’s pieces, at every resolution and in both versions, equals Planck’s map averaged the same way to within 0.05 µK.</p>')
    if latest_with(C, 'R3_source'): h.append('<p><span class="fail">FAIL</span> <b>R3</b>, then fixed: the first plan assumed Planck’s inpainted map differs from the measured one only where it was filled. It differs everywhere at the finest scales, so each map is now shipped whole and never mixed (FEAT-01, amendment 4).</p>')
    if d1: h.append(f'<p>{PF(d1["pass"])} <b>Frames</b> (P2-CMB-DIPOLE, D1): the link between World 2’s supergalactic frame and the Galaxy’s agrees with the official definitions to better than 0.0001° (limit 0.1°).</p>')
    if d2: h.append(f'<p>{PF(d2["pass"])} <b>Our motion</b> (P2-CMB-DIPOLE, D2, not blind): the Cosmicflows-4 flow at our position plus our motion in the Local Group and the Sun’s orbit predict {d2["|v_pred|"]:.0f} km/s, {d2["angle_pred_planck_deg"]:.0f}° from Planck’s {d2["|v_planck|"]:.0f} km/s (χ² {d2["chi2"]:.1f}, limit 7.81). Most of the miss, about 300 km/s, points to the supergalactic south pole, close to the Local Sheet’s motion away from the Local Void (Tully et al. 2008): a hypothesis, to be tested.</p>')
    if m3 and 'R_b' in m3: h.append(f'<p>{verdict_html(m3["verdict"])} <b>Power spectrum</b> (P2-CMB-MAP, M3): the measured map averaged to 6.9′ pixels keeps the full-resolution map’s angular power spectrum, each with its pixel smoothing taken out, to within {100 * m3["max_abs_dev"]:.2f}% in all 34 bands from multipole 2 to 341 (limit 2%).</p>')
    r = g('R2_m')
    if r:
        h.append(f'<p>{PF(r["R2_m"]["pass"] and r["R2_i"]["pass"])} <b>What the page reads</b> (R2): at 2,000 random pixel centres of each map, the value this page reads back off its graphics card equals Planck’s to within {max(r["R2_m"]["max_abs_diff_uK"], r["R2_i"]["max_abs_diff_uK"]):.2f} µK (limit 0.1 µK). Getting there took three failed runs, kept on record: the page’s own loading competed with the test, the graphics card’s arctangent was up to a pixel off at full resolution (now computed to single precision), and pixel centres on a piece’s edge could round into the neighbouring piece.</p>')
        h.append(f'<p>{PF(r["R4"]["pass"])} <b>Colours</b> (R4): the page’s colour table is Planck’s, entry by entry, and −300 and +300 µK get its first and last colours exactly.</p>')
        h.append(f'<p>{PF(r["M2_again_m"]["pass"] and r["M2_again_i"]["pass"])} <b>Orientation</b> (M2, again): with our motion added, a dipole fitted to what this page draws over the whole sky points {r["M2_again_m"]["angle_to_planck_deg"]:.3f}° (measured map) and {r["M2_again_i"]["angle_to_planck_deg"]:.3f}° (inpainted) from Planck’s direction, with its amplitude within {100 * max(abs(r["M2_again_m"]["amplitude_rel_dev"]), abs(r["M2_again_i"]["amplitude_rel_dev"])):.3f}% (limits 1° and 1%).</p>')
    r = g('R5a')
    if r:
        h.append(f'<p>{PF(r["R5a"]["pass"] and r["R5b"]["pass"])} <b>Polarization transform</b> (R5a, R5b): this page’s own spin-2 spherical-harmonic code reproduces hand-derived spin-weighted harmonics to {max(r["R5a"]["spin_harmonics_l2_max_abs_dev"].values()):.0e} and recovers random E and B skies’ spectra to {max(max(x.values()) for x in r["R5b"]["per_nside"].values()):.0e} (limits 1e-12 and 0.2%).</p>')
        c5 = r['R5c']
        h.append(f'<p><span class="fail">FAIL</span> <b>R5c</b>, first run: on Planck’s measured maps the temperature–E-mode cross-spectrum matches Planck’s best fit (correlation {c5["r_TE"]:.4f}, amplitude {c5["amplitude_TE"]:.3f}), but the temperature–B-mode spectrum, expected to be noise, followed it at {c5["r_TB_vs_TE_model"]:.2f} (limit 0.3), at 2% of its size. The test had assumed noise would dominate; with Planck’s low noise, the leakage of E into B through the mask’s edges and holes dominates. Amendment 8 replaced the criterion by a comparison with simulations of that leakage, after the failure was seen.</p>')
    r = g('R5c_again')
    if r:
        c = r['R5c_again']; ang = c['implied_angle_deg_if_rest_is_rotation']
        h.append(f'<p>{PF(c["pass"])} <b>R5c again</b> (amendment 8): the data’s temperature–B amplitude is {c["data"]["A_TB"]:+.4f} of the TE model; the mask’s leakage, measured with the same code on three simulated skies without B, is only {c["A_leak"]:+.4f}. The difference, {c["A_TB_data_minus_leak"]:+.4f}, is beyond the limit (±0.017, what a 0.5° offset in Planck’s polarization angle would give), so the test fails again, and the mask is ruled out: the TB is in Planck’s maps. A rotation of the maps’ polarization angle by about {abs(ang):.1f}° would produce it; Planck’s own measurement of its combined angle miscalibration and birefringence is 0.31° ± 0.05° (statistical) ± 0.28° (systematic) (Planck intermediate results XLIX, 2016), and Minami &amp; Komatsu (2020) found a cosmic birefringence of 0.35° ± 0.14°. Ours comes from one map with no error bar and no foreground correction: a hint, not a measurement. It does not change the streaks visibly (a fraction of a degree).</p>')
    r = g('INFO_post_hoc')
    if r:
        i = r['INFO_post_hoc']
        h.append(f'<p><span class="blk">INFO</span> <b>EB</b> (after the fact, not a test): a rotation would also correlate E with B; the data’s EB is {i["A_EB_on_EE_model"]:+.4f} of the EE model, which as a rotation reads {i["angle_from_EB_deg"]:+.2f}° (close to Planck’s published 0.31°), against {i["angle_from_TB_minus_leak_deg"]:+.2f}° from TB. Without error bars we cannot tell whether one rotation explains both; Galactic dust has an EB and a TB of its own, not removed here.</p>')
    r = g('R6')
    if r: h.append(f'<p>{PF(r["R6"]["pass"])} <b>5° smoothing</b> (R6): the smoothing in harmonic space agrees with an independent smoothing on the sky, which carries each neighbour’s polarization along the great circle to the point, to {100 * r["R6"]["ratio"]:.2f}% of the polarization (limit 3%).</p>')
    r = g('R7')
    if r: h.append(f'<p>{PF(r["R7"]["pass"])} <b>Streak directions</b> (R7): on two test fields, at 200 points (40 near the poles), the direction the page draws matches the field’s to within {max(r["R7"]["field_A"]["max_err_deg"], r["R7"]["field_B"]["max_err_deg"]):.2f}° (limit 1°).</p>')
    r = g('R8')
    if r: h.append(f'<p>{PF(r["R8"]["pass"])} <b>Bands</b> (R8): each band-pass map, analysed again as shipped, keeps at least {100 * min(b["fraction_in_band"] for b in r["R8"]["bands"]):.2f}% of its power inside its band (limit 97%).</p>')
    r = g('R9')
    if r: h.append(f'<p>{PF(r["R9"]["pass"])} <b>The panel’s data</b> (R9): every point and curve in the plot equals Planck’s released files value by value ({r["R9"]["values_checked"]:,} values), and the files are the ones recorded.</p>')
    h.append('<h3>Credits</h3><p>Based on observations obtained with Planck (www.esa.int/Planck), an ESA science mission with instruments and contributions directly funded by ESA Member States, NASA, and Canada. Maps: Planck Collaboration 2020, A&amp;A 641, A4 (component separation), from the Planck Legacy Archive; spectra: Planck 2018 V and VI (A&amp;A 641, A5 and A6). Colour scale: the Planck style guide’s table for CMB maps (Planck_Parchment_RGB.txt). HEALPix: Górski et al. 2005 (ApJ 622, 759); polarization harmonics: Zaldarriaga &amp; Seljak 1997 (PRD 55, 1830); both implemented here in numpy and GLSL and tested (science/checks/cmb_map.py, cmb_redo.py). Streaks: line-integral convolution, Cabral &amp; Leedom 1993. Tests fixed beforehand in science/prereg/FEAT-01_cmb.json. AI assistance: built with Claude.</p>')
    return 'const CMB_INFO = ' + json.dumps(''.join(h)) + ';'


if __name__ == '__main__':
    args = sys.argv[1:]; tag = None; tiles = pathlib.Path('/home/claude/cmb_sheets'); copy_tiles = True
    if '--site' in args: i = args.index('--site'); tag = args[i + 1]; del args[i:i + 2]
    if '--tiles' in args: i = args.index('--tiles'); tiles = pathlib.Path(args[i + 1]); del args[i:i + 2]
    if '--no-tiles' in args: args.remove('--no-tiles'); copy_tiles = False
    out = pathlib.Path(args[0] if args else HERE / 'out'); (out / 'data').mkdir(parents=True, exist_ok=True)
    idx = json.loads((tiles / 't' / 'index.json').read_text())
    lut = [[int(v) for v in line.split()] for line in (HERE / 'data' / 'Planck_Parchment_RGB.txt').read_text().split('\n') if line.strip()]
    assert len(lut) == 256
    pol = json.loads((HERE / 'data' / 'pol5.json').read_text())
    bands = json.loads((tiles / 'bands.json').read_text())['bands']
    meta = {'tiles': {k: idx[k] for k in ('encoding', 'tile', 'border', 'sheet', 'levels', 'versions')}, 'lut': lut, 'bands': bands,
            'files': {'mask': 'smica_tmask_n512.png', 'fill': 'smica_tmaskinp_n1024.png'},
            'pol': {'file': 'pol5.png', 'fill': 'smica_pmaskinp_n512.png', 'mask': 'smica_pmask_n512.png', 'channels': pol['channels'],
                    'P_percentiles_uK': pol['P_percentiles_uK'], 't5_scale': 150, 'fwhm_deg': pol['fwhm_deg'], 'grid': pol['grid']}}
    page = (HERE / 'page.html').read_text()
    page = page.replace('/*__CMB_META__*/', 'const CMB_META = ' + json.dumps(meta) + ';')
    page = page.replace('/*__CMB_INFO__*/', info())
    page = page.replace('/*__CMB_SPECTRA__*/', spectra(tiles))
    if tag: page = page.replace('<span class="tag">Research build · not reviewed</span>', f'<span class="tag">{tag}</span>').replace('<title>The cosmic microwave background · research build</title>', '<title>The cosmic microwave background · The Web Within II</title>')
    (out / 'index.html').write_text(page)
    for f in list(meta['files'].values()) + [meta['pol'][k] for k in ('file', 'fill', 'mask')]: shutil.copy(HERE / 'data' / f, out / 'data' / f)
    if copy_tiles:
        if (out / 'data' / 't').exists(): shutil.rmtree(out / 'data' / 't')
        shutil.copytree(tiles / 't', out / 'data' / 't', ignore=shutil.ignore_patterns('index.json'))
    print(out / 'index.html', len(page) // 1024, 'kB')
