"""Geometry of Cassini ISS calibrated images of Saturn, with SPICE (NAIF Cassini kernels) and a limb fit.
Camera model: CASSINI_ISS_WAC/NAC frames (cas_v43.tf), focal lengths and pixel size from cas_iss_v10.ti; per that IK,
samples increase with decreasing X and lines with decreasing Y of the camera frame, +Z the boresight. No optical
distortion term (none in the IK); the limb fit absorbs a translation."""
import os, re, numpy as np, spiceypy as sp

K = os.path.expanduser('~/web_within_tmp/saturn/hex/kernels/')
KERNELS = ['naif0012.tls', 'cas00172.tsc', 'cas_v43.tf', 'cas_iss_v10.ti', 'cpck15Dec2017.tpc',
           '170811R_SCPSE_17104_17117.bsp', '17112_17117ra.bc',
           '161214R_SCPSE_16217_16262.bsp', '16218_16223ra.bc', '16253_16258ra.bc']
_loaded = False
def load_kernels(extra=()):
    global _loaded
    if not _loaded:
        for k in KERNELS + list(extra): sp.furnsh(K + k)
        _loaded = True

def read_calib(path):
    """CISSCAL-calibrated image (I/F, float32 little-endian) and its label keywords"""
    lbl = open(path[:-4] + '.LBL').read()
    g = lambda k: re.search(r'\n%s = (.+)' % k, lbl).group(1).strip()
    hdr = open(path, 'rb').read(4096).decode('latin1')
    v = lambda k: int(re.search(r'\b%s=(\d+)' % k, hdr).group(1))
    lblsize, recsize, nl, ns, nlb, nbb = v('LBLSIZE'), v('RECSIZE'), v('NL'), v('NS'), v('NLB'), v('NBB')
    assert nbb == 0 and "REALFMT='RIEEE'" in hdr and "FORMAT='REAL'" in hdr
    img = np.fromfile(path, dtype='<f4', count=nl * ns, offset=lblsize + nlb * recsize).reshape(nl, ns)
    filt = re.findall(r'"(\w+)"', g('FILTER_NAME'))
    return img, dict(mid=g('IMAGE_MID_TIME'), filt=filt, inst=g('INSTRUMENT_ID').strip('"'), mode=g('INSTRUMENT_MODE_ID').strip('"'),
                     exp=float(g('EXPOSURE_DURATION')), id=g('IMAGE_NUMBER').strip('"'), nl=nl, ns=ns)

def camera(meta):
    wac = meta['inst'] == 'ISSWA'
    code = -82361 if wac else -82360
    f = sp.gdpool('INS%d_FOCAL_LENGTH' % code, 0, 1)[0]          # mm
    pix = sp.gdpool('INS%d_PIXEL_SIZE' % code, 0, 1)[0] * 1e-3    # mm
    s = 1024 // meta['ns']                                       # summing
    return ('CASSINI_ISS_WAC' if wac else 'CASSINI_ISS_NAC'), f, pix * s, (meta['nl'] - 1) / 2.0, (meta['ns'] - 1) / 2.0

def rays(meta, dl=0.0, ds=0.0, sub=1):
    """unit vectors in the camera frame for every pixel centre (0-based line l, sample s), shifted by (dl, ds) pixels;
    sub>1 gives sub x sub samples per pixel"""
    frame, f, p, lc, sc = camera(meta)
    o = (np.arange(sub) + 0.5) / sub - 0.5
    L = (np.arange(meta['nl'])[:, None] + o[None, :]).ravel()
    S = (np.arange(meta['ns'])[:, None] + o[None, :]).ravel()
    LL, SS = np.meshgrid(L, S, indexing='ij')
    x = -(SS - sc + ds) * p / f; y = -(LL - lc + dl) * p / f
    v = np.stack([x, y, np.ones_like(x)], -1)
    return frame, v / np.linalg.norm(v, axis=-1, keepdims=True)

def geometry(meta, dl=0.0, ds=0.0, sub=1):
    """per-pixel planetocentric latitude, east longitude (IAU_SATURN, System III), incidence, emission, phase (deg) and
    ring-plane radius (km) for rays that miss the planet; NaN where not applicable"""
    load_kernels()
    et = sp.str2et(meta['mid'])
    frame, v = rays(meta, dl, ds, sub)
    pos, lt = sp.spkpos('SATURN', et, 'J2000', 'LT+S', 'CASSINI')     # Cassini -> Saturn centre (apparent)
    M_c2j = sp.pxform(frame, 'J2000', et)
    M_j2s = sp.pxform('J2000', 'IAU_SATURN', et - lt)                 # Saturn's orientation when the light left it
    sun = sp.spkpos('SUN', et - lt, 'IAU_SATURN', 'LT+S', 'SATURN')[0]
    R = sp.bodvrd('SATURN', 'RADII', 3)[1]
    o = -(M_j2s @ np.array(pos))                                     # camera position in the Saturn body frame
    d = v @ (M_j2s @ M_c2j).T
    # ray-ellipsoid intersection
    oo = o / R; dd = d / R
    A = (dd * dd).sum(-1); B = 2 * (dd * oo).sum(-1); C = (oo * oo).sum() - 1
    disc = B * B - 4 * A * C
    hit = disc > 0
    t = np.where(hit, (-B - np.sqrt(np.where(hit, disc, 0))) / (2 * A), np.nan)
    P = o + d * t[..., None]
    n = P / (R * R); n /= np.linalg.norm(n, axis=-1, keepdims=True)  # surface normal
    lat = np.degrees(np.arcsin(np.clip(P[..., 2] / np.linalg.norm(P, axis=-1), -1, 1)))
    lon = np.degrees(np.arctan2(P[..., 1], P[..., 0])) % 360        # east longitude
    toS = sun - P; toS /= np.linalg.norm(toS, axis=-1, keepdims=True)
    toC = o - P; toC /= np.linalg.norm(toC, axis=-1, keepdims=True)
    inc = np.degrees(np.arccos(np.clip((n * toS).sum(-1), -1, 1)))
    emi = np.degrees(np.arccos(np.clip((n * toC).sum(-1), -1, 1)))
    pha = np.degrees(np.arccos(np.clip((toS * toC).sum(-1), -1, 1)))
    # ring plane (Saturn's equator) for rays that miss
    tr = -o[2] / np.where(np.abs(d[..., 2]) > 1e-12, d[..., 2], np.nan)
    Q = o + d * tr[..., None]
    rr = np.where((~hit) & (tr > 0), np.hypot(Q[..., 0], Q[..., 1]), np.nan)
    sh = (meta['nl'] * sub, meta['ns'] * sub)
    out = dict(hit=hit.reshape(sh), lat=lat.reshape(sh), lon=lon.reshape(sh), inc=inc.reshape(sh), emi=emi.reshape(sh),
               pha=pha.reshape(sh), ring_r=rr.reshape(sh), et=et, lt=lt, cam=o, sun=sun, range=float(np.linalg.norm(o)))
    if sub > 1:
        for k in ('hit',):
            out['cover'] = out[k].reshape(meta['nl'], sub, meta['ns'], sub).mean((1, 3))
    return out

def limb_fit(img, meta, search=12, step=0.25):
    """pointing correction (dl, ds) in pixels: maximise the image gradient across the predicted lit limb. Returns the offset,
    its score curve sharpness and the number of limb pixels used"""
    g = geometry(meta, sub=4)
    cov = g['cover']                                   # fraction of each pixel on the planet (predicted, no offset)
    inc4 = g['inc'].reshape(meta['nl'], 4, meta['ns'], 4)
    lit = np.nanmin(inc4, axis=(1, 3)) < 80
    edge = (cov > 0.05) & (cov < 0.95) & lit
    # outward normal of the predicted limb from the coverage gradient
    gy, gx = np.gradient(cov)
    nrm = np.hypot(gx, gy) + 1e-9
    ys, xs = np.nonzero(edge)
    if len(ys) < 20: return None
    ux, uy = -gx[ys, xs] / nrm[ys, xs], -gy[ys, xs] / nrm[ys, xs]   # pointing off the planet
    from scipy.ndimage import map_coordinates
    best = None; scores = {}
    offs = np.arange(-search, search + 1e-9, step)
    for dl in offs:
        for ds in offs:
            # the limb shifted by (dl, ds): sample the image just inside and just outside
            yi, xi = ys + dl - 1.0 * uy, xs + ds - 1.0 * ux
            yo, xo = ys + dl + 1.0 * uy, xs + ds + 1.0 * ux
            a = map_coordinates(img, [yi, xi], order=1, mode='nearest'); b = map_coordinates(img, [yo, xo], order=1, mode='nearest')
            sc = np.mean(a - b)
            scores[(dl, ds)] = sc
            if best is None or sc > best[0]: best = (sc, dl, ds)
    return dict(dl=best[1], ds=best[2], score=best[0], n=len(ys), zero=scores[(0.0, 0.0)])
