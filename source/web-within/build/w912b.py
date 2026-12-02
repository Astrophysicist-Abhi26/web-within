"""Manifest entries for Worlds 9-12 and the loop: spaces 7 (the eye, mm), 8 (the retina, um), 9 (the visual cortex, um)
and 10 (the cosmic web again). The path from the eye to the neurons is one straight line: the line of sight, through
the pupil to the foveola, and from the foveola to the column of primary visual cortex that represents it.
Frames: F[k+1] = F[k] M_k^T for each link. Space 9 is World 1's box, shifted so the loop arrives over World 1's home view, and
turned so that it appears, while the camera still looks along the stargazer's eye, exactly as World 1 does in its own
orientation: F9 = R_eye^T R_SG F0. Then the jump back to space 0 changes nothing on the screen."""
import json, math, numpy as np
S = '/home/claude/zoom/src4/'; O = '/home/claude/zoom/out4/data/'
M = json.load(open(S + 'manifest.json'))
P9 = json.load(open(O + 'w9_person.json')); EY = json.load(open(O + 'w10_eye.json')); CE = json.load(open(O + 'w11_cells.json')); CX = json.load(open(O + 'w12_ctx.json'))
def matOf(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def quatOf(m):
    a, b, c, d, e, f, g, h, i = m.ravel(); t = a + e + i
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(h - f) / s, (c - g) / s, (d - b) / s, s / 4]
    elif a > e and a > i: s = math.sqrt(1 + a - e - i) * 2; q = [s / 4, (b + d) / s, (c + g) / s, (h - f) / s]
    elif e > i: s = math.sqrt(1 + e - a - i) * 2; q = [(b + d) / s, s / 4, (f + h) / s, (c - g) / s]
    else: s = math.sqrt(1 + i - a - e) * 2; q = [(c + g) / s, (f + h) / s, s / 4, (d - b) / s]
    q = np.array(q); return q / np.linalg.norm(q)
r9 = lambda a: [round(float(x), 9) for x in np.asarray(a).ravel()]
F = [np.array(f, float).reshape(3, 3) for f in M['F']][:7]
M67 = np.array(P9['M']).reshape(3, 3)
F7 = F[6] @ M67.T; F8 = F7.copy(); FC = F8.copy()          # the cortex is drawn in the frame of the line of sight: pia up
R_eye = F7.T; q_eye = quatOf(R_eye)
Q_SG = np.array(M['orient'][0][1:]); R_SG = matOf(Q_SG)
F9 = R_eye.T @ R_SG @ F[0]
M89 = F9.T @ FC
assert np.allclose(matOf(q_eye), R_eye, atol=1e-6)
APEX = P9['apex']; FOV = [0.0, 0.0, -23.92]
# retina -> cortex: cortical magnification at the centre of gaze, M = 17.3 / (E + 0.75) mm/deg (Horton & Hoyt 1991)
# = 23.1 mm/deg, over the eye's 0.291 mm/deg on the retina: 79 um of V1 for each um of the foveola
MAGC = (17.3 / 0.75) / 0.291
WSC, FC_ = 4400.0 / MAGC * 1.3, 1.3            # pure cortex from 4.4 mm (55 um of retina) in; the cross-fade starts at 94 um of retina
Ws8, f8 = 247.0, 1.414; mult8 = 707.1 / Ws8
M['spaces'] = M['spaces'][:7] + [{'key': 'eye', 'unitM': 1e-3, 'unit': 'mm'}, {'key': 'cell', 'unitM': 1e-6, 'unit': 'µm'},
                                 {'key': 'ctx', 'unitM': 1e-6, 'unit': 'µm'}, {'key': 'web2', 'unitM': M['spaces'][0]['unitM'], 'unit': 'Mpc/h'}]
M['F'] = M['F'][:7] + [r9(F7), r9(F8), r9(FC), r9(F9)]
lk = lambda door, mult, Ws, f, Mm: {'door': [round(float(x), 6) for x in door], 'mult': mult, 'Ws': Ws, 'f': f, 'M': r9(Mm)}
M['links'] = M['links'][:6] + [lk(APEX, 1000.0, 0.05, 1.6, M67), lk(FOV, 1000.0, 1.2, 2.0, np.eye(3)),
                               lk([0.0, 0.0, 0.0], round(MAGC, 4), round(WSC, 4), FC_, np.eye(3)), lk([0.0, 0.0, 0.0], round(mult8, 6), Ws8, f8, M89)]
M['limits']['minW'] = M['limits']['minW'][:7] + [0.3, 2.0, 6.0, 30.0]
home1 = M['worlds'][0]['home']
M['loop'] = {'eyeQ': [round(float(x), 9) for x in q_eye], 'web2off': [home1[1], home1[2], 0.0]}
c = P9['centre']; face = [round(x, 3) for x in np.array(P9['apex']) + np.array([0, 0, 0.0])]
M['iisc']['person'] = 'data/w9_person.json'
M['eye'] = {'file': 'data/w10_eye.json', 'iris': EY['iris'], 'fundus': EY['fundus'], 'retinaZ': -23.92, 'pupil': EY['pupil']}
M['cell'] = {'file': 'data/w11_cells.json'}
M['ctx'] = {'file': 'data/w12_ctx.json', 'mag': round(MAGC, 3)}
W = {w['n']: w for w in M['worlds']}
W[9].update(state='ready', home=[6, c[0], c[1], c[2] - 0.08, 3.2],
            desc='A young man lying on a straw mat on the lawn in front of the Main Building, looking up at Saturn, almost overhead tonight, with a red torch by his shoulder that keeps his eyes dark-adapted. He is MakeHuman’s open model (CC0): posed with its skeleton, in its T-shirt and jeans, with its skin, hair, brows and eyes.')
W[10].update(state='ready', home=[7, 0.0, 0.0, 0.0, 36.0],
             desc='His right eye, built from the Navarro schematic eye: a cornea 7.7 mm in radius, a pupil opened to 6.6 mm in the dark, and the Moon reflected in the tear film.')
W[11].update(state='ready', home=[7, 0.0, 0.0, -23.92, 7.0],
             desc='Through the pupil, the back of his eye, lit here as an ophthalmoscope would light it: blood vessels grown by Murray’s law, the optic disc, and the image of the sky, with Saturn on the fovea.')
W[12].update(state='ready', home=[9, 0.0, 0.0, 0.0, 4400.0], fitH=2650.0, name='Neurons',
             desc='At the back of his head, in the primary visual cortex, the column that receives Saturn’s image: real human neurons, traced from human brain tissue by laboratories around the world. With the infinite loop on, zoom in and the web of neurons becomes the cosmic web.')
dsc = M['dest']
dsc[:] = [d for d in dsc if d.get('group') not in ('The stargazer', 'The eye', 'The retina', 'Neurons')]
dsc += [
    {'group': 'The stargazer', 'name': 'The stargazer', 'short': 'on the lawn, looking at Saturn', 's': 6, 'p': [c[0], c[1], c[2] - 0.08], 'w': 3.2,
     'desc': 'Lying on a chatai mat in front of the Main Building at 20:00 IST. Saturn stands 74° up in the south-east; the full Moon lights the scene from the east-north-east.'},
    {'group': 'The stargazer', 'name': 'His face', 'short': 'eyes on Saturn', 's': 6, 'p': [APEX[0], APEX[1] + 0.03, APEX[2]], 'w': 0.30,
     'desc': 'Looking 16° from straight up, toward Saturn. Moonlight falls from the east-north-east.'},
    {'group': 'The eye', 'name': 'The eye', 'side': 'out', 'short': 'cornea, iris and pupil', 's': 7, 'p': [0.0, 0.0, 0.0], 'w': 34.0,
     'desc': 'The Navarro (Escudero-Sanz & Navarro 1999) schematic eye: cornea 7.72 mm in radius, iris and lens behind it. The pupil is 6.6 mm across in the dark.'},
    {'group': 'The eye', 'name': 'The Moon in his eye', 'side': 'out', 'short': 'the catchlight on the cornea', 's': 7, 'p': [0.0, 0.0, 0.0], 'w': 9.0,
     'desc': 'The tear film over the cornea is a convex mirror 7.7 mm in radius; the full Moon, 59° from his line of sight, shows in it as a point of light.'},
    {'group': 'The retina', 'name': 'The fundus', 'side': 'in', 'short': 'through the pupil', 's': 7, 'p': [0.0, 0.0, -23.92], 'w': 15.0,
     'desc': 'The retina at the back of the eye, lit as an ophthalmoscope lights it: arteries (lighter) and veins (darker) from the optic disc, the dark macula, and the fovea where Saturn’s image falls.'},
    {'group': 'The retina', 'name': 'The optic disc', 'side': 'in', 'short': 'where a million axons leave the eye', 's': 7, 'p': [EY['disc'][0], EY['disc'][1], -23.92 + 0.83], 'w': 4.0,
     'desc': 'About 1.8 mm across, 15° from the fovea toward the nose. The nerve fibres of the whole retina leave here; it has no photoreceptors, so it is the blind spot.'},
    {'group': 'The retina', 'name': 'Saturn on the fovea', 'short': 'its light on about 30 cones', 's': 8, 'p': [0.0, 0.0, 0.0], 'w': 110.0,
     'desc': 'The cone mosaic at the centre of the fovea, 199,000 cones per mm² (Curcio et al. 1990), with no rods and no S cones. Saturn’s image, blurred by the eye’s optics to about 14 µm, falls on about thirty of them.'},
    {'group': 'Neurons', 'name': 'The visual cortex', 'short': 'where Saturn’s image arrives', 's': 9, 'p': [0.0, 0.0, 0.0], 'w': 4400.0, 'fitH': 2650.0,
     'desc': 'A 6 mm stretch of the primary visual cortex at the occipital pole, 2.1 mm thick from the pia to the white matter. The column in the middle represents the centre of his gaze; Saturn’s signal reaches it from the thalamus in layer 4C.'},
    {'group': 'Neurons', 'name': 'Layer 4C', 'short': 'where the eye’s signal arrives', 's': 9, 'p': [0.0, -315.0, 0.0], 'w': 900.0,
     'desc': 'The densest layer of the cortex. Axons from the lateral geniculate nucleus end here, on small spiny cells; Saturn’s image, 14 µm on the retina, spreads over about 1.1 mm of it.'},
    {'group': 'Neurons', 'name': 'Pyramidal neurons', 'short': 'layers 2 and 3', 's': 9, 'p': [0.0, 520.0, 0.0], 'w': 700.0,
     'desc': 'Pyramidal neurons of layers 2 and 3, with apical dendrites climbing to the surface and skirts of basal dendrites. Among them are three reconstructed from human primary visual cortex (Allen Institute) and many from the human visual area V2 next door.'},
    {'group': 'Neurons', 'name': 'Dendritic spines', 'short': 'where synapses sit', 's': 9, 'p': [0.0, 520.0, 0.0], 'w': 40.0,
     'desc': 'Spines about 1.5 µm long stud the dendrites, roughly one per micrometre here; each carries an excitatory synapse.'},
]
A = M['attr']
A[6] = [a for a in A[6] if a.get('name') not in ('The stargazer', 'His body', 'The torch')] + [{'name': 'The stargazer', 'p': APEX, 'minW': 0.03, 'person': 1},
        {'name': 'His body', 'p': [c[0], c[1], c[2] - 0.05], 'minW': 0.3}, {'name': 'The torch', 'p': P9['torch'], 'minW': 0.12}]
while len(A) < 10: A.append([])
A[7] = [{'name': 'Cornea', 'p': [0.0, 0.0, 0.0], 'minW': 1.0}, {'name': 'Fovea', 'p': FOV, 'minW': 0.3}, {'name': 'Optic disc', 'p': [EY['disc'][0], EY['disc'][1], -23.92 + 0.83], 'minW': 1.0}]
A[8] = [{'name': 'Foveola', 'p': [0.0, 0.0, 0.0], 'minW': 3.0}]
while len(A) < 11: A.append([])
A[9] = [{'name': lb['kind'], 'p': lb['p'], 'minW': 30.0} for lb in CX['labels']]
A[10] = []
json.dump(M, open(S + 'manifest.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('eye frame q', np.round(q_eye, 5), '; cortex mult', round(MAGC, 2), 'Ws', round(WSC, 2), '; loop mult', round(mult8, 4), 'Mpc/h per um; F9 det', round(float(np.linalg.det(F9)), 6))
print('check: R_eye F9 == R_SG F0:', np.allclose(R_eye @ F9, R_SG @ F[0]))
