"""Plan a publish of out/ to the artifact within its limits.
- block URLs uploaded to the artifact's asset store (parsed from this session's transcript: 'path (N bytes, image/webp) ->
  "/_blob/id"') are rewritten to /_blob/ ids in a copy of data/textures.json (the local one keeps file paths for tests)
- the files the page needs are compared with the published version's listing (path, size, sha256 prefix, also parsed from
  the transcript) so that only new or changed files are sent; published paths no longer needed are set to null
- the sends are split into publishes of at most 255 files and ~60 MB; paths the current version already serves with other
  content go in the last publish, together with textures.json and the nulls, so earlier publishes never break the page
writes <scratchpad>/pub/plan.json and <scratchpad>/pub/textures.json"""
import json, os, re, hashlib, glob, sys
B = '/home/claude/solar/out/'
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/'
TR = '/root/.claude/projects/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce.jsonl'
os.makedirs(SP + 'pub', exist_ok=True)
txt = open(TR, encoding='utf-8', errors='replace').read()

blob = {}
for m in re.finditer(r'/home/claude/solar/out/(data/vt/[0-9]+_[a-z0-9]+/[0-9_]+\.webp)\\?" \((\d+) bytes, image/webp\) \u2192 \\?"(/_blob/[0-9a-f]{32})', txt):
    p, n, u = m.group(1), int(m.group(2)), m.group(3)
    if os.path.getsize(B + p) != n: blob.pop(p, None); continue          # changed since that upload: send it again
    blob[p] = u
if os.path.exists(SP + 'pub/blobmap.json'): blob.update(json.load(open(SP + 'pub/blobmap.json')))   # tools/blob_map.py
print('stored blocks', len(blob))

# the published version's files (the latest listing in the transcript)
lst = {}
last = txt.rfind('Published files of')                      # only the latest listing counts
for m in re.finditer(r'- \\?"([^"\\]+)\\?"  [a-z/+.-]+  (\d+) bytes  sha256 ([0-9a-f]{32})', txt[last:]): lst[m.group(1)] = (int(m.group(2)), m.group(3))
print('published now', len(lst))

man = json.load(open('/home/claude/solar/data/textures.json'))
need, pub = set(), json.loads(json.dumps(man))
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and v.startswith('data/'):
                if v in blob: o[k] = blob[v]
                else: need.add(v)
            else: walk(v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str) and v.startswith('data/'):
                if v in blob: o[i] = blob[v]
                else: need.add(v)
            else: walk(v)
walk(pub)
left = [p for p in json.dumps(pub).split('"') if p.startswith('data/vt/') and p in blob]
assert not left
open(SP + 'pub/textures.json', 'w').write(json.dumps(pub, separators=(',', ':')))
for f in ['bodies.json', 'moons.json', 'rot.json', 'sites.json', 'star_names.json', 'stars.b64.txt']: need.add('data/' + f)
for f in glob.glob(B + 'data/shapes/*.b64.txt'): need.add(f[len(B):])
missing = [p for p in need if not os.path.exists(B + p)]
if missing: sys.exit('missing: %s' % missing[:10])

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:32]
send, same = [], []
for p in sorted(need | {'data/textures.json'}):
    src = SP + 'pub/textures.json' if p == 'data/textures.json' else B + p
    if p in lst and lst[p][1] == sha(src): same.append(p)
    else: send.append(p)
nulls = sorted(p for p in lst if p not in need and p != 'data/textures.json' and p != 'index.html')
final_set = need | {'data/textures.json'}
tot = sum(os.path.getsize(SP + 'pub/textures.json' if p == 'data/textures.json' else B + p) for p in final_set) + os.path.getsize(B + 'solar-system.html')
print('version: %d files, %.1f MB (limits 511 files, 256 MB)' % (len(final_set) + 1, tot / 1e6))
print('unchanged %d, to send %d (%.1f MB), to null %d' % (len(same), len(send), sum(os.path.getsize(SP + 'pub/textures.json' if p == 'data/textures.json' else B + p) for p in send) / 1e6, len(nulls)))
# order: new paths first (in publishes of <= 255 files / ~58 MB), then paths the current version serves differently
size = lambda p: os.path.getsize(SP + 'pub/textures.json' if p == 'data/textures.json' else B + p)
new = [p for p in send if p not in lst]; over = [p for p in send if p in lst]
batches, cur, cs = [], [], 0
for p in new:
    if len(cur) >= 240 or cs + size(p) > 58e6: batches.append(cur); cur, cs = [], 0
    cur.append(p); cs += size(p)
if cur: batches.append(cur)
last = over
if sum(size(p) for p in last) > 58e6 or len(last) + len(nulls) > 250: sys.exit('last publish too big: %d files %.1f MB' % (len(last), sum(size(p) for p in last) / 1e6))
batches.append(last)
for i, b in enumerate(batches): print('publish %d: %d files, %.1f MB%s' % (i + 1, len(b), sum(size(p) for p in b) / 1e6, ', + %d nulls' % len(nulls) if i == len(batches) - 1 else ''))
plan = []
for i, b in enumerate(batches):
    files = {p: ({'from': SP + 'pub/textures.json'} if p == 'data/textures.json' else p) for p in b}
    if i == len(batches) - 1:
        for p in nulls: files[p] = None
    plan.append(files)
json.dump(plan, open(SP + 'pub/plan.json', 'w'), indent=0)
print('nulls:', nulls)
