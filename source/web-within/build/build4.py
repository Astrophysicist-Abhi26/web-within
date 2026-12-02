"""Assemble The Web Within (engine v4) into one page: shell.html + manifest.json + MAGMA/PALETTE + engine.js.
Data files live in out4/data (carried over from the published v6, plus the new products of this phase)."""
import json, os, shutil, sys
S = '/home/claude/zoom/src4/'; O = '/home/claude/zoom/out4/'
os.makedirs(O + 'data', exist_ok=True)
for f in os.listdir('/home/claude/zoom/out3/data'):            # carried-over data (never overwrite a newer product)
    if not os.path.exists(O + 'data/' + f): shutil.copy('/home/claude/zoom/out3/data/' + f, O + 'data/' + f)
M = json.load(open(S + 'manifest.json'))
# the Galaxy's frame constants (decision D3): the one file every engine reads; the page's R0 and the doors that depend on it must agree
import numpy as _np
CONST = json.load(open(next(p for p in ('/home/claude/constants/galactic.json', S + '../../constants/galactic.json') if os.path.exists(p))))
M['const'] = CONST
assert abs(M['R0'] - CONST['R0_kpc']) < 1e-9, 'manifest R0 differs from the constants file'
assert _np.allclose(M['links'][2]['door'], [0.0, -CONST['R0_kpc'], CONST['z_sun_kpc']]), 'World 4 -> 5 door is not the Sun'
_d = _np.array(M['links'][1]['M']).reshape(3, 3).T @ _np.array([0, CONST['R0_kpc'], -CONST['z_sun_kpc']]) / 1000
assert _np.allclose(M['links'][1]['door'], _d, atol=1e-7), 'World 2 -> 3 door is not the Galactic centre seen from the Sun'
if os.path.exists(S + 'about.html'): M['about'] = open(S + 'about.html').read()
head = f'const M = {json.dumps(M, ensure_ascii=False, separators=(",", ":"))};\nconst MAGMA = "{open(S + "magma.txt").read()}";\nconst PALETTE = "{open(S + "palette.txt").read()}";\n'
eng = open(S + 'engine.js').read().replace('/*__SSX__*/', open(S + 'ssx.js').read() + '\n' + open(S + 'mwx.js').read())
html = open(S + 'shell.html').read().replace('/*__SCRIPT__*/', head + eng)
# the Solar System engine for Worlds 6 and 7 (built by /home/claude/solar/build_embed.py): Astronomy Engine, then the module
astro = open(S + 'ss_astro.js').read().replace('</script', '<\\/script')
html = html.replace('<!--__SS__-->', '<script>' + astro + '</script>\n<script type="module">' + open(S + 'ss_embed.js').read() + '</script>'
                    '\n<script type="module">' + open(S + 'mw_embed.js').read() + '</script>')
open(O + 'index.html', 'w').write(html)
tot = sum(os.path.getsize(O + 'data/' + f) for f in os.listdir(O + 'data'))
print(f'index.html {len(html) / 1e3:.0f} kB; data {len(os.listdir(O + "data"))} files, {tot / 1e6:.1f} MB')
