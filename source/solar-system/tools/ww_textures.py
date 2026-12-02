"""The Solar System's texture manifest for The Web Within: blocks held in the asset store point at their copies in The Web
Within's store (old id -> new url, from the copy results, in <scratchpad>/pub/ww_blob_new.json); everything else stays a
relative 'data/...' path, which the embedded engine fetches under ss/. Writes <scratchpad>/pub/ww_textures.json."""
import json
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/'
blob = json.load(open(SP + 'pub/blobmap.json'))                 # local path -> /_blob/<old id> (Solar System artifact)
new = json.load(open(SP + 'pub/ww_blob_new.json'))              # old id -> /_blob/<new id> (The Web Within)
man = json.load(open('/home/claude/solar/data/textures.json'))
miss = set()
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and v in blob:
                old = blob[v].split('/_blob/')[1]
                if old in new: o[k] = new[old]
                else: miss.add(v)
            else: walk(v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str) and v in blob:
                old = blob[v].split('/_blob/')[1]
                if old in new: o[i] = new[old]
                else: miss.add(v)
            else: walk(v)
walk(man)
if miss: raise SystemExit('no copy for %d blocks, e.g. %s' % (len(miss), sorted(miss)[:3]))
open(SP + 'pub/ww_textures.json', 'w').write(json.dumps(man, separators=(',', ':')))
print('ww_textures.json written;', sum(1 for _ in json.dumps(man).split('/_blob/')) - 1, 'blob urls')
