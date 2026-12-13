"""Saturn's main rings from data (decision D18, 13 Dec 2026), for the page: data/rings_saturn.json (4096 samples, far views)
and data/rings_saturn_hi.b64.txt (65536 samples, ~1 km). Replaces rings.py's literature bands and rings_hi.py's generated
texture and computed density waves for Saturn.

Inputs (made on the GPU workstation by ~/web_within_tmp/saturn/rings/code/, kept with their sources in
Cosmic_Web/data/06_solar_system/rings/):
  tau_1km.npz      normal optical depth in 1-km bins, 73,267-144,890 km: Cassini UVIS HSP occultation of beta Centauri,
                   2008 day 202 ingress (ring elevation 66.7 deg), PDS COUVIS_8001; 67 empty bins from the 2008-290 ingress;
                   bins at the maximum detectable optical depth kept at it (lower limits, 248 bins in the B ring)
  ring_albedo.npz  per 50-km bin: the particles' single-scattering albedo in natural colour (linear sRGB) and the exponent n
                   of the power-law phase function P = c_n (pi - phase)^n, solved from calibrated Cassini ISS WAC images
                   at two phase angles (ring_albedo.py)

What the page then draws (FS_RING, uRingModel 1): a classical many-particle-thick layer in single scattering (Chandrasekhar
1960; Cuzzi et al. 1984), lit face I/F = w P/4 mu0/(mu+mu0) (1 - exp(-tau (1/mu + 1/mu0))), unlit face
I/F = w P/4 mu0/(mu-mu0) (exp(-tau/mu) - exp(-tau/mu0)). Not drawn: the D, E and G rings (no profile from data yet), the
azimuthal brightness asymmetry of the self-gravity wakes, spokes, the opposition spike at phase < ~5 deg.

usage: python3 rings_obs.py INPUT_DIR OUTPUT_DATA_DIR"""
import sys, json, base64, hashlib, numpy as np
IN, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
T = np.load(IN + 'tau_1km.npz'); r1, t1, sat = T['r'], T['tau'].astype(float), T['sat']
Rin, Rout, N, N4 = 73300.0, 141000.0, 65536, 4096
# below the detection limit (0.01) outside the main rings and the F ring: not a detection, set to 0 (the D ring inside the C
# ring and the faint material between the A and F rings are not drawn)
run = np.convolve(t1, np.ones(21) / 21, mode='same')
main = (r1 >= 74490) & (r1 <= 136800); Fr = (r1 >= 139700) & (r1 <= 140000)
t1 = np.where(~main & ~Fr & (run < 0.01), 0.0, t1)
t1 = np.where(~main & ~Fr & (r1 < 74490), 0.0, t1)
# exact bin averages onto the page's grids (cumulative integral of the 1-km step profile)
cum = np.concatenate([[0.0], np.cumsum(t1)])                 # integral from r1[0]-0.5
def avg(n):
    e = np.linspace(Rin, Rout, n + 1); x = np.clip(e - (r1[0] - 0.5), 0, len(t1))
    c = np.interp(x, np.arange(len(cum)), cum); return np.diff(c) / np.diff(e)
hi = np.clip(avg(N), 0, 8.0); lo = avg(N4)
q = np.round(np.sqrt(hi / 8.0) * 65535).astype('<u2')
open(OUT + 'rings_saturn_hi.b64.txt', 'w').write(base64.b64encode(q.tobytes()).decode())
# colour: single-scattering albedo (linear sRGB) and n / 8 per sample of the 4096 grid
A = np.load(IN + 'ring_albedo.npz'); ra, w, n = A['r'], A['w'], A['n']
rc = Rin + (np.arange(N4) + 0.5) * (Rout - Rin) / N4
col = np.zeros((N4, 4))
for k in range(3): col[:, k] = np.interp(rc, ra, w[:, k]) / 2.0          # stored halved: the effective albedo reaches ~1.5 (FS_RING x 2)
col[:, 3] = np.interp(rc, ra, n) / 8.0
col = np.clip(col, 0, 1)
src = ('Cassini UVIS occultation of beta Centauri, 20 July 2008 (PDS COUVIS_8001), 1-km bins; particle albedo, colour and phase '
       'function per radius from calibrated Cassini ISS images (6 Aug and 11 Sep 2016, 25-26 Apr 2017)')
note = ('Rings: optical depth as Cassini\'s UVIS measured it in one stellar occultation (beta Centauri, 20 July 2008), every '
        'kilometre from 73,300 to 141,000 km - one radial cut drawn all the way round, so eccentric ringlets and the F ring '
        'are circles here. Particle albedo, colour and how they scatter with phase angle, per radius, solved from calibrated '
        'Cassini ISS images at phase angles near 20 and 110 degrees; tested on a held-out image at 62 degrees, they draw the rings '
        'about 25-45% too bright there (test failed: the phase law between the two angles is not yet right). Not drawn, for want '
        'of a profile from data: the D, E and G rings, spokes, and the A ring\'s brightness asymmetry from self-gravity wakes.')
extra = {}
import os
if os.environ.get('R3B') == '1':
    # W6-SAT amendment 5 (R3b), used only once its held-out tests have passed: A = wP/4 per 500-km bin and whole degree of
    # phase in linear sRGB (r3b_page.py), stored as ln A in 16 bits; the note says what was measured and tested
    Pg = np.load(IN + 'r3b_page.npz'); tab = Pg['tab'].astype(float); lo_, span = -12.0, 14.0
    qp = np.round(np.clip((np.log(np.clip(tab, np.exp(lo_), np.exp(lo_ + span))) - lo_) / span, 0, 1) * 65535).astype('<u2')
    open(OUT + 'rings_saturn_phase.b64.txt', 'w').write(base64.b64encode(qp.tobytes()).decode())
    extra = dict(phase=dict(file='data/rings_saturn_phase.b64.txt', r0=float(Pg['r0']), dr=float(Pg['dr']), nr=int(tab.shape[0]),
                            ndeg=int(tab.shape[1]), lo=lo_, span=span), ringW=[round(float(x), 4) for x in Pg['ringW']])
    src = ('Cassini UVIS occultation of beta Centauri, 20 July 2008 (PDS COUVIS_8001), 1-km bins; brightness and colour per '
           '500-km bin and phase angle from calibrated Cassini ISS images at phase 0.7-118 deg (2013-06-03, 2013-06-27, '
           '2016-03-23 to 25, 2016-03-28, 2016-04-25/26, 2016-08-06, 2016-09-11, 2017-04-25/26)')
    note = os.environ.get('R3B_NOTE', note)
json.dump(dict(Rin=Rin, Rout=Rout, model='data', src=src, note=note, tau=[round(float(x), 5) for x in lo],
               col=[round(float(x), 4) for x in col.ravel()], hi='data/rings_saturn_hi.b64.txt', hiN=N, **extra),
          open(OUT + 'rings_saturn.json', 'w'), separators=(',', ':'))
rep = dict(Rin=Rin, Rout=Rout, n_hi=N, n_lo=N4, tau_max_hi=float(hi.max()), tau_mean=float(lo.mean()),
           sha256_tau=hashlib.sha256(open(IN + 'tau_1km.npz', 'rb').read()).hexdigest(),
           sha256_albedo=hashlib.sha256(open(IN + 'ring_albedo.npz', 'rb').read()).hexdigest())
print(json.dumps(rep, indent=1))
