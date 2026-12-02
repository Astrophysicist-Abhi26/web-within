"""Assemble the Solar System page: src/shell.html + Astronomy Engine + src/0*.js + src/sheet.html -> out/solar-system.html,
and copy the small data files into out/data. out/index.html is the same page in a minimal skeleton for local tests."""
import json, os, glob, shutil
B = '/home/claude/solar/'
js = '\n'.join(open(f).read() for f in sorted(glob.glob(B + 'src/0*.js')))
js = js.replace("/*__SHEET__*/''", json.dumps(open(B + 'src/sheet.html').read()))
ae = open(B + 'src/astronomy.browser.min.js').read()
page = open(B + 'src/shell.html').read().replace('/*__ASTRONOMY__*/', ae).replace('/*__MAIN__*/', js)
os.makedirs(B + 'out/data', exist_ok=True)
for f in ['rot.json', 'moons.json', 'bodies.json', 'stars.bin', 'star_names.json', 'textures.json', 'sites.json']:
    if os.path.exists(B + 'data/' + f): shutil.copy(B + 'data/' + f, B + 'out/data/' + f)
for f in glob.glob(B + 'data/rings_*.json') + glob.glob(B + 'data/rings_*.b64.txt'): shutil.copy(f, B + 'out/data/')
# binary data (stars, shapes, small bodies) is published as base64 text: artifacts serve text and images, not octet streams
import base64
for f in glob.glob(B + 'out/data/**/*.bin', recursive=True):
    open(f[:-4] + '.b64.txt', 'w').write(base64.b64encode(open(f, 'rb').read()).decode()); os.remove(f)
open(B + 'out/solar-system.html', 'w').write(page)
open(B + 'out/index.html', 'w').write('<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>' + page + '</body></html>')
print('out/solar-system.html', len(page) // 1024, 'kB')
