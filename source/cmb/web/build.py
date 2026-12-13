"""Assemble the CMB module page (FEAT-01): page.html + the map's metadata + the physics-and-tests text from the latest
evidence. -> OUT/index.html and OUT/data/ (the two atlases). Usage: python3 build.py [OUT] [--site 'Build N']"""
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
    dp, mp = latest('P2-CMB-DIPOLE'), latest('P2-CMB-MAP')
    d1 = dp['results']['D1_frames'] if dp else None; d2 = dp['results']['D2_motion'] if dp else None
    m1 = mp['results']['M1_fidelity'] if mp else None
    m2 = mp['results'].get('M2_orientation') if mp else None
    m3 = mp['results'].get('M3_spectrum') if mp else None
    m2 = m2 if isinstance(m2, dict) else None; m3 = m3 if isinstance(m3, dict) else None
    h = []
    h.append('<h3>What you see</h3><p>The cosmic microwave background as the Planck satellite measured it over our whole sky (PR3, 2018; the SMICA map, which removes the Galaxy’s own microwave light as well as it can). Its mean temperature is 2.72548 K (Fixsen 2009); the colours are the departures from that mean, about ±100 millionths of a kelvin. The map is averaged to HEALPix N<sub>side</sub> 512 (pixels 6.9 arcminutes across) and drawn exactly as stored, pixel for pixel. Label: <b>observed</b>.</p>')
    h.append('<p><b>Our motion (dipole).</b> Planck’s map has the dipole removed. Switched on, it is added back from its measured amplitude and direction: 3,362.08 ± 0.99 µK toward Galactic (l, b) = (264.021°, 48.253°) (Planck 2018 I), the Doppler imprint of the Sun moving at ' + f'{299792.458 * 3362.08e-6 / 2.72548:.1f}' + ' km/s relative to the CMB. <b>Hide the Galaxy</b> greys out the 16% of the sky outside Planck’s confidence mask, where the Galaxy’s own emission is not cleaned reliably.</p>')
    h.append('<h3>Last scattering</h3><p>The light left the plasma at redshift 1,090. That surface is now 13.87 billion parsecs away (comoving: r<sub>*</sub>/θ<sub>*</sub> = 144.43 Mpc / 0.0104109, Planck 2018 VI), about 19 times the size of World 1’s simulated universe (742 Mpc), drawn to scale at the centre. The map on the shell is our sky: World 1 is a simulated universe that would have its own.</p>')
    h.append('<h3>Tests</h3>')
    if d1: h.append(f'<p>{verdict_html("PASS" if d1["pass"] else "FAIL")} <b>Frames</b> (P2-CMB-DIPOLE, D1): the link between World 2’s supergalactic frame and the Galaxy’s agrees with the official definitions to {max(d1["max_deviation_deg"], 1e-5):.0e}° (limit 0.1°).</p>')
    if d2: h.append(f'<p>{verdict_html("PASS" if d2["pass"] else "FAIL")} <b>Our motion</b> (P2-CMB-DIPOLE, D2, not blind): the Cosmicflows-4 flow at our position plus our motion in the Local Group and the Sun’s orbit predict {d2["|v_pred|"]:.0f} km/s, {d2["angle_pred_planck_deg"]:.0f}° from Planck’s {d2["|v_planck|"]:.0f} km/s (χ² {d2["chi2"]:.1f}, limit 7.81). Most of the miss, about 300 km/s, points to the supergalactic south pole, close to the Local Sheet’s motion away from the Local Void (Tully et al. 2008), which the flow map’s 15.6 Mpc/h cells probably cannot carry: a hypothesis, to be tested.</p>')
    if m1: h.append(f'<p>{verdict_html("PASS" if m1["pass"] else "FAIL")} <b>Fidelity</b> (P2-CMB-MAP, M1): the map this page draws differs from Planck’s, averaged the same way, by {m1["rms_diff_uK"]:.3f} µK rms ({100 * m1["ratio"]:.3f}% of the map’s {m1["rms_source_uK"]:.0f} µK; limit 1%).</p>')
    if m2: h.append(f'<p>{verdict_html("PASS" if m2["pass"] else "FAIL")} <b>Orientation</b> (P2-CMB-MAP, M2): a dipole fitted to the values this page draws over the whole sky points {m2["angle_to_planck_deg"]:.3f}° from Planck’s direction, with its amplitude {100 * abs(m2["amplitude_rel_dev"]):.3f}% from Planck’s (limits 1° and 1%), and the Galactic centre sits at (0°, 0°) {("to within " + format(max(m2["centre_offsets_deg"]), ".3f") + "°") if max(m2["centre_offsets_deg"]) >= 5e-4 else "to better than 0.001°"} (limit 0.1°).</p>')
    else: h.append('<p><span class="blk">PENDING</span> <b>Orientation</b> (M2).</p>')
    if m3 and 'R_b' in m3: h.append(f'<p>{verdict_html(m3["verdict"])} <b>Power spectrum</b> (P2-CMB-MAP, M3): on the {100 * m3["region"]["fraction"]:.0f}% of the sky inside Planck’s mask, this map’s angular power spectrum agrees with that of Planck’s full-resolution map, each with its own pixel smoothing taken out, to within {100 * m3["max_abs_dev"]:.2f}% in all 34 bands from multipole 2 to 341 (limit 2%). No standard HEALPix library was available, so the spherical-harmonic transform is this project’s own numpy code; before it touched the map it reproduced exact cases and a synthetic sky to {100 * m3["transform_tests"]["T4_synthetic_sky"]["R_b_max_abs_dev"]:.2f}% (tests fixed beforehand).</p>')
    else: h.append(f'<p><span class="blk">{(m3 or {}).get("verdict", "BLOCKED")}</span> <b>Power spectrum</b> (M3).</p>')
    h.append('<h3>Credits</h3><p>Based on observations obtained with Planck (www.esa.int/Planck), an ESA science mission with instruments and contributions directly funded by ESA Member States, NASA, and Canada. Map: Planck Collaboration 2020, A&amp;A 641, A4 (component separation), from the Planck Legacy Archive. HEALPix scheme: Górski et al. 2005 (ApJ 622, 759), implemented here in numpy and GLSL and tested (science/checks/cmb_map.py). Tests fixed beforehand in science/prereg/FEAT-01_cmb.json. AI assistance: built with Claude.</p>')
    return 'const CMB_INFO = ' + json.dumps(''.join(h)) + ';'


if __name__ == '__main__':
    args = sys.argv[1:]; tag = None
    if '--site' in args:
        i = args.index('--site'); tag = args[i + 1]; del args[i:i + 2]
    out = pathlib.Path(args[0] if args else HERE / 'out'); (out / 'data').mkdir(parents=True, exist_ok=True)
    meta = json.load(open(HERE / 'data' / 'cmb_meta.json'))
    src_files = {'map': f'smica_I_n{meta["nside"]}.png', 'mask': f'smica_tmask_n{meta["nside"]}.png'}
    meta['files'] = dict(src_files)
    page = (HERE / 'page.html').read_text()
    page = page.replace('/*__CMB_META__*/', 'const CMB_META = ' + json.dumps({k: meta[k] for k in ('nside', 'atlas', 'files', 'units')}) + ';')
    page = page.replace('/*__CMB_INFO__*/', info())
    if tag: page = page.replace('<span class="tag">Research build · not reviewed</span>', f'<span class="tag">{tag}</span>').replace('<title>The cosmic microwave background · research build</title>', '<title>The cosmic microwave background · The Web Within II</title>')
    (out / 'index.html').write_text(page)
    for k, f in src_files.items(): shutil.copy(HERE / 'data' / f, out / 'data' / meta['files'][k])
    print(out / 'index.html', len(page) // 1024, 'kB')
