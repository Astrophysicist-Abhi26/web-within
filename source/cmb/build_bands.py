"""The CMB redo's band-pass views of the sky (FEAT-01 amendments 3 and 7, layer L4): Planck's inpainted intensity
(I_STOKES_INP, Nside 2048) through six windows in multipole l, 2-30, 30-150, 150-300, 400-650, 700-950 and 1000-2000,
each 1 inside and tapered inside its nominal edges by half cosines over D = max(2, round(0.1 (l2 - l1))) (the first
band's lower edge, l = 2, untapered; l = 0, 1 are 0 in every band). a_lm by ring quadrature to l_max 2000; each band
map synthesised at its own Nside (512 for the first four, 1024 for the last two) and cut into tiles exactly as the
temperature (build_tiles.py: 16-bit, 0.1 uK steps, 2 x 2 tiles per PNG, coarser levels as block means).

Writes TILES/t/b1 .. b6/<N>/<face>_<sx>_<sy>.png, adds the versions to TILES/t/index.json and writes TILES/bands.json
(the windows' edges and tapers, each map's rms, the colour range the page uses). Usage:
python3 build_bands.py TILES [DERIVED]"""
import hashlib, json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sht
from build_tiles import encode, tile_index, png16, T, SHEET

BANDS = [(2, 30), (30, 150), (150, 300), (400, 650), (700, 950), (1000, 2000)]
NSIDES = [512, 512, 512, 512, 1024, 1024]
LMAX = 2000


def window(l1, l2, lmax=LMAX):
    D = max(2, round(0.1 * (l2 - l1))); w = np.zeros(lmax + 1)
    for l in range(l1, l2 + 1):
        if l1 > 2 and l < l1 + D: w[l] = 0.5 * (1 - np.cos(np.pi * (l - l1) / D))
        elif l > l2 - D: w[l] = 0.5 * (1 - np.cos(np.pi * (l2 - l) / D))
        else: w[l] = 1.0
    return w, D


def tiles_of(map_N, N, v, out, index):
    """write the sheets of every level from 512 up to N (coarser levels as block means), as build_tiles.py does"""
    W = T + 2; levels = [L for L in (512, 1024, 2048) if L <= N]; nbytes = 0
    for L in levels:
        e = encode(map_N.reshape(-1, (N // L) ** 2).mean(1)); nt = L // T; ns = nt // SHEET
        for f in range(12):
            for sy in range(ns):
                for sx in range(ns):
                    a = np.zeros((SHEET * W, SHEET * W), np.uint16)
                    for ay in range(SHEET):
                        for ax in range(SHEET):
                            a[ay * W:(ay + 1) * W, ax * W:(ax + 1) * W] = e[tile_index(L, f, SHEET * sx + ax, SHEET * sy + ay)]
                    data = png16(a); p = out / 't' / v / str(L) / f'{f}_{sx}_{sy}.png'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
                    index['sha256'][f'{v}/{L}/{f}_{sx}_{sy}'] = hashlib.sha256(data).hexdigest(); nbytes += len(data)
    index['versions'][v] = levels
    return nbytes


def main():
    out = pathlib.Path(sys.argv[1]); src = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '../../data/CMB/derived')
    idx_p = out / 't' / 'index.json'; index = json.loads(idx_p.read_text())
    i2048 = np.load(src / 'smica_I_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6
    alm = sht.map2alm(sht.Rings(2048), i2048, LMAX); del i2048
    meta = {'source': 'I_STOKES_INP, Nside 2048', 'lmax': LMAX, 'bands': []}
    for k, ((l1, l2), N) in enumerate(zip(BANDS, NSIDES), 1):
        w, D = window(l1, l2); a = alm[:l2 + 1, :l2 + 1] * w[:l2 + 1, None]
        m = sht.alm2map(sht.Rings(N), a, l2); rms = float(m.std())
        scale = float(np.ceil(3 * rms / 5) * 5)
        nb = tiles_of(m, N, f'b{k}', out, index)
        meta['bands'].append({'key': f'b{k}', 'l1': l1, 'l2': l2, 'taper': D, 'taper_lower': l1 > 2, 'nside': N, 'rms_uK': rms, 'scale_uK': scale,
                              'max_abs_uK': float(np.abs(m).max()), 'bytes': nb})
        print(meta['bands'][-1], flush=True)
    idx_p.write_text(json.dumps(index)); (out / 'bands.json').write_text(json.dumps(meta, indent=1))


if __name__ == '__main__':
    main()
