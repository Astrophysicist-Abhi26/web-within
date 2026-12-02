"""Stage 2: the dust and the light the engine renders.
 - tau_V: the face-on optical depth of the dust, from the map's dark lanes (darkness against a ~400 pc envelope, gated by
   their reddening), converted through the face-on transmission of the engine's vertical profiles, plus a smooth diffuse
   layer (A_V ~ 0.7 mag/kpc in the plane at the Sun);
 - light: the map's light with its saturated centre restored from the bar/bulge model, foreground stars and sky removed,
   then de-dusted (divided by that same face-on transmission), so that the engine's own dust, seen face-on, gives the map back;
 - textures: log-encoded light (RGB) and sqrt-encoded tau (A): inner +-8.192 kpc at 4096^2 (the map's own 4 pc pixels) and
   outer +-20.48 kpc at 4096^2 (10 pc), half-size versions for phones; a birth map for young stars and HII regions."""
import os, json, time, numpy as np, cv2
from scipy import ndimage as ndi
from common import *
from PIL import Image
OUT = '/home/claude/galaxy/maps/'; os.makedirs(OUT, exist_ok=True)
SP = '/tmp/claude-0/-home-claude/fa2e3cf1-4870-5d4d-bf56-6015666781ce/scratchpad/mw/'
LO, HI = -1.5, 4.5                       # log10 Lsun/pc^2 range of the light encoding
TMAX = 6.0                               # tau_V range of the dust encoding (sqrt)
t0 = time.time()
def log(*a): print('%6.1fs' % (time.time() - t0), *a, flush=True)

# ---------------------------------------------------------------- the dust on the 50 px/kpc grid (20 pc)
g = np.load('work/g50.npy').astype(np.float32); n50 = g.shape[0]; kp50 = 40.96 / n50
L50 = g @ YW
Ls = cv2.GaussianBlur(L50, (0, 0), 0.7)
fp = (np.hypot(*np.mgrid[-10:11, -10:11]) <= 10)
E = cv2.GaussianBlur(ndi.percentile_filter(Ls, 85, footprint=fp), (0, 0), 4)
tau_dark = -np.log(np.clip(Ls / np.maximum(E, 1e-6), 0.02, 1.0))
Rs, Bs = (cv2.GaussianBlur(g[..., k], (0, 0), 0.7) for k in (0, 2))
Rl, Bl = (cv2.GaussianBlur(g[..., k], (0, 0), 10) for k in (0, 2))
red_ex = np.log(np.maximum(Rs, 1e-7) / np.maximum(Bs, 1e-7)) - np.log(np.maximum(Rl, 1e-7) / np.maximum(Bl, 1e-7))
# within the bright bar the envelope follows the bulge's own gradient: there the lanes show by their colour alone
yy, xx = np.mgrid[0:n50, 0:n50]; X50 = (xx - n50 / 2 + 0.5) * kp50; Y50 = -(yy - n50 / 2 + 0.5) * kp50; R50 = np.hypot(X50, Y50)
scr = np.minimum(tau_dark, np.maximum(red_ex, 0) / 0.38)
scr = np.maximum(scr, (1 - smoothstep(2.0, 3.5, R50)) * 0.6 * np.maximum(red_ex - 0.06, 0) / 0.38)
scr = cv2.GaussianBlur(scr, (0, 0), 1.0)
# the noise floor: the grain of the map gives a speckle of ~0.1 everywhere; faint outer regions are noisier
noise = 0.08 + 0.10 * (1 - smoothstep(0.004, 0.03, cv2.GaussianBlur(L50, (0, 0), 6)))
scr = np.maximum(scr - noise, 0) * 1.25
# screen-equivalent darkening -> the engine's tau_V (old light dominates the darkening in the lanes)
Dw = np.exp(-scr)
tau_lane = np.interp(-Dw, -T_OLD, TAUS)                 # T_OLD falls with tau: invert
tau_lane = np.minimum(tau_lane, 4.5)
tau_lane *= 1 - smoothstep(17.0, 19.5, R50)
# the bar's dust lanes on its leading edges, where the map shows them (brown streaks ~1.1 kpc off the axis 1.3 kpc out,
# ~0.7 kpc off it 2.6 kpc out; point-symmetric), and the central molecular zone (Sgr B2, Sgr C...; tau_V ~ 6 face-on)
ab = np.radians(BAR0); ux, uy = -np.sin(ab), -np.cos(ab); vx, vy = -uy, ux        # u: toward the near end, v: u turned +90 deg
bx = X50 * ux + Y50 * uy; by = X50 * vx + Y50 * vy
off = -np.sign(bx) * (1.45 - 0.28 * np.abs(bx))
lanes = np.exp(-0.5 * ((by - off) / 0.13) ** 2) * smoothstep(0.5, 1.1, np.abs(bx)) * (1 - smoothstep(3.0, 3.9, np.abs(bx)))
# (the map shows no lanes along the bar itself, only in the ring around it, which the detection finds: none are added)
cmz = 6.0 * np.exp(-(R50 / 0.22) ** 4)
tau_diff = 0.45 * np.exp(-(R50 - 8.15) / 6.0) * smoothstep(1.4, 3.2, R50) * (1 - smoothstep(18, 21, R50))
tau50 = tau_lane + tau_diff + cmz
log('dust: tau_V p50/p90/p99 at R 6-10 kpc', np.percentile(tau50[(R50 > 6) & (R50 < 10)], [50, 90, 99]).round(2))
# the colour of the old/young mix at ~100 pc (for the transmission) and the young share
Rm, Gm, Bm = (cv2.GaussianBlur(g[..., k], (0, 0), 2.5) for k in (0, 1, 2))
yf50 = 0.55 * np.clip((Bm / np.maximum(Rm, 1e-7) - 0.75) / 0.60, 0, 1)
# the bar/bulge share of the light (model), for the bulge's thicker profile
def disc_sigma(R):
    hole = smoothstep(1.2, 3.4, R)
    return (896.0 / 1.4 * np.exp(-R / 2.5) + 183.0 / 3.0 * np.exp(-R / 3.02)) * hole
def model_sigma(X, Y):                       # Lsun/pc^2 (bar M/L 2.2)
    sb = bar_sigma(X, Y, BAR0) / 2.2; sd = disc_sigma(np.hypot(X, Y)); return sb, sd
c = (R50 < 6.5)
sb50 = np.zeros_like(L50); sd50 = disc_sigma(R50)
sb50[c] = bar_sigma(X50[c][None], Y50[c][None], BAR0)[0] / 2.2
wb50 = sb50 / np.maximum(sb50 + sd50, 1e-6)
np.save('work/tau50.npy', np.stack([tau50, yf50, wb50]).astype(np.float32))
log('model shares done')

# ---------------------------------------------------------------- one level of the light
lin_all = np.load('work/top_lin.npy', mmap_mode='r')
KBAR = 0.60                                  # the bar model scaled to the map where both are measured (R 1.2-1.6 kpc)
def up50(a, n, half):                        # sample a 50 px/kpc field onto a level grid covering +-half kpc with n px
    s = (np.arange(n) + 0.5) / n * 2 * half - half          # kpc, display x; rows run from +y (top) down
    fx = (s + 20.48) / kp50 - 0.5; fy = (s + 20.48) / kp50 - 0.5     # row i is display y = -s_i: the same grid index
    mx, my = np.meshgrid(fx.astype(np.float32), fy.astype(np.float32))
    return cv2.remap(a.astype(np.float32), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def level(name, half, n):
    """the map's light over +-half kpc at n x n px (display frame, north up), de-dusted, log-encoded with tau in A"""
    npx = int(round(2 * half * PPK)); c0 = int(round(CEN - half * PPK))
    lo, hi = max(c0, 0), min(c0 + npx, 10000)
    src = np.zeros((npx, npx, 3), np.float32)
    src[lo - c0:hi - c0, lo - c0:hi - c0] = lin_all[lo:hi, lo:hi].astype(np.float32)
    img = src if npx == n else cv2.resize(src, (n, n), interpolation=cv2.INTER_AREA); del src
    kp = 2 * half / n
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X = (xx - n / 2 + 0.5) * kp; Y = -(yy - n / 2 + 0.5) * kp; R = np.hypot(X, Y); del xx, yy
    Lum = img @ YW
    # foreground stars: compact sources well above their surroundings (the map's grain stays: it is its texture of stars)
    med = cv2.medianBlur(np.clip(Lum * 255 / max(Lum.max(), 1e-6), 0, 255).astype(np.uint8), 5).astype(np.float32) * max(Lum.max(), 1e-6) / 255
    bg = cv2.GaussianBlur(Lum, (0, 0), 12 if n == npx else 5)
    kstar = 3.0 + 3.0 * smoothstep(19.0, 17.0, R)            # out of the disc any star goes; within it only the outstanding ones
    star = (Lum > kstar * np.maximum(bg, 2e-4)) & (Lum > 1.6 * med)
    star = cv2.dilate(star.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if star.any():
        fill = cv2.GaussianBlur(np.where(star[..., None], 0, img), (0, 0), 3) / np.maximum(cv2.GaussianBlur((~star).astype(np.float32), (0, 0), 3), 1e-3)[..., None]
        img = np.where(star[..., None], fill, img)
    log(name, 'stars removed', int(star.sum()))
    # the sky: the map's faint background beyond the disc
    img = np.maximum(img - 0.00025, 0) * (1 - smoothstep(19.0, 20.4, R))[..., None]
    # the saturated centre: the bar/bulge model, scaled to meet the map, with the map's colour at the edge of saturation
    Lum = img @ YW
    cen = R < 3.0
    sbm = np.zeros_like(Lum); sbm[cen] = bar_sigma(X[cen][None], Y[cen][None], BAR0)[0] / 2.2
    model = KBAR * (sbm + disc_sigma(R)) / S0                # map units
    sw = smoothstep(0.55, 0.85, Lum) * (1 - smoothstep(1.8, 2.6, R))
    col = np.array([0.6334, 0.5054, 0.4198], np.float32); col = col / (col @ YW)
    newL = np.maximum(Lum, model)
    img = img * (1 - sw)[..., None] + (newL[..., None] * col) * sw[..., None]
    # de-dust: divide by the face-on transmission of the engine's own profiles, per channel (tau_lambda = tau_V * RED)
    tau = np.maximum(up50(tau50, n, half), 0); yf = np.clip(up50(yf50, n, half), 0, 1); wb = np.clip(up50(wb50, n, half), 0, 1)
    for k in range(3):
        tl = tau * RED[k]
        T = wb * T_face(tl, T_BUL) + (1 - wb) * ((1 - yf) * T_face(tl, T_OLD) + yf * T_face(tl, T_YNG))
        img[..., k] /= np.maximum(T, 0.08)
    log(name, 'de-dusted')
    # encode
    Ll = np.log10(np.maximum(img * S0, 10 ** LO))
    rgb = np.clip(np.round((Ll - LO) / (HI - LO) * 255), 0, 255).astype(np.uint8)
    a = np.clip(np.round(np.sqrt(np.clip(tau, 0, TMAX) / TMAX) * 255), 0, 255).astype(np.uint8)
    return rgb, a, img, tau
res = {}
for name, half, n in [('in', 8.192, 4096), ('out', 20.48, 4096)]:
    rgb, a, img, tau = level(name, half, n)
    res[name] = (rgb, a)
    np.save(f'work/{name}_lin.npy', img.astype(np.float16)); np.save(f'work/{name}_tau.npy', tau.astype(np.float16))
    del img, tau
for name, (rgb, a) in res.items():
    for n in (4096, 2048):
        r = rgb if n == rgb.shape[0] else cv2.resize(rgb, (n, n), interpolation=cv2.INTER_AREA)
        aa = a if n == a.shape[0] else cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
        # light and dust in separate files without alpha (an alpha channel is premultiplied by some browsers on decode)
        Image.fromarray(r).save(OUT + f'mw_{name}_{n}.webp', quality=90, method=6)
        Image.fromarray(np.dstack([aa, aa, aa])).save(OUT + f'mw_{name}_dust_{n}.webp', quality=88, method=6)
        log('wrote', f'mw_{name}_{n}.webp', os.path.getsize(OUT + f'mw_{name}_{n}.webp') // 1024, 'kB +', os.path.getsize(OUT + f'mw_{name}_dust_{n}.webp') // 1024, 'kB dust')
json.dump({'LO': LO, 'HI': HI, 'TMAX': TMAX, 'S0': S0, 'in': 8.192, 'out': 20.48, 'bar0': BAR0, 'kbar': KBAR}, open(OUT + 'maps.json', 'w'))
log('done')
