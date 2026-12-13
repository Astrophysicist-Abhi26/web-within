"""P2-BH-STARS (task W4-08): stars behind the hole are points, magnified as the lens magnifies them.

Tests fixed beforehand in science/prereg/W4-07_thin_disc.json:
  S1 a star of unit flux 30 deg off the hole seen from 4000 M sums to 1 within 2%; a star whose primary image falls
     5 deg outside the shadow's edge (default view) sums to the magnification computed from the ray map (finite-difference
     Jacobian of the escape directions, independent of the star kernel) within 5%;
  S2 no isolated star image is longer than 3 pixels (4 sigma along its major axis, from second moments) at the default view.
Rendered headless (Chromium, SwiftShader) from the page built by source/sgra/web/build.py, one ray per pixel centre."""
import asyncio, json, sys
import numpy as np
from common import record, REPO
import bh_disc_gpu as BG

PRE = REPO / 'science' / 'prereg' / 'W4-07_thin_disc.json'
import os
LEGACY = os.environ.get('LEGACY') == '1'                              # INFO run: the 4 December method (stars as round sky patches)
VIEW = 'dist=30&th=150&fov=64' + ('&pts=0' if LEGACY else '&pts=1')


def omega(n, fov_deg):
    t = np.tan(np.radians(fov_deg) / 2)
    u = ((np.arange(n) + 0.5) / n * 2 - 1) * t
    U, V = np.meshgrid(u, u)
    return (2 * t / n) ** 2 / (1 + U * U + V * V) ** 1.5


def lum(img):
    return 0.2126 * img[..., 1] + 0.7152 * img[..., 2] + 0.0722 * img[..., 3]


def tangent(d):
    t1 = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.9 else np.cross(d, [1.0, 0, 0])
    t1 /= np.linalg.norm(t1)
    return t1, np.cross(d, t1)


def main():
    BG.build()
    res, ok = {}, True
    # S1a: flat-ish space
    n = 256
    im = asyncio.run(BG.grab(f'startest=30&dist=4000&th=150&fov=90&pts=1&px={n}'))
    tot = float((lum(im) * omega(n, 90)).sum())
    s1a = abs(tot - 1) < 0.02
    res['S1a_far_star_total_flux'] = {'sum': tot, 'expected': 1.0, 'pass': s1a}
    # S1b: near the shadow
    dm = asyncio.run(BG.grab(f'dirmap=1&{VIEW}&px={n}'))
    fate, D = dm[..., 0], dm[..., 1:4]
    j0 = n // 2
    row = fate[j0]
    i_edge = next(i for i in range(n // 2, n) if row[i] == 0.0)
    i0 = i_edge + int(round(5 / (64 / n)))
    d0 = D[j0, i0] / np.linalg.norm(D[j0, i0])
    t1, t2 = tangent(d0)
    dx = (D[j0, i0 + 1] - D[j0, i0 - 1]) / 2
    dy = (D[j0 + 1, i0] - D[j0 - 1, i0]) / 2
    J = np.array([[dx @ t1, dy @ t1], [dx @ t2, dy @ t2]])
    om = omega(n, 64)
    mu = float(om[j0, i0] / abs(np.linalg.det(J)))
    st = asyncio.run(BG.grab(f'stardir={d0[0]:.9f},{d0[1]:.9f},{d0[2]:.9f}&{VIEW}&px={n}'))
    L = lum(st) * om
    win = L[j0 - 6:j0 + 7, i0 - 6:i0 + 7]
    got = float(win.sum())
    s1b = abs(got / mu - 1) < 0.05
    res['S1b_near_shadow'] = {'pixel': [int(i0), int(j0)], 'shadow_edge_pixel': int(i_edge), 'magnification_from_ray_map': mu, 'primary_image_flux': got,
                              'rel_dev': got / mu - 1, 'flux_elsewhere_INFO': float(L.sum() - got), 'pass': s1b}
    # S2 (as amended, see the prereg): single stars one at a time, primary image 1-30 deg outside the shadow's edge in 8
    # directions; every image of each star (local maxima above 1e-4 of the brightest) measured by second moments
    from scipy import ndimage
    yy, xx = np.mgrid[-3:4, -3:4]
    def length(Y, j, i):
        w = np.clip(Y[j - 3:j + 4, i - 3:i + 4], 0, None); m = w.sum()
        cx, cy = (w * xx).sum() / m, (w * yy).sum() / m
        cxx, cyy, cxy = (w * (xx - cx) ** 2).sum() / m, (w * (yy - cy) ** 2).sum() / m, (w * (xx - cx) * (yy - cy)).sum() / m
        return 4 * np.sqrt(0.5 * (cxx + cyy) + np.sqrt(max(0.25 * (cxx - cyy) ** 2 + cxy ** 2, 0)))
    cy0, cx0 = np.argwhere(fate == 1.0).mean(0)                          # the shadow's centre on the 256 px map
    lens, per = [], []
    for k in range(8):
        ang = 2 * np.pi * (k + 0.5) / 8
        edge = next(t for t in np.arange(0, 200, 0.5) if fate[int(round(cy0 + t * np.sin(ang))), int(round(cx0 + t * np.cos(ang)))] == 0.0)
        for deg in (1, 2, 5, 10, 20, 30):
            t = edge + deg / (64 / n)
            ii, jj = int(round(cx0 + t * np.cos(ang))), int(round(cy0 + t * np.sin(ang)))
            if not (3 <= ii < n - 3 and 3 <= jj < n - 3) or fate[jj, ii] != 0.0:
                continue
            dd = D[jj, ii] / np.linalg.norm(D[jj, ii])
            im1 = asyncio.run(BG.grab(f'stardir={dd[0]:.9f},{dd[1]:.9f},{dd[2]:.9f}&{VIEW}&px={n}'))
            Y = np.nan_to_num(lum(im1))
            mx = ndimage.maximum_filter(Y, size=3)
            pk = np.argwhere((Y == mx) & (Y > 1e-4 * Y.max()))
            for (j, i) in pk:
                if 3 <= j < n - 3 and 3 <= i < n - 3:
                    L1 = float(length(Y, j, i)); lens.append(L1); per.append([k, deg, int(i), int(j), L1, float(Y[j, i] / Y.max())])
    lens = np.array(lens)
    s2 = lens.size >= 40 and float(lens.max()) < 3.0
    res['S2_image_lengths'] = {'images_measured': int(lens.size), 'stars_rendered': len({(p[0], p[1]) for p in per}), 'max_length_px': float(lens.max()),
                               'p99_length_px': float(np.percentile(lens, 99)), 'median_length_px': float(np.median(lens)), 'pass': s2, 'per_image': per}
    # INFO: the crowded field (every S-star and the statistical cluster), where unresolved pairs make some peaks long
    n2 = 512
    sky = asyncio.run(BG.grab(f'starsonly=1&{VIEW}&px={n2}'))
    Ys = np.nan_to_num(lum(sky)); mxs = ndimage.maximum_filter(Ys, size=3); bg = ndimage.median_filter(Ys, size=15)
    cl = []
    for (j, i) in np.argwhere((Ys == mxs) & (Ys > 20 * np.maximum(bg, 1e-30)) & (Ys > 0)):
        if 6 <= j < n2 - 6 and 6 <= i < n2 - 6:
            w11 = Ys[j - 5:j + 6, i - 5:i + 6]; pk11 = (mxs[j - 5:j + 6, i - 5:i + 6] == w11) & (w11 > 0.01 * Ys[j, i]); pk11[5, 5] = False
            if not pk11.any():
                cl.append(length(np.clip(Ys - bg[j, i], 0, None), j, i))
    cl = np.array(cl)
    res['crowded_field_INFO'] = {'peaks': int(cl.size), 'median_length_px': float(np.median(cl)), 'p95_length_px': float(np.percentile(cl, 95)),
                                 'longer_than_3px': int((cl > 3).sum()), 'nan_pixels': int(np.isnan(sky).sum())}
    ok = s1a and s1b and s2
    np.savez_compressed(REPO / 'science' / 'evidence' / ('P2-BH-STARS-LEGACY_images.npz' if LEGACY else 'P2-BH-STARS_images.npz'), far=im.astype(np.float32), dirmap=dm.astype(np.float32), star=st.astype(np.float32), sky=sky.astype(np.float32))
    record('P2-BH-STARS-LEGACY' if LEGACY else 'P2-BH-STARS', ['W4-08'], 'INFO' if LEGACY else ('PASS' if ok else 'FAIL'),
           f"S1a far star {tot:.4f} (1 +- 0.02); S1b near the shadow {got:.4g} vs magnification {mu:.4g} ({100 * (got / mu - 1):+.1f}%, limit 5%); "
           f"S2 longest image of a single star {res['S2_image_lengths']['max_length_px']:.2f} px of {lens.size} (limit 3)",
           res, inputs=[PRE, REPO / 'source/sgra/web/page.html', REPO / 'source/sgra/web/kerr_glsl.js'],
           tolerance={k: json.load(open(PRE))['tests'][k] for k in ('S1_point_flux', 'S2_point_shape')},
           limitations=['one ray per pixel centre; the page averages 16 jittered passes', 'SwiftShader single precision'])


if __name__ == '__main__':
    main()
