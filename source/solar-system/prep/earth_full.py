"""Earth at full resolution (NASA Earth Observatory files fetched through the browser, staged here):
  earth_bmng_200411_21600.jpg      Blue Marble: Next Generation, November 2004, topography + bathymetry shading, 21600 x 10800
  earth_gebco_elev_21600.jpg       GEBCO 08 land elevation, 8-bit (about 24.5 m per level: Denver 67, Tibet 202), 21600 x 10800
  earth_blackmarble_2016_3km.jpg   VIIRS Black Marble 2016, 13500 x 6750
with the snow seen by VIIRS on 26 Nov 2026 (g8/snow8.webp) and the OpenStreetMap water mask (water.webp, 8192) from
prep/earth_live.py's fetch. The clouds stay as earth_live.py made them (VIIRS, 26 Nov 2026, 8192).
  albedo  23808 px, water in alpha (land 255, water 128; the shader reads water = 2 - 2a)
  normal  15872 px, relief from GEBCO (true slopes)
  night   15872 px, city lights only (the Black Marble's blue base removed, as in earth_live.py)"""
import sys
sys.path.insert(0, '/home/claude/solar/prep')
from vtlib import *
LIVE = RAW + 'earth_live/'
def lin(a8): x = a8.astype(np.float32) / 255; return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
todo = set(sys.argv[1:]) or {'albedo', 'normal', 'night'}

if 'albedo' in todo:
    bm = cv2.imread(RAW + 'earth_bmng_200411_21600.jpg')            # BGR
    H, W = bm.shape[:2]; log('bmng', bm.shape)
    # water: the 8192 OSM mask, upsampled smoothly (coastlines good to a few km)
    wa = cv2.imread(LIVE + 'water.webp', cv2.IMREAD_GRAYSCALE)
    w8 = (wa >= 128).astype(np.float32)
    # snow of 26 Nov 2026 at 8192, with land north of VIIRS's daylight edge taken as 85% covered (as in earth_live.py)
    fsc = cv2.imread(LIVE + 'g8/snow8.webp', cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    v8 = cv2.resize(cv2.imread(LIVE + 'g8/valid8.webp', cv2.IMREAD_GRAYSCALE), (8192, 4096), interpolation=cv2.INTER_NEAREST) >= 128
    v8 = cv2.erode(v8.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
    first8 = np.where(v8.any(0), v8.argmax(0), 2048).astype(np.float32)
    kk = 121; pad8 = np.concatenate([first8[-kk:], first8, first8[:kk]]); yb8 = np.convolve(pad8, np.ones(kk) / kk, 'same')[kk:-kk] + 8
    wo8 = (smoothstep(0, 72, np.arange(4096, dtype=np.float32)[:, None] - yb8[None, :]) * v8).astype(np.float32)
    fsc = (wo8 * fsc + (1 - wo8) * 0.85) * (1 - w8); del v8, wo8
    # Blue Marble November already carries a November's snow: the day's snow is laid over it, toward the ice sheet's colour
    gy0, gy1, gx0, gx1 = int((90 - 76) / 180 * H), int((90 - 70) / 180 * H), int((180 - 45) / 360 * W), int((180 - 35) / 360 * W)
    snowc = lin(bm[gy0:gy1, gx0:gx1, ::-1]).reshape(-1, 3).mean(0); log('snow colour', snowc.round(3))
    out = np.empty((H, W, 4), np.uint8)
    for y0 in range(0, H, 720):
        y1 = min(H, y0 + 720)
        sy0, sy1 = y0 * 4096 // H, min(4096, (y1 * 4096 + H - 1) // H + 1)
        # rows of the 8192 grids for this band, resized to the band
        def band(a):
            pad0 = max(0, sy0 - 2); pad1 = min(4096, sy1 + 2)
            r = cv2.resize(a[pad0:pad1], (W, (pad1 - pad0) * H // 4096), interpolation=cv2.INTER_CUBIC)
            off = y0 - pad0 * H // 4096
            r = r[off:off + (y1 - y0)]
            if len(r) < y1 - y0: r = np.vstack([r, np.repeat(r[-1:], y1 - y0 - len(r), 0)])
            return r
        wb = smoothstep(0.35, 0.65, band(w8)); fb = np.clip(band(fsc), 0, 1)
        l = lin(bm[y0:y1, :, ::-1]); l += (snowc[None, None, :] - l) * fb[..., None]
        out[y0:y1, :, :3] = lin2srgb8(l); out[y0:y1, :, 3] = np.round(255 - 127 * wb).astype(np.uint8)
    del bm, fsc, w8
    preview('earth', out[..., :3])
    e = pyramid('earth', vt.ArraySource(out), W, 23808, 399, 'albedo', nch=4, quality=84, gray=False, mean=mean_lin(out[..., :3]))
    man['399']['albedo']['vt']['waterA'] = 2; save_manifest(man)
    del out

if 'normal' in todo:
    g = cv2.imread(RAW + 'earth_gebco_elev_21600.jpg', cv2.IMREAD_GRAYSCALE).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.8) * 24.5                    # JPEG and 8-bit steps smoothed a little; metres
    pyramid('earth', Normals(g, 6371.0), g.shape[1], 15872, 399, 'normal', fmt='d', quality=88,
            credit='GEBCO 08 elevation (NASA Earth Observatory)'); del g

if 'night' in todo:
    n8 = cv2.imread(RAW + 'earth_blackmarble_2016_3km.jpg')[..., ::-1]
    H, W = n8.shape[:2]; light = np.empty((H, W, 3), np.uint8)
    n = lin(n8); del n8
    d = n[..., 0] - 0.55 * n[..., 2]
    m = smoothstep(0.003, 0.03, d).astype(np.float32); del d
    bw = (m < 0.01).astype(np.float32); den = cv2.GaussianBlur(bw, (0, 0), 6 * W / 8192)
    for c in range(3):
        base = cv2.GaussianBlur(n[..., c] * bw, (0, 0), 6 * W / 8192) / np.maximum(den, 1e-3)
        lc = np.maximum(m * np.maximum(n[..., c] - base, 0) - 0.0015, 0)
        light[..., c] = lin2srgb8(lc); del base, lc
    del n, m, bw, den
    preview('earth_night', light)
    pyramid('earth', vt.ArraySource(light), W, 15872, 399, 'night', quality=84, gray=False)
    del light

E = man['399']
E['credit'] = ('NASA Blue Marble: Next Generation, November (surface, 2 km), GEBCO (relief), VIIRS Black Marble 2016 (city lights); '
               'clouds and snow seen by VIIRS on NOAA-20 and NOAA-21 on 26 Nov 2026 (NASA GIBS); coastlines from OpenStreetMap')
save_manifest(man); log('done')
