"""Build the Solar System engine for embedding in The Web Within (World 6 and Earth).
Writes /home/claude/zoom/src4/ss_astro.js (Astronomy Engine, a classic script) and /home/claude/zoom/src4/ss_embed.js
(a module script defining window.SSMAIN(EMB)). SSMAIN puts the engine's interface into a shadow root on EMB.host (so its
ids and styles stay apart from the host page's), shadows document / addEventListener / fetch for the engine's code
(element lookups in the shadow root; window listeners only while the engine is showing; data paths under EMB.base), runs
the engine and resolves with its API once the bodies have loaded."""
import glob, json, re
B = '/home/claude/solar/'
OUT = '/home/claude/zoom/src4/'
js = '\n'.join(open(f).read() for f in sorted(glob.glob(B + 'src/0*.js')))
js = js.replace("/*__SHEET__*/''", json.dumps(open(B + 'src/sheet.html').read()).replace('</', '<\\/'))
shell = open(B + 'src/shell.html').read()
css = re.search(r'<style>(.*?)</style>', shell, re.S).group(1)
html = shell[shell.index('</style>') + len('</style>'):shell.index('<script>')]
# the stylesheet inside a shadow root: the page-level rules become :host rules
css = css.replace(':root{', ':host{', 1)
css = re.sub(r'html,body\{[^}]*\}', ":host{color:var(--ink);font:14px/1.45 'IBM Plex Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;-webkit-user-select:none;user-select:none}", css, 1)
css += """
[hidden]{display:none!important}
/* inside The Web Within: its row of world buttons stays at the bottom, so everything anchored there sits above it */
:host{--rb:var(--rail-h,72px)}
#time,#layers,#zoom,#windKey{bottom:calc(10px + var(--rb) + var(--sb))}
#list{bottom:calc(66px + var(--rb) + var(--sb))}
#layersBtn{bottom:calc(66px + var(--rb) + var(--sb))}
#info{max-height:calc(100% - 150px - var(--rb))}
#views{max-height:calc(100% - 140px - var(--rb))}
#sheet .in{padding-bottom:calc(60px + var(--rb) + var(--sb))}
#hud .eyebrow{font:500 11px/1.2 'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#fcab63;margin:0 0 6px}
#hud h1{font-family:'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif}
.lb.site.go{pointer-events:auto;cursor:pointer;font-size:12px;font-weight:600;color:#ffcf9a;padding:2px 6px;margin:-2px -6px;border-radius:6px}
.lb.site.go::after{content:" \\203A";color:#fcab63}
.lb.site.go:hover{background:rgba(14,10,20,.6);color:#fff}
@media (max-width:700px){#layers{bottom:calc(108px + var(--rb) + var(--sb))}#zoom{bottom:calc(66px + var(--rb) + var(--sb))}#info{bottom:calc(62px + var(--rb) + var(--sb))}}
"""
hud_old = re.search(r'<div id="hud"><h1>The Solar System</h1><p>.*?</p>', html, re.S).group(0)
html = html.replace(hud_old, '<div id="hud"><div class="eyebrow" id="eyebrow">World 6 of 12</div><h1 id="wname">The Solar System</h1>'
                    '<p id="wdesc"></p>')
module = ('window.SSMAIN = async function (EMB) {\n'
          f'  const ROOT = EMB.host.attachShadow({{ mode: "open" }}); ROOT.innerHTML = "<style>" + {json.dumps(css)} + "</style>" + {json.dumps(html)};\n'
          '  EMB.root = ROOT; EMB.looping = false; EMB.whenReady = new Promise(r => { EMB._ready = r; });\n'
          '  const document = new Proxy(window.document, { get(t, k) { if (k === "getElementById") return id => ROOT.getElementById(id); const v = Reflect.get(t, k); return typeof v === "function" ? v.bind(t) : v; } });\n'
          '  const addEventListener = (type, fn, opt) => window.addEventListener(type, e => {\n'
          '    if (type !== "resize" && (EMB.paused || !EMB.visible)) return;\n'
          '    if (type === "keydown") { const t0 = e.composedPath ? e.composedPath()[0] : e.target; if (t0 && /^(INPUT|TEXTAREA|SELECT)$/.test(t0.tagName)) return; }\n'
          '    fn(e);\n'
          '  }, opt);\n'
          '  const fetch = (u, o) => window.fetch(typeof u === "string" && u.startsWith("data/") ? EMB.base + u : u, o);\n'
          + js + '\n  return EMB.whenReady;\n};\n')
module = module.replace('</script', '<\\/script')
open(OUT + 'ss_embed.js', 'w').write(module)
open(OUT + 'ss_astro.js', 'w').write(open(B + 'src/astronomy.browser.min.js').read())
print('ss_embed.js', len(module) // 1024, 'kB')
