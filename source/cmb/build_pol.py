"""The CMB redo's polarization layer (FEAT-01 amendments 3 and 6, layer L3): Planck PR3 SMICA's inpainted Stokes Q and U
(COSMO convention, as the FITS header says) and its inpainted intensity, averaged to Nside 512 (the mean of the 16
children, as healpy's ud_grade does), smoothed to 5 degrees FWHM in harmonic space (E and B with the spin-2 Gaussian
beam, T with the scalar one; sht.gauss_beam), and synthesised at the centres of a 0.5-degree grid in Galactic
longitude and latitude: 720 x 360, column k at l = (k + 0.5) x 0.5 deg, row j at b = 90 - (j + 0.5) x 0.5 deg.

Writes OUT/pol5.png (16-bit RGB: T, Q, U; value = round((x - offset) / step)), OUT/pol5.json (offsets, steps, ranges,
the inputs' sha256) and OUT/smica_pmaskinp_n512.png (Planck's polarization inpainting mask at Nside 512 as a 4 x 3 face
atlas, 255 where all 16 children were measured, 0 where any was filled) and OUT/smica_pmask_n512.png (its confidence
mask for polarization, PMASK, the same way). The smoothing functions here are the ones R6
tests (science/checks/cmb_redo.py, PART=3).
Usage: python3 build_pol.py OUT [DERIVED]"""
import hashlib, io, json, pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sht

FWHM = np.radians(5.0)
LMAX = 383                    # analysis (amendment 6); 3 x 128 - 1
LGRID = 359                   # synthesis on the 720-column grid (b_l at l = 360 is below 1e-38, so nothing is lost)
NSIDE = 512
NLON, NLAT = 720, 360


def downgrade(x, nside=NSIDE):
    """NESTED Nside 2048 -> nside: the mean of the children"""
    return np.asarray(x, float).reshape(-1, (2048 // nside) ** 2).mean(1)


def smoothed_alm(R, T=None, Q=None, U=None, lmax=LMAX, fwhm=FWHM):
    """the 5-degree smoothed a_lm: (a_T) or (a_E, a_B) or all three"""
    out = {}
    if T is not None:
        out['T'] = sht.map2alm(R, T, lmax) * sht.gauss_beam(fwhm, lmax, 0)[:, None]
    if Q is not None:
        aE, aB = sht.map2alm_spin(R, Q, U, lmax); b2 = sht.gauss_beam(fwhm, lmax, 2)[:, None]
        out['E'], out['B'] = aE * b2, aB * b2
    return out


def grid_centres():
    lon = (np.arange(NLON) + 0.5) * (360.0 / NLON); lat = 90.0 - (np.arange(NLAT) + 0.5) * (180.0 / NLAT)
    return lon, lat


def grids(a):
    """T, Q, U on the 720 x 360 grid from smoothed_alm's output"""
    lon, lat = grid_centres(); z = np.sin(np.radians(lat)); phi0 = np.radians(lon[0]); L = LGRID
    cut = lambda x: x[:L + 1, :L + 1]
    T = sht.alm2rows(L, z, NLON, phi0, alm=cut(a['T'])) if 'T' in a else None
    Q, U = sht.alm2rows(L, z, NLON, phi0, aE=cut(a['E']), aB=cut(a['B'])) if 'E' in a else (None, None)
    return T, Q, U


def encode(x):
    """16-bit: step = 2 max|x| / 65000, offset = -32767.5 step"""
    step = float(2 * np.abs(x).max() / 65000); off = -32767.5 * step
    return np.clip(np.round((x - off) / step), 0, 65535).astype(np.uint16), off, step


def main():
    out = pathlib.Path(sys.argv[1]); src = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '../../data/CMB/derived')
    out.mkdir(parents=True, exist_ok=True)
    names = {'T': 'smica_I_STOKES_INP_nside2048_nest.npy', 'Q': 'smica_Q_STOKES_INP_nside2048_nest.npy', 'U': 'smica_U_STOKES_INP_nside2048_nest.npy'}
    maps = {k: downgrade(np.load(src / v).astype(np.float64) * 1e6) for k, v in names.items()}
    R = sht.Rings(NSIDE)
    a = smoothed_alm(R, maps['T'], maps['Q'], maps['U'])
    T, Q, U = grids(a)
    meta = {'grid': {'nlon': NLON, 'nlat': NLAT, 'lon_deg': 'column k at (k + 0.5) x 0.5', 'lat_deg': 'row j at 90 - (j + 0.5) x 0.5'},
            'fwhm_deg': 5.0, 'lmax_analysis': LMAX, 'lmax_grid': LGRID, 'nside_input': NSIDE, 'units': 'uK_CMB', 'polconv': 'COSMO',
            'channels': {}, 'inputs_sha256': {}}
    chans = []
    for k, x in (('T', T), ('Q', Q), ('U', U)):
        v, off, step = encode(x); chans.append(v)
        meta['channels'][k] = {'offset': off, 'step': step, 'min': float(x.min()), 'max': float(x.max()), 'rms': float(np.sqrt((x ** 2).mean()))}
    P = np.hypot(Q, U); meta['P_percentiles_uK'] = {str(q): float(np.percentile(P, q)) for q in (5, 50, 95, 99)}
    png = png16rgb(np.stack(chans, -1)); (out / 'pol5.png').write_bytes(png)
    for k, v in names.items():
        meta['inputs_sha256'][v] = hashlib.sha256((src / v).read_bytes()).hexdigest()
    meta['png_sha256'] = hashlib.sha256(png).hexdigest()
    (out / 'pol5.json').write_text(json.dumps(meta, indent=1))
    from healpix_nest import atlas
    keep = np.load(src / 'smica_PMASKINP_nside2048_nest.npy').reshape(-1, 16).min(1) == 1
    Image.fromarray(atlas(NSIDE, np.where(keep, 255, 0).astype(np.uint8))).save(out / 'smica_pmaskinp_n512.png', optimize=True)
    conf = np.load(src / 'smica_PMASK_nside2048_nest.npy').reshape(-1, 16).min(1) == 1
    Image.fromarray(atlas(NSIDE, np.where(conf, 255, 0).astype(np.uint8))).save(out / 'smica_pmask_n512.png', optimize=True)
    print(json.dumps({k: meta[k] for k in ('channels', 'P_percentiles_uK')}, indent=1))


def png16rgb(a):
    """a (h, w, 3) uint16 array as a 16-bit RGB PNG (PIL cannot write 16-bit RGB): filter 0 rows, zlib"""
    import struct, zlib
    h, w, _ = a.shape
    raw = b''.join(b'\x00' + a[y].astype('>u2').tobytes() for y in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')


if __name__ == '__main__':
    main()
