window.SSMAIN = async function (EMB) {
  const ROOT = EMB.host.attachShadow({ mode: "open" }); ROOT.innerHTML = "<style>" + "\n/* VOICE everyday science: a mission-control window onto the real Solar System, quiet so the worlds carry the page\n   IDEA a spacecraft's view: true distances, true light, the surfaces the missions mapped\n   PICTURE the rendered Solar System itself, full screen\n   COLOUR black space, white ink, one warm accent (sunlight on a dusty world) for read-outs and active states\n   TYPE IBM Plex Sans for controls and text, IBM Plex Mono for measured numbers\n   LAYOUT canvas fills the screen; title and clock top left, bodies/views/physics top right, info card right,\n          layers bottom left, time centre bottom, zoom bottom right; on a phone the card becomes a bottom sheet */\n:host{color-scheme:dark;--ink:#eef1f6;--dim:#9aa3b2;--acc:#ffb36b;--pane:rgba(12,14,19,.78);--line:rgba(255,255,255,.12);\n  --st:env(safe-area-inset-top,0px);--sr:env(safe-area-inset-right,0px);--sb:env(safe-area-inset-bottom,0px);--sl:env(safe-area-inset-left,0px)}\n:host{color:var(--ink);font:14px/1.45 'IBM Plex Sans',system-ui,sans-serif;-webkit-font-smoothing:antialiased;-webkit-user-select:none;user-select:none}\ncanvas#gl{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}\ncanvas#gl:active{cursor:grabbing}\n#labels{position:fixed;inset:0;pointer-events:none;overflow:hidden}\n.lb{position:absolute;left:0;top:0;font:500 12px 'IBM Plex Sans',sans-serif;color:rgba(232,236,244,.86);text-shadow:0 0 6px #000,0 0 2px #000;white-space:nowrap;pointer-events:auto;cursor:pointer;padding:1px 4px;border-radius:4px}\n.lb:hover{color:#fff;background:rgba(255,255,255,.08)}\n.lb.moon{font-size:11px;color:rgba(200,206,216,.8)}\n.lb.star{color:#ffe7c2}\n.lb.comet{font-size:11px;color:#bfe6cf;pointer-events:none}\n.lb.site{font-size:11px;color:#ffd9a8;pointer-events:none;padding:0}\n.lb.site i{display:inline-block;width:5px;height:5px;border-radius:50%;background:#ffb36b;box-shadow:0 0 0 1.5px rgba(0,0,0,.7);margin-right:5px;vertical-align:1px}\n.lb.sel{color:var(--acc)}\n#hud{position:fixed;left:calc(16px + var(--sl));top:calc(14px + var(--st));max-width:min(440px,calc(100vw - 32px));pointer-events:none;text-shadow:0 0 8px #000}\n#hud h1{margin:0 0 2px;font:600 28px/1.1 'IBM Plex Sans',sans-serif;letter-spacing:-.01em}\n#hud p{margin:0 0 6px;color:var(--dim);font-size:13px}\n#tread{all:unset;pointer-events:auto;cursor:pointer;font:500 13px 'IBM Plex Mono',monospace;color:#fff;border-bottom:1px dotted rgba(255,255,255,.35)}\n#tread:hover{color:var(--acc)}\n#tset[hidden]{display:none}\n#tset{pointer-events:auto;display:block;margin:4px 0;background:#151821;color:#fff;border:1px solid var(--line);border-radius:8px;padding:5px 8px;font:13px 'IBM Plex Mono',monospace;color-scheme:dark}\n#tlocal{font:400 12px 'IBM Plex Mono',monospace;color:var(--dim)}\n.btn{pointer-events:auto;background:var(--pane);color:var(--ink);border:1px solid var(--line);border-radius:999px;padding:7px 13px;font:500 13px 'IBM Plex Sans',sans-serif;cursor:pointer;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);white-space:nowrap}\n.btn:hover{border-color:rgba(255,255,255,.3)}\n.btn:focus-visible,button:focus-visible{outline:2px solid var(--acc);outline-offset:2px}\n.btn[aria-pressed=\"true\"]{background:var(--acc);color:#1a1208;border-color:var(--acc)}\n#top{position:fixed;right:calc(14px + var(--sr));top:calc(14px + var(--st));display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}\n#views{position:fixed;right:calc(14px + var(--sr));top:calc(56px + var(--st));display:none;flex-direction:column;gap:2px;max-height:calc(100% - 140px);overflow:auto;background:var(--pane);border:1px solid var(--line);border-radius:14px;padding:6px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);z-index:3}\n#views.open{display:flex}\n#views button{all:unset;cursor:pointer;padding:7px 10px;border-radius:9px;font-size:13px}\n#views button:hover{background:rgba(255,255,255,.08)}\n#list{position:fixed;left:calc(14px + var(--sl));top:calc(120px + var(--st));bottom:calc(70px + var(--sb));width:250px;display:none;flex-direction:column;background:var(--pane);border:1px solid var(--line);border-radius:14px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);z-index:2}\n#list.open{display:flex}\n#find{margin:8px;padding:8px 10px;border-radius:9px;border:1px solid var(--line);background:rgba(255,255,255,.06);color:var(--ink);font:16px 'IBM Plex Sans',sans-serif}\n#listIn{overflow:auto;padding:0 6px 8px}\n#listIn .it{all:unset;display:flex;justify-content:space-between;gap:8px;cursor:pointer;padding:5px 8px;border-radius:7px;width:calc(100% - 16px);font-size:13px}\n#listIn .it:hover{background:rgba(255,255,255,.08)}\n#listIn .it.top{font-weight:600;margin-top:4px}\n#listIn .it.sub{padding-left:20px;color:#d6dbe4}\n#listIn .it.sub2{padding-left:28px;color:var(--dim);font-size:12px}\n#listIn .it small{color:var(--dim);font:400 11px 'IBM Plex Mono',monospace}\n#listIn details.sub summary{cursor:pointer;padding:4px 8px 4px 20px;color:var(--dim);font-size:12px}\n#info{position:fixed;right:calc(14px + var(--sr));top:calc(60px + var(--st));width:min(330px,calc(100vw - 28px));max-height:calc(100% - 150px);overflow:auto;background:var(--pane);border:1px solid var(--line);border-radius:14px;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);z-index:2}\n#info .in{padding:14px 16px 12px}\n#info h2{margin:0;font-size:22px;letter-spacing:-.01em}\n#info .kind{margin:0 0 8px;color:var(--acc);font-size:13px}\n#info table{width:100%;border-collapse:collapse;font-size:12.5px}\n#info th{text-align:left;font-weight:400;color:var(--dim);padding:3px 8px 3px 0;vertical-align:top}\n#info td{text-align:right;font:400 12px 'IBM Plex Mono',monospace;color:#e8ecf2;padding:3px 0}\n#info table.live{margin-top:8px;border-top:1px solid var(--line)}\n#info .dim{color:var(--dim)}\n#info .src{color:var(--dim);font-size:12px;margin:8px 0 0}\n#info .chans{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 2px}#info .chans .btn{font-size:12px;padding:5px 10px}\n#infoClose{position:absolute;right:8px;top:8px;all:unset;cursor:pointer;color:var(--dim);font-size:18px;padding:4px 8px}\n#time{position:fixed;left:50%;bottom:calc(14px + var(--sb));transform:translateX(-50%);display:flex;gap:6px;align-items:center;background:var(--pane);border:1px solid var(--line);border-radius:999px;padding:5px;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);max-width:calc(100vw - 20px)}\n#time .btn{background:transparent;border-color:transparent;padding:6px 10px}\n#time .btn[aria-pressed=\"true\"]{background:var(--acc)}\n#tspeed{font:500 12px 'IBM Plex Mono',monospace;color:#fff;min-width:150px;text-align:center}\n#layers{position:fixed;left:calc(14px + var(--sl));bottom:calc(14px + var(--sb));display:flex;flex-direction:column;gap:6px}\n#layers .btn{font-size:12px;padding:5px 11px}\n#zoom{position:fixed;right:calc(14px + var(--sr));bottom:calc(14px + var(--sb));display:flex;flex-direction:column;gap:6px}\n#zoom .btn{width:38px;height:38px;padding:0;font-size:18px}\n#sheet{position:fixed;inset:0;display:none;background:rgba(0,0,0,.55);z-index:5}\n#sheet.open{display:block}\n#sheet .in{position:absolute;right:0;top:0;bottom:0;width:min(680px,100vw);box-sizing:border-box;background:#0d0f14;border-left:1px solid var(--line);overflow:auto;padding:calc(22px + var(--st)) calc(24px + var(--sr)) calc(60px + var(--sb)) 24px}\n#sheet h2{margin:0 0 4px;font-size:24px}#sheet h3{margin:22px 0 6px;font-size:15px;color:var(--acc)}\n#sheet p,#sheet li{color:#c9cfda;font-size:14px;line-height:1.55}\n.eq{display:block;margin:6px 0;padding:8px 10px;background:#151821;border-radius:8px;overflow-x:auto;white-space:pre;font:400 12.5px 'IBM Plex Mono',monospace;color:#fff}\n#sheet a{color:var(--acc)}\n#sheet table{border-collapse:collapse;font-size:12.5px;width:100%}\n#sheet td,#sheet th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top;color:#c9cfda}\n#windKey{position:fixed;left:calc(160px + var(--sl));bottom:calc(14px + var(--sb));max-width:min(560px,calc(100vw - 340px));font-size:12px;line-height:1.45;color:var(--dim);background:var(--pane);border:1px solid var(--line);border-radius:12px;padding:10px 12px;z-index:3}#windKey b{color:var(--fg,#eee)}\n#hint{position:fixed;left:50%;top:calc(14px + var(--st));transform:translateX(-50%);font-size:13px;color:var(--dim);text-shadow:0 0 6px #000;pointer-events:none;transition:opacity 1s}\n#err{position:fixed;inset:0;display:none;align-items:center;justify-content:center;text-align:center;padding:30px;color:#fff}\n@media (max-width:1100px){#hint{display:none}}\n#layersBtn{display:none;position:fixed;left:calc(14px + var(--sl));bottom:calc(70px + var(--sb));font-size:12px;padding:6px 12px}\n@media (max-width:700px){.wide{display:none}#layersBtn{display:block}#layers{display:none;bottom:calc(112px + var(--sb));z-index:4;background:var(--pane);border:1px solid var(--line);border-radius:14px;padding:8px}#layers.open{display:flex}#hud{max-width:calc(100vw - 150px)}#hud h1{font-size:20px}#hud p{display:none}#zoom{bottom:calc(70px + var(--sb))}#tspeed{min-width:96px;font-size:11px}#top{flex-direction:column;align-items:flex-end}\n  #info{top:auto;bottom:calc(66px + var(--sb));right:8px;left:8px;width:auto;max-height:42%}#list{top:calc(100px + var(--st));width:calc(100vw - 28px)}#views{top:calc(140px + var(--st))}}\n\n[hidden]{display:none!important}\n/* inside The Web Within: its row of world buttons stays at the bottom, so everything anchored there sits above it */\n:host{--rb:var(--rail-h,72px)}\n#time,#layers,#zoom,#windKey{bottom:calc(10px + var(--rb) + var(--sb))}\n#list{bottom:calc(66px + var(--rb) + var(--sb))}\n#layersBtn{bottom:calc(66px + var(--rb) + var(--sb))}\n#info{max-height:calc(100% - 150px - var(--rb))}\n#views{max-height:calc(100% - 140px - var(--rb))}\n#sheet .in{padding-bottom:calc(60px + var(--rb) + var(--sb))}\n#hud .eyebrow{font:500 11px/1.2 'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#fcab63;margin:0 0 6px}\n#hud h1{font-family:'IBM Plex Sans Condensed','IBM Plex Sans',sans-serif}\n.lb.site.go{pointer-events:auto;cursor:pointer;font-size:12px;font-weight:600;color:#ffcf9a;padding:2px 6px;margin:-2px -6px;border-radius:6px}\n.lb.site.go::after{content:\" \\203A\";color:#fcab63}\n.lb.site.go:hover{background:rgba(14,10,20,.6);color:#fff}\n@media (max-width:700px){#layers{bottom:calc(108px + var(--rb) + var(--sb))}#zoom{bottom:calc(66px + var(--rb) + var(--sb))}#info{bottom:calc(62px + var(--rb) + var(--sb))}}\n" + "</style>" + "\n<canvas id=\"gl\"></canvas>\n<div id=\"labels\"></div>\n<div id=\"hud\"><div class=\"eyebrow\" id=\"eyebrow\">World 6 of 12</div><h1 id=\"wname\">The Solar System</h1><p id=\"wdesc\"></p>\n<button id=\"tread\" title=\"Set the date and time (UTC)\"></button><input id=\"tset\" type=\"datetime-local\" step=\"1\" hidden aria-label=\"Date and time (UTC)\"><div id=\"tlocal\"></div></div>\n<div id=\"windKey\" hidden><b>Solar wind layer \u2014 a model, not an image.</b> <span style=\"color:#c9a8ff\">Purple sheet</span>: the heliospheric current sheet, where the Sun's magnetic field reverses direction; spacecraft at L1 (ACE, Wind, DSCOVR) see each crossing as a field reversal. <span style=\"color:#6f6\">Green</span> / <span style=\"color:#f6d\">magenta</span> lines: the field carried out by the wind (Parker spirals), pointing away from / toward the Sun. Computed from SDO's magnetogram of 27 Nov (potential field + Wang-Sheeley-Arge speeds); it gives ~290 km/s at Earth, against 565 km/s measured, so it is rough.</div>\n<div id=\"hint\">Drag to turn \u00b7 scroll to zoom \u00b7 double-click a world to fly there</div>\n<div id=\"top\"><button class=\"btn\" id=\"listBtn\">Worlds</button><button class=\"btn\" id=\"viewsBtn\" aria-expanded=\"false\">Views</button><button class=\"btn\" id=\"infoBtn\">Physics<span class=\"wide\"> and data</span></button></div>\n<div id=\"views\" role=\"menu\"></div>\n<div id=\"list\"><input id=\"find\" type=\"search\" placeholder=\"Find a world, moon\u2026\" autocomplete=\"off\"><div id=\"listIn\"></div></div>\n<div id=\"info\" hidden><button id=\"infoClose\" aria-label=\"Close\">\u00d7</button><div class=\"in\"></div></div>\n<button class=\"btn\" id=\"layersBtn\" aria-expanded=\"false\">Layers</button>\n<div id=\"layers\">\n<button class=\"btn\" id=\"L_orbits\" aria-pressed=\"true\" title=\"Orbits (O)\">Orbits</button>\n<button class=\"btn\" id=\"L_labels\" aria-pressed=\"true\" title=\"Labels (L)\">Labels</button>\n<button class=\"btn\" id=\"L_atmos\" aria-pressed=\"true\">Atmospheres</button>\n<button class=\"btn\" id=\"L_clouds\" aria-pressed=\"true\">Clouds</button>\n<button class=\"btn\" id=\"L_lights\" aria-pressed=\"true\">City lights</button>\n<button class=\"btn\" id=\"L_surface\" aria-pressed=\"false\" title=\"Venus by radar, Titan in near-infrared (false colour)\">Under the clouds</button>\n<button class=\"btn\" id=\"L_field\" aria-pressed=\"false\" title=\"A diagram, not an image: field lines of a potential-field model computed from today's SDO magnetogram (the corona itself shows the field through its glowing plasma: see the Sun's 171 \u00c5 and Corona views)\">Magnetic field</button>\n<button class=\"btn\" id=\"L_wind\" aria-pressed=\"false\" title=\"The solar wind: Parker spirals of the interplanetary field and the heliospheric current sheet\">Solar wind</button>\n<button class=\"btn\" id=\"L_asteroids\" aria-pressed=\"true\">Asteroids</button>\n<button class=\"btn\" id=\"L_comets\" aria-pressed=\"true\">Comets</button>\n<button class=\"btn\" id=\"L_stars\" aria-pressed=\"true\">Stars</button>\n<button class=\"btn\" id=\"L_milkyway\" aria-pressed=\"true\">Milky Way</button>\n</div>\n<div id=\"zoom\"><button class=\"btn\" id=\"zin\" aria-label=\"Zoom in\">+</button><button class=\"btn\" id=\"zout\" aria-label=\"Zoom out\">\u2212</button></div>\n<div id=\"time\">\n<button class=\"btn\" id=\"tback\" aria-label=\"Slower or backward\">\u25c0\u25c0</button>\n<button class=\"btn\" id=\"tplay\" aria-pressed=\"true\" aria-label=\"Play or pause\">\u275a\u275a</button>\n<button class=\"btn\" id=\"tfwd\" aria-label=\"Faster\">\u25b6\u25b6</button>\n<span id=\"tspeed\"></span>\n<button class=\"btn\" id=\"tnow\">Now</button>\n</div>\n<div id=\"sheet\"><div class=\"in\" id=\"sheetIn\"></div></div>\n<div id=\"err\"></div>\n";
  EMB.root = ROOT; EMB.looping = false; EMB.whenReady = new Promise(r => { EMB._ready = r; });
  const document = new Proxy(window.document, { get(t, k) { if (k === "getElementById") return id => ROOT.getElementById(id); const v = Reflect.get(t, k); return typeof v === "function" ? v.bind(t) : v; } });
  const addEventListener = (type, fn, opt) => window.addEventListener(type, e => {
    if (type !== "resize" && (EMB.paused || !EMB.visible)) return;
    if (type === "keydown") { const t0 = e.composedPath ? e.composedPath()[0] : e.target; if (t0 && /^(INPUT|TEXTAREA|SELECT)$/.test(t0.tagName)) return; }
    fn(e);
  }, opt);
  const fetch = (u, o) => window.fetch(typeof u === "string" && u.startsWith("data/") ? EMB.base + u : u, o);
// The Solar System — a WebGL2 world built from mission data.
// Positions: VSOP87 / ELP / L1.2 via Astronomy Engine (D. Cross, MIT) for the Sun, planets, Pluto, the Moon and the
// Galilean moons; JPL mean elements for the other 456 moons; JPL Small-Body Database elements on Kepler orbits for
// asteroids and comets. Orientation: IAU WGCCRE 2015 rotation models (Archinal et al. 2018, NAIF pck00011).
// Frame: heliocentric J2000 ecliptic, kilometres, double precision on the CPU; the GPU only sees camera-relative values.
// Inside The Web Within the page is built into a host page, which passes EMB (its element, the start time, callbacks)
const EMBED = typeof EMB !== 'undefined' ? EMB : null;
const Q = new URLSearchParams(EMBED ? EMBED.query : location.search), TEST = Q.has('test');
const A = window.Astronomy;
const AU = 149597870.7, D2R = Math.PI / 180, R2D = 180 / Math.PI, EPS = 23.4392911 * D2R, CE = Math.cos(EPS), SE = Math.sin(EPS);
const LIGHT = 299792.458, J2000 = 2451545.0, FAR = 1e12;
const eqj2ecl = (x, y, z) => [x, y * CE + z * SE, -y * SE + z * CE];
const ecl2eqj = (x, y, z) => [x, y * CE - z * SE, y * SE + z * CE];
// --- vectors (double) and 3x3 matrices (row-major arrays)
const vadd = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], vsub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const vscl = (a, s) => [a[0] * s, a[1] * s, a[2] * s], vdot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const vcross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const vlen = (a) => Math.hypot(a[0], a[1], a[2]), vnorm = (a) => vscl(a, 1 / (vlen(a) || 1));
const mv = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
const mT = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
const mm = (a, b) => { const r = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]; return r; };
const rotX = (a) => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, -s, 0, s, c]; };
const rotZ = (a) => { const c = Math.cos(a), s = Math.sin(a); return [c, -s, 0, s, c, 0, 0, 0, 1]; };
const ECL_FROM_EQJ = rotX(-EPS);                        // v_ecl = Rx(-eps) v_eqj
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function kepler(M, e) { let E = e < 0.8 ? M : Math.PI; for (let k = 0; k < 30; k++) { const d = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E)); E -= d; if (Math.abs(d) < 1e-13) break; } return E; }

// --- time: the page keeps UTC milliseconds; Astronomy Engine converts to TT (and applies Delta T)
const T0 = Q.get('t') ? Date.parse(Q.get('t')) : Date.now();
const state = { t: T0, speed: 1, playing: true, frame: 0, sel: null };
const astroTime = (ms) => A.MakeTime(new Date(ms));

// --- IAU rotation models: body-fixed -> ecliptic J2000 rotation (Archinal et al. 2018; NAIF pck00011)
let ROT = {};
function rotModel(id) {
  const r = ROT[String(id)]; if (!r || !r.PM) return null;
  const sys = id >= 100 && id < 1000 ? Math.floor(id / 100) : 0, S = sys ? (ROT[String(sys)] || {}) : {}, ang = S.NUT_PREC_ANGLES || null;
  // the phase angles are polynomials in T of degree MAX_PHASE_DEGREE (Mars: 2, so three numbers per angle)
  const nd = (S.MAX_PHASE_DEGREE ? S.MAX_PHASE_DEGREE[0] : 1) + 1;
  return { ra: r.POLE_RA, dec: r.POLE_DEC, pm: r.PM, nra: r.NUT_PREC_RA, ndec: r.NUT_PREC_DEC, npm: r.NUT_PREC_PM, ang, nd };
}
function rotAngles(rm, tt) {                             // tt: days from J2000 (TT ~ TDB)
  const T = tt / 36525, d = tt;
  let ra = rm.ra[0] + rm.ra[1] * T + (rm.ra[2] || 0) * T * T, dec = rm.dec[0] + rm.dec[1] * T + (rm.dec[2] || 0) * T * T;
  let W = rm.pm[0] + rm.pm[1] * d + (rm.pm[2] || 0) * d * d;
  if (rm.ang) for (let i = 0, nd = rm.nd || 2; i < rm.ang.length / nd; i++) {
    const a = (rm.ang[nd * i] + rm.ang[nd * i + 1] * T + (nd > 2 ? rm.ang[nd * i + 2] * T * T : 0)) * D2R, s = Math.sin(a), c = Math.cos(a);
    if (rm.nra && i < rm.nra.length) ra += rm.nra[i] * s;
    if (rm.ndec && i < rm.ndec.length) dec += rm.ndec[i] * c;
    if (rm.npm && i < rm.npm.length) W += rm.npm[i] * s;
  }
  return { ra, dec, W };
}
function rotMatrix(rm, tt) {                             // columns: body x (prime meridian), y (90E), z (north pole) in ecliptic coordinates
  const { ra, dec, W } = rotAngles(rm, tt);
  return mm(ECL_FROM_EQJ, mm(rotZ((ra + 90) * D2R), mm(rotX((90 - dec) * D2R), rotZ(W * D2R))));
}
// a fixed spin for bodies without an IAU model (pole along the ecliptic north unless given)
function spinMatrix(periodH, tt, poleEcl) { const W = (tt * 24 / periodH) * 2 * Math.PI; return poleEcl ? mm(poleBasis(poleEcl), rotZ(W)) : rotZ(W); }
function poleBasis(z) { z = vnorm(z); const x = vnorm(vcross([0, 0, 1], z).some(Math.abs) ? vcross([0, 0, 1], z) : [1, 0, 0]), y = vcross(z, x); return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]; }

// --- ephemerides
const AE_NAME = { 199: 'Mercury', 299: 'Venus', 399: 'Earth', 499: 'Mars', 599: 'Jupiter', 699: 'Saturn', 799: 'Uranus', 899: 'Neptune', 999: 'Pluto', 301: 'Moon' };
function helioAE(id, at) { const v = A.HelioVector(AE_NAME[id], at); return eqj2ecl(v.x * AU, v.y * AU, v.z * AU); }
// heliocentric Kepler orbit from small-body elements (SBDB: J2000 ecliptic, degrees, AU, epoch JD TDB)
const GM_SUN_AU = 2.9591220828559115e-4;                // AU^3/day^2 (k^2)
function keplerHelio(el, jd) {
  const a = el.a, e = el.e, n = Math.sqrt(GM_SUN_AU / (a * a * a));
  const M = (el.ma * D2R + n * (jd - el.epoch)) % (2 * Math.PI), E = kepler(M, e);
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E);
  return orbitToEcl(xp, yp, el.i * D2R, el.om * D2R, el.w * D2R, AU);
}
function orbitToEcl(xp, yp, i, O, w, s) {
  const cO = Math.cos(O), sO = Math.sin(O), ci = Math.cos(i), si = Math.sin(i), cw = Math.cos(w), sw = Math.sin(w);
  const x = (cO * cw - sO * sw * ci) * xp + (-cO * sw - sO * cw * ci) * yp;
  const y = (sO * cw + cO * sw * ci) * xp + (-sO * sw + cO * cw * ci) * yp;
  const z = (sw * si) * xp + (cw * si) * yp;
  return [x * s, y * s, z * s];
}
// planetocentric position of a moon from JPL mean elements (a precessing ellipse in its reference plane)
function moonOffset(m, jd, planetPole) {
  const dt = jd - m.epochJD, ci = Math.cos(m.i * D2R);
  const dw = m.Pw ? Math.sign(5 * ci * ci - 1 || 1) * 360 / (m.Pw * 365.25) : 0;
  const dN = m.Pn ? -Math.sign(ci || 1) * 360 / (m.Pn * 365.25) : 0;
  // P is the sidereal period: the moon's longitude in the reference plane (node + argument of latitude) advances at 360/P,
  // so the mean anomaly runs slower by the precession of the periapsis and of the node
  const n = 360 / m.P - dw - ci * dN + (m.dn || 0);                // dn: a small correction fitted to Horizons
  const M = ((m.M + n * dt) % 360) * D2R, w = (m.w + dw * dt) * D2R, N = (m.node + dN * dt) * D2R;
  const E = kepler(M, m.e), xp = m.a * (Math.cos(E) - m.e), yp = m.a * Math.sqrt(1 - m.e * m.e) * Math.sin(E);
  const p = orbitToEcl(xp, yp, m.i * D2R, N, w, 1);
  if (m.frame === 'ecliptic') return p;
  // Laplace or equatorial plane: x axis at the plane's ascending node on the ICRF equator, z at its pole
  let ra = m.poleRA, dec = m.poleDec;
  if (ra == null || dec == null) { ra = planetPole.ra; dec = planetPole.dec; }
  const R = mm(ECL_FROM_EQJ, mm(rotZ((ra + 90) * D2R), rotX((90 - dec) * D2R)));
  return mv(R, p);
}

// ---------------------------------------------------------------- the bodies
const BODIES = [], BYID = new Map();
let MOONPHOTO = {}, TEXMAN = {}, RINGDATA = {}, SITES = null;
async function loadJSON(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }
// binary files are published as base64 text (x.bin -> x.b64.txt); decoded with a lookup table, ~100 MB/s
const B64 = (() => { const t = new Uint8Array(128); const a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; for (let i = 0; i < 64; i++) t[a.charCodeAt(i)] = i; return t; })();
function b64decode(s) {
  let n = s.length; while (n && (s.charCodeAt(n - 1) === 61 || s.charCodeAt(n - 1) < 33)) n--;
  const out = new Uint8Array(Math.floor(n * 3 / 4)); let o = 0, i = 0;
  for (; i + 4 <= n; i += 4) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12) | (B64[s.charCodeAt(i + 2)] << 6) | B64[s.charCodeAt(i + 3)]; out[o++] = v >> 16; out[o++] = (v >> 8) & 255; out[o++] = v & 255; }
  if (n - i === 2) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12); out[o++] = v >> 16; }
  else if (n - i === 3) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12) | (B64[s.charCodeAt(i + 2)] << 6); out[o++] = v >> 16; out[o++] = (v >> 8) & 255; }
  return out.buffer.slice(0, o);
}
async function loadBin(u) { const v = u.replace(/\.bin$/, '.b64.txt'), r = await fetch(v); if (!r.ok) throw new Error(v + ' ' + r.status); return b64decode(await r.text()); }
const PLANET_OF = { Earth: 399, Mars: 499, Jupiter: 599, Saturn: 699, Uranus: 799, Neptune: 899, Pluto: 999 };
const GALILEAN = { 501: 'io', 502: 'europa', 503: 'ganymede', 504: 'callisto' };

function makeBody(d) {
  const b = Object.assign({ pos: [0, 0, 0], rel: [0, 0, 0], M: [1, 0, 0, 0, 1, 0, 0, 0, 1], dist: 1, pxR: 0, children: [] }, d);
  b.radii = b.radii || [b.R || 1, b.R || 1, b.R || 1];
  b.R = b.R || (b.radii[0] + b.radii[1] + b.radii[2]) / 3;
  b.rm = rotModel(b.id);
  b.p = b.p ?? 0.1; b.col = b.col || [0.5, 0.5, 0.5]; b.photo = b.photo || 'lunar';
  BODIES.push(b); BYID.set(b.id, b); return b;
}
async function loadBodies() {
  const [rot, moons, bd, tex] = await Promise.all([loadJSON('data/rot.json'), loadJSON('data/moons.json'), loadJSON('data/bodies.json'), loadJSON('data/textures.json').catch(() => ({}))]);
  ROT = rot.bodies; MOONPHOTO = bd.moonPhoto; TEXMAN = tex;
  for (const d of bd.bodies) makeBody(d);
  for (const m of moons) {
    if (m.id === 301) { Object.assign(BYID.get(301), { el: m }); continue; }
    const parent = PLANET_OF[m.planet], ph = MOONPHOTO[String(m.id)] || {};
    // irregular, distant moons are dark (albedo ~0.04-0.08); inner regular ones brighter
    const far = m.a > 0.1 * (m.planet === 'Jupiter' ? 5e7 : m.planet === 'Saturn' ? 3e7 : 2e7);
    makeBody(Object.assign({ id: m.id, name: m.name, kind: 'moon', parent, el: m, R: m.R || (far ? 1.5 : 4), radii: m.radii, p: ph.p ?? (far ? 0.05 : 0.10), photo: ph.photo || 'lunar', col: ph.col || (far ? [0.42, 0.40, 0.38] : [0.55, 0.53, 0.50]), GM: m.GM }, ph.x || {}));
  }
  for (const b of BODIES) if (b.parent && BYID.get(b.parent)) BYID.get(b.parent).children.push(b);
  for (const b of BODIES) b.tex = TEXMAN[String(b.id)] || null;
}
// the planet's mean pole at J2000 (for moons whose elements refer to the planet's equator)
function planetPole(id) { const rm = rotModel(id); return rm ? { ra: rm.ra[0], dec: rm.dec[0] } : { ra: 0, dec: 90 }; }

function updatePositions(ms) {
  const at = astroTime(ms), jd = at.tt + J2000;
  state.at = at; state.jd = jd;
  for (const b of BODIES) {
    if (b.id === 10) b.pos = [0, 0, 0];
    else if (AE_NAME[b.id]) b.pos = helioAE(b.id, at);
  }
  const jup = BYID.get(599), jm = A.JupiterMoons(at);
  for (const b of BODIES) {
    if (b.id === 10 || AE_NAME[b.id]) continue;
    if (GALILEAN[b.id]) { const s = jm[GALILEAN[b.id]]; b.pos = vadd(jup.pos, eqj2ecl(s.x * AU, s.y * AU, s.z * AU)); continue; }
    if (b.kind === 'moon' && b.el) { const P = BYID.get(b.parent); b.pos = vadd(P.pos, moonOffset(b.el, jd, planetPole(b.parent))); continue; }
    if (b.el && b.el.epoch) b.pos = keplerHelio(b.el, jd);
  }
  // Pluto and Charon circle their common barycentre, which lies outside Pluto (Astronomy Engine follows the barycentre):
  // Pluto swings ~2,100 km around it every 6.4 days; Nix, Styx, Kerberos and Hydra orbit the barycentre too
  const plu = BYID.get(999), cha = BYID.get(901);
  if (plu && cha && cha.el && cha.GM && plu.GM) {
    const bary = plu.pos, rC = vsub(cha.pos, bary), f = cha.GM / (plu.GM + cha.GM);
    plu.pos = vsub(bary, vscl(rC, f)); cha.pos = vadd(plu.pos, rC); state.plutoBary = bary; state.plutoF = f;
  }
  for (const b of BODIES) {
    if (b.rm) b.M = rotMatrix(b.rm, at.tt);
    else if (b.spinH) b.M = spinMatrix(b.spinH, at.tt, b.poleEcl);
    else if (b.kind === 'moon' && b.parent && BYID.get(b.parent)) {
      // synchronous rotation for moons without an IAU model: the prime meridian faces the planet
      const P = BYID.get(b.parent), r = vnorm(vsub(P.pos, b.pos)), z = BYID.get(b.parent).M.length ? [BYID.get(b.parent).M[2], BYID.get(b.parent).M[5], BYID.get(b.parent).M[8]] : [0, 0, 1];
      const y = vnorm(vcross(z, r)), zz = vcross(r, y); b.M = [r[0], y[0], zz[0], r[1], y[1], zz[1], r[2], y[2], zz[2]];
    }
  }
}
// sub-solar and sub-observer geometry for the info card
function bodyLatLon(b, dirEcl) { const v = mv(mT(b.M), dirEcl); return { lat: Math.asin(clamp(v[2] / vlen(v), -1, 1)) * R2D, lon: ((Math.atan2(v[1], v[0]) * R2D) + 360) % 360 }; }

// ---------------------------------------------------------------- WebGL2
const cv = document.getElementById('gl');
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: TEST });
const fail = (m) => { const e = document.getElementById('err'); e.style.display = 'flex'; e.textContent = m; throw new Error(m); };
if (!gl) fail('This page needs WebGL 2.');
const HDR = !!gl.getExtension('EXT_color_buffer_float'); gl.getExtension('OES_texture_float_linear');
const ANISO = gl.getExtension('EXT_texture_filter_anisotropic');
const MAXTEX = gl.getParameter(gl.MAX_TEXTURE_SIZE);
function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error(src.split('\n').map((l, i) => (i + 1) + ': ' + l).join('\n')); fail('Shader error: ' + gl.getShaderInfoLog(s)); } return s; }
function prog(vs, fs) {
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) fail('Link error: ' + gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i), nm = info.name.replace(/\[0\]$/, ''); u[nm] = gl.getUniformLocation(p, info.name); }
  return { p, u };
}
function tex2(w, h, ifmt, fmt, type, data, filt = gl.LINEAR, wrap = gl.CLAMP_TO_EDGE) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, ifmt, w, h, 0, fmt, type, data);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt === gl.LINEAR_MIPMAP_LINEAR ? gl.LINEAR : filt);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap); return t;
}
const FMT = HDR ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE];
function target(w, h, filt = gl.LINEAR, depth = false) {
  const t = tex2(w, h, FMT[0], FMT[1], FMT[2], null, filt); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  let d = null; if (depth) { d = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, d); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT32F, w, h, 0, gl.DEPTH_COMPONENT, gl.FLOAT, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, d, 0); }
  return { t, f, w, h, d };
}
const VS_QUAD = `#version 300 es
layout(location = 0) in vec2 aP; out vec2 vUV; void main() { vUV = aP * 0.5 + 0.5; gl_Position = vec4(aP, 0.0, 1.0); }`;
const quadVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); return v; })();
function quad() { gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
// a unit cube (36 vertices) for the bounding boxes of ray-traced bodies
const cubeVAO = (() => {
  const P = [-1, -1, -1, 1, -1, -1, 1, 1, -1, -1, 1, -1, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1], I = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5];
  const v = []; for (const i of I) v.push(P[3 * i], P[3 * i + 1], P[3 * i + 2]);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); return vao;
})();

// black body -> linear sRGB (CIE 1931 fits of Wyman et al. 2013), for star colours
function g3(l, m, s1, s2) { const t = (l - m) / (l < m ? s1 : s2); return Math.exp(-0.5 * t * t); }
function bbRGB(T) {
  let X = 0, Y = 0, Z = 0;
  for (let l = 380; l <= 780; l += 5) {
    const B = 1 / (Math.pow(l * 1e-9, 5) * (Math.exp(1.4388e-2 / (l * 1e-9 * T)) - 1));
    X += B * (1.056 * g3(l, 599.8, 37.9, 31.0) + 0.362 * g3(l, 442.0, 16.0, 26.7) - 0.065 * g3(l, 501.1, 20.4, 26.2));
    Y += B * (0.821 * g3(l, 568.8, 46.9, 40.5) + 0.286 * g3(l, 530.9, 16.3, 31.1));
    Z += B * (1.217 * g3(l, 437.0, 11.8, 36.0) + 0.681 * g3(l, 459.0, 26.0, 13.8));
  }
  const r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z, g = -0.9689 * X + 1.8758 * Y + 0.0415 * Z, b = 0.0557 * X - 0.2040 * Y + 1.0570 * Z;
  const k = 1 / Y; return [Math.max(r * k, 0), Math.max(g * k, 0), Math.max(b * k, 0)];
}
// white balance: the Sun (5772 K) is white, as the eye sees it in space
const SUNRGB = bbRGB(5772), WB = SUNRGB.map(c => 1 / c);
const teffBV = (bv) => 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62));       // Ballesteros (2012)
const BB = new Float32Array(256 * 4);
for (let i = 0; i < 256; i++) { const T = 2000 * Math.pow(40000 / 2000, i / 255), c = bbRGB(T); BB.set([c[0] * WB[0], c[1] * WB[1], c[2] * WB[2], 1], 4 * i); }
const bbTex = tex2(256, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, BB, gl.NEAREST);
// Planck radiance -> linear sRGB (absolute, white-balanced to the Sun: its light is white, the cooler limb warmer), 2000-10000 K, scaled so that the quiet Sun's disc,
// a grey atmosphere seen at tau = mu (T^4 = 3/4 Teff^4 (mu + 2/3)), averages a luminance of 1
const PLANCK_TEX = (() => {
  const rgbAbs = (T) => {
    let X = 0, Y = 0, Z = 0;
    for (let l = 380; l <= 780; l += 2) { const B = 1 / (Math.pow(l * 1e-9, 5) * (Math.exp(1.4388e-2 / (l * 1e-9 * T)) - 1));
      X += B * (1.056 * g3(l, 599.8, 37.9, 31.0) + 0.362 * g3(l, 442.0, 16.0, 26.7) - 0.065 * g3(l, 501.1, 20.4, 26.2));
      Y += B * (0.821 * g3(l, 568.8, 46.9, 40.5) + 0.286 * g3(l, 530.9, 16.3, 31.1));
      Z += B * (1.217 * g3(l, 437.0, 11.8, 36.0) + 0.681 * g3(l, 459.0, 26.0, 13.8)); }
    return [3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.2040 * Y + 1.0570 * Z].map((c, i) => Math.max(c, 0) * WB[i]);
  };
  const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  let mean = 0; const M = 100; for (let i = 0; i < M; i++) { const mu = (i + 0.5) / M; mean += 2 * mu * lum(rgbAbs(5772 * Math.pow(0.75 * (mu + 2 / 3), 0.25))) / M; }
  const N = 256, d = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) { const c = rgbAbs(2000 + 8000 * i / (N - 1)); d.set([c[0] / mean, c[1] / mean, c[2] / mean, 1], 4 * i); }
  return tex2(N, 1, gl.RGBA16F, gl.RGBA, gl.FLOAT, d, gl.LINEAR);
})();

// ---------------------------------------------------------------- image textures: equirectangular maps, loaded by level as you come close
const white = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255]));
const flatN = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 255, 255]));
const black = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
const TEXCACHE = new Map();             // url -> {t, w, used, state}
let texBytes = 0, texLoading = 0; const TEXBUDGET = 900 * 1048576;
async function loadTexture(url, srgb) {
  let e = TEXCACHE.get(url); if (e) { e.used = performance.now(); return e; }
  e = { t: null, w: 0, used: performance.now(), state: 'loading' }; TEXCACHE.set(url, e); texLoading++;
  try {
    const r = await fetch(url); if (!r.ok) throw new Error(r.status);
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bmp);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    if (ANISO) gl.texParameterf(gl.TEXTURE_2D, ANISO.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ANISO.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    e.t = t; e.w = bmp.width; e.h = bmp.height; e.bytes = bmp.width * bmp.height * 4 * 1.34; texBytes += e.bytes; bmp.close(); e.state = 'ready';
    evictTextures();
  } catch (err) { e.state = 'error'; console.warn('texture', url, err); }
  texLoading--;
  return e;
}
// a single texture by url: null until it has loaded (the first call starts the load)
function texReady(url, srgb) { const e = TEXCACHE.get(url); if (!e) { loadTexture(url, srgb); return null; } e.used = performance.now(); return e.state === 'ready' ? e : null; }
function evictTextures() {
  if (texBytes < TEXBUDGET) return;
  const list = [...TEXCACHE.entries()].filter(([u, e]) => e.state === 'ready' && e.w > 2048).sort((a, b) => a[1].used - b[1].used);
  for (const [u, e] of list) { if (texBytes < TEXBUDGET * 0.8) break; if (performance.now() - e.used < 3000) continue; gl.deleteTexture(e.t); texBytes -= e.bytes; TEXCACHE.delete(u); }
}
// pick the best ready level of a layer for the size the body has on screen, and ask for the next one
function layerTex(b, layer, pxR) {
  const L = b.tex && b.tex[layer]; if (!L || !L.levels) return null;
  let best = null;
  for (const lv of L.levels) {
    const e = TEXCACHE.get(lv.url);
    const want = lv.w <= 2048 || pxR * Math.PI * 2 > lv.w * 0.35;     // a level is wanted once the globe is big enough to use it
    if (want && !e) loadTexture(lv.url, layer !== 'normal' && layer !== 'height');
    if (e && e.state === 'ready') { e.used = performance.now(); if (!best || e.w > best.w) best = e; }
  }
  return best;
}

// ---------------------------------------------------------------- virtual textures: mission maps at full resolution
// A map is a pyramid of 256-px tiles (248 px of content + a 4-px border copied from the neighbours, so filtering never
// shows a seam); level k is q*2^k tiles across, level `top` is the mission's native resolution. Tiles travel in blocks
// of 8x8 (one 2048-px WebP). Loaded tiles live in two texture arrays (sRGB colour, linear data); a page table per map,
// one texel per finest tile (slot << 4 | level), tells the shader which loaded tile covers each point - where the finest
// is not loaded yet, its nearest loaded ancestor stands in. The view decides what loads: on each visible patch of a
// world, the level whose texels are about one screen pixel.
const VT = { C: 248, B: 4, S: 256, BL: 8, LV: 9, NONE: 0xFFFF, inflight: 0, MAXF: 6, frame: 1, maps: [], arrived: [] };
VT.small = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent) || MAXTEX < 16384;
VT.cap = { c: VT.small ? 160 : 512, d: VT.small ? 64 : 256 };
VT.ok = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS) >= 256 && !TEST_NOVT();
function TEST_NOVT() { return Q.has('novt'); }
function vtAtlas(kind) {
  const n = VT.cap[kind], t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, VT.LV, kind === 'c' ? gl.SRGB8_ALPHA8 : gl.RGBA8, VT.S, VT.S, n);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  if (ANISO) gl.texParameterf(gl.TEXTURE_2D_ARRAY, ANISO.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ANISO.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  return { t, n, kind, owner: new Array(n).fill(null), used: new Int32Array(n), free: Array.from({ length: n }, (_, i) => n - 1 - i), fmt: kind === 'c' ? gl.SRGB8_ALPHA8 : gl.RGBA8 };
}
VT.at = VT.ok ? { c: vtAtlas('c'), d: vtAtlas('d') } : null;
const VT_DUMMY = (() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, 1, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST); return t; })();
VT.fbo = gl.createFramebuffer();
VT.nullPT = (() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, 1, 1, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, new Uint16Array([VT.NONE]));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); return t; })();

// a map's pyramid, from its manifest entry {q, top, fmt, blocks{'k_bx_by': url}}
function vtMap(b, layer) {
  if (!VT.ok) return null;
  const L = b.tex && b.tex[layer]; if (!L || !L.vt) return null;
  if (L._vt) return L._vt;
  const s = L.vt, nx = s.q << s.top, ny = nx >> 1;
  const m = { b, layer, q: s.q, top: s.top, nx, ny, fmt: s.fmt || 'c', blocks: s.blocks, bl: s.bl || VT.BL, bsh: Math.log2(s.bl || VT.BL), pt: new Uint16Array(nx * ny).fill(VT.NONE), res: new Map(), dirty: true, tex: null,
    want: [], wantSet: new Set(), lon0: L.lon0 ?? -180, east: L.east ?? 1, pending: new Set(), last: 0 };
  // (made on a spare unit: binding it on whatever unit is active could leave an integer texture under a float sampler)
  gl.activeTexture(gl.TEXTURE16); m.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, m.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, nx, ny, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, m.pt);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  L._vt = m; VT.maps.push(m); return m;
}
const vtKey = (k, x, y) => k * 1e8 + y * 1e4 + x;
const vtRows = (m, k) => ((m.q << k) + 1) >> 1;
function vtSetResident(m, k, tx, ty, slot) {
  m.res.set(vtKey(k, tx, ty), slot);
  const sh = m.top - k, x0 = tx << sh, y0 = ty << sh, n = 1 << sh, x1 = Math.min(x0 + n, m.nx), y1 = Math.min(y0 + n, m.ny);
  for (let y = y0; y < y1; y++) for (let x = x0, i = y * m.nx + x0; x < x1; x++, i++) { const e = m.pt[i]; if (e === VT.NONE || (e & 15) <= k) m.pt[i] = (slot << 4) | k; }
  m.dirty = true;
}
function vtEvict(A, slot) {
  const o = A.owner[slot]; if (!o) return; A.owner[slot] = null;
  const m = o.m, k = o.k; m.res.delete(vtKey(k, o.tx, o.ty));
  const sh = m.top - k, x0 = o.tx << sh, y0 = o.ty << sh, n = 1 << sh, x1 = Math.min(x0 + n, m.nx), y1 = Math.min(y0 + n, m.ny);
  for (let y = y0; y < y1; y++) for (let x = x0, i = y * m.nx + x0; x < x1; x++, i++) {
    if ((m.pt[i] >> 4) !== slot || (m.pt[i] & 15) !== k) continue;
    let e = VT.NONE; for (let j = k - 1; j >= 0; j--) { const s = m.res.get(vtKey(j, x >> (m.top - j), y >> (m.top - j))); if (s != null) { e = (s << 4) | j; break; } }
    m.pt[i] = e;
  }
  m.dirty = true;
}
function vtAlloc(A) {
  if (A.free.length) return A.free.pop();
  let best = -1, bu = VT.frame - 1;                 // the least recently used slot that this frame and the last did not need
  for (let i = 0; i < A.n; i++) if (A.used[i] < bu) { bu = A.used[i]; best = i; }
  if (best >= 0) vtEvict(A, best);
  return best;
}
// which tiles of map m the view needs: descend the pyramid from level 0, refining a visible tile while its texels
// would cover more than a pixel; the leaves (and their ancestors, as stand-ins) are wanted
function vtSelect(m, B, pxAng, budget) {
  const b = m.b, R = Math.max(...b.radii) + cloudTopOf(b), Mt = mT(b.M);
  const cb = mv(Mt, vsub(B.C, b.pos)), dc = vlen(cb), cn = vscl(cb, 1 / dc), Fb = mv(Mt, B.F);
  const latc = Math.asin(clamp(cn[2], -1, 1)), lonc = Math.atan2(cn[1], cn[0]);
  const halfDiag = Math.atan(Math.tan(cam.fov / 2) * Math.hypot(1, W / H)) + 0.04, horizon = R / dc - 0.03;
  const Qf = VT.small ? 1.6 : 1.1, want = [], set = new Set();
  let cur = []; for (let ty = 0; ty < vtRows(m, 0); ty++) for (let tx = 0; tx < m.q; tx++) cur.push([tx, ty]);
  for (let k = 0; k <= m.top && cur.length; k++) {
    const nk = m.q << k, hw = Math.PI / nk, next = [], sk = 2 * Math.PI * R / (nk * VT.C);
    for (const [tx, ty] of cur) {
      const lonC = (m.lon0 + m.east * 360 * (tx + 0.5) / nk) * D2R;
      const latN = Math.PI / 2 - 2 * Math.PI * ty / nk, latS = Math.max(-Math.PI / 2, Math.PI / 2 - 2 * Math.PI * (ty + 1) / nk);
      if (latN < -Math.PI / 2) continue;
      // the point of the tile nearest the camera's direction, and the horizon test
      let dl = lonc - lonC; dl = Math.atan2(Math.sin(dl), Math.cos(dl));
      const ls = clamp(latc, latS, latN), lo = lonC + clamp(dl, -hw, hw);
      const P = [R * Math.cos(ls) * Math.cos(lo), R * Math.cos(ls) * Math.sin(lo), R * Math.sin(ls)];
      if (vdot(P, cn) / R < horizon && k > 0) continue;
      // in the view cone?
      const latM = 0.5 * (latN + latS), Pc = [R * Math.cos(latM) * Math.cos(lonC), R * Math.cos(latM) * Math.sin(lonC), R * Math.sin(latM)];
      const v = vsub(Pc, cb), dv = vlen(v), rT = R * Math.hypot(hw * Math.cos(latM), 0.5 * (latN - latS)) * 1.25;
      if (k > 0 && Math.acos(clamp(vdot(v, Fb) / dv, -1, 1)) - Math.asin(Math.min(1, rT / dv)) > halfDiag) continue;
      const d = Math.max(vlen(vsub(P, cb)), 1e-3);
      const key = vtKey(k, tx, ty); set.add(key);
      if (k < m.top && sk / (d * pxAng) > Qf && want.length + next.length + 4 < budget) {
        for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) { const cx = 2 * tx + i, cy = 2 * ty + j; if (cy < vtRows(m, k + 1)) next.push([cx, cy]); }
      } else want.push([k, tx, ty, d]);
    }
    cur = next;
  }
  m.want = want; m.wantSet = set; m.last = VT.frame;
}
function vtTouch(m) {                                // keep what the view uses from being evicted
  const A = VT.at[m.fmt];
  for (const key of m.wantSet) { const s = m.res.get(key); if (s != null) A.used[s] = VT.frame; }
}
// requests: for each wanted tile, the coarsest tile on its chain that is not loaded yet; coarse levels first
function vtRequests(out) {
  for (const m of VT.maps) {
    if (m.last !== VT.frame) continue;
    for (const [k, tx, ty, d] of m.want) {
      let kk = 0, x = 0, y = 0, found = false;
      for (kk = 0; kk <= k; kk++) { x = tx >> (k - kk); y = ty >> (k - kk); if (!m.res.has(vtKey(kk, x, y))) { found = true; break; } }
      if (!found) continue;
      const bk = kk + '_' + (x >> m.bsh) + '_' + (y >> m.bsh); if (m.pending.has(bk)) continue;
      out.push({ m, k: kk, bk, d });
    }
  }
}
async function vtFetch(m, bk) {
  try {
    const url = m.blocks[bk]; if (!url) return;
    const r = await fetch(url); if (!r.ok) throw new Error(r.status);
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    VT.arrived.push({ m, bk, bmp });
  } catch (e) { console.warn('vt block', m.b.name, m.layer, bk, e); m.blocks[bk] = null; }
  finally { VT.inflight--; m.pending.delete(bk); }
}
// a block that arrived: into a scratch texture (with its mip chain), then the wanted tiles are copied level by level into the atlas
function vtUpload(m, bk, bmp) {
  const A = VT.at[m.fmt], [k, bx, by] = bk.split('_').map(Number), nk = m.q << k, rows = vtRows(m, k);
  const tiles = [];
  for (let j = 0; j < m.bl; j++) for (let i = 0; i < m.bl; i++) {
    const tx = bx * m.bl + i, ty = by * m.bl + j; if (tx >= nk || ty >= rows) continue;
    const key = vtKey(k, tx, ty); if (m.res.has(key)) continue;
    if (!m.wantSet.has(key) && k > 1) continue;      // levels 0 and 1 are always kept whole
    tiles.push([i, j, tx, ty]);
  }
  if (!tiles.length) { bmp.close(); return; }
  gl.activeTexture(gl.TEXTURE16); const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, A.fmt, gl.RGBA, gl.UNSIGNED_BYTE, bmp); gl.generateMipmap(gl.TEXTURE_2D); bmp.close();
  const slots = [];
  for (const [i, j, tx, ty] of tiles) { const s = vtAlloc(A); if (s < 0) break; A.owner[s] = { m, k, tx, ty }; A.used[s] = VT.frame; slots.push([s, i, j, tx, ty]); }
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, VT.fbo); gl.bindTexture(gl.TEXTURE_2D_ARRAY, A.t);
  for (let lv = 0; lv < VT.LV; lv++) {
    gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, lv);
    const sz = VT.S >> lv;
    for (const [s, i, j] of slots) gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY, lv, 0, 0, s, i * sz, j * sz, sz, sz);
  }
  gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, null, 0); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
  gl.deleteTexture(t);
  for (const [s, , , tx, ty] of slots) vtSetResident(m, k, tx, ty, s);
}
// once per frame, before drawing: what each visible map needs, what to fetch, what has arrived
function vtFrame(B, pxAng) {
  if (!VT.ok) return;
  VT.frame++;
  const active = [];
  for (const b of BODIES) {
    if (!b.onScreen || !b.tex || b.pxR < 1) continue;
    const list = b.id === 10 ? (sunChannel() === 'wl' ? ['wl', 'mag'] : [sunChannel()]) : ['albedo', 'normal', 'clouds', 'night', 'radar', 'ir'];
    for (const layer of list) { const m = vtMap(b, layer); if (m && (b.id === 10 || vtLayerOn(b, layer))) active.push(m); }
  }
  for (const kind of ['c', 'd']) {
    const ms = active.filter(m => m.fmt === kind); if (!ms.length) continue;
    const budget = Math.floor(VT.cap[kind] * 0.8 / ms.length);
    for (const m of ms) { vtSelect(m, B, pxAng, budget); vtTouch(m); }
  }
  // uploads (a few per frame, so a burst of arrivals does not stall a frame)
  for (let n = 0; n < 3 && VT.arrived.length; n++) { const a = VT.arrived.shift(); vtUpload(a.m, a.bk, a.bmp); }
  // requests
  if (VT.inflight < VT.MAXF) {
    const req = []; vtRequests(req);
    req.sort((a, b) => a.k - b.k || a.d - b.d);
    for (const r of req) { if (VT.inflight >= VT.MAXF) break; if (r.m.pending.has(r.bk) || !r.m.blocks[r.bk]) continue; r.m.pending.add(r.bk); VT.inflight++; vtFetch(r.m, r.bk); }
  }
  gl.activeTexture(gl.TEXTURE16);
  for (const m of active) if (m.dirty) { gl.bindTexture(gl.TEXTURE_2D, m.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, m.nx, m.ny, gl.RED_INTEGER, gl.UNSIGNED_SHORT, m.pt); m.dirty = false; }
}
function vtLayerOn(b, layer) {
  if (layer === 'clouds') return layers.clouds; if (layer === 'night') return layers.lights;
  if (layer === 'radar' || layer === 'ir') return !!underOf(b); if (layer === 'albedo') return !underOf(b) || b.under !== 'albedo';
  return true;
}
// bind a map's page table to a texture unit and describe it to the shader (nx, top, q, on)
function vtBind(u, unit, ptName, infoName, m) {
  const ok = !!(m && m.tex);                         // a map whose page table is not made yet reads as absent
  gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, ok ? m.tex : VT.nullPT); gl.uniform1i(u[ptName], unit);
  gl.uniform4i(u[infoName], ok ? m.nx : 1, ok ? m.top : 0, ok ? m.q : 1, ok ? 1 : 0);
}
function vtStats() { const s = {}; for (const k of ['c', 'd']) if (VT.at) s[k] = VT.at[k].n - VT.at[k].free.length; s.inflight = VT.inflight; s.maps = VT.maps.map(m => m.b.name + '/' + m.layer + ':' + m.res.size); return s; }

// ---------------------------------------------------------------- shaders
// All positions on the GPU are camera-relative kilometres; depth is logarithmic in the true distance (km), so a moon a
// few metres from the camera and Neptune 4.5 billion km away share one depth buffer.
const GLSL_HEAD = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D; precision highp sampler2DArray;
const float PI = 3.14159265358979;
uniform float uFC;                     // 1 / log2(FAR + 1)
float logDepth(float d) { return clamp(log2(1.0 + d) * uFC, 0.0, 1.0); }
`;
const VS_LOGPOS = `
uniform mat4 uVP;
vec4 project(vec3 w) { vec4 p = uVP * vec4(w, 1.0); float d = length(w); p.z = (2.0 * log2(1.0 + d) * uFC - 1.0) * p.w; return p; }
`;

// ---- ray-traced bodies (ellipsoids) with mission maps, relief, photometry, eclipses, ring shadows and atmospheres
const VS_BODY = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP;
uniform vec3 uC; uniform float uBound;
out vec3 vW;
void main() { vW = uC + aP * uBound; gl_Position = project(vW); }`;

const FS_BODY = GLSL_HEAD + `
in vec3 vW; out vec4 o;
uniform vec3 uC; uniform mat3 uM; uniform vec3 uRad;
uniform vec3 uSun; uniform float uSunR; uniform float uE;
uniform int uPhoto; uniform vec4 uL; uniform float uK; uniform float uAlb; uniform vec3 uCol; uniform vec3 uColF;
uniform sampler2D uTex; uniform int uHasTex; uniform vec2 uMap; uniform int uGray;
uniform sampler2D uNrm; uniform int uHasNrm; uniform float uNrmS;
uniform sampler2D uNight; uniform int uHasNight; uniform float uNightS;
uniform sampler2D uCloud; uniform int uHasCloud;
uniform sampler2D uSpec; uniform int uHasSpec;
uniform vec4 uOcc[6]; uniform int uNocc;
uniform int uAtm; uniform vec4 uA0; uniform vec3 uBR; uniform vec3 uBM; uniform vec3 uAM; uniform vec4 uA1; uniform vec3 uOZ; uniform float uAtmS;
uniform sampler2D uTrL, uMsL; uniform int uHasLUT;           // precomputed transmittance and multiple scattering (05d_atmo.js)
uniform int uRing; uniform vec3 uRingN; uniform vec2 uRingR; uniform sampler2D uRingTau;
uniform float uTime; uniform float uSunDt; uniform float uSunFade;
uniform float uSunL;
uniform vec3 uPS; uniform float uPSE; uniform vec3 uPSC;   // light from the parent planet (planetshine): position, irradiance, colour
uniform int uOccAtm; uniform vec3 uOccRed;                 // the occluder whose atmosphere bends red sunlight into its umbra (Earth)
uniform float uPre;                                        // pre-exposure: keeps dark scenes inside half-float precision
// virtual textures: page tables (albedo, normals, clouds, night lights) into the two tile atlases (sRGB colour, linear data)
uniform highp usampler2D uPtA, uPtN, uPtC, uPtL; uniform ivec4 uVtA, uVtN, uVtC, uVtL; uniform int uWaterA;
uniform highp sampler2DArray uAtC, uAtD;
vec4 vtLook(highp usampler2D pt, ivec4 vi, highp sampler2DArray at, vec2 uv, vec2 gx, vec2 gy) {
  int nx = vi.x, ny = vi.x / 2;
  ivec2 cell = clamp(ivec2(floor(uv * vec2(float(nx), float(ny)))), ivec2(0), ivec2(nx - 1, ny - 1));
  uint e = texelFetch(pt, cell, 0).r;
  if (e == 65535u) return vec4(-1.0);
  int k = int(e & 15u), sh = vi.y - k;
  float nk = float(nx >> sh);                              // tiles across at the level of the tile found
  vec2 f = uv * vec2(nk, nk * 0.5) - vec2(cell >> sh);     // where in that tile's content (0..1)
  vec2 st = (4.0 + clamp(f, -0.01, 1.01) * 248.0) / 256.0, sc = vec2(nk, nk * 0.5) * (248.0 / 256.0);
  return textureGrad(at, vec3(st, float(e >> 4u)), gx * sc, gy * sc);
}

// ---- helpers
vec2 raySphere(vec3 ro, vec3 rd, float R) { float b = dot(ro, rd); vec3 pm = ro - rd * b; float h = R * R - dot(pm, pm); if (h < 0.0) return vec2(1e30, -1e30); h = sqrt(h); return vec2(-b - h, -b + h); }
float angleBetween(vec3 a, vec3 b) { return atan(length(cross(a, b)), dot(a, b)); }
float discOverlap(float rs, float ro, float d) {          // fraction of a disc (radius rs) covered by a disc (ro) at separation d
  if (d >= rs + ro) return 0.0;
  if (d <= abs(ro - rs)) return ro >= rs ? 1.0 : (ro * ro) / (rs * rs);
  float a = clamp((d * d + rs * rs - ro * ro) / (2.0 * d * rs), -1.0, 1.0), b = clamp((d * d + ro * ro - rs * rs) / (2.0 * d * ro), -1.0, 1.0);
  float A = rs * rs * acos(a) + ro * ro * acos(b) - 0.5 * sqrt(max(0.0, (-d + rs + ro) * (d + rs - ro) * (d - rs + ro) * (d + rs + ro)));
  return clamp(A / (PI * rs * rs), 0.0, 1.0);
}
vec3 eclipse(vec3 P) {                                     // the share of the solar disc visible from P (umbra, penumbra)
  vec3 Ls = uSun - P; float ds = length(Ls); float rs = asin(min(1.0, uSunR / ds)); float f = 1.0; vec3 red = vec3(0.0);
  for (int i = 0; i < 6; i++) { if (i >= uNocc) break; vec3 Lo = uOcc[i].xyz - P; float dd = length(Lo); if (dd > ds || dd < uOcc[i].w) continue;
    float ro = asin(min(1.0, uOcc[i].w / dd)), dang = angleBetween(Ls, Lo); float ov = discOverlap(rs, ro, dang); f *= 1.0 - ov;
    if (i == uOccAtm && ov > 0.0) {                         // sunlight refracted through Earth's atmosphere: the red eclipsed Moon,
      float x = clamp(dang / max(ro - rs, 1e-6), 0.0, 1.0);   // darkest and deepest red at the centre of the shadow
      red += uOccRed.r * ov * (0.35 + 1.6 * x * x) * mix(vec3(1.0, 0.20, 0.045), vec3(1.0, 0.46, 0.17), x * x); } }
  return vec3(f) + red;
}
float ringShadow(vec3 P, vec3 L) {
  if (uRing == 0) return 1.0;
  float dn = dot(L, uRingN); if (abs(dn) < 1e-5) return 1.0;
  float s = dot(uC - P, uRingN) / dn; if (s <= 0.0) return 1.0;
  float r = length(P + L * s - uC), x = (r - uRingR.x) / (uRingR.y - uRingR.x);
  float g = max(abs(dFdx(x)), abs(dFdy(x)));                // the radial span of one pixel's shadow: filter to it
  if (x < -g || x > 1.0 + g) return 1.0;
  float tau = textureGrad(uRingTau, vec2(clamp(x, 0.0, 1.0), 0.5), vec2(g, 0.0), vec2(0.0)).r;
  float edge = smoothstep(-g, g, x) * (1.0 - smoothstep(1.0 - g, 1.0 + g, x));
  return mix(1.0, exp(-tau / abs(dn)), edge);
}
// ringshine: sunlight scattered by the lit face of the rings onto the planet - it lights Saturn's night side. The annulus
// is integrated in 4 x 12 patches: E = (E_sun / pi) sum I/F(tau, mu0, mu) cos(theta_P) cos(theta_Q) dA / d^2, with the
// patches in the planet's shadow left out. Returned without E_sun; the caller multiplies.
float ringShine(vec3 P, vec3 N, vec3 L) {
  if (uRing == 0) return 0.0;
  float sL = dot(L, uRingN); if (abs(sL) < 1e-3) return 0.0;
  vec3 nl = uRingN * sign(sL), rel = P - uC;
  if (dot(rel, nl) <= 0.0) return 0.0;                     // P is on the dark side of the ring plane
  vec3 e1 = normalize(cross(nl, abs(nl.x) < 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0))), e2 = cross(nl, e1);
  float mu0 = abs(sL), acc = 0.0, dr = (uRingR.y - uRingR.x) / 4.0, R2 = uRad.x * uRad.x;
  for (int i = 0; i < 4; i++) {
    float x = (float(i) + 0.5) / 4.0, r = mix(uRingR.x, uRingR.y, x), tau = textureLod(uRingTau, vec2(x, 0.5), 7.0).r;
    float dA = r * dr * 6.2831853 / 12.0;
    for (int j = 0; j < 12; j++) {
      float a = (float(j) + 0.5) * 0.5235988;
      vec3 Q = uC + (e1 * cos(a) + e2 * sin(a)) * r, d = Q - P; float dl2 = dot(d, d); vec3 dn = d * inversesqrt(dl2);
      float cP = dot(N, dn); if (cP <= 0.0) continue;
      vec3 qo = Q - uC; float bq = dot(qo, L); vec3 pq = qo - L * bq;
      if (bq < 0.0 && dot(pq, pq) < R2) continue;          // this part of the rings is in the planet's shadow
      float cQ = max(abs(dot(nl, dn)), 0.02);
      float IF = 0.55 / 4.0 * mu0 / (mu0 + cQ) * (1.0 - exp(-tau * (1.0 / mu0 + 1.0 / cQ)));
      acc += IF * cP * cQ * dA / dl2;
    }
  }
  return acc / PI;
}
// ---- atmosphere: single scattering, Rayleigh + Mie (+ ozone), planet-centred coordinates (km)
vec3 densAt(float h) { return vec3(exp(-h / uA0.z), exp(-h / uA0.w), max(0.0, 1.0 - abs(h - uA1.y) / max(uA1.z, 1.0))); }
vec3 extinct(vec3 d) { return uBR * d.x + (uBM + uAM) * d.y + uOZ * d.z; }
vec3 sunDepth(vec3 p, vec3 L) {
  vec2 t = raySphere(p, L, uA0.y); if (t.y <= 0.0) return vec3(0.0);
  vec2 g = raySphere(p, L, uA0.x * 0.9995); if (g.x > 0.0) return vec3(1e5);
  float ds = t.y / 5.0; vec3 acc = vec3(0.0);
  for (int i = 0; i < 5; i++) { vec3 q = p + L * (ds * (float(i) + 0.5)); acc += densAt(length(q) - uA0.x); }
  return acc * ds;
}
// the tables: transmittance to space T(r, mu) (Bruneton's parameterisation) and multiply-scattered light Psi_ms(h, mu_s)
vec3 trLUT(float r, float mu) {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg), rho = sqrt(max(0.0, r * r - Rg * Rg));
  float d = max(0.0, -r * mu + sqrt(max(0.0, r * r * (mu * mu - 1.0) + Rt * Rt))), dmin = Rt - r, dmax = rho + H;
  return texture(uTrL, vec2((d - dmin) / max(dmax - dmin, 1e-6), rho / H)).rgb;
}
vec3 sunTrans(vec3 p, vec3 L) {                            // sunlight left at p (planet-centred), the Sun's disc setting softly
  float r = max(length(p), uA0.x), mu = dot(p, L) / r, muH = -sqrt(max(0.0, 1.0 - uA0.x * uA0.x / (r * r)));
  return trLUT(r, mu) * smoothstep(muH - 0.005, muH + 0.005, mu);
}
vec3 msLUT(vec3 p, vec3 L) { float r = length(p); return texture(uMsL, vec2(0.5 + 0.5 * dot(p, L) / r, clamp((r - uA0.x) / (uA0.y - uA0.x), 0.0, 1.0))).rgb; }
vec3 scatter(vec3 ro, vec3 rd, float t0, float t1, vec3 L, out vec3 T) {
  float mu = dot(rd, L), g = uA1.x;
  float pR = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
  float pM = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * pow(max(1e-4, 1.0 + g * g - 2.0 * g * mu), 1.5));
  if (uHasLUT == 1) {                                      // single + multiple scattering (Hillaire 2020), energy-conserving steps
    const int N = 20; float ds = (t1 - t0) / float(N); vec3 Tv = vec3(1.0), sum = vec3(0.0);
    for (int i = 0; i < N; i++) {
      vec3 p = ro + rd * (t0 + ds * (float(i) + 0.5)); vec3 d = densAt(length(p) - uA0.x), ext = extinct(d), Ts = exp(-ext * ds);
      vec3 Tsun = sunTrans(p, L), ms = msLUT(p, L);
      vec3 S = uBR * d.x * (pR * Tsun + ms) + uBM * d.y * (pM * Tsun + ms);
      sum += Tv * (S - S * Ts) / max(ext, vec3(1e-9)); Tv *= Ts;
    }
    T = Tv; return sum;
  }
  const int N = 14; float ds = (t1 - t0) / float(N); vec3 dv = vec3(0.0), sum = vec3(0.0);
  for (int i = 0; i < N; i++) {
    vec3 p = ro + rd * (t0 + ds * (float(i) + 0.5)); vec3 d = densAt(length(p) - uA0.x);
    vec3 dh = dv + d * ds * 0.5;
    vec3 tr = exp(-(extinct(dh) + extinct(sunDepth(p, L))));
    sum += tr * (uBR * d.x * pR + uBM * d.y * pM) * ds;
    dv += d * ds;
  }
  T = exp(-extinct(dv)); return sum;
}
// ---- photometry
float lunarL(float a) { float d = a * 57.29578; return clamp(uL.x + uL.y * d + uL.z * d * d + uL.w * d * d * d, 0.0, 1.0); }
vec3 texLook(sampler2D s, vec2 uv) {                        // seam-free sampling across the date line
  vec2 u2 = vec2(fract(uv.x + 0.5) - 0.5, uv.y);
  vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(u2), dy2 = dFdy(u2);
  if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
  return textureGrad(s, uv, dx, dy).rgb;
}
float cloudAt(vec2 uv, vec2 gx, vec2 gy) {
  if (uVtC.w == 1) { vec4 t = vtLook(uPtC, uVtC, uAtD, vec2(fract(uv.x), clamp(uv.y, 0.0, 1.0)), gx, gy); if (t.x >= 0.0) return t.r; }
  return uHasCloud == 1 ? texLook(uCloud, uv).r : 0.0;
}
vec3 nightAt(vec2 uv, vec2 gx, vec2 gy) {
  if (uVtL.w == 1) { vec4 t = vtLook(uPtL, uVtL, uAtC, uv, gx, gy); if (t.x >= 0.0) return t.rgb; }
  return uHasNight == 1 ? texLook(uNight, uv) : vec3(0.0);
}
// ---- the Sun. The photosphere is a grey atmosphere in radiative equilibrium: T^4 = 3/4 Teff^4 (tau + 2/3) (Eddington),
// and what we see at a point is the Planck radiance of the layer at optical depth tau = mu (Eddington-Barbier), so the
// limb is darker AND redder because we see shallower, cooler gas there. Granules, faculae and sunspots are temperature
// changes of that layer, turned into colour by the same Planck function (uPlanck: T -> linear sRGB, disc mean = 1).
uniform sampler2D uPlanck; uniform int uSunMode; uniform float uMagG; uniform float uSunE;
vec3 hash33(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
// cellular noise: distances to the nearest and second-nearest wandering feature points (granules are born, drift and fade
// on a time scale of ~5-10 minutes; here each point circles inside its cell with its own period)
float WH;                                                  // the hash of the nearest feature point (which granule)
vec3 hashm(vec3 c) { return hash33(mod(c, 289.0)); }        // cell indices wrapped, so far-from-origin cells hash as well as near ones
vec3 vnoise3(vec3 p) {                                     // smooth value noise, three channels, -0.5..0.5
  vec3 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(mix(hashm(i), hashm(i + vec3(1, 0, 0)), u.x), mix(hashm(i + vec3(0, 1, 0)), hashm(i + vec3(1, 1, 0)), u.x), u.y),
             mix(mix(hashm(i + vec3(0, 0, 1)), hashm(i + vec3(1, 0, 1)), u.x), mix(hashm(i + vec3(0, 1, 1)), hashm(i + vec3(1, 1, 1)), u.x), u.y), u.z) - 0.5;
}
vec2 worley(vec3 p, float t) {
  vec3 i = floor(p), f = fract(p); float d1 = 9.0, d2 = 9.0;
  for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = vec3(float(x), float(y), float(z)), h = hash33(i + c);
    vec3 o = 0.5 + 0.42 * sin(6.2831853 * (h + t * (0.55 + 0.45 * h.yzx)));
    vec3 r = c + o - f; float d = dot(r, r);
    if (d < d1) { d2 = d1; d1 = d; WH = h.z; } else if (d < d2) d2 = d;
  }
  return sqrt(vec2(d1, d2));
}
// generated: below the cloud map's resolution (VIIRS at ~5 km), a partly cloudy texel is drawn as cumulus-like puffs that
// cover that fraction of it - not as a uniform grey veil. Threshold rule: covered where the map's cover exceeds a local
// noise threshold that is close to uniform on 0..1, so the covered fraction stays what the satellite measured.
uniform float uCloudTex;
float cloudThr(vec3 X, float px) {
  vec3 Xw = X + vnoise3(X / 45.0 + 3.1) * 22.0;              // swirled, so the puffs gather in clusters and streets
  float n = 0.0, amp = 0.5, sc = 1.0 / 22.0;
  for (int o = 0; o < 5; o++) { n += amp * smoothstep(0.8, 2.5, 1.0 / (sc * px)) * vnoise3(Xw * sc + float(o) * 17.13).x; amp *= 0.62; sc *= 2.35; }
  return 0.5 + n * 2.4;
}
float cloudDetail(float c, vec3 X, float px, out float core) {
  core = 1.0;
  if (uCloudTex <= 0.0) return c;
  float w = smoothstep(1.3, 0.4, px / uCloudTex);
  if (w <= 0.0 || c <= 0.002 || c >= 0.998) return c;
  float u = cloudThr(X, px), d = smoothstep(u - 0.17, u + 0.17, c);
  core = mix(1.0, 0.8 + 0.2 * smoothstep(-0.1, 0.35, c - u), w);      // puff edges a little greyer (their own shadows)
  return mix(c, d, 0.85 * w);
}
float planckLum(float T) { return dot(texture(uPlanck, vec2((T - 2000.0) / 8000.0, 0.5)).rgb, vec3(0.2126, 0.7152, 0.0722)); }
// visible light as solar observatories show it (SDO/HMI continuum, DKIST): the intensity relative to the quiet centre of
// the disc through an orange colour table (stops in sRGB); the light itself is white (the true-colour view)
uniform int uSunVis;
vec3 solarCT(float I) {
  const float xs[8] = float[8](0.0, 0.15, 0.35, 0.55, 0.75, 0.92, 1.05, 1.2);
  const vec3 cs[8] = vec3[8](vec3(0.0), vec3(45.0, 12.0, 0.0), vec3(125.0, 45.0, 5.0), vec3(195.0, 95.0, 20.0), vec3(235.0, 150.0, 50.0),
                             vec3(252.0, 195.0, 95.0), vec3(255.0, 225.0, 150.0), vec3(255.0, 245.0, 210.0));
  float x = clamp(I, 0.0, 1.2); vec3 c = cs[7];
  for (int i = 0; i < 7; i++) if (x <= xs[i + 1]) { c = mix(cs[i], cs[i + 1], (x - xs[i]) / (xs[i + 1] - xs[i])); break; }
  return pow(c / 255.0, vec3(2.2));
}
uniform float uSunHs;                                      // emission scale height of the channel's plasma (km); 0: a surface
uniform sampler2D uLimb; uniform int uHasLimb; uniform float uLimbR; uniform vec3 uLimbO;   // SDO's view above the limb
float chapman(float x, float mu) { float y = sqrt(0.5 * x) * max(mu, 0.0); return sqrt(2.0 * x) / (y + sqrt(y * y + 1.2732395)); }
vec2 sunUV(vec3 n) {
  float lon = atan(n.y, n.x), lat = asin(clamp(n.z, -1.0, 1.0));
  vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI);
  float s2 = n.z * n.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
  return vec2(fract(uv.x - dl * uMap.y), uv.y);
}
vec3 sunSurface(vec3 Nb, vec3 Nw, vec3 V, vec2 uv, vec2 gx, vec2 gy) {
  float mu = max(dot(Nw, V), 0.0);
  // the photosphere turns faster at the equator than at the poles (Snodgrass & Ulrich 1990, sidereal deg/day); the body
  // frame turns at the Carrington rate (14.1844), so since the maps' reference time each latitude has drifted
  float s2 = Nb.z * Nb.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
  vec2 uvr = vec2(fract(uv.x - dl * uMap.y), uv.y);
  if (uSunMode == 1) {                                     // an SDO channel (AIA EUV/UV): the corona's own light
    vec4 t = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtC, uvr, gx, gy) : vec4(-1.0);
    vec3 I = t.x >= 0.0 ? t.rgb : vec3(0.02, 0.015, 0.01);
    // optically thin plasma above the surface, n^2 falling with height over Hs: looking in at a slant crosses more of it
    // (Chapman's grazing-incidence function), which is why the EUV disc brightens toward the limb
    return uSunE * I * (uSunHs > 0.0 ? chapman(696000.0 / uSunHs, mu) / chapman(696000.0 / uSunHs, 1.0) : 1.0);
  }
  float T = 5772.0 * pow(0.75 * (mu + 2.0 / 3.0), 0.25);  // Eddington-Barbier
  float fw = length(fwidth(Nb));                           // the pixel footprint on the unit sphere
  // ---- today's SDO/HMI flattened continuum (617 nm) as the ratio to the quiet Sun (sunspots), magnetograms (faculae)
  float spot = 1.0, B = 0.0, P = 0.0;
  vec4 c = vec4(-1.0);
  if (uSunFade > 0.0) {
    c = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtD, uvr, gx, gy) : vec4(-1.0);
    if (c.x >= 0.0) spot = mix(1.0, clamp(c.r / 0.8, 0.02, 1.0), uSunFade);
    vec4 m = uVtN.w == 1 ? vtLook(uPtN, uVtN, uAtD, uvr, gx, gy) : vec4(-1.0);
    if (m.x >= 0.0) B += uSunFade * abs(m.r - 0.5) * 2.0 * uMagG;
    // the fine structure of sunspots, below what HMI resolves - GENERATED (labelled on the card), from the physics of
    // spot MHD (Rempel 2012; Priest 2014 ch. 8; Borrero & Ichimoto 2011; SST and DKIST images). HMI's ~1 Mm blur turns
    // a spot into a soft dark blob; the real spot has a sharp outer edge (penumbra, I ~ 0.75-0.85 of the quiet Sun),
    // a sharp inner edge (umbra, I ~ 0.2-0.35), penumbral filaments ~0.2 Mm wide and several Mm long along the nearly
    // horizontal outward field (bright heads at the umbra, dark cores), and umbral dots ~0.3 Mm where convection
    // still pushes between the umbra's strong vertical field. Edges follow the measured spot (where HMI's ratio
    // crosses 0.93 and 0.62), roughened at ~1 Mm.
    float aF = smoothstep(2.0e-3, 3.5e-4, fw) * uSunFade;
    if (c.x >= 0.0 && spot < 0.975 && aF > 0.0) {
      vec3 e1 = cross(vec3(0.0, 0.0, 1.0), Nb); e1 = dot(e1, e1) > 1e-8 ? normalize(e1) : vec3(1.0, 0.0, 0.0); vec3 e2 = cross(Nb, e1);
      float d = 0.0016;                                   // ~1.1 Mm either side
      vec4 sa = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb + e1 * d)), gx, gy), sb = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - e1 * d)), gx, gy);
      vec4 sc = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb + e2 * d)), gx, gy), sd = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - e2 * d)), gx, gy);
      vec3 g = e1 * (sa.r - sb.r) + e2 * (sc.r - sd.r); float gl = length(g);
      float gOK = smoothstep(0.015, 0.06, gl);            // a clear outward direction (not at a pore's centre or a saddle)
      g = gl > 1e-5 ? g / gl : e1;                        // outward: toward the brighter photosphere
      // a penumbra needs an umbra inside it (pores, without one, have none): look ~3 Mm inward
      vec4 si = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - g * 0.0042)), gx, gy);
      float hasU = smoothstep(0.80, 0.68, clamp(si.r / 0.8, 0.02, 1.0)); gOK *= hasU;
      vec3 X = Nb * 1437.0;                               // km / 484 (1 unit ~ 0.48 Mm)
      float cn = spot + 0.035 * vnoise3(X * 1.1).x + 0.02 * vnoise3(X * 3.3 + 5.0).x;
      float Pn = smoothstep(0.945, 0.915, cn);            // inside the penumbra's outer edge
      float Um = smoothstep(0.66, 0.60, cn - 0.03 * vnoise3(X * 2.2 + 11.0).x);
      // filaments: radial streaks around the spot, ~0.25 Mm across and several Mm long, lying along the outward field.
      // Around a spot the outward direction g turns with the angle about the spot's centre, so that angle is read from
      // g itself (filaments then stand square to the umbra's edge, as observed, whatever the spot's shape), and the
      // distance out from the brightness level; they drift outward (the Evershed flow, ~1-2 km/s)
      float th = atan(dot(g, e2), dot(g, e1));
      vec2 cs = vec2(cos(th), sin(th)) * 22.0;             // ~140 filaments around (noise period ~1/22 rad x 2)
      float rr = (0.95 - cn) * 9.0 - uTime / 2400.0;
      float fil = vnoise3(vec3(cs, rr)).x + 0.55 * vnoise3(vec3(cs * 2.1, rr * 1.7) + 7.0).x;
      float core = smoothstep(0.07, 0.0, abs(vnoise3(vec3(cs * 1.5, rr * 0.8) + 3.0).x)) * 0.5;
      float head = smoothstep(0.80, 0.70, cn) * smoothstep(0.62, 0.70, cn);
      float Ipen = mix(0.62, 0.80, hasU) + gOK * (0.30 * fil - 0.12 * core + 0.10 * head * (fil + 0.5));   // pores: darker, plain
      float Iumb = 0.24 + 0.06 * vnoise3(X * 0.7 + 2.0).x;
      vec2 wu = worley(Nb * 2300.0, uTime / 1500.0);     // umbral dots
      Iumb += 0.45 * (1.0 - smoothstep(0.03, 0.17, wu.x)) * step(0.6, WH);
      float Im = mix(mix(1.0, Ipen, Pn), Iumb, Um);
      spot = mix(spot, Im, aF); P = Pn * aF;
    }
  }
  // granulation: convection cells ~1 Mm across (Principles of Heliophysics 9.1), hot rising centres, cool narrow lanes;
  // brightness contrast ~15% at 550 nm at disc centre, weakening toward the limb. The strong field of spots and pores
  // stops it (inside the penumbra), and it shrinks and weakens in plage.
  float aG = smoothstep(0.75, 0.25, fw * 600.0) * (1.0 - P) * smoothstep(0.80, 0.95, spot);
  if (aG > 0.0) {
    // granules ~1-1.4 Mm across, rounded and irregular: the cells' centres wander, and the sampling point is carried by
    // slower, larger flows (mesogranulation), its lanes roughened at ~0.1 Mm
    vec3 p = Nb * 600.0;
    float tt = uTime / 900.0;
    p += 0.65 * vnoise3(p * 0.55 + vec3(0.0, 0.0, tt)) + 0.25 * vnoise3(p * 1.6 + vec3(tt, 3.1, 0.0)) + 0.07 * vnoise3(p * 6.0 - tt);
    vec2 w = worley(p, uTime / 600.0); float hg = WH;
    float r = w.x / max(w.y, 1e-4);                         // 0 at a granule's centre, 1 on the lane between two
    // Temperature at tau = 1 (radiative MHD models such as MURaM; DKIST and SST images): hot rising granules, brightest
    // inside and cooler toward their edges, with fine structure; cool sinking lanes ~0.1-0.2 Mm wide, sharp-edged,
    // widest where three granules meet; a few of the largest granules grow a dark centre before they split
    // ("exploding"); magnetic bright points, ~0.1-0.2 Mm, sit in some lanes. Contrast at 550 nm: ~15% rms.
    float lane = smoothstep(0.83, 0.97, r);
    float fine = vnoise3(p * 4.1 + tt * 3.0).x + 0.5 * vnoise3(p * 9.3 - tt * 2.0).x;
    float gT = 110.0 + 90.0 * (hg - 0.5) - 110.0 * smoothstep(0.25, 0.85, r) + 45.0 * fine;
    gT -= step(0.94, hg) * 160.0 * (1.0 - smoothstep(0.05, 0.4, r));
    float lT = -300.0 - 110.0 * fract(hg * 7.3) - 50.0 * fine;
    vec2 wb = worley(p * 0.7 + vec3(17.0), uTime / 600.0);
    float bp = (1.0 - smoothstep(0.035, 0.09, wb.x)) * lane * step(0.6, WH);
    T += aG * sqrt(mu) * (mix(gT, lT, lane) + 600.0 * bp);
  }
  // the supergranular network (~20-30 Mm): magnetic bright points gather in its lanes; seen as faint faculae toward the limb
  float aS = smoothstep(0.08, 0.02, fw * 25.0);
  if (aS > 0.0) { vec2 w = worley(Nb * 25.0, 0.0); B += aS * 60.0 * (1.0 - smoothstep(0.0, 0.10, w.y - w.x)); }
  // faculae: the hot walls of magnetic flux tubes, seen sideways near the limb (Wilson depression; Yeo et al. 2013)
  float fac = clamp(B / 400.0, 0.0, 1.0) * smoothstep(1.0, 0.25, mu) * (0.4 + 0.6 * smoothstep(0.0, 0.3, mu));
  T += 260.0 * fac;
  // sunspots: the observed intensity ratio at 617 nm read as a cooler layer, I ~ exp(-hc / lambda k T): umbrae ~4000 K
  if (spot < 0.999) T = 1.0 / (1.0 / T - log(spot) / 23320.0);
  if (uSunVis == 1) return uSunL * solarCT(planckLum(T) / planckLum(6104.0));      // 6104 K: the quiet centre (tau = mu = 1)
  return uSunL * texture(uPlanck, vec2((T - 2000.0) / 8000.0, 0.5)).rgb;
}

// ---- detail finer than the mission maps - GENERATED, and labelled so on the page: fresh craters in a power-law size
// distribution (N(>D) ~ D^-2; depth/diameter 0.2, raised rims and ejecta falling as r^-3: Pike 1977, Melosh 1989) and
// regolith roughness, faded in only where the map's texels are larger than the screen's pixels and only below the
// sizes the map itself resolves, so it never overrides what a spacecraft saw
uniform vec4 uDet;            // x: map texel (km), y: kind (0 none, 1 airless rock, 2 Mars, 3 icy, 4 gas giant, 5 cloud deck), z: strength
vec3 craters(vec3 X, float D, float seed, float dens, inout float bright) {
  float cs = 2.6 * D, R = length(X); vec3 q = X / cs, i = floor(q), g = vec3(0.0);
  for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = i + vec3(float(x), float(y), float(z)), h = hashm(c + seed);
    if (h.z > 0.5 * dens) continue;
    vec3 cp = normalize((c + 0.1 + 0.8 * h) * cs) * R;     // the crater's centre, on the surface
    float Rc = 0.5 * D * (0.55 + 0.45 * h.x); vec3 v = X - cp; float r = length(v), rr = r / Rc;
    if (rr > 3.0 || r < 1e-6) continue;
    float age = fract(h.y * 7.31), soft = mix(0.35, 1.0, age);   // older craters are shallower, their rims worn
    float depth = 0.2 * 2.0 * Rc * soft, rim = 0.036 * 2.0 * Rc * soft;
    float dh = rr < 1.0 ? 2.0 * depth * rr / Rc : -3.0 * rim * pow(rr, -4.0) / Rc;
    dh += rim * -2.0 * (rr - 1.0) / 0.0225 * exp(-(rr - 1.0) * (rr - 1.0) / 0.0225) / Rc;   // the raised rim
    g += dh * v / r;
    if (age > 0.85 && rr < 1.6) bright += 0.10 * (1.0 - smoothstep(0.0, 1.6, rr)) * (age - 0.85) / 0.15;   // fresh: brighter ejecta
  }
  return g;
}
vec3 bumps(vec3 X, float s) {                              // gradient of a smooth noise height field (slopes ~0.1)
  float e = 0.35 * s; vec3 a = X / s;
  float h0 = vnoise3(a).x, hx = vnoise3(a + vec3(0.35, 0.0, 0.0)).x, hy = vnoise3(a + vec3(0.0, 0.35, 0.0)).x, hz = vnoise3(a + vec3(0.0, 0.0, 0.35)).x;
  return vec3(hx - h0, hy - h0, hz - h0) / e * s * 0.35;
}
// ---- giant planets: cloud structure finer than the map - GENERATED, carried by the measured flow. Between the jets the
// clouds are drawn out into east-west streaks and curled into eddies (shear ~1e-5 /s: Voyager, Cassini, Juno); round a
// long-lived vortex (Jupiter's Great Red Spot, uVort: centre and size measured on the map) the streaks run with the
// anticyclonic flow and spiral slowly in, calm at its core and fastest in the collar (~150 m/s: Simon et al. 2018).
// Returns a shift of the map lookup (uv) - which draws the map's own colours out into filaments - and a brightness change.
uniform vec4 uVort; uniform vec2 uGasA;
uniform vec4 uWind4[23]; uniform float uWindT;   // zonal wind (m/s) every 2 deg of latitude from -90; seconds the bands have been carried
float zonalWind(float latDeg) { float fi = clamp((latDeg + 90.0) / 2.0, 0.0, 90.0); int i = int(floor(fi)); int j = min(i + 1, 90); return mix(uWind4[i / 4][i % 4], uWind4[j / 4][j % 4], fi - float(i)); }      // uGasA.x: strength (Jupiter 1, Saturn ~0.5); y: streak elongation
float ridge(float n) { return 1.0 - abs(2.0 * n); }       // 0..1, sharp crests where the noise crosses zero
// turbulent mixing folds the clouds into thin interleaved filaments of different colours (Juno, Cassini ISS): the
// lookup is shifted across the flow by a softened sawtooth of a flow-aligned noise, so each filament carries the colour
// of a neighbouring band and its edges stay sharp however close the camera comes
float saw(float n) { float f = fract(n) - 0.5; return f * smoothstep(0.5, 0.40, abs(f)) / 0.45; }
vec3 gasDetail(vec3 X, vec2 uv, float lat, float px, float tex) {
  float R = length(X), cl = max(cos(lat), 0.02);
  float kmU = 2.0 * PI * R * cl, kmV = PI * R;
  // the vortex frame: km east and north of its centre, scaled by its semi-axes
  float du = uv.x - uVort.x; du -= floor(du + 0.5);
  vec2 dkm = vec2(du * kmU * uMap.y, -(uv.y - uVort.y) * kmV);
  vec2 e = uVort.z > 0.0 ? dkm / uVort.zw : vec2(9.0);
  float rho = length(e), wv = 1.0 - smoothstep(1.15, 1.7, rho);
  float th = atan(e.y, e.x) + 3.6 * rho;                   // streaks spiral in
  float am = 0.5 * (uVort.z + uVort.w);
  vec2 rad = rho > 1e-3 ? normalize(e / uVort.zw) : vec2(1.0, 0.0), tan2 = vec2(-rad.y, rad.x);
  vec2 shift = vec2(0.0); float br = 0.0, norm = 0.0, tw = uTime / 7200.0;
  for (int o = 0; o < 8; o++) {
    float sc = 3.0 * tex * exp2(-float(o));
    float w = smoothstep(1.3, 3.0, sc / px); if (w <= 0.0) break;
    float a = exp2(-float(o) * 0.6);
    // zonal: x, y as they are (east-west), the latitude arc stretched (north-south fine), curled by a slower warp
    vec3 Z = vec3(X.x, X.y, lat * R * uGasA.y) / sc;
    Z += 1.2 * vnoise3(Z * 0.3 + vec3(float(o) * 3.1, tw, 0.0)) + 0.35 * vnoise3(Z * 0.9 + 5.0);
    vec3 nz = vnoise3(Z + float(o) * 7.7);
    vec2 sz = vec2(0.3 * nz.z, saw(nz.x * 2.2));
    float bz = 0.55 * (ridge(nz.y * 1.6) - 0.55) + 0.45 * nz.z;
    float bv = 0.0; vec2 sv = vec2(0.0);
    if (wv > 0.0) {                                      // round the vortex: slow along the flow, fast across it
      vec3 Vp = vec3(cos(th), sin(th), 0.0) * (rho * am / (2.6 * sc)) + vec3(0.0, 0.0, rho * am / sc);
      Vp += 1.3 * vnoise3(Vp * 0.3 + 11.0) + 0.45 * vnoise3(Vp * 1.1 + 2.0);
      vec3 nv = vnoise3(Vp + float(o) * 5.3);
      sv = rad * saw(nv.x * 2.2) + tan2 * 0.6 * nv.z;
      bv = (0.55 * (ridge(nv.y * 1.6) - 0.55) + 0.45 * nv.z) * mix(0.4, 1.0, smoothstep(0.15, 0.7, rho));   // a calmer core
      vec2 cw = worley(X / (0.9 * sc) + float(o) * 3.3, 0.0);             // small convective puffs (Juno)
      bv += 0.35 * (smoothstep(0.55, 0.15, cw.x) - 0.3) * smoothstep(0.3, 0.9, rho);
    }
    shift += w * a * sc * mix(sz, sv, wv);
    br += w * a * mix(bz, bv, wv); norm += a;
  }
  float f = smoothstep(1.4, 3.0, tex / px) * uGasA.x;
  shift *= 1.1 * f / sqrt(max(norm, 1.0));
  return vec3(shift.x * uMap.y / kmU, -shift.y / kmV, 0.75 * f * br / sqrt(max(norm, 1.0)));
}
// perturbs the body-frame normal Nb (and the brightness) at body-fixed point X (km); px: the pixel's footprint (km)
vec3 surfaceDetail(vec3 X, vec3 Nb, float px, float dens, inout float bright) {
  int kind = int(uDet.y + 0.5); if (kind == 0 || kind == 4 || kind == 5 || uDet.x <= 0.0) return Nb;
  float tex = uDet.x; if (tex < 1.6 * px) return Nb;       // the map is already as sharp as the screen
  vec3 g = vec3(0.0);
  float crat = kind == 2 ? 0.45 : kind == 3 ? 0.8 : 1.0;   // Mars: fewer, eroded craters; icy moons: softer
  for (int o = 0; o < 6; o++) {
    float D = 3.0 * tex * exp2(-float(o));
    float w = smoothstep(2.0, 5.0, D / px); if (w <= 0.0) break;
    g += w * crat * craters(X, D, float(o) * 17.0, dens, bright);
  }
  for (int o = 0; o < 3; o++) {
    float sc = tex * exp2(-float(o) * 1.3);
    float w = smoothstep(1.5, 4.0, sc / px); if (w <= 0.0) break;
    g += w * (kind == 2 ? 1.6 : 1.0) * bumps(X, sc);
    bright += w * 0.04 * vnoise3(X / sc + 9.0).x;
  }
  g -= Nb * dot(g, Nb);                                    // keep the slope tangent to the surface
  return normalize(Nb - g * uDet.z);
}

void main() {
  vec3 rd = normalize(vW);
  // ray -> ellipsoid in the body frame, scaled to a unit sphere
  mat3 Mt = transpose(uM);
  vec3 ob = Mt * (-uC) / uRad, db = Mt * rd / uRad;
  float a = dot(db, db), b = dot(ob, db);
  vec3 pm = ob - db * (b / a); float h2 = 1.0 - dot(pm, pm);
  float tHit = -1.0;
  if (h2 >= 0.0) { float th = sqrt(h2 / a), tm = -b / a; tHit = tm - th; if (tHit < 0.0) tHit = tm + th < 0.0 ? -1.0 : -2.0; }
  vec3 V = -rd, L = normalize(uSun - uC);
  vec3 col = vec3(0.0); float alpha = 1.0; float depthT = -1.0;
  if (tHit > 0.0) {
    vec3 P = rd * tHit, Pb = ob + db * tHit, X = Pb * uRad;
    vec3 Nb = normalize(Pb / uRad), Nw = normalize(uM * Nb);
    L = normalize(uSun - P);
    float lat = asin(clamp(X.z / length(X), -1.0, 1.0)), lon = atan(X.y, X.x);
    vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI);
    depthT = tHit;
    // texture-space derivatives that do not jump at the date line
    vec2 gx = dFdx(uv), gy = dFdy(uv);
    { vec2 u2 = vec2(fract(uv.x + 0.5), uv.y), gx2 = dFdx(u2), gy2 = dFdy(u2); if (dot(gx2, gx2) + dot(gy2, gy2) < dot(gx, gx) + dot(gy, gy)) { gx = gx2; gy = gy2; } }
    if (uPhoto == 6) { col = sunSurface(Nb, Nw, V, uv, gx, gy); alpha = 0.0; }
    else {
      vec3 alb = uColF; float waterA = -1.0; bool got = false;      // uColF: the map's mean colour while its tiles load
      vec2 uvA = uv;
      float gB = 0.0;
      vec3 Xw = X;
      // the bands move: each latitude carried east or west by its measured zonal wind (System III) for uWindT seconds -
      // the jets slide past each other and shear what lies between them. The Great Red Spot keeps its own place (its
      // drift is in the map's longitudes), the flow passing round it
      if (uWindT != 0.0 && uDet.y > 3.5 && uDet.y < 4.5) {
        float R = length(X), cl = max(cos(lat), 0.05), vm = 0.0;
        if (uVort.z > 0.0) { float du = uv.x - uVort.x; du -= floor(du + 0.5); vec2 e = vec2(du * 2.0 * PI * R * cl * uMap.y, -(uv.y - uVort.y) * PI * R) / uVort.zw; vm = 1.0 - smoothstep(1.05, 1.5, length(e)); }
        float dl = zonalWind(lat * 57.29578) * uWindT / 1000.0 / (R * cl) * (1.0 - vm);   // radians east
        uvA.x = fract(uvA.x - uMap.y * dl / (2.0 * PI));
        float c = cos(dl), s = sin(dl); Xw = vec3(c * X.x + s * X.y, -s * X.x + c * X.y, X.z);
      }
      if (uDet.y > 3.5 && uDet.y < 4.5 && uDet.x > 0.0) {   // generated: cloud structure finer than the map (gasDetail)
        float px = length(fwidth(X));
        if (uDet.x > 1.4 * px) { vec3 gd = gasDetail(Xw, uv, lat, px, uDet.x); uvA += gd.xy; gB = gd.z; gx *= 0.5; gy *= 0.5; }
      }
      if (uVtA.w == 1) { vec4 t = vtLook(uPtA, uVtA, uAtC, uvA, gx, gy); if (t.x >= 0.0) { alb = (uGray == 1 ? t.rrr : t.rgb) * uCol; got = true; if (uWaterA == 1) waterA = t.a; else if (uWaterA == 2) waterA = clamp(2.0 - 2.0 * t.a, 0.0, 1.0); } }
      if (!got && uHasTex == 1) { vec3 t = texLook(uTex, uv); alb = (uGray == 1 ? t.rrr : t) * uCol; }
      alb *= 1.0 + gB;
      if (uDet.y > 4.5) {                                  // generated: the faint texture of a cloud deck (contrast ~2% in visible light)
        float px = length(fwidth(X)), v = 0.0, amp = 0.0;
        for (int o = 0; o < 5; o++) {
          float sc = 400.0 * exp2(-float(o) * 1.6), w = smoothstep(1.5, 4.0, sc / px);
          v += w * vnoise3(X / sc * vec3(0.45, 0.45, 1.6) + float(o) * 3.7).x * exp2(-float(o) * 0.35); amp += w;
        }
        // convection cells where the Sun is overhead (Venus Express VMC, Titov et al. 2012)
        float sub = smoothstep(0.55, 0.9, dot(Nw, normalize(uSun - P)));
        if (sub > 0.0 && px < 8.0) { vec2 w = worley(X / 28.0, 0.0); v += sub * smoothstep(8.0, 2.0, px) * (smoothstep(0.0, 0.25, w.y - w.x) - 0.6) * 0.8; }
        alb *= 1.0 + 0.035 * v;
      }
      // relief from the elevation model: tangent-space normal map (east, north, up)
      vec3 N = Nw;
      if (uHasNrm == 1 || uVtN.w == 1) {
        vec4 tn = uVtN.w == 1 ? vtLook(uPtN, uVtN, uAtD, uv, gx, gy) : vec4(-1.0);
        vec3 nt = (tn.x >= 0.0 ? tn.rgb : uHasNrm == 1 ? texLook(uNrm, uv) : vec3(0.5, 0.5, 1.0)) * 2.0 - 1.0; nt.xy *= uNrmS;
        vec3 zb = vec3(uM[2]); vec3 east = normalize(cross(zb, Nw)); if (length(cross(zb, Nw)) < 1e-4) east = normalize(uM * vec3(0.0, 1.0, 0.0));
        vec3 north = cross(Nw, east); N = normalize(east * nt.x + north * nt.y + Nw * max(nt.z, 0.05));
      }
      if (uDet.y > 0.5 && uDet.y < 3.5) {                  // generated detail below the map's resolution (see uDet)
        // dark plains (lunar maria, young lava) carry fewer craters than bright old highlands
        float px = length(fwidth(X)), br = 0.0, rel = dot(alb, vec3(0.2126, 0.7152, 0.0722)) / max(uDet.w, 1e-3);
        vec3 Nd = surfaceDetail(X, Nb, px, mix(0.35, 1.0, smoothstep(0.55, 1.15, rel)), br);
        if (Nd != Nb) { vec3 dn = uM * Nd - Nw; N = normalize(N + dn); alb *= 1.0 + br; }
      }
      float mu0 = dot(N, L), mu = max(dot(N, V), 0.0), mu0g = dot(Nw, L), ph = acos(clamp(dot(L, V), -1.0, 1.0));
      float cl5 = 0.0;                                     // Earth's cloud cover here (for the city lights)
      vec3 shv = eclipse(P) * ringShadow(P, L) * smoothstep(-0.02, 0.06, mu0g);
      vec3 Ev = uE * shv; float E = uE * shv.r;
      vec3 rad = vec3(0.0);
      float m0 = max(mu0, 0.0);
      // light from the parent planet on the night side (earthshine on the Moon, Jupiter-light on Io, Saturn-light on its moons)
      vec3 Lps = normalize(uPS - P); float mps = max(dot(N, Lps), 0.0) * smoothstep(-0.05, 0.05, dot(Nw, Lps));
      vec3 psh = uPSC * (uPSE * mps / PI);
      if (uPhoto == 0 || uPhoto == 1) {                    // Lunar-Lambert (McEwen 1991) with an opposition surge
        float Lp = uPhoto == 0 ? lunarL(ph) : 0.35; float h = uPhoto == 0 ? 0.06 : 0.10, B0 = uPhoto == 0 ? 0.45 : 0.25;
        float surge = 1.0 + B0 / (1.0 + tan(ph * 0.5) / h);
        float IF = (Lp * 2.0 * m0 / (m0 + mu + 1e-4) + (1.0 - Lp) * m0) * surge;
        rad = alb * uAlb * (IF * Ev / PI + psh);
      } else if (uPhoto == 2 || uPhoto == 3 || uPhoto == 4) {  // Minnaert (giant planets, cloud decks, Titan's haze)
        float IF = pow(m0, uK) * pow(max(mu, 1e-3), uK - 1.0);
        // on the night side and near the terminator, the rings' own light (ringshine), a few per cent of sunlight
        float rs = mu0g < 0.25 ? ringShine(P, N, L) * uE * (1.0 - smoothstep(0.0, 0.25, mu0g)) : 0.0;
        rad = alb * uAlb * (IF * Ev / PI + psh + rs * vec3(0.98, 0.92, 0.84) / PI);
      } else if (uPhoto == 5) {                            // Earth: land, oceans with sun glint, clouds, city lights
        float water = waterA >= 0.0 ? waterA : uHasSpec == 1 ? texLook(uSpec, uv).r : 0.0;
        vec3 surf = alb * uAlb * m0 * E / PI;
        vec3 H = normalize(L + V); float nh = max(dot(Nw, H), 0.0), nv = max(dot(Nw, V), 1e-3), nl = max(dot(Nw, L), 0.0);
        float r2 = 0.13 * 0.13, a2 = r2 * r2, dd = nh * nh * (a2 - 1.0) + 1.0, D = a2 / (PI * dd * dd);
        float F = 0.02 + 0.98 * pow(1.0 - max(dot(H, V), 0.0), 5.0), G = 1.0 / (1.0 + sqrt(1.0 + a2 * (1.0 - nv * nv) / (nv * nv)));
        surf += water * vec3(D * F * G / (4.0 * nv) * E * smoothstep(0.0, 0.05, nl));
        float cl = 0.0;
        if (uHasCloud == 1 || uVtC.w == 1) {
          float pxk = length(fwidth(X)), core, core2;
          cl = cloudDetail(cloudAt(uv, gx, gy), X, pxk, core);
          // the shadow a cloud casts on the ground (clouds ~8 km high), shifted along the sun direction
          vec3 Lb = Mt * L; vec2 sh2 = vec2(-Lb.y, Lb.z) * 0.0013 / max(mu0g, 0.15);
          vec3 Xs = X + (Lb - Nb * dot(Lb, Nb)) * (8.0 / max(mu0g, 0.15));
          float cs = cloudDetail(cloudAt(uv + vec2(sh2.x / max(cos(lat), 0.05) / (2.0 * PI), -sh2.y / PI), gx, gy), Xs, pxk, core2);
          surf *= 1.0 - 0.75 * cs;
          vec3 cloudRad = vec3(0.92) * core * (0.6 * m0 + 0.4 * m0 * 2.0 / (m0 + mu + 1e-3) * 0.5) * E / PI * 1.15;
          surf = mix(surf, cloudRad, cl);
        }
        cl5 = cl;
        rad = surf;
      }
      // sunlight that reaches the ground through the atmosphere (reddened at the terminator)
      if (uAtm == 1) { vec3 pg = P - uC; float rg = max(length(pg), uA0.x);
        rad *= uHasLUT == 1 ? trLUT(rg, max(dot(pg, L) / length(pg), 0.0)) : exp(-extinct(sunDepth(pg, L))); }
      // city lights (VIIRS Black Marble) on the night side: emitted at the ground, so not dimmed by the sunlight's path
      // (the view path's own extinction is applied with the rest below); clouds over a city scatter most of its light
      if (uPhoto == 5 && (uHasNight == 1 || uVtL.w == 1)) {
        float dark = 1.0 - smoothstep(-0.12, 0.02, mu0g);
        if (dark > 0.0) rad += nightAt(uv, gx, gy) * uNightS * dark * (1.0 - 0.85 * cl5);
      }
      col = rad; alpha = 0.0;
    }
  }
  // the Sun in an EUV channel: the corona past the limb (both halves of the line of sight, so twice the limb's column)
  if (uPhoto == 6 && uSunMode == 1 && uSunHs > 0.0 && tHit <= 0.0) {
    float a2 = dot(db, db), tm = -dot(ob, db) / a2; vec3 pc = ob + db * tm; float bR = length(pc);
    float Hr = uSunHs / 696000.0;
    // SDO's own image of the corona above the limb, where the Sun is seen from within ~12-30 deg of the direction SDO saw
    // it from (in the Sun's turning frame: it fades as the Sun turns away, ~13 deg a day)
    vec3 oc = normalize(ob);
    float wv = uHasLimb == 1 ? smoothstep(0.866, 0.978, dot(oc, uLimbO)) : 0.0;
    if (tm <= 0.0 || bR > max(1.0 + 12.0 * Hr, wv > 0.0 ? uLimbR : 1.0)) discard;
    vec3 Nf = pc / bR; float latf = asin(clamp(Nf.z, -1.0, 1.0)), lonf = atan(Nf.y, Nf.x);
    vec2 uvf = vec2(fract(uMap.y * (lonf * 57.29578 - uMap.x) / 360.0), 0.5 - latf / PI);
    float s2 = Nf.z * Nf.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
    uvf.x = fract(uvf.x - dl * uMap.y);
    vec2 g1 = dFdx(uvf), g2 = dFdy(uvf);
    vec4 t = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtC, uvf, g1, g2) : vec4(-1.0);
    vec3 I = t.x >= 0.0 ? t.rgb : vec3(0.0);
    float x = 1.0 / Hr, col1 = sqrt(2.0 * PI * bR * x) * exp(-(bR - 1.0) * x);
    vec3 Ic = uSunE * I * col1 / chapman(x, 1.0);
    if (wv > 0.0 && bR < uLimbR) {
      // position angle from solar north toward east, as on SDO's images (north up, east left), and height above the limb
      vec3 q = pc / bR, Np = vec3(0.0, 0.0, 1.0) - oc * oc.z; Np = dot(Np, Np) > 1e-8 ? normalize(Np) : vec3(1.0, 0.0, 0.0);
      vec3 Wp = cross(Np, oc);
      float pa = atan(-dot(q, Wp), dot(q, Np)) / (2.0 * PI);
      vec2 uvL = vec2(fract(pa), clamp((bR - 1.0) / (uLimbR - 1.0), 0.0, 1.0)), u2 = vec2(fract(pa + 0.5), uvL.y);
      vec2 g1 = dFdx(uvL), g2 = dFdy(uvL), h1 = dFdx(u2), h2 = dFdy(u2);
      if (dot(h1, h1) + dot(h2, h2) < dot(g1, g1) + dot(g2, g2)) { g1 = h1; g2 = h2; }
      vec3 Io = uSunE * textureGrad(uLimb, uvL, g1, g2).rgb;
      Ic = mix(Ic, Io, wv * (1.0 - smoothstep(uLimbR - 0.03, uLimbR, bR)));
    }
    o = vec4(min(Ic * uPre, vec3(6.0e4)), 1.0); gl_FragDepth = 1.0; return;
  }
  // atmosphere along the view ray (also outside the disc: the limb glow)
  if (uAtm == 1 && tHit != -2.0) {
    vec3 ro = -uC; vec2 ta = raySphere(ro, rd, uA0.y);
    if (ta.y > 0.0) {
      float t0 = max(ta.x, 0.0), t1 = ta.y; if (tHit > 0.0) t1 = min(t1, tHit);
      if (t1 > t0) { vec3 T; vec3 S = scatter(ro, rd, t0, t1, L, T) * uE * uAtmS;
        if (tHit > 0.0) col = col * T + S; else { col = S; alpha = dot(T, vec3(0.3333)); depthT = -1.0; } }
      else if (tHit <= 0.0) discard;
    } else if (tHit <= 0.0) discard;
  } else if (tHit <= 0.0) discard;
  o = vec4(min(col * uPre, vec3(6.0e4)), alpha);
  gl_FragDepth = depthT > 0.0 ? logDepth(depthT) : 1.0;
}`;

// ---- planetary rings: radial optical-depth profile, single scattering on the lit and unlit faces, the planet's shadow
const VS_RING = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec2 aP;
uniform vec3 uC; uniform vec3 uE1; uniform vec3 uE2; uniform float uRout;
uniform int uFull; uniform vec3 uCR, uCU, uCF; uniform vec2 uTan;   // close to the ring plane: a full-screen pass, rays cut the plane
out vec3 vW;
void main() {
  if (uFull == 1) { vW = uCF + uCR * aP.x * uTan.x + uCU * aP.y * uTan.y; gl_Position = vec4(aP, 0.0, 1.0); return; }
  vW = uC + (uE1 * aP.x + uE2 * aP.y) * uRout; gl_Position = project(vW);
}`;
const FS_RING = GLSL_HEAD + `
in vec3 vW; out vec4 o;
uniform vec3 uC; uniform vec3 uN; uniform vec2 uR; uniform sampler2D uTau; uniform sampler2D uRCol;
uniform vec3 uSun; uniform float uE; uniform mat3 uM; uniform vec3 uRad; uniform float uOpac; uniform float uPre;
uniform sampler2D uTauHi; uniform int uHasHi;   // ~1 km profile and its averages: rows 0-15 65536 samples, 16-23 32768, 24-27 16384, 28-29 8192
uniform vec2 uNear;                              // the particle field is drawn one by one inside uNear.x..y km of the camera (0: off)
uniform float uTime; uniform vec2 uSpk;          // time (s); spokes: strength, and Saturn's magnetic-field rotation phase
uniform int uFull;
float hg(float g, float c) { return (1.0 - g * g) / pow(max(1e-4, 1.0 + g * g - 2.0 * g * c), 1.5); }
float tauLv(float x, int L) {
  int n = 65536 >> L, row0 = L == 0 ? 0 : L == 1 ? 16 : L == 2 ? 24 : 28;
  float fi = clamp(x * float(n) - 0.5, 0.0, float(n - 1)); int i0 = int(fi), i1 = min(i0 + 1, n - 1);
  float a = texelFetch(uTauHi, ivec2(i0 & 4095, row0 + (i0 >> 12)), 0).r, b = texelFetch(uTauHi, ivec2(i1 & 4095, row0 + (i1 >> 12)), 0).r;
  return mix(a, b, fi - float(i0));
}
// optical depth at x (0..1 across the rings) for a pixel spanning g: the 4096-sample profile and its mip levels when a
// pixel covers more than ~18 km, the 1-km profile (or its averages) when it covers less
float tauAt(float x, float g) {
  float lo = textureGrad(uTau, vec2(clamp(x, 0.0, 1.0), 0.5), vec2(g, 0.0), vec2(0.0)).r;
  if (uHasHi == 0) return lo;
  float L = log2(max(g * 65536.0, 1e-3));
  if (L >= 4.0) return lo;
  float Lc = max(L, 0.0); int l0 = int(floor(Lc)); float f = Lc - float(l0);
  float t0 = tauLv(x, l0), t1 = l0 + 1 >= 4 ? lo : tauLv(x, l0 + 1);
  return mix(t0, t1, f);
}
vec3 rhash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
float rnoise(vec3 p) {
  vec3 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(rhash(i).x, rhash(i + vec3(1, 0, 0)).x, u.x), mix(rhash(i + vec3(0, 1, 0)).x, rhash(i + vec3(1, 1, 0)).x, u.x), u.y),
             mix(mix(rhash(i + vec3(0, 0, 1)).x, rhash(i + vec3(1, 0, 1)).x, u.x), mix(rhash(i + vec3(0, 1, 1)).x, rhash(i + vec3(1, 1, 1)).x, u.x), u.y), u.z);
}
void main() {
  vec3 Q = vW;
  // (a huge quad seen from just above it loses its near part to the rasterizer's precision: there, each pixel's ray is cut
  // with the plane instead)
  if (uFull == 1) { vec3 rd = normalize(vW); float dn = dot(rd, uN), t = abs(dn) > 1e-9 ? dot(uC, uN) / dn : -1.0; Q = rd * max(t, 0.0); if (t <= 0.0) Q = rd * 1e12; }
  vec3 rel = Q - uC; float r = length(rel);
  float x = (r - uR.x) / (uR.y - uR.x), g = max(abs(dFdx(x)), abs(dFdy(x)));   // radial footprint of the pixel
  if (x < -g || x > 1.0 + g) discard;
  vec2 tc = vec2(clamp(x, 0.0, 1.0), 0.5);
  float edge = smoothstep(-g, g, x) * (1.0 - smoothstep(1.0 - g, 1.0 + g, x));
  float tau = tauAt(x, g) * uOpac * edge; vec4 rc = textureGrad(uRCol, tc, vec2(g, 0.0), vec2(0.0));
  vec3 V = -normalize(Q), L = normalize(uSun - Q);
  // ring-plane directions here: outward and prograde (the rings turn counterclockwise seen from the north)
  vec3 er = normalize(rel - uN * dot(rel, uN)), ep = cross(uN, er);
  // self-gravity wakes (A ring and outer B ring): ~60 m clumps canted ~21 deg from the orbital direction; looking along
  // them, the eye sees through the gaps between them - the rings' azimuthal brightness asymmetry (Colwell et al. 2006,
  // Hedman et al. 2007). Here as their averaged effect on the optical depth along the line of sight
  float rk = r;
  float wk = 0.32 * smoothstep(122300.0, 123500.0, rk) * (1.0 - smoothstep(133000.0, 136700.0, rk)) + 0.16 * smoothstep(108000.0, 112000.0, rk) * (1.0 - smoothstep(116500.0, 117500.0, rk));
  if (wk > 0.0) {
    vec3 wa = normalize(ep * 0.934 - er * 0.358), Vp = V - uN * dot(V, uN);
    float lv = length(Vp);
    if (lv > 1e-4) { float c = dot(Vp / lv, wa); tau *= 1.0 + wk * (1.0 - 2.0 * c * c) * (1.0 - abs(dot(V, uN))); }
  }
  // near the camera the particles themselves are drawn (05f_ringp.js): the averaged sheet gives way to them
  if (uNear.y > 0.0) tau *= smoothstep(uNear.x, uNear.y, length(Q));
  float mu = abs(dot(uN, V)), mu0 = abs(dot(uN, L));
  bool lit = dot(uN, V) * dot(uN, L) > 0.0;
  float c = dot(L, V);                                       // cos of the scattering angle from the sun to the eye = -cos(phase)
  float ph = acos(clamp(c, -1.0, 1.0));
  // ring particles: big icy blocks scatter backwards; fine dust (rc.a) forwards
  float P = mix(1.0 + 1.2 * exp(-ph / 0.5), 6.0 * hg(0.75, -c), rc.a);
  // spokes in the B ring (seasonal: near equinox, 2025): radial smudges of charged dust that turn with Saturn's magnetic
  // field (10.56 h) and shear out; dark in back-scattered light, bright looking toward the Sun - GENERATED (their
  // places are not known); strongest on the morning side, where they form
  if (uSpk.x > 0.0 && rk > 99000.0 && rk < 118000.0) {
    float ang = atan(dot(er, cross(uN, vec3(1.0, 0.0, 0.0))), dot(er, vec3(1.0, 0.0, 0.0) - uN * uN.x));
    float pm = ang - uSpk.y + (rk - 108000.0) * 2.2e-6 * (1.0 - 0.0);
    float sp = rnoise(vec3(cos(pm) * 9.0, sin(pm) * 9.0, rk / 9000.0)) * rnoise(vec3(cos(pm) * 31.0, sin(pm) * 31.0, rk / 2500.0 + 5.0));
    sp = smoothstep(0.30, 0.55, sp) * smoothstep(99000.0, 104000.0, rk) * (1.0 - smoothstep(114000.0, 118000.0, rk));
    vec3 Ls = normalize(uSun - uC); float lt = dot(er, normalize(Ls - uN * dot(Ls, uN)));                 // 1 at noon
    float dawn = dot(cross(uN, er), normalize(Ls - uN * dot(Ls, uN)));    // > 0 on the morning side
    sp *= uSpk.x * smoothstep(-0.3, 0.6, dawn) * smoothstep(-0.9, -0.2, lt + 0.4);
    P = P * (1.0 - 0.35 * sp) + 3.0 * sp * hg(0.6, -c);
  }
  float w0 = 0.55;
  mu = max(mu, 1e-3); mu0 = max(mu0, 1e-3);
  float IF;
  // the lit face: a clumpy layer (wakes and their gaps, Colwell et al. 2006), not a uniform one - the denser part covers more
  // of the ring where the optical depth is higher, so the brightness keeps following it even when the Sun is low (a
  // uniform layer would saturate and show no structure)
  if (lit) {
    float fd = clamp(0.5 + 0.28 * log(max(tau, 1e-4) / 0.6), 0.15, 0.92), td = tau / max(fd, 0.15) * 0.85, tt = tau * 0.15;
    float sm = 1.0 / mu0 + 1.0 / mu;
    IF = w0 * P / 4.0 * mu0 / (mu0 + mu) * (fd * (1.0 - exp(-td * sm)) + (1.0 - fd) * (1.0 - exp(-tt * sm)));
  }
  else IF = abs(mu - mu0) < 1e-3 ? w0 * P / 4.0 * tau / mu * exp(-tau / mu) : w0 * P / 4.0 * mu0 / (mu - mu0) * (exp(-tau / mu) - exp(-tau / mu0));
  // the planet's shadow on the rings (an ellipsoid between the point and the Sun)
  mat3 Mt = transpose(uM); vec3 ob = Mt * (Q - uC) / uRad, db = Mt * L / uRad;
  float aa = dot(db, db), bb = dot(ob, db); vec3 pm = ob - db * (bb / aa);
  float shadow = (bb < 0.0 && dot(pm, pm) < 1.0) ? smoothstep(0.97, 1.0, sqrt(dot(pm, pm))) : 1.0;
  vec3 col = rc.rgb * max(IF, 0.0) * uE * shadow / PI;
  float T = exp(-tau / mu);
  o = vec4(min(col * uPre, vec3(6.0e4)), T);
  gl_FragDepth = logDepth(length(Q));
}`;

// ---- points: stars (at infinity), and distant bodies too small to resolve
const VS_STAR = GLSL_HEAD + `
layout(location = 0) in vec3 aD; layout(location = 1) in vec2 aMC;
uniform mat4 uVPr; uniform float uPxSr; uniform float uGain; uniform sampler2D uBB; uniform float uMagLim;
out vec3 vC; out float vS;
void main() {
  if (aMC.x > uMagLim) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  vec4 p = uVPr * vec4(aD, 0.0); p.z = p.w * 0.9999999;
  float E = pow(10.0, -0.4 * (aMC.x + 26.74));             // irradiance relative to the Sun's at 1 AU
  float T = 4600.0 * (1.0 / (0.92 * aMC.y + 1.7) + 1.0 / (0.92 * aMC.y + 0.62));
  vec3 c = texture(uBB, vec2((log(T / 2000.0) / log(20.0) * 255.0 + 0.5) / 256.0, 0.5)).rgb;
  vC = c * E / uPxSr * uGain; vS = 0.7;
  gl_PointSize = 7.0; gl_Position = p;
}`;
const FS_POINT = `#version 300 es
precision highp float; in vec3 vC; in float vS; out vec4 o;
void main() { vec2 d = gl_PointCoord - 0.5; float r2 = dot(d, d) * 49.0; float w = exp(-0.5 * r2 / (vS * vS)) / (2.0 * 3.14159265 * vS * vS); o = vec4(min(vC * w, vec3(6.0e4)), 1.0); }`;
const VS_DOT = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aW; layout(location = 1) in vec3 aC;
uniform float uSize;
out vec3 vC; out float vS;
void main() { vC = aC; vS = 0.7; gl_PointSize = uSize; gl_Position = project(aW); }`;

// ---- the sky behind everything: the Milky Way (an all-sky map in Galactic coordinates) and the solar corona
const FS_SKY = GLSL_HEAD + `
in vec2 vUV; out vec4 o;
uniform vec3 uR; uniform vec3 uU; uniform vec3 uF; uniform vec2 uTan; uniform sampler2D uMW; uniform mat3 uGal; uniform float uMWG; uniform int uHasMW;
uniform vec3 uSunDir; uniform float uSunD; uniform float uCorL; uniform float uPre;
uniform sampler2D uCorS; uniform int uHasCorS; uniform mat3 uSunMt; uniform float uOcc;
// the corona's 3D shape from the day's magnetic model: angular distance (rad) from the current sheet at the source surface
float corS(vec3 b) {
  float lat = asin(clamp(b.z, -1.0, 1.0)), lon = atan(b.y, b.x);
  return texture(uCorS, vec2(fract(lon / (2.0 * PI) + 0.5), 0.5 - lat / PI)).r * 1.2;
}
float hsh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float plumes(vec3 b) {                                       // fine radial rays in the coronal holes
  vec2 q = vec2(atan(b.y, b.x) * 40.0, asin(clamp(b.z, -1.0, 1.0)) * 40.0); vec2 i = floor(q), f = fract(q); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 n = vUV * 2.0 - 1.0; vec3 d = normalize(uF + uR * n.x * uTan.x + uU * n.y * uTan.y);
  vec3 c = vec3(0.0);
  if (uHasMW == 1) {
    vec3 g = uGal * d; float l = atan(g.y, g.x), b = asin(clamp(g.z, -1.0, 1.0));
    vec2 uv = vec2(fract(0.5 - l / (2.0 * PI)), 0.5 - b / PI);
    c = textureLod(uMW, uv, 0.0).rgb * uMWG;
  }
  // the corona: sunlight scattered by free electrons (K) and dust (F), by impact parameter p of the line of sight
  // (Baumbach 1937, in units of the mean brightness of the solar disc); seen only when the disc itself is hidden
  // (beyond ~20 solar radii the dust term is the zodiacal light: 1e-13 of the disc at 1 AU, as observed)
  float ct = dot(d, uSunDir);
  float p = uSunD * (ct > 0.0 ? sqrt(max(0.0, 1.0 - ct * ct)) : 1.0) / 695700.0;
  if (p > 1.0) {
    float Kc = 1.425 * pow(p, -7.0) + 2.565 * pow(p, -17.0), Fc = 0.0532 * pow(p, -2.5);   // electrons (K), dust (F)
    float m = 1.0;
    // its shape: the line of sight integrated through an electron density n(r) (Baumbach-Allen) shaped by the day's
    // potential-field model - dense helmet streamers along the current sheet (wide at their base, narrowing to stalks
    // above 2.5 solar radii), coronal holes at ~1/4 of that, with plumes - each element weighted by Thomson scattering
    // (1 + cos^2 of the scattering angle, sunlight falling off as 1/r^2). The result rescales Baumbach's mean profile.
    if (uHasCorS == 1 && ct > 0.0 && p < 14.0) {
      vec3 S = uSunDir * uSunD, C0 = d * (ct * uSunD), q0 = (C0 - S) / 695700.0;
      float L = sqrt(max(1.0, 196.0 - p * p)), th0 = atan(L / p), num = 0.0, den = 0.0;
      for (int k = 0; k < 28; k++) {
        float th = th0 * (2.0 * (float(k) + 0.5) / 28.0 - 1.0), s = p * tan(th), w = p / (cos(th) * cos(th));
        vec3 y = q0 + d * s; float r = length(y);
        float n = 2.99 * pow(r, -16.0) + 1.55 * pow(r, -6.0) + 0.036 * pow(r, -1.5);
        float g = n * w * (1.0 + (s / r) * (s / r)) / (r * r);
        vec3 b = uSunMt * (y / r);
        float dh = corS(b), wd = mix(0.09, 0.6, exp(-(r - 1.0) / 0.9));
        float f = 0.25 * (0.55 + 0.9 * plumes(b)) + 1.45 * exp(-(dh / wd) * (dh / wd));
        num += g * f; den += g;
      }
      m = num / max(den, 1e-30);
    }
    float sh = ct > 0.0 ? 1.0 : 0.5 + 0.5 * (1.0 + ct);
    float I = Kc * m + Fc * (0.75 + 0.25 * m);
    // the coronagraph view is shown as coronagraph images are: through a radial filter that takes out most of the steep
    // fall with height (a thousandfold from 1.1 to 4 solar radii), so streamers and plumes stay visible far out
    if (uOcc > 0.0) I *= 0.070 / (Kc + Fc) * pow(p / 1.6, -1.2);
    c += uCorL * 1e-6 * I * vec3(1.0, 0.97, 0.93) * sh;
  }
  if (uOcc > 0.0 && ct > 0.0 && p < uOcc) c = vec3(0.0);    // a coronagraph's occulting disc
  o = vec4(min(c * uPre, vec3(6.0e4)), 1.0);
}`;

// ---- orbits (line strips, camera-relative)
const VS_LINE = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP;
uniform vec3 uO; uniform float uFadeR;
out float vF; out vec3 vP;
void main() { vec3 w = uO + aP; vF = smoothstep(uFadeR * 0.5, uFadeR * 3.0, length(w)); vP = w; gl_Position = project(w); }`;
// depth per fragment from the interpolated position: a segment millions of km long that passes behind a planet stays hidden
const FS_LINE = GLSL_HEAD + `
in float vF; in vec3 vP; out vec4 o; uniform vec3 uCol; void main() { o = vec4(uCol * vF, 1.0); gl_FragDepth = logDepth(length(vP)); }`;

// ---- small bodies: ~1.6 million asteroids and comets on Kepler orbits, solved on the GPU every frame
const VS_AST = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in float aA;                          // semi-major axis (AU)
layout(location = 1) in vec4 aE;                           // e, i/pi, node/2pi, perihelion/2pi
layout(location = 2) in float aM;                          // mean anomaly at JD0 / 2pi
layout(location = 3) in vec2 aHC;                          // 8 H, class
uniform float uDJ; uniform vec3 uCam; uniform float uPxSr; uniform float uGain; uniform float uShow;
uniform vec3 uTint[14];
out vec3 vC; out float vS;
void main() {
  float a = aA, e = aE.x, inc = aE.y * PI, O = aE.z * 2.0 * PI, w = aE.w * 2.0 * PI, H = aHC.x / 8.0;
  float n = 0.01720209895 / (a * sqrt(a));
  float M = mod(aM * 2.0 * PI + n * uDJ, 2.0 * PI), E = e < 0.8 ? M : PI;
  for (int k = 0; k < 10; k++) { E -= (E - e * sin(E) - M) / (1.0 - e * cos(E)); }
  float xp = a * (cos(E) - e), yp = a * sqrt(max(0.0, 1.0 - e * e)) * sin(E);
  float cO = cos(O), sO = sin(O), ci = cos(inc), si = sin(inc), cw = cos(w), sw = sin(w);
  vec3 p = vec3((cO * cw - sO * sw * ci) * xp + (-cO * sw - sO * cw * ci) * yp, (sO * cw + cO * sw * ci) * xp + (-sO * sw + cO * cw * ci) * yp, sw * si * xp + cw * si * yp) * 149597870.7;
  vec3 wv = p - uCam;
  float r = length(p) / 149597870.7, d = max(length(wv) / 149597870.7, 1e-9);
  float ph = acos(clamp(dot(normalize(p), normalize(wv)), -1.0, 1.0)), th = tan(ph * 0.5);
  // H, G magnitude system (Bowell et al. 1989), G = 0.15
  float P1 = exp(-3.33 * pow(th, 0.63)), P2 = exp(-1.87 * pow(th, 1.22));
  float m = H + 5.0 * log(r * d) / log(10.0) - 2.5 * log(0.85 * P1 + 0.15 * P2 + 1e-9) / log(10.0);
  float Eir = pow(10.0, -0.4 * (m + 26.74));
  vC = uTint[int(aHC.y)] * (Eir / uPxSr * uGain + uShow); vS = 0.7;
  gl_PointSize = 5.0; gl_Position = project(wv);
}`;

// ---- post: exposure (eye adaptation), bloom, filmic tone curve
const FS_COPY = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; void main() { o = texture(uS, vUV); }`;
const FS_DOWN = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; uniform vec2 uPx;
void main() { vec3 c = texture(uS, vUV).rgb * 0.5;
  c += 0.125 * (texture(uS, vUV + uPx * vec2(-1, -1)).rgb + texture(uS, vUV + uPx * vec2(1, -1)).rgb + texture(uS, vUV + uPx * vec2(-1, 1)).rgb + texture(uS, vUV + uPx * vec2(1, 1)).rgb);
  o = vec4(min(c, vec3(6e4)), 1.0); }`;
const FS_UP = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; uniform vec2 uPx;
void main() { vec3 c = vec3(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) c += texture(uS, vUV + uPx * vec2(x, y)).rgb * (x == 0 && y == 0 ? 4.0 : (x == 0 || y == 0 ? 2.0 : 1.0));
  o = vec4(c / 16.0, 1.0); }`;
const FS_LUM = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS;
void main() { vec3 c = texture(uS, vUV).rgb; float l = min(dot(c, vec3(0.2126, 0.7152, 0.0722)), 50.0); o = vec4(log(l + 1e-12), 1.0, 0.0, 1.0); }`;
const FS_ADAPT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uL, uPrev; uniform float uK, uLvl;
void main() { vec2 m = textureLod(uL, vec2(0.5), uLvl).rg; float cur = m.x / max(m.y, 1e-6), prev = texture(uPrev, vec2(0.5)).r; o = vec4(mix(prev, cur, uK), 0.0, 0.0, 1.0); }`;
const FS_TONE = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS, uBl; uniform float uBias, uBloom, uKey, uLa, uPre, uCon, uFilm;
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
void main() {
  float ex = uKey / exp(uLa) * exp2(uBias) / uPre;          // the scene was written pre-exposed by uPre
  vec3 c = mix(texture(uS, vUV).rgb, texture(uBl, vUV).rgb, uBloom) * ex;
  // a steeper curve about mid-grey where the subject asks for it (the Sun close up, shown as solar telescopes show it)
  if (uCon != 1.0) { float l = max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-9); c *= uKey * pow(l / uKey, uCon) / l; }   // on luminance: hues stay as they are
  // far past white, colour runs out as it does on film: overexposed light (a sunlit limb behind city lights) goes white
  { float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l), 0.7 * smoothstep(1.2, 8.0, l)); }
  // a filmic curve for scenes, or - for the Sun's disc in visible light, as through a solar filter - a camera's linear
  // response with a short shoulder, so the limb darkening keeps its measured proportions
  vec3 lc = mix(c, 0.9 + 0.1 * (1.0 - exp(-(c - 0.9) / 0.1)), step(0.9, c));
  c = mix(lc, aces(c), uFilm);
  c = mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  o = vec4(c, 1.0);
}`;

// ---------------------------------------------------------------- render state
const P_BODY = prog(VS_BODY, FS_BODY), P_RING = prog(VS_RING, FS_RING), P_STAR = prog(VS_STAR, FS_POINT), P_DOT = prog(VS_DOT, FS_POINT);
const P_SKY = prog(VS_QUAD, FS_SKY), P_LINE = prog(VS_LINE, FS_LINE), P_AST = prog(VS_AST, FS_POINT);
const P_COPY = prog(VS_QUAD, FS_COPY), P_DOWN = prog(VS_QUAD, FS_DOWN), P_UP = prog(VS_QUAD, FS_UP), P_LUM = prog(VS_QUAD, FS_LUM), P_ADAPT = prog(VS_QUAD, FS_ADAPT), P_TONE = prog(VS_QUAD, FS_TONE);
const FC = 1 / Math.log2(FAR + 1);
const colMajor = (m) => new Float32Array([m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]]);
// city lights: the brightest city cores in VIIRS day/night band radiance (~60 nW cm^-2 sr^-1 = 6e-4 W m^-2 sr^-1) against
// a white Lambertian surface in full sunlight in the same 500-900 nm band (~520 W m^-2 / pi): 3.6e-6 of it, in the
// shader's units (sunlit albedo-1 radiance = E / pi) 1.2e-6. The eye adapts to them on the night side (subjectLum).
const EARTH_NIGHT = 1.2e-6;
const layers = { orbits: true, labels: true, asteroids: true, comets: true, stars: true, milkyway: true, atmos: true, clouds: true, lights: true, surface: false, field: false, wind: false };
const cam = { target: null, dist: 4e4, yaw: -0.6, pitch: 0.25, roll: 0, fov: 45 * D2R, C: [0, 0, 0] };
let W = 1, H = 1, dpr = 1, RT = null;
function resize() {
  dpr = Math.min(devicePixelRatio || 1, 2); if (TEST) dpr = 1;
  W = Math.max(1, Math.round(innerWidth * dpr)); H = Math.max(1, Math.round(innerHeight * dpr)); cv.width = W; cv.height = H;
  RT = { main: target(W, H, gl.LINEAR, true), lum: (() => { const r = target(256, 256); gl.bindTexture(gl.TEXTURE_2D, r.t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return r; })(),
    ad: [target(1, 1, gl.NEAREST), target(1, 1, gl.NEAREST)], bl: [] };
  let w = W, h = H; for (let i = 0; i < 6; i++) { w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); RT.bl.push(target(w, h)); }
  for (const a of RT.ad) { gl.bindFramebuffer(gl.FRAMEBUFFER, a.f); gl.clearColor(Math.log(1e-3), 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
  state.adaptReset = true;
}
function camBasis() {
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
  let v = [cp * cy, cp * sy, sp], up = [0, 0, 1];
  if (ringFrameOn()) { v = vadd(vadd(vscl(RINGPT.er, v[0]), vscl(RINGPT.ep, v[1])), vscl(RINGPT.n, v[2])); up = RINGPT.n; }
  const T = cam.T || (cam.target ? cam.target.pos : [0, 0, 0]);
  const C = vadd(T, vscl(v, cam.dist)), F = vscl(v, -1);
  let R = vcross(F, up); R = vlen(R) < 1e-9 ? [1, 0, 0] : vnorm(R); let U = vcross(R, F);
  if (cam.roll) { const c = Math.cos(cam.roll), s = Math.sin(cam.roll), R2 = vadd(vscl(R, c), vscl(U, s)); U = vsub(vscl(U, c), vscl(R, s)); R = R2; }
  return { C, F, R, U };
}
function viewProj(B, rotOnly) {
  const f = 1 / Math.tan(cam.fov / 2), a = W / H;
  // camera-relative world -> view (rows R, U, -F) -> clip; depth is replaced by the logarithmic one in the shaders
  const V = [B.R[0], B.U[0], -B.F[0], 0, B.R[1], B.U[1], -B.F[1], 0, B.R[2], B.U[2], -B.F[2], 0, 0, 0, 0, 1];
  const P = [f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, -1, -1, 0, 0, -2, 0];
  const M = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += P[k * 4 + r] * V[c * 4 + k]; M[c * 4 + r] = s; }
  return M;
}
// ---- Galactic <- ICRS (J2000) and ICRS <- ecliptic
const GAL_ICRS = [-0.0548755604, -0.8734370902, -0.4838350155, 0.4941094279, -0.4448296300, 0.7469822445, -0.8676661490, -0.1980763734, 0.4559837762];
const GAL_ECL = mm(GAL_ICRS, rotX(EPS));

// ---- stars (HYG) and the Milky Way map
let starVAO = null, NSTAR = 0, starNames = [], mwTex = null;
async function loadSky() {
  const buf = new Float32Array(await loadBin('data/stars.bin')); NSTAR = buf.length / 5;
  starVAO = gl.createVertexArray(); gl.bindVertexArray(starVAO);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
  starNames = await loadJSON('data/star_names.json').catch(() => []);
  const mw = TEXMAN.sky && TEXMAN.sky.milkyway; if (mw) loadTexture(mw.levels[mw.levels.length - 1].url, true).then(e => { mwTex = e; });
}

// ---- small bodies (SBDB): two attribute buffers per object, filled when the data file arrives
let astVAO = null, NAST = 0, AST_JD0 = 2461200.5, COMETS = [];
async function loadAsteroids() {
  const man = TEXMAN.smallbodies; if (!man) return;
  const parts = await Promise.all((man.files || []).map(f => loadBin(f)));
  const n = parts.reduce((s, p) => s + p.byteLength / 16, 0), all = new Uint8Array(n * 16); let o = 0; for (const p of parts) { all.set(new Uint8Array(p), o); o += p.byteLength; }
  NAST = n; AST_JD0 = man.jd0;
  if (man.comets) COMETS = (await loadJSON(man.comets)).data;
  if (!n) return;
  astVAO = gl.createVertexArray(); gl.bindVertexArray(astVAO); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 1, gl.FLOAT, false, 16, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_SHORT, true, 16, 4);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_SHORT, true, 16, 12);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.UNSIGNED_BYTE, false, 16, 14);
}
// class tints: main belt grey, near-Earth objects warm, Hildas and Trojans tan, centaurs and Kuiper-belt objects reddish
const AST_TINT = new Float32Array([0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40,
  0.95, 0.85, 0.60, 0.80, 0.90, 0.60, 0.95, 0.70, 0.55, 0.90, 0.70, 0.60, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78]);

// ---- rings: radial profiles (optical depth; colour and dust fraction) as 1-D textures
const RINGS = {};
function ringTextures(name, prof) {
  const n = prof.tau.length;
  // optical depth as a 1-D texture with its own averaged mip levels, so fine ringlets and their shadows do not alias
  const tau = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tau);
  let lv = new Float32Array(prof.tau), w = n, L = 0;
  const flin = !!gl.getExtension('OES_texture_float_linear');
  for (;;) { gl.texImage2D(gl.TEXTURE_2D, L, gl.R32F, w, 1, 0, gl.RED, gl.FLOAT, lv); if (w === 1) break;
    const h = new Float32Array(w >> 1); for (let i = 0; i < h.length; i++) h[i] = 0.5 * (lv[2 * i] + lv[2 * i + 1]); lv = h; w >>= 1; L++; }
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, flin ? gl.LINEAR_MIPMAP_LINEAR : gl.NEAREST_MIPMAP_NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, flin ? gl.LINEAR : gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const c = new Uint8Array(n * 4); for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) c[4 * i + k] = Math.round(255 * clamp(prof.col[4 * i + k], 0, 1));
  const col = tex2(n, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c, gl.LINEAR_MIPMAP_LINEAR); gl.generateMipmap(gl.TEXTURE_2D);
  RINGS[name] = { tau, col, colData: c, Rin: prof.Rin, Rout: prof.Rout, opac: 1, src: prof.src || '' };
  // the ~1 km profile and its averages (2, 4, 8 km) in one float texture, read with texelFetch (see FS_RING)
  if (prof.hi) loadBin(prof.hi).then(buf => {
    const q = new Uint16Array(buf), n = q.length, t = new Float32Array(n); for (let i = 0; i < n; i++) { const v = q[i] / 65535; t[i] = 8 * v * v; }
    const img = new Float32Array(4096 * 30); img.set(t); let lv = t, row = 16;
    for (const rows of [8, 4, 2]) { const h = new Float32Array(lv.length >> 1); for (let i = 0; i < h.length; i++) h[i] = 0.5 * (lv[2 * i] + lv[2 * i + 1]); img.set(h, row * 4096); row += rows; lv = h; }
    gl.activeTexture(gl.TEXTURE16); const hx = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, hx);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, 4096, 30, 0, gl.RED, gl.FLOAT, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    RINGS[name].hi = hx; RINGS[name].hiData = t;
  }).catch(e => console.warn('ring profile', e));
}
const ringVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); return v; })();

// ---- orbits: polylines relative to the parent, refreshed as time runs
const ORB = new Map();
const PERIOD = { 199: 87.969, 299: 224.701, 399: 365.256, 499: 686.98, 599: 4332.59, 699: 10759.22, 799: 30688.5, 899: 60182, 999: 90560 };
function buildOrbit(b, jd) {
  const N = 512, pts = new Float32Array((N + 1) * 3);
  if (PERIOD[b.id]) {
    const P = PERIOD[b.id];
    for (let i = 0; i <= N; i++) { const at = A.MakeTime(new Date((jd - 2440587.5 + (i / N - 0.5) * P) * 86400000)); const p = helioAE(b.id, at); pts.set(p, 3 * i); }
  } else if (b.kind === 'moon' && b.el && b.el.P) {
    const pp = planetPole(b.parent);
    for (let i = 0; i <= N; i++) { const p = moonOffset(b.el, jd + (i / N - 0.5) * b.el.P, pp); pts.set(p, 3 * i); }
  } else if (b.el && b.el.a && b.el.epoch) {
    const P = 365.25 * Math.pow(b.el.a, 1.5);
    for (let i = 0; i <= N; i++) { const p = keplerHelio(b.el, jd + (i / N - 0.5) * P); pts.set(p, 3 * i); }
  } else return null;
  let o = ORB.get(b.id); if (!o) { o = { vao: gl.createVertexArray(), buf: gl.createBuffer() }; ORB.set(b.id, o); gl.bindVertexArray(o.vao); gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); }
  gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.bufferData(gl.ARRAY_BUFFER, pts, gl.DYNAMIC_DRAW); o.jd = jd; o.n = N + 1; return o;
}

// ---- per-frame drawing
const dotBuf = gl.createBuffer(), dotVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, dotBuf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12); return v; })();
const PHOTO_ID = { lunar: 0, icy: 1, gas: 2, venus: 3, titan: 4, earth: 5, sun: 6 };
const SUN_L = 1 / (Math.PI * Math.pow(695700 / AU, 2));    // mean radiance of the solar disc when the irradiance at 1 AU is 1
function lambertPhase(a) { return (Math.sin(a) + (Math.PI - a) * Math.cos(a)) / Math.PI; }
// the parent planet as a light source for its moons: E = E_sun(planet) p Phi(alpha) (R / d)^2 (Lambert-sphere phase law),
// coloured by the planet's albedo spectrum (normalised to unit luminance, so E carries the visual brightness)
const LUMW = [0.2126, 0.7152, 0.0722];
const normLum = (c) => { const l = vdot(c, LUMW); return c.map(x => x / l); };
function planetLight(b) {
  const P = b.kind === 'moon' ? BYID.get(b.parent) : null; if (!P || P.id === 10) return null;
  const d = vsub(b.pos, P.pos), dl = vlen(d), toSun = vnorm(vscl(P.pos, -1)), a = Math.acos(clamp(vdot(toSun, vscl(d, 1 / dl)), -1, 1));
  const E = Math.pow(AU / vlen(P.pos), 2) * P.p * lambertPhase(a) * Math.pow(P.R / dl, 2), l = vdot(P.col, LUMW);
  return { P, E, col: P.col.map(c => c / l) };
}
// the share of the Sun a point sees past the occluders (disc overlap), plus the red light Earth's atmosphere bends into its umbra
const EARTH_RED = [2.0e-5, 5.0e-6, 1.0e-6];               // totality: ~13 magnitudes below the full Moon, deep red (Danjon L ~ 2)
function discOverlapCPU(rs, ro, d) {
  if (d >= rs + ro) return 0; if (d <= Math.abs(ro - rs)) return ro >= rs ? 1 : (ro * ro) / (rs * rs);
  const a = clamp((d * d + rs * rs - ro * ro) / (2 * d * rs), -1, 1), b = clamp((d * d + ro * ro - rs * rs) / (2 * d * ro), -1, 1);
  const A = rs * rs * Math.acos(a) + ro * ro * Math.acos(b) - 0.5 * Math.sqrt(Math.max(0, (-d + rs + ro) * (d + rs - ro) * (d - rs + ro) * (d + rs + ro)));
  return clamp(A / (Math.PI * rs * rs), 0, 1);
}
function sunlightAt(b) {
  const Ls = vscl(b.pos, -1), ds = vlen(Ls), rs = Math.asin(Math.min(1, 695700 / ds)); let f = 1, red = 0;
  for (const c of occludersFor(b)) { const Lo = vsub(c.pos, b.pos), dd = vlen(Lo); if (dd > ds || dd < c.R) continue;
    const ov = discOverlapCPU(rs, Math.asin(Math.min(1, c.R / dd)), Math.acos(clamp(vdot(Ls, Lo) / (ds * dd), -1, 1))); f *= 1 - ov; if (c.id === 399) red += vdot(EARTH_RED, LUMW) * ov; }
  return f + red;
}
function occludersFor(b) {
  const cand = [];
  const P = b.parent && BYID.get(b.parent);
  if (P && P.id !== 10) { cand.push(P); for (const s of P.children) if (s !== b && s.R > 150) cand.push(s); }
  for (const c of b.children) if (c.R > 150) cand.push(c);
  const sunDir = vnorm(vscl(b.pos, -1)), dS = vlen(b.pos), out = [];
  for (const c of cand) { const d = vsub(c.pos, b.pos), dl = vlen(d); if (dl > dS) continue; const sep = Math.acos(clamp(vdot(vnorm(d), sunDir), -1, 1)); if (sep < Math.asin(Math.min(1, c.R / dl)) + Math.asin(Math.min(1, (695700 + b.R) / dl)) + 0.02) out.push(c); }
  return out.slice(0, 6);
}
// Venus and Titan can be shown beneath their clouds (radar, near-infrared): a false view, switched on by the reader
const underOf = (b) => layers.surface && b.under && b.tex && b.tex[b.under] ? b.under : null;
const cloudTopOf = (b) => underOf(b) ? 0 : (b.cloudTop || 0);
// zonal winds at the cloud tops (m/s, System III), [latitude deg, speed] nodes - APPROXIMATE, read from the published
// profiles' jet positions and peaks: Jupiter after Porco et al. 2003 and Tollefson et al. 2017 (planetographic);
// Saturn after Sanchez-Lavega et al. 2000 and Garcia-Melendo et al. 2011 (planetocentric). To be replaced by the
// measured tables (Hubble OPAL/WFCJ, PDS Atmospheres) when they can be fetched.
const ZONAL = {
  599: [[-90, 0], [-70, 5], [-66, 15], [-63, -5], [-60, 15], [-57, -10], [-53, 25], [-49, -5], [-46, 20], [-42, -10], [-39, 25], [-35, -5], [-32, -25], [-26, 45], [-20, -60], [-16, -10], [-12, 30], [-7, 125], [-3, 80], [0, 55], [3, 80], [7, 130], [10, 70], [13, 20], [17, -30], [21, -20], [23.7, 155], [26, 10], [29, -5], [31, -20], [35.5, 35], [38, -10], [40, -20], [43, 20], [46, -5], [48.5, 30], [52, -10], [55, 15], [58, -10], [61, 10], [65, -5], [70, 5], [90, 0]],
  699: [[-90, 0], [-80, 40], [-73, -20], [-65, 80], [-58, -5], [-50, 40], [-45, 0], [-38, -30], [-32, 40], [-26, 150], [-20, 280], [-12, 380], [0, 420], [12, 380], [20, 280], [26, 150], [32, 40], [37, -20], [41, -30], [47, 110], [52, 0], [57, -20], [62, 120], [67, -10], [72, 30], [76, 100], [80, 20], [90, 0]],
};
const ZONAL4 = {}, WIND_T0 = Date.now();
for (const [id, nodes] of Object.entries(ZONAL)) {
  const a = new Float32Array(92);
  for (let i = 0; i <= 90; i++) { const la = -90 + 2 * i; let k = 0; while (k < nodes.length - 2 && nodes[k + 1][0] < la) k++; const [l0, u0] = nodes[k], [l1, u1] = nodes[k + 1]; a[i] = u0 + (u1 - u0) * clamp((la - l0) / (l1 - l0), 0, 1); }
  ZONAL4[id] = a;
}
function drawBody(b, B, VP, pxAng) {
  if (b.id === 10 && sunChannel() === 'wlc') return;        // the coronagraph view: the disc is behind the occulter
  const P = P_BODY, u = P.u, rel = b.rel;
  gl.useProgram(P.p);
  const under = underOf(b), top = cloudTopOf(b), photo = under ? 'lunar' : b.photo;
  const atm = !under && b.atmo && layers.atmos ? b.atmo : null;
  const sunHs = b.id === 10 ? SUN_HS[sunChannel()] || 0 : 0;   // an EUV corona above the Sun reaches ~12 scale heights
  const limb = b.id === 10 && sunHs > 0 && b.tex && b.tex.limb ? b.tex.limb[sunChannel()] : null;   // SDO's ring above the limb
  const bound = Math.max(Math.max(...b.radii) + top + (atm ? atm.top : 0) + 12 * sunHs, limb ? b.R * (limb.rmax + 0.02) : 0) * 1.03;
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, rel); gl.uniform1f(u.uBound, bound);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M));
  const rr = top ? b.radii.map(r => r + top) : b.radii;
  gl.uniform3fv(u.uRad, rr);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uSunR, 695700);
  gl.uniform1f(u.uE, Math.pow(AU / Math.max(vlen(b.pos), 1), 2)); gl.uniform1f(u.uSunL, SUN_L); gl.uniform1f(u.uPre, state.pre);
  gl.uniform1i(u.uPhoto, PHOTO_ID[photo] ?? 0);
  const Lp = b.L || [1, -0.019, 0.000242, -0.00000146]; gl.uniform4f(u.uL, Lp[0], Lp[1], Lp[2], Lp[3]);
  gl.uniform1f(u.uK, b.k || 0.9);
  const pxR = b.pxR;
  // textures
  const tA = layerTex(b, under || 'albedo', pxR), tN = under ? null : layerTex(b, 'normal', pxR), mA = vtMap(b, under || 'albedo');
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tA ? tA.t : white); gl.uniform1i(u.uTex, 0); gl.uniform1i(u.uHasTex, tA ? 1 : 0);
  const conv = (b.tex && b.tex[under || 'albedo']) || {};
  // a map whose features drift (Jupiter's clouds follow the Great Red Spot's drift in System III): shift its origin with time
  const lon0 = (conv.lon0 ?? -180) + (conv.drift ? conv.drift.rate * (state.jd - conv.drift.jd) : 0);
  gl.uniform2f(u.uMap, lon0, conv.east ?? 1); gl.uniform1i(u.uGray, conv.gray ? 1 : 0);
  // albedo scale: the map's mean (linear) maps to the body's normal albedo; the colour multiplies grey maps
  const surge0 = photo === 'lunar' ? 1.45 : photo === 'icy' ? 1.25 : 1;
  let alb = photo === 'gas' || photo === 'venus' || photo === 'titan' ? b.p * (2 * (b.k || 0.9) + 1) / 2 : photo === 'earth' ? 0.85 : b.p / surge0;
  // Earth's map is already a surface reflectance (Blue Marble); the others are scaled so their mean is the measured albedo
  // (a map in tiles counts as much as a single texture: it is scaled the same way)
  const hasMap = !!(tA || mA), norm = hasMap && conv.mean && photo !== 'earth';
  if (norm) alb /= conv.mean;
  // colours carry hue only (unit luminance): the geometric albedo p alone sets how bright a world is in visible light
  const cn = b.colN || (b.colN = normLum(b.col));
  gl.uniform1f(u.uAlb, alb); gl.uniform3fv(u.uCol, hasMap ? (conv.gray && !under ? cn : [1, 1, 1]) : cn);
  gl.uniform3fv(u.uColF, norm ? cn.map(x => x * conv.mean) : cn);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tN ? tN.t : flatN); gl.uniform1i(u.uNrm, 1); gl.uniform1i(u.uHasNrm, tN ? 1 : 0); gl.uniform1f(u.uNrmS, (b.tex && b.tex.normal && b.tex.normal.strength) || 1);
  const tNi = layers.lights ? layerTex(b, 'night', pxR) : null, tC = layers.clouds ? layerTex(b, 'clouds', pxR) : null, tS = layerTex(b, 'water', pxR);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, tNi ? tNi.t : black); gl.uniform1i(u.uNight, 2); gl.uniform1i(u.uHasNight, tNi ? 1 : 0); gl.uniform1f(u.uNightS, EARTH_NIGHT);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, tC ? tC.t : black); gl.uniform1i(u.uCloud, 3); gl.uniform1i(u.uHasCloud, tC ? 1 : 0);
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tS ? tS.t : black); gl.uniform1i(u.uSpec, 4); gl.uniform1i(u.uHasSpec, tS ? 1 : 0);
  // full-resolution tiles (virtual textures) where the manifest has a pyramid; the single maps above stand in meanwhile
  const mN = under ? null : vtMap(b, 'normal'), mC = layers.clouds ? vtMap(b, 'clouds') : null, mL = layers.lights ? vtMap(b, 'night') : null;
  gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D_ARRAY, VT.ok ? VT.at.c.t : VT_DUMMY); gl.uniform1i(u.uAtC, 8);
  gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D_ARRAY, VT.ok ? VT.at.d.t : VT_DUMMY); gl.uniform1i(u.uAtD, 9);
  vtBind(u, 10, 'uPtA', 'uVtA', mA); vtBind(u, 11, 'uPtN', 'uVtN', mN); vtBind(u, 12, 'uPtC', 'uVtC', mC); vtBind(u, 13, 'uPtL', 'uVtL', mL);
  { const wa = mA ? b.tex[under || 'albedo'].vt.waterA : 0; gl.uniform1i(u.uWaterA, wa === 2 ? 2 : wa ? 1 : 0); }
  // generated detail below the map's resolution: what kind of surface, and the size of the map's texels (km)
  const kind = b.id === 399 || b.id === 10 || under ? 0 : photo === 'gas' ? 4 : photo === 'venus' || photo === 'titan' ? 5 : b.id === 499 ? 2 : photo === 'icy' ? 3 : 1;
  // (the finer of the surface map and the relief map: below both, nothing was measured)
  let texKm = mA ? 2 * Math.PI * b.R / (VT.C * (mA.q << mA.top)) : tA ? 2 * Math.PI * b.R / tA.w : 2 * Math.PI * b.R / 256;
  if (mN) texKm = Math.min(texKm, 2 * Math.PI * b.R / (VT.C * (mN.q << mN.top)));
  gl.uniform4f(u.uDet, texKm, layers.detail === false ? 0 : kind, 1, (mA || tA) && conv.mean ? conv.mean : 1);
  gl.uniform1f(u.uTime, (state.t / 1000) % 864000);
  { const zw = kind === 4 && ZONAL4[b.id]; gl.uniform1f(u.uWindT, zw ? (state.t - WIND_T0) / 1000 : 0); if (zw) gl.uniform4fv(u.uWind4, zw); }
  { const v = kind === 4 && conv.vortex; gl.uniform4f(u.uVort, v ? v[0] : 0, v ? v[1] : 0, v ? v[2] : 0, v ? v[3] : 1); gl.uniform2f(u.uGasA, conv.gasA ?? (b.id === 599 ? 1 : 0.5), conv.gasS ?? 3.5); }
  gl.uniform1f(u.uCloudTex, mC && layers.detail !== false ? 2 * Math.PI * b.R / (VT.C * (mC.q << mC.top)) : 0);
  // eclipses (and the red light in Earth's umbra), and the light of the parent planet on a moon's night side
  const occ = occludersFor(b), O = new Float32Array(24); occ.forEach((c, i) => O.set([c.rel[0], c.rel[1], c.rel[2], c.R], 4 * i));
  gl.uniform4fv(u.uOcc, O); gl.uniform1i(u.uNocc, occ.length);
  gl.uniform1i(u.uOccAtm, occ.findIndex(c => c.id === 399)); gl.uniform3fv(u.uOccRed, EARTH_RED);
  const pl = planetLight(b);
  if (pl) { gl.uniform3fv(u.uPS, pl.P.rel); gl.uniform1f(u.uPSE, pl.E); gl.uniform3fv(u.uPSC, pl.col); } else { gl.uniform3f(u.uPS, 0, 0, 1); gl.uniform1f(u.uPSE, 0); gl.uniform3f(u.uPSC, 0, 0, 0); }
  // atmosphere
  gl.uniform1i(u.uAtm, atm ? 1 : 0);
  if (atm) { const R0 = b.R + top; gl.uniform4f(u.uA0, R0, R0 + atm.top, atm.hR, atm.hM); gl.uniform3fv(u.uBR, atm.bR); gl.uniform3fv(u.uBM, atm.bM); gl.uniform3fv(u.uAM, atm.aM); gl.uniform4f(u.uA1, atm.g, atm.ozH || 25, atm.ozW || 15, 1); gl.uniform3fv(u.uOZ, atm.oz || [0, 0, 0]); gl.uniform1f(u.uAtmS, atm.gain || 1); }
  // multiple scattering: the atmosphere's tables, made once when it is first in view
  const lut = atm && atm._lut && Q.get('ss') == null ? atm._lut : null;
  gl.activeTexture(gl.TEXTURE14); gl.bindTexture(gl.TEXTURE_2D, lut ? lut.tr : black); gl.uniform1i(u.uTrL, 14);
  gl.activeTexture(gl.TEXTURE15); gl.bindTexture(gl.TEXTURE_2D, lut ? lut.ms : black); gl.uniform1i(u.uMsL, 15); gl.uniform1i(u.uHasLUT, lut ? 1 : 0);
  // ring shadow
  const ring = b.rings && RINGS[b.rings];
  gl.uniform1i(u.uRing, ring ? 1 : 0);
  if (ring) { gl.uniform3f(u.uRingN, b.M[2], b.M[5], b.M[8]); gl.uniform2f(u.uRingR, ring.Rin, ring.Rout); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, ring.tau); gl.uniform1i(u.uRingTau, 5); }
  // the Sun: the photosphere from the temperature of its layers (uPlanck); SDO's maps of the day (Carrington coordinates)
  // for sunspots and faculae, or one of SDO's extreme-ultraviolet channels shown as SDO sees it
  if (b.id === 10) {
    const ch = sunChannel(), S = b.tex || {};
    const mS = vtMap(b, ch === 'wl' ? 'wl' : ch), mM = ch === 'wl' ? vtMap(b, 'mag') : null;
    vtBind(u, 10, 'uPtA', 'uVtA', mS); vtBind(u, 11, 'uPtN', 'uVtN', mM); vtBind(u, 12, 'uPtC', 'uVtC', null); vtBind(u, 13, 'uPtL', 'uVtL', null);
    gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, PLANCK_TEX); gl.uniform1i(u.uPlanck, 7);
    const tL = limb ? texReady(limb.url, true) : null;
    gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, tL ? tL.t : black); gl.uniform1i(u.uLimb, 6); gl.uniform1i(u.uHasLimb, tL ? 1 : 0);
    if (tL) { gl.uniform1f(u.uLimbR, limb.rmax); gl.uniform3fv(u.uLimbO, limb.o); }
    gl.uniform1i(u.uSunMode, ch === 'wl' ? 0 : 1); gl.uniform1i(u.uSunVis, sunVis() ? 1 : 0); gl.uniform1f(u.uSunE, SUN_L); gl.uniform1f(u.uMagG, (S.mag && S.mag.gauss) || 200); gl.uniform1f(u.uSunHs, sunHs);
    gl.uniform1f(u.uTime, (state.t / 1000) % 864000);
    // sunspots live for days to weeks: the maps fade out two weeks away from the day they were made
    const dd = S.t0 ? (state.t - S.t0) / 86400000 : 0; gl.uniform1f(u.uSunDt, dd); gl.uniform1f(u.uSunFade, S.t0 ? clamp(1 - Math.abs(dd) / 14, 0, 1) : 0);
  }
  gl.bindVertexArray(cubeVAO); gl.drawArrays(gl.TRIANGLES, 0, 36);
}
// the emission scale height (km) of each SDO channel's plasma: hydrostatic H = kT/(mu m_H g) halved for n^2 -
// 171 A: Fe IX, ~0.7 MK; 193 A: Fe XII, ~1.5 MK; 211 A: Fe XIV, ~2 MK; 304 A: He II, the ~50,000 K transition region;
// 1700 A: the photosphere's ultraviolet continuum (a surface)
const SUN_HS = { a171: 22000, a193: 40000, a211: 52000, a304: 7000, a1700: 0, wl: 0 };
// which light the Sun is seen in: 'wl' (visible light, physical), or an SDO channel ('a171', 'a193', 'a304', ...)
function sunChannel() { const S = BYID.get(10).tex; return state.sunCh === 'wlc' ? 'wlc' : state.sunCh && S && S[state.sunCh] ? state.sunCh : 'wl'; }
// visible light in its true colour ('tc': white), or - the default when the Sun is what you look at - as observatories show it
const sunTrue = () => state.sunCh === 'tc';
const sunVis = () => { const t = cam.target || state.sel; return sunChannel() === 'wl' && !sunTrue() && !!t && t.id === 10; };
function drawRing(b, VP) {
  const ring = RINGS[b.rings]; if (!ring) return;
  const P = P_RING, u = P.u; gl.useProgram(P.p);
  const n = [b.M[2], b.M[5], b.M[8]], e1 = vnorm(vcross(n, [1, 0, 0].map((v, i) => v + (i === 1 ? 0.3 : 0)))), e2 = vcross(n, e1);
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, b.rel); gl.uniform3fv(u.uE1, e1); gl.uniform3fv(u.uE2, e2); gl.uniform1f(u.uRout, ring.Rout);
  const full = Math.abs(vdot(Array.from(b.rel), n)) < 0.2 * ring.Rout && vlen(b.rel) < 3 * ring.Rout;
  gl.uniform1i(u.uFull, full ? 1 : 0);
  if (full) { const Bc = camBasis(); gl.uniform3fv(u.uCR, Bc.R); gl.uniform3fv(u.uCU, Bc.U); gl.uniform3fv(u.uCF, Bc.F); gl.uniform2f(u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2)); }
  gl.uniform3fv(u.uN, n); gl.uniform2f(u.uR, ring.Rin, ring.Rout);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, ring.tau); gl.uniform1i(u.uTau, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, ring.col); gl.uniform1i(u.uRCol, 1);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uE, Math.pow(AU / vlen(b.pos), 2)); gl.uniform1f(u.uOpac, ring.opac); gl.uniform1f(u.uPre, state.pre);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform3fv(u.uRad, b.radii);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, ring.hi || black); gl.uniform1i(u.uTauHi, 2); gl.uniform1i(u.uHasHi, ring.hi && !Q.get('nohi') ? 1 : 0);
  const near = b.id === 699 && ringParticlesActive(); gl.uniform2f(u.uNear, near ? 0.6 : 0, near ? 1.5 : 0);
  // spokes: seen in the years around equinox (Saturn's last: May 2025), when the Sun is low on the rings
  const sn = vnorm(vscl(b.pos, -1)), B0 = Math.abs(Math.asin(clamp(vdot(n, sn), -1, 1))) * R2D;
  gl.uniform2f(u.uSpk, b.rings === 'saturn' ? 0.8 * (1 - smoothstep(4, 12, B0)) : 0, ((state.t / 1000) / (10.5622 * 3600) % 1) * 2 * Math.PI);
  gl.bindVertexArray(ringVAO); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}

// ---------------------------------------------------------------- comets
// Every comet in JPL's Small-Body Database on its own conic (ellipse, parabola or hyperbola from q, e, i, node, argument of
// perihelion and time of perihelion). Brightness follows the comet total-magnitude law m = M1 + 5 log Δ + K1 log r
// (K1 from the database, 10 when none is fitted). Active comets get a coma (surface brightness ∝ 1/ρ) and two tails:
// the straight blue ion tail along the solar wind, and the curved dust tail, lagging in the orbital plane.
const VS_TAIL = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec2 aQ;                           // x: 0..1 along the tail, y: -1..1 across
uniform vec3 uO; uniform vec3 uAx; uniform vec3 uK; uniform float uLen; uniform float uW0; uniform float uW1;
out vec2 vQ; out float vW; out vec3 vP;
void main() {
  float s = aQ.x; vec3 c = uO + (uAx * s + uK * (0.5 * s * s)) * uLen;
  vec3 T = normalize(uAx + uK * s), side = cross(T, normalize(c)); side = length(side) < 1e-6 ? vec3(0.0, 0.0, 1.0) : normalize(side);
  float w = mix(uW0, uW1, s); vQ = aQ; vW = w; vP = c + side * (aQ.y * w * 3.0);
  gl_Position = project(vP);
}`;
const FS_TAIL = GLSL_HEAD + `
in vec2 vQ; in float vW; in vec3 vP; out vec4 o;
uniform float uJ; uniform float uLen; uniform float uDecay; uniform vec3 uCol;
void main() {
  float s = vQ.x, y = vQ.y * 3.0;
  float g = exp(-s / uDecay) / (uDecay * (1.0 - exp(-1.0 / uDecay)));
  float B = uJ * g * exp(-0.5 * y * y) / (vW * 2.5066 * uLen) * smoothstep(0.0, 0.04, s) * (1.0 - smoothstep(0.85, 1.0, s));
  o = vec4(uCol * B, 1.0); gl_FragDepth = logDepth(length(vP));
}`;
const VS_COMA = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec2 aQ;
uniform vec3 uO; uniform vec3 uRt; uniform vec3 uUp; uniform float uRc;
out vec2 vQ;
void main() { vQ = aQ; gl_Position = project(uO + (uRt * aQ.x + uUp * aQ.y) * uRc); }`;
const FS_COMA = GLSL_HEAD + `
in vec2 vQ; out vec4 o; uniform float uJ; uniform float uRc; uniform vec3 uCol; uniform float uPx;
void main() {
  float r = length(vQ); if (r > 1.0) discard;
  float rho = max(r, uPx) * uRc;                            // softened at the scale of a pixel
  float B = uJ / (2.0 * PI * uRc * rho) * (1.0 - smoothstep(0.55, 1.0, r)) * 1.35;
  o = vec4(uCol * B, 1.0);
}`;
const P_TAIL = prog(VS_TAIL, FS_TAIL), P_COMA = prog(VS_COMA, FS_COMA);
const tailVAO = (() => { const N = 32, v = []; for (let i = 0; i <= N; i++) v.push(i / N, -1, i / N, 1);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); vao.n = (N + 1) * 2; return vao; })();
const COMA_COL = [0.86, 1.0, 0.88], DUST_COL = [1.0, 0.93, 0.80], ION_COL = [0.40, 0.62, 1.0];
const COMA_N = normLum(COMA_COL), DUST_N = normLum(DUST_COL), ION_N = normLum(ION_COL);

// position (km, ecliptic J2000) and velocity direction of a comet: c = [name, q, e, i, node, peri, tp, M1, K1]
function cometState(c, jd) {
  const q = c[1], e = c[2], dt = jd - c[6]; let xp, yp, vx, vy;
  if (e < 1 - 1e-7) {
    const a = q / (1 - e), n = Math.sqrt(GM_SUN_AU / (a * a * a)); let M = (n * dt) % (2 * Math.PI); if (M > Math.PI) M -= 2 * Math.PI; if (M < -Math.PI) M += 2 * Math.PI;
    const E = kepler(M, e), b = a * Math.sqrt(1 - e * e); xp = a * (Math.cos(E) - e); yp = b * Math.sin(E); vx = -a * Math.sin(E); vy = b * Math.cos(E);
  } else if (e <= 1 + 1e-7) {                                 // parabola: Barker's equation
    const W = 3 * Math.sqrt(GM_SUN_AU / (2 * q * q * q)) * dt, Y = Math.cbrt(W / 2 + Math.sqrt(W * W / 4 + 1)), s = Y - 1 / Y, nu = 2 * Math.atan(s), r = q * (1 + s * s);
    xp = r * Math.cos(nu); yp = r * Math.sin(nu); vx = -Math.sin(nu); vy = 1 + Math.cos(nu);
  } else {                                                  // hyperbola: e sinh H - H = M
    const a = q / (e - 1), n = Math.sqrt(GM_SUN_AU / (a * a * a)), M = n * dt; let H = Math.asinh(M / e);
    for (let k = 0; k < 40; k++) { const d = (e * Math.sinh(H) - H - M) / (e * Math.cosh(H) - 1); H -= d; if (Math.abs(d) < 1e-12) break; }
    const b = a * Math.sqrt(e * e - 1); xp = a * (e - Math.cosh(H)); yp = b * Math.sinh(H); vx = -a * Math.sinh(H); vy = b * Math.cosh(H);
  }
  const i = c[3] * D2R, O = c[4] * D2R, w = c[5] * D2R;
  return { p: orbitToEcl(xp, yp, i, O, w, AU), v: vnorm(orbitToEcl(vx, vy, i, O, w, 1)) };
}
// the comets in view this frame: position, apparent brightness, coma and tail sizes
let COMETNOW = [], cometJD = 0;
function updateComets(jd, C) {
  if (!COMETS.length) return;
  const refresh = Math.abs(jd - cometJD) > 0.02 || !COMETNOW.length;
  if (refresh) {
    cometJD = jd; COMETNOW = [];
    for (const c of COMETS) {
      if (c[1] > 12) continue;                               // perihelion beyond 12 AU: never active enough to see
      const s = cometState(c, jd), r = vlen(s.p) / AU; if (!(r < 8)) continue;
      const Mr = (c[7] ?? 15) + (c[8] ?? 10) * Math.log10(r);   // magnitude seen from 1 AU: M1 + K1 log r
      COMETNOW.push({ c, p: s.p, v: s.v, r, Mr, name: c[0] });
    }
  }
  for (const k of COMETNOW) {
    const rel = vsub(k.p, C); k.rel = rel; k.d = vlen(rel);
    k.m = k.Mr + 5 * Math.log10(Math.max(k.d / AU, 1e-9));
    k.J = Math.pow(10, -0.4 * (k.Mr + 26.74)) * AU * AU;    // intensity: irradiance at distance D is J / D^2 (D in km)
    const act = Math.pow(10, -0.1 * (k.Mr - 10)), tl = Math.pow(10, -0.15 * (k.Mr - 10));
    k.Rc = clamp(5e4 * act, 3e3, 2e6); k.Ld = clamp(2e6 * tl, 2e4, 1.6e8); k.active = k.r < 5;
  }
}
function drawComets(VP, B, pxAng) {
  if (!layers.comets || !COMETNOW.length) return;
  const ex = Math.exp(state.la ?? 0), dots = [];
  // tails and comae for comets close enough to show any extent
  let nT = 0;
  const vis = COMETNOW.filter(k => k.active && k.r < 4.5).sort((a, b) => a.m - b.m);
  for (const k of vis) {
    if (nT >= 40) break;
    const pxRc = k.Rc / k.d / pxAng, pxL = k.Ld / k.d / pxAng; if (pxL < 3) continue;
    const anti = vnorm(k.p), lagv = vscl(k.v, -1), perp = vsub(lagv, vscl(anti, vdot(lagv, anti))), K = vlen(perp) > 1e-6 ? vscl(vnorm(perp), 0.55) : [0, 0, 0];
    const rel = new Float32Array(k.rel);
    gl.useProgram(P_TAIL.p); let u = P_TAIL.u;
    gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uO, rel); gl.bindVertexArray(tailVAO);
    // dust tail: reflected sunlight, curved, broadening
    gl.uniform3fv(u.uAx, anti); gl.uniform3fv(u.uK, K); gl.uniform1f(u.uLen, k.Ld); gl.uniform1f(u.uW0, k.Rc * 0.12); gl.uniform1f(u.uW1, k.Ld * 0.04);
    gl.uniform1f(u.uJ, k.J * 0.45 * state.pre); gl.uniform1f(u.uDecay, 0.2); gl.uniform3fv(u.uCol, DUST_N); gl.drawArrays(gl.TRIANGLE_STRIP, 0, tailVAO.n);
    // ion tail: CO+ glowing in the solar wind, straight and narrow, longer
    gl.uniform3fv(u.uK, [0, 0, 0]); gl.uniform1f(u.uLen, k.Ld * 1.6); gl.uniform1f(u.uW0, k.Rc * 0.15); gl.uniform1f(u.uW1, k.Ld * 0.025);
    gl.uniform1f(u.uJ, k.J * 0.10 * state.pre); gl.uniform1f(u.uDecay, 0.45); gl.uniform3fv(u.uCol, ION_N); gl.drawArrays(gl.TRIANGLE_STRIP, 0, tailVAO.n);
    if (pxRc > 1.5) {
      gl.useProgram(P_COMA.p); u = P_COMA.u;
      gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uO, rel); gl.uniform3fv(u.uRt, B.R); gl.uniform3fv(u.uUp, B.U); gl.uniform1f(u.uRc, k.Rc);
      gl.uniform1f(u.uJ, k.J * 0.35 * clamp((pxRc - 1.5) / 3, 0, 1) * state.pre); gl.uniform3fv(u.uCol, COMA_N); gl.uniform1f(u.uPx, Math.min(0.5, 1 / pxRc)); gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    k.cf = clamp((pxRc - 1.5) / 3, 0, 1); k.tail = true; nT++;
  }
  // every comet as a point of light (its coma unresolved), as bright as it is, with a faint floor so active ones can be found
  const pxSr = pxAng * pxAng;
  for (const k of COMETNOW) {
    // flux shares: central condensation 0.2, coma 0.35, dust tail 0.35, ion tail 0.1 (whatever is not drawn extended stays in the point)
    const E = Math.pow(10, -0.4 * (k.m + 26.74)) * (k.tail ? 0.2 + 0.35 * (1 - k.cf) : 1);
    const f = (E / pxSr + (k.active ? state.dotFloor * ex * 1.2 : 0)) * state.pre;
    if (f < 1e-30) continue;
    dots.push(k.rel[0], k.rel[1], k.rel[2], COMA_N[0] * f, COMA_N[1] * f, COMA_N[2] * f);
    k.tail = false; k.cf = 0;
  }
  if (!dots.length) return;
  gl.useProgram(P_DOT.p); const u = P_DOT.u; gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform1f(u.uSize, 7);
  gl.bindBuffer(gl.ARRAY_BUFFER, dotBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(dots), gl.DYNAMIC_DRAW);
  gl.bindVertexArray(dotVAO); gl.drawArrays(gl.POINTS, 0, dots.length / 6);
}

// a comet the camera can fly to: a light-weight body whose position follows the comet's conic every frame
const COMETBODY = new Map();
function cometBody(name) {
  let b = COMETBODY.get(name); if (b) return b;
  const c = COMETS.find(x => x[0] === name); if (!c) return null;
  b = { id: 'c:' + name, name, kind: 'comet', parent: 10, R: 5, radii: [5, 5, 5], p: 0.04, photo: 'lunar', col: [0.5, 0.5, 0.5], children: [], M: [1, 0, 0, 0, 1, 0, 0, 0, 1],
    pos: [0, 0, 0], rel: new Float32Array(3), dist: 1, pxR: 0, comet: c, facts: { 'Perihelion distance': c[1].toFixed(3) + ' AU', 'Eccentricity': c[2].toFixed(4) + (c[2] >= 1 ? ' (unbound: it will leave the Solar System)' : ''), 'Inclination': c[3].toFixed(2) + '°', 'Perihelion date': new Date((c[6] - 2440587.5) * 86400000).toISOString().slice(0, 10), 'Total magnitude law': 'm = ' + c[7] + ' + 5 log Δ + ' + (c[8] ?? 10) + ' log r' } };
  COMETBODY.set(name, b); return b;
}
function updateCometBodies(jd, C) {
  for (const b of COMETBODY.values()) {
    const s = cometState(b.comet, jd); b.pos = s.p; const r = vsub(b.pos, C); b.rel = new Float32Array(r); b.dist = vlen(r);
    const k = COMETNOW.find(x => x.c === b.comet); b.k = k || null; b.onScreen = true;
  }
}

// ---------------------------------------------------------------- small bodies with their real shapes
// Shape models from spacecraft (Bennu: OSIRIS-REx, Itokawa: Hayabusa, Eros: NEAR Shoemaker, Vesta: Dawn) and from radar,
// drawn as meshes when they are big enough on screen, with the same Lunar-Lambert photometry as the other airless worlds.
const VS_MESH = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP; layout(location = 1) in vec3 aN;
uniform vec3 uC; uniform mat3 uM; uniform float uS;
out vec3 vW; out vec3 vN; out vec3 vB;
void main() { vec3 pb = aP * uS; vB = pb; vW = uC + uM * pb; vN = uM * aN; gl_Position = project(vW); }`;
const FS_MESH = GLSL_HEAD + `
in vec3 vW; in vec3 vN; in vec3 vB; out vec4 o;
uniform vec3 uSun; uniform float uE; uniform float uAlb; uniform vec3 uCol; uniform vec4 uL; uniform float uPre;
uniform sampler2D uTex; uniform int uHasTex; uniform vec2 uMap; uniform int uGray;
uniform vec3 uC; uniform highp sampler2DShadow uShadow; uniform int uHasShadow; uniform vec3 uLx; uniform vec3 uLy; uniform vec3 uLz; uniform float uRmax;
// cast shadows: the body seen from the Sun in a depth map, compared with 3x3 percentage-closer filtering
float castShadow(vec3 q, vec3 N) {
  if (uHasShadow == 0) return 1.0;
  vec3 ls = vec3(dot(q, uLx), dot(q, uLy), dot(q, uLz)) / uRmax;
  vec3 sc = vec3(ls.xy * 0.5 + 0.5, 0.5 - 0.5 * ls.z);
  float bias = 0.0015 + 0.004 * (1.0 - max(dot(N, uLz), 0.0)); float sum = 0.0; vec2 px = vec2(1.0 / 2048.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) sum += texture(uShadow, vec3(sc.xy + vec2(x, y) * px, sc.z - bias));
  return sum / 9.0;
}
float lunarL(float a) { float d = a * 57.29578; return clamp(uL.x + uL.y * d + uL.z * d * d + uL.w * d * d * d, 0.0, 1.0); }
void main() {
  vec3 V = -normalize(vW), L = normalize(uSun - vW);
  vec3 Nf = normalize(cross(dFdx(vW), dFdy(vW))); if (dot(Nf, V) < 0.0) Nf = -Nf;     // the facet, for crisp relief
  vec3 N = normalize(mix(normalize(vN), Nf, 0.35));
  float mu0 = max(dot(N, L), 0.0), mu = max(dot(N, V), 0.0), ph = acos(clamp(dot(L, V), -1.0, 1.0));
  float Lp = lunarL(ph), surge = 1.0 + 0.45 / (1.0 + tan(ph * 0.5) / 0.06);
  float IF = (Lp * 2.0 * mu0 / (mu0 + mu + 1e-4) + (1.0 - Lp) * mu0) * surge;
  vec3 alb = uCol;
  if (uHasTex == 1) {                                        // a global map, looked up by planetocentric latitude and longitude
    vec3 d = normalize(vB); float lat = asin(clamp(d.z, -1.0, 1.0)), lon = atan(d.y, d.x);
    vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI), u2 = vec2(fract(uv.x + 0.5) - 0.5, uv.y);
    vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(u2), dy2 = dFdy(u2);
    if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
    vec3 t = textureGrad(uTex, uv, dx, dy).rgb; alb = (uGray == 1 ? t.rrr : t) * uCol;
  }
  vec3 col = alb * uAlb * IF * uE / PI * castShadow(vW - uC, N);
  o = vec4(min(col * uPre, vec3(6.0e4)), 0.0);
  gl_FragDepth = logDepth(length(vW));
}`;
const P_MESH = prog(VS_MESH, FS_MESH);
const VS_SHADOW = `#version 300 es
layout(location = 0) in vec3 aP; uniform mat3 uM; uniform float uS; uniform vec3 uLx; uniform vec3 uLy; uniform vec3 uLz; uniform float uRmax;
void main() { vec3 q = uM * (aP * uS); vec3 ls = vec3(dot(q, uLx), dot(q, uLy), dot(q, uLz)) / uRmax; gl_Position = vec4(ls.xy, -ls.z, 1.0); }`;
const FS_SHADOW = `#version 300 es
precision mediump float; out vec4 o; void main() { o = vec4(1.0); }`;
const P_SHADOW = prog(VS_SHADOW, FS_SHADOW);
const SHADOW = (() => {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT32F, 2048, 2048, 0, gl.DEPTH_COMPONENT, gl.FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0);
  const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return ok ? { t, f } : null;
})();
// the light-space basis for a body: z toward the Sun
function lightBasis(b) { const Lz = vnorm(vscl(b.pos, -1)), up = Math.abs(Lz[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0], Lx = vnorm(vcross(up, Lz)), Ly = vcross(Lz, Lx); return { Lx, Ly, Lz }; }
function renderShadow(b, m, lb) {
  if (!SHADOW) return false;
  const prevFB = gl.getParameter(gl.FRAMEBUFFER_BINDING), vp = gl.getParameter(gl.VIEWPORT);
  gl.bindFramebuffer(gl.FRAMEBUFFER, SHADOW.f); gl.viewport(0, 0, 2048, 2048); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  const u = P_SHADOW.u; gl.useProgram(P_SHADOW.p);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform1f(u.uS, m.s); gl.uniform3fv(u.uLx, lb.Lx); gl.uniform3fv(u.uLy, lb.Ly); gl.uniform3fv(u.uLz, lb.Lz); gl.uniform1f(u.uRmax, m.s * 1.8);
  gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, m.type, 0); gl.bindVertexArray(null);
  gl.bindFramebuffer(gl.FRAMEBUFFER, prevFB); gl.viewport(vp[0], vp[1], vp[2], vp[3]); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND);
  return true;
}
const MESHES = new Map();
function meshFor(b) {
  if (!b.shape) return null;
  let m = MESHES.get(b.id); if (m) return m.ready ? m : null;
  m = { ready: false }; MESHES.set(b.id, m);
  loadBin(b.shape.url).then(buf => {
    const h = new Int32Array(buf, 0, 2), nv = h[0], nt = h[1], s = new Float32Array(buf, 8, 1)[0];
    const pos = new Int16Array(buf, 12, nv * 3), nrm = new Int8Array(buf, 12 + nv * 6, nv * 4);
    const off = 12 + nv * 10, idx = nv >= 65536 ? new Uint32Array(buf.slice(off, off + nt * 12)) : new Uint16Array(buf.slice(off, off + nt * 6));
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const pb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, pb); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 6, 0);
    const nb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, nb); gl.bufferData(gl.ARRAY_BUFFER, nrm, gl.STATIC_DRAW); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 4, 0);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    Object.assign(m, { vao, n: nt * 3, type: nv >= 65536 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, s, ready: true });
  }).catch(e => console.warn('shape', b.name, e));
  return null;
}
function drawMesh(b, m, VP) {
  const lb = lightBasis(b), sh = b.pxR > 25 && renderShadow(b, m, lb);
  const P = P_MESH, u = P.u; gl.useProgram(P.p);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, sh ? SHADOW.t : null); gl.uniform1i(u.uShadow, 1); gl.uniform1i(u.uHasShadow, sh ? 1 : 0);
  gl.uniform3fv(u.uLx, lb.Lx); gl.uniform3fv(u.uLy, lb.Ly); gl.uniform3fv(u.uLz, lb.Lz); gl.uniform1f(u.uRmax, m.s * 1.8);
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, b.rel); gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform1f(u.uS, m.s);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uE, Math.pow(AU / Math.max(vlen(b.pos), 1), 2) * sunlightAt(b)); gl.uniform1f(u.uPre, state.pre);
  const Lp = b.L || [1, -0.019, 0.000242, -0.00000146]; gl.uniform4f(u.uL, Lp[0], Lp[1], Lp[2], Lp[3]);
  const tA = layerTex(b, 'albedo', b.pxR), conv = (b.tex && b.tex.albedo) || {};
  let alb = b.p / 1.45; if (tA && conv.mean) alb /= conv.mean;
  const cn = b.colN || (b.colN = normLum(b.col));
  gl.uniform1f(u.uAlb, alb); gl.uniform3fv(u.uCol, tA ? (conv.gray ? cn : [1, 1, 1]) : cn);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tA ? tA.t : white); gl.uniform1i(u.uTex, 0); gl.uniform1i(u.uHasTex, tA ? 1 : 0);
  gl.uniform2f(u.uMap, conv.lon0 ?? -180, conv.east ?? 1); gl.uniform1i(u.uGray, conv.gray ? 1 : 0);
  gl.disable(gl.CULL_FACE);                                  // both sides: decimation can flip a sliver, depth sorts it out
  gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, m.type, 0); gl.bindVertexArray(null);
  gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT);
}

// ---------------------------------------------------------------- atmospheres: precomputed transmittance and multiple scattering
// Per atmosphere, two small tables made on the GPU when the world first comes into view (Bruneton & Neyret 2008, in the form
// of Hillaire 2020): the transmittance from any height and direction to space, T(r, mu) (Bruneton's parameterisation,
// 256 x 64), and the light scattered any number of times, Psi_ms(h, mu_s) (32 x 32): second-order light L2 from an
// isotropic integral over all directions, and f_ms, the fraction re-scattered, summed as the series 1 + f + f^2 ... = 1/(1 - f).
const ATMO_GLSL = `
uniform vec4 uA0; uniform vec3 uBR; uniform vec3 uBM; uniform vec3 uAM; uniform vec4 uA1; uniform vec3 uOZ; uniform float uGAlb;
vec3 densAt(float h) { return vec3(exp(-h / uA0.z), exp(-h / uA0.w), max(0.0, 1.0 - abs(h - uA1.y) / max(uA1.z, 1.0))); }
vec3 extinct(vec3 d) { return uBR * d.x + (uBM + uAM) * d.y + uOZ * d.z; }
vec2 raySph(vec3 ro, vec3 rd, float R) { float b = dot(ro, rd); vec3 pm = ro - rd * b; float h = R * R - dot(pm, pm); if (h < 0.0) return vec2(1e30, -1e30); h = sqrt(h); return vec2(-b - h, -b + h); }
float distTop(float r, float mu) { return max(0.0, -r * mu + sqrt(max(0.0, r * r * (mu * mu - 1.0) + uA0.y * uA0.y))); }
`;
const FS_TRLUT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o;` + ATMO_GLSL + `
void main() {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg);
  float rho = H * vUV.y, r = sqrt(rho * rho + Rg * Rg), dmin = Rt - r, dmax = rho + H, d = dmin + vUV.x * (dmax - dmin);
  float mu = d == 0.0 ? 1.0 : clamp((H * H - rho * rho - d * d) / (2.0 * r * d), -1.0, 1.0);
  vec3 acc = vec3(0.0); const int N = 48; float ds = d / float(N);
  for (int i = 0; i < N; i++) { float s = ds * (float(i) + 0.5); float ri = sqrt(r * r + s * s + 2.0 * r * mu * s); acc += densAt(ri - Rg) * ds; }
  o = vec4(exp(-extinct(acc)), 1.0);
}`;
const FS_MSLUT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uTr;` + ATMO_GLSL + `
vec3 trans(float r, float mu) {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg), rho = sqrt(max(0.0, r * r - Rg * Rg));
  float d = distTop(r, mu), dmin = Rt - r, dmax = rho + H;
  return texture(uTr, vec2((d - dmin) / max(dmax - dmin, 1e-6), rho / H)).rgb;
}
void main() {
  float Rg = uA0.x, Rt = uA0.y, h = vUV.y * (Rt - Rg), r = Rg + h, mus = vUV.x * 2.0 - 1.0;
  vec3 ro = vec3(0.0, 0.0, r), L = vec3(sqrt(max(0.0, 1.0 - mus * mus)), 0.0, mus);
  vec3 L2 = vec3(0.0), fms = vec3(0.0);
  const int ND = 64, NS = 24;
  for (int k = 0; k < ND; k++) {                           // a Fibonacci sphere of directions
    float z = 1.0 - (float(k) + 0.5) * 2.0 / float(ND), ph = float(k) * 2.39996323, sz = sqrt(1.0 - z * z);
    vec3 rd = vec3(sz * cos(ph), sz * sin(ph), z);
    vec2 tg = raySph(ro, rd, Rg), tt = raySph(ro, rd, Rt);
    bool ground = tg.x > 0.0; float tmax = ground ? tg.x : max(tt.y, 0.0);
    float ds = tmax / float(NS); vec3 T = vec3(1.0);
    for (int i = 0; i < NS; i++) {
      vec3 p = ro + rd * (ds * (float(i) + 0.5)); float rp = length(p); vec3 d = densAt(rp - Rg);
      vec3 sig = uBR * d.x + uBM * d.y, ext = extinct(d), Ts = exp(-ext * ds);
      float muS = dot(p, L) / rp;
      vec2 tgs = raySph(p, L, Rg); float vis = (tgs.y > 0.0 && tgs.x > 0.0 && tgs.x < 1e29) ? 0.0 : 1.0;
      vec3 Tsun = trans(rp, muS) * vis;
      vec3 S = sig * Tsun / (4.0 * PI), Sint = (S - S * Ts) / max(ext, vec3(1e-9));
      L2 += T * Sint; fms += T * (sig - sig * Ts) / max(ext, vec3(1e-9));
      T *= Ts;
    }
    if (ground) { vec3 pg = ro + rd * tmax; float muG = dot(normalize(pg), L); L2 += T * trans(Rg, muG) * max(muG, 0.0) * uGAlb / PI; }
  }
  L2 /= float(ND); fms /= float(ND);
  o = vec4(L2 / (1.0 - fms), 1.0);
}`;
const P_TRLUT = prog(VS_QUAD, GLSL_HEAD + FS_TRLUT.replace('#version 300 es\nprecision highp float;', '')), P_MSLUT = prog(VS_QUAD, GLSL_HEAD + FS_MSLUT.replace('#version 300 es\nprecision highp float;', ''));
function atmoUniforms(u, b, atm) {
  const R0 = b.R + (b.cloudTop || 0);
  gl.uniform4f(u.uA0, R0, R0 + atm.top, atm.hR, atm.hM); gl.uniform3fv(u.uBR, atm.bR); gl.uniform3fv(u.uBM, atm.bM); gl.uniform3fv(u.uAM, atm.aM);
  gl.uniform4f(u.uA1, atm.g, atm.ozH || 25, atm.ozW || 15, 1); gl.uniform3fv(u.uOZ, atm.oz || [0, 0, 0]);
  if (u.uGAlb) gl.uniform1f(u.uGAlb, atm.ground ?? Math.min(0.6, b.p));
}
function atmoLUT(b) {
  const atm = b.atmo; if (!atm || !HDR) return null;
  if (atm._lut) return atm._lut;
  const tr = target(256, 64, gl.LINEAR), ms = target(32, 32, gl.LINEAR);
  gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
  gl.bindFramebuffer(gl.FRAMEBUFFER, tr.f); gl.viewport(0, 0, 256, 64); gl.useProgram(P_TRLUT.p); atmoUniforms(P_TRLUT.u, b, atm); quad();
  gl.bindFramebuffer(gl.FRAMEBUFFER, ms.f); gl.viewport(0, 0, 32, 32); gl.useProgram(P_MSLUT.p); atmoUniforms(P_MSLUT.u, b, atm);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tr.t); gl.uniform1i(P_MSLUT.u.uTr, 0); quad();
  for (const t of [tr.t, ms.t]) { gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  atm._lut = { tr: tr.t, ms: ms.t };
  return atm._lut;
}

// ---------------------------------------------------------------- the Sun's magnetic field and the solar wind
// From prep/sun_field.py: a potential-field source-surface model (PFSS) of the corona computed from today's SDO/HMI
// magnetogram (J = 0 below a source surface at 2.5 solar radii, spherical harmonics to l = 60); its field lines - closed
// loops (filled with plasma in hydrostatic equilibrium, Rosner-Tucker-Vaiana scaling, lit in each AIA channel through
// the AIA temperature responses) and the open field of the coronal holes - and the solar wind: Wang-Sheeley-Arge speeds
// at the source surface carried out along Parker spirals, with the heliospheric current sheet ("ballerina skirt").
// Everything is in the Sun's turning (Carrington) frame, so it turns with the Sun.
const VS_FLD = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP; layout(location = 1) in vec4 aC;
uniform vec3 uO; uniform mat3 uM; uniform float uS; uniform float uR0; uniform float uR1;
out vec4 vC; out vec3 vP;
void main() {
  vec3 b = aP * uS; vec3 w = uO + uM * b; vP = w; vC = aC;
  // spirals: fade in beyond the source surface and out past ~2 AU
  float r = length(aP) * uS / 695700.0; if (uR0 > 0.0) vC.a *= smoothstep(uR0 * 0.9, uR0 * 1.6, r) * (1.0 - smoothstep(uR1 * 0.6, uR1, r));
  gl_Position = project(w);
}`;
const FS_FLD = GLSL_HEAD + `
in vec4 vC; in vec3 vP; out vec4 o; uniform float uGain; uniform vec3 uSunC; uniform float uSunR; uniform float uDisc;
void main() {
  vec3 u = normalize(vP); float tc = dot(uSunC, u), b2 = dot(uSunC, uSunC) - tc * tc;
  float disc = (b2 < uSunR * uSunR && tc - sqrt(max(uSunR * uSunR - b2, 0.0)) > length(vP)) ? uDisc : 1.0;
  float a = vC.a * disc; o = vec4(vC.rgb * uGain * a, a); gl_FragDepth = logDepth(length(vP));
}`;
// coronal loops as glowing tubes: each segment a ribbon turned to the camera, a Gaussian across, optically thin (additive)
const VS_LOOP = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aA; layout(location = 1) in vec3 aB; layout(location = 2) in vec4 aEA; layout(location = 3) in vec4 aEB;
uniform vec3 uO; uniform mat3 uM; uniform float uS; uniform float uHW; uniform int uCh; uniform float uPx;
out float vE; out float vX; out vec3 vP; out vec3 vQ; out float vR;
float dec(float x) { return x <= 0.0 ? 0.0 : exp2((x * 9.0 - 8.0) * 3.321928); }
void main() {
  float ea = aEA[uCh], eb = aEB[uCh];
  if (ea <= 0.0 || eb <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vE = 0.0; vX = 0.0; vP = vec3(0.0); vQ = vec3(0.0); vR = 1.0; return; }
  vec3 A = uO + uM * (aA * uS), B = uO + uM * (aB * uS);
  int k = gl_VertexID; vec3 c = k < 2 ? A : B;
  vec3 d = B - A; d = dot(d, d) > 0.0 ? normalize(d) : vec3(1.0, 0.0, 0.0);
  vec3 sd = cross(d, c); sd = dot(sd, sd) > 0.0 ? normalize(sd) : vec3(0.0, 1.0, 0.0);
  float hw = max(uHW, length(c) * uPx * 0.7);             // at least ~1 px across; the light spreads, its total stays
  float s = (k == 0 || k == 2) ? -1.0 : 1.0;
  vec3 w = c + sd * s * hw * 2.0;
  vX = s * 2.0; vR = uHW / hw; vE = (k < 2 ? dec(ea) : dec(eb)) * vR; vP = w; vQ = (k < 2 ? aA : aB) * uS;
  gl_Position = project(w);
}`;
const FS_LOOP = GLSL_HEAD + `
in float vE; in float vX; in vec3 vP; in vec3 vQ; in float vR; out vec4 o;
uniform vec3 uLut[32]; uniform float uK; uniform vec3 uSunC; uniform float uSunR; uniform float uOff;
void main() {
  // a loop is a bundle of thinner strands (TRACE, Hi-C: ~0.2-1.5 Mm), each heated in its own time, so their brightness
  // varies along the loop and from strand to strand; seen from afar they merge into one smooth loop
  float g0 = exp(-vX * vX * 1.4), st = 0.0;
  for (int k = 0; k < 4; k++) {
    float xk = -1.2 + 0.8 * float(k), fk = 1.0 + 0.37 * float(k);
    float wk = 0.5 + 0.5 * sin(dot(vQ, vec3(0.62, -0.48, 0.61)) * fk / 7000.0 + float(k) * 2.1 + 0.8 * sin(dot(vQ, vec3(-0.3, 0.7, 0.2)) / 4000.0 * fk));
    st += wk * exp(-(vX - xk) * (vX - xk) * 7.0);
  }
  float e = vE * mix(g0, 0.55 * st + 0.3 * g0, clamp(vR * 1.5 - 0.5, 0.0, 1.0)) * 0.6;
  // in front of the disc, SDO's map already holds most of this loop's light; above the limb the loop fills in where
  // SDO's own image of the corona is not shown (seen from other directions)
  vec3 u = normalize(vP); float tc = dot(uSunC, u), b2 = dot(uSunC, uSunC) - tc * tc;
  float disc = (b2 < uSunR * uSunR && tc - sqrt(max(uSunR * uSunR - b2, 0.0)) > length(vP)) ? 1.0 : 0.0;
  e *= mix(uOff, 0.05, disc);
  // the colour SDO's table gives this channel at the brightness shown
  float t = clamp((log2(max(e, 1e-7)) + 14.0) / 15.0, 0.0, 1.0) * 31.0; int i = int(t);
  vec3 cl = mix(uLut[i], uLut[min(i + 1, 31)], fract(t));
  o = vec4(cl * e * uK, 0.0); gl_FragDepth = logDepth(length(vP));
}`;
const P_FLD = prog(VS_FLD, FS_FLD), P_LOOP = prog(VS_LOOP, FS_LOOP);
const FIELD = { state: 'idle' };
async function loadField() {
  const S = TEXMAN['10'], F = S && S.field; if (!F || !F.url || FIELD.state !== 'idle') return; FIELD.state = 'loading';
  try {
    const buf = await loadBin(F.url), I = F.index;
    const arr = (n) => { const [o, l, dt] = I[n]; const T = { int16: Int16Array, uint16: Uint16Array, uint32: Uint32Array, float32: Float32Array, int8: Int8Array, uint8: Uint8Array }[dt]; return new T(buf, o, l / T.BYTES_PER_ELEMENT); };
    const LP = arr('loopP'), LE = arr('loopE'), LO = arr('loopO'), LT = arr('loopT'), OP = arr('openP'), OO = arr('openO'), OPol = arr('openPol');
    const nL = LO.length - 1;
    // 1) loops as ribbon segments: a separator vertex (brightness 0) between loops kills the segment joining them
    const nv = LP.length / 3 + nL, P2 = new Int16Array(nv * 3), E2 = new Uint16Array(nv * 4);
    let w = 0;
    for (let i = 0; i < nL; i++) {
      for (let j = LO[i]; j < LO[i + 1]; j++, w++) { P2.set(LP.subarray(3 * j, 3 * j + 3), 3 * w); E2.set(LE.subarray(4 * j, 4 * j + 4), 4 * w); }
      P2.set(LP.subarray(3 * (LO[i + 1] - 1), 3 * LO[i + 1]), 3 * w); w++;                     // separator (E = 0)
    }
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const bp = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.bufferData(gl.ARRAY_BUFFER, P2, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 6, 0); gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.SHORT, true, 6, 6); gl.vertexAttribDivisor(1, 1);
    const be = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, be); gl.bufferData(gl.ARRAY_BUFFER, E2, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_SHORT, true, 8, 0); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.UNSIGNED_SHORT, true, 8, 8); gl.vertexAttribDivisor(3, 1);
    FIELD.loops = { vao, n: nv - 1 };
    // 2) field lines to draw: closed loops (warm white, brighter the hotter) and open field (green away from the Sun,
    //    magenta toward it), as line strips with primitive restart
    const nAll = LP.length / 3 + OP.length / 3, PA = new Int16Array(nAll * 3), CA = new Uint8Array(nAll * 4); PA.set(LP); PA.set(OP, LP.length);
    const idx = []; const RS = 0xFFFFFFFF;
    // (one loop in three and one open line in two: the field's shape reads better than a thicket)
    for (let i = 0; i < nL; i += 3) {
      const t = Math.min(1, Math.max(0, (LT[i] - 0.8) / 2.5)), c = [255, Math.round(236 - 60 * t), Math.round(190 - 120 * t), Math.round(55 + 60 * t)];
      for (let j = LO[i]; j < LO[i + 1]; j++) { CA.set(c, 4 * j); idx.push(j); } idx.push(RS);
    }
    const off = LP.length / 3;
    for (let i = 0; i < OO.length - 1; i += 2) {
      const c = OPol[i] > 0 ? [70, 255, 110, 120] : [255, 80, 220, 120];
      for (let j = OO[i]; j < OO[i + 1]; j++) { CA.set(c, 4 * (off + j)); idx.push(off + j); } idx.push(RS);
    }
    const vl = gl.createVertexArray(); gl.bindVertexArray(vl);
    const b1 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b1); gl.bufferData(gl.ARRAY_BUFFER, PA, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 0, 0);
    const b2 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b2); gl.bufferData(gl.ARRAY_BUFFER, CA, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 0, 0);
    const bi = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bi); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(idx), gl.STATIC_DRAW);
    FIELD.lines = { vao: vl, n: idx.length };
    // 3) the solar wind: Parker spirals (coloured by the field's sense, brighter the faster) and the current sheet
    const SP = arr('spiP'), SN = arr('spiN')[0], SV = arr('spiV'), SPol = arr('spiPol'), nS = SV.length;
    const SC = new Uint8Array(nS * SN * 4), sidx = [];
    // the spirals in the Sun's equatorial plane every 30 deg, and fainter ones at +-30 deg latitude every 60 deg
    const SLat = [], nPer = [];
    for (const la of [-30, -15, 0, 15, 30]) { const n = la === 0 ? 48 : 24; for (let k = 0; k < n; k++) SLat.push([la, k, n]); }
    for (let i = 0; i < nS; i++) {
      const [la, k, n] = SLat[i] || [0, 0, 48]; if (la === 0 ? k % 4 : (Math.abs(la) !== 30 || k % 4)) continue;
      const a = Math.round((la === 0 ? 70 : 35) + (la === 0 ? 130 : 60) * Math.min(1, Math.max(0, (SV[i] - 280) / 400))), c = SPol[i] > 0 ? [70, 255, 110, a] : [255, 80, 220, a];
      for (let j = 0; j < SN; j++) { SC.set(c, 4 * (i * SN + j)); sidx.push(i * SN + j); } sidx.push(RS);
    }
    const HC = arr('hcs'), nh = HC.length / 3, hs = [];
    for (let i = 0; i < nh; i++) hs.push([HC[3 * i], HC[3 * i + 1], HC[3 * i + 2]]);
    hs.sort((p, q) => p[1] - q[1]);
    // the sheet: neighbouring points of the neutral line (in longitude, close in latitude) joined, each carried out
    // along its own spiral; drawn as a faint mesh of lines across and along the sheet
    const rr = [], N = SN, rs = F.rss, rau = F.rau, om = F.om;
    for (let j = 0; j < N; j++) rr.push(rs * Math.pow(2.2 * rau / rs, j / (N - 1)));
    const spiralPt = (la, lo, v, r) => { const L = lo * D2R - om * (r - rs) * 695700 / v, B = la * D2R; return [r * Math.cos(B) * Math.cos(L), r * Math.cos(B) * Math.sin(L), r * Math.sin(B)]; };
    const HP = [], HCol = [], hidx = [], tidx = [];
    const add = (p, a) => { HP.push(p[0], p[1], p[2]); HCol.push(190, 150, 255, a); return HP.length / 3 - 1; };
    // the current sheet: the neutral line followed into branches (from one longitude to the next, the nearest crossing),
    // each point carried out along a Parker spiral at the speed of the slow wind around the sheet, smoothed along it (the
    // kinematic model cannot keep sharp speed jumps: faster wind runs into slower and the sheet's folds even out,
    // Pizzo 1978). Drawn as a faint warped surface - the "ballerina skirt" - with the lines where it cuts 0.5, 1 and
    // 1.5 AU (each crossing of Earth's orbit is a sector boundary) and a few of its spiral generators
    const cols = new Map();
    for (const q of hs) { const k = Math.round(q[1] * 10); if (!cols.has(k)) cols.set(k, []); cols.get(k).push(q); }
    const keys = [...cols.keys()].sort((x, y) => x - y), branches = []; let act = [];
    for (const k of keys) {
      const pts = cols.get(k).sort((x, y) => x[0] - y[0]), used = new Set(), next = [];
      for (const br of act) {
        const last = br[br.length - 1]; let bi = -1, bd = 10;
        pts.forEach((q, i) => { const d = Math.abs(q[0] - last[0]); if (!used.has(i) && d < bd) { bd = d; bi = i; } });
        if (bi >= 0) { used.add(bi); br.push(pts[bi]); next.push(br); } else branches.push(br);
      }
      pts.forEach((q, i) => { if (!used.has(i)) next.push([q]); });
      act = next;
    }
    branches.push(...act);
    // join branches across the date line
    const lo0 = keys[0] / 10, lo1 = keys[keys.length - 1] / 10;
    for (const e of branches) {
      if (!e.length || Math.abs(e[e.length - 1][1] - lo1) > 0.5) continue;
      const j = branches.findIndex(f => f !== e && f.length && Math.abs(f[0][1] - lo0) < 0.5 && Math.abs(f[0][0] - e[e.length - 1][0]) < 10);
      if (j >= 0) { for (const q of branches[j]) e.push([q[0], q[1] + 360, q[2]]); branches[j] = []; }
    }
    for (const br of branches) {
      if (br.length < 4) continue;
      const vs = br.map((q, i) => { let t = 0, n = 0; for (let k = Math.max(0, i - 15); k <= Math.min(br.length - 1, i + 15); k++) { t += br[k][2]; n++; } return Math.min(t / n, 450); });
      const J = [], i0 = [];
      for (let j = 0; j < N; j += 3) J.push(j); if (J[J.length - 1] !== N - 1) J.push(N - 1);
      for (let i = 0; i < br.length; i++) { i0.push(HP.length / 3); for (const j of J) add(spiralPt(br[i][0], br[i][1], vs[i], rr[j]), 16); }
      for (let i = 0; i + 1 < br.length; i++) for (let m = 0; m + 1 < J.length; m++) {
        const a0 = i0[i] + m, a1 = i0[i + 1] + m; tidx.push(a0, a1, a0 + 1, a1, a1 + 1, a0 + 1);
      }
      for (const au of [0.5, 1.0, 1.5]) { for (let i = 0; i < br.length; i++) hidx.push(add(spiralPt(br[i][0], br[i][1], vs[i], au * rau), 120)); hidx.push(RS); }
      for (let i = 0; i < br.length; i += 20) { for (let j = 0; j < N; j++) hidx.push(add(spiralPt(br[i][0], br[i][1], vs[i], rr[j]), 45)); hidx.push(RS); }
    }
    const vs = gl.createVertexArray(); gl.bindVertexArray(vs);
    const sAll = new Float32Array(SP.length + HP.length); sAll.set(SP); sAll.set(HP, SP.length);
    const cAll = new Uint8Array(SC.length + HCol.length); cAll.set(SC); cAll.set(HCol, SC.length);
    const s1 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, s1); gl.bufferData(gl.ARRAY_BUFFER, sAll, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const s2 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, s2); gl.bufferData(gl.ARRAY_BUFFER, cAll, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 0, 0);
    const base = SP.length / 3, all = sidx.concat(hidx.map(k => k === RS ? RS : k + base));
    const s3 = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, s3); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(all), gl.STATIC_DRAW);
    FIELD.wind = { vao: vs, n: all.length };
    const vt = gl.createVertexArray(); gl.bindVertexArray(vt);
    gl.bindBuffer(gl.ARRAY_BUFFER, s1); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, s2); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 0, 0);
    const s4 = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, s4); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(tidx.map(k => k + base)), gl.STATIC_DRAW);
    FIELD.sheet = { vao: vt, n: tidx.length };
    gl.bindVertexArray(null);
    // the wind-speed grid on the source surface, for the speed reaching Earth now
    FIELD.vss = arr('vss'); FIELD.F = F; FIELD.lut = F.lut || {};
    // for the white-light corona: each direction's angular distance to the current sheet (the source-surface neutral line)
    {
      const W = 180, H = 90, D = new Uint8Array(W * H), P = hs.map(([la, lo]) => { const a = la * D2R, o = lo * D2R; return [Math.cos(a) * Math.cos(o), Math.cos(a) * Math.sin(o), Math.sin(a)]; });
      for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
        const la = (90 - (j + 0.5) * 2) * D2R, lo = (-180 + (i + 0.5) * 2) * D2R, v = [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)];
        let best = -1; for (const q of P) { const c = v[0] * q[0] + v[1] * q[1] + v[2] * q[2]; if (c > best) best = c; }
        D[j * W + i] = Math.round(Math.min(1, Math.acos(Math.min(1, best)) / 1.2) * 255);
      }
      gl.activeTexture(gl.TEXTURE16); const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, W, H, 0, gl.RED, gl.UNSIGNED_BYTE, D); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      FIELD.corTex = t;
    }
    FIELD.state = 'ready';
  } catch (e) { console.warn('field', e); FIELD.state = 'failed'; }
}
// the wind reaching Earth now, in this model: the spiral that passes through Earth (in the Sun's turning frame)
function windAtEarth() {
  const F = FIELD.F, sun = BYID.get(10), E = BYID.get(399); if (!F || !FIELD.vss || !sun || !sun.M || !E) return null;
  const d = vsub(E.pos, sun.pos), Mt = sun.M, b = [Mt[0] * d[0] + Mt[3] * d[1] + Mt[6] * d[2], Mt[1] * d[0] + Mt[4] * d[1] + Mt[7] * d[2], Mt[2] * d[0] + Mt[5] * d[1] + Mt[8] * d[2]];
  const r = vlen(b) / 695700, lat = Math.asin(b[2] / vlen(b)) / D2R, lon = Math.atan2(b[1], b[0]) / D2R;
  const [la0, lo0, st, [nla, nlo]] = F.ssGrid, i = Math.min(nla - 1, Math.max(0, Math.round((lat - la0) / st)));
  let best = null;
  for (let j = 0; j < nlo; j++) {
    const v = FIELD.vss[i * nlo + j], lo = lo0 + j * st, le = lo - F.om * (r - F.rss) * 695700 / v / D2R;
    const dd = Math.abs(((le - lon) % 360 + 540) % 360 - 180);
    if (!best || dd < best[0]) best = [dd, v];
  }
  return best ? best[1] : null;
}
function drawSunField(VP, B, pxAng) {
  const sun = BYID.get(10); if (!sun || !sun.onScreen || !sun.M) return;
  const showLoops = ['a171', 'a193', 'a211', 'a304'].includes(sunChannel()), showLines = layers.field, showWind = layers.wind;
  if (FIELD.state === 'idle') loadField();                 // (also shapes the white-light corona)
  if (!showLoops && !showLines && !showWind) return;
  if (FIELD.state !== 'ready') return;
  const S = sun.tex || {}, F = FIELD.F, M = colMajor(sun.M), dd = S.t0 ? (state.t - S.t0) / 86400000 : 0;
  const fade = clamp(1 - Math.abs(dd) / 14, 0, 1); if (fade <= 0) return;           // the field of one day, for a fortnight
  const near = sun.pxR / dpr > 12;
  // 1) EUV: the loops glow in the channel's light (additive)
  if (showLoops && near && FIELD.loops) {
    const ch = sunChannel(), ci = F.ch.indexOf(ch), lut = FIELD.lut[ch];
    if (ci >= 0 && lut) {
      gl.useProgram(P_LOOP.p); const u = P_LOOP.u; gl.blendFunc(gl.ONE, gl.ONE);
      gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uO, sun.rel); gl.uniformMatrix3fv(u.uM, false, M);
      gl.uniform1f(u.uS, F.rss * 695700); gl.uniform1f(u.uHW, 1300); gl.uniform1i(u.uCh, ci); gl.uniform1f(u.uPx, pxAng);
      gl.uniform3fv(u.uLut, new Float32Array(lut.flat())); gl.uniform1f(u.uK, SUN_L * state.pre * fade * (Q.get('loopK') ? +Q.get('loopK') : 1));
      gl.uniform3fv(u.uSunC, sun.rel); gl.uniform1f(u.uSunR, sun.R);
      // above the limb, the loops stand in where SDO's own image of the corona is not shown
      const lim = S.limb && S.limb[ch]; let wv = 0;
      if (lim) { const d = vscl(sun.rel, -1), Mt = sun.M, ob = vnorm([Mt[0] * d[0] + Mt[3] * d[1] + Mt[6] * d[2], Mt[1] * d[0] + Mt[4] * d[1] + Mt[7] * d[2], Mt[2] * d[0] + Mt[5] * d[1] + Mt[8] * d[2]]); wv = smoothstep(0.866, 0.978, vdot(ob, lim.o)); }
      gl.uniform1f(u.uOff, 1 - wv);
      gl.bindVertexArray(FIELD.loops.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, FIELD.loops.n);
    }
  }
  // 2) the field lines themselves (alpha over what is behind them)
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.useProgram(P_FLD.p); const u = P_FLD.u;
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform3fv(u.uO, sun.rel); gl.uniformMatrix3fv(u.uM, false, M);
  gl.uniform3fv(u.uSunC, sun.rel); gl.uniform1f(u.uSunR, sun.R); gl.uniform1f(u.uDisc, 0.45);
  if (showLines && near && FIELD.lines) {
    gl.uniform1f(u.uS, F.rss * 695700); gl.uniform1f(u.uR0, 0); gl.uniform1f(u.uR1, 1e9);
    gl.uniform1f(u.uGain, (sunChannel() === 'wl' ? 1.0 : 0.18) * fade);       // in the SDO channels the loops' own light shows the field
    gl.bindVertexArray(FIELD.lines.vao); gl.drawElements(gl.LINE_STRIP, FIELD.lines.n, gl.UNSIGNED_INT, 0);
  }
  if (showWind && FIELD.wind) {
    gl.uniform1f(u.uS, 695700); gl.uniform1f(u.uR0, F.rss); gl.uniform1f(u.uR1, 2.2 * F.rau); gl.uniform1f(u.uGain, 0.8 * fade);
    gl.bindVertexArray(FIELD.wind.vao); gl.drawElements(gl.LINE_STRIP, FIELD.wind.n, gl.UNSIGNED_INT, 0);
    if (FIELD.sheet && FIELD.sheet.n) { gl.bindVertexArray(FIELD.sheet.vao); gl.drawElements(gl.TRIANGLES, FIELD.sheet.n, gl.UNSIGNED_INT, 0); }
  }
  gl.bindVertexArray(null); gl.blendFunc(gl.ONE, gl.ONE);
}

// ---------------------------------------------------------------- Saturn's rings up close: the particles themselves
// The A ring seen from a few metres to a few km - GENERATED (no spacecraft has resolved single ring particles), from what
// was measured: icy particles from ~1 cm to ~5 m, sizes N(a) ~ a^-3 (q = 3: Zebker et al. 1985 from Voyager radio
// occultations; Cuzzi et al. 2009), filling the measured optical depth at that radius, in a layer ~10 m thick (Colwell
// et al. 2009), drawn together by their own gravity into wakes ~60 m apart (the Toomre wavelength 4 pi^2 G sigma /
// Omega^2) and canted ~21 deg from the orbital direction (Salo 1995; Colwell et al. 2006; Hedman et al. 2007). Each
// particle is placed by a hash on a grid that moves with the ring's Keplerian orbit, so the field holds still around a
// camera orbiting with it. Particles too small to see make a sunlit haze that hides what lies far along the layer.
const FS_RINGP = GLSL_HEAD + `
in vec2 vUV; out vec4 o;
uniform vec3 uR, uU, uF; uniform vec2 uTan;       // camera basis (world) and the half-field tangents
uniform mat3 uLoc;                               // world -> local: outward, prograde, north
uniform vec3 uCam;                               // the camera in the local frame (m)
uniform vec3 uLs;                                // toward the Sun (local, unit)
uniform float uSatE;                             // light from Saturn's dayside, as a fraction of sunlight
uniform float uWs;                               // +1: y is prograde; -1: retrograde (seen from the south face)
uniform float uE; uniform float uPre; uniform float uTau; uniform vec3 uAlb; uniform float uSun; uniform float uFar; uniform float uPx;
const float SZ = 3.5;                            // vertical spread of the layer (m, 1 sigma)
vec4 h4(vec3 p) { vec4 q = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099)); q += dot(q, q.wzxy + 33.33); return fract((q.xxyz + q.yzzw) * q.zywx); }
float wakes(vec2 p) {                            // self-gravity wakes: elongated clumps ~60 m apart, canted 21 deg
  p.y *= uWs; vec2 a = vec2(0.358, 0.934);       // across the wakes (outward and forward)
  float s = dot(p, a) / 62.0, t = dot(p, vec2(a.y, -a.x)) / 260.0;
  float w = 0.5 + 0.5 * sin(6.2831853 * (s + 0.25 * sin(t * 6.2831853 * 0.7 + floor(s) * 1.7)));
  float br = h4(vec3(floor(s), floor(t + h4(vec3(floor(s), 3.0, 1.0)).x), 7.0)).x;       // clumps break up along their length
  return w * mix(0.35, 1.0, step(0.25, br));
}
// a particle: an ellipsoid (axes a, sy a, sz a, turned by th about the vertical); hit distance along the ray or 1e9
float hitE(vec3 ro, vec3 rd, vec3 c, float a, vec3 sh) {
  float cs = cos(sh.z), sn = sin(sh.z); vec3 s = vec3(1.0, sh.x, sh.y) * a;
  vec3 o = ro - c; o = vec3(cs * o.x + sn * o.y, -sn * o.x + cs * o.y, o.z) / s;
  vec3 d = vec3(cs * rd.x + sn * rd.y, -sn * rd.x + cs * rd.y, rd.z) / s;
  float A = dot(d, d), b = dot(o, d), q = dot(o, o) - 1.0, h = b * b - A * q;
  if (h <= 0.0) return 1e9;
  float t = (-b - sqrt(h)) / A; return t > 0.0 ? t : 1e9;
}
vec3 normE(vec3 X, vec3 c, float a, vec3 sh) {
  float cs = cos(sh.z), sn = sin(sh.z); vec3 s = vec3(1.0, sh.x, sh.y) * a, o = X - c;
  vec3 l = vec3(cs * o.x + sn * o.y, -sn * o.x + cs * o.y, o.z) / (s * s);
  return normalize(vec3(cs * l.x - sn * l.y, sn * l.x + cs * l.y, l.z));
}
// one size class: particles a1..a2 (m) on a grid of cells S m wide (at most one each, kept inside its cell), traced
// along the ray between t0 and t1 with a 2-D DDA; returns the nearest hit (t, and the particle: centre, size, shape)
float cls(vec3 ro, vec3 rd, float t0, float t1, float S, float a1, float a2, float pk, float id, int nmax, out vec4 P, out vec3 Sh) {
  P = vec4(0.0); Sh = vec3(1.0);
  vec2 p = (ro.xy + rd.xy * t0) / S, d = rd.xy;
  vec2 c = floor(p), st = sign(d), inv = 1.0 / max(abs(d), vec2(1e-6));
  vec2 tm = abs(((c + max(st, 0.0)) - p) * S * inv * st), td = S * inv;
  float t = t0;
  for (int i = 0; i < 64; i++) {
    if (i >= nmax || t > t1) break;
    vec4 h = h4(vec3(c, id));
    vec2 cw = (c + 0.5) * S;
    float pr = pk * (0.35 + 1.3 * wakes(cw));
    if (h.x < pr && dot(cw, cw) > 16.0) {
      float u = h.y, a = pow(1.0 / (a1 * a1) - u * (1.0 / (a1 * a1) - 1.0 / (a2 * a2)), -0.5);
      a = min(a, 0.45 * S);
      vec2 j = c * S + a + (S - 2.0 * a) * h.zw;
      vec4 h2 = h4(vec3(c + 17.0, id + 3.0));
      float z = SZ * clamp(sqrt(-2.0 * log(max(h2.x, 1e-4))) * cos(6.2831853 * h2.y), -2.6, 2.6);
      vec3 sh = vec3(0.68 + 0.32 * h2.z, 0.5 + 0.4 * h2.w, 6.2831853 * fract(h.x * 13.7 + h.y * 7.1));
      float th = hitE(ro, rd, vec3(j, z), a, sh);
      if (th < 1e8 && th > max(t0 - 2.0 * a, 0.0) && th < t1 + 2.0 * a) { P = vec4(j, z, a); Sh = sh; return th; }
    }
    if (tm.x < tm.y) { t = t0 + tm.x; tm.x += td.x; c.x += st.x; } else { t = t0 + tm.y; tm.y += td.y; c.y += st.y; }
  }
  return 1e9;
}
float vn(vec3 p) {
  vec3 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h4(i).x, h4(i + vec3(1, 0, 0)).x, u.x), mix(h4(i + vec3(0, 1, 0)).x, h4(i + vec3(1, 1, 0)).x, u.x), u.y),
             mix(mix(h4(i + vec3(0, 0, 1)).x, h4(i + vec3(1, 0, 1)).x, u.x), mix(h4(i + vec3(0, 1, 1)).x, h4(i + vec3(1, 1, 1)).x, u.x), u.y), u.z);
}
float fsun(float z) { return 0.5 * (1.0 - sign(uLs.z) * tanh(0.8 * z / SZ)); }     // fraction of the layer between z and the Sun
void main() {
  vec2 n = vUV * 2.0 - 1.0; vec3 dw = normalize(uF + uR * n.x * uTan.x + uU * n.y * uTan.y);
  vec3 rd = normalize(uLoc * dw), ro = uCam;
  float zmax = 3.0 * SZ + 5.0;
  // the stretch of the ray inside the layer
  float t0 = 0.0, t1 = uFar;
  if (abs(rd.z) > 1e-6) { float ta = (zmax - ro.z) / rd.z, tb = (-zmax - ro.z) / rd.z; t0 = max(min(ta, tb), 0.0); t1 = min(max(ta, tb), uFar); }
  else if (abs(ro.z) > zmax) t1 = -1.0;
  if (t1 <= t0) { o = vec4(0.0, 0.0, 0.0, 1.0); return; }
  // sizes: N(a) da = C a^-3 da per m^2 of ring, C from the optical depth (1 cm .. 5 m)
  float C = uTau / (3.14159265 * log(500.0));
  float best = 1e9; vec4 Pb = vec4(0.0), P; vec3 Shb = vec3(1.0), Sh;
  // the boulder the camera circles (~5 m across), at the centre of the field
  { vec3 sh0 = vec3(0.82, 0.66, 0.6); float th = hitE(ro, rd, vec3(0.0, 0.0, 0.6), 2.4, sh0); if (th < best) { best = th; Pb = vec4(0.0, 0.0, 0.6, 2.4); Shb = sh0; } }
  float A1[4] = float[4](1.8, 0.55, 0.17, 0.05), A2[4] = float[4](5.0, 1.8, 0.55, 0.17), SS[4] = float[4](14.0, 4.5, 1.4, 0.42);
  int NM[4] = int[4](48, 56, 56, 40);
  float tauU = 0.0, tauHit = 0.0;                // the unresolved particles' optical depth along the ray (in all, and before the hit)
  for (int k = 0; k < 4; k++) {
    float a1 = A1[k], a2 = A2[k], S = SS[k];
    float pk = min(0.97, 0.5 * C * (1.0 / (a1 * a1) - 1.0 / (a2 * a2)) * S * S);
    float tk = min(t1, min(best, sqrt(a1 * a2) / (uPx * 1.2)));                 // beyond tk this class is below a pixel
    float th = tk > t0 ? cls(ro, rd, t0, tk, S, a1, a2, pk, float(k) * 31.0, NM[k], P, Sh) : 1e9;
    if (th < best) { best = th; Pb = P; Shb = Sh; }
    // what this class leaves unresolved: from where its march ended to where the layer ends (or the hit)
    float kap = C * 3.14159265 * log(a2 / a1) / (2.5 * SZ);
    float tend = max(min(t0 + float(NM[k]) * S * 0.7, tk), t0);
    tauU += kap * max(t1 - tend, 0.0); tauHit += kap * max(min(best, t1) - tend, 0.0);
  }
  float kap4 = C * 3.14159265 * log(5.0) / (2.5 * SZ);                       // 1-5 cm: never resolved
  tauU += kap4 * (t1 - t0); tauHit += kap4 * max(min(best, t1) - t0, 0.0);
  // light: the Sun (through the layer above, and Saturn's shadow), Saturn's dayside, and the layer's own glow
  float mu0 = max(abs(uLs.z), 0.02), mu = max(abs(rd.z), 0.02);
  vec3 col = vec3(0.0); float T;
  // the unresolved particles seen as a layer: single scattering on the lit or the unlit face (as FS_RING), for the share
  // of the optical depth they hold along this ray, thickened and thinned by the wakes where the ray crosses the layer
  float tz = abs(rd.z) > 1e-4 ? -ro.z / rd.z : -1.0;
  float wk = tz > 0.0 ? 0.35 + 1.3 * wakes(ro.xy + rd.xy * tz) : 1.0;
  tauU *= wk; tauHit *= wk;
  float tn = min(tauU * mu, 8.0), ph = acos(clamp(dot(-rd, uLs), -1.0, 1.0)), Pp = 1.0 + 1.2 * exp(-ph / 0.5);
  // the lit face (looking into the layer against the sunlight) and the unlit one, blended across the horizontal so a
  // camera inside the layer sees no seam
  float IFl = 0.55 * Pp / 4.0 * mu0 / (mu0 + mu) * (1.0 - exp(-tn * (1.0 / mu0 + 1.0 / mu)));
  float IFu = abs(mu - mu0) < 1e-3 ? 0.55 * Pp / 4.0 * tn / mu * exp(-tn / mu) : 0.55 * Pp / 4.0 * mu0 / (mu - mu0) * (exp(-tn / mu) - exp(-tn / mu0));
  float IF = mix(IFu, IFl, smoothstep(-0.25, 0.25, -rd.z * sign(uLs.z)));
  vec3 haze = uAlb / 0.62 * max(IF, 0.0) * uE * uSun / 3.14159265;
  if (best < 1e8) {
    vec3 X = ro + rd * best, N = normE(X, Pb.xyz, Pb.w, Shb);
    vec4 hb = h4(Pb.xyz * 3.7 + 1.0);
    // lumpy, regolith-covered surfaces: icy aggregates, not polished spheres (two octaves of smooth bumps)
    vec3 q = (X - Pb.xyz) / Pb.w * 2.2 + hb.xyz * 40.0, gN = vec3(0.0);
    for (int k = 0; k < 2; k++) {
      float e = 0.15, v0 = vn(q);
      gN += (vec3(vn(q + vec3(e, 0.0, 0.0)), vn(q + vec3(0.0, e, 0.0)), vn(q + vec3(0.0, 0.0, e))) - v0) / e * (k == 0 ? 0.30 : 0.12);
      q = q * 2.7 + 5.0;
    }
    N = normalize(N - (gN - N * dot(gN, N)));
    float spot = vn(q * 0.6);                                                    // darker and brighter patches of ice
    float Ts = exp(-uTau * fsun(Pb.z) / mu0) * mix(0.55, 1.0, hb.w);          // shadows of the particles nearer the Sun
    float m0 = max(dot(N, uLs), 0.0), mv = max(dot(N, -rd), 0.0);
    float brdf = 0.6 * m0 + 0.4 * 2.0 * m0 / (m0 + mv + 1e-3) * 0.5;          // Lambert and Lommel-Seeliger
    vec3 alb = uAlb * (0.75 + 0.4 * hb.x) * (0.85 + 0.3 * spot) * vec3(1.0, 0.98 + 0.04 * hb.y, 0.95 + 0.08 * hb.z);
    vec3 sat = vec3(0.98, 0.9, 0.76) * uSatE * max(dot(N, vec3(-1.0, 0.0, 0.0)) * 0.7 + 0.3, 0.0) * 0.4;
    // light scattered among the particles: from the sunlit layer, strongest on faces turned toward the lit face
    float glow = 0.16 * (1.0 - exp(-uTau)) * mu0 * 4.0 * (0.45 + 0.55 * max(N.z * sign(uLs.z), 0.0)) * (0.6 + 0.4 * (1.0 - fsun(Pb.z)));
    col = alb * uE * (uSun * Ts * brdf + sat + glow) / 3.14159265;
    float Th = exp(-tauHit);
    col = col * Th + haze * (1.0 - Th) / max(1.0 - exp(-tauU), 1e-4);
    T = 0.0;
  } else {
    T = exp(-tauU);
    col = haze;
  }
  o = vec4(min(col * uPre, vec3(6.0e4)), T);
}`;
const P_RINGP = prog(VS_QUAD, FS_RINGP);
// the camera's target inside the A ring: a point that orbits Saturn with the particles (Keplerian, with Saturn's J2)
let RINGPT = null;
const RP_R = 128940;                                        // km from Saturn's centre: the middle A ring, between waves
function ringFrame(S) { const n = [S.M[2], S.M[5], S.M[8]], e1 = vnorm(vcross(n, [1, 0.3, 0])), e2 = vcross(n, e1); return { n, e1, e2 }; }
function ringOmega(r) { const GM = 37931207.7, J2 = 0.0162907, R = 60330; return Math.sqrt(GM / (r * r * r) * (1 + 1.5 * J2 * (R / r) * (R / r))); }
function updateRingPoint() {
  if (!RINGPT) return;
  const S = BYID.get(699), f = ringFrame(S), ph = RINGPT.phi0 + ringOmega(RINGPT.r) * (state.t - RINGPT.t0) / 1000;
  const er = vadd(vscl(f.e1, Math.cos(ph)), vscl(f.e2, Math.sin(ph))), ep = vadd(vscl(f.e1, -Math.sin(ph)), vscl(f.e2, Math.cos(ph)));
  // n: the normal toward the face the Sun lights (so 'up' in the view is away from the layer, on the lit side)
  const sd = vdot(vnorm(vscl(S.pos, -1)), f.n) >= 0 ? 1 : -1, n = vscl(f.n, sd);
  RINGPT.pos = vadd(S.pos, vscl(er, RINGPT.r)); RINGPT.er = er; RINGPT.ep = vscl(ep, sd); RINGPT.n = n; RINGPT.ws = sd; RINGPT.M = S.M;
}
const ringFrameOn = () => !!RINGPT && (cam.target === RINGPT || (!!fly && fly.b === RINGPT));
// the camera's angles from the ring's frame back to the ecliptic one (leaving the ring)
function ringAnglesToWorld() {
  const cp = Math.cos(cam.pitch), v = [cp * Math.cos(cam.yaw), cp * Math.sin(cam.yaw), Math.sin(cam.pitch)];
  const w = vadd(vadd(vscl(RINGPT.er, v[0]), vscl(RINGPT.ep, v[1])), vscl(RINGPT.n, v[2]));
  cam.yaw = Math.atan2(w[1], w[0]); cam.pitch = Math.asin(clamp(w[2], -1, 1));
}
function makeRingPoint() {
  const S = BYID.get(699); if (!S || !S.M) return null;
  const f = ringFrame(S), sun = vnorm(vscl(S.pos, -1));
  const sp = vnorm(vsub(sun, vscl(f.n, vdot(sun, f.n)))), az = Math.atan2(vdot(sp, f.e2), vdot(sp, f.e1));
  RINGPT = { id: -699, name: 'Saturn\'s A ring', kind: 'ringpt', R: 0.0025, radii: [0.0025, 0.0025, 0.0025], p: 0.5, parent: 699, r: RP_R, phi0: az + 0.7, t0: state.t, rel: new Float32Array(3), dist: 1 };
  updateRingPoint(); return RINGPT;
}
// fly into the ring: the camera ~25 m out from a boulder, a little above the layer on its sunlit face, Saturn beyond
function flyToRing() {
  const P = RINGPT || makeRingPoint(); if (!P) return;
  updateRingPoint();
  const S = BYID.get(699), up = 1;
  flyTo(P, 0.045, 4.5, [0.80, -0.25, up * 0.55]);
  // the flight runs in the ring's frame: the start angles re-expressed in it
  const cp = Math.cos(fly.aP), v = [cp * Math.cos(fly.aY), cp * Math.sin(fly.aY), Math.sin(fly.aP)];
  const aY = Math.atan2(vdot(v, P.ep), vdot(v, P.er)), aP = Math.asin(clamp(vdot(v, P.n), -1, 1));
  const lk = vnorm([0.80, -0.25, up * 0.55]), bY = Math.atan2(lk[1], lk[0]), dY = ((bY - aY + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  fly.aY = aY; fly.aP = aP; fly.bY = aY + dY; fly.bP = Math.asin(lk[2]); cam.yaw = aY; cam.pitch = aP;
  state.sel = S; openInfo(S);
}
// Saturn's shadow on the point (an ellipsoid between it and the Sun)
function inSaturnShadow(P, S) {
  const L = vnorm(vscl(P, -1)), Mt = mT(S.M), d = vsub(P, S.pos);
  const o = mv(Mt, d).map((x, i) => x / S.radii[i]), v = mv(Mt, L).map((x, i) => x / S.radii[i]);
  const a = vdot(v, v), b = vdot(o, v), c = vdot(o, o) - 1, h = b * b - a * c;
  return h > 0 && -b - Math.sqrt(h) > 0 ? 0 : 1;
}
function ringParticlesActive() {
  if (!RINGPT || layers.rings === false) return false;
  if (!(cam.target === RINGPT || (fly && fly.b === RINGPT))) return false;
  const d = vsub(cam.C, RINGPT.pos); return Math.abs(vdot(d, RINGPT.n)) < 3 && vlen(d) < 20;
}
function drawRingParticles(B) {
  if (!ringParticlesActive()) return;
  const S = BYID.get(699), P = RINGPT, d = vsub(B.C, P.pos);
  const cl = [vdot(d, P.er) * 1000, vdot(d, P.ep) * 1000, vdot(d, P.n) * 1000];
  const sun = vnorm(vscl(P.pos, -1)), Ls = [vdot(sun, P.er), vdot(sun, P.ep), vdot(sun, P.n)];
  const ring = RINGS.saturn, x = (P.r - ring.Rin) / (ring.Rout - ring.Rin);
  const tau = ring.hiData ? ring.hiData[Math.round(x * (ring.hiData.length - 1))] : 0.6;
  const ci = Math.round(x * (ring.colData.length / 4 - 1)) * 4, alb = [0, 1, 2].map(k => ring.colData[ci + k] / 255 * 0.62);
  const sinr = Math.min(1, S.R / P.r), lit = 0.5 * (1 + vdot(vnorm(vscl(S.pos, -1)), P.er));
  gl.useProgram(P_RINGP.p); const u = P_RINGP.u;
  gl.uniform3fv(u.uR, B.R); gl.uniform3fv(u.uU, B.U); gl.uniform3fv(u.uF, B.F); gl.uniform2f(u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2));
  gl.uniformMatrix3fv(u.uLoc, false, new Float32Array([P.er[0], P.ep[0], P.n[0], P.er[1], P.ep[1], P.n[1], P.er[2], P.ep[2], P.n[2]]));
  gl.uniform3fv(u.uCam, cl); gl.uniform3fv(u.uLs, Ls); gl.uniform1f(u.uWs, P.ws || 1); gl.uniform1f(u.uSatE, 0.5 * sinr * sinr * lit);
  gl.uniform1f(u.uE, Math.pow(AU / vlen(P.pos), 2)); gl.uniform1f(u.uPre, state.pre); gl.uniform1f(u.uTau, tau); gl.uniform3fv(u.uAlb, alb);
  gl.uniform1f(u.uSun, inSaturnShadow(P.pos, S)); gl.uniform1f(u.uFar, 1500); gl.uniform1f(u.uPx, 2 * Math.tan(cam.fov / 2) / H);
  gl.disable(gl.DEPTH_TEST); gl.blendFunc(gl.ONE, gl.SRC_ALPHA);
  quad();
  gl.enable(gl.DEPTH_TEST);
}

// ---------------------------------------------------------------- the frame
let lastT = performance.now(), fps = 60; const KEY = 0.16;
const LBL = document.getElementById('labels'), lblEls = new Map();
function setLabel(id, x, y, html, cls, show) {
  let e = lblEls.get(id); if (!e) { e = document.createElement('div'); e.dataset.id = id; LBL.appendChild(e); lblEls.set(id, e); e._h = ''; }
  if (!show) { if (e.style.display !== 'none') e.style.display = 'none'; return; }
  const c = 'lb ' + (cls || ''); if (e.className !== c) e.className = c;          // (selection changes the class)
  if (e._h !== html) { e.innerHTML = html; e._h = html; }
  e.style.display = ''; e.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
}
function project(VP, rel) {
  const x = VP[0] * rel[0] + VP[4] * rel[1] + VP[8] * rel[2], y = VP[1] * rel[0] + VP[5] * rel[1] + VP[9] * rel[2], w = VP[3] * rel[0] + VP[7] * rel[1] + VP[11] * rel[2];
  if (w <= 0) return null; return [(x / w * 0.5 + 0.5) * innerWidth, (0.5 - y / w * 0.5) * innerHeight];
}
const IMPORTANT = new Set([10, 199, 299, 399, 301, 499, 599, 699, 799, 899, 999, 501, 502, 503, 504, 601, 602, 603, 604, 605, 606, 608, 701, 702, 703, 704, 705, 801, 901, 2000001, 2000004, 401, 402]);
function frame(now) {
  if (EMBED && EMBED.paused) { EMBED.looping = false; return; }
  const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now; fps = 0.95 * fps + 0.05 / Math.max(dt, 1e-3);
  if (state.playing && !TEST) state.t += state.speed * dt * 1000;
  updatePositions(state.t); updateRingPoint(); updateCometBodies(state.jd, cam.C);
  stepFly(dt); stepZoom(dt);
  const B = camBasis(); cam.C = B.C;
  const VP = viewProj(B), pxAng = 2 * Math.tan(cam.fov / 2) / H, pxSr = pxAng * pxAng;
  const cosHalf = Math.cos(Math.atan(Math.tan(cam.fov / 2) * Math.hypot(1, W / H)));
  for (const b of BODIES) {
    const r = vsub(b.pos, B.C); b.dist = vlen(r); b.rel = new Float32Array(r);
    b.pxR = Math.atan(b.R / Math.max(b.dist, 1e-3)) / pxAng;
    b.onScreen = vdot(r, B.F) / Math.max(b.dist, 1e-9) > cosHalf - Math.asin(Math.min(1, b.R * 1.6 / Math.max(b.dist, b.R * 1.6)));
  }
  if (RINGPT) { const r = vsub(RINGPT.pos, B.C); RINGPT.dist = vlen(r); RINGPT.rel = new Float32Array(r); }
  // the eye adapts to the subject; the scene is then written pre-exposed, so dark scenes keep their precision
  const la = Math.log(subjectLum());
  state.la = state.adaptReset || TEST || state.la == null ? la : state.la + (la - state.la) * (1 - Math.exp(-dt / 0.45)); state.adaptReset = false;
  state.pre = KEY / Math.exp(state.la);
  // atmospheres coming into view get their scattering tables (a few milliseconds, once)
  for (const b of BODIES) if (b.atmo && !b.atmo._lut && b.onScreen && b.pxR > 1.5) atmoLUT(b);
  gl.bindFramebuffer(gl.FRAMEBUFFER, RT.main.f); gl.viewport(0, 0, W, H);
  gl.clearColor(0, 0, 0, 1); gl.clearDepth(1); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  // 1) the sky: Gaia's Milky Way and the solar corona, then the stars of the HYG catalogue
  {
    gl.useProgram(P_SKY.p); const u = P_SKY.u, mw = layers.milkyway && mwTex && mwTex.state === 'ready';
    gl.uniform3fv(u.uR, B.R); gl.uniform3fv(u.uU, B.U); gl.uniform3fv(u.uF, B.F); gl.uniform2f(u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2));
    gl.uniformMatrix3fv(u.uGal, false, colMajor(GAL_ECL)); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, mw ? mwTex.t : black); gl.uniform1i(u.uMW, 0); gl.uniform1i(u.uHasMW, mw ? 1 : 0);
    gl.uniform1f(u.uMWG, (TEXMAN.sky && TEXMAN.sky.milkyway && TEXMAN.sky.milkyway.gain) || 3e-9); gl.uniform1f(u.uFC, FC);
    const dS = vlen(B.C); gl.uniform3fv(u.uSunDir, vscl(B.C, -1 / Math.max(dS, 1))); gl.uniform1f(u.uSunD, dS); gl.uniform1f(u.uCorL, SUN_L); gl.uniform1f(u.uPre, state.pre);
    const sunB = BYID.get(10), cs = FIELD.corTex && sunB && sunB.M;
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, cs ? FIELD.corTex : black); gl.uniform1i(u.uCorS, 1); gl.uniform1i(u.uHasCorS, cs ? 1 : 0);
    if (cs) gl.uniformMatrix3fv(u.uSunMt, false, colMajor(mT(sunB.M)));
    gl.uniform1f(u.uOcc, sunChannel() === 'wlc' ? 1.1 : 0);
    quad();
  }
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  if (layers.stars && starVAO) {
    gl.useProgram(P_STAR.p); const u = P_STAR.u;
    gl.uniformMatrix4fv(u.uVPr, false, VP); gl.uniform1f(u.uPxSr, pxSr); gl.uniform1f(u.uGain, state.pre); gl.uniform1f(u.uMagLim, 14);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, bbTex); gl.uniform1i(u.uBB, 0); gl.uniform1f(u.uFC, FC);
    gl.bindVertexArray(starVAO); gl.drawArrays(gl.POINTS, 0, NSTAR);
  }
  // 2) bodies big enough to resolve: ray-traced, far to near (full-resolution tiles requested for what is in view)
  vtFrame(B, pxAng);
  const big = BODIES.filter(b => b.onScreen && b.pxR >= 0.6 && b.dist > 0).sort((a, b) => b.dist - a.dist);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true);
  gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT);
  gl.blendFunc(gl.ONE, gl.SRC_ALPHA);
  for (const b of big) { const m = b.pxR > 3 ? meshFor(b) : null; if (m) drawMesh(b, m, VP); else drawBody(b, B, VP, pxAng); }
  gl.disable(gl.CULL_FACE);
  // 3) rings (transparent: they let through exp(-tau/mu) of what is behind)
  gl.depthMask(false);
  // (a ring is drawn whenever its own extent is in view - from inside it, looking away from the planet, too)
  for (const b of BODIES) if (b.rings && RINGS[b.rings] && layers.rings !== false && b.dist > 0) {
    const Ro = RINGS[b.rings].Rout; if (b.dist > Ro * 1.2 && vdot(b.rel, B.F) / b.dist < cosHalf - Math.asin(Math.min(1, Ro * 1.1 / b.dist))) continue;
    if (Math.atan(Ro / b.dist) / pxAng < 0.6) continue;
    drawRing(b, VP);
  }
  drawRingParticles(B);
  gl.blendFunc(gl.ONE, gl.ONE);
  // 4) the Sun's magnetic field and the solar wind; orbits, small bodies and unresolved bodies (additive, behind the
  // discs they pass)
  drawSunField(VP, B, pxAng);
  gl.blendFunc(gl.ONE, gl.ONE);
  if (layers.orbits) drawOrbits(VP, B);
  if (layers.asteroids && astVAO) {
    gl.useProgram(P_AST.p); const u = P_AST.u;
    gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform1f(u.uDJ, state.jd - AST_JD0);
    gl.uniform3fv(u.uCam, new Float32Array(B.C)); gl.uniform1f(u.uPxSr, pxSr); gl.uniform1f(u.uGain, state.pre);
    gl.uniform1f(u.uShow, state.astShow * 6 * KEY); gl.uniform3fv(u.uTint, AST_TINT);
    // brightest first in the buffer, so a slower device draws the first state.astN of them
    gl.bindVertexArray(astVAO); gl.drawArrays(gl.POINTS, 0, Math.min(NAST, state.astN));
  }
  updateComets(state.jd, B.C); updateCometBodies(state.jd, B.C); drawComets(VP, B, pxAng);
  drawDots(VP, pxSr);
  gl.depthMask(true); gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
  // 5) the camera: eye adaptation on what is lit, glare, filmic tone curve
  post(dt);
  labels(VP, B);
  ui(B);
  state.frame++;
  if (EMBED) EMBED.tick(B, dt);
  requestAnimationFrame(frame);
}
function drawOrbits(VP, B) {
  gl.useProgram(P_LINE.p); const u = P_LINE.u; gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  const sel = state.sel, focus = cam.target || sel, disp = 1;   // display-referred: the buffer is pre-exposed, so 1 is the same on screen at any exposure
  for (const b of BODIES) {
    if (b.id === 10) continue;
    const isPlanet = b.parent === 10 && (b.kind === 'planet' || b.kind === 'dwarf' || b.id === 2000004);
    const P = BYID.get(b.parent); if (!P) continue;
    // the visited asteroids' orbits only for the one picked
    if (b.parent === 10 && !isPlanet && b !== sel && cam.target !== b) continue;
    // moons' orbits only around the planet in focus (or the selected one), and only when the orbit spans a few pixels
    if (!isPlanet && !(focus && (focus.id === b.parent || (focus.parent === b.parent)))) continue;
    if (!isPlanet && b.el && b.el.a / Math.max(P.dist, 1) < 0.004) continue;
    // the regular moons (R >= 50 km) always; the small and irregular ones only when picked
    if (!isPlanet && b.R < 50 && b !== sel && !(cam.target === b)) continue;
    let o = ORB.get(b.id);
    const per = PERIOD[b.id] || (b.el && b.el.P) || 1e9;
    if (!o || Math.abs(state.jd - o.jd) > per / 40) o = buildOrbit(b, state.jd); if (!o) continue;
    const O = b.el && b.el.bary && state.plutoBary ? new Float32Array(vsub(state.plutoBary, cam.C)) : P.rel;
    gl.uniform3fv(u.uO, O); gl.uniform1f(u.uFadeR, b.R * 4);
    const c = b === sel ? [0.9, 0.7, 0.35] : isPlanet ? [0.16, 0.22, 0.34] : b.parent === 10 ? [0.30, 0.24, 0.16] : b.R > 150 ? [0.12, 0.16, 0.24] : [0.05, 0.065, 0.09];
    gl.uniform3fv(u.uCol, c.map(x => x * state.orbitGain * disp));
    gl.bindVertexArray(o.vao); gl.drawArrays(gl.LINE_STRIP, 0, o.n);
  }
  // Pluto's own small loop around the Pluto-Charon barycentre
  const plu = BYID.get(999), cha = BYID.get(901);
  if (state.plutoBary && focus && (focus === plu || focus === cha) && cha.el) {
    let o = ORB.get('plutoLoop');
    if (!o || Math.abs(state.jd - o.jd) > cha.el.P / 40) {
      const N = 256, pts = new Float32Array((N + 1) * 3), pp = planetPole(999);
      for (let i = 0; i <= N; i++) { const r = moonOffset(cha.el, state.jd + (i / N - 0.5) * cha.el.P, pp); pts.set([-r[0] * state.plutoF, -r[1] * state.plutoF, -r[2] * state.plutoF], 3 * i); }
      if (!o) { o = { vao: gl.createVertexArray(), buf: gl.createBuffer() }; ORB.set('plutoLoop', o); gl.bindVertexArray(o.vao); gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); }
      gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.bufferData(gl.ARRAY_BUFFER, pts, gl.DYNAMIC_DRAW); o.jd = state.jd; o.n = N + 1;
    }
    gl.uniform3fv(u.uO, new Float32Array(vsub(state.plutoBary, cam.C))); gl.uniform1f(u.uFadeR, 1);
    gl.uniform3fv(u.uCol, [0.16, 0.22, 0.34].map(x => x * state.orbitGain * 1.5)); gl.bindVertexArray(o.vao); gl.drawArrays(gl.LINE_STRIP, 0, o.n);
  }
}
// unresolved bodies as points of light, as bright as they really are (Lambert phase law), with a floor so they can be found
function drawDots(VP, pxSr) {
  const data = []; const C = cam.C;
  for (const b of BODIES) {
    if (!b.onScreen || b.pxR >= 0.6 || b.id === 10) continue;
    if (b.kind === 'moon' && b.R < 30 && b.dist > 5e7) continue;
    const toSun = vnorm(vscl(b.pos, -1)), toCam = vnorm(vscl(b.rel, -1)), a = Math.acos(clamp(vdot(toSun, toCam), -1, 1));
    // irradiance at the camera from an unresolved sphere: E_sun p Phi(alpha) (R/d)^2, in the body's colour (unit luminance)
    const E = Math.pow(AU / vlen(b.pos), 2) * sunlightAt(b) * b.p * lambertPhase(a) * Math.pow(b.R / b.dist, 2);
    const k = E / pxSr * state.pre + (b === state.sel || IMPORTANT.has(b.id) ? 1 : 0.25) * state.dotFloor * 6 * KEY;
    const cn = b.colN || (b.colN = normLum(b.col));
    data.push(b.rel[0], b.rel[1], b.rel[2], cn[0] * k, cn[1] * k, cn[2] * k);
  }
  if (!data.length) return;
  gl.useProgram(P_DOT.p); const u = P_DOT.u; gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform1f(u.uSize, 7);
  gl.bindBuffer(gl.ARRAY_BUFFER, dotBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.DYNAMIC_DRAW);
  gl.bindVertexArray(dotVAO); gl.drawArrays(gl.POINTS, 0, data.length / 6);
}
// exposure: the eye adapts to the body in front of it - its light toward the camera (albedo, irradiance, phase) - and,
// when only the night side or empty space is in view, keeps opening up to the dark-sky level
function subjectLum() {
  const t = cam.target || state.sel; if (!t) return 2e-9;
  if (t.kind === 'ringpt') return 0.5 / Math.PI * Math.pow(AU / vlen(t.pos), 2) * 0.16;   // the lit tops of the particles
  // the Sun is exposed for its disc, as through a solar filter: limb darkening, granulation and sunspots show
  if (t.id === 10) { const ch = sunChannel(); if (ch === 'wlc') return SUN_L * 1.1e-7;   // the corona at ~1.6 solar radii, after the radial filter
    if (ch !== 'wl') return SUN_L * ((t.tex && t.tex.lum && t.tex.lum[ch]) || 0.05) * 3.5;
    // the disc's centre (1.25 x its mean) just below white; close in, the granules' bright tops keep some room
    // observatory colours: the colour table is the picture (displayed one to one); true colour: the quiet centre of the
    // disc just below white, and close in the granules' bright tops keep some room
    if (sunVis()) return SUN_L * KEY;
    const f = 1 - smoothstep(0.03, 0.3, (t.dist - t.R) / t.R); return SUN_L * (0.32 + 0.28 * f); }
  // a comet is exposed for its tail, as comet photographs are, but not so far that the zodiacal light around it burns out
  if (t.kind === 'comet') { const k = t.k; if (!k) return 2e-11; const pz = k.r * AU / 695700, zl = SUN_L * 1e-6 * 0.0532 * Math.pow(pz, -2.5);
    return Math.max(2e-12, 6 * 0.45 * k.J / (k.Ld * k.Ld * 0.04), zl); }
  const toSun = vnorm(vscl(t.pos, -1)), toCam = vnorm(vscl(t.rel, -1)), a = Math.acos(clamp(vdot(toSun, toCam), -1, 1));
  // in an eclipse the eye adapts to what light is left (the copper Moon in Earth's shadow)
  const E = Math.pow(AU / vlen(t.pos), 2) * sunlightAt(t), pl = planetLight(t);
  // Earth's albedo is mostly its clouds: without them (layer off, or no cloud map) the eye meters on the darker surface
  // (and Earth, with its dark oceans and bright clouds side by side, is exposed as photographs of it are: for the clouds)
  const pE = t.id === 399 ? (layers.clouds && t.tex && t.tex.clouds ? 0.25 : 0.13) : t.p;
  let lit = pE / Math.PI * E * lambertPhase(a);
  // a moon's night side is lit by its planet (earthshine): the eye adapts to that too
  if (pl) { const toP = vnorm(vsub(pl.P.pos, t.pos)), ap = Math.acos(clamp(vdot(toP, toCam), -1, 1)); lit += t.p / Math.PI * pl.E * lambertPhase(ap); }
  // Earth's night side shines by its cities: when little of the visible disc is sunlit, the eye adapts to them
  // (EARTH_NIGHT is the physical radiance of the brightest city cores, see drawBody)
  if (t.id === 399 && layers.lights && t.tex && t.tex.night) {
    // the sunlit share of what is in view: of the whole disc from afar, of the ground below the camera up close
    const hd = Math.atan(Math.tan(cam.fov / 2) * Math.hypot(1, W / H)), alt = Math.max(t.dist - t.R, 1e-3);
    const psi = Math.max(0.02, Math.min(Math.acos(clamp(t.R / t.dist, -1, 1)), Math.atan(alt * Math.tan(hd) / t.R)));
    const f = Math.min((1 + Math.cos(a)) / 2, clamp((Math.PI / 2 + psi - a) / (2 * psi), 0, 1)), wd = smoothstep(0.05, 0.12, f), Ln = EARTH_NIGHT * 0.3;
    return Math.max(2e-9, Math.exp(wd * Math.log(Math.max(lit, 1e-12)) + (1 - wd) * Math.log(Ln)));
  }
  lit = Math.max(lit, t.p / Math.PI * Math.pow(AU / vlen(t.pos), 2) * (pl ? 2e-5 : 0.002));
  // a ringed planet seen against the Sun: the bright rings, not the dark night side, set the exposure
  if (t.rings && RINGS[t.rings] && layers.rings !== false) {
    const n = [t.M[2], t.M[5], t.M[8]], mu = Math.max(Math.abs(vdot(n, toCam)), 1e-3), mu0 = Math.max(Math.abs(vdot(n, toSun)), 1e-3), same = vdot(n, toCam) * vdot(n, toSun) > 0;
    const tau = 0.6, c = vdot(toSun, toCam), P = 0.95 * (1 + 1.2 * Math.exp(-a / 0.5)) + 0.05 * 6 * (1 - 0.5625) / Math.pow(Math.max(1e-4, 1 + 0.5625 + 1.5 * c), 1.5);
    const IF = same ? 0.55 * P / 4 * mu0 / (mu0 + mu) * (1 - Math.exp(-tau * (1 / mu0 + 1 / mu))) : Math.abs(mu - mu0) < 1e-3 ? 0.55 * P / 4 * tau / mu * Math.exp(-tau / mu) : 0.55 * P / 4 * mu0 / (mu - mu0) * (Math.exp(-tau / mu) - Math.exp(-tau / mu0));
    lit = Math.max(lit, 0.8 * Math.max(IF, 0) * E / Math.PI * 0.6);
  }
  return Math.max(2e-9, lit);
}
function post(dt) {
  const Mn = RT.main;
  let src = Mn;
  for (let i = 0; i < RT.bl.length; i++) { const d = RT.bl[i]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); gl.viewport(0, 0, d.w, d.h); gl.useProgram(P_DOWN.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(P_DOWN.u.uS, 0); gl.uniform2f(P_DOWN.u.uPx, 1 / src.w, 1 / src.h); quad(); src = d; }
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  for (let i = RT.bl.length - 1; i > 0; i--) { const s = RT.bl[i], d = RT.bl[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); gl.viewport(0, 0, d.w, d.h); gl.useProgram(P_UP.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, s.t); gl.uniform1i(P_UP.u.uS, 0); gl.uniform2f(P_UP.u.uPx, 1 / s.w, 1 / s.h); quad(); }
  gl.disable(gl.BLEND);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(P_TONE.p); const u = P_TONE.u;
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, Mn.t); gl.uniform1i(u.uS, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, RT.bl[0].t); gl.uniform1i(u.uBl, 1);
  // the Sun in visible light: a photographic curve for the whole disc (its limb darkening as a camera records it), steeper
  // close in, as solar telescopes show granulation
  const tg = cam.target || state.sel, sc = tg && tg.id === 10 ? 1 - smoothstep(0.03, 0.3, (tg.dist - tg.R) / tg.R) : 0;
  const sunWL = tg && tg.id === 10 && sunChannel() === 'wl';
  const conT = sunWL && !sunVis() ? 1 + 0.5 * sc : 1, filmT = sunWL ? 0 : 1;
  const kk = 1 - Math.exp(-dt / 0.45), reset = state.con == null || state.adaptReset;
  state.con = reset ? conT : state.con + (conT - state.con) * kk;
  state.film = reset || state.film == null ? filmT : state.film + (filmT - state.film) * kk;
  gl.uniform1f(u.uBias, state.ev || 0); gl.uniform1f(u.uBloom, 0.03); gl.uniform1f(u.uKey, KEY); gl.uniform1f(u.uLa, state.la); gl.uniform1f(u.uPre, state.pre); gl.uniform1f(u.uCon, state.con); gl.uniform1f(u.uFilm, state.film); quad();
}
function labels(VP, B) {
  if (!layers.labels) { for (const e of lblEls.values()) e.style.display = 'none'; return; }
  const placed = []; const disc = BODIES.filter(b => b.onScreen && b.pxR > 2).map(b => ({ b, s: project(VP, b.rel), r: b.pxR / dpr }));
  const order = BODIES.filter(b => b.onScreen).sort((a, b) => (IMPORTANT.has(b.id) - IMPORTANT.has(a.id)) || (b.R - a.R));
  let n = 0;
  for (const b of order) {
    let show = n < 60 && b.dist > b.R * 1.02, s = null;
    if (show) {
      s = project(VP, b.rel); if (!s) show = false;
      else {
        if (b.kind === 'moon' && !IMPORTANT.has(b.id) && !(cam.target && (cam.target.id === b.parent || cam.target === b)) && b !== state.sel) show = false;
        if (b.kind === 'moon' && b.R < 50 && b.pxR < 1 && b !== state.sel && cam.target !== b) show = false;
        if (b.kind === 'moon' && BYID.get(b.parent) && BYID.get(b.parent).pxR < 6 && b !== state.sel && !(cam.target && cam.target.id === b.parent)) show = false;
        if ((b.kind === 'asteroid' || b.kind === 'kbo') && !IMPORTANT.has(b.id) && b !== state.sel && cam.target !== b && b.dist > 3e7) show = false;
        // hidden behind a nearer disc?
        for (const d of disc) if (d.b !== b && d.s && d.b.dist < b.dist && Math.hypot(d.s[0] - s[0], d.s[1] - s[1]) < d.r) { show = false; break; }
        const w = b.name.length * 7 + 14, x0 = s[0] + Math.max(6, b.pxR / dpr + 4), box = [x0, s[1] - 9, x0 + w, s[1] + 9];
        if (show && placed.some(q => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1])) show = false;
        if (show) { placed.push(box); n++; s = [x0, s[1]]; }
      }
    }
    setLabel(b.id, s ? s[0] : 0, s ? s[1] - 8 : 0, b.name, b.kind + (b === state.sel ? ' sel' : ''), show);
  }
  // the names of worlds that have left the view (or a jump of the camera put out of it)
  { const inView = new Set(order.map(b => b.id)); for (const [id, e] of lblEls) if (typeof id === 'number' && !inView.has(id) && e.style.display !== 'none') e.style.display = 'none'; }
  // landing sites on the near side of a world seen up close (Apollo, Luna, Chang'e, Chandrayaan-3, SLIM, the Mars rovers, Huygens)
  const shownS = new Set();
  if (SITES) for (const [bid, list] of Object.entries(SITES)) {
    const b = BYID.get(+bid); if (!b || !b.onScreen || b.pxR / dpr < 140) continue;
    for (const [name, lat, lon] of list) {
      const cl = Math.cos(lat * D2R), nb = [cl * Math.cos(lon * D2R), cl * Math.sin(lon * D2R), Math.sin(lat * D2R)], nw = mv(b.M, nb);
      const top = cloudTopOf(b) && !underOf(b) ? b.R + cloudTopOf(b) : b.R, rel = vadd(b.rel, vscl(nw, top));
      if (vdot(nw, vnorm(vscl(rel, -1))) < 0.08) continue;                       // on the far side or right at the limb
      const s = project(VP, rel); if (!s) continue;
      const box = [s[0] - 4, s[1] - 7, s[0] + name.length * 6.2 + 12, s[1] + 7];
      if (placed.some(q => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1])) continue; placed.push(box);
      const id = 's:' + bid + ':' + name; shownS.add(id); setLabel(id, s[0] - 3, s[1] - 3, '<i></i>' + name, EMBED && bid === '399' ? 'site go' : 'site', true);
    }
  }
  for (const [id] of lblEls) if (typeof id === 'string' && id.startsWith('s:') && !shownS.has(id)) setLabel(id, 0, 0, '', '', false);
  // the brightest active comets in view
  const cs = layers.comets ? COMETNOW.filter(k => k.active && k.m < 13).sort((a, b) => a.m - b.m).slice(0, 6) : [], shown = new Set();
  for (const k of cs) {
    const s = project(VP, k.rel); if (!s || s[0] < 0 || s[1] < 0 || s[0] > innerWidth || s[1] > innerHeight) continue;
    const nm = k.name.replace(/^\s+|\s+$/g, ''), w = nm.length * 6.5 + 14, x0 = s[0] + 8, box = [x0, s[1] - 9, x0 + w, s[1] + 9];
    if (placed.some(q => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1])) continue;
    placed.push(box); shown.add('c:' + nm); setLabel('c:' + nm, x0, s[1] - 8, nm, 'comet' + (state.sel && state.sel.id === 'c:' + nm ? ' sel' : ''), true);
  }
  for (const [id, e] of lblEls) if (typeof id === 'string' && id.startsWith('c:') && !shown.has(id)) setLabel(id, 0, 0, '', '', false);
}

// ---------------------------------------------------------------- camera control
const ease = (x) => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
let fly = null, zoomVel = 0;
// a comfortable distance to frame a world, further back on a portrait screen so it still fits across
function viewDist(b) { if (b.kind === 'comet') { const k = b.k; return (k ? k.Ld * 1.25 : 2e6) * Math.max(1, 0.9 * innerHeight / innerWidth); }
  const d = b.id === 10 ? b.R * 4.5 : b.rings === 'saturn' ? b.R * 7 : b.kind === 'planet' ? b.R * 3.4 : b.R * 3.2; return d * Math.max(1, 0.9 * innerHeight / innerWidth); }
// fly to a world; 'look' (a body id, negative for the opposite side) sets the direction the world is seen from
function flyTo(b, dist, dur, look) {
  if (ringFrameOn() && b !== RINGPT) ringAnglesToWorld();
  const T0 = cam.T || (cam.target ? cam.target.pos : [0, 0, 0]);
  let bY = cam.yaw, bP = litFacePitch(b) ?? cam.pitch;
  if (Array.isArray(look)) { const s = vnorm(look); bY = Math.atan2(s[1], s[0]); bP = Math.asin(clamp(s[2], -1, 1)); }
  else if (look) { const o = BYID.get(Math.abs(look)); if (o) { const s = vscl(vnorm(vsub(o.pos, b.pos)), look < 0 ? -1 : 1); bY = Math.atan2(s[1], s[0]); bP = Math.asin(clamp(s[2], -1, 1)); } }
  const dY = ((bY - cam.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  const pf = Math.max(1, 0.9 * innerHeight / innerWidth);                     // portrait screens: step back to fit
  fly = { aR: cam.roll || 0, aT: T0.slice(), aD: cam.dist, b, bD: dist ? dist * pf : viewDist(b), t: 0, dur: TEST ? 1e-6 : dur || 3.2, aP: cam.pitch, bP, aY: cam.yaw, bY: cam.yaw + dY };
  cam.T = T0.slice(); cam.target = null; state.sel = b;
  if (innerWidth >= 700 || !infoEl.hidden) openInfo(b);                         // on a phone the card opens on a tap
}
// fly to a comet once the comet list has loaded (seen from slightly above its orbit, Sun to one side)
function flyToComet(name, iso, tries = 0) {
  if (!COMETS.length) { if (tries < 60) setTimeout(() => flyToComet(name, iso, tries + 1), 100); return; }
  if (iso) goTime(iso);
  updateComets(state.jd, cam.C); const b = cometBody(name); if (!b) return; updateCometBodies(state.jd, cam.C);
  // seen side-on, from a little above its orbit: the tail runs across the view and the Sun stays out of it
  const st = cometState(b.comet, state.jd), anti = vnorm(st.p), nrm = vnorm(vcross(st.p, st.v)), side = vnorm(vcross(nrm, anti));
  flyTo(b, null, null, vadd(vscl(side, Math.cos(0.45)), vscl(nrm, Math.sin(0.45))));
}
function goTime(iso) { state.t = Date.parse(iso); state.speed = 1; state.playing = true; syncTime(); updatePositions(state.t); }
// for a ringed planet: the camera pitch (at the current yaw) that puts it ~20 degrees above the sunlit face of the rings
function litFacePitch(b) {
  if (!b.rings || b.rings !== 'saturn') return null;
  const n = [b.M[2], b.M[5], b.M[8]], s = Math.sign(vdot(n, vnorm(vscl(b.pos, -1)))) || 1, want = s * Math.sin(20 * D2R);
  let best = cam.pitch, bd = 1e9;
  for (let p = -1.45; p <= 1.45; p += 0.005) { const v = [Math.cos(p) * Math.cos(cam.yaw), Math.cos(p) * Math.sin(cam.yaw), Math.sin(p)], d = Math.abs(vdot(v, n) - want) + Math.abs(p - cam.pitch) * 0.02; if (d < bd) { bd = d; best = p; } }
  return best;
}
function stepFly(dt) {
  if (!fly) return; fly.t = Math.min(1, fly.t + dt / fly.dur); const e = ease(fly.t);
  const Tb = fly.b.pos, gap = vlen(vsub(Tb, fly.aT));
  cam.T = vadd(fly.aT, vscl(vsub(Tb, fly.aT), e));
  const lift = Math.sin(Math.PI * e) * Math.max(0, Math.log(gap / Math.min(fly.aD, fly.bD))) * 0.55;
  cam.dist = Math.exp(Math.log(fly.aD) + (Math.log(fly.bD) - Math.log(fly.aD)) * e + lift);
  cam.pitch = fly.aP + (fly.bP - fly.aP) * e; cam.yaw = fly.aY + (fly.bY - fly.aY) * e; cam.roll = fly.aR * (1 - e);
  if (fly.t >= 1) { cam.target = fly.b; cam.T = null; fly = null; }
}
function minDist() { const t = cam.target; return t ? (t.kind === 'comet' ? 50 : t.kind === 'ringpt' ? t.R + 0.0015 : t.R + cloudTopOf(t) + Math.max(0.05, t.R * 2e-4)) : 1; }
function stepZoom(dt) {
  if (Math.abs(zoomVel) < 1e-4) { zoomVel = 0; return; }
  const k = zoomVel * Math.min(1, dt * 10); zoomVel -= k;
  const t = cam.target, r0 = t ? minDist() * 0.999 : 0, alt = Math.max(cam.dist - r0, 1e-3);
  cam.dist = clamp(r0 + alt * Math.exp(k), minDist(), EMBED ? 2e11 : 3e10);
  if (EMBED) EMBED.zoomed(k);
}
const ptr = new Map(); let lastPinch = null, dragged = 0;
cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); ptr.set(e.pointerId, { x: e.clientX, y: e.clientY }); dragged = 0; hideHint(); });
cv.addEventListener('pointerup', (e) => { ptr.delete(e.pointerId); lastPinch = null; });
cv.addEventListener('pointercancel', (e) => { ptr.delete(e.pointerId); lastPinch = null; });
cv.addEventListener('pointermove', (e) => {
  const p = ptr.get(e.pointerId); if (!p) return;
  let dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; dragged += Math.abs(dx) + Math.abs(dy);
  if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (lastPinch) zoomVel += Math.log(lastPinch / Math.max(d, 1)) * 1.5; lastPinch = d; return; }
  const t = cam.target, slow = t ? clamp((cam.dist - t.R) / t.R, 0.004, 1) : 1;
  if (cam.roll) { const c = Math.cos(cam.roll), s = Math.sin(cam.roll), x = dx * c + dy * s; dy = dy * c - dx * s; dx = x; }   // a rolled view: drag in its own axes
  cam.yaw -= dx * 0.005 * slow; cam.pitch = clamp(cam.pitch + dy * 0.005 * slow, -1.55, 1.55);
});
const onWheel = (e) => { e.preventDefault(); zoomVel += e.deltaY * (e.deltaMode ? 0.05 : 0.0016); hideHint(); };
cv.addEventListener('wheel', onWheel, { passive: false }); LBL.addEventListener('wheel', onWheel, { passive: false });   // over a name, too
cv.addEventListener('dblclick', (e) => { const b = pick(e.clientX, e.clientY); if (b) flyTo(b); });
cv.addEventListener('click', (e) => { if (dragged > 6) return; const b = pick(e.clientX, e.clientY); if (b) { state.sel = b; openInfo(b); } });
LBL.addEventListener('click', (e) => { const el = e.target.closest('.lb'); if (!el) return; const id = String(el.dataset.id);
  if (EMBED && id.startsWith('s:399:')) { EMBED.exitTo('iisc'); return; }
  if (id.startsWith('c:')) { const b = cometBody(id.slice(2)); if (b) { updateCometBodies(state.jd, cam.C); flyTo(b); } return; }
  if (!id.startsWith('s:')) { const b = BYID.get(+id); if (b) flyTo(b); } });
function pick(x, y) {
  const B = camBasis(), VP = viewProj(B); let best = null, bd = 1e9;
  for (const b of BODIES) { if (!b.onScreen) continue; const s = project(VP, b.rel); if (!s) continue; const d = Math.hypot(s[0] - x, s[1] - y), r = Math.max(10, b.pxR / dpr);
    if (d < r && b.dist < bd) { best = b; bd = b.dist; } }
  return best;
}
addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT') return; const k = e.key;
  if (k === ' ') { e.preventDefault(); togglePlay(); } else if (k === '+' || k === '=') zoomVel -= 0.6; else if (k === '-') zoomVel += 0.6;
  else if (k === 'n' || k === 'N') setNow(); else if (k === 'l' || k === 'L') toggleLayer('labels'); else if (k === 'o' || k === 'O') toggleLayer('orbits');
  else if (k === 'Escape') { closeSheet(); document.getElementById('list').classList.remove('open'); }
  else if (k === ']') speedStep(1); else if (k === '[') speedStep(-1);
});
const hint = document.getElementById('hint'); function hideHint() { hint.style.opacity = 0; } setTimeout(hideHint, 9000);

// ---------------------------------------------------------------- time
const SPEEDS = [-31557600, -2629800, -604800, -86400, -3600, -60, -1, 1, 60, 3600, 86400, 604800, 2629800, 31557600];
const SPEEDNAME = (s) => { const a = Math.abs(s), n = a >= 31557600 ? '1 year' : a >= 2629800 ? '1 month' : a >= 604800 ? '1 week' : a >= 86400 ? '1 day' : a >= 3600 ? '1 hour' : a >= 60 ? '1 minute' : '1 second'; return (s < 0 ? '−' : '') + n + ' per second'; };
function togglePlay() { state.playing = !state.playing; syncTime(); }
function speedStep(d) { let i = SPEEDS.indexOf(state.speed); if (i < 0) i = 7; i = clamp(i + d, 0, SPEEDS.length - 1); state.speed = SPEEDS[i]; state.playing = true; syncTime(); }
function setNow() { state.t = Date.now(); state.speed = 1; state.playing = true; syncTime(); }
function syncTime() { const b = document.getElementById('tplay'); b.textContent = state.playing ? '❚❚' : '▶'; b.setAttribute('aria-pressed', String(state.playing)); document.getElementById('tspeed').textContent = state.playing ? SPEEDNAME(state.speed) : 'paused'; }
const tset = document.getElementById('tset');
document.getElementById('tread').onclick = () => { tset.hidden = false; tset.value = new Date(state.t).toISOString().slice(0, 19); tset.focus(); try { tset.showPicker && tset.showPicker(); } catch (e) {} };
tset.addEventListener('change', () => { const v = Date.parse(tset.value + 'Z'); if (isFinite(v)) { state.t = v; syncTime(); } });
tset.addEventListener('blur', () => { tset.hidden = true; });
document.getElementById('tplay').onclick = togglePlay; document.getElementById('tfwd').onclick = () => speedStep(1); document.getElementById('tback').onclick = () => speedStep(-1); document.getElementById('tnow').onclick = setNow;

// ---------------------------------------------------------------- layers
document.getElementById('layersBtn').onclick = (e) => { const l = document.getElementById('layers'); l.classList.toggle('open'); e.currentTarget.setAttribute('aria-expanded', String(l.classList.contains('open'))); };
function toggleLayer(k) { layers[k] = !layers[k]; const b = document.getElementById('L_' + k); if (b) b.setAttribute('aria-pressed', String(layers[k])); if (k === 'surface') infoEl._static = null; if (k === 'wind') document.getElementById('windKey').hidden = !layers.wind; }
for (const k of Object.keys(layers)) { const b = document.getElementById('L_' + k); if (b) b.onclick = () => toggleLayer(k); }
state.dotFloor = 0.5; state.orbitGain = 1; state.astShow = 0;
// how many of the ~1.6 million small bodies to draw (brightest first): all on a desktop, fewer on phones, fewer still if frames drop
const MOB = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 1100);
state.astN = MOB ? 300000 : 2000000;
setInterval(() => { if (TEST || document.hidden) return; if (fps < 28 && state.astN > 60000) state.astN = Math.round(state.astN * 0.7); else if (fps > 55 && state.astN < (MOB ? 600000 : 2000000)) state.astN = Math.round(state.astN * 1.15); }, 2000);

// ---------------------------------------------------------------- the list of bodies
const listEl = document.getElementById('listIn');
function buildList() {
  const groups = [];
  const kids = (id) => BODIES.filter(b => b.parent === id && b.kind === 'moon').sort((a, b) => (b.R - a.R));
  const row = (b, cls) => `<button class="it ${cls || ''}" data-id="${b.id}">${b.name}<small>${b.kind === 'moon' ? (b.R >= 1 ? Math.round(b.R * 2) + ' km' : '') : ''}</small></button>`;
  let h = row(BYID.get(10), 'top');
  const visited = BODIES.filter(b => (b.kind === 'asteroid' || b.kind === 'kbo') && b.id !== 2000004).sort((a, b) => a.name.localeCompare(b.name));
  for (const pid of [199, 299, 399, 499, 2000001, 2000004, 'visited', 599, 699, 799, 899, 999]) {
    if (pid === 'visited') { h += `<details class="sub"><summary>${visited.length} asteroids and a Kuiper-belt world explored or shaped</summary>${visited.map(x => row(x, 'sub2')).join('')}</details>`; continue; }
    const p = BYID.get(pid); if (!p) continue;
    const m = kids(pid);
    h += row(p, 'top');
    if (m.length) { const major = m.filter(x => x.R >= 50), minor = m.filter(x => x.R < 50);
      h += major.map(x => row(x, 'sub')).join('');
      if (minor.length) h += `<details class="sub"><summary>${minor.length} smaller moons</summary>${minor.map(x => row(x, 'sub2')).join('')}</details>`; }
  }
  listEl.innerHTML = h;
}
listEl.addEventListener('click', (e) => { const el = e.target.closest('button.it'); if (!el) return; const b = BYID.get(+el.dataset.id); if (b) { flyTo(b); if (innerWidth < 700) document.getElementById('list').classList.remove('open'); } });
document.getElementById('find').addEventListener('input', (e) => { const q = e.target.value.trim().toLowerCase(); for (const el of listEl.querySelectorAll('button.it')) el.hidden = q && !el.textContent.toLowerCase().includes(q); for (const d of listEl.querySelectorAll('details')) if (q) d.open = true; });
document.getElementById('listBtn').onclick = (e) => { e.stopPropagation(); document.getElementById('list').classList.toggle('open'); };

// ---------------------------------------------------------------- the info card
const infoEl = document.getElementById('info');
const G = 6.6743e-20;                                      // km^3 kg^-1 s^-2
const fmt = (x, d = 3) => { if (x == null || !isFinite(x)) return '—'; const a = Math.abs(x); return a >= 1e5 || (a > 0 && a < 1e-3) ? x.toExponential(d - 1).replace('e+', '×10^').replace('e-', '×10^-') : x.toLocaleString('en-US', { maximumSignificantDigits: d + 1 }); };
const dur = (d) => Math.abs(d) < 2 ? (Math.abs(d) * 24).toFixed(2) + ' h' : Math.abs(d) < 400 ? Math.abs(d).toFixed(2) + ' days' : (Math.abs(d) / 365.25).toFixed(2) + ' years';
function openInfo(b) { infoEl.dataset.id = b.id; infoEl.hidden = false; infoEl._static = null; }
document.getElementById('infoClose').onclick = () => { infoEl.hidden = true; state.sel = null; };
infoEl.addEventListener('click', (e) => { const c = e.target.closest('button.ch'); if (!c) return; state.sunCh = c.dataset.ch; state.adaptReset = true; infoEl._static = null; });
function infoStatic(b) {
  const rows = [];
  rows.push(['Mean radius', fmt(b.R, 4) + ' km']);
  if (b.radii && Math.abs(b.radii[0] - b.radii[2]) > 1) rows.push(['Radii (IAU)', b.radii.map(r => fmt(r, 4)).join(' × ') + ' km']);
  if (b.GM) { const M = b.GM / G, V = 4 / 3 * Math.PI * b.radii[0] * b.radii[1] * b.radii[2]; rows.push(['Mass', fmt(M, 4) + ' kg']); rows.push(['Mean density', (M / V / 1e12).toFixed(3) + ' g/cm³']);
    const g = b.GM / (b.R * b.R) * 1000, ve = Math.sqrt(2 * b.GM / b.R);
    rows.push(['Surface gravity', (g >= 0.1 ? g.toFixed(3) : fmt(g, 3)) + ' m/s²']); rows.push(['Escape velocity', ve >= 1 ? ve.toFixed(2) + ' km/s' : (ve * 1000).toPrecision(3) + ' m/s']); }
  if (b.rm) { const P = 360 / b.rm.pm[1]; rows.push(['Rotation (sidereal)', (P < 0 ? 'retrograde, ' : '') + dur(P)]); }
  else if (b.spinH) rows.push(['Rotation', dur(b.spinH / 24)]);
  if (b.el && b.el.a && b.parent === 10 && !PERIOD[b.id]) { rows.push(['Orbit', b.el.a.toFixed(3) + ' AU, e ' + b.el.e.toFixed(3) + ', i ' + b.el.i.toFixed(2) + '°']); rows.push(['Orbital period', dur(365.25 * Math.pow(b.el.a, 1.5))]); }
  if (b.el && b.el.P) rows.push(['Orbital period', dur(b.el.P)]);
  if (b.el && b.el.a && b.kind === 'moon') rows.push(['Mean distance from ' + BYID.get(b.parent).name, fmt(b.el.a, 4) + ' km']);
  if (PERIOD[b.id]) rows.push(['Orbital period', dur(PERIOD[b.id])]);
  if (b.p != null && b.id !== 10) rows.push(['Geometric albedo', b.p.toFixed(3)]);
  const nm = b.children.filter(c => c.kind === 'moon').length; if (nm) rows.push(['Known moons', nm + (b.ep122 ? ` <span class="dim">(${b.ep122.moons75} known in 1975)</span>` : '')]);
  if (b.ep122) rows.push(['Radius known in 1975', fmt(b.ep122.R75, 4) + ' km <span class="dim">(NASA EP-122)</span>']);
  if (b.facts) for (const [k, v] of Object.entries(b.facts)) rows.push([k, v]);
  let src = b.tex && b.tex.credit ? `<p class="src">${b.tex.credit}${b.tex.note ? '. ' + b.tex.note : ''}</p>` : '';
  if (b.under && b.tex && b.tex[b.under]) src += `<p class="src">${layers.surface ? '<b>Now showing:</b> ' : 'With “Under the clouds”: '}${b.underNote}. ${b.tex[b.under].credit || ''}</p>`;
  if (b.shape) src += `<p class="src">Shape: ${b.shape.credit} (${b.shape.nt.toLocaleString('en-US')} facets).</p>`;
  { const g = generatedNote(b); if (g) src += `<p class="src">${g}</p>`; }
  // the Sun: which light to see it in (visible, or one of SDO's ultraviolet channels)
  if (b.id === 10 && b.tex && b.tex.channels && b.tex.channels.length > 1) {
    const names = { wl: 'Visible', tc: 'True colour', wlc: 'Corona', a171: '171 Å', a193: '193 Å', a211: '211 Å', a304: '304 Å', a1700: '1700 Å' };
    const tips = { wl: 'Visible light (the photosphere, ~5,800 K) in the orange colours observatories show it in', tc: 'Visible light as it is: white, the cooler limb darker and warmer', wlc: 'The corona in white light, behind an occulting disc, as a coronagraph or a total eclipse shows it', a171: 'Fe IX, ~0.7 million K: coronal loops', a193: 'Fe XII, ~1.5 million K: the corona and coronal holes', a211: 'Fe XIV, ~2 million K: active regions', a304: 'He II, ~50,000 K: chromosphere and transition region, prominences', a1700: 'ultraviolet continuum: the photosphere and temperature minimum' };
    const chs = ['wl', 'tc', 'wlc', ...b.tex.channels.filter(c => c !== 'mag' && c !== 'wl')], cur = sunTrue() ? 'tc' : sunChannel();
    const lim = b.tex.limb && b.tex.limb[cur];
    const txt = cur === 'wl' ? 'Visible light as solar observatories show it: its brightness through an orange colour table, as in SDO/HMI and DKIST images (the light itself is white: see True colour). Sunspots from SDO/HMI today; granulation generated to the measured statistics.'
      : cur === 'wlc' ? 'The corona in white light, as a coronagraph (SOHO/LASCO, Mauna Loa K-Cor, Proba-3) or a total eclipse shows it: sunlight scattered by the corona\'s free electrons (Thomson scattering, the K-corona) and by dust (the F-corona), a millionth of the disc\'s brightness. The disc is hidden behind an occulter to 1.1 solar radii. Brightness from Baumbach\'s measured profile; its shape - helmet streamers along the current sheet, darker coronal holes with plumes - from today\'s potential-field model of SDO\'s magnetogram: a model of the electron density, not a photograph.'
      : cur === 'tc' ? 'Visible light in its true colour, as through a neutral solar filter: white, the limb (shallower, cooler gas) darker and warmer. Sunspots from SDO/HMI today; granulation generated to the measured statistics.'
      : 'SDO/AIA ' + names[cur] + ': ' + tips[cur] + '. ' + (lim ? 'Above the limb: SDO\'s own image of ' + lim.ts.slice(0, 4) + '-' + lim.ts.slice(4, 6) + '-' + lim.ts.slice(6, 8) + ' ' + lim.ts.slice(9, 11) + ':' + lim.ts.slice(11, 13) + ' UT, shown while the Sun is seen from near the direction SDO saw it from; elsewhere, the same plasma modelled edge-on (optically thin, falling off with its scale height).' : 'The corona above the limb is the same plasma seen edge-on (optically thin, falling off with its scale height).');
    const F = b.tex.field, vE = windAtEarth(), SW = b.tex.spaceWeather;
    const fld = F ? `<p class="src"><b>Magnetic field</b> (layer “Magnetic field”): a potential-field source-surface model computed from SDO/HMI's magnetogram of ${F.ts.slice(6, 8)} Nov ${F.ts.slice(9, 11)}:${F.ts.slice(11, 13)} UT - ${F.nLoops.toLocaleString()} closed loops (white) and the open field of the coronal holes (green: pointing away from the Sun, magenta: toward it; ${Math.round(F.open * 100)}% of the surface). In the SDO channels the loops glow with the plasma that fills them, in hydrostatic equilibrium (Rosner-Tucker-Vaiana loop scaling). Only the side facing Earth was measured: the far side is taken as quiet. ` +
      `<b>Solar wind</b> (layer “Solar wind”): Wang-Sheeley-Arge speeds at the source surface (2.5 solar radii), carried out along Parker spirals, with the heliospheric current sheet${vE ? `; this model gives <b>${Math.round(vE)} km/s</b> reaching Earth now` : ''}${SW ? ` (measured by DSCOVR: ${SW.v} km/s, ${SW.when})` : ''}.</p>` : '';
    const sw = SW ? `<p class="src"><b>Today</b> (${SW.src}): sunspot number ${SW.ssn}, 10.7 cm flux ${SW.f107}, Carrington rotation ${SW.cr}; ${SW.regions}. X-ray flux ${SW.xray}; geomagnetic activity ${SW.kp}. Sunspot fine structure close up (penumbral filaments, umbral dots) is generated from spot MHD, below what HMI resolves.</p>` : '';
    src = `<div class="chans" role="group" aria-label="Seen in">${chs.map(c => `<button class="btn ch" data-ch="${c}" aria-pressed="${cur === c}" title="${tips[c] || ''}">${names[c] || c}</button>`).join('')}</div>` +
      `<p class="src">${txt}</p>` + fld + sw + src;
  }
  return `<h2>${b.name}</h2><p class="kind">${b.kind === 'moon' ? 'Moon of ' + BYID.get(b.parent).name : b.kind === 'dwarf' ? 'Dwarf planet' : b.kind === 'star' ? 'Our star' : b.kind === 'asteroid' ? 'Asteroid' : b.kind === 'kbo' ? 'Kuiper-belt object' : b.kind === 'comet' ? 'Comet' : 'Planet'}</p>` +
    `<table>${rows.map(r => `<tr><th>${r[0]}</th><td>${r[1]}</td></tr>`).join('')}</table>${src}<div id="infoLive"></div>`;
}
function ui(B) {
  const d = new Date(state.t);
  const tz = d.toLocaleString('en-GB', { timeZoneName: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
  const s = d.toISOString().slice(0, 19).replace('T', '  ') + ' UTC';
  const el = document.getElementById('tread'); if (el._s !== s) { el.textContent = s; el._s = s; document.getElementById('tlocal').textContent = d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }) + ', ' + tz; }
  if (!infoEl.hidden) {
    const iid = infoEl.dataset.id, b = iid.startsWith('c:') ? COMETBODY.get(iid.slice(2)) : BYID.get(+iid); if (!b) return;
    if (!infoEl._static) { infoEl.querySelector('.in').innerHTML = infoStatic(b); infoEl._static = true; }
    if (state.frame % 6 === 0) {
      const live = document.getElementById('infoLive'); if (!live) return;
      const rS = vlen(b.pos), E = BYID.get(399), rE = vlen(vsub(b.pos, E.pos)), rows = [];
      if (b.id !== 10) rows.push(['From the Sun', (rS / AU).toFixed(5) + ' AU <span class="dim">(' + fmt(rS, 4) + ' km)</span>']);
      if (b.id !== 399) rows.push(['From Earth', fmt(rE, 5) + ' km <span class="dim">(light ' + dur(rE / LIGHT / 86400) + ')</span>']);
      rows.push(['From the camera', fmt(Math.max(b.dist - b.R, 0), 4) + ' km above the surface']);
      if (b.kind === 'comet') { const k = b.k; if (k) { rows.push(['Magnitude seen from Earth', (k.Mr + 5 * Math.log10(Math.max(rE / AU, 1e-6))).toFixed(1)]); rows.push(['Dust tail (model)', fmt(k.Ld, 3) + ' km']); } }
      else {
      if (b.M && b.id !== 10) { const ss = bodyLatLon(b, vnorm(vscl(b.pos, -1))); rows.push(['Sub-solar point', ss.lat.toFixed(2) + '°, ' + ss.lon.toFixed(2) + '°E']); }
      if (b.M) { const so = bodyLatLon(b, vnorm(vscl(b.rel, -1))); rows.push(['Below the camera', so.lat.toFixed(2) + '°, ' + so.lon.toFixed(2) + '°E']); } }
      live.innerHTML = `<table class="live">${rows.map(r => `<tr><th>${r[0]}</th><td>${r[1]}</td></tr>`).join('')}</table>`;
    }
  }
}

// ---------------------------------------------------------------- views
const VIEWS = [
  ['Earth and the Moon, now', () => flyTo(BYID.get(399), 6.5e4)],
  ['The Moon', () => flyTo(BYID.get(301))],
  ['The Sun', () => flyTo(BYID.get(10))],
  ['Saturn and its rings', () => flyTo(BYID.get(699), 4.2e5)],
  ['Inside Saturn\'s A ring: the particles', () => flyToRing()],
  ['Jupiter and the Galilean moons', () => flyTo(BYID.get(599), 2.6e6)],
  ['Mars', () => flyTo(BYID.get(499))],
  ['The inner Solar System', () => { flyTo(BYID.get(10), 6.5e8); }],
  ['The whole Solar System', () => { flyTo(BYID.get(10), 1.1e10); }],
  ['Pluto and Charon round their barycentre', () => flyTo(BYID.get(999), 6e4)],
  ['Total eclipse of the Moon, 3 March 2026', () => { goTime('2026-03-03T11:33:40Z'); flyTo(BYID.get(301), 1.2e4, null, 399); }],
  ['Earthshine on the new Moon, 9 December 2026', () => { goTime('2026-12-09T01:00:00Z'); flyTo(BYID.get(301), 1.0e4, null, 399); }],
  ['Earth eclipsing the Sun: the corona', () => flyTo(BYID.get(399), 9e5, null, -10)],
  ["Halley's Comet, March 1986", () => flyToComet('1P/Halley', '1986-03-10T00:00:00Z')],
  ['Comet NEOWISE, July 2020', () => flyToComet('C/2020 F3 (NEOWISE)', '2020-07-15T00:00:00Z')],
  ['Itokawa, sampled by Hayabusa (JAXA)', () => flyTo(BYID.get(2025143), 1.3)],
  ['Bennu, sampled by OSIRIS-REx', () => flyTo(BYID.get(2101955), 1.4)],
  ['Eros, landed on by NEAR Shoemaker', () => flyTo(BYID.get(2000433), 60)],
  ['Vesta, mapped by Dawn', () => flyTo(BYID.get(2000004), 1400)],
];
const viewsEl = document.getElementById('views');
VIEWS.forEach(([n, f]) => { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { viewsEl.classList.remove('open'); f(); }; viewsEl.appendChild(b); });
document.getElementById('viewsBtn').onclick = (e) => { e.stopPropagation(); viewsEl.classList.toggle('open'); };
addEventListener('click', (e) => { if (!viewsEl.contains(e.target) && e.target.id !== 'viewsBtn') viewsEl.classList.remove('open'); });
document.getElementById('zin').onclick = () => { zoomVel -= 0.9; }; document.getElementById('zout').onclick = () => { zoomVel += 0.9; };

// ---------------------------------------------------------------- the physics and data sheet
const sheet = document.getElementById('sheet');
function closeSheet() { sheet.classList.remove('open'); }
sheet.addEventListener('click', (e) => { if (e.target === sheet) closeSheet(); });
document.getElementById('infoBtn').onclick = () => { buildCredits(); sheet.classList.add('open'); };
// what this page is actually made of, from the data it loaded
function buildCredits() {
  const el = document.getElementById('credits'); if (!el || el._done) return; el._done = true;
  const rows = [], maps = new Map();
  for (const b of BODIES) { const c = b.tex && b.tex.credit; if (c) { if (!maps.has(c)) maps.set(c, []); maps.get(c).push(b.name); } }
  rows.push(['Positions', 'Astronomy Engine (VSOP87, ELP, L1.2, TOP2013); JPL Solar System Dynamics satellite mean elements, re-anchored to JPL Horizons (DE440 and satellite ephemerides) on 27 November 2026; JPL Small-Body Database']);
  // accuracy of the moons, measured against JPL Horizons (science/evidence P2-MOON-24, P2-MOON-NEW; decision D4, 3 Dec 2026)
  rows.push(['Moon accuracy', 'Checked against JPL Horizons: within ±30 days of 24 November 2026 the twelve moons tested sit within 0.8° of their orbital position (Enceladus 1.8°). Mean elements drift with time (Mimas 64° off by the year 2000, Himalia 53°), so far from November 2026 the moons other than our Moon and Jupiter\u2019s four large ones are only indicative. Fits to JPL\u2019s ephemerides for 2000\u20132050 will replace them.']);
  rows.push(['Rotation', 'IAU WGCCRE 2015 (Archinal et al. 2018), NASA NAIF pck00011']);
  for (const [c, names] of maps) rows.push(['Maps: ' + names.join(', '), c]);
  const sh = BODIES.filter(b => b.shape); if (sh.length) rows.push(['Shapes', sh.map(b => b.name + ' (' + b.shape.credit + ')').join('; ')]);
  for (const [n, r] of Object.entries(RINGS)) if (r.src) rows.push(['Rings of ' + n[0].toUpperCase() + n.slice(1), r.src]);
  rows.push(['Stars', 'HYG database v4.1 (Hipparcos, Yale Bright Star, Gliese; CC BY-SA 4.0)']);
  if (TEXMAN.sky && TEXMAN.sky.credit) rows.push(['Milky Way', TEXMAN.sky.credit]);
  if (NAST) rows.push(['Asteroids and Kuiper-belt objects', NAST.toLocaleString('en-US') + ' orbits from the JPL Small-Body Database']);
  if (COMETS.length) rows.push(['Comets', COMETS.length.toLocaleString('en-US') + ' orbits from the JPL Small-Body Database']);
  { const S = BYID.get(10) && BYID.get(10).tex; if (S && S.t0) rows.push(['The Sun', (S.credit || 'NASA SDO') + ', ' + new Date(S.t0).toISOString().slice(0, 16).replace('T', ' ') + ' UTC']); }
  el.innerHTML = '<table>' + rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join('') + '</table>';
}
document.getElementById('sheetIn').innerHTML = "<h2>Physics and data<\/h2>\n<p>Nothing here is a painting of the Solar System. Every world sits where the equations of celestial mechanics put it at the date shown, turns as the International Astronomical Union's rotation models say it turns, and is wrapped in the surface its missions photographed. Light comes from the Sun alone (and, faintly, from the worlds it lights): brightness falls off with distance, surfaces scatter it the way their soils, ices and clouds measurably do, and the camera adapts its exposure like an eye.<\/p>\n\n<h3>1. Where everything is<\/h3>\n<p>The Sun, planets, Pluto and the Moon come from Astronomy Engine (Don Cross), which evaluates the VSOP87 planetary theory (Bretagnon &amp; Francou 1988) truncated so that every position stays within one arcminute of the US Naval Observatory's NOVAS on JPL's DE405 ephemeris; Pluto comes from a gravitational simulation fitted to TOP2013, and the Moon from a lunar theory held to the same standard. The four Galilean moons follow the L1.2 theory (Lainey et al. 2004).<\/p>\n<p>The other 456 known moons follow JPL's mean orbital elements: ellipses in each moon's Laplace plane whose periapsis and node precess at the measured rates. Those elements date from 2000, and after 27 years a fast moon's phase can be far off, so each one has been re-anchored to JPL Horizons: its orbit plane and phase are fitted to Horizons' state vector for 27 November 2026, and checked against further positions months away.<\/p>\n<span class=\"eq\">\u03bb\u0307 = 360\u00b0/P (sidereal)      \u1e40 = \u03bb\u0307 \u2212 \u03c9\u0307 \u2212 cos i \u00b7 \u03a9\u0307      M = M0 + \u1e40 (t \u2212 t0)      E \u2212 e sin E = M\nx = a (cos E \u2212 e),  y = a \u221a(1 \u2212 e\u00b2) sin E      r = Rz(\u03a9) Rx(i) Rz(\u03c9) (x, y, 0),  then Laplace plane \u2192 ICRF \u2192 J2000 ecliptic<\/span>\n<p>Pluto and Charon circle a common centre of mass 2,100 km outside Pluto, once every 6.39 days; Nix, Styx, Kerberos and Hydra orbit that barycentre, not Pluto.<\/p>\n<p>Checked against JPL Horizons for 27 November 2026:<\/p>\n<table><tr><th>Bodies<\/th><th>Error<\/th><\/tr>\n<tr><td>Mars, Jupiter, Saturn, Neptune, Pluto<\/td><td>0.0002\u00b0\u20130.004\u00b0 as seen from the Sun<\/td><\/tr>\n<tr><td>The Moon<\/td><td>12 km<\/td><\/tr>\n<tr><td>Io (L1.2)<\/td><td>127 km<\/td><\/tr>\n<tr><td>Titan, Charon, Nereid, six months on and a year back<\/td><td>0.00\u00b0\u20130.09\u00b0 along the orbit<\/td><\/tr>\n<tr><td>Phobos, Triton, Iapetus, Himalia (same span)<\/td><td>0.1\u00b0\u20130.4\u00b0<\/td><\/tr>\n<tr><td>Mimas, Enceladus, Miranda, Hydra (same span)<\/td><td>0.3\u00b0\u20130.7\u00b0<\/td><\/tr>\n<tr><td>Bennu, Ryugu, Itokawa, Eros, Didymos, Apophis, Arrokoth<\/td><td>under 0.4 arcminute as seen from Earth<\/td><\/tr><\/table>\n<p>Eighty-three moons whose published periods were too coarse (Phobos' alone was 0.75\u00b0 a day off) also had their mean motion corrected from Horizons positions 3, 9 and 90 days later.<\/p>\n<p>The scene is heliocentric, in the J2000 ecliptic frame, in kilometres and double precision; the graphics card only ever receives positions relative to the camera, and depth is logarithmic in true distance, so a boulder a few metres below you and Neptune 4.5 billion km away share one depth buffer.<\/p>\n\n<h3>2. How everything turns<\/h3>\n<p>Orientation follows the IAU Working Group on Cartographic Coordinates and Rotational Elements (Archinal et al. 2018), read from NASA NAIF's pck00011 kernel, including the nutation\u2013precession terms of the Moon and the satellites, and Mars' long-period terms, whose phase angles are quadratic in time:<\/p>\n<span class=\"eq\">\u03b10 = a0 + a1 T + \u03a3 a\u1d62 sin J\u1d62      \u03b40 = d0 + d1 T + \u03a3 d\u1d62 cos J\u1d62      W = W0 + W1 d + \u03a3 w\u1d62 sin J\u1d62      J\u1d62 = J0 + J1 T + J2 T\u00b2\n(T: Julian centuries, d: days from J2000.0;  body \u2192 sky:  Rz(\u03b10 + 90\u00b0) Rx(90\u00b0 \u2212 \u03b40) Rz(W))<\/span>\n<p>The point below Earth and the point below the Sun on every planet agree with Horizons to 0.06\u00b0 in longitude and 0.002\u00b0 in latitude. So Earth shows the right face for the time of day, Saturn's rings tilt as they really do this year (the Sun is 10\u00b0 south of them), and the Moon keeps its near side to us with its true librations.<\/p>\n\n<h3>3. How light is reflected<\/h3>\n<p>Airless rocky surfaces use the Lunar-Lambert law (McEwen 1991) with the Moon's measured phase dependence and an opposition surge; icy moons a more Lambertian version; giant planets and cloud decks Minnaert's law of limb darkening:<\/p>\n<span class=\"eq\">I/F = A [ 2 L(\u03b1) \u03bc0 / (\u03bc0 + \u03bc) + (1 \u2212 L(\u03b1)) \u03bc0 ]          L(\u03b1) = 1 \u2212 0.019 \u03b1 + 2.42\u00d710\u207b\u2074 \u03b1\u00b2 \u2212 1.46\u00d710\u207b\u2076 \u03b1\u00b3\nI/F = A \u03bc0^k \u03bc^(k\u22121)   (Minnaert)          radiance = (I/F) \u00b7 E / \u03c0,   E = E\u2295 (1 AU / r)\u00b2<\/span>\n<p>Maps load at the missions' own resolution, a tile at a time: each map is a pyramid of 256-pixel tiles, and the page fetches, for every patch of a world in view, the level whose texels are about the size of a screen pixel (a virtual texture, as in Real-Time Rendering \u00a719.10), so flying down to a world sharpens it all the way to the mosaic's limit.<\/p>\n<p>Each map is scaled so its mean equals the body's measured geometric albedo; colours carry hue only. Earth adds a microfacet sun-glint on its oceans, cloud shadows and the night-side lights. Earth's clouds are those of a real day, 26 November 2026, from the VIIRS imagers on NOAA-20 and NOAA-21: a cloud is what is brighter and greyer than the cloud-free Blue Marble beneath it; sun glint, which the two satellites see in different places, is taken from whichever saw less of it; and snow, which the satellites' own snow product (NDSI) recognises, is moved from the clouds to the ground. Below the 5 km of that map, a partly cloudy patch is drawn as cumulus covering that fraction of it (generated, not observed). City lights are VIIRS Black Marble radiances at their physical brightness, about a millionth of sunlit ground, so they show only when the night side fills the view and the eye adapts to it. A moon's night side is lit by its planet: earthshine on the Moon, Jupiter-light on Io, Saturn-light on its moons:<\/p>\n<span class=\"eq\">E_planet = E_sun(planet) \u00b7 p \u00b7 \u03a6(\u03b1) \u00b7 (R / d)\u00b2      (\u03a6: Lambert-sphere phase law)<\/span>\n\n<h3>3b. The Sun's surface<\/h3>\n<p>The photosphere is drawn from the temperature of the layer we see, not painted. In a grey atmosphere in radiative equilibrium T\u2074 = \u00be T<sub>eff<\/sub>\u2074 (\u03c4 + \u2154) (Eddington), and the light leaving a point of the disc comes from about optical depth \u03c4 = \u03bc (Eddington\u2013Barbier), so the limb, where we look in at a slant and see shallower, cooler gas, is darker and redder. Each temperature becomes a colour through Planck's law and the CIE colour-matching functions:<\/p>\n<span class=\"eq\">I_\u03bb(\u03bc) = B_\u03bb( T(\u03c4 = \u03bc) ),     T\u2074 = \u00be (5772 K)\u2074 (\u03bc + \u2154)        \u2192 centre 6100 K, limb 4850 K<\/span>\n<p>Granulation: convection cells about 1 Mm across (Principles of Heliophysics, \u00a79.1) whose hot centres rise and whose cool, narrow lanes sink, living ~5\u201310 minutes. They are generated, not observed (no instrument maps every granule of the Sun), and appear only when they span more than a pixel. Sunspots and faculae come from the day's SDO/HMI images when present: the observed brightness ratio at 617 nm is read as a cooler layer (umbrae \u2248 4000 K), and faculae, the hot walls of magnetic flux tubes seen sideways, brighten toward the limb. Close up, the camera shows the disc as a solar telescope does: exposed for the disc, with a linear brightness scale.<\/p>\n<p>In SDO's extreme-ultraviolet channels (171, 193, 211, 304 \u00c5) the light comes from the corona itself: plasma at 0.05\u20132 million K that is optically thin, so what a line of sight collects is the emission measure along it. The page treats each channel's light as coming from a layer whose emission (\u221d n\u00b2) falls with the hydrostatic scale height, H = kT/(\u03bc m_H g), halved: about 22,000 km at 171 \u00c5, 40,000 km at 193 \u00c5, 7,000 km for the 304 \u00c5 transition region. Looking in at a slant crosses more of it, by Chapman's grazing-incidence function, which brightens the limb; past the limb the same layer is seen edge-on through both halves of the line of sight:<\/p>\n<span class=\"eq\">I(\u03bc) = I\u2080 Ch(R/H, \u03bc)            I(b > R) = I\u2080 \u221a(2\u03c0 b / H) e^(\u2212(b\u2212R)/H)<\/span>\n<p>The map I\u2080 comes from the day's SDO images, de-projected with the same function. The Sun's surface turns faster at the equator (25 days) than near the poles (~34 days); every map is carried along by that differential rotation (Snodgrass &amp; Ulrich 1990) as time runs.<\/p>\n\n<h3>4. Eclipses and the corona<\/h3>\n<p>Every moon and planet casts an umbra and penumbra, computed from the overlap of its disc with the Sun's. Inside Earth's shadow the Moon is lit only by sunlight bent through Earth's atmosphere: about 13 magnitudes fainter than the full Moon and deep red, darkest at the centre of the shadow. When a world hides the Sun, the corona appears: sunlight scattered by free electrons and dust, by the impact parameter p of the line of sight (Baumbach 1937, in units of the mean brightness of the disc):<\/p>\n<span class=\"eq\">I/I\u2299 = 10\u207b\u2076 (0.0532 p^\u22122.5 + 1.425 p^\u22127 + 2.565 p^\u221217)<\/span>\n\n<h3>5. Atmospheres<\/h3>\n<p>Earth, Mars, Venus, Titan and Pluto are wrapped in single-scattering atmospheres, integrated along every pixel's ray: Rayleigh scattering by molecules (\u221d \u03bb\u207b\u2074, which makes Earth's limb blue), Mie scattering and absorption by aerosols and dust (Mars' butterscotch haze, Titan's orange smog with its blue upper haze), and ozone absorption, with sunlight reddened on its way down at the terminator.<\/p>\n<span class=\"eq\">L = \u222b T(0,s) [ \u03b2R(s) PR(\u03b8) + \u03b2M(s) PM(\u03b8) ] T(s, Sun) E ds,     T = exp(\u2212\u222b \u03b2 ds),   \u03b2(h) = \u03b20 e^(\u2212h/H)<\/span>\n<p>Venus shows what an eye would see: the almost featureless top of its sulphuric-acid clouds at 70 km. Titan shows its haze. \u201cUnder the clouds\u201d replaces them with what only instruments see: Magellan's radar map of Venus and Cassini's 938 nm map of Titan's surface. Both are false views and are labelled as such.<\/p>\n\n<h3>6. Rings<\/h3>\n<p>Saturn's rings are a radial optical-depth profile (its source is listed below); each ring element scatters sunlight on its lit face and transmits it to its unlit face (single scattering, as in Cuzzi et al. 2009), and lets through exp(\u2212\u03c4/\u03bc) of what lies behind it. The planet's shadow falls on the rings and the rings' shadow on the planet, each filtered to the size of a pixel so fine ringlets do not shimmer. The lit face of the rings also lights the planet (ringshine), which is how Saturn's night side shows in backlit views:<\/p>\n<span class=\"eq\">E_ring(P) = (E/\u03c0) \u03a3 I/F(\u03c4, \u03bc0, \u03bc) cos \u03b8_P cos \u03b8_Q dA / d\u00b2     (patches in the planet's shadow left out)<\/span>\n\n<h3>7. Small bodies<\/h3>\n<p>Every numbered and unnumbered asteroid, Trojan, centaur and Kuiper-belt object in JPL's Small-Body Database follows its own Kepler orbit, solved on the graphics card each frame; its brightness comes from its absolute magnitude H with the H, G phase law (Bowell et al. 1989). Every comet follows its own conic: ellipse, parabola (Barker's equation) or hyperbola. Its brightness follows m = M1 + 5 log \u0394 + K1 log r; within a few AU of the Sun it grows a coma whose brightness falls as 1/\u03c1, a curved dust tail lagging in its orbital plane, and a straight blue ion tail along the solar wind.<\/p>\n<p>Twenty-two worlds that spacecraft have visited or radar has shaped are drawn as bodies in their own right. Bennu (OSIRIS-REx), Itokawa (Hayabusa, JAXA), Eros (NEAR Shoemaker), Vesta (Dawn) and six radar-imaged asteroids have their real shapes. NASA's printable Itokawa and Eros came as two halves, which are joined again by fitting the outlines of the cut faces.<\/p>\n\n<h3>8. The sky<\/h3>\n<p>The 119,625 stars of the HYG catalogue (Hipparcos, Yale Bright Star and Gliese, CC BY-SA 4.0) are drawn at their measured magnitudes and colours (B\u2212V \u2192 temperature \u2192 black body). Behind them, when it is loaded, is the Milky Way from ESA's Gaia map of 1.8 billion stars (see the sources).<\/p>\n\n<h3>9. The camera<\/h3>\n<p>The eye adapts to what it looks at, metering the subject's light: sunlight times albedo and phase, plus planet-light and the light left in an eclipse. It takes about half a second to adjust. The scene is written pre-exposed into a half-float buffer, so a dim eclipse keeps its precision, and then passes through a filmic tone curve with a little glare. Dark sides stay dark, as in spacecraft images.<\/p>\n\n<h3>10. Sources<\/h3>\n<div id=\"credits\"><\/div>\n<p>Books: <i>Our Solar System<\/i> (D. Scherrer, Stanford, for NASA's Year of the Solar System); its rule that true-colour and false-colour images must be told apart is followed here. <i>Exploration of the Solar System<\/i>, NASA EP-122 (1975), whose table of what was known then is shown in the info card.<\/p>\n";

// ---------------------------------------------------------------- boot
(async function boot() {
  resize(); addEventListener('resize', resize);
  try { await loadBodies(); } catch (e) { fail('Could not load the data: ' + e.message); }
  for (const [name, prof] of Object.entries(TEXMAN.rings || {})) { try { const d = await loadJSON(prof.url); ringTextures(name, d); } catch (e) { console.warn('ring', name, e); } }
  buildList(); syncTime();
  updatePositions(state.t);
  const start = Q.get('view'), tgt = Q.get('body');
  cam.target = BYID.get(tgt ? +tgt : 399); cam.dist = Q.get('dist') ? +Q.get('dist') : viewDist(cam.target) * 3;
  if (Q.get('yaw')) cam.yaw = +Q.get('yaw') * D2R; if (Q.get('pitch')) cam.pitch = +Q.get('pitch') * D2R; if (Q.get('fov')) cam.fov = +Q.get('fov') * D2R;
  if (Q.get('from')) { // look at the target from the direction of another body (negative id: from the opposite side)
    const f = +Q.get('from'), o = BYID.get(Math.abs(f)), t = cam.target;
    if (o) { const s = vscl(vnorm(vsub(o.pos, t.pos)), f < 0 ? -1 : 1); cam.yaw = Math.atan2(s[1], s[0]) + (Q.get('dyaw') ? +Q.get('dyaw') * D2R : 0); cam.pitch = Math.asin(clamp(s[2], -1, 1)) + (Q.get('dpitch') ? +Q.get('dpitch') * D2R : 0); }
  } else if (!Q.get('yaw')) { // start with the lit side of the target in view
    const t = cam.target, s = vnorm(vscl(t.pos, -1)); cam.yaw = Math.atan2(s[1], s[0]) - 0.6; }
  if (!Q.get('pitch') && !Q.get('from')) { const lp = litFacePitch(cam.target); if (lp != null) cam.pitch = lp; }
  state.sel = cam.target; if (innerWidth >= 700 && !EMBED) openInfo(cam.target);
  if (start && VIEWS[+start]) VIEWS[+start][1]();
  loadSky().catch(e => console.warn('sky', e)); loadAsteroids().catch(e => console.warn('asteroids', e));
  loadJSON('data/sites.json').then(d => { delete d.note; if (EMBED) d['399'] = (d['399'] || []).concat([[EMBED.iiscName, 12.935, 77.567]]); SITES = d; }).catch(() => {});
  window.__ss = { state, cam, BODIES, BYID, layers, flyTo, VIEWS, TEXCACHE, vt: vtStats, field: () => ({ st: FIELD.state, loops: FIELD.loops && FIELD.loops.n, lines: FIELD.lines && FIELD.lines.n, wind: FIELD.wind && FIELD.wind.n, vE: windAtEarth(), err: gl.getError() }), comets: () => ({ n: COMETS.length, now: COMETNOW.length, top: COMETNOW.slice().sort((a, b) => a.m - b.m).slice(0, 3).map(k => [k.name, +k.m.toFixed(1), +k.r.toFixed(2), Math.round(k.Ld)]) }) };
  if (EMBED) EMBED._ready(EMBED.api); else requestAnimationFrame(frame);
})();

// what on a world is generated rather than observed, for its card
function generatedNote(b) {
  if (b.id === 399 || b.shape) return '';
  if (b.id === 10) return 'Granulation (cells ~1,000 km) is generated from convection physics; sunspots and faculae come from SDO when the day\'s maps are loaded, and the fine structure inside the spots that HMI does not resolve (sharp umbra and penumbra edges, penumbral filaments along the spot\'s field, umbral dots) is generated from sunspot MHD (Rempel 2012).';
  const m = vtMap(b, 'albedo'), tA = b.tex && b.tex.albedo && b.tex.albedo.levels ? b.tex.albedo.levels[b.tex.albedo.levels.length - 1] : null;
  const texKm = m ? 2 * Math.PI * b.R / (VT.C * (m.q << m.top)) : tA ? 2 * Math.PI * b.R / tA.w : null;
  const res = texKm ? (texKm >= 10 ? Math.round(texKm) + ' km' : texKm >= 1 ? texKm.toFixed(1) + ' km' : Math.round(texKm * 1000) + ' m') : null;
  if (b.photo === 'gas') {
    const rg = b.id === 699 ? ' Rings: gaps, ringlets and edges where Cassini measured them; density waves computed at the moons\' resonances; finer texture generated. Up close ("Inside Saturn\'s A ring"), the particles - 1 cm to 5 m, N(a) ~ a^-3, a layer ~10 m thick, gathered into self-gravity wakes ~60 m apart - are generated from those measurements: no spacecraft has resolved single ring particles.' : '';
    const v = b.id === 599 ? ' Round the Great Red Spot the streaks follow its measured shape and anticyclonic flow.' : '';
    return (res ? `The map resolves ${res}; finer cloud structure is generated, drawn out by the flow (zonal jets and eddies) from the map's own colours.` + v : '') + rg;
  }
  if (b.photo === 'venus' || b.photo === 'titan') return 'The cloud deck\'s faint fine texture is generated.';
  if (!res) return 'No map of this world exists at useful resolution: its surface detail is generated.';
  return `The map resolves ${res} per pixel; craters and roughness finer than that are generated in the measured size distribution, not observed.`;
}

// ---------------------------------------------------------------- inside The Web Within
// The Web Within shows this engine for World 6 (the Solar System) and for Earth (World 7), and hands the camera over in
// both directions. A view travels as { space: 'ecl' | 'earth', P, R, U, B, w }: the pivot (heliocentric J2000 ecliptic
// km, or Earth-fixed km), the view's right, up and back axes in the same frame, and the width of the view at the pivot
// (km). The host is orthographic and this engine is not, so the distance is chosen to match what you see: the width of
// the view at the pivot, or, for a world at the pivot, the size of its disc; over Earth's surface, the scale of the ground.
if (EMBED) {
  const tanH = () => Math.tan(cam.fov / 2) * innerWidth / Math.max(1, innerHeight);
  // the camera's distance from the pivot for a view w km wide: 'plane' (a point in space), 'disc' (a world of radius R
  // at the pivot: its disc as wide as in the host), 'surf' (the ground below the camera at the host's scale, easing into
  // 'disc' once the whole world is in view)
  function distFor(w, R, mode) {
    const t = tanH();
    if (!R || mode === 'plane') return w / (2 * t);
    const disc = R / Math.sin(Math.atan(2 * R * t / w));
    if (mode !== 'surf') return disc;
    const surf = R + w / (2 * t), x = clamp(Math.log(w / (2 * R)) / Math.LN2, 0, 1);
    return Math.exp(Math.log(surf) * (1 - x) + Math.log(disc) * x);
  }
  function widthFor(d, R, mode) {                                  // the inverse (distFor grows with w)
    if (!R || mode === 'plane') return d * 2 * tanH();
    let lo = Math.log(R * 1e-7), hi = Math.log(d * 1e3 + R);
    for (let i = 0; i < 90; i++) { const m = 0.5 * (lo + hi); if (distFor(Math.exp(m), R, mode) > d) hi = m; else lo = m; }
    return Math.exp(0.5 * (lo + hi));
  }
  const IISC = [12.935, 77.567];                                   // planetocentric latitude, east longitude (deg)
  let lastWorld = 0, settleF = 0, firstShow = true;
  function toEcl(v) {                                              // a view in Earth-fixed km -> ecliptic
    if (v.space !== 'earth') return v;
    const E = BYID.get(399), M = E.M;
    return { space: 'ecl', P: vadd(E.pos, mv(M, v.P)), R: mv(M, v.R), U: mv(M, v.U), B: mv(M, v.B), w: v.w };
  }
  // the world at the middle of a view (within 2% of its width of the line of sight, near the pivot's depth), biggest first
  function pickBody(P, B, w) {
    let best = null;
    for (const b of BODIES) {
      if (!b.pos || b.kind === 'comet' || b.kind === 'ringpt' || b.R < 50) continue;
      const d = vsub(b.pos, P), along = vdot(d, B), lat = vlen(vsub(d, vscl(B, along)));
      if (lat < 0.02 * w + 0.05 * b.R && Math.abs(along) < Math.max(0.5 * w, 20 * b.R) && (!best || b.R > best.R)) best = b;
    }
    return best;
  }
  let lastKey = '';
  function setView(v0, keepExposure) {
    // the host may send the same view every frame while it waits for this one to be ready: only a change counts
    const q = v0.w * 0.002, key = [v0.space, ...v0.P.map(x => Math.round(x / q)), ...v0.B.map(x => x.toFixed(4)), ...v0.R.map(x => x.toFixed(4)), Math.round(Math.log(v0.w) * 300)].join();
    if (key === lastKey && keepExposure) return; lastKey = key;
    const v = toEcl(v0), r0 = vlen(v0.P);
    fly = null; zoomVel = 0;
    const onGround = v0.space === 'earth' && r0 > 6340 && r0 < 6400;      // the host's pivot on Earth's surface
    const nearE = v0.space === 'earth' && r0 < 3 * 6378.137;               // the pivot near Earth, off its surface
    let b = onGround || nearE ? BYID.get(399) : pickBody(v.P, v.B, v.w), dirv = v.B, dist;
    if (onGround) {                                                // over the ground: the camera above the pivot
      const C = vadd(v.P, vscl(v.B, distFor(v.w, b.R, 'surf') - b.R)), rel = vsub(C, b.pos);
      dist = vlen(rel); dirv = vscl(rel, 1 / dist);
    } else dist = b ? distFor(v.w, b.R, 'disc') : distFor(v.w, 0, 'plane');
    cam.target = b; cam.T = b ? null : v.P.slice();
    cam.dist = Math.max(dist, b ? minDist() : 1);
    cam.pitch = clamp(Math.asin(clamp(dirv[2], -1, 1)), -1.5699, 1.5699); cam.yaw = Math.atan2(dirv[1], dirv[0]);
    cam.roll = 0; const B0 = camBasis();
    cam.roll = Math.atan2(vdot(v.R, B0.U), vdot(v.R, B0.R));      // the host's 'up' kept: a roll about the line of sight
    state.sel = b;
    if (!keepExposure) state.adaptReset = true;
    settleF = 0;
  }
  function viewNow() {
    const B = camBasis(), t = cam.target, Bk = vscl(B.F, -1);
    if (t && (t.id === 399 || t.id === 301)) {
      const E = BYID.get(399), Mt = mT(E.M);
      const w = widthFor(cam.dist, t.R, t.id === 399 ? 'surf' : 'disc');
      if (w < 1e5 && vlen(vsub(t.pos, E.pos)) < 2e6) {
        const P = t.id === 399 ? vscl(vnorm(vsub(B.C, t.pos)), t.R) : vsub(t.pos, E.pos);    // the ground below the camera, or the Moon
        return { space: 'earth', P: mv(Mt, P), R: mv(Mt, B.R), U: mv(Mt, B.U), B: mv(Mt, Bk), w };
      }
    }
    const P = cam.T || (t ? t.pos : [0, 0, 0]);
    const w = t && t.kind !== 'ringpt' ? widthFor(cam.dist, t.R, 'disc') : widthFor(cam.dist, 0, 'plane');
    return { space: 'ecl', P: P.slice(), R: B.R, U: B.U, B: Bk, w };
  }
  const viewWidth = () => { const t = cam.target; return t && t.kind !== 'ringpt' ? widthFor(cam.dist, t.R, t.id === 399 ? 'surf' : 'disc') : widthFor(cam.dist, 0, 'plane'); };
  EMBED.exitTo = (kind) => { if (EMBED.paused || !EMBED.visible) return; zoomVel = 0; EMBED.onExit(kind, viewNow()); };
  // zooming: out past the host's threshold, or down onto Bengaluru, hands the view back (not while a world is held)
  EMBED.zoomed = (k) => {
    if (EMBED.hold || fly || !EMBED.visible) return;
    if (k > 0 && viewWidth() > EMBED.W_OUT_KM) return EMBED.exitTo('out');
    const t = cam.target;
    if (k < 0 && t && t.id === 399 && 2 * (cam.dist - t.R) * tanH() < EMBED.W_EIN_KM) {
      const ll = bodyLatLon(t, vnorm(vsub(cam.C, t.pos))), dLon = ((ll.lon - IISC[1]) % 360 + 540) % 360 - 180;
      if (Math.hypot(ll.lat - IISC[0], dLon * Math.cos(IISC[0] * D2R)) < 10) EMBED.exitTo('earth');      // over South India
    }
  };
  function setHud(n) {
    const e = document.getElementById('eyebrow'), h = document.getElementById('wname'), p = document.getElementById('wdesc');
    if (e) e.textContent = `World ${n} of 12`;
    if (h) h.textContent = n === 7 ? 'Earth' : 'The Solar System';
    if (p) p.textContent = n === 7 ? EMBED.desc7 : EMBED.desc6;
  }
  EMBED.tick = () => {
    settleF++;
    const t = cam.target || (fly && fly.b), n = t && (t.id === 399 || t.id === 301) && cam.dist < 1.2e6 ? 7 : 6;
    if (n !== lastWorld) { lastWorld = n; setHud(n); EMBED.onWorld(n); }
  };
  EMBED.api = {
    setView, view: viewNow, distFor, widthFor,
    pause() { EMBED.paused = true; },
    resume() { EMBED.paused = false; if (!EMBED.looping) { EMBED.looping = true; lastT = performance.now(); requestAnimationFrame(frame); } },
    settled: () => settleF > 8 && VT.inflight === 0 && texLoading === 0,
    shown() { if (firstShow) { firstShow = false; hint.style.opacity = 1; setTimeout(hideHint, 9000); } },
    // the world buttons for 6 and 7 while this engine is showing: the same framings as the host's
    home(n) {
      if (n === 6) { const S = BYID.get(10), y = 1.5157; flyTo(S, distFor(75 * AU, S.R, 'disc'), null, [Math.cos(y) * 9e-4, Math.sin(y) * 9e-4, 1]); }
      else { const E = BYID.get(399), la = IISC[0] * D2R, lo = IISC[1] * D2R;
        flyTo(E, distFor(16000, E.R, 'surf'), null, mv(E.M, [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)])); }
      infoEl.hidden = true;
    },
    world: () => lastWorld,
  };
}

  return EMB.whenReady;
};
