"""HEALPix in the NESTED scheme with numpy only (no healpy here): pixel centres, the pixel of a direction, and the
continuous face coordinates a shader needs to sample a face atlas. Formulas of Gorski et al. (2005, ApJ 622, 759) as
written in HEALPix's pix2ang_nest / ang2pix_nest (healpix_base). Tested in science/checks/cmb_map.py (G1-G5).

Conventions: theta = colatitude, phi = longitude (radians); z = cos(theta). Faces 0-3 north, 4-7 equatorial, 8-11
south. A face holds nside x nside pixels on a grid (ix, iy); its nested index interleaves the bits of ix (even bits)
and iy (odd bits)."""
import numpy as np

JRLL = np.array([2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4])
JPLL = np.array([1, 3, 5, 7, 0, 2, 4, 6, 1, 3, 5, 7])


def _spread(v):
    """the bits of v moved to the even positions (v < 2^16)"""
    v = np.asarray(v, dtype=np.int64)
    v = (v | (v << 8)) & 0x00FF00FF
    v = (v | (v << 4)) & 0x0F0F0F0F
    v = (v | (v << 2)) & 0x33333333
    v = (v | (v << 1)) & 0x55555555
    return v


def _compress(v):
    """inverse of _spread: the even bits of v gathered"""
    v = np.asarray(v, dtype=np.int64) & 0x55555555
    v = (v | (v >> 1)) & 0x33333333
    v = (v | (v >> 2)) & 0x0F0F0F0F
    v = (v | (v >> 4)) & 0x00FF00FF
    v = (v | (v >> 8)) & 0x0000FFFF
    return v


def xyf2pix(nside, ix, iy, face):
    return np.asarray(face, np.int64) * nside * nside + _spread(ix) + (_spread(iy) << 1)


def pix2xyf(nside, pix):
    pix = np.asarray(pix, np.int64); npf = nside * nside
    face = pix // npf; p = pix % npf
    return _compress(p), _compress(p >> 1), face


def pix2zphi(nside, pix):
    """centre of each pixel: (z, phi)"""
    ix, iy, face = pix2xyf(nside, pix)
    jr = JRLL[face] * nside - ix - iy - 1
    nr = np.where(jr < nside, jr, np.where(jr > 3 * nside, 4 * nside - jr, nside))
    z = np.where(jr < nside, 1 - nr * nr / (3.0 * nside * nside),
                 np.where(jr > 3 * nside, -(1 - nr * nr / (3.0 * nside * nside)), (2 * nside - jr) * 2.0 / (3.0 * nside)))
    kshift = np.where((jr >= nside) & (jr <= 3 * nside), (jr - nside) & 1, 0)
    jp = (JPLL[face] * nr + ix - iy + 1 + kshift) // 2
    jp = np.where(jp > 4 * nside, jp - 4 * nside, jp); jp = np.where(jp < 1, jp + 4 * nside, jp)
    phi = (jp - (kshift + 1) * 0.5) * (np.pi / 2 / nr)
    return z, phi


def zphi2xyf_cont(nside, z, phi):
    """continuous face coordinates of a direction: x, y in [0, nside], and the face. The pixel is (floor x, floor y)."""
    z = np.asarray(z, float); phi = np.asarray(phi, float)
    za = np.abs(z); tt = np.mod(phi * (2 / np.pi), 4.0)
    # equatorial belt
    t1 = nside * (0.5 + tt); t2 = nside * (z * 0.75)
    jp = t1 - t2; jm = t1 + t2
    ifp = np.floor(jp / nside).astype(np.int64); ifm = np.floor(jm / nside).astype(np.int64)
    face_e = np.where(ifp == ifm, ifp | 4, np.where(ifp < ifm, ifp, ifm + 8))
    x_e = jm - ifm * nside; y_e = nside - (jp - ifp * nside)
    # polar caps
    ntt = np.minimum(3, np.floor(tt).astype(np.int64)); tp = tt - ntt
    tmp = nside * np.sqrt(3 * (1 - za))
    jpp = np.minimum(tp * tmp, nside); jmp = np.minimum((1 - tp) * tmp, nside)
    north = z > 0
    face_p = np.where(north, ntt, ntt + 8)
    x_p = np.where(north, nside - jmp, jpp); y_p = np.where(north, nside - jpp, jmp)
    eq = za <= 2.0 / 3.0
    return np.where(eq, x_e, x_p), np.where(eq, y_e, y_p), np.where(eq, face_e, face_p)


def zphi2pix(nside, z, phi):
    x, y, f = zphi2xyf_cont(nside, z, phi)
    ix = np.clip(np.floor(x).astype(np.int64), 0, nside - 1); iy = np.clip(np.floor(y).astype(np.int64), 0, nside - 1)
    return xyf2pix(nside, ix, iy, f)


def lb2zphi(l_deg, b_deg):
    return np.sin(np.radians(b_deg)), np.radians(l_deg)


def atlas(nside, values, fill=0.0):
    """a 4 x 3 atlas of the twelve faces (face f at column f % 4, row f // 4), texel (ix, iy) of a face = its pixel"""
    A = np.full((3 * nside, 4 * nside), fill, dtype=np.asarray(values).dtype)
    ix, iy, face = pix2xyf(nside, np.arange(12 * nside * nside))
    A[(face // 4) * nside + iy, (face % 4) * nside + ix] = values
    return A
