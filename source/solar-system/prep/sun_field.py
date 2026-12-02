"""The Sun's magnetic field from today's SDO/HMI magnetogram: a potential-field source-surface model (PFSS; Schatten,
Wilcox & Ness 1969; Altschuler & Newkirk 1969), its field lines, the coronal loops that plasma fills along them, and the
solar wind that carries the open field out through the planets (Wang-Sheeley-Arge speed, Parker spiral).

Physics (Priest, Magnetohydrodynamics of the Sun, 2014, ch. 3, 6, 9, 12; Principles of Heliophysics, ch. 8-9):
- PFSS: the corona's field is taken current-free below a source surface Rss = 2.5 R_sun (J = 0, so B = -grad Phi with
  Laplace's equation), radial at Rss where the wind has opened it; the photospheric boundary is the radial field
  B_r = B_los / mu from HMI. Spherical-harmonic solution to l = 60:
      Phi_lm(r) = b_lm (r^-(l+1) - Rss^-(2l+1) r^l),   b_lm = c_lm / (l Rss^-(2l+1) + l + 1)
- Field lines: B x dr = 0, traced with 4th-order Runge-Kutta through the gridded field.
- Coronal loops (closed field lines) in hydrostatic equilibrium: heating flux F_H = c B_foot / L (Schrijver et al. 2004),
  Rosner-Tucker-Vaiana (1978) scaling T_max = 1400 (p L)^(1/3) K, E_H = 9.8e4 p^(7/6) L^(-5/6) erg cm^-3 s^-1,
  pressure falling with height by the scale height 2kT/(m_p g); EUV brightness n^2 R_ch(T) with Gaussian fits to the AIA
  temperature responses (Boerner et al. 2012).
- Solar wind speed at the source surface (Wang-Sheeley-Arge; Arge et al. 2003, Riley et al. 2015):
      v = 285 + 625 / (1 + f_s)^(2/9) (1 - 0.8 exp(-(theta_b / 2 deg)^1.25))^3 km/s
  f_s = (R_sun / Rss)^2 B_phot / B_ss (expansion factor), theta_b = distance of the footpoint from the coronal hole edge.
- The wind leaves the source surface radially at v; in the Sun's turning frame its field line is the Parker spiral
  phi(r) = phi_0 - Omega (r - Rss) / v (Parker 1958), Omega = the Carrington rate. The heliospheric current sheet is the
  source surface's neutral line carried out the same way.
Limits: only the side facing Earth on 27 Nov was measured; the far side is taken as field-free except the polar fields
(north negative, south positive since the cycle-25 reversal, 5 G at the poles), and the quick-look magnetogram saturates
near +-200 G, so active-region flux is a lower bound.
Output: out/data/sun_field.b64.txt (+ manifest S['field'])."""
import sys, os, math, json, base64, numpy as np, cv2
sys.path.insert(0, '/home/claude/solar/prep')
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from sun_maps import jd_of, orientation, disc, build_map, files
from texlib import manifest, save_manifest
os.environ.setdefault('SUNDIR', '/home/claude/solar/data/raw/sun_live/')
import sun_maps; sun_maps.SUN = os.environ['SUNDIR']
LMAX, RSS = 60, 2.5
NT, NP, NR = 180, 360, 80
RSUN_CM = 6.957e10
log = lambda *a: print(*a, flush=True)

# ---------------------------------------------------------------- 1. the radial field on the photosphere (Carrington, 1 deg)
F = files(); ts, res, f = F['HMIB'][-1]
im = cv2.imread(f, cv2.IMREAD_GRAYSCALE); cx, cy, r = disc(im)
log('HMI magnetogram', ts, im.shape, 'disc %.1f %.1f r=%.1f' % (cx, cy, r))
t0 = jd_of(ts); B0, L0 = orientation(t0)
m, cov, meta = build_map('mag', [(ts, res, f)], {ts[:8]: (cx, cy, r, im.shape[0])}, t0, 2 * NP, False)
v = m[..., 0]; seen = cov > 0.5; zero = np.median(v[seen])
blos = (v - zero) * 2 * 200.0                                     # gauss; the quick-look grey scale saturates near +-200 G
blos = cv2.resize(blos, (NP, NT), interpolation=cv2.INTER_AREA); cov1 = cv2.resize(cov, (NP, NT), interpolation=cv2.INTER_AREA)
th = np.radians((np.arange(NT) + 0.5) * 180 / NT)                 # colatitude of the cell centres
ph = np.radians(-180 + (np.arange(NP) + 0.5) * 360 / NP)          # Carrington longitude (the page's map convention)
lat = np.pi / 2 - th
cb, sb = math.cos(math.radians(B0)), math.sin(math.radians(B0))
mu = np.sin(lat)[:, None] * sb + np.cos(lat)[:, None] * cb * np.cos(ph[None, :] - math.radians(L0))
w = np.clip((mu - 0.12) / 0.2, 0, 1) * cov1; w = w * w * (3 - 2 * w)
br_obs = blos / np.maximum(mu, 0.15)
polar = -5.0 * np.sign(np.cos(th))[:, None] * np.abs(np.cos(th))[:, None] ** 8 * np.ones((1, NP))
Br = w * br_obs + (1 - w) * polar
dA = np.sin(th)[:, None] * (math.pi / NT) * (2 * math.pi / NP) * np.ones((1, NP))     # cell areas (steradians)
Br -= (Br * dA).sum() / dA.sum() * np.ones_like(Br)                 # no monopole
log('B_r: observed %.0f%% of the sphere, |B| max %.0f G, unsigned flux %.2e Mx' % (100 * (w > 0.5).mean(), np.abs(Br).max(), (np.abs(Br) * dA).sum() * RSUN_CM ** 2))

# ---------------------------------------------------------------- 2. spherical harmonics (orthonormal, real)
def legendre(lmax, x):
    """P[l, m, i]: orthonormal associated Legendre functions (Y_lm = P_lm e^{im phi} orthonormal on the sphere)"""
    n = len(x); P = np.zeros((lmax + 2, lmax + 2, n)); s = np.sqrt(np.maximum(0, 1 - x * x))
    pmm = np.full(n, math.sqrt(1 / (4 * math.pi)))
    for mm in range(lmax + 2):
        if mm > 0: pmm = -pmm * math.sqrt((2 * mm + 1) / (2 * mm)) * s
        P[mm, mm] = pmm
        if mm + 1 <= lmax + 1:
            p1 = x * math.sqrt(2 * mm + 3) * pmm; P[mm + 1, mm] = p1; p2 = pmm
            for l in range(mm + 2, lmax + 2):
                a = math.sqrt((4 * l * l - 1) / (l * l - mm * mm)); b = math.sqrt(((l - 1) ** 2 - mm * mm) / (4 * (l - 1) ** 2 - 1))
                pl = a * (x * p1 - b * p2); P[l, mm] = pl; p2, p1 = p1, pl
    return P
x = np.cos(th); P = legendre(LMAX, x)
ls = np.arange(LMAX + 2)
# d P_lm / d theta = (l x P_lm - c_lm P_{l-1,m}) / sin(theta),  c_lm = sqrt((2l+1)(l^2-m^2)/(2l-1))
dP = np.zeros_like(P)
for l in range(LMAX + 1):
    for mm in range(l + 1):
        c = math.sqrt((2 * l + 1) * (l * l - mm * mm) / (2 * l - 1)) if l > 0 else 0.0
        dP[l, mm] = (l * x * P[l, mm] - c * (P[l - 1, mm] if l > 0 else 0)) / np.sin(th)
ms = np.arange(LMAX + 1)
cosm = np.cos(np.outer(ms, ph)); sinm = np.sin(np.outer(ms, ph))
norm = np.where(ms == 0, 1.0, math.sqrt(2.0))
# analysis: coefficients of B_r on the real basis sqrt(2) P_lm cos/sin(m phi) (m > 0), P_l0 (m = 0)
Fc = (Br * dA) @ cosm.T; Fs = (Br * dA) @ sinm.T                  # (theta, m)
ac = np.zeros((LMAX + 1, LMAX + 1)); as_ = np.zeros((LMAX + 1, LMAX + 1))
for l in range(1, LMAX + 1):
    for mm in range(l + 1):
        ac[l, mm] = norm[mm] * (P[l, mm] * Fc[:, mm]).sum(); as_[l, mm] = norm[mm] * (P[l, mm] * Fs[:, mm]).sum()
# check the reconstruction at r = 1
rec = np.zeros_like(Br)
for mm in range(LMAX + 1):
    A = (ac[:, mm, None] * P[:LMAX + 1, mm]).sum(0) * norm[mm]; S_ = (as_[:, mm, None] * P[:LMAX + 1, mm]).sum(0) * norm[mm]
    rec += np.outer(A, cosm[mm]) + np.outer(S_, sinm[mm])
log('reconstruction: rms error %.2f G of rms %.2f G (l <= %d)' % (np.sqrt(((rec - Br) ** 2 * dA).sum() / dA.sum()), np.sqrt((Br ** 2 * dA).sum() / dA.sum()), LMAX))

# ---------------------------------------------------------------- 3. the field on a grid (r, theta, phi), Cartesian components
rg = np.exp(np.linspace(0, math.log(RSS), NR))
lL = ls[:LMAX + 1].astype(float)
def radial_factors(rr):
    q = RSS ** (-(2 * lL + 1)); den = lL * q + lL + 1; den[0] = 1
    fr = (lL * q * rr ** (lL - 1) + (lL + 1) * rr ** (-(lL + 2))) / den           # B_r
    fp = (rr ** (-(lL + 1)) - q * rr ** lL) / den                                    # Phi
    fr[0] = fp[0] = 0; return fr, fp
Bx = np.zeros((NR, NT, NP), np.float32); By = np.zeros_like(Bx); Bz = np.zeros_like(Bx); Brs = np.zeros_like(Bx)
st, ct_ = np.sin(th)[:, None], np.cos(th)[:, None]; sp, cp = np.sin(ph)[None, :], np.cos(ph)[None, :]
for k, rr in enumerate(rg):
    fr, fp = radial_factors(rr)
    br = np.zeros((NT, NP)); bt = np.zeros((NT, NP)); bp = np.zeros((NT, NP))
    for mm in range(LMAX + 1):
        cr = ac[:, mm] * fr; sr = as_[:, mm] * fr; cpp = ac[:, mm] * fp; spp = as_[:, mm] * fp
        Pm = P[:LMAX + 1, mm] * norm[mm]; dPm = dP[:LMAX + 1, mm] * norm[mm]
        br += np.outer(cr @ Pm, cosm[mm]) + np.outer(sr @ Pm, sinm[mm])
        # B_theta = -(1/r) dPhi/dtheta ; B_phi = -(1/(r sin)) dPhi/dphi
        bt += -(np.outer(cpp @ dPm, cosm[mm]) + np.outer(spp @ dPm, sinm[mm])) / rr
        bp += -(mm * (np.outer(spp @ Pm, cosm[mm]) - np.outer(cpp @ Pm, sinm[mm]))) / (rr * np.sin(th)[:, None])
    Brs[k] = br
    Bx[k] = br * st * cp + bt * ct_ * cp - bp * sp
    By[k] = br * st * sp + bt * ct_ * sp + bp * cp
    Bz[k] = br * ct_ - bt * st
log('grid field done: |B| at r=1 max %.0f G, at Rss max %.2f G' % (np.abs(Brs[0]).max(), np.abs(Brs[-1]).max()))
# wrap one column each side in longitude for interpolation
pad = lambda a: np.concatenate([a[..., -1:], a, a[..., :1]], axis=-1)
GX, GY, GZ = pad(Bx), pad(By), pad(Bz)
lr0, lr1 = 0.0, math.log(RSS)
def field(p):
    """unit field direction and |B| at Cartesian points p (N, 3), in R_sun"""
    rr = np.linalg.norm(p, axis=1); t = np.arccos(np.clip(p[:, 2] / np.maximum(rr, 1e-9), -1, 1)); f = np.arctan2(p[:, 1], p[:, 0])
    ki = (np.log(np.clip(rr, 1, RSS)) - lr0) / (lr1 - lr0) * (NR - 1)
    ti = np.clip(t * NT / math.pi - 0.5, 0, NT - 1)
    pj = ((f + math.pi) * NP / (2 * math.pi) - 0.5) % NP + 1
    c = np.vstack([ki, ti, pj])
    b = np.stack([map_coordinates(G, c, order=1, mode='nearest') for G in (GX, GY, GZ)], 1)
    n = np.linalg.norm(b, axis=1); return b / np.maximum(n, 1e-12)[:, None], n
def trace(p0, sgn, h=0.004, nmax=1600, keep=True):
    """RK4 along +-B from p0 (N, 3); stops below r = 1 or above Rss. Returns the polylines (or the end points when
    keep=False) and the radius where each stopped (nan: still inside after nmax steps)"""
    N = len(p0); p = p0.copy(); alive = np.ones(N, bool); rend = np.full(N, np.nan)
    hist = [p0.copy()] if keep else None; alive_hist = [] if keep else None
    for it in range(nmax):
        idx = np.where(alive)[0]
        if not len(idx): break
        q = p[idx]; s = sgn[idx, None] * h * np.linalg.norm(q, axis=1)[:, None]
        k1, _ = field(q); k2, _ = field(q + 0.5 * s * k1); k3, _ = field(q + 0.5 * s * k2); k4, _ = field(q + s * k3)
        qn = q + s * (k1 + 2 * k2 + 2 * k3 + k4) / 6; p[idx] = qn
        rn = np.linalg.norm(qn, axis=1)
        if keep: hist.append(p.copy()); alive_hist.append(alive.copy())
        done = (rn < 1.0) | (rn > RSS)
        rend[idx[done]] = rn[done]; alive[idx[done]] = False
    if not keep: return p, rend
    H = np.stack(hist); A = np.stack(alive_hist) if alive_hist else np.zeros((0, N), bool)
    n = 1 + A.sum(0)                                            # points recorded while each line was alive (incl. its last step)
    return [H[:n[i], i] for i in range(N)], rend

def sph(lat_d, lon_d, rr=1.0):
    la, lo = np.radians(lat_d), np.radians(lon_d)
    return np.stack([rr * np.cos(la) * np.cos(lo), rr * np.cos(la) * np.sin(lo), rr * np.sin(la)], -1)
def Br_at(lat_d, lon_d):                                           # B_r on the photosphere (1-deg map, nearest)
    i = np.clip(((90 - lat_d) / 180 * NT).astype(int), 0, NT - 1); j = np.clip(((lon_d + 180) / 360 * NP).astype(int), 0, NP - 1)
    return Br[i, j]

# ---------------------------------------------------------------- 4. open and closed field: a 1-deg map of the photosphere
rng = np.random.default_rng(7)
LAT, LON = np.meshgrid(90 - (np.arange(NT) + 0.5) * 180 / NT, -180 + (np.arange(NP) + 0.5) * 360 / NP, indexing='ij')
p0 = sph(LAT.ravel(), LON.ravel(), 1.002); sg = np.sign(Br.ravel()); sg[sg == 0] = 1
_, rend = trace(p0, sg, h=0.01, nmax=500, keep=False)
openm = (rend > RSS - 1e-3).reshape(NT, NP)
log('open field: %.1f%% of the photosphere' % (100 * (openm * dA).sum() / dA.sum()))
# distance of every open footpoint from the nearest closed one (the coronal hole edge)
U = sph(LAT, LON); cl = cKDTree(U[~openm]); dist, _ = cl.query(U[openm]); thb = np.zeros((NT, NP)); thb[openm] = np.degrees(2 * np.arcsin(np.clip(dist / 2, 0, 1)))

# ---------------------------------------------------------------- 5. the wind: from the source surface down to its footpoint
SLAT, SLON = np.meshgrid(np.arange(-88, 89, 2.0), np.arange(-179, 180, 2.0), indexing='ij')
ps = sph(SLAT.ravel(), SLON.ravel(), RSS * 0.999)
bss = map_coordinates(pad(Brs)[-1], np.vstack([np.clip((90 - SLAT.ravel()) * NT / 180 - 0.5, 0, NT - 1), ((SLON.ravel() + 180) * NP / 360 - 0.5) % NP + 1]), order=1, mode='nearest')
foot, rend = trace(ps, -np.sign(bss), h=0.008, nmax=900, keep=False)
fr_ = np.linalg.norm(foot, axis=1)
flat = np.degrees(np.arcsin(np.clip(foot[:, 2] / fr_, -1, 1))); flon = np.degrees(np.arctan2(foot[:, 1], foot[:, 0]))
bph = np.abs(Br_at(flat, flon)); fs = (1 / RSS) ** 2 * bph / np.maximum(np.abs(bss), 1e-6)
ii = np.clip(((90 - flat) / 180 * NT).astype(int), 0, NT - 1); jj = np.clip(((flon + 180) / 360 * NP).astype(int), 0, NP - 1)
tb = thb[ii, jj]
vsw = 285 + 625 / (1 + fs) ** (2 / 9) * (1 - 0.8 * np.exp(-(tb / 2.0) ** 1.25)) ** 3
vsw = np.where(rend < 1.0 + 1e-3, vsw, np.nan)
V = vsw.reshape(SLAT.shape); BSS = bss.reshape(SLAT.shape)
V = np.where(np.isnan(V), np.nanmedian(V), V)
log('WSA speed at the source surface: %d-%d km/s (median %d)' % (np.nanmin(V), np.nanmax(V), np.nanmedian(V)))

# ---------------------------------------------------------------- 6. field lines to draw
# (a) from the photosphere, more where the field is strong: closed loops (active regions, the quiet network) and open lines
pw = (np.abs(Br) * dA).ravel(); pw = pw / pw.sum()
N1 = 5200; pick = rng.choice(len(pw), N1, p=pw)
jit = rng.uniform(-0.5, 0.5, (N1, 2))
la1 = LAT.ravel()[pick] + jit[:, 0]; lo1 = LON.ravel()[pick] + jit[:, 1]
sg1 = np.sign(Br.ravel()[pick]); sg1[sg1 == 0] = 1
lines1, rend1 = trace(sph(la1, lo1, 1.002), sg1, h=0.003, nmax=2200)
# (b) open lines from a regular grid on the source surface (every coronal hole shows)
OLA, OLO = np.meshgrid(np.arange(-80, 81, 8.0), np.arange(-176, 180, 8.0), indexing='ij')
po = sph(OLA.ravel(), OLO.ravel(), RSS * 0.999)
bo = map_coordinates(pad(Brs)[-1], np.vstack([np.clip((90 - OLA.ravel()) * NT / 180 - 0.5, 0, NT - 1), ((OLO.ravel() + 180) * NP / 360 - 0.5) % NP + 1]), order=1, mode='nearest')
lines2, rend2 = trace(po, -np.sign(bo), h=0.006, nmax=1200)

# ---------------------------------------------------------------- 7. loops: hydrostatics, temperature and EUV brightness
kB, mp, gsun = 1.380649e-16, 1.6726e-24, 2.74e4
RESP = {'a171': [(5.85, 0.11, 3.0)], 'a193': [(6.17, 0.12, 1.5), (7.25, 0.15, 0.35)], 'a211': [(6.30, 0.12, 0.6)],
        'a304': [(4.90, 0.12, 0.0), (6.20, 0.14, 0.03)], 'a1700': []}    # x 1e-24 DN cm^5 s^-1 px^-1
CHS = ['a171', 'a193', 'a211', 'a304']
def resp(ch, T):
    lt = np.log10(np.maximum(T, 1e4)); o = np.zeros_like(T)
    for c, s, a in RESP[ch]: o += a * np.exp(-0.5 * ((lt - c) / s) ** 2)
    return o
CH_EAT = 3.3e14                                                     # F_H = c B / L (erg cm^-2 s^-1; B in G, L in cm)
def resample(pp, step=0.006):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pp, axis=0), axis=1))]
    if d[-1] < step: return pp, d
    s = np.linspace(0, d[-1], max(3, int(d[-1] / step) + 1))
    return np.stack([np.interp(s, d, pp[:, i]) for i in range(3)], 1), s
loops = []
for pp, re_ in zip(lines1, rend1):
    if not (re_ < 1.0) or len(pp) < 4: continue
    pp, s = resample(pp); Ltot = s[-1]; L = 0.5 * Ltot * RSUN_CM
    h = np.linalg.norm(pp, axis=1) - 1.0
    if h.max() < 0.004: continue                                   # below 3 Mm: the chromosphere
    la = np.degrees(np.arcsin(np.clip(pp[[0, -1], 2] / np.linalg.norm(pp[[0, -1]], axis=1), -1, 1))); lo = np.degrees(np.arctan2(pp[[0, -1], 1], pp[[0, -1], 0]))
    # a loop needs both feet where the field was measured (the far side is only a placeholder field)
    wi = w[np.clip(((90 - la) / 180 * NT).astype(int), 0, NT - 1), np.clip(((lo + 180) / 360 * NP).astype(int), 0, NP - 1)]
    if wi.min() < 0.3: continue
    Bf = max(1.0, float(np.abs(Br_at(la, lo)).mean()))
    FH = CH_EAT * Bf / L
    p0_ = (FH / (9.8e4 * L ** (1 / 6))) ** (6 / 7); Trtv = 1400 * (p0_ * L) ** (1 / 3)
    # Real loops are not all in steady equilibrium: heated in bursts they spend most of their lives cooling, cooler and
    # denser than the RTV loop with the same heating (the "overdense warm loops" seen at ~1 MK: Aschwanden et al. 2001,
    # Warren et al. 2002, Klimchuk 2006). Each loop gets a temperature scattered about its RTV value (0.2 dex) and the
    # density of a cooling loop, n ~ T^-2 relative to its equilibrium (the radiative-cooling track n^2 ~ T^4).
    dT = rng.normal(0.0, 0.2); Tmax = min(Trtv * 10 ** dT, 6e6)
    ss = np.minimum(s, Ltot - s) / max(Ltot / 2, 1e-9)                # 0 at the footpoints, 1 at the apex
    T = np.maximum(2e4, Tmax * np.clip(1 - (1 - ss) ** 2, 0, 1) ** 0.25)
    lam = 2 * kB * T / (mp * gsun) / RSUN_CM                             # pressure scale height, R_sun
    n0 = p0_ / (2 * kB * Trtv) * (Trtv / Tmax) ** 2
    n = n0 * np.exp(-h / np.maximum(lam, 1e-4)) * (Tmax / T) ** 0.0     # (the thin transition region is not resolved here)
    em = {ch: n * n * resp(ch, np.maximum(T, 0.6 * Tmax)) * 1e-24 for ch in CHS}
    loops.append(dict(p=pp, T=Tmax, L=L, B=Bf, em=em, h=h.max()))
log('%d closed loops (of %d lines), T_max %.1f-%.1f MK, apex %.0f-%.0f Mm' % (len(loops), len(lines1), min(l['T'] for l in loops) / 1e6, max(l['T'] for l in loops) / 1e6,
    min(l['h'] for l in loops) * 696, max(l['h'] for l in loops) * 696))

# ---------------------------------------------------------------- 8. brightness scale: loops against SDO's own image above the limb
S_man = manifest(); S = S_man['10']; cal = {}
for ch in CHS:
    # each loop's typical brightness along its length; the brightest tenth of loops are set to half the brightness of
    # the brightest structures in SDO's own image just above the limb
    allv = np.array([np.median(l['em'][ch]) for l in loops]); ref = np.percentile(allv[allv > 0], 90) * 2 if (allv > 0).any() else 1
    lim = S.get('limb', {}).get(ch)
    if lim:
        ring = cv2.imread('/home/claude/solar/out/' + lim['url'])[..., ::-1].astype(np.float32) / 255
        lin = ring ** 2.2; Lr = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])
        tgt = float(np.percentile(Lr[: Lr.shape[0] // 6], 99.5))      # the brightest structures just above the limb
    else: tgt = 0.3
    cal[ch] = tgt / ref
    log('%s: loop brightness scale %.3e (target %.3f)' % (ch, cal[ch], tgt))

# ---------------------------------------------------------------- 9. Parker spirals and the current sheet
OM = 2 * math.pi / (25.38 * 86400)                                  # Carrington rate, rad/s (sidereal)
RAU = 1.495978707e8 / 695700.0
rs_ = np.geomspace(RSS, 2.2 * RAU, 160)
def spiral(lat0, lon0, v):
    lon = math.radians(lon0) - OM * (rs_ - RSS) * 695700.0 / v
    la = math.radians(lat0); return np.stack([rs_ * math.cos(la) * np.cos(lon), rs_ * math.cos(la) * np.sin(lon), rs_ * math.sin(la) * np.ones_like(rs_)], 1)
def at_ss(grid, la, lo):
    i = int(np.clip(round((la + 88) / 2), 0, grid.shape[0] - 1)); j = int(np.clip(round((lo + 179) / 2), 0, grid.shape[1] - 1)) % grid.shape[1]; return grid[i, j]
spir = []
for la in (-30, -15, 0, 15, 30):
    for lo in np.arange(-180, 180, 7.5 if la == 0 else 15):
        vv = float(at_ss(V, la, lo)); pol = float(np.sign(at_ss(BSS, la, lo)))
        spir.append(dict(p=spiral(la, lo, vv), v=vv, pol=pol))
# the neutral line on the source surface: for each longitude, the latitudes where B_ss changes sign
hcs = []
for j in range(BSS.shape[1]):
    col = BSS[:, j]; s = np.sign(col)
    for i in np.where(s[:-1] * s[1:] < 0)[0]:
        la = SLAT[i, 0] + 2.0 * col[i] / (col[i] - col[i + 1]); hcs.append((la, SLON[0, j], float(V[i, j])))
log('neutral line: %d points, spirals: %d' % (len(hcs), len(spir)))
# order the neutral-line points along longitude (one or more branches); the page draws the sheet from them
# predicted speed at Earth now: the spiral through Earth's direction (B0, L0 + rotation since the wind left)
def v_at_earth():
    best = None
    for la in np.arange(-10, 11, 2.0):
        for lo in np.arange(-179, 180, 2.0):
            vv = at_ss(V, la, lo); dl = math.degrees(OM * (RAU - RSS) * 695700.0 / vv)
            lo_e = ((lo - dl) + 180) % 360 - 180                              # where that spiral meets 1 AU (turning frame)
            d = abs(((lo_e - (((L0 + 180) % 360) - 180)) + 180) % 360 - 180) + abs(la - B0)
            if best is None or d < best[0]: best = (d, vv, la, lo)
    return best
be = v_at_earth(); log('model wind at Earth now: %.0f km/s (from source-surface lat %.0f lon %.0f)' % (be[1], be[2], be[3]))

# ---------------------------------------------------------------- 10. export (int16 positions, uint8 brightness, base64)
def q16(a, scale): return np.clip(np.round(a / scale * 32767), -32767, 32767).astype('<i2')
blob = bytearray(); index = {}
def put(name, arr):
    b = arr.tobytes(); index[name] = [len(blob), len(b), str(arr.dtype), list(arr.shape)]; blob.extend(b)
    while len(blob) % 4: blob.append(0)
# loops: vertices (int16, R_sun / 12000), per-vertex brightness per channel (uint16, log scale), offsets
lv, lb, lo_ = [], [], [0]
for l in loops:
    lv.append(q16(l['p'], RSS)); e = np.stack([l['em'][c] * cal[c] for c in CHS], 1)
    lb.append(np.clip(np.round((np.log10(np.maximum(e, 1e-8)) + 8) / 9 * 65535), 0, 65535).astype('<u2')); lo_.append(lo_[-1] + len(l['p']))
put('loopP', np.concatenate(lv)); put('loopE', np.concatenate(lb)); put('loopO', np.array(lo_, '<u4'))
put('loopT', np.array([l['T'] / 1e6 for l in loops], '<f4'))
# open lines (from the source surface down), polarity of the source-surface field
ov, oo, opol = [], [0], []
for pp, re_, b_ in zip(lines2, rend2, bo):
    if not (re_ < 1.0) or len(pp) < 4: continue
    pp, _ = resample(pp, 0.012); ov.append(q16(pp, RSS)); oo.append(oo[-1] + len(pp)); opol.append(1 if b_ > 0 else -1)
put('openP', np.concatenate(ov)); put('openO', np.array(oo, '<u4')); put('openPol', np.array(opol, '<i1'))
# spirals (R_sun / 1000 as float32 is plenty) and the neutral line
put('spiP', np.concatenate([s_['p'] for s_ in spir]).astype('<f4')); put('spiN', np.array([len(rs_)], '<u4'))
put('spiV', np.array([s_['v'] for s_ in spir], '<f4')); put('spiPol', np.array([s_['pol'] for s_ in spir], '<f4'))
put('hcs', np.array(hcs, '<f4').reshape(-1, 3))
put('vss', np.round(V).astype('<u2')); put('bss', np.clip(np.round(BSS * 1000), -32767, 32767).astype('<i2'))
put('openMap', np.packbits(openm.ravel()))
fn = '/home/claude/solar/out/data/sun_field.b64.txt'
open(fn, 'w').write(base64.b64encode(bytes(blob)).decode())
S['field'] = dict(S.get('field', {}), url='data/sun_field.b64.txt', index=index, rss=RSS, scale=RSS / 32767, ch=CHS, ts=ts, B0=round(B0, 3), L0=round(L0, 3),
                  ssGrid=[-88, -179, 2.0, list(V.shape)], vEarth=round(float(be[1])), nLoops=len(loops), nOpen=len(opol),
                  open=round(float((openm * dA).sum() / dA.sum()), 3), om=OM, rau=RAU)
save_manifest(S_man)
log('wrote', fn, '%.1f MB' % (os.path.getsize(fn) / 1e6))
np.save('/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/pfss_br.npy', Br)
np.save('/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/pfss_open.npy', openm)
