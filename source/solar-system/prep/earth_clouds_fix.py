"""Earth's cloud layer, cleaned of terrain.

The cloud opacity of 26 Nov 2026 was estimated from VIIRS true colour against the Blue Marble (prep/earth_live.py:
c = clip((brightness - 1.1 x Blue Marble brightness - 0.04) / 0.45) x clip(1 - 2.2 x saturation)). In rugged country the
two images are lit differently (VIIRS at 13:30 local time, the Blue Marble a composite of other mornings), so sunlit
ridges come out brighter than the reference and read as thin cloud: streaks that follow the mountains of Myanmar,
Yunnan, Laos, the Andes. Those streaks are thin and sparse, so in rugged land (local relief from GEBCO) a pixel's cloud
is kept in proportion to how cloudy its surroundings are (the local mean over ~15 km: a cloud deck keeps all of its
texture, scattered ridge streaks fade out). Flat land and the ocean are left as observed.
usage: earth_clouds_fix.py [preview]"""
import sys
sys.path.insert(0, '/home/claude/solar/prep')
from vtlib import *
LIVE = RAW + 'earth_live/'
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/'
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

c8 = cv2.imread(LIVE + 'clouds_filled.png', cv2.IMREAD_GRAYSCALE)
H, W = c8.shape; c = c8.astype(np.float32) / 255
land = cv2.resize(cv2.imread(LIVE + 'water.webp', cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_AREA) < 128
g = cv2.resize(cv2.imread(RAW + 'earth_gebco_elev_21600.jpg', cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) * 24.5
m1 = cv2.blur(g, (7, 7)); m2 = cv2.blur(g * g, (7, 7)); rel = np.sqrt(np.maximum(m2 - m1 * m1, 0)); del m1, m2, g
rel = cv2.GaussianBlur(rel, (0, 0), 4)
w = smoothstep(40.0, 180.0, rel) * cv2.GaussianBlur(land.astype(np.float32), (0, 0), 2)    # how rugged (0 flat or sea, 1 mountains)
lm = cv2.GaussianBlur(c, (0, 0), 2.5)                       # the local mean: high in a cloud deck, low among thin streaks
keep = smoothstep(0.30, 0.62, lm)
cn = c * (1 - w + w * keep)
log('rugged land %.1f%% of the map; mean opacity there %.3f -> %.3f; whole map %.3f -> %.3f' % (
    100 * (w > 0.5).mean(), c[w > 0.5].mean(), cn[w > 0.5].mean(), c.mean(), cn.mean()))
out = np.round(np.clip(cn, 0, 1) * 255).astype(np.uint8)

def crop(a, lon0, lon1, lat0, lat1):
    return a[int((90 - lat1) / 180 * H):int((90 - lat0) / 180 * H), int((180 + lon0) / 360 * W):int((180 + lon1) / 360 * W)]
if 'preview' in sys.argv[1:]:
    rows = []
    for box in [(85, 115, 12, 32), (-80, -60, -30, -5), (-70, -45, -15, 5)]:
        a, b = crop(c8, *box), crop(out, *box)
        rows.append(cv2.resize(np.hstack([a, b]), (1600, int(1600 * a.shape[0] / (2 * a.shape[1])))))
    cv2.imwrite(SP + 'clouds_fix.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    log('preview written'); sys.exit()

cv2.imwrite(LIVE + 'clouds_clean.png', out)
fn = man['399']['clouds'].get('filledNorth', 57.8)
pyramid('earth', vt.ArraySource(np.dstack([out] * 3)), W, 7936, 399, 'clouds', fmt='d', quality=86, bl=8, gray=False,
        date='2026-11-26', filledNorth=fn)
log('done')
