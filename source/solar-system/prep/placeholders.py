"""Low-resolution stand-ins from NASA's 3D Resources (public domain) until the mission mosaics are processed."""
import sys; sys.path.insert(0, '/home/claude/solar/prep')
from texlib import *
N3 = '/home/claude/solar/git/n3d/Images and Textures/'
man = manifest()
P = [(499, 'Mars', -180, 'NASA 3D Resources (Viking colour mosaic)'), (599, 'Jupiter', -180, 'NASA 3D Resources'),
     (899, 'Neptune', -180, 'NASA 3D Resources (Voyager 2)'), (999, 'Pluto', 0, 'NASA 3D Resources (New Horizons)'),
     (901, 'Pluto - Charon', 0, 'NASA 3D Resources (New Horizons)'), (501, 'Jupiter - Io (A)', -180, 'NASA 3D Resources (Galileo)'),
     (502, 'Jupiter - Europa', -180, 'NASA 3D Resources'), (503, 'Jupiter - Ganymede', -180, 'NASA 3D Resources'),
     (504, 'Jupiter - Callisto', -180, 'NASA 3D Resources'), (601, 'Saturn - Mimas', -180, 'NASA 3D Resources (Cassini)'),
     (602, 'Saturn - Enceladus', -180, 'NASA 3D Resources (Cassini)'), (603, 'Saturn - Tethys', -180, 'NASA 3D Resources (Cassini)'),
     (604, 'Saturn - Dione', -180, 'NASA 3D Resources (Cassini)'), (605, 'Saturn - Rhea', -180, 'NASA 3D Resources (Cassini)'),
     (608, 'Saturn - Iapetus', -180, 'NASA 3D Resources (Cassini)'), (701, 'Uranus - Ariel', -180, 'NASA 3D Resources (Voyager 2)'),
     (702, 'Uranus - Umbriel', -180, 'NASA 3D Resources (Voyager 2)'), (703, 'Uranus - Titania', -180, 'NASA 3D Resources (Voyager 2)'),
     (704, 'Uranus - Oberon', -180, 'NASA 3D Resources (Voyager 2)'), (705, 'Uranus - Miranda', -180, 'NASA 3D Resources (Voyager 2)'),
     (401, 'Mars - Phobos', -180, 'NASA 3D Resources'), (402, 'Mars - Deimos', -180, 'NASA 3D Resources')]
for bid, name, lon0, credit in P:
    im = np.asarray(Image.open(N3 + name + '/' + name + '.jpg').convert('RGB'))
    gray = bool(np.abs(im[..., 0].astype(int) - im[..., 2].astype(int)).mean() < 3)
    if str(bid) in man and man[str(bid)].get('albedo', {}).get('final'): continue
    add_layer(man, bid, 'albedo', im, lon0=lon0, gray=gray, widths=(2048,), credit=credit)
man['rings'] = {k: dict(url='data/rings_%s.json' % k) for k in ('saturn', 'uranus', 'neptune', 'jupiter')}
save_manifest(man); print('bodies with maps:', sorted(k for k in man if k.isdigit()))
