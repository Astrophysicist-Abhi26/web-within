"""The corona above the limb as SDO saw it: for each AIA channel, the ring of sky from the limb out to the edge of today's
image (~1.26 solar radii) resampled to position angle x height, so the page can show the real loops, plumes and
prominences when the Sun is seen from close to the direction SDO saw it from (the page fades it out as the Sun turns
away from that view - by ~13 degrees a day - and as the viewer moves off that direction).

Image conventions: AIA level 1.5, solar north up, east to the left, centred, 0.6"/px at 4096 (prep/sun_maps.disc_aia).
Position angle PA is measured from solar north toward east: PA = atan2(-dx, dy) with dx to the right (west), dy up.
Brightness: the same linearisation as the disc maps ((v/255)^2.2), stored as v^(1/2.2) in 8 bits (an sRGB-like curve),
so the page multiplies both by the same factor.
Also records, for the page, the direction of Earth (SDO) at the image time in the Sun's body (Carrington) frame:
(cos B0 cos L0, cos B0 sin L0, sin B0), B0/L0 from Meeus ch. 29."""
import sys, os, math, json, glob, numpy as np, cv2
sys.path.insert(0, '/home/claude/solar/prep')
from sun_maps import jd_of, orientation, disc_aia
from texlib import manifest, save_manifest
SUN = '/home/claude/solar/data/raw/sun_live/'
OUT = '/home/claude/solar/out/data/tex/'
NPA, NR = 2048, 160
man = manifest(); S = man['10']; L = {}
for key, code in [('a171', '0171'), ('a193', '0193'), ('a211', '0211'), ('a304', '0304')]:
    fs = sorted(glob.glob(SUN + '*_2048_%s.webp' % code))
    if not fs: continue
    f = fs[-1]; ts = os.path.basename(f)[:15]
    im = cv2.imread(f)[..., ::-1].astype(np.float32) / 255.0; H = im.shape[0]
    cx, cy, r = disc_aia(ts, H)
    rmax = (min(cx, cy, H - 1 - cx, H - 1 - cy) - 3) / r              # the largest circle inside the image
    rr = 1.0 + (np.arange(NR) + 0.5) / NR * (rmax - 1.0)
    pa = (np.arange(NPA) + 0.5) / NPA * 2 * math.pi
    X = (cx - np.sin(pa)[None, :] * rr[:, None] * r).astype(np.float32)  # east (PA 90) is to the left
    Y = (cy - np.cos(pa)[None, :] * rr[:, None] * r).astype(np.float32)  # north (PA 0) is up
    # the caption printed at the bottom left of SDO's browse images ("SDO/AIA 171 2026-11-27 12:36:34 UT") reaches into
    # the ring: its near-white letters are masked and filled from around them (the corona there is coloured, not white)
    band = np.zeros(im.shape[:2], bool); band[H - 110:, :1400] = True
    txt = band & (im.min(axis=2) > 0.45)
    txt = cv2.dilate(txt.astype(np.uint8), np.ones((7, 7), np.uint8))
    if txt.any():
        im = cv2.inpaint((im * 255).astype(np.uint8), txt, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
        print('  caption masked: %d px' % int(txt.sum()))
    lin = im ** 2.2
    ring = cv2.remap(lin, X, Y, cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    out = np.clip(np.power(ring, 1 / 2.2) * 255 + 0.5, 0, 255).astype(np.uint8)
    fn = OUT + '10_limb_%s.webp' % key
    cv2.imwrite(fn, out[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 92])
    B0, L0 = orientation(jd_of(ts))
    o = [math.cos(math.radians(B0)) * math.cos(math.radians(L0)), math.cos(math.radians(B0)) * math.sin(math.radians(L0)), math.sin(math.radians(B0))]
    L[key] = dict(url='data/tex/10_limb_%s.webp' % key, rmax=round(rmax, 4), ts=ts, o=[round(v, 6) for v in o])
    print(key, ts, 'r %.1f px, ring to %.3f R, %d kB, B0 %.3f L0 %.3f' % (r, rmax, os.path.getsize(fn) // 1024, B0, L0))
    cv2.imwrite('/home/claude/solar/data/previews/limb_%s.jpg' % key, cv2.resize(out, (2048, 320))[..., ::-1])
S['limb'] = L
save_manifest(man); print('saved')
