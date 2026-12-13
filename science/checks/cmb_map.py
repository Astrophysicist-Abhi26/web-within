"""P2-CMB-MAP (task FEAT-01, decision D9): the CMB map as shipped to the page, against the Planck PR3 source.

Pre-registered in science/prereg/FEAT-01_cmb.json (13 Dec 2026, 15:45 IST):
  M1 fidelity: the shipped map, decoded the way the page samples it, against the same downgrade of the source FITS map:
     RMS of the difference <= 1% of the source's RMS inside the SMICA confidence mask.
  M2 orientation (on the page: the dipole view's hottest point within 1 deg of Planck's direction; the Galactic centre
     at (0, 0) within 0.1 deg) and M3 spectrum (needs a spherical-harmonic transform) are run when the page exists /
     when a transform is available; until then this check is BLOCKED with M1's result recorded.
Self-tests of the numpy HEALPix code (not pre-registered, INFO): G1 base pixels at Nside 1, G2 round trips, G3 equal
areas, G4 the confidence mask lies along the Galactic plane."""
import json, os, pathlib, sys
import numpy as np
from common import record, run, REPO, Blocked

sys.path.insert(0, str(REPO / 'source' / 'cmb'))
from healpix_nest import pix2zphi, zphi2pix, zphi2xyf_cont, pix2xyf

DATA = REPO / 'source' / 'cmb' / 'web' / 'data'
SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', REPO.parent / 'data' / 'CMB' / 'derived'))
NS = 512


def selftests():
    z, phi = pix2zphi(1, np.arange(12))
    g1 = bool(np.allclose(z, [2 / 3] * 4 + [0] * 4 + [-2 / 3] * 4) and np.allclose(phi / np.pi, [.25, .75, 1.25, 1.75, 0, .5, 1, 1.5, .25, .75, 1.25, 1.75]))
    g2 = {}
    for ns in (1, 2, 64, 512):
        p = np.arange(12 * ns * ns); zz, pp = pix2zphi(ns, p); g2[ns] = int((zphi2pix(ns, zz, pp) != p).sum())
    rng = np.random.default_rng(20261213); N = 12_000_000
    c = np.bincount(zphi2pix(16, rng.uniform(-1, 1, N), rng.uniform(0, 2 * np.pi, N)), minlength=3072); e = N / 3072
    g3 = float(((c - e) ** 2 / e).sum() / 3071)
    T = np.load(SRC / f'smica_TMASK_nside{NS}_nest.npy'); zc, _ = pix2zphi(NS, np.arange(12 * NS * NS))
    b = np.degrees(np.arcsin(zc)); masked = T < 0.5
    g4 = {'masked_fraction': float(masked.mean()), 'median_abs_b_of_masked_deg': float(np.median(np.abs(b[masked]))),
          'masked_fraction_within_5deg_of_plane': float(masked[np.abs(b) < 5].mean()), 'masked_fraction_beyond_30deg': float(masked[np.abs(b) > 30].mean())}
    return {'G1_base_pixels_exact': g1, 'G2_round_trip_mismatches': g2, 'G3_equal_area_chi2_per_dof': round(g3, 4), 'G4_mask_along_plane': g4}


def m1():
    src = np.load(SRC / f'smica_I_nside{NS}_nest.npy').astype(np.float64) * 1e6
    T = np.load(SRC / f'smica_TMASK_nside{NS}_nest.npy')
    A = np.fromfile(DATA / f'smica_I_n{NS}.f16', dtype='<f2').reshape(3 * NS, 4 * NS).astype(np.float64)
    p = np.arange(12 * NS * NS); z, phi = pix2zphi(NS, p)
    x, y, f = zphi2xyf_cont(NS, z, phi)                       # what the shader computes for each pixel's centre
    ix = np.clip(np.floor(x).astype(int), 0, NS - 1); iy = np.clip(np.floor(y).astype(int), 0, NS - 1)
    got = A[(f // 4) * NS + iy, (f % 4) * NS + ix]
    m = T > 0.5
    d = got - src
    ratio = float(np.sqrt(np.mean(d[m] ** 2)) / np.std(src[m]))
    # the texel the shader reads must be the pixel's own texel (the packing and the lookup agree)
    ixp, iyp, fp = pix2xyf(NS, p)
    same = int(((ixp == ix) & (iyp == iy) & (fp == f)).sum())
    return {'rms_diff_uK': float(np.sqrt(np.mean(d[m] ** 2))), 'rms_source_uK': float(np.std(src[m])), 'ratio': ratio,
            'max_abs_diff_uK_all_sky': float(np.abs(d).max()), 'texel_is_the_pixels_own': f'{same} of {p.size}',
            'pass': ratio <= 0.01}


def main():
    for p in (SRC / f'smica_I_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.f16'):
        if not p.exists(): raise Blocked(f'missing {p}')
    g = selftests(); a = m1()
    meta = json.load(open(DATA / 'cmb_meta.json'))
    summary = (f"M1 {'PASS' if a['pass'] else 'FAIL'}: shipped map against the source, RMS difference {a['rms_diff_uK']:.3f} uK = "
               f"{100 * a['ratio']:.3f}% of the map's {a['rms_source_uK']:.1f} uK (limit 1%); texel lookup {a['texel_is_the_pixels_own']}; "
               f"M2 not run (the page is not built yet), M3 BLOCKED (no spherical-harmonic transform here); self-tests: round trips "
               f"{g['G2_round_trip_mismatches']}, equal-area chi2/dof {g['G3_equal_area_chi2_per_dof']}, mask median |b| "
               f"{g['G4_mask_along_plane']['median_abs_b_of_masked_deg']:.1f} deg")
    verdict = 'BLOCKED' if a['pass'] else 'FAIL'
    record('P2-CMB-MAP', ['FEAT-01'], verdict, summary, {'M1_fidelity': a, 'M2_orientation': 'not run: the layer page does not exist yet',
           'M3_spectrum': 'BLOCKED: no spherical-harmonic transform available (healpy is not installed; installs are off)', 'selftests_INFO': g},
           inputs=[SRC / f'smica_I_nside{NS}_nest.npy', SRC / f'smica_TMASK_nside{NS}_nest.npy', DATA / f'smica_I_n{NS}.f16', DATA / f'smica_tmask_n{NS}.u8'],
           tolerance={k: json.load(open(REPO / 'science' / 'prereg' / 'FEAT-01_cmb.json'))['tests'][k] for k in ('M1_fidelity', 'M2_orientation', 'M3_spectrum')},
           limitations=['the downgrade to Nside 512 (downgrade_smica.py on the Mac) is the reference for M1; the 2048 map itself is checked only through it',
                        'the HEALPix geometry is this project\'s own numpy code, tested against the scheme\'s definitions (G1-G3), not against healpy'],
           notes=[f"assets: {meta['sha256']}"])


if __name__ == '__main__':
    run('P2-CMB-MAP', ['FEAT-01'], main)
