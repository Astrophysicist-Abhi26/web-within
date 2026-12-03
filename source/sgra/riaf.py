"""The hot accretion flow of Sgr A* and its 1.3 mm light: reference code (double precision).

Plasma (RIAF of Broderick et al. 2009, ApJ 697, 45, eqs. 1-3, with r in GM/c^2 as in Pu & Broderick 2018):
    n_e = n0 r^-1.1 exp(-z^2 / 2 rho^2) = n0 r^-1.1 exp(-cot^2(theta) / 2),   T_e = T0 r^-0.84,
    B^2 / 8 pi = n_e m_p c^2 / (6 r beta)   (toroidal field, beta = 10; Broderick et al. write r_S / 12 r).
Emission: thermal synchrotron, Leung, Gammie & Noble (2011, ApJ 737, 21) eq. 31,
    j_nu = n_e sqrt(2) pi e^2 nu_s / (3 K_2(1/Theta_e) c) (X^1/2 + 2^(11/12) X^1/6)^2 exp(-X^1/3),
    nu_s = (2/9) nu_c Theta_e^2 sin(theta_B), X = nu / nu_s, nu_c = e B / (2 pi m_e c),
averaged over isotropic pitch angles with an 8-point Gauss-Legendre rule in cos(theta_B) on [0, 1]
(Broderick et al. also treat the thermal emission as isotropic). Absorption by Kirchhoff's law,
alpha_nu = j_nu / B_nu(T_e). Unpolarized transfer of the invariant I_nu / nu^3 along each ray (Mihalas & Mihalas 1984):
backward from the camera, I_obs = nu_obs^3 sum exp(-tau) S (1 - exp(-dtau)) / nu^3, dtau = alpha_nu (p . u) L dlambda,
with nu = nu_obs (p . u) the frequency in the fluid frame and L = GM/c^2 in cm."""
import numpy as np
from scipy.special import kn
import kerr as K

# CGS
C, ME, MP, QE, KB, HP = 2.99792458e10, 9.1093837015e-28, 1.67262192369e-24, 4.80320471e-10, 1.380649e-16, 6.62607015e-27
G, MSUN, PC = 6.6743e-8, 1.98847e33, 3.0856775814913673e18
RAD_UAS = 206264.80624709636e6


class SgrA:
    """M and R0 from the project's constants file (GRAVITY 2022)"""
    def __init__(self, M_msun=4.297e6, D_kpc=8.277):
        self.M_msun, self.D_kpc = M_msun, D_kpc
        self.L = G * M_msun * MSUN / C ** 2           # cm
        self.D = D_kpc * 1e3 * PC                      # cm
        self.theta_g_uas = self.L / self.D * RAD_UAS    # 5.124 uas


GL_X, GL_W = np.polynomial.legendre.leggauss(8)
GL_MU, GL_W = 0.5 * (GL_X + 1), 0.5 * GL_W          # nodes and weights on [0, 1]


def k2_as(x):
    """K_2(x) = K_0(x) + 2 K_1(x) / x from the polynomial fits of Abramowitz & Stegun (1964), 9.8.1-9.8.8 (the same
    fits the GPU shader uses); compared with scipy in check P2-BH-EHT"""
    x = np.asarray(x, float)
    t = np.minimum(x / 3.75, 1.0) ** 2
    I0 = 1 + t * (3.5156229 + t * (3.0899424 + t * (1.2067492 + t * (0.2659732 + t * (0.0360768 + t * 0.0045813)))))
    I1 = x * (0.5 + t * (0.87890594 + t * (0.51498869 + t * (0.15084934 + t * (0.02658733 + t * (0.00301532 + t * 0.00032411))))))
    y = np.minimum(x, 2.0) ** 2 / 4
    K0s = -np.log(np.minimum(x, 2.0) / 2) * I0 - 0.57721566 + y * (0.42278420 + y * (0.23069756 + y * (0.03488590 + y * (0.00262698 + y * (0.00010750 + y * 0.0000074)))))
    K1s = (np.log(np.minimum(x, 2.0) / 2) * I1 + (1 / np.minimum(x, 2.0)) * (1 + y * (0.15443144 + y * (-0.67278579 + y * (-0.18156897 + y * (-0.01919402 + y * (-0.00110404 + y * -0.00004686)))))))
    z = 2 / np.maximum(x, 2.0)
    e = np.exp(-np.maximum(x, 2.0)) / np.sqrt(np.maximum(x, 2.0))
    K0l = e * (1.25331414 + z * (-0.07832358 + z * (0.02189568 + z * (-0.01062446 + z * (0.00587872 + z * (-0.00251540 + z * 0.00053208))))))
    K1l = e * (1.25331414 + z * (0.23498619 + z * (-0.03655620 + z * (0.01504268 + z * (-0.00780353 + z * (0.00325614 + z * -0.00068245))))))
    K0 = np.where(x <= 2, K0s, K0l)
    K1 = np.where(x <= 2, K1s, K1l)
    return K0 + 2 * K1 / x


def jnu_iso(nu, ne, Te, B, k2=None):
    """thermal synchrotron emissivity (erg s^-1 cm^-3 Hz^-1 sr^-1), averaged over isotropic pitch angles"""
    th = KB * Te / (ME * C * C)
    nuc = QE * B / (2 * np.pi * ME * C)
    K2v = kn(2, 1 / th) if k2 is None else k2(1 / th)
    j = 0.0
    for mu, w in zip(GL_MU, GL_W):
        st = np.sqrt(1 - mu * mu)
        nus = np.maximum((2 / 9) * nuc * th * th * st, 1e-300)
        X = np.minimum(nu / nus, 1e30)
        f = (np.sqrt(X) + 2 ** (11 / 12) * X ** (1 / 6)) ** 2
        j = j + w * ne * np.sqrt(2) * np.pi * QE * QE * nus / (3 * K2v * C) * f * np.exp(-X ** (1 / 3))
    return np.where(ne > 0, j, 0.0)


def planck(nu, T):
    x = HP * nu / (KB * T)
    return 2 * HP * nu ** 3 / C ** 2 / np.expm1(np.minimum(x, 700))


class RIAF:
    def __init__(self, n0, T0=3.0e11, beta=10.0, a=0.94, k2=None, flow=None):
        """flow: None for the W4-05 Keplerian/plunging flow, or (alpha, beta) of the sub-Keplerian flow of Pu et al.
        (2016) (kerr.flow_u_bl; W4-06 uses (0.5, 0.5)). beta here is the plasma beta, not the flow's."""
        self.n0, self.T0, self.beta, self.a, self.k2, self.flow = n0, T0, beta, a, k2, flow

    def plasma(self, r, th):
        ne = self.n0 * r ** -1.1 * np.exp(-0.5 / np.tan(th) ** 2)
        Te = self.T0 * r ** -0.84
        B = np.sqrt(8 * np.pi * ne * MP * C * C / (6 * r * self.beta))
        return ne, Te, B


def render(model, sgr, inc, nus, fov=16.0, npix=128, eps=0.01, R=1.0e4, r_out=100.0, alpha0=0.0, beta0=0.0, texture=None):
    """image of the flow seen from far away: specific intensity (erg s^-1 cm^-2 Hz^-1 sr^-1) on an npix x npix grid
    of half-width fov (M) about (alpha0, beta0), for each observing frequency in nus. Returns dict with images,
    flux (Jy), pixel size (M and uas) and diagnostics."""
    a = model.a
    g1 = (np.arange(npix) + 0.5) / npix * 2 * fov - fov
    AL, BE = np.meshgrid(g1 + alpha0, g1 + beta0)                    # image rows = beta, columns = alpha
    al, be = AL.ravel(), BE.ravel()
    X, P = K.far_rays(al, be, inc, a, R=R)
    nus = np.atleast_1d(np.asarray(nus, float))
    Iinv = np.zeros((nus.size, al.size))
    tau = np.zeros((nus.size, al.size))
    diag = {'bad_density_weight': 0.0, 'all_density_weight': 0.0}

    def on_step(idx, Xa, Pa, Xb, Pb, h):
        Xm, Pm = 0.5 * (Xa + Xb), 0.5 * (Pa + Pb)
        r, _ = K.ks_r(Xm[0], Xm[1], Xm[2], -a)
        sel = r < r_out
        if not np.any(sel):
            return
        j = np.where(sel)[0]
        E, ok, rr, th = K.fluid_energy(Xm[:, j], Pm[:, j], a, *(model.flow or (None, None)))
        ne, Te, B = model.plasma(rr, th)
        if texture is not None:
            ne = ne * texture(Xm[:, j], rr, th)
        w = ne * h[j]
        diag['all_density_weight'] += float(np.sum(w[rr > K.horizon(a)]))
        diag['bad_density_weight'] += float(np.sum(w[(~ok) & (rr > K.horizon(a))]))
        okE = ok & (E > 0)
        if not np.any(okE):
            return
        jj, E, ne, Te, B, hh = j[okE], E[okE], ne[okE], Te[okE], B[okE], h[j][okE]
        ii = idx[jj]
        for k, nu in enumerate(nus):
            nuf = nu * E
            jnu = jnu_iso(nuf, ne, Te, B, model.k2)
            Bn = planck(nuf, Te)
            anu = np.where(Bn > 0, jnu / np.maximum(Bn, 1e-300), 0.0)
            dtau = anu * E * sgr.L * hh
            Iinv[k, ii] += np.exp(-tau[k, ii]) * (Bn / nuf ** 3) * (-np.expm1(-dtau))
            tau[k, ii] += dtau

    res = K.trace(X, P, a, eps=eps, n_cross=0, max_steps=200000, on_step=on_step, r_esc=r_out)
    pix = 2 * fov / npix
    dOmega = (pix * sgr.L / sgr.D) ** 2
    imgs = (nus[:, None] ** 3 * Iinv).reshape(nus.size, npix, npix)
    flux = imgs.reshape(nus.size, -1).sum(axis=1) * dOmega / 1e-23
    return dict(I=imgs, flux_Jy=flux, nus=nus, pix_M=pix, pix_uas=pix * sgr.theta_g_uas, fov=fov, npix=npix,
                fate=res['fate'].reshape(npix, npix), tau=tau.reshape(nus.size, npix, npix),
                bad_fraction=diag['bad_density_weight'] / max(diag['all_density_weight'], 1e-300), steps=int(res['steps'].max()))


def brightness_temperature(I, nu):
    return I * C * C / (2 * KB * nu * nu)


def gauss_blur(img, pix_uas, fwhm_uas):
    """circular Gaussian blur by FFT (zero-padded)"""
    n = img.shape[0]
    pad = np.zeros((2 * n, 2 * n))
    pad[:n, :n] = img
    k = np.fft.fftfreq(2 * n, d=pix_uas)
    KX, KY = np.meshgrid(k, k)
    sig = fwhm_uas / (2 * np.sqrt(2 * np.log(2)))
    F = np.fft.fft2(pad) * np.exp(-2 * np.pi ** 2 * sig ** 2 * (KX ** 2 + KY ** 2))
    return np.real(np.fft.ifft2(F))[:n, :n]


def ring_diameter(img, pix_uas, nang=360, rmin_uas=15.0, rmax_uas=45.0, centre_box_uas=10.0, fixed_centre=False):
    """ring diameter (uas): twice the mean radius of the brightness peak along nang directions, searched in the annulus
    rmin..rmax about the centre that minimizes the spread of those radii, the centre being searched within centre_box
    of the black hole (image middle) - REX-like (Chael et al. 2019; BH-K amendment 1). Returns (d, std, centre offset)."""
    from scipy.ndimage import map_coordinates
    from scipy.optimize import minimize
    n = img.shape[0]
    c0 = (n - 1) / 2
    ang = np.arange(nang) * 2 * np.pi / nang
    rr = np.arange(rmin_uas, rmax_uas, 0.05)

    def peaks(c):
        xs = c[0] + (rr[None, :] / pix_uas) * np.cos(ang)[:, None]
        ys = c[1] + (rr[None, :] / pix_uas) * np.sin(ang)[:, None]
        prof = map_coordinates(img, [ys.ravel(), xs.ravel()], order=3, mode='nearest').reshape(nang, rr.size)
        return rr[np.argmax(prof, axis=1)]
    if fixed_centre:
        pk = peaks([c0, c0])
        return 2 * float(np.mean(pk)), float(np.std(pk)), [0.0, 0.0]
    lim = centre_box_uas / pix_uas

    def spread(c):
        if abs(c[0] - c0) > lim or abs(c[1] - c0) > lim:
            return 1e9
        return np.std(peaks(c))
    best = None
    for dx in np.linspace(-1, 1, 9) * lim:
        for dy in np.linspace(-1, 1, 9) * lim:
            s = spread([c0 + dx, c0 + dy])
            if best is None or s < best[0]:
                best = (s, [c0 + dx, c0 + dy])
    opt = minimize(spread, best[1], method='Nelder-Mead', options={'xatol': 0.01, 'fatol': 1e-4})
    pk = peaks(opt.x)
    return 2 * float(np.mean(pk)), float(np.std(pk)), [(opt.x[0] - c0) * pix_uas, (opt.x[1] - c0) * pix_uas]


def mring_fit(img, pix_uas, fwhm_uas):
    """fit a thin ring (radius R, Gaussian radial width w, brightness 1 + m cos(phi - phi0)) convolved with the same
    Gaussian beam to a blurred image; returns the fitted diameter 2R (uas) and the parameters (INFO estimator)"""
    from scipy.optimize import least_squares
    n = img.shape[0]
    g = (np.arange(n) - (n - 1) / 2) * pix_uas
    XX, YY = np.meshgrid(g, g)
    scale = img.max()

    def model(p):
        R, w, m, ph0, A, x0, y0 = p
        rr = np.hypot(XX - x0, YY - y0)
        ph = np.arctan2(YY - y0, XX - x0)
        base = A * np.exp(-0.5 * ((rr - R) / max(w, 0.5)) ** 2) * (1 + m * np.cos(ph - ph0))
        return gauss_blur(base, pix_uas, fwhm_uas)
    p0 = [26.0, 3.0, 0.5, np.pi, 1.0, 0.0, 0.0]
    fit = least_squares(lambda p: (model(p) - img / scale).ravel(), p0,
                        bounds=([10, 0.5, 0, -10, 0, -15, -15], [45, 15, 1, 10, 100, 15, 15]))
    R, w, m, ph0, A, x0, y0 = fit.x
    return 2 * float(R), {'R_uas': float(R), 'width_uas': float(w), 'm': float(m), 'phi0_deg': float(np.degrees(ph0) % 360),
                          'centre_uas': [float(x0), float(y0)], 'rms_residual_rel': float(np.sqrt(np.mean(fit.fun ** 2)))}
