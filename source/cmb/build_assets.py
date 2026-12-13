"""The CMB layer's data (FEAT-01): Planck PR3 SMICA intensity and temperature confidence mask at HEALPix Nside 512,
as 4 x 3 face atlases (healpix_nest.atlas) for WebGL:
  web/data/smica_I_n512.f16   2048 x 1536 half floats, little-endian, microkelvin (CMB, dipole removed by Planck)
  web/data/smica_tmask_n512.u8 2048 x 1536 bytes, 255 x the fraction of the pixel inside the confidence mask
Inputs: the Nside-512 averages written by downgrade_smica.py on the Mac (data/CMB/derived/, CW_CMB_DERIVED overrides).
Usage: python3 source/cmb/build_assets.py"""
import os, sys, json, hashlib, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from healpix_nest import atlas
SRC = pathlib.Path(os.environ.get('CW_CMB_DERIVED', HERE.parents[2].parent / 'data' / 'CMB' / 'derived'))
NS = 512
I = np.load(SRC / f'smica_I_nside{NS}_nest.npy').astype(np.float64) * 1e6        # K_CMB -> uK
T = np.load(SRC / f'smica_TMASK_nside{NS}_nest.npy').astype(np.float64)
A = atlas(NS, I.astype(np.float16)); M = atlas(NS, np.round(np.clip(T, 0, 1) * 255).astype(np.uint8))
out = HERE / 'web' / 'data'; out.mkdir(parents=True, exist_ok=True)
A.astype('<f2').tofile(out / f'smica_I_n{NS}.f16'); M.tofile(out / f'smica_tmask_n{NS}.u8')
meta = {'nside': NS, 'atlas': [4 * NS, 3 * NS], 'layout': 'face f at column f % 4, row f // 4; texel (ix, iy) = nested pixel',
        'units': 'uK (CMB thermodynamic), Planck PR3 SMICA intensity, dipole removed by Planck',
        'source': 'COM_CMB_IQU-smica_2048_R3.00_full.fits (Planck Legacy Archive / IRSA), averaged to Nside 512 (downgrade_smica.py)',
        'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (out / f'smica_I_n{NS}.f16', out / f'smica_tmask_n{NS}.u8')},
        'inputs_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (SRC / f'smica_I_nside{NS}_nest.npy', SRC / f'smica_TMASK_nside{NS}_nest.npy')},
        'rms_uK_in_mask': float(np.std(I[T > 0.5])), 'range_uK': [float(I.min()), float(I.max())]}
json.dump(meta, open(out / 'cmb_meta.json', 'w'), indent=1)
print(json.dumps(meta, indent=1))
