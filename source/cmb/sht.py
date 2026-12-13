"""Spherical-harmonic transforms on HEALPix maps with numpy only (healpy is not available here; FEAT-01 amendment 2).

Ring quadrature as in HEALPix's map2alm with iter = 0 and no ring weights, and the matching synthesis (alm2map):
  a_lm = (4 pi / N_pix) sum_p T_p Y*_lm(theta_p, phi_p),  T_p = sum_lm a_lm Y_lm(theta_p, phi_p).
The map comes in the NESTED order and is reordered into rings with HEALPix's own ring geometry (Gorski et al. 2005,
ApJ 622, 759, sect. 4; the same jr / jp formulas as healpix_nest.pix2zphi). Along each ring the pixels are equally spaced
in phi, so the sum over a ring is an FFT. The normalised associated Legendre functions
  lambda_lm(theta) = sqrt((2l+1)/(4 pi) (l-m)!/(l+m)!) P_l^m(cos theta)   (Condon-Shortley phase, as scipy's Y_lm)
come from the standard three-term recursion in l at fixed m, seeded with lambda_mm = -sqrt((2m+1)/(2m)) sin(theta)
lambda_(m-1)(m-1). Seeds below ~1e-150 are carried with a decimal exponent of their own and dropped while they stay
below 1e-150, so nothing underflows near the poles at high m. North and south rings share lambda up to (-1)^(l+m).
Only m >= 0 is stored (real maps): a_l(-m) = (-1)^m conj(a_lm). Tested in science/checks/cmb_map.py (T1-T4)."""
import numpy as np
from healpix_nest import JRLL, JPLL, pix2xyf


class Rings:
    """HEALPix ring geometry for one nside, and the permutation from NESTED to ring order."""

    def __init__(self, nside, chunk=1 << 22):
        N = self.nside = nside; self.npix = 12 * N * N
        jr = np.arange(1, 4 * N)                                    # ring numbers 1 .. 4N-1, north to south
        nr = np.where(jr < N, jr, np.where(jr > 3 * N, 4 * N - jr, N))
        z = np.where(jr < N, 1 - nr * nr / (3.0 * N * N), np.where(jr > 3 * N, -(1 - nr * nr / (3.0 * N * N)), (2 * N - jr) * 2.0 / (3.0 * N)))
        kshift = np.where((jr >= N) & (jr <= 3 * N), (jr - N) & 1, 0)
        self.jr, self.nr, self.z, self.n = jr, nr, z, 4 * nr
        self.phi0 = (1 - kshift) * np.pi / (4 * nr)                # phi of the first pixel of each ring
        self.start = np.concatenate([[0], np.cumsum(self.n)[:-1]])
        assert self.start[-1] + self.n[-1] == self.npix
        # NESTED -> ring order: ring_index[nest] (int32, built in chunks)
        ring_index = np.empty(self.npix, np.int64 if self.npix >= 2 ** 31 else np.int32)
        for a in range(0, self.npix, chunk):
            p = np.arange(a, min(a + chunk, self.npix))
            ix, iy, face = pix2xyf(N, p)
            j = JRLL[face] * N - ix - iy - 1
            n_r = np.where(j < N, j, np.where(j > 3 * N, 4 * N - j, N))
            ks = np.where((j >= N) & (j <= 3 * N), (j - N) & 1, 0)
            jp = (JPLL[face] * n_r + ix - iy + 1 + ks) // 2
            jp = np.where(jp > 4 * N, jp - 4 * N, jp); jp = np.where(jp < 1, jp + 4 * N, jp)
            ring_index[a:a + p.size] = self.start[j - 1] + jp - 1
        self.ring_index = ring_index
        # pairs of rings mirrored in z: north ring k (k = 0 .. 2N-1, the equator last) and south ring 4N-2-k
        self.north = np.arange(0, 2 * N)                            # indices into the ring arrays (jr = 1 .. 2N)
        self.south = 4 * N - 2 - self.north                          # the equator (jr = 2N) is its own mirror
        self.south[-1] = -1

    def to_rings(self, nest_map):
        out = np.empty(self.npix, dtype=np.asarray(nest_map).dtype)
        out[self.ring_index] = nest_map
        return out

    def to_nest(self, ring_map):
        return np.asarray(ring_map)[self.ring_index]


def _ring_fft(R, ring_map, lmax):
    """F[r, m] = sum_j T_rj exp(-i m phi_rj) for every ring r and 0 <= m <= lmax"""
    F = np.zeros((R.z.size, lmax + 1), complex); m = np.arange(lmax + 1)
    N = R.nside; eq = np.where(R.nr == N)[0]
    for a in range(0, eq.size, 256):                                 # equatorial rings: all 4N long
        rr = eq[a:a + 256]
        X = np.fft.fft(ring_map[R.start[rr][:, None] + np.arange(4 * N)[None, :]], axis=1)
        F[rr] = X[:, m % (4 * N)] * np.exp(-1j * np.outer(R.phi0[rr], m))
    for r in np.where(R.nr < N)[0]:                                  # polar rings: 4 nr long (m folds for 4 nr <= lmax)
        X = np.fft.fft(ring_map[R.start[r]:R.start[r] + R.n[r]])
        F[r] = X[m % R.n[r]] * np.exp(-1j * m * R.phi0[r])
    return F


def _ring_ifft(R, G, lmax):
    """T_rj = sum_m G[r, m] exp(i m phi_rj) over -lmax <= m <= lmax with G[r, -m] = conj(G[r, m]) (a real map)"""
    out = np.empty(R.npix); m = np.arange(lmax + 1); N = R.nside
    c = G.copy(); c[:, 1:] *= 2                                      # Re sum_{m>=0} c_m e^{i m phi}
    eq = np.where(R.nr == N)[0]
    for a in range(0, eq.size, 128):
        rr = eq[a:a + 128]
        vals = c[rr] * np.exp(1j * np.outer(R.phi0[rr], m)); d = np.zeros((rr.size, 4 * N), complex)
        if lmax < 4 * N:
            d[:, m] = vals
        else:
            for j in range(rr.size): np.add.at(d[j], m % (4 * N), vals[j])
        out[R.start[rr][:, None] + np.arange(4 * N)[None, :]] = (np.fft.ifft(d, axis=1) * 4 * N).real
    for r in np.where(R.nr < N)[0]:
        n = R.n[r]; d = np.zeros(n, complex)
        np.add.at(d, m % n, c[r] * np.exp(1j * m * R.phi0[r]))
        out[R.start[r]:R.start[r] + n] = (np.fft.ifft(d) * n).real
    return out


def legendre_rows(lmax, z, m_list=None):
    """yield (m, Lam) for m = 0 .. lmax, Lam[l - m, k] = lambda_lm(z_k); seeds kept with decimal exponents (see top)"""
    z = np.asarray(z, float); s = np.sqrt(np.maximum(0.0, 1 - z * z)); ls = np.log10(np.where(s > 0, s, 1e-300))
    L0 = np.full(z.size, np.log10(1 / np.sqrt(4 * np.pi)))          # log10 |lambda_mm|
    direct = np.full(z.size, 1 / np.sqrt(4 * np.pi))                 # lambda_mm by plain products (exact while > 1e-150)
    for m in range(lmax + 1):
        if m > 0:
            L0 = L0 + 0.5 * np.log10((2 * m + 1) / (2 * m)) + ls
            direct = direct * (-np.sqrt((2 * m + 1) / (2 * m)) * s)
        Lam = np.zeros((lmax - m + 1, z.size))
        k = np.maximum(0, np.ceil((-L0 - 150) / 300)).astype(np.int64)     # carried exponent: actual = scaled x 1e-300 k
        cur = np.where(k == 0, direct, (-1.0) ** m * 10.0 ** (L0 + 300 * k))
        Lam[0] = np.where(k == 0, cur, 0.0)
        if lmax > m:
            prev, cur = cur, np.sqrt(2 * m + 3) * z * cur
            Lam[1] = np.where(k == 0, cur, 0.0)
        carry = bool(k.any())
        for l in range(m + 2, lmax + 1):
            a = np.sqrt((4.0 * l * l - 1) / (l * l - m * m)); b = np.sqrt(((l - 1.0) ** 2 - m * m) / (4.0 * (l - 1) ** 2 - 1))
            prev, cur = cur, a * (z * cur - b * prev)
            if carry:
                big = (k > 0) & (np.abs(cur) > 1e150)
                if big.any():
                    cur = np.where(big, cur * 1e-300, cur); prev = np.where(big, prev * 1e-300, prev); k = k - big
                    carry = bool(k.any())
                Lam[l - m] = np.where(k == 0, cur, 0.0)
            else:
                Lam[l - m] = cur
        yield m, Lam


def map2alm(R, nest_map, lmax):
    """a_lm (lmax+1 x lmax+1 complex, [l, m], m <= l) of a NESTED map by ring quadrature (iter = 0, no weights)"""
    F = _ring_fft(R, R.to_rings(np.asarray(nest_map, float)), lmax) * (4 * np.pi / R.npix)
    FN = F[R.north]; FS = np.where(R.south[:, None] >= 0, F[np.maximum(R.south, 0)], 0)
    Fsum, Fdif = FN + FS, FN - FS                                    # l + m even: lambda(-z) = lambda(z); odd: minus
    alm = np.zeros((lmax + 1, lmax + 1), complex)
    for m, Lam in legendre_rows(lmax, R.z[R.north]):
        l = np.arange(m, lmax + 1); even = (l + m) % 2 == 0
        P = Lam @ np.column_stack([Fsum[:, m].real, Fsum[:, m].imag, Fdif[:, m].real, Fdif[:, m].imag])   # real products
        alm[l, m] = np.where(even, P[:, 0] + 1j * P[:, 1], P[:, 2] + 1j * P[:, 3])
    return alm


def alm2map(R, alm, lmax):
    """the NESTED map of a_lm (lmax+1 x lmax+1, [l, m]) at the pixel centres"""
    nN = R.north.size; GN = np.zeros((nN, lmax + 1), complex); GS = np.zeros((nN, lmax + 1), complex)
    for m, Lam in legendre_rows(lmax, R.z[R.north]):
        l = np.arange(m, lmax + 1); even = (l + m) % 2 == 0
        ae = alm[l[even], m]; ao = alm[l[~even], m]
        E = ae.real @ Lam[even] + 1j * (ae.imag @ Lam[even]); O = ao.real @ Lam[~even] + 1j * (ao.imag @ Lam[~even])
        GN[:, m] = E + O; GS[:, m] = E - O
    G = np.zeros((R.z.size, lmax + 1), complex)
    G[R.north] = GN; G[R.south[:-1]] = GS[:-1]
    return R.to_nest(_ring_ifft(R, G, lmax))


def xyf2zphi_cont(nside, x, y, face):
    """direction of a point at continuous face coordinates x, y in [0, nside] (healpix_base xyf2loc); the HEALPix
    projection is equal-area, so points uniform in (x, y) inside a pixel are uniform on the sphere inside it"""
    x = np.asarray(x, float) / nside; y = np.asarray(y, float) / nside; face = np.asarray(face)
    jr = JRLL[face] - x - y
    nr = np.where(jr < 1, jr, np.where(jr > 3, 4 - jr, 1.0))
    z = np.where(jr < 1, 1 - nr * nr / 3, np.where(jr > 3, nr * nr / 3 - 1, (2 - jr) * 2 / 3))
    t = np.mod(JPLL[face] * nr + x - y, 8.0)
    return z, np.where(nr > 1e-15, (np.pi / 4) * t / np.maximum(nr, 1e-300), 0.0)


def cl_from_alm(alm):
    lmax = alm.shape[0] - 1; p = np.abs(alm) ** 2; p[:, 1:] *= 2
    return np.array([p[l, :l + 1].sum() / (2 * l + 1) for l in range(lmax + 1)])


def synalm(cl, lmax, rng):
    """Gaussian a_lm with <|a_lm|^2> = C_l (m = 0 real)"""
    alm = np.zeros((lmax + 1, lmax + 1), complex)
    for l in range(lmax + 1):
        sd = np.sqrt(cl[l]); alm[l, 0] = rng.normal() * sd
        if l: alm[l, 1:l + 1] = (rng.normal(size=l) + 1j * rng.normal(size=l)) * sd / np.sqrt(2)
    return alm


def read_pixwin(path, column='TEMPERATURE'):
    """one column (TEMPERATURE by default, or POLARIZATION) of a HEALPix pixel-window FITS table (pixel_window_nNNNN.fits)"""
    raw = open(path, 'rb').read(); off = 0
    while True:
        cards = []
        while True:
            blk = raw[off:off + 2880]; off += 2880
            cs = [blk[i:i + 80].decode('ascii') for i in range(0, 2880, 80)]; cards += cs
            if any(c[:8] == 'END     ' for c in cs): break
        kv = {c[:8].strip(): c[10:].split('/')[0].strip().strip("'").strip() for c in cards if c[8:10] == '= '}
        if kv.get('XTENSION') == 'BINTABLE': break
        naxis = int(kv.get('NAXIS', 0))
        size = int(np.prod([int(kv[f'NAXIS{i + 1}']) for i in range(naxis)])) * abs(int(kv['BITPIX'])) // 8 if naxis else 0
        off += -(-size // 2880) * 2880
    n1, n2, nf = int(kv['NAXIS1']), int(kv['NAXIS2']), int(kv['TFIELDS'])
    forms = [kv[f'TFORM{i + 1}'].strip() for i in range(nf)]; names = [kv[f'TTYPE{i + 1}'].strip() for i in range(nf)]
    code = {'E': '>f4', 'D': '>f8'}; fields = []
    for nm, fm in zip(names, forms):
        rep = int(fm[:-1]) if len(fm) > 1 else 1
        fields.append((nm, code[fm[-1]], (rep,)) if rep > 1 else (nm, code[fm[-1]]))
    dt = np.dtype(fields); assert dt.itemsize == n1, (dt, n1)
    tab = np.frombuffer(raw, dtype=dt, count=n2, offset=off)
    col = [nm for nm in names if nm.upper().startswith(column)][0]
    return np.asarray(tab[col], float).reshape(-1)


# ---- spin 2 (FEAT-01 amendments 3 and 6): HEALPix's polarization convention (COSMO), after Zaldarriaga & Seljak 1997
# (Phys. Rev. D 55, 1830, app. A) and Gorski et al. 2005: (Q +- iU) = sum +-2a_lm +-2Y_lm, a_E = -(2a + -2a)/2,
# a_B = i (2a - -2a)/2, so that
#   Q = -sum (a_E W_lm + i a_B X_lm),  U = -sum (a_B W_lm - i a_E X_lm),
#   W_lm = (2Y_lm + -2Y_lm)/2 = F1_lm(theta) e^(i m phi),  X_lm = (2Y_lm - -2Y_lm)/2 = F2_lm(theta) e^(i m phi),
# with +-2Y_lm from Y_lm by the spin-raising operator edth = -sin^s (d/dtheta + i/sin d/dphi) sin^-s (Goldberg et al.
# 1967). In terms of the normalised lambda_lm above (Zaldarriaga & Seljak's F1, F2 with N_lm folded in):
#   F1 = n_l [ (2 (m^2 - l) / s^2 - l (l - 1)) lambda_lm + 2 (z / s^2) f_lm lambda_(l-1)m ]
#   F2 = n_l (2 m / s^2) [ f_lm lambda_(l-1)m - (l - 1) z lambda_lm ]
#   n_l = 1 / sqrt((l - 1) l (l + 1) (l + 2)),  f_lm = sqrt((2l + 1) / (2l - 1) (l^2 - m^2)),  s^2 = 1 - z^2.
# Under z -> -z, F1 has the parity (-1)^(l+m) and F2 the opposite one. Tested in science/checks/cmb_redo.py (R5).

def spin2_rows(lmax, z):
    """yield (m, F1, F2) for m = 0 .. lmax: F1[l - m, k] and F2[l - m, k] at z_k for l = m .. lmax (zero for l < 2)"""
    z = np.asarray(z, float); s2 = 1 - z * z
    for m, Lam in legendre_rows(lmax, z):
        l = np.arange(m, lmax + 1, dtype=float)[:, None]
        prev = np.zeros_like(Lam); prev[1:] = Lam[:-1]             # lambda_(l-1)m; lambda_(m-1)m = 0
        n = np.where(l >= 2, 1 / np.sqrt(np.maximum((l - 1) * l * (l + 1) * (l + 2), 1.0)), 0.0)
        f = np.sqrt(np.maximum((2 * l + 1) / np.maximum(2 * l - 1, 1.0) * (l * l - m * m), 0.0))
        F1 = n * ((2 * (m * m - l) / s2 - l * (l - 1)) * Lam + 2 * (z / s2) * f * prev)
        F2 = n * (2 * m / s2) * (f * prev - (l - 1) * z * Lam)
        yield m, F1, F2


def map2alm_spin(R, nest_Q, nest_U, lmax):
    """a_E, a_B ([l, m], m <= l) of NESTED Stokes Q, U (COSMO) by ring quadrature (iter = 0, no weights):
    a_E = -(4 pi / N) sum_p (Q F1 + i U F2) e^(-i m phi),  a_B = -(4 pi / N) sum_p (U F1 - i Q F2) e^(-i m phi)"""
    w = 4 * np.pi / R.npix
    def ns(m_):
        F = _ring_fft(R, R.to_rings(np.asarray(m_, float)), lmax) * w
        FN = F[R.north]; FS = np.where(R.south[:, None] >= 0, F[np.maximum(R.south, 0)], 0)
        return FN + FS, FN - FS
    Qs, Qd = ns(nest_Q); Us, Ud = ns(nest_U)
    aE = np.zeros((lmax + 1, lmax + 1), complex); aB = np.zeros((lmax + 1, lmax + 1), complex)
    for m, F1, F2 in spin2_rows(lmax, R.z[R.north]):
        l = np.arange(m, lmax + 1); even = (l + m) % 2 == 0
        C = np.column_stack([Qs[:, m].real, Qs[:, m].imag, Qd[:, m].real, Qd[:, m].imag, Us[:, m].real, Us[:, m].imag, Ud[:, m].real, Ud[:, m].imag])
        P1 = F1 @ C; P2 = F2 @ C
        F1Q = np.where(even, P1[:, 0] + 1j * P1[:, 1], P1[:, 2] + 1j * P1[:, 3])     # F1: sum for l + m even
        F1U = np.where(even, P1[:, 4] + 1j * P1[:, 5], P1[:, 6] + 1j * P1[:, 7])
        F2Q = np.where(even, P2[:, 2] + 1j * P2[:, 3], P2[:, 0] + 1j * P2[:, 1])     # F2: difference for l + m even
        F2U = np.where(even, P2[:, 6] + 1j * P2[:, 7], P2[:, 4] + 1j * P2[:, 5])
        aE[l, m] = -(F1Q + 1j * F2U); aB[l, m] = -(F1U - 1j * F2Q)
    return aE, aB


def alm2map_spin(R, aE, aB, lmax):
    """NESTED Stokes Q, U (COSMO) of a_E, a_B at the pixel centres"""
    nN = R.north.size; G = {k: np.zeros((nN, lmax + 1), complex) for k in ('QN', 'QS', 'UN', 'US')}
    for m, F1, F2 in spin2_rows(lmax, R.z[R.north]):
        l = np.arange(m, lmax + 1); e = (l + m) % 2 == 0; o = ~e
        def mv(a, F, sel):
            v = a[l[sel], m]; return v.real @ F[sel] + 1j * (v.imag @ F[sel])
        E1e, E1o, B1e, B1o = mv(aE, F1, e), mv(aE, F1, o), mv(aB, F1, e), mv(aB, F1, o)
        E2e, E2o, B2e, B2o = mv(aE, F2, e), mv(aE, F2, o), mv(aB, F2, e), mv(aB, F2, o)
        G['QN'][:, m] = -((E1e + E1o) + 1j * (B2e + B2o)); G['QS'][:, m] = -((E1e - E1o) + 1j * (B2o - B2e))
        G['UN'][:, m] = -((B1e + B1o) - 1j * (E2e + E2o)); G['US'][:, m] = -((B1e - B1o) - 1j * (E2o - E2e))
    out = []
    for k in ('Q', 'U'):
        Gf = np.zeros((R.z.size, lmax + 1), complex); Gf[R.north] = G[k + 'N']; Gf[R.south[:-1]] = G[k + 'S'][:-1]
        out.append(R.to_nest(_ring_ifft(R, Gf, lmax)))
    return out[0], out[1]


def alm2points(alm, lmax, z, phi):
    """a scalar field of a_lm at arbitrary points (z = cos theta, phi)"""
    z = np.asarray(z, float); phi = np.asarray(phi, float); T = np.zeros(z.size)
    for m, Lam in legendre_rows(lmax, z):
        G = alm[m:, m] @ Lam
        T += (1.0 if m == 0 else 2.0) * (G * np.exp(1j * m * phi)).real
    return T


def alm2points_spin(aE, aB, lmax, z, phi):
    """Stokes Q, U (COSMO) of a_E, a_B at arbitrary points (z = cos theta, phi)"""
    z = np.asarray(z, float); phi = np.asarray(phi, float); Q = np.zeros(z.size); U = np.zeros(z.size)
    for m, F1, F2 in spin2_rows(lmax, z):
        e = aE[m:, m]; b = aB[m:, m]; c = 1.0 if m == 0 else 2.0; ph = np.exp(1j * m * phi)
        Q += c * ((-(e @ F1) - 1j * (b @ F2)) * ph).real; U += c * ((-(b @ F1) + 1j * (e @ F2)) * ph).real
    return Q, U


def alm2rows(lmax, z, nphi, phi0, alm=None, aE=None, aB=None):
    """fields on rows of equal z with nphi points each at phi = phi0 + 2 pi k / nphi: the scalar field of alm, or Q and
    U of a_E, a_B (an equal-angle grid; nphi > 2 lmax). Returns an array (len(z), nphi), or two."""
    assert nphi > 2 * lmax
    z = np.asarray(z, float); m_ = np.arange(lmax + 1); c = np.where(m_ == 0, 1.0, 2.0) * np.exp(1j * m_ * phi0)
    def synth(G):
        d = np.zeros((z.size, nphi), complex); d[:, :lmax + 1] = G * c
        return (np.fft.ifft(d, axis=1) * nphi).real
    if alm is not None:
        G = np.zeros((z.size, lmax + 1), complex)
        for m, Lam in legendre_rows(lmax, z): G[:, m] = alm[m:, m] @ Lam
        return synth(G)
    GQ = np.zeros((z.size, lmax + 1), complex); GU = np.zeros_like(GQ)
    for m, F1, F2 in spin2_rows(lmax, z):
        e = aE[m:, m]; b = aB[m:, m]
        GQ[:, m] = -(e @ F1) - 1j * (b @ F2); GU[:, m] = -(b @ F1) + 1j * (e @ F2)
    return synth(GQ), synth(GU)


def gauss_beam(fwhm_rad, lmax, spin=0):
    """a Gaussian beam's window: exp(-[l(l+1) - s^2] sigma^2 / 2), sigma = FWHM / sqrt(8 ln 2) (healpy's gauss_beam; s = 2
    for E and B), zero below l = s"""
    l = np.arange(lmax + 1); sig = fwhm_rad / np.sqrt(8 * np.log(2))
    return np.where(l >= spin, np.exp(-(l * (l + 1) - spin * spin) * sig * sig / 2), 0.0)


def read_pixwin_cols(path):
    """both columns (TEMPERATURE, POLARIZATION) of a HEALPix pixel-window table"""
    return read_pixwin(path), read_pixwin(path, 'POLARIZATION')
