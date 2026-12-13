"""Download the Cassini ISS WAC calibrated frames (PDS Ring-Moon Systems Node, CISSCAL I/F) and NAIF kernels for W6-SAT
amendment 5 (R3b): the fit sets and the three held-out sets, chosen from OPUS metadata only (lit face, RED/GRN/BL1,
the frame's ring radius range covering 76,000-137,000 km)."""
import json, os, re, sys, collections, urllib.request
S = os.path.expanduser('~/web_within_tmp/saturn/'); RAW = S + 'rings/raw_r3b/'; KER = S + 'hex/kernels/'
SETS = {  # set name -> (role, dates, max frames per filter per date)
    'p02_2013-06-27': ('fit', ['2013-06-27'], 12), 'p07_2013-06-03': ('fit', ['2013-06-03'], 4),
    'p52_2016-04-25': ('fit', ['2016-04-25', '2016-04-26'], 3), 'p80_2016-03-23': ('fit', ['2016-03-23', '2016-03-24', '2016-03-25'], 4),
    'T1_2016-03-27': ('test', ['2016-03-27'], 4), 'T2_2016-10-11': ('test', ['2016-10-11'], 4), 'T3_2007-06-12': ('test', ['2007-06-12'], 4)}
rows = []
for fn in ('opus_rings_verylowphase.json', 'opus_rings_midphase.json'):
    d = json.load(open(S + fn)); rows += [dict(zip(d['columns'], r)) for r in d['page']]
def ok(r):
    try:
        return (r['Filter [Cassini ISS]'] in ('RED', 'GRN', 'BL1') and float(r['Observed Ring Radius (Min) [Ring] (km)']) <= 76000
                and float(r['Observed Ring Radius (Max) [Ring] (km)']) >= 137000
                and float(r['Observer Ring Elevation (Min) [Ring] (degrees)']) * float(r['Solar Ring Elevation (Min) [Ring] (degrees)']) > 0)
    except Exception: return False
seen = set(); plan = []
for name, (role, dates, nmax) in SETS.items():
    for day in dates:
        for f in ('RED', 'GRN', 'BL1'):
            c = sorted({r['OPUS ID']: r for r in rows if ok(r) and r['Observation Start Time (YMDhms)'].startswith(day) and r['Filter [Cassini ISS]'] == f}.values(),
                       key=lambda r: r['Observation Start Time (YMDhms)'])
            if len(c) > nmax: c = [c[int(round(i * (len(c) - 1) / (nmax - 1)))] for i in range(nmax)] if nmax > 1 else c[:1]
            for r in c:
                if r['OPUS ID'] in seen: continue
                seen.add(r['OPUS ID']); plan.append((name, role, r))
json.dump([dict(set=n, role=ro, **r) for n, ro, r in plan], open(RAW + 'plan.json', 'w'), indent=0)
print('frames', len(plan), collections.Counter((n, r['Filter [Cassini ISS]']) for n, ro, r in plan), flush=True)
def get(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 0: return
    tmp = out + '.part'; urllib.request.urlretrieve(url, tmp); os.replace(tmp, out)
for n, ro, r in plan:
    spec = r['Primary File Spec']; base = spec.rsplit('/', 1)[1].replace('.IMG', '')
    os.makedirs(RAW + n, exist_ok=True)
    try:   # the calibrated products' URLs as OPUS's files API lists them
        urls = json.load(urllib.request.urlopen('https://opus.pds-rings.seti.org/opus/api/files/%s.json' % r['OPUS ID'], timeout=120))['data'][r['OPUS ID']]['coiss_calib']
    except Exception as e:
        print('FAILED files API', r['OPUS ID'], e, flush=True); continue
    for u in urls:
        try: get(u, RAW + n + '/' + u.rsplit('/', 1)[1])
        except Exception as e: print('FAILED', u, e, flush=True)
    print('got', n, base, r['Filter [Cassini ISS]'], flush=True)
# kernels covering each frame's day of year
import time
def retry(f, *a, n=6):                       # NAIF's server drops some TLS handshakes (14 Dec 2026): try again, with a pause
    for i in range(n):
        try: return f(*a)
        except Exception as e:
            print('retry', i + 1, e, flush=True); time.sleep(10 * (i + 1))
    raise RuntimeError('gave up after %d tries' % n)
def listing(sub, pat):
    h = retry(lambda: urllib.request.urlopen('https://naif.jpl.nasa.gov/pub/naif/CASSINI/kernels/' + sub + '/', timeout=120).read().decode())
    return sorted(set(re.findall(pat, h)))
spks = listing('spk', r'href="(\d{6}R_SCPSE_(\d{5})_(\d{5})\.bsp)"'); cks = listing('ck', r'href="((\d{5})_(\d{5})ra\.bc)"')
need = set()
for n, ro, r in plan:
    t = r['Observation Start Time (YMDhms)']; import datetime
    dt = datetime.datetime.fromisoformat(t[:19]); key = int(dt.strftime('%y%j'))
    for lst in (spks, cks):
        hit = [k for k in lst if int(k[1]) <= key <= int(k[2])]
        if hit: need.add(hit[-1][0])
        else: print('NO KERNEL for', t, flush=True)
for k in sorted(need):
    sub = 'spk' if k.endswith('.bsp') else 'ck'
    retry(get, 'https://naif.jpl.nasa.gov/pub/naif/CASSINI/kernels/%s/%s' % (sub, k), KER + k); print('kernel', k, flush=True)
json.dump(sorted(need), open(RAW + 'kernels.json', 'w')); print('done', flush=True)
