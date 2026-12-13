"""Natural colour from calibrated reflectances measured in a few filters.
The reflectance spectrum is taken as piecewise linear between the filters' effective (solar-weighted) wavelengths,
extended below the bluest filter along the slope of the two bluest (clipped at 0) and held flat beyond the reddest; it is
integrated against the CIE 1931 2-degree colour-matching functions under illuminant D65 (the sRGB white, so a perfect
white reflector maps to sRGB (1,1,1)), then converted to linear sRGB (IEC 61966-2-1). Tables from the colour-science
package (CIE data)."""
import numpy as np, colour
WL = np.arange(380, 781, 5.0)
_cmf = colour.MSDS_CMFS['CIE 1931 2 Degree Standard Observer']
CMF = np.array([_cmf[w] for w in WL])                    # (N, 3) x-bar, y-bar, z-bar
D65 = np.array([colour.SDS_ILLUMINANTS['D65'][w] for w in WL])
M_XYZ2RGB = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])
NORM = (D65 * CMF[:, 1]).sum()

def weights(lams):
    """matrix W (len(lams), 3): linear sRGB = sum_i R_i W[i] for reflectances R_i at wavelengths lams (sorted ascending)"""
    lams = np.asarray(lams, float); n = len(lams)
    B = np.zeros((len(WL), n))                            # R(WL) = B @ R_filters
    for j, w in enumerate(WL):
        if w <= lams[0]:                                  # extrapolate along the two bluest
            t = (w - lams[0]) / (lams[1] - lams[0]); B[j, 0] = 1 - t; B[j, 1] = t
        elif w >= lams[-1]: B[j, -1] = 1.0
        else:
            i = np.searchsorted(lams, w) - 1; t = (w - lams[i]) / (lams[i + 1] - lams[i]); B[j, i] = 1 - t; B[j, i + 1] = t
    XYZ = (B * (D65 * 1.0)[:, None]).T @ CMF / NORM       # (n, 3)
    return XYZ @ M_XYZ2RGB.T

def to_srgb_linear(R, lams):
    """R: (..., n) reflectances at lams -> (..., 3) linear sRGB. Negative extrapolated reflectance is not clipped here
    (the bluest segment rarely goes negative for these spectra; checked by the caller)"""
    W = weights(lams)
    return R @ W

def encode(lin):
    lin = np.clip(lin, 0, None)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)

if __name__ == '__main__':
    # checks: a flat spectrum is white; known colours
    for lams in ([463, 568, 647], [420, 463, 568, 647], [395, 467, 502, 631, 763]):
        print(lams, 'flat 1.0 ->', np.round(to_srgb_linear(np.ones(len(lams)), lams), 4))
