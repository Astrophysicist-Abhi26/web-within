"""W6-SAT amendment 5 (R3b), step 1: lit-face ring pixels of the fit sets. Per pixel
    A = I/F / ( mu0/(mu+mu0) <1 - exp(-tau (1/mu + 1/mu0))> ),
the effective w P(phase)/4 of the classical single-scattering layer (multiple scattering folded in), with tau the UVIS
1-km profile averaged over the pixel's radial footprint (ring_colour.G), and the pixel's own phase angle.
Fit sets: raw_r3b/p02_*, p07_*, p52_*, p80_* (downloaded for amendment 5), raw_test (28 Mar 2016, R3's frames), and the pixels
already extracted from 6 Aug / 11 Sep 2016 (ring_pixels_lowphase.npz) and 25-26 Apr 2017 (ring_pixels_nav.npz).
The held-out sets (T1-T3) are extracted only by check_r3b.py, with the same function."""
import sys, os, glob, json, numpy as np
sys.path.insert(0, os.path.expanduser('~/web_within_tmp/saturn/hex/code')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom, polar, ring_colour as rc
R = os.path.expanduser('~/web_within_tmp/saturn/rings/'); O = R + 'out/'
geom.KERNELS += sorted(k for k in os.listdir(geom.K) if k.endswith(('.bsp', '.bc')) and k not in geom.KERNELS)
COLS = ['r_km', 'A', 'IF', 'G', 'mu', 'mu0', 'phase_deg', 'dr_km']

def extract(path, drmax=500.0):
    img, m = geom.read_calib(path); flt = m['filt'][1] if m['filt'][0] == 'CL1' else m['filt'][0]
    F = polar.Frame(path, m); nav = rc.ring_nav(F)
    used = nav is not None and nav['corr'] > nav['corr0']
    if used: F = polar.Frame(path, m, dl=nav['dl'], ds=nav['ds'])
    P = rc.ring_pixels(F)
    geo = P['ok'] & (P['r'] > 74000) & (P['r'] < 137000) & np.isfinite(P['dr']) & (P['dr'] < drmax)   # amendment 6's usable pixels (geometry only)
    mm = geo & (F.img > -0.01)
    r, mu, mu0, al, dr, IF = P['r'][mm], P['mu'][mm], P['mu0'][mm], P['alpha'][mm], P['dr'][mm], F.img[mm]
    info = dict(file=os.path.basename(path), filt=flt, mode=m['mode'], mid=m['mid'], n=int(mm.sum()), n_geo=int(geo.sum()),
                nav=None if nav is None else [float(nav['dl']), float(nav['ds']), float(nav['corr0']), float(nav['corr'])], nav_used=bool(used))
    if mm.sum() == 0 or geo.sum() < 1000: return flt, np.zeros((0, 8), np.float32), info
    s = 1 / mu + 1 / mu0; g = rc.G(r, s, dr)
    A = IF * (mu + mu0) / (mu0 * np.maximum(g, 1e-6))
    info.update(phase=[float(np.degrees(al).min()), float(np.degrees(al).max())], mu=float(np.median(mu)), mu0=float(np.median(mu0)))
    return flt, np.stack([r, A, IF, g, mu, mu0, np.degrees(al), dr], 1).astype(np.float32), info

def job(a):
    name, path = a
    try: flt, arr, info = extract(path)
    except Exception as e: return name, None, None, dict(file=os.path.basename(path), error=repr(e))
    print(name, info, flush=True); return name, flt, arr, info

if __name__ == '__main__':
    # one file per set (out/r3b_px_<set>.npz, columns COLS, keys = filters); a set with any failed frame is not written,
    # so a later run can complete it (kernels still downloading)
    from multiprocessing import Pool
    sets = [(os.path.basename(d.rstrip('/')), sorted(glob.glob(d + 'W*_CALIB.IMG'))) for d in sorted(glob.glob(R + 'raw_r3b/p*/'))]
    sets.append(('p64_2016-03-28', sorted(glob.glob(R + 'raw_test/W*_CALIB.IMG'))))
    only = [x for x in os.environ.get('SETS', '').split(',') if x]          # e.g. SETS=p52 (prefixes); empty: every set
    sets = [(n, fs) for n, fs in sets if not only or any(n.startswith(o) for o in only)]
    todo = [(n, f) for n, fs in sets if not os.path.exists(O + 'r3b_px_%s.npz' % n) for f in fs]
    with Pool(3) as pool: res = pool.map(job, todo)
    for n, fs in sets:
        rr = [x for x in res if x[0] == n]
        if not rr: continue
        if any(x[2] is None for x in rr): print('SET NOT WRITTEN', n, [x[3] for x in rr if x[2] is None][:2], flush=True); continue
        out = {}
        for _, flt, arr, info in rr:
            if flt in ('RED', 'GRN', 'BL1'): out.setdefault(flt, []).append(arr)
        np.savez_compressed(O + 'r3b_px_%s.npz' % n, **{k: np.concatenate(v) for k, v in out.items()})
        json.dump(dict(columns=COLS, frames=[x[3] for x in rr]), open(O + 'r3b_px_%s.json' % n, 'w'), indent=1)
        print('set', n, {k: sum(a.shape[0] for a in v) for k, v in out.items()}, flush=True)
    for old, n in (('ring_pixels_lowphase.npz', 'p19_2016-08'), ('ring_pixels_nav.npz', 'p110_2017-04')):   # columns r, w, IF, g, mu, mu0, phase, dr, et
        if os.path.exists(O + 'r3b_px_%s.npz' % n): continue
        Z = np.load(O + old); out = {}
        for flt in ('RED', 'GRN', 'BL1'):
            a = Z[flt]; r, IF, g, mu, mu0, ph, dr = a[:, 0], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 6], a[:, 7]
            k = (r > 74000) & (r < 137000)
            out[flt] = np.stack([r, IF * (mu + mu0) / (mu0 * np.maximum(g, 1e-6)), IF, g, mu, mu0, ph, dr], 1)[k].astype(np.float32)
        np.savez_compressed(O + 'r3b_px_%s.npz' % n, **out); print('set', n, {k: v.shape[0] for k, v in out.items()}, flush=True)
