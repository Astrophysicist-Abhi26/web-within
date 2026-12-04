"""A geometrically thin, optically thick disc around the Kerr hole: the counterfactual of W4-07
(science/prereg/W4-07_thin_disc.json). Sgr A* has no such disc today; this is what it would look like if its inflow
could cool and settle into one.

Disc: Novikov & Thorne (1973) with the flux of Page & Thorne (1974); local blackbody sigma T^4 = F; circular equatorial
geodesics outside the ISCO (Bardeen, Press & Teukolsky 1972); nothing inside the ISCO. Observed light: a redshifted
blackbody is a blackbody at g T, I_nu(nu) = g^3 B_nu(nu/g, T) = B_nu(nu, g T).
Colour: CIE 1931 2-degree colour-matching functions (CVRL table, via colour-science), XYZ to linear sRGB (IEC 61966-2-1).
Units: G = c = M = 1 for geometry; cgs for the physical flux and temperature."""
import json, pathlib
import numpy as np
import kerr as K

HERE = pathlib.Path(__file__).resolve().parent
G, C, MSUN, MP, SIGMA_T, SIGMA_SB = 6.6743e-8, 2.99792458e10, 1.98847e33, 1.67262192e-24, 6.6524587e-25, 5.670374419e-5
H_PL, K_B = 6.62607015e-27, 1.380649e-16
C2_SI = 1.438776877e-2                                   # second radiation constant hc/k (m K), CODATA 2018 / ITS-90 value


def roots(a):
    """roots of x^3 - 3x + 2a = 0 (Page & Thorne 1974)"""
    t = np.arccos(a)
    return 2 * np.cos((t - np.pi) / 3), 2 * np.cos((t + np.pi) / 3), -2 * np.cos(t / 3)


def phi_pt(r, a):
    """dimensionless Page-Thorne flux: F = (3 Mdot c^2 / (8 pi r_g^2)) * phi_pt(r/r_g, a); zero inside the ISCO"""
    r = np.asarray(r, float)
    x = np.sqrt(r)
    x0 = np.sqrt(K.r_isco(a))
    x1, x2, x3 = roots(a)
    xs = np.maximum(x, x0)
    br = xs - x0 - 1.5 * a * np.log(xs / x0)
    for xi, xj, xk in ((x1, x2, x3), (x2, x1, x3), (x3, x1, x2)):
        br -= 3 * (xi - a) ** 2 / (xi * (xi - xj) * (xi - xk)) * np.log((xs - xi) / (x0 - xi))
    out = br / (xs ** 4 * (xs ** 3 - 3 * xs + 2 * a))
    return np.where(x >= x0, out, 0.0)


def ut_circ(r, a):
    """u^t and Omega of the prograde circular equatorial orbit (BPT 1972)"""
    r = np.asarray(r, float)
    return (r ** 1.5 + a) / (r ** 0.75 * np.sqrt(r ** 1.5 - 3 * np.sqrt(r) + 2 * a)), 1.0 / (r ** 1.5 + a)


class Disc:
    def __init__(self, M_msun=4.297e6, a=0.94, mdot_edd=7.4e-8, r_out=1000.0):
        self.a, self.r_out = a, r_out
        self.M = M_msun * MSUN
        self.rg = G * self.M / C ** 2
        self.L_edd = 4 * np.pi * G * self.M * MP * C / SIGMA_T
        self.mdot_edd_gs = self.L_edd / (0.1 * C ** 2)                  # g/s, with the 10% efficiency convention
        self.mdot = mdot_edd * self.mdot_edd_gs
        self.r_in = K.r_isco(a)

    def flux(self, r):
        """erg/s/cm^2 from one face, in the fluid frame"""
        return 3 * self.mdot * C ** 2 / (8 * np.pi * self.rg ** 2) * phi_pt(r, self.a)

    def T(self, r):
        return (self.flux(r) / SIGMA_SB) ** 0.25

    def luminosity(self):
        """at infinity, both faces: (1 - E_isco) Mdot c^2"""
        E, _ = K.circ_EL(self.r_in, self.a)
        return (1 - E) * self.mdot * C ** 2


# ---------------------------------------------------------------- colour
def cmf(step=10):
    d = json.load(open(HERE / 'cie1931_2deg.json'))
    t = np.array([row for row in d if 380 <= row[0] <= 780 and row[0] % step == 0], float)
    return t[:, 0] * 1e-9, t[:, 1:]                                    # wavelength (m), xbar ybar zbar


def planck_lambda(lam, T):
    """B_lambda in W m^-2 sr^-1 m^-1 (lam in m)"""
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    x = np.minimum(C2_SI / (lam * T), 700.0)
    return 2 * h * c * c / lam ** 5 / np.expm1(x)


def xyz_blackbody(T, step=10):
    lam, cm = cmf(step)
    T = np.atleast_1d(np.asarray(T, float))
    B = planck_lambda(lam[None, :], T[:, None])
    return (B[:, :, None] * cm[None, :, :]).sum(1) * (lam[1] - lam[0])    # W m^-2 sr^-1 weighted (X, Y, Z)


XYZ_TO_SRGB = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])


# ---------------------------------------------------------------- images (far observer, CPU reference)
def render_far(disc, inc, half=20.0, npix=192, R=3000.0, eps=0.01, r_esc=2000.0, n_cross=6):
    """per pixel: hit flag, r_hit, g = nu_obs / nu_fluid, T_obs = g T(r_hit), and the screen coordinates (alpha, beta);
    pixel centres on a grid of +-half M (row 0 = bottom, like the GPU readback)"""
    a = disc.a
    s = (np.arange(npix) + 0.5) / npix * 2 - 1
    al, be = np.meshgrid(s * half, s * half)
    al, be = al.ravel(), be.ravel()
    X, P = K.far_rays(al, be, inc, a, R=R)
    tr = K.trace(X, P, a, eps=eps, r_esc=r_esc, max_steps=60000, n_cross=n_cross)
    N = al.size
    hit = np.zeros(N, bool); rh = np.full(N, np.nan); g = np.full(N, np.nan)
    for k in range(n_cross):
        rk = tr['cross_r'][k]
        new = ~hit & np.isfinite(rk) & (rk >= disc.r_in) & (rk <= disc.r_out)
        if not np.any(new):
            continue
        st = tr['cross_state'][k][:, new]
        Ef, ok, _, _ = K.fluid_energy(st[0:3], st[3:7], a)
        good = ok & (Ef > 0)
        idx = np.where(new)[0][good]
        hit[idx] = True; rh[idx] = rk[idx]; g[idx] = 1.0 / Ef[good]
    Tobs = np.where(hit, g * disc.T(np.where(hit, rh, disc.r_in + 1)), np.nan)
    return dict(hit=hit.reshape(npix, npix), r=rh.reshape(npix, npix), g=g.reshape(npix, npix), T_obs=Tobs.reshape(npix, npix),
                alpha=al.reshape(npix, npix), beta=be.reshape(npix, npix), fate=tr['fate'].reshape(npix, npix))
