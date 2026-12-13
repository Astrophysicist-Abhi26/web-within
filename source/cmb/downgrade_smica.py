"""Planck PR3 SMICA (COM_CMB_IQU-smica_2048_R3.00_full.fits, NESTED, Galactic, K_CMB) -> intensity and temperature
confidence mask averaged to lower HEALPix resolutions (NESTED: the 4^k children of a pixel are consecutive, so a
downgrade is a mean over blocks). Bad pixels (BAD_DATA) are left out of each mean. FEAT-01 (D9, 13 Dec 2026)."""
import numpy as np, sys, hashlib, json, time
F = 'PLANCK_PR3/CMB_maps/COM_CMB_IQU-smica_2048_R3.00_full.fits'
f = open(F, 'rb'); off = 0; hdus = []
while True:                                     # walk the headers to the first BINTABLE's data
    cards = []
    while True:
        blk = f.read(2880); off += 2880
        cs = [blk[i:i + 80].decode('ascii') for i in range(0, 2880, 80)]; cards += cs
        if any(c[:8] == 'END     ' for c in cs): break
    kv = {c[:8].strip(): c[10:].split('/')[0].strip().strip("'").strip() for c in cards if c[8:10] == '= '}
    if kv.get('XTENSION') == 'BINTABLE': break
    f.seek(off)
n1, n2, nf = int(kv['NAXIS1']), int(kv['NAXIS2']), int(kv['TFIELDS'])
names = [kv[f'TTYPE{i + 1}'] for i in range(nf)]; bad = float(kv['BAD_DATA'])
assert n1 == 4 * nf and kv['ORDERING'] == 'NESTED' and kv['COORDSYS'] == 'GALACTIC' and int(kv['NSIDE']) == 2048
dt = np.dtype([(n, '>f4') for n in names])
m = np.memmap(F, dtype=dt, mode='r', offset=off, shape=(n2,))
t0 = time.time(); out = {}
I = np.array(m['I_STOKES'], dtype=np.float64); T = np.array(m['TMASK'], dtype=np.float64)
good = I > bad / 10
print('read', n2, 'pixels in', round(time.time() - t0, 1), 's; bad pixels', int((~good).sum()), '; columns', names)
for nside in (1024, 512, 256, 128):
    k = (2048 // nside) ** 2
    w = good.reshape(-1, k).sum(1); s = np.where(good, I, 0).reshape(-1, k).sum(1)
    Id = np.where(w > 0, s / np.maximum(w, 1), np.nan).astype(np.float32)
    Td = T.reshape(-1, k).mean(1).astype(np.float32)
    np.save(f'derived/smica_I_nside{nside}_nest.npy', Id); np.save(f'derived/smica_TMASK_nside{nside}_nest.npy', Td)
    out[nside] = {'I_uK_mean': float(np.nanmean(Id) * 1e6), 'I_uK_rms': float(np.nanstd(Id) * 1e6), 'I_uK_rms_in_mask': float(np.nanstd(Id[Td > 0.5]) * 1e6), 'mask_frac': float((Td > 0.5).mean()), 'nan': int(np.isnan(Id).sum())}
print(json.dumps(out, indent=1))
