"""Concatenate the Milky Way world's sources into one text file for the project."""
import datetime
B = '/home/claude/galaxy/'
files = ['physics.py', 'arms.json', 'build.py', 'src/shell.html', 'src/sheet.html', 'src/main.js', 'test/shot.js', 'test/extinction.js']
out = ['The Milky Way (standalone dynamical world) - build sources, ' + datetime.date.today().isoformat(),
       'Rebuild: python3 physics.py (writes model.json), then python3 build.py (writes out/milky-way.html, out/index.html).',
       'arms.json holds Reid et al. 2019 Table 2 arms [name, beta_min, beta_max, beta_kink, R_kink, psi<, psi>, width], the fitted',
       'two-armed stellar spiral, and the Bahcall & Soneira 1980 cumulative luminosity function (per pc^3, by M_V).', '']
for f in files:
    out += ['=' * 100, 'FILE: ' + f, '=' * 100, open(B + f).read(), '']
open(B + 'docs/milky_way_world_build_sources.txt', 'w').write('\n'.join(out))
print(sum(len(x) for x in out) // 1024, 'kB')
