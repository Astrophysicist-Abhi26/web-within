"""W6-SAT amendment 6: the replacement low-phase fit sets (all RED, GRN, BL1 wide-angle frames in OPUS with phase < 12 deg
on the lit face on 2005-05-20 and 2013-01-07) and their NAIF kernels; calibrated products from the URLs OPUS's files API
lists. The 2013-06-03 and 2013-06-27 sets (no usable ring pixels) are moved aside, not deleted."""
import json, os, re, time, datetime, collections, urllib.request, shutil
S = os.path.expanduser('~/web_within_tmp/saturn/'); RAW = S + 'rings/raw_r3b/'; KER = S + 'hex/kernels/'
SETS = {'p07b_2005-05-20': '2005-05-20', 'p06_2013-01-07': '2013-01-07'}
os.makedirs(RAW + 'unusable/', exist_ok=True)
for old in ('p02_2013-06-27', 'p07_2013-06-03'):
    if os.path.isdir(RAW + old): shutil.move(RAW + old, RAW + 'unusable/' + old)
d = json.load(open(S + 'opus_rings_verylowphase.json')); rows = [dict(zip(d['columns'], r)) for r in d['page']]
def lit(r):
    try: return float(r['Observer Ring Elevation (Min) [Ring] (degrees)']) * float(r['Solar Ring Elevation (Min) [Ring] (degrees)']) > 0
    except Exception: return False
plan = [(n, r) for n, day in SETS.items() for r in rows if r['Observation Start Time (YMDhms)'].startswith(day)
        and r['Filter [Cassini ISS]'] in ('RED', 'GRN', 'BL1') and lit(r)]
plan = list({r['OPUS ID']: (n, r) for n, r in plan}.values())
json.dump([dict(set=n, **r) for n, r in plan], open(RAW + 'plan6.json', 'w'), indent=0)
print('frames', len(plan), collections.Counter((n, r['Filter [Cassini ISS]']) for n, r in plan), flush=True)
def retry(f, *a, n=6):
    for i in range(n):
        try: return f(*a)
        except Exception as e: print('retry', i + 1, e, flush=True); time.sleep(10 * (i + 1))
    raise RuntimeError('gave up')
def get(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0: return
    tmp = out + '.part'
    with urllib.request.urlopen(url, timeout=300) as r, open(tmp, 'wb') as o:
        while True:
            b = r.read(1 << 20)
            if not b: break
            o.write(b)
    os.replace(tmp, out)
def one(nr):
    n, r = nr; os.makedirs(RAW + n, exist_ok=True)
    urls = retry(lambda: json.load(urllib.request.urlopen('https://opus.pds-rings.seti.org/opus/api/files/%s.json' % r['OPUS ID'], timeout=120))['data'][r['OPUS ID']]['coiss_calib'])
    for u in urls: retry(get, u, RAW + n + '/' + u.rsplit('/', 1)[1])
    print('got', n, r['OPUS ID'], r['Filter [Cassini ISS]'], flush=True)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: list(ex.map(one, plan))          # four downloads at a time
def listing(sub, pat):
    h = retry(lambda: urllib.request.urlopen('https://naif.jpl.nasa.gov/pub/naif/CASSINI/kernels/' + sub + '/', timeout=120).read().decode())
    return sorted(set(re.findall(pat, h)))
spks = listing('spk', r'href="(\d{6}R_SCPSE_(\d{5})_(\d{5})\.bsp)"'); cks = listing('ck', r'href="((\d{5})_(\d{5})ra\.bc)"')
need = set()
for n, r in plan:
    key = int(datetime.datetime.fromisoformat(r['Observation Start Time (YMDhms)'][:19]).strftime('%y%j'))
    for lst in (spks, cks):
        hit = [k for k in lst if int(k[1]) <= key <= int(k[2])]
        if hit: need.add(hit[-1][0])
        else: print('NO KERNEL for', r['Observation Start Time (YMDhms)'], flush=True)
for k in sorted(need):
    sub = 'spk' if k.endswith('.bsp') else 'ck'
    retry(get, 'https://naif.jpl.nasa.gov/pub/naif/CASSINI/kernels/%s/%s' % (sub, k), KER + k); print('kernel', k, flush=True)
print('done', flush=True)
