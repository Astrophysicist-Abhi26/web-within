"""Shared helpers for the scientific checks: where the data are, and how a result is recorded.

Data are found under the Cosmic_Web folder (the repository's parent, or $COSMIC_WEB), with the cloud workspace paths
as a fallback, so the same check runs on the Mac and in the build workspace. A missing input makes the check BLOCKED.
"""
import datetime, hashlib, json, os, pathlib, platform, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parents[2]                 # .../web-within
ROOT = pathlib.Path(os.environ.get('COSMIC_WEB', REPO.parent))     # .../Cosmic_Web
EVID = REPO / 'science' / 'evidence'

PLACES = {   # logical name -> candidate locations (first that exists wins)
    'cf4':        [ROOT / 'data/02_laniakea/cosmicflows4', '/home/claude/incoming/p4/cf4'],
    'appdata':    [REPO / 'data'],
    'mw_model':   [REPO / 'source/milky-way/model.json', '/home/claude/galaxy/model.json'],
    'mw_physics': [REPO / 'source/milky-way/physics.py', '/home/claude/galaxy/physics.py'],
    'solar_src':  [REPO / 'source/solar-system/src', '/home/claude/solar/src'],
    'solar_data': [ROOT / 'workspace/solar/data', '/home/claude/solar/data'],
    'moon_ref':   [REPO / 'source/solar-system/test/verify', '/home/claude/solar/test/verify'],
    'horizons_val': [ROOT / 'data/06_solar_system/horizons_validation'],
    'horizons_val_w602': [ROOT / 'data/06_solar_system/horizons_validation_w602'],
    'horizons_fit': [ROOT / 'data/06_solar_system/horizons_fit'],
    'moon_fits':  [ROOT / 'data/06_solar_system/moon_fits', '/home/claude/moonfit_out'],
    'pilot_b':    [ROOT / 'data/pilot_B'],
    'fitsmini':   [REPO / 'source/web-within/build', '/home/claude/zoom/build'],
}

class Blocked(Exception):
    pass

def find(name, sub=''):
    over = os.environ.get('CW_' + name.upper())            # e.g. CW_MW_MODEL=/path/to/model.json re-runs a check on other inputs
    for c in ([over] if over else []) + PLACES[name]:
        p = pathlib.Path(c) / sub if sub else pathlib.Path(c)
        if p.exists():
            return p
    raise Blocked(f'input "{name}/{sub}" not found in ' + ', '.join(str(c) for c in PLACES[name]))

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def commit():
    try:
        c = subprocess.run(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(['git', '-C', str(REPO), 'status', '--porcelain'], capture_output=True, text=True).stdout.strip() != ''
        return c + (' (with uncommitted changes)' if dirty else '')
    except Exception:
        return 'unknown'

def record(check, tasks, verdict, summary, results, inputs=(), tolerance=None, limitations=(), notes=()):
    """Write science/evidence/<check>.json. verdict: PASS | FAIL | BLOCKED | INFO (measured, no pass/fail criterion yet)."""
    assert verdict in ('PASS', 'FAIL', 'BLOCKED', 'INFO')
    EVID.mkdir(parents=True, exist_ok=True)
    rec = {
        'check': check, 'tasks': list(tasks), 'verdict': verdict, 'summary': summary,
        'date_utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M'),
        'commit': commit(), 'command': ' '.join([pathlib.Path(sys.executable).name] + sys.argv),
        'environment': {'python': platform.python_version(), 'platform': platform.platform()},
        'inputs': {str(p): sha256(p) for p in inputs if pathlib.Path(p).is_file()},
        'tolerance': tolerance, 'results': results, 'limitations': list(limitations), 'notes': list(notes),
    }
    rec['label'] = os.environ.get('RUN_LABEL', 'research')      # 'baseline' = Build 17 inputs, 'research' = current branch
    d = EVID / check; d.mkdir(parents=True, exist_ok=True)       # every run is kept: a FAIL stays in the record after a fix
    out = d / (datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S') + '_' + rec['label'] + '.json')
    k = 2
    while out.exists():                                          # two records in one second: keep both (fixed 14 Dec 2026)
        out = d / (out.stem.split('__')[0] + '__%d.json' % k); k += 1
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=float))
    print(f'[{verdict}] {check}: {summary}')
    return rec

def run(check, tasks, fn):
    """Run fn(); a missing input is recorded as BLOCKED instead of crashing."""
    try:
        return fn()
    except Blocked as e:
        return record(check, tasks, 'BLOCKED', str(e), {}, limitations=['input missing'])
