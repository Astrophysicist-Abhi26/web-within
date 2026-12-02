"""P2-R0 (tasks NUM-01, W4-02, W3-01): one distance of the Sun from the Galactic centre everywhere (decision D3, 3 Dec 2026).

 1. The constants file (source/constants/galactic.json) holds R0 = 8.277 kpc and the Sun's height and motion.
 2. Every consumer agrees with it, read from the shipped files, not from the code that wrote them:
      the mass model (source/milky-way/model.json), the Milky Way engine page (milky-way/index.html: its injected
      constants and map scale), The Web Within page (index.html: the manifest's R0, the World 4 -> 5 door at the Sun, and
      the World 2 -> 3 door at the Galactic centre seen from the Sun), World 3's data (data/w3.json frame) and the Local
      Group orbits (data/w3_orbits.json: heliocentric distances of the LMC and Andromeda recovered from the new Sun).
 3. Source scan: numbers that look like an R0 (8.15, 8.2, 8.21, 8.122, 8.178, 8.3) in executable code. Each one must be on
    the documented list of exceptions below (a published value kept as such, or the scale of an input asset); any other
    occurrence is a FAIL."""
import json, re, pathlib
import numpy as np
from common import record, run, REPO

# documented exceptions: (file suffix, value, why it is not the frame's R0)
ALLOW = [
    ('milky-way/physics.py', '8.21', "McMillan (2017)'s published R0, used only when MW_HALO=mcmillan2017 reproduces his model"),
    ('milky-way/prep/common.py', '8.2', "ESA's map puts the Sun 8.2 kpc from the centre (input asset scale; constants file esa_map_sun_distance_kpc)"),
    ('milky-way/prep/common.py', '8.15', 'prep-time calibration point of the map light (Flynn 2006), map scale'),
    ('milky-way/prep/stage2.py', '8.15', 'prep-time smooth dust term baked into the dust maps, map scale (limitation recorded)'),
    ('web-within/build/w3_frame.py', '8.15', "Build 17's frame, the one w3.json is moved from"),
    ('milky-way/test/extinction.js', '8.2', 'stale development test of the v1 analytic engine (src/main.js), not built and not run by any check; backlog MW-TEST-01 (added after the first run of this check found it)'),
    ('milky-way/test/extinction.js', '8.21', 'stale development test of the v1 analytic engine (src/main.js), not built and not run by any check; backlog MW-TEST-01 (added after the first run of this check found it)'),
]
PAT = re.compile(r'(?<![\d.])8\.(15|2|21|122|178|3)(?![\d])')

def code_lines(path):
    """yield (line number, text) of executable code: comments and docstrings removed (JS // and /* */, Python # and triple quotes)"""
    s = path.read_text(errors='ignore'); py = path.suffix == '.py'
    if py: s = re.sub(r'("""|\'\'\')(.*?)\1', lambda m: '\n' * m.group(0).count('\n'), s, flags=re.S)
    else: s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), s, flags=re.S)
    for i, line in enumerate(s.split('\n'), 1):
        line = re.sub(r'#.*$', '', line) if py else re.sub(r'(?<!:)//.*$', '', line)
        yield i, line

def main():
    cf = REPO / 'source' / 'constants' / 'galactic.json'; C = json.loads(cf.read_text())
    R0, Z = C['R0_kpc'], C['z_sun_kpc']
    res, ok = {}, True
    def agree(name, val, want, tol=1e-6):
        nonlocal ok
        good = val is not None and abs(float(val) - want) <= tol; ok &= good
        res[name] = {'value': val, 'expected': want, 'ok': bool(good)}
    agree('constants R0 (GRAVITY 2022)', R0, 8.277)
    mj = json.loads((REPO / 'source' / 'milky-way' / 'model.json').read_text()); agree('mass model R0', mj['params']['R0'], R0)
    mw = (REPO / 'milky-way' / 'index.html').read_text()
    m = re.search(r'const CONST = (\{.*?\});', mw); cmw = json.loads(m.group(1)) if m else {}
    agree('Milky Way engine: injected R0', cmw.get('R0_kpc'), R0)
    m = re.search(r'"mapk":([0-9.eE+-]+)', mw); agree('Milky Way engine: ESA map scale = R0/8.2', float(m.group(1)) if m else None, R0 / C['esa_map_sun_distance_kpc'], 1e-9)
    page = (REPO / 'index.html').read_text()
    m = re.search(r'const M = (\{.*?\});\nconst MAGMA', page, re.S); M = json.loads(m.group(1))
    agree('The Web Within: manifest R0', M['R0'], R0)
    agree('The Web Within: manifest constants R0', M['const']['R0_kpc'], R0)
    d2 = np.array(M['links'][2]['door']); agree('World 4 -> 5 door at the Sun: |door - (0, -R0, z_sun)|', float(np.abs(d2 - [0, -R0, Z]).max()), 0.0, 1e-9)
    L1 = M['links'][1]; d1 = np.array(L1['door']); want1 = np.array(L1['M']).reshape(3, 3).T @ np.array([0, R0, -Z]) / 1000
    agree('World 2 -> 3 door at the Galactic centre seen from the Sun (Mpc)', float(np.abs(d1 - want1).max()), 0.0, 1e-7)
    w3 = json.loads((REPO / 'data' / 'w3.json').read_text())
    agree('World 3 data frame R0', w3.get('frame', {}).get('R0_kpc'), R0); agree('World 3 data frame z_sun', w3.get('frame', {}).get('z_sun_kpc'), Z)
    sun = np.array([0, -R0, Z])
    o3 = json.loads((REPO / 'data' / 'w3_orbits.json').read_text()); byn = {o['n']: o for o in o3['objs']}
    for n, dist in (('LMC', None), ('Andromeda (M31)', 785.0)):
        if n in byn:
            dh = float(np.linalg.norm(np.array(byn[n]['p']) - sun))
            res[f'Local Group orbits: heliocentric distance of {n} from the new Sun'] = {'value_kpc': round(dh, 2), 'catalogue_kpc': dist}
            if dist: agree(f'{n} heliocentric distance (kpc)', dh, dist, 0.05)
    # ---- source scan
    files = sorted([*(REPO / 'source' / 'milky-way').rglob('*.js'), *(REPO / 'source' / 'milky-way').rglob('*.py'),
                    *(REPO / 'source' / 'web-within' / 'src').glob('*.js'), *(REPO / 'source' / 'web-within' / 'build').glob('*.py')])
    files = [f for f in files if not f.name.endswith(('_embed.js', 'ss_astro.js')) and 'v1' not in f.name and 'backup' not in f.name]
    hits, unlisted = [], []
    for f in files:
        rel = str(f.relative_to(REPO / 'source'))
        for i, line in code_lines(f):
            for mm in PAT.finditer(line):
                val = mm.group(0); h = {'file': rel, 'line': i, 'value': val, 'text': line.strip()[:120]}
                why = next((w for suf, v, w in ALLOW if rel.endswith(suf) and v == val), None)
                (hits if why else unlisted).append(h | ({'why': why} if why else {}))
    res['source_scan'] = {'files_scanned': len(files), 'documented_exceptions': hits, 'undocumented': unlisted}
    ok &= not unlisted
    bad = [k for k, v in res.items() if isinstance(v, dict) and v.get('ok') is False]
    summary = (f"R0 = {R0} kpc in {sum(1 for v in res.values() if isinstance(v, dict) and v.get('ok'))} consumers"
               + (f"; disagreeing: {', '.join(bad)}" if bad else '; all agree')
               + f"; source scan of {len(files)} files: {len(hits)} documented exceptions, {len(unlisted)} undocumented")
    record('P2-R0', ['NUM-01', 'W4-02', 'W3-01'], 'PASS' if ok else 'FAIL', summary, res,
           inputs=[cf, REPO / 'source' / 'milky-way' / 'model.json', REPO / 'milky-way' / 'index.html', REPO / 'index.html', REPO / 'data' / 'w3.json', REPO / 'data' / 'w3_orbits.json'],
           tolerance='exact agreement with the constants file (1e-6 kpc; doors 1e-7 Mpc); no undocumented R0-like literal in executable code',
           limitations=['The scan looks for typical R0 values only; another hard-coded Sun position written differently would be missed.',
                        "ESA's map and Reid et al.'s arms are scaled uniformly about the centre; the true change is not uniform (heliocentric distances measured by parallax do not scale), at most 0.9% (map) and 1.6% (arms) of a distance.",
                        "World 3's subhalo positions (w3.json 'subs') were not moved: they are defined about the Milky Way's centre."])

run('P2-R0', ['NUM-01', 'W4-02', 'W3-01'], main)
