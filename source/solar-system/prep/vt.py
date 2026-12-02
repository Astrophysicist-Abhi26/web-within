"""Equirectangular maps -> virtual-texture pyramids for the page.

A map becomes a pyramid of 256-px tiles: 248 px of content plus a 4-px border copied from the neighbouring tiles (so the
GPU's filtering never shows a seam). Level k is q * 2^k tiles across and half as many down (q = 2 or 3), level `top`
is the map at (about) its native resolution. Tiles travel in blocks of 8 x 8 (one 2048-px WebP per block); the page loads
a block when the view needs one of its tiles at that level.

Row providers let maps far larger than memory (Blue Marble at 500 m, 86400 x 43200) stream through in bands."""
import os, math, json, numpy as np, cv2
cv2.setNumThreads(2)
C, B, S, BL = 248, 4, 256, 8                 # content, border, stored tile size, tiles per block side

def plan(native_w, cap_w=None, lo=0.9):
    """(q, top) whose top-level width C*q*2^top best matches the native width (capped), not below lo x target"""
    target = min(native_w, cap_w or native_w)
    best = None
    for q in (2, 3):
        for top in range(0, 10):
            Wt = C * q * (1 << top)
            if Wt < target * lo: continue
            score = Wt / target
            if best is None or score < best[0]: best = (score, q, top)
            break
    return best[1], best[2]

class ArraySource:
    """rows of an in-memory equirectangular image (H, W[, ch]), resampled to width Wt on demand"""
    def __init__(self, a): self.a = a; self.H, self.W = a.shape[:2]
    def rows(self, y0, y1, Wt):
        """output rows y0..y1 of the map resampled to Wt x Wt/2 (pixel centres aligned exactly)"""
        Ht = Wt // 2; sy = self.H / Ht; sx = self.W / Wt; out_h = y1 - y0
        if self.W == Wt and self.H == Ht: return self.a[y0:y1].copy()
        a0 = max(0, int(math.floor(y0 * sy)) - 3); a1 = min(self.H, int(math.ceil(y1 * sy)) + 3)
        band = self.a[a0:a1]; f = 1
        if sx >= 2:                            # minifying by >= 2: an exact area average by an integer factor first
            f = int(sx); hb = (band.shape[0] // f) * f; wb = (self.W // f) * f
            band = cv2.resize(band[:hb, :wb], (wb // f, hb // f), interpolation=cv2.INTER_AREA)
        elif sx > 1.15:                        # mild minification: a little pre-blur against aliasing
            band = cv2.GaussianBlur(band, (0, 0), 0.42 * sx, 0.42 * sy)
        interp = cv2.INTER_CUBIC if sx / f < 0.8 else cv2.INTER_LINEAR
        my_col = (((np.arange(y0, y1) + 0.5) * sy - a0) / f - 0.5).astype(np.float32)[:, None]
        out = np.empty((out_h, Wt) + band.shape[2:], band.dtype)
        CH = 8192                              # OpenCV's remap takes images below 32767 px a side: work in column chunks
        for c0 in range(0, Wt, CH):
            c1 = min(Wt, c0 + CH)
            sxs = (np.arange(c0, c1) + 0.5) * sx / f - 0.5
            s0 = max(0, int(math.floor(sxs[0])) - 4); s1 = min(band.shape[1], int(math.ceil(sxs[-1])) + 5)
            mx = (sxs - s0).astype(np.float32)[None, :].repeat(out_h, 0)
            out[:, c0:c1] = cv2.remap(np.ascontiguousarray(band[:, s0:s1]), mx, my_col.repeat(c1 - c0, 1), interpolation=interp, borderMode=cv2.BORDER_REPLICATE)
        return out

def _tile_rows(src, Wt, ty0, nrows, nch):
    """the band of rows covering tile rows ty0..ty0+nrows-1 plus B above and below (clamped at the poles)"""
    Ht = Wt // 2; y0 = ty0 * C - B; y1 = (ty0 + nrows) * C + B
    a0, a1 = max(0, y0), min(Ht, y1)
    band = src.rows(a0, a1, Wt) if a1 > a0 else None
    if band is None: band = np.zeros((0, Wt) + ((nch,) if nch > 1 else ()), np.uint8)
    if band.ndim == 2 and nch > 1: band = band[..., None].repeat(nch, 2)
    top = np.repeat(band[:1], a0 - y0, 0) if a0 > y0 else band[:0]
    bot_n = y1 - a1
    bot = np.repeat(band[-1:], bot_n, 0) if bot_n > 0 and len(band) else np.zeros((max(bot_n, 0),) + band.shape[1:], band.dtype)
    full = np.concatenate([top, band, bot], 0)
    # rows beyond the south pole (the last, partly filled tile row of a level) stay black
    if y1 > Ht and a1 == Ht and bot_n > 0:
        full[len(top) + len(band) + B:] = 0
    return full

def build(src, name, out_dir, q, top, nch=3, quality=85, levels=None, url_prefix='', fmt='c', min_level=0, log=print, bl=None):
    """write the pyramid's blocks; return the manifest entry {q, top, fmt, [bl,] blocks{'k_bx_by': url}}. bl: tiles per block
    side (8, or 16 for big maps: a quarter as many files)"""
    BL = bl or globals()['BL']
    os.makedirs(out_dir, exist_ok=True)
    blocks = {}; Wtop = C * q * (1 << top)
    cur = src
    for k in range(top, min_level - 1, -1):
        nk = q << k; rows = (nk + 1) // 2; Wk = C * nk
        nxt = np.zeros((Wk // 4, Wk // 2) + ((nch,) if nch > 1 else ()), np.uint8) if k > min_level else None   # level k-1, assembled as we go
        for by in range((rows + BL - 1) // BL):
            ty0 = by * BL; n = min(BL, rows - ty0)
            band = _tile_rows(cur, Wk, ty0, n, nch)                # (n*C + 2B, Wk[, ch])
            if band.ndim == 2: band = band[..., None]
            # horizontal wrap for the side borders
            wrapped = np.concatenate([band[:, -B:], band, band[:, :B]], 1)
            for bx in range((nk + BL - 1) // BL):
                canvas = np.zeros((BL * S, BL * S, band.shape[2]), np.uint8)
                for j in range(n):
                    for i in range(min(BL, nk - bx * BL)):
                        tx = bx * BL + i
                        canvas[j * S:(j + 1) * S, i * S:(i + 1) * S] = wrapped[j * C:j * C + S, tx * C:tx * C + S]
                used_w = min(BL, nk - bx * BL) * S; used_h = n * S
                img = canvas[:used_h, :used_w]
                fn = '%d_%d_%d.webp' % (k, bx, by)
                if img.shape[2] == 1: img = img[..., 0]
                enc = img[..., ::-1] if img.ndim == 3 and img.shape[2] in (3,) else (img[..., [2, 1, 0, 3]] if img.ndim == 3 and img.shape[2] == 4 else img)
                ok = cv2.imwrite(os.path.join(out_dir, fn), enc, [cv2.IMWRITE_WEBP_QUALITY, quality])
                assert ok, fn
                blocks['%d_%d_%d' % (k, bx, by)] = url_prefix + fn
            if nxt is not None:                                     # the content rows of this band, halved, into level k-1
                content = band[B:B + n * C]
                Hk = Wk // 2; y_end = min(Hk, (ty0 + n) * C); content = content[:max(0, y_end - ty0 * C)]
                if len(content):
                    h2 = cv2.resize(content, (Wk // 2, max(1, len(content) // 2)), interpolation=cv2.INTER_AREA)
                    if h2.ndim == 2 and nch > 1: h2 = h2[..., None]
                    if nch == 1 and h2.ndim == 3: h2 = h2[..., 0]
                    r0 = ty0 * C // 2
                    nxt[r0:r0 + len(h2)] = h2.reshape(nxt[r0:r0 + len(h2)].shape)
        log('  %s level %d: %d x %d tiles' % (name, k, nk, rows))
        if nxt is not None: cur = ArraySource(nxt)
    e = dict(q=q, top=top, fmt=fmt, blocks=blocks)
    if BL != 8: e['bl'] = BL
    return e

def size_of(entry, out_dir):
    return sum(os.path.getsize(os.path.join(out_dir, os.path.basename(u))) for u in entry['blocks'].values())
