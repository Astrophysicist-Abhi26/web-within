"""Assemble the Milky Way page: src/shell.html + src/0*.js, 1*.js (the engine) + model.json + arms.json + maps/maps.json + src/sheet.html
-> out/milky-way.html (the page as published: content only, the host adds the document skeleton)
-> out/index.html     (the same page in a minimal skeleton, for local tests)
-> out/data/          (the maps the page loads)"""
import glob, json, os, shutil
B = '/home/claude/galaxy/'
m = json.load(open(B + 'model.json')); a = json.load(open(B + 'arms.json'))
model = dict(params=m['params'], table=m['table'], spiral=a['spiral'], arms=a['arms'], bs80=a['bs80'])
maps = json.load(open(B + 'maps/maps.json'))
def engine():
    files = sorted(f for f in glob.glob(B + 'src/[0-9][0-9]_*.js'))
    js = '\n'.join(open(f).read() for f in files)
    js = js.replace('/*__MODEL__*/', json.dumps(model, separators=(',', ':'))).replace('/*__MAPS__*/', json.dumps(maps, separators=(',', ':')))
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
