// ---------------------------------------------------------------- camera control
const ease = (x) => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
let fly = null, zoomVel = 0;
// a comfortable distance to frame a world, further back on a portrait screen so it still fits across
function viewDist(b) { if (b.kind === 'comet') { const k = b.k; return (k ? k.Ld * 1.25 : 2e6) * Math.max(1, 0.9 * innerHeight / innerWidth); }
  const d = b.id === 10 ? b.R * 4.5 : b.rings === 'saturn' ? b.R * 7 : b.kind === 'planet' ? b.R * 3.4 : b.R * 3.2; return d * Math.max(1, 0.9 * innerHeight / innerWidth); }
// fly to a world; 'look' (a body id, negative for the opposite side) sets the direction the world is seen from
function flyTo(b, dist, dur, look) {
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
function minDist() { const t = cam.target; return t ? (t.kind === 'comet' ? 50 : t.R + cloudTopOf(t) + Math.max(0.05, t.R * 2e-4)) : 1; }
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
function toggleLayer(k) { layers[k] = !layers[k]; const b = document.getElementById('L_' + k); if (b) b.setAttribute('aria-pressed', String(layers[k])); if (k === 'surface' || k === 'pub') infoEl._static = null; if (k === 'wind') document.getElementById('windKey').hidden = !layers.wind; }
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
  if (b.tex && b.tex.albedo_pub) src = (albOf(b) === 'albedo_pub' ? `<p class="src"><b>Now showing, “As NASA published”:</b> ${b.tex.albedo_pub.credit}</p><p class="src"><b>The measurements (button off):</b> ${b.tex.credit}</p>` : `<p class="src"><b>Now showing the calibrated measurements:</b> ${b.tex.credit}</p><p class="src">With “As NASA published”: the hexagon as the Cassini team released it (PIA21611), with about three times this contrast.</p>`) + src.replace(`<p class="src">${b.tex.credit}${b.tex.note ? '. ' + b.tex.note : ''}</p>`, '');
  if (b.shape) src += `<p class="src">Shape: ${b.shape.credit} (${b.shape.nt.toLocaleString('en-US')} facets).</p>`;
  { const g = generatedNote(b); if (g) src += `<p class="src">${g}</p>`; }
  // the Sun: which light to see it in (visible, or one of SDO's ultraviolet channels)
  if (b.id === 10 && b.tex && b.tex.channels && b.tex.channels.length > 1) {
    const names = { wl: 'Visible', tc: 'True colour', wlc: 'Corona', a171: '171 Å', a193: '193 Å', a211: '211 Å', a304: '304 Å', a1700: '1700 Å' };
    const tips = { wl: 'Visible light (the photosphere, ~5,800 K) in the orange colours observatories show it in', tc: 'Visible light as it is: white, the cooler limb darker and warmer', wlc: 'The corona in white light, behind an occulting disc, as a coronagraph or a total eclipse shows it', a171: 'Fe IX, ~0.7 million K: coronal loops', a193: 'Fe XII, ~1.5 million K: the corona and coronal holes', a211: 'Fe XIV, ~2 million K: active regions', a304: 'He II, ~50,000 K: chromosphere and transition region, prominences', a1700: 'ultraviolet continuum: the photosphere and temperature minimum' };
    const chs = ['wl', 'tc', 'wlc', ...b.tex.channels.filter(c => c !== 'mag' && c !== 'wl')], cur = sunTrue() ? 'tc' : sunChannel();
    const lim = b.tex.limb && b.tex.limb[cur];
    const txt = cur === 'wl' ? 'Visible light as solar observatories show it: its brightness through an orange colour table, as in SDO/HMI and DKIST images (the light itself is white: see True colour). Sunspots from SDO/HMI today; nothing finer than HMI resolves is drawn.'
      : cur === 'wlc' ? 'The corona in white light, as a coronagraph (SOHO/LASCO, Mauna Loa K-Cor, Proba-3) or a total eclipse shows it: sunlight scattered by the corona\'s free electrons (Thomson scattering, the K-corona) and by dust (the F-corona), a millionth of the disc\'s brightness. The disc is hidden behind an occulter to 1.1 solar radii. Brightness from Baumbach\'s measured profile; its shape - helmet streamers along the current sheet, darker coronal holes - from today\'s potential-field model of SDO\'s magnetogram: a model of the electron density, not a photograph.'
      : cur === 'tc' ? 'Visible light in its true colour, as through a neutral solar filter: white, the limb (shallower, cooler gas) darker and warmer. Sunspots from SDO/HMI today; nothing finer than HMI resolves is drawn.'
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
  // the day of Cassini's first dive inside the rings: its wide-angle camera's view of the north pole (the map's polar cap)
  ['Saturn\'s hexagon, 26 April 2017 (Cassini)', () => { goTime('2017-04-26T04:30:00Z'); updatePositions(state.t); if (!layers.pub) toggleLayer('pub');
    const S = BYID.get(699), n = [S.M[2], S.M[5], S.M[8]], s = vnorm(vscl(S.pos, -1)), sp = vnorm(vsub(s, vscl(n, vdot(s, n))));
    flyTo(S, 1.15e5, null, vnorm(vadd(vscl(n, Math.cos(0.12)), vscl(sp, Math.sin(0.12))))); }],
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
document.getElementById('sheetIn').innerHTML = /*__SHEET__*/'';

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

// where a world's picture stops being data (decision D18, 13 Dec 2026: nothing is generated in place of data)
function generatedNote(b) {
  if (b.id === 399 || b.shape) return '';
  if (b.id === 10) return 'Only measured light: SDO/HMI\'s continuum (sunspots) and magnetogram (faculae) when the day\'s maps are loaded, on the measured limb darkening. Nothing finer than HMI resolves (about 0.5 arcseconds, ~360 km on the Sun) is drawn.';
  const m = vtMap(b, 'albedo'), tA = b.tex && b.tex.albedo && b.tex.albedo.levels ? b.tex.albedo.levels[b.tex.albedo.levels.length - 1] : null;
  const texKm = m ? 2 * Math.PI * b.R / (VT.C * (m.q << m.top)) : tA ? 2 * Math.PI * b.R / tA.w : null;
  const res = texKm ? (texKm >= 10 ? Math.round(texKm) + ' km' : texKm >= 1 ? texKm.toFixed(1) + ' km' : Math.round(texKm * 1000) + ' m') : null;
  const rg = b.id === 699 && RINGS.saturn && RINGS.saturn.note ? ' ' + RINGS.saturn.note : '';
  if (!res) return 'No map of this world exists at useful resolution: it is shown with its measured size, albedo and colour only.' + rg;
  return `The map's pixels are ${res} across; nothing finer is drawn.` + rg;
}
