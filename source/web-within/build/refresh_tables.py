"""Refresh the app's file table after files of the built site change in the repository (REP-01 step).

app5.py writes the table of every file the app may cache (path -> first 12 hex digits of its SHA-256, size in bytes)
into sw.js (the service worker) and into index.html (the "Save for offline" panel), from the workspace build. When a
built file is changed in the repository itself (patch_engine.py, a new stand-alone page such as sgr-a/), that table goes
stale: installed copies would keep serving the old file under its old hash. This script recomputes the table from the
repository's own files, with app5.py's rules (every file except index.html, sw.js, README.md, .nojekyll, dot files,
science/ and source/), and writes it into both files; with --version it also sets the build number in sw.js.
Usage: python3 source/web-within/build/refresh_tables.py [--version 18.0] [--check]"""
import hashlib, json, os, pathlib, re, sys

REPO = pathlib.Path(__file__).resolve().parents[3]
SKIP = {'index.html', 'sw.js', 'README.md', '.nojekyll'}


def table():
    files = {}
    for root, dirs, names in os.walk(REPO):
        rel_root = os.path.relpath(root, REPO)
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (rel_root == '.' and d in ('science', 'source')))
        for n in sorted(names):
            rel = os.path.relpath(os.path.join(root, n), REPO).replace(os.sep, '/')
            if rel in SKIP or n.startswith('.'): continue
            b = (REPO / rel).read_bytes()
            files[rel] = [hashlib.sha256(b).hexdigest()[:12], len(b)]
    return dict(sorted(files.items()))


def main(argv):
    version = argv[argv.index('--version') + 1] if '--version' in argv else None
    files = table(); fjs = json.dumps(files, separators=(',', ':')); total = sum(v[1] for v in files.values())
    sw_p, ix_p = REPO / 'sw.js', REPO / 'index.html'
    sw, ix = sw_p.read_text(), ix_p.read_text()
    old = json.loads(re.search(r'const FILES = (\{.*?\});', sw).group(1))
    added = sorted(set(files) - set(old)); removed = sorted(set(old) - set(files))
    changed = sorted(p for p in files if p in old and old[p] != files[p])
    print(f'{len(files)} files, {total / 1e6:.1f} MB; added {added}; removed {removed}; changed {changed}')
    if '--check' in argv: return 0 if not (added or removed or changed) else 1
    n1 = len(re.findall(r'const FILES = \{.*?\};', sw)); n2 = len(re.findall(r'const FILES = \{.*?\}, TOTAL = \d+,', ix))
    if n1 != 1 or n2 != 1: raise SystemExit(f'expected one table in each file (sw.js {n1}, index.html {n2}): nothing written')
    sw = re.sub(r'const FILES = \{.*?\};', lambda m: f'const FILES = {fjs};', sw)
    ix = re.sub(r'const FILES = \{.*?\}, TOTAL = \d+,', lambda m: f'const FILES = {fjs}, TOTAL = {total},', ix)
    if version:
        sw = re.sub(r"const VERSION = '[^']*';", f"const VERSION = '{version}';", sw, count=1)
        sw = re.sub(r'service worker \(build [^)]*\)', f'service worker (build {version})', sw, count=1)
    sw_p.write_text(sw); ix_p.write_text(ix)
    print('written: sw.js' + (f' (version {version})' if version else '') + ', index.html')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
