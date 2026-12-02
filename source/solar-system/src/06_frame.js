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
