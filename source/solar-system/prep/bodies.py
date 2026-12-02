"""Static data for the Sun, planets, dwarf planets and the textured moons -> data/bodies.json.
GM: JPL DE440 (gm_de440.tpc); radii: IAU 2015 via pck00011; geometric albedos: NASA/NSSDC fact sheets;
photometric models: Lunar-Lambert (McEwen 1991, 1996), Minnaert for giant planets; atmospheres: single scattering
with literature coefficients (Earth: Bruneton & Neyret 2008 / Hillaire 2020; Mars dust: Smith et al.; Titan haze:
Tomasko et al. 2005, tuned)."""
import json
rot = json.load(open('/home/claude/solar/data/rot.json'))['bodies']
def rad(i): r = rot.get(str(i), {}).get('RADII'); return r
B = []
def add(id, name, kind, parent=None, **k):
    d = dict(id=id, name=name, kind=kind, parent=parent); d.update(k)
    if 'radii' not in d and rad(id): d['radii'] = rad(id)
    B.append(d)
add(10, 'Sun', 'star', GM=132712440041.279419, radii=[695700, 695700, 695700], photo='sun',
    facts=dict(type='G2V main-sequence star', Teff='5772 K', L='3.828e26 W', age='4.6 billion years'))
add(199, 'Mercury', 'planet', 10, GM=22031.868551, p=0.142, photo='lunar', col=[0.55, 0.52, 0.48], L=[1, -0.019, 0.000242, -0.00000146])
# Venus: what the eye sees is the top of the sulphuric-acid cloud deck (~70 km), almost featureless in visible light;
# above it CO2 (Rayleigh, 2.5x air per molecule; ~30 mbar, 230 K at 70 km) and the upper haze. The surface is
# offered separately as Magellan radar (false colour).
add(299, 'Venus', 'planet', 10, GM=324858.592, p=0.689, photo='venus', k=0.75, col=[0.96, 0.92, 0.80], cloudTop=70, under='radar',
    underNote='Surface by radar (Magellan SAR): false colour; visible light shows only the cloud tops',
    atmo=dict(top=60, hR=5.0, bR=[0.55e-3, 1.1e-3, 2.4e-3], hM=5.0, bM=[0.010, 0.0095, 0.0085], aM=[0.0004, 0.0008, 0.0025], g=0.7))
add(399, 'Earth', 'planet', 10, GM=398600.435507, p=0.434, photo='earth', col=[0.30, 0.33, 0.40],
    atmo=dict(top=100, hR=8.0, bR=[5.802e-3, 13.558e-3, 33.1e-3], hM=1.2, bM=[3.996e-3, 3.996e-3, 3.996e-3], aM=[0.444e-3, 0.444e-3, 0.444e-3], g=0.8,
              oz=[0.650e-3, 1.881e-3, 0.085e-3], ozH=25.0, ozW=15.0))
add(301, 'Moon', 'moon', 399, GM=4902.800118, p=0.12, photo='lunar', col=[0.55, 0.53, 0.50], L=[1, -0.019, 0.000242, -0.00000146])
add(499, 'Mars', 'planet', 10, GM=42828.375816, p=0.170, photo='lunar', col=[0.72, 0.48, 0.32], L=[1, -0.010, 0.00012, -0.0000007],
    atmo=dict(top=110, hR=11.1, bR=[1.0e-4, 2.3e-4, 5.5e-4], hM=11.0, bM=[0.040, 0.034, 0.026], aM=[0.0016, 0.0035, 0.0080], g=0.65))
add(599, 'Jupiter', 'planet', 10, GM=126712764.1, p=0.538, photo='gas', k=0.92, col=[0.84, 0.77, 0.66], rings='jupiter')
add(699, 'Saturn', 'planet', 10, GM=37940584.8418, p=0.499, photo='gas', k=0.90, col=[0.89, 0.81, 0.64], rings='saturn')
add(799, 'Uranus', 'planet', 10, GM=5794556.4, p=0.488, photo='gas', k=0.80, col=[0.68, 0.84, 0.86], rings='uranus')
add(899, 'Neptune', 'planet', 10, GM=6836527.1, p=0.442, photo='gas', k=0.80, col=[0.58, 0.75, 0.86], rings='neptune')
add(999, 'Pluto', 'dwarf', 10, GM=869.6, p=0.52, photo='icy', col=[0.85, 0.75, 0.62],
    atmo=dict(top=250, hR=30.0, bR=[0.6e-5, 1.4e-5, 3.4e-5], hM=50.0, bM=[0.0, 0.0, 0.0], aM=[0, 0, 0], g=0.0))
add(2000001, 'Ceres', 'dwarf', 10, GM=62.6284, p=0.090, photo='lunar', col=[0.42, 0.41, 0.40], L=[1, -0.019, 0.000242, -0.00000146],
    el=dict(a=2.765552595034094, e=0.07969229514816586, i=10.58802780183462, om=80.24862682043221, w=73.29421453021587, ma=274.4193463761342, epoch=2461200.5))
add(2000004, 'Vesta', 'asteroid', 10, GM=17.288, p=0.4228, photo='lunar', col=[0.62, 0.58, 0.53], L=[1, -0.019, 0.000242, -0.00000146],
    el=dict(a=2.361, e=0.0902, i=7.14, om=103.70, w=151.47, ma=81.19, epoch=2461200.5))
# asteroids, comets' cousins and Kuiper-belt objects that spacecraft have visited (or radar has shaped): elements, size,
# albedo, spin and pole from JPL's Small-Body Database (queried 2026-11-27); shapes from data/shapes.json where available
import math
SB = json.load(open('/home/claude/solar/data/sbdb_targets.json')); F = {k: i for i, k in enumerate(SB['fields'])}
SHAPES = json.load(open('/home/claude/solar/data/shapes.json'))
NOTE = {
    '101955': ('Bennu', 'OSIRIS-REx (NASA) mapped it 2018-2021 and brought a sample to Earth in 2023', [0.36, 0.35, 0.34]),
    '162173': ('Ryugu', 'Hayabusa2 (JAXA) explored it 2018-2019 and brought a sample to Earth in 2020', [0.35, 0.34, 0.33]),
    '25143': ('Itokawa', 'Hayabusa (JAXA) landed in 2005 and returned the first asteroid sample in 2010', [0.62, 0.55, 0.45]),
    '433': ('Eros', 'NEAR Shoemaker (NASA) orbited it in 2000-2001 and landed on it', [0.63, 0.55, 0.44]),
    '16': ('Psyche', 'the metal-rich target of NASA\'s Psyche, due to arrive in 2029', [0.55, 0.54, 0.52]),
    '21': ('Lutetia', 'Rosetta (ESA) flew past in 2010', [0.50, 0.48, 0.45]),
    '2867': ('Šteins', 'Rosetta (ESA) flew past in 2008', [0.62, 0.60, 0.57]),
    '243': ('Ida', 'Galileo (NASA) flew past in 1993 and found its moon Dactyl', [0.60, 0.53, 0.44]),
    '951': ('Gaspra', 'Galileo (NASA) flew past in 1991: the first asteroid seen close up', [0.60, 0.53, 0.44]),
    '253': ('Mathilde', 'NEAR Shoemaker (NASA) flew past in 1997', [0.34, 0.33, 0.32]),
    '65803': ('Didymos', 'DART (NASA) struck its moonlet Dimorphos in 2022; ESA\'s Hera follows up', [0.55, 0.50, 0.43]),
    '99942': ('Apophis', 'passes 32,000 km from Earth on 13 April 2029; OSIRIS-APEX (NASA) will visit', [0.60, 0.54, 0.45]),
    '3200': ('Phaethon', 'parent of the Geminid meteors; target of DESTINY+ (JAXA)', [0.40, 0.40, 0.41]),
    '152830': ('Dinkinesh', 'Lucy (NASA) flew past in 2023 and found its contact-binary moon Selam', [0.58, 0.52, 0.44]),
    '52246': ('Donaldjohanson', 'Lucy (NASA) flew past in 2025', [0.45, 0.43, 0.41]),
    '486958': ('Arrokoth', 'New Horizons (NASA) flew past on 1 January 2019: the most distant world yet explored', [0.62, 0.42, 0.32]),
    '216': ('Kleopatra', 'a metal-rich "dog bone" with two moons; shape from radar and adaptive optics', [0.55, 0.53, 0.50]),
    '4179': ('Toutatis', 'Chang\'e 2 (CNSA) flew past in 2012; shape from radar', [0.62, 0.56, 0.47]),
    '1620': ('Geographos', 'shape from radar (Goldstone, 1994)', [0.62, 0.56, 0.47]),
    '6489': ('Golevka', 'shape from radar (Goldstone, Arecibo, 1995)', [0.55, 0.52, 0.48]),
    '4486': ('Mithra', 'shape from radar (2000)', [0.62, 0.56, 0.47]),
    '8567': ('1996 HW1', 'a contact binary; shape from radar (Arecibo, 2008)', [0.62, 0.56, 0.47]),
}
def radec2ecl(ra, dec):
    ra, dec = math.radians(ra), math.radians(dec); x, y, z = math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)
    e = math.radians(23.4392911); return [x, y * math.cos(e) + z * math.sin(e), -y * math.sin(e) + z * math.cos(e)]
def lb2ecl(l, b): l, b = math.radians(l), math.radians(b); return [math.cos(b) * math.cos(l), math.cos(b) * math.sin(l), math.sin(b)]
for r in SB['data']:
    pdes = r[F['pdes']]
    if pdes in ('1', '4'):                     # Ceres and Vesta are already here: add their missions and Vesta's shape
        b = next(x for x in B if x['id'] == 2000000 + int(pdes))
        b['facts'] = {'Explored by': 'Dawn (NASA), ' + ('2015-2018' if pdes == '1' else '2011-2012')}
        if str(b['id']) in SHAPES: b['shape'] = SHAPES[str(b['id'])]
        continue
    if pdes not in NOTE: continue
    nm, note, col = NOTE[pdes]; num = int(pdes); bid = 2000000 + num
    ext = r[F['extent']]; dia = r[F['diameter']]
    radii = None
    if ext:
        try:
            v = [float(x) for x in ext.replace(' ', '').split('x')]
            if len(v) == 3: radii = [v[0] / 2, v[1] / 2, v[2] / 2]
            elif len(v) == 2: radii = [v[0] / 2, v[0] / 2, v[1] / 2]
        except ValueError: pass
    if not radii: d = float(dia) if dia else {'486958': 18.0}.get(pdes, 1.0); radii = [d / 2] * 3
    if pdes == '486958': radii = [18.0, 10.0, 5.0]           # the contact binary's overall size (Spencer et al. 2020)
    if pdes == '4179': radii = [2.13, 1.015, 0.85]
    d = dict(id=bid, name=nm, kind='kbo' if pdes == '486958' else 'asteroid', parent=10, p=float(r[F['albedo']]) if r[F['albedo']] else (0.06 if col[0] < 0.4 else 0.2),
             photo='lunar', col=col, radii=radii, el=dict(a=float(r[F['a']]), e=float(r[F['e']]), i=float(r[F['i']]), om=float(r[F['om']]), w=float(r[F['w']]), ma=float(r[F['ma']]), epoch=float(r[F['epoch']])),
             facts={'Explored': note}, H=float(r[F['H']]), L=[1, -0.019, 0.000242, -0.00000146])
    if pdes == '101955':   # SBDB's Bennu solution is for 2011: osculating elements for 2026-11-27 from JPL Horizons instead
        d['el'] = dict(a=1.125923670360482, e=0.2036669615698311, i=6.032988124622948, om=1.965586826129108, w=66.40256379955457, ma=213.5332045418612, epoch=2461371.5)
    if r[F['GM']]: d['GM'] = float(r[F['GM']])
    if r[F['rot_per']]: d['spinH'] = float(r[F['rot_per']])
    pole = r[F['pole']]
    if pole:
        try:
            if '/' in pole: a_, b_ = pole.split('/'); d['poleEcl'] = radec2ecl(float(a_), float(b_))
            else: a_, b_ = pole.replace('degrees', '').split(','); d['poleEcl'] = lb2ecl(float(a_), float(b_))
        except ValueError: pass
    if str(bid) in SHAPES: d['shape'] = SHAPES[str(bid)]; d['R'] = None
    B.append(d)
# the textured or named moons: photometry and colour (geometric albedos, NASA/JPL)
MO = {401: (0.071, 'lunar', [0.42, 0.39, 0.36]), 402: (0.068, 'lunar', [0.45, 0.42, 0.39]),
      501: (0.63, 'icy', [0.92, 0.86, 0.55]), 502: (0.67, 'icy', [0.85, 0.80, 0.72]), 503: (0.43, 'icy', [0.62, 0.58, 0.52]), 504: (0.22, 'lunar', [0.45, 0.41, 0.36]),
      505: (0.09, 'lunar', [0.55, 0.30, 0.20]), 506: (0.05, 'lunar', [0.45, 0.42, 0.40]),
      601: (0.962, 'icy', [0.80, 0.80, 0.80]), 602: (1.375, 'icy', [0.97, 0.98, 1.0]), 603: (1.229, 'icy', [0.92, 0.92, 0.92]), 604: (0.998, 'icy', [0.88, 0.88, 0.87]),
      605: (0.949, 'icy', [0.86, 0.85, 0.83]), 606: (0.22, 'titan', [0.88, 0.62, 0.30]), 607: (0.30, 'lunar', [0.70, 0.64, 0.55]), 608: (0.30, 'icy', [0.60, 0.55, 0.48]),
      609: (0.06, 'lunar', [0.35, 0.34, 0.33]), 610: (0.71, 'icy', [0.80, 0.80, 0.80]), 611: (0.73, 'icy', [0.80, 0.80, 0.80]),
      701: (0.53, 'icy', [0.70, 0.70, 0.70]), 702: (0.26, 'icy', [0.45, 0.45, 0.45]), 703: (0.35, 'icy', [0.60, 0.58, 0.56]), 704: (0.31, 'icy', [0.58, 0.55, 0.52]), 705: (0.32, 'icy', [0.62, 0.62, 0.62]),
      801: (0.76, 'icy', [0.90, 0.85, 0.82]), 802: (0.16, 'lunar', [0.50, 0.50, 0.50]), 808: (0.10, 'lunar', [0.40, 0.40, 0.40]),
      901: (0.38, 'icy', [0.62, 0.60, 0.58]), 902: (0.56, 'icy', [0.8, 0.8, 0.8]), 903: (0.83, 'icy', [0.85, 0.85, 0.85])}
facts75 = {  # NASA EP-122 (1975), Table 1: what was known then
    199: dict(R75=2420, moons75=0), 299: dict(R75=6100, moons75=0), 399: dict(R75=6378, moons75=1), 499: dict(R75=3380, moons75=2),
    599: dict(R75=71600, moons75=12), 699: dict(R75=60400, moons75=10), 799: dict(R75=25900, moons75=5), 899: dict(R75=24750, moons75=2), 999: dict(R75=3200, moons75=0)}
for b in B:
    if b['id'] in facts75: b['ep122'] = facts75[b['id']]
# Titan: an orange haze ball (Tomasko et al. 2005; Cassini ISS true colour): the opaque haze at ~120 km is drawn as the
# 'cloud top', with absorbing haze above (blue absorbed: orange), a detached high haze of small particles (blue limb), and
# the surface offered separately as the Cassini ISS 938 nm map (near-infrared, false colour)
MX = {606: dict(cloudTop=120, k=0.75, under='ir', underNote='Surface in near-infrared (Cassini ISS 938 nm window): not visible to the eye',
                atmo=dict(top=480, hR=75.0, bR=[0.5e-4, 1.2e-4, 2.6e-4], hM=65.0, bM=[0.0035, 0.0030, 0.0024], aM=[0.0004, 0.0012, 0.0035], g=0.65))}
json.dump(dict(bodies=B, moonPhoto={str(k): dict(p=v[0], photo=v[1], col=v[2], **({'x': MX[k]} if k in MX else {})) for k, v in MO.items()}), open('/home/claude/solar/data/bodies.json', 'w'), separators=(',', ':'))
print(len(B), 'bodies;', [b['name'] for b in B])
