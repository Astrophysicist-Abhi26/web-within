#!/usr/bin/env python3
"""The Web Within, kit v5: what the IISc world still needs, in one run (Python 3.8+, standard library only).

  python3 fetch_phase5.py            # everything (about 5-15 minutes; Overpass can be slow)
  python3 fetch_phase5.py campus     # just one part: streets | campus | photos

Writes phase5_out/phase5_v5.zip (a few tens of MB) and phase5_out/fetch_log_v5.txt next to this file.
  streets  greater Bengaluru's south-east quarter, the request that failed in kit v4 (OpenStreetMap, ODbL)
  campus   IISc in full detail: named avenues, buildings with levels/heights/roofs, lawns, water, and mapped trees with species
  photos   photographs of the campus from Wikimedia Commons (free licences; titles, authors and licences kept)
"""
import gzip, json, os, sys, time, zipfile, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'phase5_out'); KEEP = os.path.join(OUT, 'keep')
os.makedirs(KEEP, exist_ok=True)
LOG = open(os.path.join(OUT, 'fetch_log_v5.txt'), 'a', encoding='utf-8')
UA = 'TheWebWithin/5 (IISc outreach visualisation; contact via claude.ai)'
def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()

OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
            'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.private.coffee/api/interpreter']
def overpass(q, label, tries=2):
    for t in range(tries):
        for url in OVERPASS:
            try:
                req = urllib.request.Request(url, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=400) as r: b = r.read()
                j = json.loads(b); log(f'  {label}: {len(j.get("elements", []))} elements from {url}'); return j
            except Exception as e:
                log(f'  {label}: {url} failed ({type(e).__name__}: {str(e)[:120]})'); time.sleep(4)
        time.sleep(20)
    log(f'  {label}: skipped'); return None

def get(url, timeout=120):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

# ---------------- greater Bengaluru, south-east quarter (same format as kit v4's roads_streets_q*.json.gz) ----------------
LAT0, LON0 = 13.01692, 77.56716
SE = (12.9084, LON0, LAT0, 77.6778)                 # south, west, north, east
def streets():
    s, w, n, e = SE; ways = []
    for i in range(3):
        for j in range(3):                            # nine tiles: each small enough not to time out
            bb = (s + (n - s) * i / 3, w + (e - w) * j / 3, s + (n - s) * (i + 1) / 3, w + (e - w) * (j + 1) / 3)
            q = ('[out:json][timeout:300];way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|living_street|service|road)(_link)?$"]'
                 f'({bb[0]:.5f},{bb[1]:.5f},{bb[2]:.5f},{bb[3]:.5f});out geom;')
            j_ = overpass(q, f'streets_q2 tile {3 * i + j + 1}/9')
            if not j_: continue
            for el in j_['elements']:
                if el.get('type') == 'way' and el.get('geometry'):
                    tg = el.get('tags', {})
                    ways.append({'id': el['id'], 'h': tg.get('highway'), 'lit': tg.get('lit'), 'g': [[p['lat'], p['lon']] for p in el['geometry']]})
    seen = set(); ways = [w_ for w_ in ways if not (w_['id'] in seen or seen.add(w_['id']))]
    for w_ in ways: w_.pop('id')
    p = os.path.join(KEEP, 'bengaluru'); os.makedirs(p, exist_ok=True)
    with gzip.open(os.path.join(p, 'roads_streets_q2.json.gz'), 'wt') as f: json.dump({'bbox': [s, w, n, e], 'ways': ways}, f)
    log(f'  roads_streets_q2: {len(ways)} ways saved')

# ---------------- the campus in full detail ----------------
CAMPUS = (13.0065, 77.5545, 13.0300, 77.5820)
def campus():
    bb = '({:.4f},{:.4f},{:.4f},{:.4f})'.format(*CAMPUS)
    parts = {
        'roads': f'[out:json][timeout:200];way["highway"]{bb};out geom;',
        'buildings': f'[out:json][timeout:200];(way["building"]{bb};relation["building"]{bb};way["building:part"]{bb};);out geom;',
        'areas': (f'[out:json][timeout:200];(way["landuse"]{bb};way["leisure"]{bb};way["natural"]{bb};way["amenity"]{bb};way["water"]{bb};'
                  f'relation["landuse"]{bb};relation["leisure"]{bb};relation["natural"]{bb};way["barrier"]{bb};way["man_made"]{bb};);out geom;'),
        'points': f'[out:json][timeout:200];(node["natural"="tree"]{bb};node["highway"="street_lamp"]{bb};node["amenity"]{bb};node["tourism"]{bb};node["historic"]{bb};);out;',
    }
    got = {}
    for k, q in parts.items():
        j_ = overpass(q, f'campus {k}')
        if j_: got[k] = j_['elements']
    p = os.path.join(KEEP, 'campus'); os.makedirs(p, exist_ok=True)
    with gzip.open(os.path.join(p, 'campus_osm.json.gz'), 'wt') as f: json.dump({'bbox': CAMPUS, **got}, f)
    nm = sorted({e.get('tags', {}).get('name') for e in got.get('roads', []) if e.get('tags', {}).get('name')})
    trees = [e for e in got.get('points', []) if e.get('tags', {}).get('natural') == 'tree']
    lev = [e for e in got.get('buildings', []) if any(t in e.get('tags', {}) for t in ('building:levels', 'height'))]
    log(f'  campus: {len(nm)} named roads (e.g. {", ".join(nm[:8])}); {len(trees)} mapped trees, '
        f'{sum(1 for t in trees if any(k in t.get("tags", {}) for k in ("species", "genus", "species:en", "taxon")))} with a species; '
        f'{len(lev)} buildings with levels or height')

# ---------------- photographs from Wikimedia Commons ----------------
API = 'https://commons.wikimedia.org/w/api.php'
SEARCH = ['Indian Institute of Science Main Building', 'IISc Main Building Bangalore', 'Indian Institute of Science night',
          'IISc Bangalore campus', 'Indian Institute of Science Bangalore tower', 'Jamsetji Tata statue Indian Institute of Science',
          'Indian Institute of Science campus road trees', 'IISc Gulmohar Marg']
def photos(max_files=70):
    titles = []
    for s_ in SEARCH:
        try:
            q = urllib.parse.urlencode({'action': 'query', 'list': 'search', 'srsearch': s_ + ' filetype:bitmap', 'srnamespace': 6, 'srlimit': 30, 'format': 'json'})
            r = json.loads(get(f'{API}?{q}'))
            for it in r.get('query', {}).get('search', []):
                if it['title'] not in titles: titles.append(it['title'])
        except Exception as e: log(f'  search "{s_}" failed: {e}')
        time.sleep(1)
    log(f'  Commons: {len(titles)} candidate files')
    p = os.path.join(KEEP, 'photos'); os.makedirs(p, exist_ok=True)
    meta, n = [], 0
    for i in range(0, len(titles), 20):
        q = urllib.parse.urlencode({'action': 'query', 'titles': '|'.join(titles[i:i + 20]), 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size',
                                    'iiurlwidth': 1600, 'format': 'json'})
        try: pages = json.loads(get(f'{API}?{q}')).get('query', {}).get('pages', {})
        except Exception as e: log(f'  imageinfo failed: {e}'); continue
        for pg in pages.values():
            ii = (pg.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata', {})
            url = ii.get('thumburl') or ii.get('url')
            if not url or n >= max_files: continue
            fn = f'{n:03d}.jpg'
            try:
                b = get(url); open(os.path.join(p, fn), 'wb').write(b); n += 1
                val = lambda k: (em.get(k, {}) or {}).get('value', '')
                meta.append({'file': fn, 'title': pg['title'], 'page': ii.get('descriptionurl'), 'licence': val('LicenseShortName'), 'artist': val('Artist'),
                             'date': val('DateTimeOriginal'), 'description': val('ImageDescription')[:400], 'size': [ii.get('width'), ii.get('height')]})
            except Exception as e: log(f'  {pg.get("title")}: {e}')
            time.sleep(0.5)
    json.dump(meta, open(os.path.join(p, 'photos.json'), 'w'), indent=1, ensure_ascii=False)
    log(f'  photos: {n} saved with their titles, authors and licences')

def pack():
    z = os.path.join(OUT, 'phase5_v5.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as Z:
        for root, _, files in os.walk(KEEP):
            for f in files: Z.write(os.path.join(root, f), os.path.relpath(os.path.join(root, f), OUT))
        Z.write(os.path.join(OUT, 'fetch_log_v5.txt'), 'fetch_log_v5.txt')
    log(f'packed {z} ({os.path.getsize(z) / 1e6:.1f} MB)')

if __name__ == '__main__':
    want = sys.argv[1:] or ['streets', 'campus', 'photos']
    log(f'Python {sys.version.split()[0]} on {sys.platform}; output in {OUT}')
    for k in want:
        t = time.time(); log(f'\n=== {k} ===')
        try: {'streets': streets, 'campus': campus, 'photos': photos}[k]()
        except Exception as e: log(f'  {k} failed: {type(e).__name__}: {e}')
        log(f'--- {k}: done in {time.time() - t:.0f} s')
    pack()
