"""Saturn's rings at ~1 km radial resolution: normal optical depth from 66,900 to 140,600 km.
What is measured and placed where it was measured: the ring boundaries, gaps and ringlets (Colwell et al. 2009, French et
al. 2016 'Noncircular features in Saturn's rings III'), the C-ring plateaus, the B-ring regions B1-B5 with their typical
optical depths, the Cassini Division's gaps and ramp, the A ring's Encke and Keeler gaps and outer edge, the F ring.
What is computed from physics: the spiral density waves that the moons raise at their inner Lindblad resonances
(Janus/Epimetheus, Mimas, Pan, Atlas, Prometheus, Pandora). Each resonance radius is solved with Saturn's J2 and J4
(m(Omega - n_s) = kappa); the wave's wavenumber grows linearly away from it, k = D (r - r_L) / (2 pi G sigma r_L), with
D = 3 (m-1) Omega^2 and sigma the ring's surface density (Shu 1984; Tiscareno et al. 2007), so its wavelength shrinks
from tens of km to ~1 km before it damps. What is generated: the B ring's irregular structure (100-1000 km, Colwell et
al. 2009), the fine 1-50 km texture of every region, in the statistics the occultations show - NOT the observed profile,
which would replace it when the Cassini RSS/UVIS profiles are fetched (PDS Ring-Moon Systems Node).
Writes data/rings_saturn.json (4096 samples, for far views) and data/rings_saturn_hi.b64.txt (65536 samples, uint16)."""
import json, base64, numpy as np
rng = np.random.default_rng(7)
Rin, Rout, N = 66900.0, 140600.0, 65536
r = np.linspace(Rin, Rout, N); dr = r[1] - r[0]
GM, RS, J2, J4, G = 37931207.7, 60330.0, 16290.7e-6, -935.8e-6, 6.674e-20      # km^3/s^2, km, -, -, km^3/(kg s^2)

def omega2(x):  return GM / x**3 * (1 + 1.5 * J2 * (RS / x)**2 - 15 / 8 * J4 * (RS / x)**4)
def kappa2(x):  return GM / x**3 * (1 - 1.5 * J2 * (RS / x)**2 + 45 / 8 * J4 * (RS / x)**4)
def ilr(a_sat, m):
    ns = np.sqrt(omega2(a_sat)); lo, hi = 60000.0, a_sat
    for _ in range(80):                                  # m (Omega - n_s) = kappa, Omega falls outward
        mid = 0.5 * (lo + hi); f = m * (np.sqrt(omega2(mid)) - ns) - np.sqrt(kappa2(mid))
        lo, hi = (mid, hi) if f > 0 else (lo, mid)
    return 0.5 * (lo + hi)

tau = np.zeros(N)
def band(a, b, t):
    m = (r >= a) & (r < b); tau[m] = t; return m
def ramp(a, b, t0, t1):
    m = (r >= a) & (r < b); tau[m] = t0 + (t1 - t0) * (r[m] - a) / (b - a)
def ringlet(c, w, t):                                    # a narrow ringlet: flat top, sharp edges
    m = np.abs(r - c) < w / 2; tau[m] = np.maximum(tau[m], t)
def gap(a, b):
    tau[(r >= a) & (r < b)] = 0.0

# ---------------- measured structure (km; optical depths typical of the occultation profiles)
band(66900, 74490, 0.002)                                # D ring (dusty)
band(74490, 92000, 0.08)                                 # C ring background
ramp(74490, 77000, 0.03, 0.08)
for a, b, t in [(84630, 85080, 0.35), (85660, 86050, 0.42), (86370, 86590, 0.30), (88710, 89190, 0.45),
                (89290, 89780, 0.33), (89930, 90200, 0.42), (90620, 91000, 0.38), (91000, 91450, 0.25)]: band(a, b, t)   # plateaus
ramp(91450, 92000, 0.12, 0.6)                            # the C-ring ramp into the B ring
gap(77780, 77960); ringlet(77871, 25, 0.9)               # Colombo gap and the Titan ringlet
gap(87342, 87612); ringlet(87510, 64, 1.1)               # Maxwell gap and ringlet
gap(88690, 88720); ringlet(88713, 16, 0.6)               # Bond gap and ringlet (1.470 R_S)
gap(90195, 90220); ringlet(90210, 15, 0.5)               # Dawes gap and ringlet (1.495 R_S)
# B ring: B1 92,000-99,000, B2 99,000-104,500, B3 (core, opaque) 104,500-110,000, B4 110,000-115,200, B5 to the edge
ramp(92000, 99000, 1.1, 1.8); band(99000, 104500, 2.8); band(104500, 110000, 5.5); band(110000, 115200, 3.2); band(115200, 117516, 2.2)
# Cassini Division (117,516 - 122,050): gaps, ringlets, the ramp
band(117516, 122050, 0.10)
gap(117516, 118183); ringlet(117815, 20, 1.2)            # Huygens gap and ringlet
ringlet(117930, 8, 0.15)                                  # the Strange ringlet
gap(118183, 118257); ringlet(118228, 14, 0.3)            # Herschel gap and ringlet
gap(118589, 118630); gap(118931, 118969); gap(119403, 119406)   # Russell, Jeffreys, Kuiper gaps
gap(119845, 120086); ringlet(119967, 40, 0.35)           # Laplace gap and ringlet
gap(120236, 120246); gap(120305, 120318)                 # Bessel, Barnard gaps
ramp(120900, 122050, 0.10, 0.45)                         # the Cassini Division ramp
# A ring
ramp(122050, 124000, 0.45, 0.95); band(124000, 127500, 0.9); ramp(127500, 131000, 0.9, 0.62); band(131000, 133423, 0.58)
gap(133423, 133745)                                      # Encke gap (Pan), with its dusty ringlets
for c in (133480, 133589, 133695): ringlet(c, 6, 0.04)
band(133745, 136485, 0.55); gap(136485, 136527)          # Keeler gap (Daphnis)
band(136527, 136770, 0.45); band(136770, 139000, 0.0)    # the outer edge, held by the Janus/Epimetheus 7:6 resonance
# F ring: the core (~1 km wide, tau up to ~1) and its dusty strands
f = 0.9 * np.exp(-0.5 * ((r - 140221) / 1.5)**2) + 0.08 * np.exp(-0.5 * ((r - 140221) / 25)**2) + 0.01 * np.exp(-0.5 * ((r - 140221) / 300)**2)
for c in (140100, 140170, 140290, 140350): f += 0.03 * np.exp(-0.5 * ((r - c) / 6)**2)
tau = np.maximum(tau, f)
base = tau.copy()

# ---------------- generated texture in the occultations' statistics (log-normal, 1/f between ~1 and ~1000 km)
def noise(lmin, lmax, slope=1.0):
    n = rng.standard_normal(N); F = np.fft.rfft(n); k = np.fft.rfftfreq(N, dr)
    w = np.where((k > 1 / lmax) & (k < 1 / lmin), (np.maximum(k, 1e-9) * lmax) ** (-slope / 2), 0)
    x = np.fft.irfft(F * w, N); return x / x.std()
nB = noise(80, 1500, 1.3)                                # B ring irregular structure
nF = noise(1.5, 60, 0.8)                                 # fine texture everywhere
reg = lambda a, b, s: np.clip(np.minimum((r - a) / s, (b - r) / s), 0, 1)
lnmod = 0.55 * nB * reg(92300, 117300, 200) * np.where((r > 104500) & (r < 110000), 0.5, 1.0) + 0.16 * nF * (base > 0.02)
lnmod += 0.12 * noise(20, 400, 1.0) * reg(74600, 91900, 50)            # C ring background undulations
tau = base * np.exp(lnmod - 0.5 * (lnmod.std())**2 * 0)
tau = np.where(base > 4.5, np.maximum(tau, 3.5), tau)      # the B-ring core stays opaque

# ---------------- density waves from the moons' inner Lindblad resonances
moons = {  # semi-major axis (km), first and last m, amplitude, damping length (km)
    'Janus':      (151460, 2, 7, 0.85, 160), 'Epimetheus': (151410, 2, 7, 0.45, 120),
    'Prometheus': (139380, 4, 40, 0.55, 70), 'Pandora': (141720, 4, 32, 0.45, 60),
    'Atlas':      (137670, 10, 40, 0.18, 30), 'Pan': (133584, 12, 40, 0.10, 20),
}
def sigma_at(x):                                         # surface density (kg/km^2): A ring ~40 -> 25 g/cm^2, B ~70, C ~3
    g = np.where(x > 122000, 40 - 15 * (x - 122000) / 14800, np.where(x > 92000, 70, 3.0))
    return g * 1e7                                       # 1 g/cm^2 = 1e7 kg/km^2
waves = []
def add_wave(rL, m, A, xd, name):
    if not (74500 < rL < 136770): return
    sg = sigma_at(rL); W2 = omega2(rL); D = 3 * (m - 1) * W2
    x = r - rL; on = (x > 0) & (x < 4 * xd)
    if base[np.searchsorted(r, rL)] < 0.05: return        # inside a gap: no ring to carry it
    ph = D * x[on]**2 / (4 * np.pi * G * sg * rL)
    lam1 = np.sqrt(4 * np.pi**2 * G * sg * rL / D * 2)   # first wavelength (km)
    env = A * (1 - np.exp(-(x[on] / (0.8 * lam1))**2)) * np.exp(-(x[on] / xd)**3)
    c = np.cos(ph); shape = (c + 0.25) / (1 - 0.55 * c)    # nonlinear: sharp crests, broad troughs
    tau[on] *= np.clip(1 + env * shape * 0.6, 0.05, 4)
    waves.append((name, m, round(float(rL), 1), round(float(lam1), 1)))
for name, (a, m0, m1, A, xd) in moons.items():
    for m in range(m0, m1 + 1):
        add_wave(ilr(a, m), m, A * (1.0 if m < 12 else 12.0 / m), xd * (1.0 if m < 10 else 0.7), name)
add_wave(132300.0, 5, 0.9, 150, 'Mimas 5:3')              # second order, observed at 132,300 km
add_wave(ilr(185540, 2), 2, 0.6, 80, 'Mimas 2:1')         # (falls at the B ring's outer edge)
print('density waves:', len(waves))
for w in sorted(waves, key=lambda w: w[2])[:60]: print('  ', w)

tau = np.clip(tau, 0, 7.5)
# ---------------- outputs
q = np.round(np.sqrt(tau / 8.0) * 65535).astype('<u2')
open('/home/claude/solar/data/rings_saturn_hi.b64.txt', 'w').write(base64.b64encode(q.tobytes()).decode())
# the 4096-sample profile (far views): the mean over each bin
t4 = tau.reshape(4096, 16).mean(1)
old = json.load(open('/home/claude/solar/data/rings_saturn.json'))
col = np.array(old['col']).reshape(-1, 4)
json.dump(dict(Rin=Rin, Rout=Rout, src='ring boundaries, gaps and ringlets as measured (Colwell et al. 2009, French et al. 2016); density waves computed at the moons\' resonances; fine texture generated',
               tau=[round(float(x), 5) for x in t4], col=[round(float(x), 3) for x in col.ravel()], hi='data/rings_saturn_hi.b64.txt', hiN=N),
          open('/home/claude/solar/data/rings_saturn.json', 'w'), separators=(',', ':'))
print('tau mean %.3f  A %.2f  B %.2f  C %.3f  CD %.3f' % (tau.mean(), tau[(r > 124000) & (r < 133000)].mean(), tau[(r > 99000) & (r < 115000)].mean(),
      tau[(r > 77000) & (r < 90000)].mean(), tau[(r > 118300) & (r < 120900)].mean()))
