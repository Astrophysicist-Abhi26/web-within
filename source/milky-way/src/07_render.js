// ---------------------------------------------------------------- state, camera, targets
const state = { t: 0, year: 2026.92, speed: 0, playing: false, frame: 0, acc: 0, last: '', boost: 1, dustK: 1.0, bias: 0, beta: 0.08, hp: 0, hb: 0 };
const layers = { dust: true, glow: true, stars: true, neb: true, lab: true, orbit: false };
// the camera looks at T from distance D; yaw and pitch set its direction, roll turns the view about it
const cam = { T: [0, 0, 0], D: 62, yaw: 0, pitch: 90 * D2R, roll: 0, fov: 50 * D2R, follow: false };
const DMIN = 1e-10, DMAX = EMBED ? 900 : 400;           // from 0.02 AU (inside Sgr A*'s shadow scale) to beyond the Magellanic Clouds
let W = 1, H = 1, dpr = 1, RT = null, volScale = TEST ? 0.5 : MOB ? 0.45 : 0.6, slow = 0;
const HB = 4;                                            // a still view is refined at full resolution in this many bands
function resize() {
  dpr = Math.min(devicePixelRatio || 1, MOB ? 1.5 : 2); if (TEST) dpr = 1;
  const host = EMBED ? EMBED.host.getBoundingClientRect() : null;
  const cw = host ? Math.max(1, host.width) : innerWidth, ch = host ? Math.max(1, host.height) : innerHeight;
  W = Math.max(1, Math.round(cw * dpr)); H = Math.max(1, Math.round(ch * dpr)); cv.width = W; cv.height = H;
  if (RT) { for (const k of ['main', 'vol', 'hi', 'lens', 'lum']) { gl.deleteTexture(RT[k].t); gl.deleteFramebuffer(RT[k].f); } for (const a of [...RT.ad, ...RT.bl]) { gl.deleteTexture(a.t); gl.deleteFramebuffer(a.f); } }
  const vs = volScale;
  RT = { main: target(W, H), vol: target(Math.round(W * vs), Math.round(H * vs)), hi: target(W, H), lens: target(W, H), lum: (() => { const r = target(128, 128); gl.bindTexture(gl.TEXTURE_2D, r.t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return r; })(),
    ad: [target(1, 1, gl.NEAREST), target(1, 1, gl.NEAREST)], bl: [] };
  let w = W, h = H; for (let i = 0; i < 5; i++) { w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); RT.bl.push(target(w, h)); }
  for (const a of RT.ad) { gl.bindFramebuffer(gl.FRAMEBUFFER, a.f); gl.clearColor(Math.log(1e-3), 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
  state.acc = 0; state.hp = 0; state.hb = 0; state.adaptReset = true;
}
const VW = () => EMBED ? Math.max(1, EMBED.host.clientWidth) : innerWidth, VH = () => EMBED ? Math.max(1, EMBED.host.clientHeight) : innerHeight;
function basis() {
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
  const F = [cp * sy, cp * cy, -sp], R1 = [cy, -sy, 0];
  const U1 = [R1[1] * F[2] - R1[2] * F[1], R1[2] * F[0] - R1[0] * F[2], R1[0] * F[1] - R1[1] * F[0]];
  const c = Math.cos(cam.roll), s = Math.sin(cam.roll);
  const R = R1.map((v, i) => v * c + U1[i] * s), U = U1.map((v, i) => v * c - R1[i] * s);
  const C = [cam.T[0] - cam.D * F[0], cam.T[1] - cam.D * F[1], cam.T[2] - cam.D * F[2]];
  return { F, R, U, C };
}
function viewProj(B) {
  const f = 1 / Math.tan(cam.fov / 2), a = W / H, n = Math.max(1e-14, cam.D * 1e-4), fr = Math.max(1e4, cam.D * 1e3);
  // the view matrix about the camera with the camera's position taken out (positions near the camera keep their precision)
  const V = [B.R[0], B.U[0], -B.F[0], 0, B.R[1], B.U[1], -B.F[1], 0, B.R[2], B.U[2], -B.F[2], 0,
    -(B.R[0] * B.C[0] + B.R[1] * B.C[1] + B.R[2] * B.C[2]), -(B.U[0] * B.C[0] + B.U[1] * B.C[1] + B.U[2] * B.C[2]), (B.F[0] * B.C[0] + B.F[1] * B.C[1] + B.F[2] * B.C[2]), 1];
  const P = [f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (fr + n) / (n - fr), -1, 0, 0, 2 * fr * n / (n - fr), 0];
  const M = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += P[k * 4 + r] * V[c * 4 + k]; M[c * 4 + r] = s; }
  return M;
}
// how much of the light the particles carry: from afar they are the galaxy's grain; close up they fade (each is a
// cluster's worth of light) and the volume takes the light back
const farness = () => Math.min(1, Math.max(0, (Math.log10(cam.D) - Math.log10(0.4)) / (Math.log10(3) - Math.log10(0.4))));
const fpShare = () => layers.stars ? farness() * (0.15 - 0.09 * sstep(Math.log10(15), Math.log10(60), Math.log10(cam.D))) : 0;   // from far away the grain is finer
// small-scale turbulence in the dust: none from afar (the map holds the structure), full below ~1.5 kpc
const turbAmt = () => 1 - sstep(Math.log10(1.5), Math.log10(8), Math.log10(Math.max(cam.D, 1e-9)));

// ---------------------------------------------------------------- render
let lastT = performance.now(), fpsAvg = 60, steps = TEST ? 48 : 96;
const extraPasses = [];                 // (B, VP, main target, pixel scales)
const postPasses = [];                  // passes over the finished scene (the black hole's lens): (B, VP, src, adaptation, bloom) -> new target or null                 // other parts of the scene (the Galactic centre, the satellites) add their passes here
function volPass(tgt, B, scissorBand, jitter) {
  gl.bindFramebuffer(gl.FRAMEBUFFER, tgt.f); gl.viewport(0, 0, tgt.w, tgt.h);
  gl.useProgram(P_VOL.p); bindCommon(P_VOL);
  gl.uniform3fv(P_VOL.u.uCam, B.C); gl.uniform3fv(P_VOL.u.uR, B.R); gl.uniform3fv(P_VOL.u.uU, B.U); gl.uniform3fv(P_VOL.u.uF, B.F);
  gl.uniform2f(P_VOL.u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2)); gl.uniform1f(P_VOL.u.uSteps, steps);
  gl.uniform2f(P_VOL.u.uOff, jitter[0] * 2 / tgt.w, jitter[1] * 2 / tgt.h);
  gl.uniform1f(P_VOL.u.uFrame, state.frame % 997); gl.uniform1f(P_VOL.u.uGlow, layers.glow ? 1 : 0);
  gl.uniform1f(P_VOL.u.uPixAng, 2 * Math.tan(cam.fov / 2) / tgt.h); gl.uniform1f(P_VOL.u.uNear, Math.min(5e-4, Math.max(1e-12, 0.02 * cam.D)));
  if (scissorBand) { gl.enable(gl.SCISSOR_TEST); gl.scissor(0, scissorBand[0], tgt.w, scissorBand[1] - scissorBand[0]); }
  quad();
  gl.disable(gl.SCISSOR_TEST);
}
function render(now) {
  if (EMBED && EMBED.paused) { EMBED.looping = false; return; }
  const dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
  if (state.playing) { if (gcMode()) state.year += state.speed * dt; else state.t = Math.max(-3000, Math.min(3000, state.t + state.speed * dt)); }   // near Sgr A* time runs in years
  stepFly(dt);
  if (cam.follow) { const s = sunAt(state.t); cam.T = [s[0] + cam.fo[0], s[1] + cam.fo[1], s[2] + cam.fo[2]]; }
  const B = basis(), VP = viewProj(B);
  const key = [B.C.map(v => v.toPrecision(9)), cam.T.map(v => v.toPrecision(9)), B.U.map(v => v.toFixed(6)), state.t.toFixed(4), state.year.toFixed(3), Object.values(layers).join(), W, H, state.dustK, MAP.ready].join('|');
  if (key !== state.last) { state.acc = 0; state.hp = 0; state.hb = 0; state.last = key; }
  satFocus(); planLevels();
  // 1) the light and the dust: at reduced resolution while the view moves, then refined at full resolution, band by band
  const V = RT.vol, still = state.acc >= (TEST ? 1 : 3) && (!TEST || Q.has('hq'));
  if (!still) {
    if (state.acc > 0) { gl.enable(gl.BLEND); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); gl.blendColor(0, 0, 0, 1 / (state.acc + 1)); }
    volPass(V, B, null, [0, 0]); gl.disable(gl.BLEND); state.acc++;
  } else if (state.hp < 6) {
    const h = RT.hi.h, b0 = Math.floor(h * state.hb / HB), b1 = Math.floor(h * (state.hb + 1) / HB);
    if (state.hp > 0) { gl.enable(gl.BLEND); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); gl.blendColor(0, 0, 0, 1 / (state.hp + 1)); }
    const J = [[0, 0], [0.25, -0.25], [-0.25, 0.25], [0.25, 0.25], [-0.25, -0.25], [0, 0.35]][state.hp];
    volPass(RT.hi, B, [b0, b1], J); gl.disable(gl.BLEND);
    if (++state.hb >= HB) { state.hb = 0; state.hp++; }
  }
  const volSrc = state.hp >= 1 ? RT.hi : V;
  // 2) composite at full resolution: the light, then the stars and nebulae on top (each dimmed by its own dust)
  const Mn = RT.main; gl.bindFramebuffer(gl.FRAMEBUFFER, Mn.f); gl.viewport(0, 0, W, H);
  gl.useProgram(P_COPY.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, volSrc.t); gl.uniform1i(P_COPY.u.uS, 0); quad();
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  const pxRad = 2 * Math.tan(cam.fov / 2) / H, pxSr = pxRad * pxRad, focal = H / (2 * Math.tan(cam.fov / 2));
  if (starVAO && (layers.stars || layers.neb)) {
    gl.useProgram(P_STAR.p); bindCommon(P_STAR);
    gl.uniformMatrix4fv(P_STAR.u.uVP, false, VP); gl.uniform3fv(P_STAR.u.uCam, B.C); gl.uniform1f(P_STAR.u.uPxSr, pxSr); gl.uniform1f(P_STAR.u.uFocal, focal);
    gl.uniform1f(P_STAR.u.uGain, 1.0); gl.uniform1f(P_STAR.u.uLosN, TEST ? 4 : 7); gl.uniform1f(P_STAR.u.uFar, layers.stars ? 1 : 0); gl.uniform1f(P_STAR.u.uNeb, layers.neb ? 1 : 0);
    gl.uniform1f(P_STAR.u.uB8, SP.beta8 * D2R); gl.uniform1f(P_STAR.u.uTanP, Math.tan(SP.pitch * D2R));
    gl.uniform1f(P_STAR.u.uYoung, 0.18 + 0.82 * (1 - sstep(Math.log10(2), Math.log10(25), Math.log10(cam.D))));
    gl.bindVertexArray(starVAO); gl.drawArrays(gl.POINTS, layers.stars ? 0 : NSTAR, layers.stars ? (layers.neb ? NSTAR + NHII : NSTAR) : NHII);
  }
  const aClose = layers.stars ? 1 - farness() : 0;
  if (aClose > 0.01 && MAP.ready) {
    for (const Lv of state.lev) {
      const C = closeCells(Lv.s); nCells = C.cells.length / 3;
      gl.bindVertexArray(cellVAO); gl.bindBuffer(gl.ARRAY_BUFFER, cellBuf); gl.bufferData(gl.ARRAY_BUFFER, C.cells, gl.DYNAMIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(0, 1);
      gl.useProgram(P_CLOSE.p); bindCommon(P_CLOSE); satUniforms(P_CLOSE);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, cdfTex); gl.uniform1i(P_CLOSE.u.uCdf, 4);
      gl.uniformMatrix4fv(P_CLOSE.u.uVP, false, VP); gl.uniform3fv(P_CLOSE.u.uCam, B.C); gl.uniform1f(P_CLOSE.u.uPxSr, pxSr); gl.uniform1f(P_CLOSE.u.uGain, 1.0);
      gl.uniform1f(P_CLOSE.u.uS, C.s); gl.uniform1f(P_CLOSE.u.uOmL, C.OmL); gl.uniform1f(P_CLOSE.u.uMlim, Lv.M1);
      gl.uniform1f(P_CLOSE.u.uC0, nBright(Lv.M0)); gl.uniform1f(P_CLOSE.u.uNsun, nBright(Lv.M1) - nBright(Lv.M0)); gl.uniform1f(P_CLOSE.u.uRhoSun, RHO_SUN);
      gl.uniform1f(P_CLOSE.u.uA, aClose); gl.uniform1f(P_CLOSE.u.uLosN, TEST ? 3 : 5); gl.uniform3fv(P_CLOSE.u.uFoc, C.f);
      gl.uniform1f(P_CLOSE.u.uK, KCELL * state.boost); gl.drawArraysInstanced(gl.POINTS, 0, KCELL * state.boost, nCells);
    }
    gl.vertexAttribDivisor(0, 0);
  }
  for (const f of extraPasses) f(B, VP, Mn, { pxSr, focal });
  gl.disable(gl.BLEND); gl.bindVertexArray(null);
  let post = Mn; for (const f of postPasses) { const o = f(B, VP, post, RT.ad[state.frame & 1], RT.bl[RT.bl.length - 1]); if (o) post = o; }
  // 3) the camera: eye adaptation on the log-average light, bloom, asinh stretch, sRGB
  gl.bindFramebuffer(gl.FRAMEBUFFER, RT.lum.f); gl.viewport(0, 0, 128, 128); gl.useProgram(P_LUM.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, post.t); gl.uniform1i(P_LUM.u.uS, 0); quad();
  gl.bindTexture(gl.TEXTURE_2D, RT.lum.t); gl.generateMipmap(gl.TEXTURE_2D);
  const a0 = RT.ad[state.frame & 1], a1 = RT.ad[1 - (state.frame & 1)];
  gl.bindFramebuffer(gl.FRAMEBUFFER, a1.f); gl.viewport(0, 0, 1, 1); gl.useProgram(P_ADAPT.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, RT.lum.t); gl.uniform1i(P_ADAPT.u.uL, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, a0.t); gl.uniform1i(P_ADAPT.u.uPrev, 1);
  gl.uniform1f(P_ADAPT.u.uK, state.adaptReset || TEST ? 1 : 1 - Math.exp(-dt / 0.45)); gl.uniform1f(P_ADAPT.u.uLvl, 7); quad(); state.adaptReset = false;
  let src = post;
  for (let i = 0; i < RT.bl.length; i++) { const d = RT.bl[i]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); gl.viewport(0, 0, d.w, d.h); gl.useProgram(P_DOWN.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(P_DOWN.u.uS, 0); gl.uniform2f(P_DOWN.u.uPx, 1 / src.w, 1 / src.h); quad(); src = d; }
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  for (let i = RT.bl.length - 1; i > 0; i--) { const s = RT.bl[i], d = RT.bl[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); gl.viewport(0, 0, d.w, d.h); gl.useProgram(P_UP.p);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, s.t); gl.uniform1i(P_UP.u.uS, 0); gl.uniform2f(P_UP.u.uPx, 1 / s.w, 1 / s.h); quad(); }
  gl.disable(gl.BLEND);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(P_TONE.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, post.t); gl.uniform1i(P_TONE.u.uS, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, RT.bl[0].t); gl.uniform1i(P_TONE.u.uBl, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, a1.t); gl.uniform1i(P_TONE.u.uAd, 2);
  gl.uniform1f(P_TONE.u.uBias, state.bias + toneBias()); gl.uniform1f(P_TONE.u.uBloom, 0.045); gl.uniform1f(P_TONE.u.uManual, state.manual || 0); gl.uniform1f(P_TONE.u.uBeta, toneBeta()); gl.uniform1f(P_TONE.u.uFixEx, 0.033); gl.uniform1f(P_TONE.u.uFixW, fixW(B)); quad();
  state.frame++;
  // adaptive quality: fewer ray-march steps when frames get slow
  fpsAvg = 0.95 * fpsAvg + 0.05 * (1 / Math.max(dt, 1e-3));
  if (!TEST && !still) { if (fpsAvg < 40 && steps > 48) steps -= 4; else if (fpsAvg > 56 && steps < 128) steps += 2;
    // a slow graphics card: if even the fewest steps cannot keep up while the view moves, march at a lower resolution
    slow = state.frame > 120 && steps <= 48 && fpsAvg < 24 && state.acc <= 1 ? slow + 1 : 0;
    if (slow > 60 && volScale > 0.3) { volScale = Math.max(0.3, volScale - 0.1); slow = 0; fpsAvg = 40;
      gl.deleteTexture(RT.vol.t); gl.deleteFramebuffer(RT.vol.f); RT.vol = target(Math.round(W * volScale), Math.round(H * volScale)); state.acc = 0; } }
  labels(B, VP); hud(B);
  if (EMBED) EMBED.tick(B, dt);
  requestAnimationFrame(render);
}
// the stretch of the camera: from afar the gentle one of ESA's face-on view (the arms and the bar keep their contrast),
// close up the stronger asinh of an astronomical image
// (the exposure that gives ESA's picture back: radiance = 23.9 x the map's linear value, so 0.033 maps its white to ~0.8
// before the stretch; the stretch beta = 0.8 then matches its radial profile to a few per cent)
function fixW(B) {
  const R = Math.hypot(B.C[0], B.C[1]), zc = Math.abs(B.C[2] - (R > 7.72 ? 0.06 * Math.pow(R - 7.72, 1.33) * Math.sin(Math.atan2(-B.C[0], -B.C[1]) - 0.3054) : 0));
  const outside = Math.max(sstep(0.6, 2.0, zc), sstep(20, 24, R));
  return outside * sstep(Math.log10(0.4), Math.log10(2.5), Math.log10(cam.D));
}
const toneBeta = () => 0.08 + 0.72 * fixW(basis());
const toneBias = () => 0;
