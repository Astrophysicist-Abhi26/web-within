"""The CMB redo's temperature tiles (FEAT-01 amendment 3, layer L1): Planck PR3 SMICA intensity, as measured (I_STOKES)
and inpainted (I_STOKES_INP), at Nside 512, 1024 and 2048, cut into 256 x 256 tiles of each HEALPix face with a
one-pixel border (so the page can interpolate across tile edges), as 16-bit grayscale PNGs: value = round((T_uK + 3276.8)
x 10), clipped to 0..65535. Levels below 2048 are block means of the Nside 2048 children (NESTED order).

Writes OUT/t/m/<N>/<face>_<tx>_<ty>.png for every tile of the measured map at Nside 512, 1024 and 2048, OUT/t/i/<N>/...
for every tile of the inpainted map at Nside 512 and 1024 (amendment 4: the two maps differ everywhere, not only in the
inpainting mask, so each is shipped whole and never mixed), and OUT/t/index.json. Usage:
python3 build_tiles.py OUT [DERIVED]  (DERIVED holds smica_I_nside2048_nest.npy, smica_I_STOKES_INP_nside2048_nest.npy
)"""
import hashlib, io, json, pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from healpix_nest import xyf2pix

OFF, STEP, T = 3276.8, 0.1, 256
LEVELS = (512, 1024, 2048)
VERSIONS = {'m': (512, 1024, 2048), 'i': (512, 1024)}           # amendment 4


def encode(t_uK):
    return np.clip(np.round((t_uK + OFF) / STEP), 0, 65535).astype(np.uint16)


def tile_index(N, f, tx, ty):
    """nested pixel indices of a tile's 258 x 258 grid (row = iy, column = ix), the border clamped inside the face"""
    ix = np.clip(np.arange(T * tx - 1, T * tx + T + 1), 0, N - 1)
    iy = np.clip(np.arange(T * ty - 1, T * ty + T + 1), 0, N - 1)
    IX, IY = np.meshgrid(ix, iy)
    return xyf2pix(N, IX, IY, np.full(IX.shape, f))


def png16(a):
    b = io.BytesIO(); Image.fromarray(a).save(b, format='PNG'); return b.getvalue()


def main():
    out = pathlib.Path(sys.argv[1]); src = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '../../data/CMB/derived')
    m2048 = np.load(src / 'smica_I_nside2048_nest.npy').astype(np.float64) * 1e6
    i2048 = np.load(src / 'smica_I_STOKES_INP_nside2048_nest.npy').astype(np.float64) * 1e6
    index = {'encoding': {'offset_uK': -OFF, 'step_uK': STEP, 'dtype': 'uint16 PNG grayscale, value = round((T_uK + 3276.8) / 0.1)'},
             'tile': T, 'border': 1, 'levels': list(LEVELS), 'versions': {k: list(v) for k, v in VERSIONS.items()}, 'bytes': {}, 'clipped_pixels': {}, 'sha256': {}}
    for N in LEVELS:
        k = (2048 // N) ** 2
        mN = m2048.reshape(-1, k).mean(1); iN = i2048.reshape(-1, k).mean(1)
        em, ei = encode(mN), encode(iN)
        index['clipped_pixels'][N] = {'measured': int(((em == 0) | (em == 65535)).sum()), 'inpainted': int(((ei == 0) | (ei == 65535)).sum())}
        nt = N // T; nbytes = {'m': 0, 'i': 0}
        for f in range(12):
            for ty in range(nt):
                for tx in range(nt):
                    pix = tile_index(N, f, tx, ty)
                    for v, enc in (('m', em), ('i', ei)):
                        if N not in VERSIONS[v]: continue
                        data = png16(enc[pix])
                        p = out / 't' / v / str(N) / f'{f}_{tx}_{ty}.png'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
                        nbytes[v] += len(data); index['sha256'][f'{v}/{N}/{f}_{tx}_{ty}'] = hashlib.sha256(data).hexdigest()
        index['bytes'][N] = nbytes
        print(N, 'tiles', 12 * nt * nt, 'MB', {k2: round(v2 / 1e6, 1) for k2, v2 in nbytes.items()}, 'clipped', index['clipped_pixels'][N], flush=True)
    (out / 't' / 'index.json').write_text(json.dumps(index))


if __name__ == '__main__':
    main()
