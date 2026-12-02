"""Icons for the standalone app: a patch of World 1's cosmic web around a bright node, in the page's magma colours."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
import matplotlib; from matplotlib import colormaps
src = np.asarray(Image.open('/home/claude/zoom/out4/data/w1_L0.webp').convert('L')).astype(np.float32) / 255     # log density, 0..1
big = gaussian_filter(src, 40)
m = 900; core = big[m:-m, m:-m]; y, x = np.unravel_index(np.argmax(core), core.shape); y += m; x += m            # a bright node away from the edges
def art(size, half, blur, gamma, ring=False):
    c = src[y - half:y + half, x - half:x + half]
    c = gaussian_filter(c, blur)
    lo, hi = np.percentile(c, 8), np.percentile(c, 99.7); c = np.clip((c - lo) / (hi - lo), 0, 1) ** gamma
    yy, xx = np.mgrid[-1:1:c.shape[0] * 1j, -1:1:c.shape[1] * 1j]; c *= 1 - 0.45 * np.clip(np.hypot(xx, yy) - 0.55, 0, 1) ** 1.2   # gentle vignette
    rgb = colormaps['magma'](c)[..., :3]
    im = Image.fromarray((rgb * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
    return im
for name, size, half, blur, gamma in (('icon-512.png', 512, 520, 1.6, 1.25), ('icon-192.png', 192, 330, 2.6, 1.35), ('apple-touch-icon.png', 180, 330, 2.6, 1.35),
                                      ('icon-maskable-512.png', 512, 640, 1.6, 1.25), ('favicon-32.png', 32, 170, 4.0, 1.5), ('icon-1024.png', 1024, 520, 1.2, 1.25)):
    im = art(size, half, blur, gamma)
    if size >= 180 and size < 1024: im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)   # smaller files
    im.save('/home/claude/zoom/app_icons/' + name, optimize=True)
print('node at', x, y)
