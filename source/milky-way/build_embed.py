"""Build the Milky Way engine for embedding in The Web Within (World 4).
Writes /home/claude/zoom/src4/mw_embed.js: a module script defining window.MWMAIN(EMB). MWMAIN puts the engine's interface
into a shadow root on EMB.host (its ids and styles stay apart from the host page's), shadows document / addEventListener for
the engine's code (element lookups in the shadow root; window listeners only while the engine is showing), runs the engine
and resolves with its API once the maps have loaded. The maps go to /home/claude/zoom/out4/mw/data/."""
import glob, json, os, re, shutil, sys
sys.path.insert(0, '/home/claude/galaxy')
from build import engine
B = '/home/claude/galaxy/'
OUT = '/home/claude/zoom/src4/'
js = engine()
shell = open(B + 'src/shell.html').read()
css = re.search(r'<style>(.*?)</style>', shell, re.S).group(1)
html = shell[shell.index('</style>') + len('</style>'):shell.index('<script type="module">')]
css = css.replace(':root{', ':host{', 1)
css = re.sub(r'html,body\{[^}]*\}', ":host{color:var(--ink);font:14px/1.45 'IBM Plex Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;-webkit-user-select:none;user-select:none}", css, 1)
css += """
[hidden]{display:none!important}
/* inside The Web Within: its row of world buttons stays at the bottom, so everything anchored there sits above it */
:host{--rb:var(--rail-h,72px)}
#time,#layers,#zoom{bottom:calc(10px + var(--rb) + var(--sb))}
#views{max-height:calc(100% - 140px - var(--rb))}
#sheet .in{padding-bottom:calc(60px + var(--rb) + var(--sb))}
#hud .eyebrow{font:500 11px/1.2 'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#fcab63;margin:0 0 6px}
#hud h1{font-family:'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif}
@media (max-width:700px){#layers{bottom:calc(66px + var(--rb) + var(--sb))}#zoom{bottom:calc(66px + var(--rb) + var(--sb))}}
"""
hud_old = re.search(r'<div id="hud"><h1 id="title">The Milky Way</h1><p id="desc">.*?</p>', html, re.S).group(0)
html = html.replace(hud_old, '<div id="hud"><div class="eyebrow" id="eyebrow">World 4 of 12</div><h1 id="title">The Milky Way</h1><p id="desc"></p>')
module = ('window.MWMAIN = async function (EMB) {\n'
          f'  const ROOT = EMB.host.attachShadow({{ mode: "open" }}); ROOT.innerHTML = "<style>" + {json.dumps(css)} + "</style>" + {json.dumps(html)};\n'
          '  EMB.root = ROOT; EMB.looping = false; EMB.whenReady = new Promise((r, j) => { EMB._ready = r; EMB._fail = j; });\n'
          '  const document = new Proxy(window.document, { get(t, k) { if (k === "getElementById") return id => ROOT.getElementById(id); const v = Reflect.get(t, k); return typeof v === "function" ? v.bind(t) : v; } });\n'
          '  const addEventListener = (type, fn, opt) => window.addEventListener(type, e => {\n'
          '    if (type !== "resize" && (EMB.paused || !EMB.visible)) return;\n'
          '    if (type === "keydown") { const t0 = e.composedPath ? e.composedPath()[0] : e.target; if (t0 && /^(INPUT|TEXTAREA|SELECT)$/.test(t0.tagName)) return; }\n'
          '    fn(e);\n'
          '  }, opt);\n'
          '  { const d = ROOT.getElementById("desc"); if (d && EMB.desc4) d.textContent = EMB.desc4; }\n'
          + js + '\n  return EMB.whenReady;\n};\n')
module = module.replace('</script', '<\\/script')
open(OUT + 'mw_embed.js', 'w').write(module)
os.makedirs('/home/claude/zoom/out4/mw/data', exist_ok=True)
for f in glob.glob(B + 'maps/mw_*'): shutil.copy(f, '/home/claude/zoom/out4/mw/data/')
print('mw_embed.js', len(module) // 1024, 'kB')
