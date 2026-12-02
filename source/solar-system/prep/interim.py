"""Interim maps until the mission dataset is downloaded: NASA Blue Marble NG (via NASA WorldWind), a Hapke-normalised LROC
WAC lunar albedo map and normal map (R. Kabatsayev for Stellarium, CC BY-SA 4.0), Magellan radar of Venus (NASA 3D Resources),
Saturn and Uranus maps (O. Pluton for Stellarium, CC BY 4.0) and NASA's OSIRIS-REx global mosaic of Bennu."""
import sys; sys.path.insert(0, '/home/claude/solar/prep')
from texlib import *
man = manifest(); G = '/home/claude/solar/git/'
def final(b, layer='albedo'): return man.get(str(b), {}).get(layer, {}).get('final')
if not final(399):
    im = np.asarray(Image.open(G + 'n3dimg/bmng_200405_2048.jpg').convert('RGB'))
    add_layer(man, 399, 'albedo', im, lon0=-180, widths=(2048,), credit='NASA Blue Marble Next Generation (May 2004), via NASA WorldWind')
    man['399']['albedo']['mean'] = 0.08
if not final(301):
    im = np.asarray(Image.open(G + 'stelimg/moon_4k.jpg').convert('L'))
    add_layer(man, 301, 'albedo', im, lon0=-180, gray=True, widths=(2048, 4096), credit='LRO LROC WAC Hapke-normalised albedo (NASA/GSFC/ASU), map by R. Kabatsayev for Stellarium, CC BY-SA 4.0')
    nm = np.asarray(Image.open(G + 'stelimg/moon_normals.png').convert('RGB'))
    add_layer(man, 301, 'normal', nm, lon0=-180, widths=(2048,), q=92)
if not final(299, 'radar'):
    im = np.asarray(Image.open(G + 'n3dimg/Venus.jpg').convert('RGB'))
    add_layer(man, 299, 'radar', im, lon0=-180, widths=(1440,), credit='NASA/JPL Magellan radar mosaic (NASA 3D Resources); radar, false colour')
    man['299']['radar']['credit'] = 'NASA/JPL Magellan radar mosaic (NASA 3D Resources); radar, false colour'
for bid, f, credit in [(699, 'saturn.png', 'Cassini-based map by O. Pluton for Stellarium, CC BY 4.0'), (799, 'uranus.png', 'Voyager/Keck-based map by O. Pluton for Stellarium, CC BY 4.0')]:
    if final(bid): continue
    im = np.asarray(Image.open(G + 'stelimg/' + f).convert('RGB'))
    add_layer(man, bid, 'albedo', im, lon0=-180, widths=(512,), credit=credit)
if not final(2101955):
    im = np.asarray(Image.open(G + 'stelimg/bennu.png').convert('L'))
    add_layer(man, 2101955, 'albedo', im, lon0=-180, gray=True, widths=(512,), credit='NASA/Goddard/University of Arizona OSIRIS-REx global mosaic')
# comets: a hand-picked set from the SBDB query API (periodic comets, recent and coming apparitions, famous ones), until the
# full Small-Body Database download replaces it
import json, os
if not (man.get('smallbodies') or {}).get('files'):
    com = json.load(open('/home/claude/solar/data/interim/comets_subset.json'))
    json.dump(dict(fields=['name', 'q', 'e', 'i', 'om', 'w', 'tp', 'M1', 'K1'], data=com), open(OUT + '/comets.json', 'w'), separators=(',', ':'))
    man['smallbodies'] = dict(files=[], jd0=2461200.5, n=0, comets='data/comets.json', ncomets=len(com))
save_manifest(man); print('interim maps saved')
