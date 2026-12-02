"""Shared pieces for deriving the Milky Way engine's maps from ESA's Gaia-based face-on and edge-on images
(ESA/Gaia/DPAC, Stefan Payne-Wardenaar, CC BY-SA 3.0 IGO). Source images: 10000 x 10000 px, 250 px per kpc, the Galactic
centre at the middle (continuous coordinate 5000.0), the Sun 8.2 kpc below it; +x points toward l = 270 deg, up toward the
Galactic centre from the Sun: the view from the north Galactic pole, the frame the engine uses (x, y_display = -y_image)."""
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SRC = '/home/claude/zoom/rawmw/'
PPK = 250.0            # source pixels per kpc
CEN = 5000.0           # the Galactic centre in source pixel coordinates (continuous)
BAR_MAP = 18.7         # the bar's near-end angle in the map (deg from the Sun-centre line, toward positive l)
BAR0 = 27.0            # the measured angle the engine uses (Wegg & Gerhard 2013; Wegg et al. 2015)
S0 = 300.0             # Lsun(V) per pc^2 for one linear unit of the map (its mean at R0 = 8.15 kpc is 0.060 -> 18 Lsun/pc^2, Flynn et al. 2006)
LUT = np.array([(v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in range(256)], np.float32)
RED = np.array([0.83, 1.0, 1.21], np.float32)   # A_lambda / A_V at the R, G, B primaries (Cardelli et al. 1989, R_V = 3.1)
YW = np.array([0.2126, 0.7152, 0.0722], np.float32)

def load_lin(name):
    a = np.asarray(Image.open(SRC + name))
    return LUT[a]                                   # float32 linear sRGB, (H, W, 3)

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def sech2(x):
    e = np.exp(-2 * np.abs(x)); return 4 * e / (1 + e) ** 2

# ---- the engine's bar/bulge density (Msun/pc^3), the same law as barRho in the shaders; x along the bar, y across, z up
def bar_rho(bx, by, z):
    ax, ay, az = np.abs(bx), np.abs(by), np.abs(z)
    re = np.sqrt(bx * bx + (by / 0.52) ** 2 + (z / 0.46) ** 2)
    rho = 98.4 / (1 + re / 0.075) ** 1.8 * np.exp(-(re / 2.1) ** 2)
    pea = np.exp(-((az - 0.34 * np.minimum(ax, 1.6)) / (0.22 + 0.08 * ax)) ** 2) * np.exp(-(ax / 1.8) ** 2) * np.exp(-(ay / 0.6) ** 2)
    lb = np.exp(-ay / 0.42 - az / 0.18) * smoothstep(0.8, 2.2, ax) * (1 - smoothstep(4.4, 5.2, ax))
    return rho + 2.6 * pea + 0.32 * lb

def bar_sigma(X, Y, ang_deg, nz=96, zmax=3.0):
    """Face-on surface density (Msun/pc^2) of the bar model at display coords X (toward l=270), Y (Sun->centre), with
    the bar's near end at ang_deg from the Sun direction toward positive l (-X)."""
    a = np.radians(ang_deg)
    # the near end's direction in display coords: toward the Sun is -Y, positive l is -X
    ux, uy = -np.sin(a), -np.cos(a)
    bx = X * ux + Y * uy; by = -X * uy + Y * ux
    zs = (np.arange(nz) + 0.5) / nz * zmax; dz = zmax / nz * 1000.0   # pc
    S = np.zeros_like(X, dtype=np.float64)
    for z in zs: S += 2 * bar_rho(bx, by, z) * dz
    return S

# ---- vertical profiles shared with the engine (kpc), normalised
ZG = np.linspace(-3, 3, 6001); DZ = ZG[1] - ZG[0]
def prof_old(z):   # thin + thick exponential discs, thick = 12% of the light at the Sun (McMillan 2017 with M/L)
    g = 0.88 * sech2(z / 0.60) / 1.20 + 0.12 * sech2(z / 1.80) / 3.60; return g
def prof_young(z): return sech2(z / 0.13) / 0.26
HD = 0.095                                   # the dust's core: sech^2(z / 2h), FWHM 0.17 kpc (the ESA edge-on lane)
def prof_dust(z): return 0.8 * sech2(z / (2 * HD)) / (4 * HD) + 0.2 * sech2(z / 0.36) / 0.72   # a core plus a wispy layer
def prof_bulge(z): return np.exp(-np.abs(z) / 0.45) / 0.9

def transmission_table(prof, taus):
    g = prof(ZG); g /= g.sum() * DZ
    gd = prof_dust(ZG); gd /= gd.sum() * DZ
    above = np.cumsum(gd[::-1])[::-1] * DZ       # the share of the dust column above z (between z and a viewer above)
    return np.array([(g * np.exp(-t * above)).sum() * DZ for t in taus])
TAUS = np.linspace(0, 12, 481)
T_OLD, T_YNG, T_BUL = (transmission_table(p, TAUS) for p in (prof_old, prof_young, prof_bulge))
def T_face(tau, tab): return np.interp(tau, TAUS, tab)
