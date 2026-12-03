"""P2-MOON-FITTER (task W6-02): the moon fitter (source/solar-system/moon_fit.py) on synthetic truth (experiment E-B).

Five synthetic perturbed orbits (Phobos-like to Nereid-like, with precession, a 70.6-year libration in longitude and a
short-period term) are sampled as the Horizons fit data will be, fitted, and compared at 200 random epochs (seed 20261203)
with the exact synthetic positions. Pass: every orbit's largest error below its tolerance 5.7e-4 a (science/prereg/W6-02_moons.json).
This tests the method before the real Horizons data arrive; it is not the W6-02 validation itself."""
import importlib.util, json
from common import record, run, REPO

SRC = REPO / 'source' / 'solar-system' / 'moon_fit.py'

def main():
    spec = importlib.util.spec_from_file_location('moon_fit', SRC); mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)
    res = mf.selftest(); ok = all(v['pass'] for v in res.values())
    worst = max(res.items(), key=lambda kv: kv[1]['validation_max_over_tol'])
    summary = (f"{sum(v['pass'] for v in res.values())}/{len(res)} synthetic orbits within tolerance; worst {worst[0]} at "
               f"{100 * worst[1]['validation_max_over_tol']:.1f}% of it; storage {sum(v.get('float32_bytes', 0) for v in res.values()) / 1e6:.1f} MB (float32, 50 years)")
    record('P2-MOON-FITTER', ['W6-02'], 'PASS' if ok else 'FAIL', summary, res, inputs=[SRC, REPO / 'science' / 'prereg' / 'W6-02_moons.json'],
           tolerance='5.7e-4 a per orbit (prereg/W6-02_moons.json); the fitter aims at 10% of it on held-out samples',
           limitations=['Synthetic orbits, not real ones: real perturbations may contain frequencies these lack.',
                        'Storage for the fast inner moons is large (about 8 MB for a Phobos-like orbit at float32); compression is still open.'])

run('P2-MOON-FITTER', ['W6-02'], main)
