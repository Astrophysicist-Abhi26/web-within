"""Put the Kerr black hole (W4-05) into the built Milky Way pages, until the engine can be rebuilt from this repository.

The engine's build (source/milky-way/build.py, build_embed.py, source/web-within/build/build4.py) still needs the old
workspace (/home/claude/galaxy, /home/claude/zoom): a known P0 gap (reproducible build). Meanwhile the built files carry
source/milky-way/src/11_gc.js verbatim and src/sheet.html as a JSON string, so this script replaces the old text of both
with the new, after checking that each built file holds the old text exactly once. It prints the SHA-256 before and after.
Usage: python3 source/sgra/patch_engine.py <old 11_gc.js> <old sheet.html>  (the versions at the parent commit)"""
import hashlib, json, pathlib, sys
REPO = pathlib.Path(__file__).resolve().parents[2]
SRC = REPO / 'source' / 'milky-way' / 'src'
GLSL = (REPO / 'source' / 'sgra' / 'web' / 'kerr_glsl.js').read_text()
TARGETS = [REPO / 'milky-way' / 'index.html', REPO / 'index.html', REPO / 'source' / 'web-within' / 'src' / 'mw_embed.js']


def main(old_gc_path, old_sheet_path):
    old_gc, new_gc = pathlib.Path(old_gc_path).read_text(), (SRC / '11_gc.js').read_text().replace('/*__KERR_GLSL__*/', GLSL)
    old_sh, new_sh = pathlib.Path(old_sheet_path).read_text(), (SRC / 'sheet.html').read_text()
    pairs = [(old_gc, new_gc), (json.dumps(old_sh)[1:-1], json.dumps(new_sh)[1:-1])]
    for t in TARGETS:
        s = t.read_text(); h0 = hashlib.sha256(s.encode()).hexdigest()
        for o, n in pairs:
            if o == n: continue
            k = s.count(o)
            if k != 1: raise SystemExit(f'{t}: the old text occurs {k} times, not once: not patched')
            s = s.replace(o, n)
        t.write_text(s)
        print(t.relative_to(REPO), h0[:12], '->', hashlib.sha256(s.encode()).hexdigest()[:12])


if __name__ == '__main__':
    main(*sys.argv[1:3])
