// ---------------------------------------------------------------- labels and read-outs
const LBL = document.getElementById('labels'), RO = document.getElementById('ro');
const armR = (a, b) => { const t = Math.tan((b <= a[3] * D2R ? a[5] : a[6]) * D2R); return a[4] * Math.exp(-(b - a[3] * D2R) * t); };
const armLabel = (name, R) => { const a = ARMS.find(x => x[0] === name); let t = Math.tan(a[5] * D2R), b = a[3] * D2R - Math.log(R / a[4]) / t; if (b > a[3] * D2R) { t = Math.tan(a[6] * D2R); b = a[3] * D2R - Math.log(R / a[4]) / t; } return b; };
// each arm's label has a preferred place, where ESA's labelled map writes its name (display kpc), and alternatives along the
// arm's stretch measured by maser parallaxes (Reid et al. 2019's beta range)
const ESA_LAB = { 'Perseus': [-7.12, -5.17], 'Outer': [-9.64, -7.40], 'Local': [-0.06, -8.80], 'Sgr-Car': [6.42, -5.31], 'Sct-Cen': [4.61, -3.91], 'Norma': [4.61, -1.40], '3-kpc': [2.23, -2.09] };
const ARML = [['Perseus Arm', 'Perseus', 10.6], ['Scutum–Centaurus Arm', 'Sct-Cen', 6.2], ['Sagittarius–Carina Arm', 'Sgr-Car', 7.1], ['Norma Arm', 'Norma', 5.4], ['Outer Arm', 'Outer', 13.8], ['Local (Orion) Arm', 'Local', 8.7], ['Near 3-kpc Arm', '3-kpc', 3.55]]
  .map(([lab, n, R]) => { const a = ARMS.find(x => x[0] === n), bs = [armLabel(n, R)];
    for (const f of [0.5, 0.25, 0.75, 0.1, 0.9]) bs.push((a[1] + (a[2] - a[1]) * f) * D2R);
    const e = ESA_LAB[n].map(q => q * MAPS.mapk), c = bs.map(b => ({ b, R: armR(a, b) }));      // ESA's label places, scaled with the map
    c.unshift({ b: Math.atan2(-e[0], -e[1]), R: Math.hypot(e[0], e[1]) });
    return { lab, c }; });
const lastPick = new Map();
// heliocentric (l, b, d) -> this frame (x toward l = 270 deg, y from the Sun to the centre, z north), the Sun at (0, -R0, ZSUN)
function galXYZ(l, b, d) { const cl = Math.cos(l * D2R), sl = Math.sin(l * D2R), cb = Math.cos(b * D2R), sb = Math.sin(b * D2R);
  return [-d * cb * sl, -R0 + d * cb * cl, ZSUN + d * sb]; }
const LMC = galXYZ(280.47, -32.89, 49.59), SMC = galXYZ(302.80, -44.30, 62.44);   // Pietrzynski et al. 2019; Graczyk et al. 2020
const lblEls = new Map();
function setLabel(id, x, y, html, cls, show) {
  let e = lblEls.get(id); if (!e) { e = document.createElement('div'); e.className = 'lb ' + (cls || ''); LBL.appendChild(e); lblEls.set(id, e); e._h = ''; }
  if (!show) { if (e.style.display !== 'none') e.style.display = 'none'; return; }
  if (e._h !== html) { e.innerHTML = html; e._h = html; }
  e.style.display = ''; e.style.left = x + 'px'; e.style.top = y + 'px';
}
function proj(VP, p) { const x = VP[0] * p[0] + VP[4] * p[1] + VP[8] * p[2] + VP[12], y = VP[1] * p[0] + VP[5] * p[1] + VP[9] * p[2] + VP[13], w = VP[3] * p[0] + VP[7] * p[1] + VP[11] * p[2] + VP[15];
  if (w <= 1e-14) return null; return [(x / w * 0.5 + 0.5) * VW(), (0.5 - y / w * 0.5) * VH(), w]; }
const labelSources = [];                 // other parts of the scene add their labels here: (VP, req, on) => void
function labels(B, VP) {
  const on = layers.lab, rot = OMP * MYR * state.t, wide = cam.D > 6, req = [];
  // requests in order of importance; a label that would overlap one already placed is left out
  const sun = sunAt(state.t), ss = proj(VP, sun), Rs = Math.hypot(sun[0], sun[1]);
  req.push(['sun', [ss], 'Sun', cam.D < 20 ? Rs.toFixed(2) + ' kpc from the centre · z ' + (sun[2] * 1000).toFixed(0) + ' pc' : '', 'pt', on && cam.D > 0.002 && !(EMBED && cam.D > 120)]);
  const g = proj(VP, [0, 0, 0]); req.push(['sgr', [g], 'Sgr A*', '4.3 million M☉ black hole', 'pt', on && cam.D < 30 && cam.D > 4e-5]);
  for (const f of labelSources) f(VP, req, on);
  const l1 = proj(VP, LMC), l2 = proj(VP, SMC);
  req.push(['lmc', [l1], 'Large Magellanic Cloud', '50 kpc', 'pt', on && cam.D > 25]);
  req.push(['smc', [l2], 'Small Magellanic Cloud', '62 kpc', 'pt', on && cam.D > 25]);
  for (const L of ARML) req.push(['a' + L.lab, L.c.map(c => { const b = c.b + rot; return proj(VP, [-c.R * Math.sin(b), -c.R * Math.cos(b), 0]); }), L.lab, '', '', on && wide && cam.D < 160]);
  const bb = BAR0 + OMB * MYR * state.t, sb = proj(VP, [-4.6 * Math.sin(bb), -4.6 * Math.cos(bb), 0]);
  req.push(['bar', [sb], 'The bar', cam.D < 40 ? 'Ω<sub>b</sub> = 39 km/s/kpc' : '', '', on && cam.D > 3 && cam.D < 120]);
  if (!labels.ui || state.frame % 30 === 0)            // keep labels off the controls and read-outs
    labels.ui = ['hud', 'top', 'layers', 'time', 'zoom'].map(id => { const e = document.getElementById(id); if (!e) return [0, 0, 0, 0]; const r = e.getBoundingClientRect(), o = EMBED ? EMBED.host.getBoundingClientRect() : { left: 0, top: 0 }; return [r.left - o.left - 6, r.top - o.top - 6, r.right - o.left + 6, r.bottom - o.top + 6]; });
  const placed = labels.ui.slice(), vw = VW(), vh = VH();
  for (const [id, cs, main, sub, cls, show] of req) {
    let at = null;
    if (show) {                                 // the first place where the label's box (estimated from its text) is free
      const pt = cls && cls.startsWith('pt'), w = pt ? Math.max(main.length * 6.9, sub.replace(/<[^>]+>/g, '').length * 6.1) + 4 : Math.max(main.length * 7.9, sub ? 120 : 0), h = sub ? 30 : 16;
      const k0 = lastPick.get(id) || 0, order = [k0, ...cs.keys()].filter((k, i, a) => a.indexOf(k) === i && k < cs.length);
      for (const k of order) { const s = cs[k]; if (!s) continue;
        const x0 = pt ? s[0] - 4 : s[0] - w / 2, y0 = s[1] - h / 2, box = [x0, y0, x0 + w, y0 + h];
        if (box[0] < 0 || box[2] > vw || box[1] < 0 || box[3] > vh || placed.some(q => box[0] < q[2] && box[2] > q[0] && box[1] < q[3] && box[3] > q[1])) continue;
        placed.push(box); at = s; lastPick.set(id, k); break; }
    }
    setLabel(id, at && at[0], at && at[1], sub ? main + '<small>' + sub + '</small>' : main, cls, !!at);
  }
  drawOrbit(VP);
}
let orbitSvg = null;
function drawOrbit(VP) {
  if (!layers.orbit) { if (orbitSvg) orbitSvg.style.display = 'none'; return; }
  if (!orbitSvg) { orbitSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); orbitSvg.setAttribute('style', 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'); LBL.appendChild(orbitSvg); }
  orbitSvg.style.display = ''; let d = '', pen = false;
  for (let k = -500; k <= 500; k += 2) { const s = proj(VP, sunAt(state.t + k)); if (!s) { pen = false; continue; } d += (pen ? 'L' : 'M') + s[0].toFixed(1) + ' ' + s[1].toFixed(1); pen = true; }
  orbitSvg.innerHTML = `<path d="${d}" fill="none" stroke="rgba(255,179,107,.75)" stroke-width="1.2" stroke-dasharray="4 3"/>`;
}
function fmtT(t) { const a = Math.abs(t); return t === 0 ? 'now' : (t > 0 ? '+' : '−') + (a >= 1000 ? (a / 1000).toFixed(2) + ' Gyr' : a.toFixed(a < 10 ? 2 : 1) + ' Myr'); }
function fmtYear(y) { const yr = Math.floor(y), m = Math.floor((y - yr) * 12); return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][Math.max(0, Math.min(11, m))] + ' ' + (yr < 0 ? Math.abs(yr) + ' BCE' : yr); }
function fmtLen(kpc) {                    // a length for the read-out, in the unit that suits it
  const pc = kpc * 1000, au = pc * 206264.806;
  if (kpc >= 1) return kpc.toFixed(kpc < 10 ? 2 : 0) + ' kpc';
  if (pc >= 1) return pc.toFixed(pc < 10 ? 2 : 0) + ' pc';
  if (au >= 1000) return (pc * 3.26156).toFixed(pc * 3.26156 < 0.1 ? 3 : 2) + ' light-years';
  return au.toFixed(au < 10 ? 2 : 0) + ' AU';
}
function hud(B) {
  const width = 2 * cam.D * Math.tan(cam.fov / 2) * W / H, wtxt = fmtLen(width);
  const ly = width * 3261.56, lytxt = ly >= 1000 ? (ly / 1000).toFixed(ly < 1e4 ? 1 : 0) + ' thousand light-years' : ly >= 1 ? ly.toFixed(ly < 10 ? 1 : 0) + ' light-years' : '';
  const R = Math.hypot(B.C[0], B.C[1]), deg = 2 * Math.atan(Math.tan(cam.fov / 2) * W / H) / D2R;
  const fovtxt = cam.follow && cam.D < 0.01 ? `<b>${deg.toFixed(0)}°</b> across, as seen from here` : lytxt ? `<b>${lytxt}</b> · ${wtxt}` : `<b>${wtxt}</b>`;
  const where = R < 0.001 && Math.abs(B.C[2]) < 0.001 ? `camera ${fmtLen(Math.hypot(...B.C))} from Sgr A*` : `camera ${R.toFixed(2)} kpc from the centre, ${B.C[2] >= 0 ? '+' : '−'}${Math.abs(B.C[2]).toFixed(2)} kpc from the plane`;
  const gm = gcMode(), tt0 = gm ? `<b>${fmtYear(state.year)}</b>` : `<b>${fmtT(state.t)}</b>`;
  const html = `field of view ${fovtxt}<br>${where}<br>time ${tt0}${state.playing && state.speed ? ` · ${Math.abs(state.speed)} ${gm ? 'years' : 'Myr'} per second${state.speed < 0 ? ' backward' : ''}` : ''}`;
  if (RO._h !== html) { RO.innerHTML = html; RO._h = html; }
  const tr = document.getElementById('tread'), tt = gm ? fmtYear(state.year) : fmtT(state.t); if (tr.textContent !== tt) tr.textContent = tt;
}

// ---------------------------------------------------------------- camera control
const ease = (x) => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
let fly = null, zoomVel = 0;
function flyTo(v, dur = 1.6) {
  const da = ((v.yaw - cam.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  const dr = (((v.roll || 0) - cam.roll + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  fly = { a: { T: cam.T.slice(), D: cam.D, yaw: cam.yaw, pitch: cam.pitch, roll: cam.roll, fov: cam.fov }, b: { T: v.T, D: v.D, yaw: cam.yaw + da, pitch: v.pitch, roll: cam.roll + dr, fov: v.fov || cam.fov }, t: 0, dur: TEST ? 1e-6 : dur };
  cam.follow = !!v.follow; cam.fo = v.fo || [0, 0, 0]; zoomVel = 0;
}
function stepFly(dt) {
  if (!fly) return; fly.t = Math.min(1, fly.t + dt / fly.dur); const e = ease(fly.t), a = fly.a, b = fly.b;
  const bT = cam.follow ? (() => { const s = sunAt(state.t); return [s[0] + cam.fo[0], s[1] + cam.fo[1], s[2] + cam.fo[2]]; })() : b.T;
  cam.T = a.T.map((v, i) => v + (bT[i] - v) * e);
  const lift = Math.sin(Math.PI * e) * Math.max(0, Math.log(Math.hypot(...a.T.map((v, i) => v - bT[i])) / Math.max(Math.min(a.D, b.D), 1e-12)) * 0.35);
  cam.D = Math.exp(Math.log(a.D) + (Math.log(b.D) - Math.log(a.D)) * e + lift);
  cam.yaw = a.yaw + (b.yaw - a.yaw) * e; cam.pitch = a.pitch + (b.pitch - a.pitch) * e; cam.roll = a.roll + (b.roll - a.roll) * e; cam.fov = a.fov + (b.fov - a.fov) * e;
  if (fly.t >= 1) fly = null;
}
function zoomBy(k) {                       // k > 0 out, < 0 in (natural log of the factor)
  cam.D = Math.min(DMAX, Math.max(DMIN, cam.D * Math.exp(k)));
  if (EMBED) EMBED.zoomed(k);
}
const ptr = new Map(); let lastPinch = null;
cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); ptr.set(e.pointerId, { x: e.clientX, y: e.clientY, b: e.button, sh: e.shiftKey }); fly = null; hideHint(); });
cv.addEventListener('pointerup', (e) => { ptr.delete(e.pointerId); lastPinch = null; });
cv.addEventListener('pointercancel', (e) => { ptr.delete(e.pointerId); lastPinch = null; });
cv.addEventListener('contextmenu', (e) => e.preventDefault());
function pan(dx, dy) {
  const B = basis(), k = 2 * cam.D * Math.tan(cam.fov / 2) / VH();
  cam.follow = false; cam.T = cam.T.map((v, i) => v - (dx * B.R[i] - dy * B.U[i]) * k);
}
cv.addEventListener('pointermove', (e) => {
  const p = ptr.get(e.pointerId); if (!p) return;
  const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
  if (ptr.size === 2) {
    const [a, b] = [...ptr.values()], d = Math.hypot(a.x - b.x, a.y - b.y), m = [(a.x + b.x) / 2, (a.y + b.y) / 2];
    if (lastPinch) { zoomBy(Math.log(lastPinch.d / Math.max(d, 1))); pan(m[0] - lastPinch.m[0], m[1] - lastPinch.m[1]); }
    lastPinch = { d, m }; return;
  }
  if (p.b === 2 || p.sh) pan(dx, dy);
  else {                                   // turn: the drag in the frame without roll, so the view follows the pointer
    const c = Math.cos(cam.roll), s = Math.sin(cam.roll), dx1 = dx * c + dy * s, dy1 = dy * c - dx * s;
    cam.yaw -= dx1 * 0.005; cam.pitch = Math.max(-90 * D2R, Math.min(90 * D2R, cam.pitch + dy1 * 0.005));
  }
});
cv.addEventListener('wheel', (e) => { e.preventDefault(); fly = null; zoomBy(e.deltaY * (e.deltaMode ? 0.05 : 0.0015)); hideHint(); }, { passive: false });
cv.addEventListener('dblclick', (e) => {                  // fly to the point of the Galactic plane under the pointer
  const r = cv.getBoundingClientRect(), B = basis(), nx = ((e.clientX - r.left) / VW()) * 2 - 1, ny = 1 - ((e.clientY - r.top) / VH()) * 2, tf = Math.tan(cam.fov / 2);
  const d = B.F.map((v, i) => v + nx * tf * VW() / VH() * B.R[i] + ny * tf * B.U[i]);
  if (Math.abs(d[2]) < 1e-6) return; const t = -B.C[2] / d[2]; if (t <= 0) return;
  const P = B.C.map((v, i) => v + d[i] * t); flyTo({ T: P, D: Math.max(cam.D * 0.3, 0.003), yaw: cam.yaw, pitch: cam.pitch, roll: cam.roll }, 1.2);
});
addEventListener('keydown', (e) => {
  if (e.target && e.target.tagName === 'INPUT') return; const k = e.key.toLowerCase();
  if (k === ' ') { e.preventDefault(); togglePlay(); }
  else if (k === 'd') toggleLayer('dust'); else if (k === 'g') toggleLayer('glow'); else if (k === 's') toggleLayer('stars');
  else if (k === 'n') toggleLayer('neb'); else if (k === 'l') toggleLayer('lab'); else if (k === 'o') toggleLayer('orbit');
  else if (k === '+' || k === '=') zoomBy(-Math.log(1.3)); else if (k === '-') zoomBy(Math.log(1.3));
  else if (k === 'escape') { closeSheet(); views.classList.remove('open'); }
});
const hint = document.getElementById('hint'); function hideHint() { hint.style.opacity = 0; }
if (!EMBED) setTimeout(hideHint, 9000);

// ---------------------------------------------------------------- views
const sun0 = sunAt(0);
const VIEWS = [
  { name: 'The whole Galaxy, face-on', sub: 'from above the north Galactic pole', T: [0, 0, 0], D: 62, yaw: 0, pitch: 90 * D2R, fit: true },
  { name: 'Tilted', sub: 'the disc at 35°: the bulge stands out of the plane', T: [0, 0, 0], D: 56, yaw: -25 * D2R, pitch: 35 * D2R, fit: true },
  { name: 'Edge-on', sub: 'the dust lane, the boxy bulge, the warp', T: [0, 0, 0], D: 52, yaw: 0, pitch: 1.5 * D2R, fit: true },
  { name: 'The bar and the centre', sub: 'the box/peanut bulge and the ring of arms around the bar', T: [0, 0, 0], D: 13, yaw: -40 * D2R, pitch: 40 * D2R, fit: true },
  { name: 'The bar, edge-on', sub: 'the X-shaped bulge seen from the side', T: [0, 0, 0], D: 34, yaw: 64 * D2R, pitch: 2.5 * D2R, fov: 22 * D2R, fit: true },
  { name: 'The Sun’s neighbourhood', sub: '3 kpc around the Sun, the Local Arm', T: sun0, D: 2.6, yaw: 15 * D2R, pitch: 52 * D2R, follow: true },
  { name: 'Close to the Sun', sub: '200 pc: individual stars', T: sun0, D: 0.22, yaw: 20 * D2R, pitch: 30 * D2R, follow: true },
  { name: 'From the Sun, toward the centre', sub: 'the Milky Way as we see it in our sky', T: sun0, D: 0.0005, yaw: 0, pitch: 0, fov: 80 * D2R, follow: true, fo: [0, 0.0005, 0] },
  { name: 'A spiral arm up close', sub: 'young clusters and nebulae on the Perseus Arm', T: (() => { const b = armLabel('Perseus', 10.2); return [-10.2 * Math.sin(b), -10.2 * Math.cos(b), 0]; })(), D: 1.6, yaw: 30 * D2R, pitch: 45 * D2R },
  { name: 'From the Large Magellanic Cloud', sub: 'the Galaxy from 50 kpc, below its plane', T: [0, 0, 0], D: Math.hypot(...LMC), yaw: Math.atan2(-LMC[0], -LMC[1]), pitch: Math.asin(LMC[2] / Math.hypot(...LMC)) },
];
const views = document.getElementById('views');
function addViewButton(v) { const i = VIEWS.indexOf(v), b = document.createElement('button'); b.innerHTML = `${v.name}<small>${v.sub}</small>`; b.onclick = () => { views.classList.remove('open'); setView(i); }; views.appendChild(b); }
function setView(i, now) {
  const v = VIEWS[i]; const T = v.follow ? (() => { const s = sunAt(state.t), fo = v.fo || [0, 0, 0]; return [s[0] + fo[0], s[1] + fo[1], s[2] + fo[2]]; })() : v.T;
  const asp = VW() / Math.max(1, VH()), D = v.fit && asp < 1.25 ? v.D * Math.min(2.4, 1.25 / asp) : v.D;   // narrow screens: step back to fit the disc
  flyTo({ ...v, T, D, roll: v.roll || 0, fov: v.fov || 50 * D2R }, now ? 1e-6 : v.dur || 2.0);
}
document.getElementById('viewsBtn').onclick = (e) => { e.stopPropagation(); views.classList.toggle('open'); };
addEventListener('click', (e) => { const t0 = e.composedPath ? e.composedPath()[0] : e.target; if (!views.contains(t0) && t0.id !== 'viewsBtn') views.classList.remove('open'); });
document.getElementById('zin').onclick = () => flyTo({ T: cam.T, D: Math.max(DMIN, cam.D / 2.2), yaw: cam.yaw, pitch: cam.pitch, roll: cam.roll }, 0.6);
document.getElementById('zout').onclick = () => { const D = Math.min(DMAX, cam.D * 2.2); flyTo({ T: cam.T, D, yaw: cam.yaw, pitch: cam.pitch, roll: cam.roll }, 0.6); if (EMBED) setTimeout(() => EMBED.zoomed(1), 650); };
document.getElementById('zreset').onclick = () => setView(0);

// ---------------------------------------------------------------- time and layers
const SPEEDS = [1, 5, 20, 60];
function togglePlay() { state.playing = !state.playing; if (state.playing && !state.speed) state.speed = 5; syncTime(); }
function syncTime() { const b = document.getElementById('tplay'); b.setAttribute('aria-pressed', String(state.playing)); b.textContent = state.playing ? '❚❚' : '▶'; }
document.getElementById('tplay').onclick = togglePlay;
document.getElementById('tfwd').onclick = () => { const i = SPEEDS.indexOf(Math.abs(state.speed)); state.speed = state.speed <= 0 ? 5 : SPEEDS[Math.min(SPEEDS.length - 1, i + 1)]; state.playing = true; syncTime(); };
document.getElementById('tback').onclick = () => { const i = SPEEDS.indexOf(Math.abs(state.speed)); state.speed = state.speed >= 0 ? -5 : -SPEEDS[Math.min(SPEEDS.length - 1, i + 1)]; state.playing = true; syncTime(); };
document.getElementById('tnow').onclick = () => { state.t = 0; state.year = 2026.92; state.playing = false; syncTime(); };
function toggleLayer(k) { layers[k] = !layers[k]; document.getElementById('L_' + k).setAttribute('aria-pressed', String(layers[k])); }
for (const k of Object.keys(layers)) document.getElementById('L_' + k).onclick = () => toggleLayer(k);

// ---------------------------------------------------------------- the physics sheet
const sheet = document.getElementById('sheet');
function closeSheet() { sheet.classList.remove('open'); }
sheet.addEventListener('click', (e) => { if (e.target === sheet) closeSheet(); });
document.getElementById('infoBtn').onclick = () => { sheet.classList.add('open'); drawRC(); };
document.getElementById('sheetIn').innerHTML = /*__SHEET__*/'';
function drawRC() {
  const c = document.getElementById('rc'); if (!c) return; const r = c.getBoundingClientRect(), d = devicePixelRatio || 1; c.width = r.width * d; c.height = r.height * d;
  const x = c.getContext('2d'); x.scale(d, d); const w = r.width, h = r.height, L = 38, Bt = 24, X = (R) => L + (w - L - 10) * R / 25, Y = (v) => h - Bt - (h - Bt - 10) * (v + 50) / 350;   // -50..300 km/s: a gas disc's pull is outward (negative) inside its ring
  x.fillStyle = '#9aa3b2'; x.font = '11px IBM Plex Mono, monospace'; x.strokeStyle = 'rgba(255,255,255,.08)';
  for (let v = -50; v <= 300; v += 50) { x.strokeStyle = v ? 'rgba(255,255,255,.08)' : 'rgba(255,255,255,.3)'; x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(w - 10, Y(v)); x.stroke(); x.fillText(v, 4, Y(v) + 4); }
  for (let R = 0; R <= 25; R += 5) x.fillText(R + ' kpc', X(R) - 10, h - 6);
  const parts = [['thin', '#ffd59a'], ['thick', '#e8a868'], ['bulge', '#ff9a6b'], ['halo', '#8fa8ff'], ['HI', '#7fd6c0'], ['H2', '#4fb39a']];
  const R = TB.R;
  for (const [k, col] of parts) { x.strokeStyle = col; x.lineWidth = 1.2; x.beginPath(); TB.parts[k].forEach((v, i) => { if (R[i] > 25) return; i ? x.lineTo(X(R[i]), Y(v)) : x.moveTo(X(R[i]), Y(v)); }); x.stroke(); }
  x.strokeStyle = '#fff'; x.lineWidth = 2; x.beginPath(); TB.vc.forEach((v, i) => { if (R[i] > 25) return; i ? x.lineTo(X(R[i]), Y(v)) : x.moveTo(X(R[i]), Y(v)); }); x.stroke();
  x.fillStyle = '#ffb36b'; x.beginPath(); x.arc(X(R0), Y(fq(R0).vc), 4, 0, 7); x.fill();     // the Sun on the model's own curve
  let lx = L + 8; for (const [k, col] of [['total', '#fff'], ...parts]) { x.fillStyle = col; x.fillText(k, lx, 16); lx += 46; }
}
