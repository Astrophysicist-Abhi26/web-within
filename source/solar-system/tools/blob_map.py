"""Rebuild the map of texture blocks already in the artifact's asset store: the published textures.json (PUBTEX) names a
/_blob/ id where the local manifest names a file; the asset listings (in this session's transcript) give each asset's
sha256. A block is reused only when the local file's sha256 matches - otherwise it is sent again.
Writes <scratchpad>/pub/blobmap.json {path: '/_blob/id'}."""
import json, os, re, sys, hashlib
B = '/home/claude/solar/'
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/'
TR = '/root/.claude/projects/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce.jsonl'
txt = open(TR, encoding='utf-8', errors='replace').read()
assets = {m.group(1): (int(m.group(2)), m.group(3)) for m in re.finditer(r'/_blob/([0-9a-f]{32})  image/webp  (\d+) bytes  \S+  sha256 ([0-9a-f]{64})', txt)}
print('assets listed', len(assets))
pub = json.load(open(os.environ['PUBTEX'])); loc = json.load(open(B + 'data/textures.json'))
pairs = []
def walk(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k in b: walk(a[k], b[k])
    elif isinstance(a, list) and isinstance(b, list):
        for x, y in zip(a, b): walk(x, y)
    elif isinstance(a, str) and isinstance(b, str) and a.startswith('data/vt/') and b.startswith('/_blob/'): pairs.append((a, b))
walk(loc, pub)
ok, changed = {}, []
for p, u in pairs:
    i = u[7:]; s = assets.get(i)
    h = hashlib.sha256(open(B + 'out/' + p, 'rb').read()).hexdigest()
    if s and s[1] == h: ok[p] = u
    else: changed.append(p)
os.makedirs(SP + 'pub', exist_ok=True); json.dump(ok, open(SP + 'pub/blobmap.json', 'w'), indent=0)
print('reusable', len(ok), 'changed', len(changed), changed[:10])
