"""Minimal FITS reader (primary HDU and image extensions): header cards and the data array, big-endian."""
import numpy as np
def _hdr(f):
    cards = []
    while True:
        blk = f.read(2880)
        if len(blk) < 2880: return None
        for i in range(36):
            c = blk[i * 80:(i + 1) * 80].decode('ascii', 'replace')
            cards.append(c)
            if c.startswith('END'): return cards
def _val(c):
    v = c[10:].split('/')[0].strip()
    if v.startswith("'"): return v.strip("'").strip()
    if v in ('T', 'F'): return v == 'T'
    try: return int(v)
    except ValueError:
        try: return float(v.replace('D', 'E'))
        except ValueError: return v
def read(path, hdu=0):
    out = []
    with open(path, 'rb') as f:
        k = 0
        while True:
            cards = _hdr(f)
            if cards is None: break
            H = {c[:8].strip(): _val(c) for c in cards if '=' in c[8:10]}
            H['_cards'] = [c.rstrip() for c in cards if c.strip() and not c.startswith('END')]
            bp = H.get('BITPIX', 8); nax = H.get('NAXIS', 0)
            shape = [H.get(f'NAXIS{i}', 0) for i in range(nax, 0, -1)]
            n = int(np.prod(shape)) if nax else 0
            nbytes = n * abs(bp) // 8
            dt = {8: '>u1', 16: '>i2', 32: '>i4', 64: '>i8', -32: '>f4', -64: '>f8'}[bp]
            raw = f.read(nbytes); f.read((2880 - nbytes % 2880) % 2880)
            data = np.frombuffer(raw, dt).reshape(shape) if n else None
            if data is not None and ('BSCALE' in H or 'BZERO' in H):
                data = data * H.get('BSCALE', 1.0) + H.get('BZERO', 0.0)
            out.append((H, data))
            k += 1
    return out
