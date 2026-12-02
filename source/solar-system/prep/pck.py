"""Parse NAIF pck00011.tpc (IAU WGCCRE 2015 rotation models, Archinal et al. 2018) into JSON for the page.
Only assignments inside \\begindata ... \\begintext blocks count (the kernel also quotes older values in comments)."""
import re, json
txt = open('/home/claude/solar/data/pck00011.tpc').read()
data, on = [], False
for line in txt.splitlines():
    s = line.strip()
    if s.startswith('\\begindata'): on = True; continue
    if s.startswith('\\begintext'): on = False; continue
    if on: data.append(line)
blob = '\n'.join(data)
# KEY = ( v v v ) or KEY = v ; values may span lines; D exponents
vals = {}
for m in re.finditer(r"([A-Z0-9_]+)\s*(\+?=)\s*(\([^)]*\)|[^\s]+)", blob):
    key, op, raw = m.group(1), m.group(2), m.group(3)
    nums = [float(x.replace('D', 'E').replace('d', 'e')) for x in re.findall(r"[-+]?\d*\.?\d+(?:[EeDd][-+]?\d+)?", raw.strip('()'))]
    if op == '+=': vals.setdefault(key, []).extend(nums)
    else: vals[key] = nums
bodies = {}
for k, v in vals.items():
    m = re.match(r"BODY(\d+)_(POLE_RA|POLE_DEC|PM|NUT_PREC_RA|NUT_PREC_DEC|NUT_PREC_PM|RADII|LONG_AXIS|NUT_PREC_ANGLES|GM|MAX_PHASE_DEGREE)$", k)
    if not m: continue
    bodies.setdefault(m.group(1), {})[m.group(2)] = v
out = {'note': 'IAU WGCCRE 2015 (Archinal et al. 2018) via NAIF pck00011.tpc. RA/DEC: a0 + a1*T + a2*T^2 (deg, T = Julian centuries TDB from J2000) + sum NRA_i sin(A_i), sum NDEC_i cos(A_i); PM: W0 + W1*d + W2*d^2 (deg, d = days) + sum NPM_i sin(A_i); A_i = c0 + c1*T from the barycentre system NUT_PREC_ANGLES (pairs).',
       'bodies': bodies}
json.dump(out, open('/home/claude/solar/data/rot.json', 'w'), separators=(',', ':'))
for b in ['10', '199', '299', '301', '399', '499', '599', '699', '799', '899', '999', '501', '606', '801', '3', '5', '8']:
    print(b, {k: (v if len(v) < 8 else v[:8] + ['...%d' % len(v)]) for k, v in bodies.get(b, {}).items()})
