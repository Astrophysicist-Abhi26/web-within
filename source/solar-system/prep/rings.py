"""Ring profiles for the page: normal optical depth and colour (+ dust fraction) vs radius.
Saturn: the Cassini radio-occultation profile (Rev 7, X band, 1 km resolution; Marouf et al., PDS CORSS_8001) when it is
available, otherwise boundaries and typical optical depths from the literature (Cuzzi et al. 2009; Colwell et al. 2009);
D, F rings and the dusty edges added. Uranus: the narrow rings (French et al. 1991; Elliot & Nicholson 1984).
Neptune and Jupiter: faint dusty rings (de Pater et al. 2018; Ockert-Bell et al. 1999)."""
import json, os, numpy as np
N = 4096
def save(name, Rin, Rout, tau, col, src=''):
    json.dump(dict(Rin=Rin, Rout=Rout, src=src, tau=[round(float(x), 5) for x in tau], col=[round(float(x), 3) for x in col.ravel()]),
              open('/home/claude/solar/data/rings_%s.json' % name, 'w'), separators=(',', ':'))
    print(name, Rin, Rout, 'tau max %.2f mean %.3f' % (tau.max(), tau.mean()))
# ---------- Saturn
Rin, Rout = 66900.0, 140600.0
r = np.linspace(Rin, Rout, N)
tau = np.zeros(N); col = np.zeros((N, 4))
def band(a, b, t): m = (r >= a) & (r < b); tau[m] = t; return m
band(66900, 74510, 0.002)                                   # D ring (dusty)
band(74658, 92000, 0.10)                                    # C ring
for a, b, t in [(84700, 85300, 0.35), (85700, 86100, 0.4), (86400, 86800, 0.35), (88700, 89200, 0.4), (89300, 89800, 0.3), (90200, 90600, 0.35)]: band(a, b, t)   # C-ring plateaus
band(77790, 77950, 0.0); band(87491, 87761, 0.0); r_mx = (r > 87590) & (r < 87655); tau[r_mx] = 1.0   # Colombo, Maxwell gaps (+ ringlet)
band(92000, 99000, 1.4); band(99000, 104000, 2.6); band(104000, 110000, 4.5); band(110000, 115000, 3.2); band(115000, 117580, 1.8)   # B ring
band(117580, 122170, 0.12); band(117680, 118000, 0.0); band(120000, 120300, 0.2)       # Cassini Division, Huygens gap
band(122170, 126000, 0.6); band(126000, 131000, 0.75); band(131000, 136775, 0.55)       # A ring
band(133423, 133745, 0.0); band(136485, 136527, 0.0)                                    # Encke, Keeler gaps
fr = np.exp(-0.5 * ((r - 140221) / 20) ** 2) * 0.5 + np.exp(-0.5 * ((r - 140221) / 300) ** 2) * 0.01; tau = np.maximum(tau, fr)   # F ring
src = 'ring boundaries and optical depths from Cuzzi et al. 2009 and Colwell et al. 2009'
tab = '/home/claude/solar/data/raw/rings_rss_rev007_x43_tau01km.tab'
if os.path.exists(tab):
    d = np.loadtxt(tab, delimiter=',', usecols=(0, 6, 8))
    rr, tt, thr = d[:, 0], d[:, 6 - 6 + 1], d[:, 2]
    tt = np.where(tt >= thr, thr * 1.5, tt)                # saturated: optical depth above the measurable threshold
    m = (r >= rr.min()) & (r <= rr.max())
    # average the 250 m samples into the page's bins
    edges = np.concatenate([r - (r[1] - r[0]) / 2, [r[-1] + (r[1] - r[0]) / 2]]); idx = np.digitize(rr, edges) - 1
    acc = np.bincount(idx[(idx >= 0) & (idx < N)], weights=tt[(idx >= 0) & (idx < N)], minlength=N); cnt = np.bincount(idx[(idx >= 0) & (idx < N)], minlength=N)
    prof = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    keep = m & np.isfinite(prof) & (r > 74490) & (r < 136800)
    tau[keep] = np.clip(prof[keep], 0, 8); src = 'Cassini RSS Rev 7 X43 occultation (PDS CORSS_8001)'
# colours (Cassini ISS true colour; Cuzzi et al. 2009): C ring and Cassini Division darker and greyer, B ring warm tan,
# A ring paler; the D, F rings and gap edges dusty (forward scattering)
c = np.tile([0.80, 0.72, 0.60, 0.0], (N, 1))
c[(r < 92000)] = [0.62, 0.57, 0.50, 0.15]
c[(r >= 92000) & (r < 117580)] = [0.86, 0.75, 0.60, 0.0]
c[(r >= 117580) & (r < 122170)] = [0.62, 0.58, 0.53, 0.2]
c[(r >= 122170) & (r < 136800)] = [0.80, 0.74, 0.66, 0.05]
c[(r < 74510)] = [0.70, 0.66, 0.62, 0.9]; c[(r > 137000)] = [0.75, 0.72, 0.68, 0.9]
save('saturn', Rin, Rout, tau, c, src); print('  source:', src)
# ---------- Uranus (radius km, width km, optical depth)
Rin, Rout = 37800.0, 52200.0; r = np.linspace(Rin, Rout, N); dr = r[1] - r[0]
tau = np.zeros(N)
U = [(41837, 1.5, 0.3), (42234, 2.0, 0.5), (42571, 2.0, 0.3), (44718, 7.2, 0.4), (45661, 8.2, 0.3), (47176, 1.6, 0.25), (47627, 3.8, 1.4), (48300, 6.1, 0.4), (50023, 2.0, 0.1), (51149, 58.0, 1.0)]
for R, w, t in U:
    eq = w * t; sig = max(w, 1.2 * dr) / 2.355; tau += eq / (sig * np.sqrt(2 * np.pi)) * np.exp(-0.5 * ((r - R) / sig) ** 2)
tau += 1e-4 * ((r > 47176 - 30) & (r < 47176 + 30))           # eta's broad component
tau += 2e-5 * ((r > 38000) & (r < 41000))                     # zeta (1986U2R), dusty
c = np.tile([0.30, 0.30, 0.31, 0.05], (N, 1))                  # very dark particles (albedo ~0.02)
c[(r > 38000) & (r < 41000)] = [0.5, 0.5, 0.55, 0.9]
save('uranus', Rin, Rout, tau, c, 'narrow rings from stellar occultations (French et al. 1991)')
# ---------- Neptune
Rin, Rout = 40000.0, 64000.0; r = np.linspace(Rin, Rout, N); dr = r[1] - r[0]
tau = 1e-4 * np.exp(-0.5 * ((r - 41900) / 850) ** 2) + 2e-3 * np.exp(-0.5 * ((r - 53200) / 50) ** 2) + 1.5e-4 * ((r > 53200) & (r < 57200)) + 4e-3 * np.exp(-0.5 * ((r - 62932) / 15) ** 2)
c = np.tile([0.45, 0.45, 0.48, 0.9], (N, 1))
save('neptune', Rin, Rout, tau, c, 'Voyager 2 and Keck (de Pater et al. 2018)')
# ---------- Jupiter (halo, main ring, gossamer rings; optical depth ~1e-6: seen only in forward scattering)
Rin, Rout = 92000.0, 226000.0; r = np.linspace(Rin, Rout, N)
tau = 1e-6 * ((r > 122500) & (r < 129000)) + 3e-7 * ((r > 92000) & (r < 122500)) + 1e-7 * ((r > 129000) & (r < 182000)) + 4e-8 * ((r > 129000) & (r < 226000))
c = np.tile([0.72, 0.62, 0.52, 1.0], (N, 1))
save('jupiter', Rin, Rout, tau, c, 'Galileo and Voyager (Ockert-Bell et al. 1999)')
