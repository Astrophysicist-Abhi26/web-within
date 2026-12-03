"""Run every scientific check and rebuild the registers.   python3 science/run_all.py
Data are looked for under $COSMIC_WEB (default: the folder that contains this repository), then the build workspace.
Set RUN_LABEL=baseline to tag runs on Build 17 inputs. bh_gpu.py needs Playwright and Chromium ($CHROME); bh_kerr.py
takes about 5 minutes."""
import pathlib, subprocess, sys
S = pathlib.Path(__file__).resolve().parent
for c in ['cf4_basins.py', 'cf4_flows.py', 'mw_frequencies.py', 'mw_refit.py', 'r0_consistency.py', 'bh_raytrace.py', 'bh_kerr.py', 'bh_eht.py', 'bh_gpu.py', 'lg_potential.py', 'moon_drift.py', 'moon_fitter.py', 'moon_fits.py', 'pilot_b_data.py', 'retina_mapping.py', 'neuron_provenance.py', 'prereg_freeze.py']:
    print('==', c, flush=True)
    r = subprocess.run([sys.executable, c], cwd=S / 'checks')
    if r.returncode: print('check crashed:', c, 'exit', r.returncode)
subprocess.run([sys.executable, 'make_register.py'], cwd=S)
