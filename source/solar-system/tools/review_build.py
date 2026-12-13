"""A review copy of the Solar System page for an artifact (at most 512 files): the built page, the small data files, and
the tile pyramids cut to their three lowest levels for every world except the ones named (kept whole), with the manifest
cut to match so the page asks only for files that are there. The page opens on the first world named.

usage: python3 review_build.py OUT_DIR BODY_ID [BODY_ID ...]      (needs /home/claude/solar/out/index.html from build.py)"""
import sys, os, json, shutil, glob
OUT = sys.argv[1].rstrip('/') + '/'; KEEP = set(sys.argv[2:]) or {'699'}
SRC = '/home/claude/web-within/ss/data/'
if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(OUT + 'data/vt')
page = open('/home/claude/solar/out/index.html').read()
first = sorted(KEEP)[0]
a = "const Q = new URLSearchParams(EMBED ? EMBED.query : location.search)"
assert a in page
dq = os.environ.get('DEFAULTQ') or '?body=%s&dist=%d' % (first, 420000 if first == '699' else 60000)      # e.g. DEFAULTQ='?view=4'
page = page.replace(a, "const Q = new URLSearchParams(EMBED ? EMBED.query : (location.search || '%s'))" % dq)
open(OUT + 'index.html', 'w').write(page)
for f in ['bodies.json', 'moons.json', 'rot.json', 'sites.json', 'star_names.json', 'comets.json', 'stars.b64.txt', 'sun_field.b64.txt'] + \
         [os.path.basename(x) for x in glob.glob(SRC + 'rings_*')]:
    if os.path.exists(SRC + f): shutil.copy(SRC + f, OUT + 'data/' + f)
for d in ('tex', 'shapes'):
    if os.path.isdir(SRC + d): shutil.copytree(SRC + d, OUT + 'data/' + d)
man = json.load(open(SRC + 'textures.json')); n = 0
for bid, v in man.items():
    if not isinstance(v, dict): continue
    for layer, e in v.items():
        if not isinstance(e, dict) or 'vt' not in e: continue
        blocks = e['vt']['blocks']
        keep = blocks if bid in KEEP else {k: u for k, u in blocks.items() if int(k.split('_')[0]) <= 2}
        e['vt']['blocks'] = keep
        if bid not in KEEP: e['vt']['top'] = min(e['vt']['top'], 2)
        for k, u in keep.items():
            dst = OUT + u; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(SRC + u[len('data/'):], dst); n += 1
json.dump(man, open(OUT + 'data/textures.json', 'w'), indent=1)
files = [p for p in glob.glob(OUT + '**/*', recursive=True) if os.path.isfile(p)]
print('%d files, %.1f MB (%d tile blocks)' % (len(files), sum(os.path.getsize(p) for p in files) / 1e6, n))
