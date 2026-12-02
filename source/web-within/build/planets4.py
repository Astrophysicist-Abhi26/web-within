"""World 6: surface maps from kit v4 (NASA PIA07782 Cassini Jupiter; Viking MDIM 2.1 Mars via the Planetary Society;
NASA 3D Resources for Saturn, Neptune, Pluto, Charon, Triton and the large moons; all public domain).
Titan and Venus keep their measured haze and cloud colours: their maps show surfaces hidden in visible light.
Neptune's map keeps its pattern but takes the measured true colour (Irwin et al. 2024) instead of the enhanced blue."""
import json, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
SRC = '/home/claude/incoming/p4/planets/'; O = '/home/claude/zoom/out4/data/'
J = json.load(open('/home/claude/zoom/out3/data/w6v3.json'))
bodies = {b['name']: b for b in J['planets'] + J['moons']}
def save(im, name, size=None, q=86):
    im = im.convert('RGB')
    if size and im.size != size: im = im.resize(size, Image.LANCZOS)
    im.save(O + name, 'WEBP', quality=q, method=6); return 'data/' + name
done = {}
jup = Image.open(SRC + 'jupiter.jpg'); bodies['Jupiter']['tex'] = save(jup, 'jupiter_2k.webp', (2048, 1024)); bodies['Jupiter']['texHi'] = save(jup, 'jupiter_4k.webp', (3600, 1800), 84)
mars = Image.open(SRC + 'mars.jpg'); bodies['Mars']['tex'] = save(mars, 'mars_2k.webp', (2048, 1024)); bodies['Mars']['texHi'] = save(mars, 'mars_4k.webp', (4096, 2048), 84)
bodies['Saturn']['tex'] = save(Image.open(SRC + 'saturn.jpg'), 'saturn_1k.webp', (1024, 512))
# Neptune: luminance pattern x measured colour
nep = np.asarray(Image.open(SRC + 'neptune_n3d.jpg').convert('RGB')).astype(np.float32) / 255
lum = nep @ np.array([0.2126, 0.7152, 0.0722], np.float32); lum = lum / lum.mean()
col = np.array(bodies['Neptune']['col'], np.float32)
img = np.clip(lum[..., None] * col[None, None, :] * 1.0, 0, 1)
bodies['Neptune']['tex'] = save(Image.fromarray((img ** (1 / 2.2) * 255).astype(np.uint8)), 'neptune_1k.webp', (1024, 512))
for key, name in [('pluto', 'Pluto'), ('charon', 'Charon'), ('triton', 'Triton'), ('io', 'Io'), ('europa', 'Europa'), ('ganymede', 'Ganymede'), ('callisto', 'Callisto'),
                  ('enceladus', 'Enceladus'), ('rhea', 'Rhea'), ('dione', 'Dione'), ('tethys', 'Tethys'), ('iapetus', 'Iapetus'), ('titania', 'Titania'),
                  ('oberon', 'Oberon'), ('phobos', 'Phobos'), ('deimos', 'Deimos')]:
    if name not in bodies: print('  no body', name); continue
    im = Image.open(SRC + key + '.jpg'); w = min(1024, im.size[0])
    bodies[name]['tex'] = save(im, f'{key}_1k.webp', (w, w // 2))
    done[name] = im.size
json.dump(J, open(O + 'w6v3.json', 'w'), separators=(',', ':'))
print('maps for', ['Jupiter', 'Mars', 'Saturn', 'Neptune'] + list(done), '; sizes', {f: round(os.path.getsize(O + f) / 1e3) for f in os.listdir(O) if f.endswith('.webp') and any(f.startswith(k) for k in ('jupiter', 'mars', 'saturn', 'neptune', 'pluto', 'io', 'europa', 'ganymede', 'callisto'))})
