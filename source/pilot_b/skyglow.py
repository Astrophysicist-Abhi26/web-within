"""Pilot B, the H1 forward model (science/pilot_B/PREREGISTRATION.md, section 2): artificial light scattered once into
the zenith. First piece: the scattering kernel. Tested by P2-PILOTB-EA (prereg/PB-EA_single_scattering.json) against
four exact solutions in a uniform atmosphere over flat ground, before any fit.

For a lamp of unit intensity on the ground at horizontal distance D from an observer looking at the zenith,

    K(D) = integral_0^H  sum_i beta_sca,i(s) p_i(theta) / (4 pi)  *  I(psi) / r^2  *  exp(-tau_in - tau_out)  ds,

r^2 = D^2 + s^2, cos psi = s / r (the emission angle from the lamp's vertical), cos theta = -s / r (the scattering angle
between the light's path and the way down to the observer), tau_in the optical depth from the lamp to the scattering
point, tau_out from there down to the observer (Garstang 1986, PASP 98, 364, eq. 1-6, without Earth's curvature).
Phase functions are normalised to 4 pi over the sphere: isotropic 1; Rayleigh 3/4 (1 + cos^2); Henyey-Greenstein.
Species have exponential profiles beta(z) = beta0 exp(-z / H) (H = inf: uniform), so straight-path optical depths are
exact: tau_out = sum beta0 H (1 - e^{-s/H}), tau_in = tau_out * r / s. Units: km, km^-1; K in km^-2 per unit intensity.
Not yet here: Earth's curvature, the near field inside a lamp's pixel, multiple scattering (they get their own tests)."""
import numpy as np


def height_grid(H_top=100.0, s_min=1e-4, panels=60, q=8):
    """nodes and weights for integrals over the line of sight, 0..H_top km: composite Gauss-Legendre in ln s from s_min
    to H_top (q nodes in each of `panels` equal steps), and 4 Gauss-Legendre nodes on [0, s_min]"""
    x, w = np.polynomial.legendre.leggauss(q)
    e = np.linspace(np.log(s_min), np.log(H_top), panels + 1)
    u = (0.5 * (e[1:] - e[:-1]))[:, None] * x[None, :] + (0.5 * (e[1:] + e[:-1]))[:, None]
    s = np.exp(u); ws = (0.5 * (e[1:] - e[:-1]))[:, None] * w[None, :] * s
    x4, w4 = np.polynomial.legendre.leggauss(4)
    return np.concatenate([0.5 * s_min * (x4 + 1), s.ravel()]), np.concatenate([0.5 * s_min * w4, ws.ravel()])


def phase(kind, c, g=0.0):
    if kind == 'iso': return np.ones_like(c)
    if kind == 'rayleigh': return 0.75 * (1 + c * c)
    if kind == 'hg': return (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5
    raise ValueError(kind)


class Atmosphere:
    """species: dicts with beta0 (extinction at the ground, km^-1), H (scale height, km; np.inf = uniform), ssa (single
    scattering albedo), phase ('iso', 'rayleigh' or 'hg') and g (for 'hg')"""

    def __init__(self, species, H_top=100.0):
        self.species = species; self.H_top = H_top

    def column(self, s):
        """optical depth from the ground straight up to height s"""
        t = np.zeros_like(s, dtype=float)
        for sp in self.species:
            H = sp['H']; t = t + (sp['beta0'] * s if np.isinf(H) else sp['beta0'] * H * -np.expm1(-s / H))
        return t

    def scattering(self, s, cos_theta):
        out = np.zeros(np.broadcast(s, cos_theta).shape)
        for sp in self.species:
            b = sp['beta0'] * sp['ssa'] * (1.0 if np.isinf(sp['H']) else np.exp(-s / sp['H']))
            out = out + b * phase(sp['phase'], cos_theta, sp.get('g', 0.0))
        return out


def isotropic(cos_psi): return np.ones_like(cos_psi)
def lambertian(cos_psi): return cos_psi


def zenith_kernel(D, atm, emission=isotropic, grid=None, transmission=True):
    """K(D) for an array of distances D (km). transmission=False drops both exponentials (only for the exact cases that
    have scattering without extinction, A1, A2 and A4 of P2-PILOTB-EA)."""
    s, w = grid if grid is not None else height_grid(atm.H_top)
    D = np.atleast_1d(np.asarray(D, float))[:, None]; S = s[None, :]
    r2 = D * D + S * S; r = np.sqrt(r2)
    f = atm.scattering(S, -S / r) / (4 * np.pi) * emission(S / r) / r2
    if transmission:
        col = atm.column(S)
        f = f * np.exp(-(col * r / np.where(S > 0, S, 1.0) + col))     # tau_in = column(s) r / s along the straight path
    return f @ w
