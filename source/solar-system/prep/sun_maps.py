"""The Sun's surface maps from SDO images: today's 4096-px images for the side facing Earth, one 2048-px image a day for
the past 27 days (a solar rotation) for the rest, assembled in Carrington coordinates the way synoptic maps are made.

Every output point (Carrington longitude L, latitude B, at the reference time t0 = today's HMI image) is looked up in
each image at the place that patch of photosphere occupied when the image was taken - the Sun turns faster at the
equator than at the poles (Snodgrass & Ulrich 1990), so it is first moved back along its latitude by (w(B) - w_C)(t0 - t)
- and the image that saw it nearest the centre of the disc wins (weight mu^24, so neighbouring days blend at the seams).

Solar orientation (B0, L0) from Meeus, Astronomical Algorithms ch. 29; images are oriented solar north up (SDO level 1.5).
The disc in each image is measured from the image itself (HMI continuum, AIA 1700 A)."""
import sys, os, re, math, json, glob, numpy as np, cv2
sys.path.insert(0, '/home/claude/solar/prep')
import vt
from texlib import manifest, save_manifest
cv2.setNumThreads(2)
SUN = os.environ.get('SUNDIR', '/home/claude/solar/data/raw/sun/')
VTO = '/home/claude/solar/out/data/vt/'
def jd_of(ts):                       # 'YYYYMMDD_HHMMSS' (UTC) -> JD (UTC ~ TT within a minute; fine at 0.001 deg)
    y, mo, d, h, mi, s = int(ts[0:4]), int(ts[4:6]), int(ts[6:8]), int(ts[9:11]), int(ts[11:13]), int(ts[13:15])
    if mo <= 2: y -= 1; mo += 12
    A = y // 100; B = 2 - A + A // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (mo + 1)) + d + B - 1524.5 + (h + mi / 60 + s / 3600) / 24
def orientation(jd):
    """B0 (heliographic latitude of the disc centre) and L0 (its Carrington longitude), degrees (Meeus ch. 25, 29)"""
    T = (jd - 2451545.0) / 36525
    L0s = 280.46646 + 36000.76983 * T + 0.0003032 * T * T; M = math.radians(357.52911 + 35999.05029 * T - 0.0001537 * T * T)
    C = (1.914602 - 0.004817 * T - 0.000014 * T * T) * math.sin(M) + (0.019993 - 0.000101 * T) * math.sin(2 * M) + 0.000289 * math.sin(3 * M)
    Om = math.radians(125.04 - 1934.136 * T)
    lam = math.radians(L0s + C - 0.00569 - 0.00478 * math.sin(Om))           # apparent longitude of the Sun
    theta = (jd - 2398220.0) * 360 / 25.38; I = math.radians(7.25); K = math.radians(73.6667 + 1.3958333 * (jd - 2396758.0) / 36525)
    B0 = math.asin(math.sin(lam - K) * math.sin(I))
    eta = math.atan2(-math.sin(lam - K) * math.cos(I), -math.cos(lam - K))
    L0 = (math.degrees(eta) - theta) % 360
    return math.degrees(B0), L0
def omega(lat_rad):                  # sidereal rotation (deg/day), Snodgrass & Ulrich 1990
    s2 = np.sin(lat_rad) ** 2; return 14.713 - 2.396 * s2 - 1.787 * s2 * s2
W_C = 14.1844                        # the Carrington frame (IAU W rate)
def disc(img):
    """centre (x, y) and radius (px) of the solar disc in an HMI image: the steepest drop of brightness along 72 rays from
    the image centre (the photospheric limb is sharp), and a least-squares circle through those points"""
    a = (img if img.ndim == 2 else img.astype(np.float32).mean(-1)).astype(np.float32); H = a.shape[0]; c0 = (H - 1) / 2
    pts = []
    for ang in np.radians(np.arange(0, 360, 5)):
        rs = np.arange(int(0.3 * H), int(0.499 * H)); xs = (c0 + rs * np.cos(ang)).astype(int); ys = (c0 - rs * np.sin(ang)).astype(int)
        p = np.convolve(a[ys, xs], np.ones(3) / 3, 'same'); g = np.diff(p); i = np.argmin(g[3:-3]) + 3
        pts.append((xs[i] + 0.5 * np.cos(ang), ys[i] - 0.5 * np.sin(ang)))
    pts = np.array(pts, float)
    for it in range(3):
        A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]; b = (pts ** 2).sum(1)
        (cx, cy, k), *_ = np.linalg.lstsq(A, b, rcond=None); r = math.sqrt(k + cx * cx + cy * cy)
        d = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r); pts = pts[d < max(2.0, 3 * np.median(d))]
    return cx, cy, r
def disc_aia(ts, size):
    """AIA level-1.5 images are centred on the Sun at 0.6 arcsec per pixel (at 4096 px): the radius from the Sun's distance"""
    jd = jd_of(ts); T = (jd - 2451545.0) / 36525; M = math.radians(357.52911 + 35999.05029 * T); e = 0.016708634 - 0.000042037 * T
    C = (1.914602 - 0.004817 * T) * math.sin(M) + 0.019993 * math.sin(2 * M) + 0.000289 * math.sin(3 * M)
    R_au = 1.000001018 * (1 - e * e) / (1 + e * math.cos(M + math.radians(C)))
    r = 959.63 / R_au / (0.6 * 4096 / size); c = (size - 1) / 2
    return c, c, r
def files():
    out = {}
    for f in sorted(glob.glob(SUN + '*.jpg') + glob.glob(SUN + '*.webp')):
        m = re.match(r'(\d{8}_\d{6})_(\d+)_(\w+)\.(jpg|webp)', os.path.basename(f))
        if m: out.setdefault(m.group(3), []).append((m.group(1), int(m.group(2)), f))
    return out
LAST = {}
HS = {'a171': 22000, 'a193': 40000, 'a211': 52000, 'a304': 7000}      # emission scale heights (km), as on the page
def chapman(x, mu):
    y = np.sqrt(0.5 * x) * np.clip(mu, 0, None); return np.sqrt(2 * x) / (y + np.sqrt(y * y + 1.2732395))
def build_map(ch, imgs, geom, t0, Wt, gray, log=print):
    """the Carrington map (Wt x Wt/2) of channel ch at time t0; geom: per timestamp (cx, cy, r) scaled to the image"""
    Ht = Wt // 2
    lon = np.radians(-180 + (np.arange(Wt) + 0.5) * 360 / Wt)
    nch = 1 if gray else 3
    out = np.zeros((Ht, Wt, nch), np.float32); wsum = np.zeros((Ht, Wt), np.float32); cov = np.zeros((Ht, Wt), np.float32); covw = np.zeros((Ht, Wt), np.float32)
    meta = []
    for ts, res, f in imgs:
        im = cv2.imread(f, cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
        if im is None: continue
        if not gray: im = im[..., ::-1]
        g = geom.get(ts[:8]) if geom else None
        if g is None: continue
        s = im.shape[0] / g[3]; cx, cy, r = g[0] * s, g[1] * s, g[2] * s
        B0, L0 = orientation(jd_of(ts)); dt = jd_of(ts) - t0
        meta.append((ts, res, round(B0, 3), round(L0, 3), round(r, 1)))
        lin = (im.astype(np.float32) / 255.0) ** 2.2 if not (gray or ch in ('wl', 'mag')) else im.astype(np.float32) / 255.0
        cb, sb = math.cos(math.radians(B0)), math.sin(math.radians(B0))
        for y0 in range(0, Ht, 256):
            y1 = min(Ht, y0 + 256); lat = np.radians(90 - (np.arange(y0, y1) + 0.5) * 180 / Ht)[:, None]
            li = lon[None, :] + np.radians((omega(lat) - W_C) * dt) - math.radians(L0)    # where that patch was, relative to the centre
            cl, sl = np.cos(lat), np.sin(lat)
            mu = sl * sb + cl * cb * np.cos(li)
            px = (cx + r * cl * np.sin(li)).astype(np.float32); py = (cy - r * (sl * cb - cl * sb * np.cos(li))).astype(np.float32)
            w = np.where(mu > 0.05, np.power(np.clip(mu, 0, 1), 24.0), 0.0).astype(np.float32)
            if not w.any(): continue
            v = cv2.remap(lin, px, py, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            if v.ndim == 2: v = v[..., None]
            if ch in HS:                     # undo the limb brightening of an optically thin corona seen at a slant (the page re-applies it)
                x = 696000.0 / HS[ch]; v = v / (chapman(x, np.maximum(mu, 0.05)) / chapman(x, 1.0))[..., None].astype(np.float32)
            out[y0:y1, :, :nch] += v * w[..., None]
            wsum[y0:y1] += w
            c = np.clip((mu - 0.05) / 0.12, 0, 1).astype(np.float32); cov[y0:y1] = np.maximum(cov[y0:y1], c * c * (3 - 2 * c))
            c = np.clip((mu - 0.06) / 0.30, 0, 1).astype(np.float32); covw[y0:y1] = np.maximum(covw[y0:y1], c * c * (3 - 2 * c))
    LAST['covw'] = covw
    return out / np.maximum(wsum, 1e-30)[..., None], cov, meta

if __name__ == '__main__':
    F = files(); man = manifest(); S = man.setdefault('10', {})
    if 'HMIIF' not in F: print('no HMI images'); sys.exit()
    # the disc in each day's images: HMI from its continuum image, AIA from its 1700 A image (all AIA channels share it)
    gH, gA = {}, {}
    for ts, res, f in F.get('HMIIF', []):
        im = cv2.imread(f, cv2.IMREAD_GRAYSCALE); cx, cy, r = disc(im); gH[ts[:8]] = (cx, cy, r, im.shape[0]); print('HMI', ts, res, '%.1f %.1f r=%.1f' % (cx, cy, r))
    for code in ('0171', '0193', '0211', '0304', '1700', '0131', '0335', '0094', '1600'):
        for ts, res, f in F.get(code, []):
            im = cv2.imread(f, cv2.IMREAD_GRAYSCALE); gA[ts[:8]] = disc_aia(ts, im.shape[0]) + (im.shape[0],)
    for k, v in sorted(gA.items()): print('AIA', k, '%.1f %.1f r=%.1f (%d px)' % v)
    ref = F['HMIIF'][-1][0]; t0 = jd_of(ref)
    S['t0'] = (t0 - 2440587.5) * 86400000; S['ref'] = ref
    ndays = len({ts[:8] for ts, _, _ in F['HMIIF']})
    S['credit'] = ('NASA SDO (HMI and AIA): images of %s on the side facing Earth' % ref[:8]) + (', the past %d days for the rest (synoptic assembly with differential rotation)' % (ndays - 1) if ndays > 1 else '; the far side was not seen in them and shows quiet-Sun texture from the observed side (no active regions: those on the far side are not known here)')
    CH = [('wl', 'HMIIF', False, 'd'), ('mag', 'HMIB', False, 'd'), ('a171', '0171', False, 'c'), ('a193', '0193', False, 'c'), ('a211', '0211', False, 'c'), ('a304', '0304', False, 'c'), ('a1700', '1700', False, 'c')]
    want = set(sys.argv[1:])
    big = max(r for v in F.values() for _, r, _ in v)
    Wt = 11904 if big >= 4096 else 7936; q, top = vt.plan(Wt)
    # Active regions and plage, from the magnetogram (|B| > 40 G over ~2 deg): the far side's stand-in must not copy them
    ar = None
    if ndays == 1 and 'HMIB' in F:
        imb = [(ts, res, f) for ts, res, f in F['HMIB']]
        gB = {}
        for ts, res, f in imb:
            im = cv2.imread(f, cv2.IMREAD_GRAYSCALE); cx_, cy_, r_ = disc(im); gB[ts[:8]] = (cx_, cy_, r_, im.shape[0])
        mm, cvm, _ = build_map('mag', imb, gB, t0, 1984, False)
        vb = mm[..., 0]; z0 = np.median(vb[cvm > 0.5]); bb = np.abs(vb - z0) * 400.0
        bb = cv2.GaussianBlur(bb, (0, 0), 6.0)                       # ~2 deg
        ar = (bb > 40.0) & (cvm > 0.3)
        ar = cv2.dilate(ar.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
        print('active regions and plage: %.1f%% of the observed side' % (100 * ar[cvm > 0.5].mean()))
    # coronal holes at low latitudes (from 193 A: dark over ~3 deg) are left out too; the polar holes, which belong to
    # their latitudes all round, are kept
    if ndays == 1 and '0193' in F:
        mc, cvc, _ = build_map('a193', F['0193'], gA, t0, 1984, False)
        lc = (0.2126 * mc[..., 0] + 0.7152 * mc[..., 1] + 0.0722 * mc[..., 2]); lc = cv2.GaussianBlur(lc, (0, 0), 8.0)
        latg = 90 - (np.arange(lc.shape[0]) + 0.5) * 180 / lc.shape[0]
        ch_ = (lc < 0.45 * np.median(lc[cvc > 0.5])) & (np.abs(latg)[:, None] < 55) & (cvc > 0.3)
        ch_ = cv2.dilate(ch_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))).astype(bool)
        print('low-latitude coronal holes: %.1f%% of the observed side' % (100 * ch_[cvc > 0.5].mean()))
        ar = ch_ if ar is None else (ar | ch_)
    def stand_in(m, cov, seed=11):
        """the far side, never seen in these images: quiet-Sun texture quilted from the observed side - 12-deg patches from
        well-seen quiet places (no active regions, plage or low-latitude coronal holes) at about the same latitude,
        overlapped and blended with raised-cosine windows. Only the small-scale texture is carried (each patch relative
        to its own surroundings, ~6 deg), set on the quiet Sun's typical level at that latitude, so no patchwork shows.
        The same patches for every channel (fixed seed): one consistent quiet Sun in all of them."""
        H_, W_ = cov.shape; rng = np.random.default_rng(seed); nch = m.shape[2]
        arm = cv2.resize(ar.astype(np.uint8), (W_, H_), interpolation=cv2.INTER_NEAREST).astype(bool) if ar is not None else np.zeros((H_, W_), bool)
        good = (cov > 0.9) & ~arm
        # the large-scale level (6 deg), computed small and brought back up
        sw, sh = 720, 360; gs = cv2.resize(good.astype(np.float32), (sw, sh), interpolation=cv2.INTER_AREA)
        ms = cv2.resize(m * good[..., None], (sw, sh), interpolation=cv2.INTER_AREA).reshape(sh, sw, nch)
        bg = cv2.GaussianBlur(ms, (0, 0), 6).reshape(sh, sw, nch) / np.maximum(cv2.GaussianBlur(gs, (0, 0), 6), 1e-4)[..., None]
        # the quiet level by latitude: median over the well-seen quiet cells of each row, smoothed in latitude
        prof = np.zeros((sh, nch), np.float32); okr = np.zeros(sh, bool)
        for yy in range(sh):
            sel = gs[yy] > 0.9
            if sel.sum() > 8: prof[yy] = np.median(bg[yy][sel], axis=0); okr[yy] = True
        for c in range(nch): prof[:, c] = np.interp(np.arange(sh), np.where(okr)[0], prof[okr, c])
        prof = cv2.GaussianBlur(prof, (1, 0), sigmaX=0.1, sigmaY=4).reshape(sh, nch) if sh > 8 else prof
        bgF = cv2.resize(bg, (W_, H_), interpolation=cv2.INTER_LINEAR).reshape(H_, W_, nch)
        profF = cv2.resize(prof[:, None, :], (1, H_), interpolation=cv2.INTER_LINEAR).reshape(H_, nch)
        rel = m / np.maximum(bgF, 1e-5)
        T = int(round(12 / 360 * W_)); step = int(round(7 / 360 * W_))
        win1 = np.sin(np.linspace(0, np.pi, T)) ** 2; win = np.outer(win1, win1).astype(np.float32)
        acc = np.zeros(m.shape, np.float32); wsum = np.zeros((H_, W_), np.float32)
        gi = cv2.integral(good.astype(np.uint8))
        def frac(y, x): return (gi[y + T, x + T] - gi[y, x + T] - gi[y + T, x] + gi[y, x]) / (T * T)
        for y in range(-T // 2, H_ - T // 2, step):
            for x in range(-T // 2, W_ + T // 2, step):
                yc, xc = min(max(y, 0), H_ - T), x % W_
                x0 = max(0, min(xc, W_ - T)); need = cov[yc:yc + T, x0:x0 + T]
                if need.size and need.min() > 0.97: continue                 # wholly seen: nothing to stand in for
                best, bf = None, -1
                for _ in range(48):                                           # a well-seen quiet donor near this latitude
                    dy = int(np.clip(yc + rng.integers(-int(0.03 * H_), int(0.03 * H_) + 1), 0, H_ - T)); dx = int(rng.integers(0, W_ - T))
                    f_ = frac(dy, dx)
                    if f_ > bf: best, bf = (dy, dx), f_
                    if f_ > 0.96: break
                dy, dx = best
                patch = rel[dy:dy + T, dx:dx + T]; pg = good[dy:dy + T, dx:dx + T].astype(np.float32)
                ys, xs = slice(max(y, 0), min(y + T, H_)), (np.arange(x, x + T) % W_)
                wy0 = max(0, -y); wy1 = wy0 + (ys.stop - ys.start)
                ww = win[wy0:wy1] * pg[wy0:wy1]
                acc[ys][:, xs] += patch[wy0:wy1] * ww[..., None]; wsum[ys][:, xs] += ww
        relF = acc / np.maximum(wsum, 1e-6)[..., None]; relF[wsum < 1e-3] = 1.0
        latF = np.abs(90 - (np.arange(H_) + 0.5) * 180 / H_); k_ = np.clip((latF - 62) / 18, 0, 1)[:, None, None]
        relF = 1 + (relF - 1) * (1 - 0.6 * k_)                   # near the poles, few donors: a gentler texture
        out = relF * profF[:, None, :]
        print('  far side quilted from %d-px quiet patches (texture relative to its surroundings, on the latitude profile)' % T)
        return out.astype(np.float32)
    for key, code, gray, fmt in CH:
        if want and key not in want: continue
        imgs = F.get(code, [])
        if not imgs: continue
        geom = gH if code.startswith('HMI') else gA
        m, cov, meta = build_map(key, imgs, geom, t0, Wt, gray)
        seen = cov > 0.5; c3 = cov[..., None]
        # where no image saw the Sun (the far side, until the 27-day archive is in), quiet-Sun texture from the observed
        # side stands in (stand_in), blended softly at the edge of what was seen
        covw = LAST['covw']
        fill = stand_in(m, cov) if ndays == 1 else np.repeat(np.repeat(np.median(m[seen], axis=0)[None, None, :], m.shape[0], 0), m.shape[1], 1)
        cw = (covw if ndays == 1 else cov)[..., None]               # a wide hand-over: the limb of an image is poorly seen anyway
        if ndays == 1 and key.startswith('a'):
            # an EUV image's last few degrees before the limb are brightened by the slant (imperfectly undone): there the
            # observed values are held near the stand-in's, and handed over more steeply
            lum = lambda a: a.mean(-1, keepdims=True)
            m = m * np.minimum(1.0, lum(fill) * (1.0 + 3.0 * cw) / np.maximum(lum(m), 1e-6)); cw = cw * cw
        m = m * cw + fill * (1 - cw)
        if key == 'wl':                       # the flattened continuum as a ratio to the quiet Sun (median), x 0.8 so faculae fit
            v = m.mean(-1) if m.shape[-1] > 1 else m[..., 0]; q50 = np.median(v[seen]); r = v / q50
            m8 = np.clip(r * 0.8 * 255 + 0.5, 0, 255).astype(np.uint8); src = np.dstack([m8] * 3)
        elif key == 'mag':
            v = m.mean(-1) if m.shape[-1] > 1 else m[..., 0]; zero = np.median(v[seen])
            m8 = np.clip((v - zero + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8); src = np.dstack([m8] * 3)
        else:
            lin = np.clip(m, 0, 1)
            src = np.clip(np.power(lin, 1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8)
        S.setdefault('coverage', {})[key] = round(float(seen.mean()), 3)
        if key.startswith('a'):               # the median brightness of what was seen, for the page's exposure
            L = (0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2])[seen]; S.setdefault('lum', {})[key] = round(float(np.median(L)), 5)
        out = VTO + '10_%s/' % key
        os.makedirs(out, exist_ok=True)
        for f in os.listdir(out): os.remove(out + f)
        e = vt.build(vt.ArraySource(src), 'sun ' + key, out, q, top, nch=3, quality=86, url_prefix='data/vt/10_%s/' % key, fmt=fmt)
        e['mb'] = round(vt.size_of(e, out) / 1e6, 1)
        S[key] = dict(vt=e, lon0=-180, east=1, images=len(meta), first=meta[0][0] if meta else None, last=meta[-1][0] if meta else None)
        if key == 'mag': S[key]['gauss'] = 200       # the quick-look magnetogram's grey scale saturates at about +-200 G (plage)
        print(key, len(meta), 'images', e['mb'], 'MB'); save_manifest(man)
        cv2.imwrite('/home/claude/solar/data/sun_%s_preview.jpg' % key, cv2.resize(src, (2048, 1024))[..., ::-1])
    S['channels'] = [k for k, *_ in CH if k in S]
    save_manifest(man); print('sun maps done, t0', ref)
