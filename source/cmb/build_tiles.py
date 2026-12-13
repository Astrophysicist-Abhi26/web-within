"""The CMB redo's temperature tiles (FEAT-01 amendment 3, layer L1): Planck PR3 SMICA intensity, as measured (I_STOKES)
and inpainted (I_STOKES_INP), at Nside 512, 1024 and 2048, cut into 256 x 256 tiles of each HEALPix face with a
one-pixel border (so the page can interpolate across tile edges), as 16-bit grayscale PNGs: value = round((T_uK + 3276.8)
x 10), clipped to 0..65535. Levels below 2048 are block means of the Nside 2048 children (NESTED order).

Each PNG holds 2 x 2 tiles (516 x 516: tile (tx, ty) at rows (ty % 2) * 258 and columns (tx % 2) * 258), because an
artifact version holds at most 512 files and the single tiles were 1,248 (found when publishing, 13 Dec 2026).
Writes OUT/t/m/<N>/<face>_<sx>_<sy>.png (sx = tx // 2, sy = ty // 2) for the measured map at Nside 512, 1024 and 2048,
OUT/t/i/<N>/... for the inpainted map at Nside 512 and 1024 (amendment 4: the two maps differ everywhere, not only in the
inpainting mask, so each is shipped whole and never mixed), and OUT/t/index.json. Usage:
python3 build_tiles.py OUT [DERIVED]  (DERIVED holds smica_I_nside2048_nest.npy, smica_I_STOKES_INP_nside2048_nest.npy)"""
import hashlib, io, json, pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from healpix_nest import xyf2pix

OFF, STEP, T = 3276.8, 0.1, 256
SHEET = 2                                                       # tiles per side of one PNG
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
             'tile': T, 'border': 1, 'sheet': SHEET, 'levels': list(LEVELS), 'versions': {k: list(v) for k, v in VERSIONS.items()},
             'bytes': {}, 'clipped_pixels': {}, 'sha256': {}}
    W = T + 2
    for N in LEVELS:
        k = (2048 // N) ** 2
        mN = m2048.reshape(-1, k).mean(1); iN = i2048.reshape(-1, k).mean(1)
        em, ei = encode(mN), encode(iN)
        index['clipped_pixels'][N] = {'measured': int(((em == 0) | (em == 65535)).sum()), 'inpainted': int(((ei == 0) | (ei == 65535)).sum())}
        nt = N // T; ns = nt // SHEET; nbytes = {'m': 0, 'i': 0}
        for f in range(12):
            for sy in range(ns):
                for sx in range(ns):
                    sheets = {v: np.zeros((SHEET * W, SHEET * W), np.uint16) for v in VERSIONS if N in VERSIONS[v]}
                    for ay in range(SHEET):
                        for ax in range(SHEET):
                            pix = tile_index(N, f, SHEET * sx + ax, SHEET * sy + ay)
                            for v, enc in (('m', em), ('i', ei)):
                                if v in sheets: sheets[v][ay * W:(ay + 1) * W, ax * W:(ax + 1) * W] = enc[pix]
                    for v, a in sheets.items():
                        data = png16(a)
                        p = out / 't' / v / str(N) / f'{f}_{sx}_{sy}.png'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
                        nbytes[v] += len(data); index['sha256'][f'{v}/{N}/{f}_{sx}_{sy}'] = hashlib.sha256(data).hexdigest()
        index['bytes'][N] = nbytes
        print(N, 'files', 12 * ns * ns, 'per version, MB', {k2: round(v2 / 1e6, 1) for k2, v2 in nbytes.items()}, 'clipped', index['clipped_pixels'][N], flush=True)
    (out / 't' / 'index.json').write_text(json.dumps(index))


def read_map(tiles, v, N):
    """a whole NESTED map back from the shipped PNGs (PIL), each tile's 256 x 256 interior: for the checks (R8) and the
    page's own spectrum"""
    idx = json.loads((pathlib.Path(tiles) / 't' / 'index.json').read_text()); sh = idx.get('sheet', 1); W = T + 2
    out = np.full(12 * N * N, np.nan); nt = N // T
    ii = np.arange(T); IXl, IYl = np.meshgrid(ii, ii)
    for f in range(12):
        for sy in range(nt // sh):
            for sx in range(nt // sh):
                a = np.array(Image.open(pathlib.Path(tiles) / 't' / v / str(N) / f'{f}_{sx}_{sy}.png')).astype(np.float64) * STEP - OFF
                for ay in range(sh):
                    for ax in range(sh):
                        tx, ty = sh * sx + ax, sh * sy + ay
                        blk = a[ay * W + 1:ay * W + 1 + T, ax * W + 1:ax * W + 1 + T]
                        out[xyf2pix(N, IXl + T * tx, IYl + T * ty, np.full(IXl.shape, f))] = blk
    assert not np.isnan(out).any()
    return out


if __name__ == '__main__':
    main()
