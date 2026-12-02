"""Assemble the Milky Way page: src/shell.html + src/0*.js, 1*.js (the engine) + model.json + arms.json + maps/maps.json + src/sheet.html
-> out/milky-way.html (the page as published: content only, the host adds the document skeleton)
-> out/index.html     (the same page in a minimal skeleton, for local tests)
-> out/data/          (the maps the page loads)"""
import glob, json, os, shutil
B = '/home/claude/galaxy/'
import math
def _first(*ps):
    for q in ps:
        if os.path.exists(q): return q
    raise FileNotFoundError(ps)
CONST = json.load(open(_first(B + '../constants/galactic.json', B + '../../source/constants/galactic.json', '/home/claude/constants/galactic.json')))
R0 = CONST['R0_kpc']
assert abs(json.load(open(B + 'model.json'))['params']['R0'] - R0) < 1e-9, 'model.json was built with another R0: run physics.py'
m = json.load(open(B + 'model.json')); a = json.load(open(B + 'arms.json'))
ARMK = R0 / CONST['reid2019_arms_R0_kpc']            # Reid et al. 2019 fitted their arms with R0 = 8.15 kpc
arms = [r[:4] + [round(r[4] * ARMK, 4)] + r[5:] for r in a['arms']]
spiral = dict(a['spiral']); spiral['beta8'] = a['spiral']['beta8'] + math.degrees(math.log(ARMK) / math.tan(math.radians(a['spiral']['pitch'])))
model = dict(params=m['params'], table=m['table'], spiral=spiral, arms=arms, bs80=a['bs80'])
maps = json.load(open(B + 'maps/maps.json'))
MAPK = R0 / CONST['esa_map_sun_distance_kpc']        # ESA's map has the Sun at 8.2 kpc: scale it about the centre to R0
maps['in'] = round(maps['in'] * MAPK, 6); maps['out'] = round(maps['out'] * MAPK, 6); maps['mapk'] = MAPK; maps['armk'] = ARMK
def engine():
    files = sorted(f for f in glob.glob(B + 'src/[0-9][0-9]_*.js'))
    js = '\n'.join(open(f).read() for f in files)
    js = js.replace('/*__MODEL__*/', json.dumps(model, separators=(',', ':'))).replace('/*__MAPS__*/', json.dumps(maps, separators=(',', ':')))
    js = js.replace('/*__CONST__*/', json.dumps(CONST, separators=(',', ':'), ensure_ascii=False))
    js = js.replace("/*__SHEET__*/''", json.dumps(open(B + 'src/sheet.html').read()))
    return js
if __name__ == '__main__':
    js = engine()
    page = open(B + 'src/shell.html').read().replace('/*__MAIN__*/', js)
    os.makedirs(B + 'out/data', exist_ok=True)
    for f in glob.glob(B + 'maps/mw_*'): shutil.copy(f, B + 'out/data/')
    open(B + 'out/milky-way.html', 'w').write(page)
    open(B + 'out/index.html', 'w').write('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>' + page + '</body></html>')
    print('out/milky-way.html', len(page) // 1024, 'kB')
