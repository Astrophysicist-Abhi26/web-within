// ======================= World 12: neurons of the primary visual cortex =======================
// A block of human V1 at the occipital pole, 6 mm along the surface, 2.1 mm deep, 0.3 mm thick, in micrometres.
// The cells are real reconstructions of human neurons and astrocytes (NeuroMorpho.Org), drawn as a fluorescent fill
// would show them: brightness grows with the thickness of the process, spines and boutons appear when you are close,
// a nuclear stain (one optical section) shows the layers. The fill is shown with World 1's colour scale.
let progSeg = null, progSoma = null, progNuc = null, progCtxOut = null, ctxFB = null;
async function loadCtx() {
  const X = await loadJSON(M.ctx.file);
  const buf = await fetchBytes(X.bin);
  const sub = k => buf.slice(X.idx[k][0], X.idx[k][0] + X.idx[k][1]);
  const mk = ab => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, ab, gl.STATIC_DRAW); return b; };
  const N = X.nCells, tb = sub('tab');
  const tabF = new Float32Array(tb, 0, N * 3), tabU = new Uint32Array(tb, N * 12, N * 4);
  const C = { X, N, tabF, tabU, fine: mk(sub('fine')), coarse: mk(sub('coarse')), soma: mk(sub('soma')), nuc: mk(sub('nuc')), nucb: mk(sub('nucb')),
              vaoSeg: gl.createVertexArray(), vaoSoma: gl.createVertexArray(), vaoNuc: gl.createVertexArray() };
  // somata and nuclei: fixed attribute layouts
  gl.bindVertexArray(C.vaoSoma); gl.bindBuffer(gl.ARRAY_BUFFER, C.soma);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, 6); gl.vertexAttribDivisor(1, 1);
  gl.bindVertexArray(C.vaoNuc); gl.bindBuffer(gl.ARRAY_BUFFER, C.nuc);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, 6); gl.vertexAttribDivisor(1, 1);
  gl.bindBuffer(gl.ARRAY_BUFFER, C.nucb); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, true, 1, 0); gl.vertexAttribDivisor(2, 1);
  gl.bindVertexArray(null);
  const HDR = `#version 300 es
precision highp float;
uniform mat3 uR; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uXH, uRc, uTop;
float edgeFade(vec3 p) { return smoothstep(uXH + 60.0, uXH - 260.0, abs(p.x)); }
`;
  // neurites: one quad per segment between consecutive points; caps only at the far end so joints are not counted twice
  progSeg = progSeg || program(HDR + `
layout(location=0) in vec3 aP0; layout(location=1) in vec2 aF0; layout(location=2) in vec3 aP1; layout(location=3) in vec2 aF1;
uniform float uExtra, uMinPx;
out vec2 vUV; out float vL, vR0, vR1, vB, vTy, vSp, vSeed, vAtt;
void main(){
  float fl = aF0.y;
  if (fl < 128.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec3 p0 = aP0 * 0.1, p1 = aP1 * 0.1;
  vec3 a = uR * (p0 - uC), b = uR * (p1 - uC);
  vec2 d = b.xy - a.xy; float L = length(d); vec2 t = L > 1e-4 ? d / L : vec2(1.0, 0.0), n = vec2(-t.y, t.x);
  float r0 = aF0.x / 20.0, r1 = aF1.x / 20.0, rm = max(r0, r1);
  float ty = floor(mod(fl, 128.0) / 16.0), sp = mod(floor(fl / 8.0), 2.0);
  float hw = max(rm + (sp > 0.5 || ty < 0.5 ? uExtra : 0.0), uMinPx * uS) + 1.5 * uS;
  int c = gl_VertexID;
  float along = (c & 1) == 0 ? 0.0 : L + hw, across = (c & 2) == 0 ? -hw : hw;
  vec2 q = a.xy + t * along + n * across;
  vUV = vec2(along, across); vL = L; vR0 = r0; vR1 = r1;
  vB = (0.45 + 0.55 * mod(fl, 8.0) / 7.0) * edgeFade(p0);
  vTy = ty; vSp = sp; vSeed = fract(sin(dot(p0, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
  vAtt = clamp(exp((0.5 * (a.z + b.z) - 160.0) / 420.0), 0.3, 1.0);
  gl_Position = vec4(q / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vUV; in float vL, vR0, vR1, vB, vTy, vSp, vSeed, vAtt; uniform float uS, uSpine, uGain; out vec4 o;
float h1(float x) { return fract(sin(x * 91.3458 + vSeed * 47.453) * 43758.5453); }
float tube(float d, float r, float px) {          // projected thickness of a tube at distance d from its axis, softened by the optics
  float rr = max(r, 0.5 * px), cover = min(1.0, r / rr);
  float e = max(rr * rr - d * d, 0.0);
  return 2.0 * sqrt(e) * cover * smoothstep(rr + 0.9 * px, rr - 0.4 * px, d) + 0.0;
}
void main(){
  float u = vUV.x, v = vUV.y, L = vL, px = uS;
  float tt = clamp(u / max(L, 1e-4), 0.0, 1.0), r = mix(vR0, vR1, tt);
  float du = max(u - L, 0.0), d = length(vec2(du, v));
  float I = tube(d, r, px);
  if (vSp > 0.5 && uSpine > 0.0 && L > 0.0) {              // dendritic spines, ~1 per um, 0.6-2.2 um long
    float rho = 0.85, k0 = floor(u * rho);
    for (int j = -1; j <= 1; j++) {
      float k = k0 + float(j), h = h1(k), h2 = h1(k + 17.3), h3 = h1(k + 41.7), h4 = h1(k + 7.1);
      float us = (k + h) / rho; if (us < 0.0 || us > L) continue;
      float side = h2 < 0.5 ? -1.0 : 1.0, proj = abs(sin(h3 * 6.2832));
      float len = (0.6 + 1.6 * h4 * h4) * proj, rs = mix(vR0, vR1, us / L);
      vec2 base = vec2(us, side * rs * 0.7), tip = vec2(us + (h - 0.5) * 0.9 * len, side * (rs + len));
      vec2 pa = vec2(u, v) - base, ba = tip - base; float hh = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-4), 0.0, 1.0);
      float dn = length(pa - ba * hh), hr = 0.26 + 0.22 * h3;
      I += uSpine * (0.22 * smoothstep(0.1 + 0.6 * px, 0.0, dn) + 0.9 * tube(length(vec2(u, v) - tip), hr, px));
    }
  }
  if (vTy < 0.5 && uSpine > 0.0 && L > 0.0) {             // boutons along axons, every ~5 um
    float rho = 0.2, k0 = floor(u * rho);
    for (int j = -1; j <= 1; j++) {
      float k = k0 + float(j), us = (k + h1(k + 3.3)) / rho; if (us < 0.0 || us > L) continue;
      I += uSpine * 0.8 * tube(length(vec2(u - us, v)), 0.32 + 0.25 * h1(k + 9.1), px);
    }
  }
  float typeGain = vTy < 0.5 ? 0.55 : (vTy > 2.5 && vTy < 3.5 ? 0.8 : 1.0);
  o = vec4(I * vB * vAtt * typeGain * uGain, 0.0, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uExtra', 'uMinPx', 'uSpine', 'uGain']);
  progSoma = progSoma || program(HDR + `
layout(location=0) in vec3 aP; layout(location=1) in vec2 aF; out vec2 vQ; out float vR, vB, vAtt;
void main(){
  vec3 p = aP * 0.1, a = uR * (p - uC);
  float R = aF.x / 5.0, kind = floor(aF.y / 16.0); vR = R;
  vB = (0.45 + 0.55 * mod(aF.y, 16.0) / 7.0) * (kind > 2.5 ? 0.6 : 1.0) * edgeFade(p);
  vAtt = clamp(exp((a.z - 160.0) / 420.0), 0.3, 1.0);
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float hw = max(R, 0.8 * uS) + 1.5 * uS; vQ = q * hw;
  gl_Position = vec4((a.xy + q * hw) / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vQ; in float vR, vB, vAtt; uniform float uS, uGain; out vec4 o;
void main(){
  float d = length(vQ), rr = max(vR, 0.5 * uS), e = max(rr * rr - d * d, 0.0);
  float I = 2.0 * sqrt(e) * min(1.0, vR / rr) * smoothstep(rr + 0.9 * uS, rr - 0.4 * uS, d);
  o = vec4(I * vB * vAtt * uGain * 0.55, 0.0, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uGain']);
  progNuc = progNuc || program(HDR + `
layout(location=0) in vec3 aP; layout(location=1) in vec2 aF; layout(location=2) in float aB; out vec2 vQ; out float vB, vSeed; out vec2 vAx;
void main(){
  vec3 p = aP * 0.1, a = uR * (p - uC);
  float s = aF.x / 10.0, el = floor(aF.y / 16.0) / 15.0 * 0.5, an = mod(aF.y, 16.0) / 15.0 * 3.14159;
  vAx = vec2(0.5 * s * (1.0 + el), 0.5 * s * (1.0 - el));
  vec2 ex = (uR * vec3(cos(an), sin(an), 0.0)).xy, ey = vec2(-ex.y, ex.x);
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float hw = max(vAx.x, 0.8 * uS) + 1.5 * uS;
  vQ = q * hw; vB = aB * 1.3 * edgeFade(p); vSeed = fract(sin(dot(p, vec3(12.98, 78.23, 37.71))) * 43758.5);
  vec2 off = ex * vQ.x + ey * vQ.y;
  gl_Position = vec4((a.xy + off) / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vQ; in float vB, vSeed; in vec2 vAx; uniform float uS, uGain; out vec4 o;
float hs(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1)) + vSeed * 91.7) * 43758.5); }
void main(){
  vec2 ax = max(vAx, vec2(0.5 * uS));
  float rho = length(vQ / ax);
  float I = sqrt(max(1.0 - rho * rho, 0.0)) * smoothstep(1.0 + 1.2 * uS / ax.x, 1.0 - 0.3 * uS / ax.x, rho);
  vec2 g = floor(vQ / 0.9); float chrom = 0.75 + 0.5 * hs(g) * smoothstep(0.6, 0.25, uS);   // chromatin clumps when you are close
  o = vec4(0.0, I * vB * chrom * uGain, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uGain']);
  progCtxOut = progCtxOut || program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, `#version 300 es
precision highp float;
uniform sampler2D uTex, uLut; uniform float uA, uKn, uKd, uDapi; uniform vec2 uRes; out vec4 o;
float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
void main(){
  vec4 t = texture(uTex, gl_FragCoord.xy / uRes);
  float n = 1.0 - exp(-t.r * uKn), dp = 1.0 - exp(-t.g * uKd);
  n = clamp(n + (hash(gl_FragCoord.xy) - 0.5) * 0.012, 0.0, 1.0);
  vec3 c = n > 0.004 ? texture(uLut, vec2(pow(n, 0.85) * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb * smoothstep(0.0, 0.05, n) : vec3(0.0);
  c += vec3(0.16, 0.34, 0.95) * dp * uDapi * (1.0 - 0.6 * n);
  o = vec4(c * uA, 1.0);
}`, ['uTex', 'uLut', 'uA', 'uKn', 'uKd', 'uDapi', 'uRes']);
  ctxFB = ctxFB || { fb: gl.createFramebuffer(), tex: gl.createTexture(), w: 0, h: 0, fmt: gl.getExtension('EXT_color_buffer_float') ? 'f16' : 'u8' };
  D.ctx = C;
  draw();
}
function ctxTarget() {
  const F = ctxFB, w = canvas.width, h = canvas.height;
  if (F.w !== w || F.h !== h) {
    gl.bindTexture(gl.TEXTURE_2D, F.tex);
    if (F.fmt === 'f16') gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, F.tex, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE && F.fmt === 'f16') { F.fmt = 'u8'; F.w = 0; gl.bindFramebuffer(gl.FRAMEBUFFER, null); return ctxTarget(); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); F.w = w; F.h = h;
  }
  return F;
}
function ctxUniforms(pr, v) {
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uC, v.c[0], v.c[1], v.c[2]);
  gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uXH, D.ctx.X.xh); gl.uniform1f(pr.u.uRc, D.ctx.X.rcurv); gl.uniform1f(pr.u.uTop, D.ctx.X.doorDepth);
}
function ctxRange(v, fine) {      // the cells whose somata lie near what is on screen (they are stored in order of x)
  const C = D.ctx, B = tr3(v.R), hw = 0.5 * v.w, hh = 0.5 * v.w * H / W;
  let xa = 1e9, xb = -1e9;
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) for (const dz of [-400, 400]) {
    const p = add3(v.c, mul3(B, [sx * hw, sy * hh, dz])); xa = Math.min(xa, p[0]); xb = Math.max(xb, p[0]);
  }
  xa -= 1100; xb += 1100;
  let i0 = 0, i1 = C.N - 1;
  { let lo = 0, hi = C.N; while (lo < hi) { const m = (lo + hi) >> 1; if (C.tabF[m * 3] < xa) lo = m + 1; else hi = m; } i0 = Math.min(lo, C.N - 1); }
  { let lo = 0, hi = C.N; while (lo < hi) { const m = (lo + hi) >> 1; if (C.tabF[m * 3] <= xb) lo = m + 1; else hi = m; } i1 = Math.max(lo - 1, i0); }
  const k = fine ? 0 : 2;
  return [C.tabU[i0 * 4 + k], C.tabU[i1 * 4 + k + 1]];
}
function drawCtx(v, a) {
  const C = D.ctx; if (!C || a <= 0.002) return;
  const F = ctxTarget(), umpx = v.s / dpr;          // micrometres per device pixel
  gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb); gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  const gain = F.fmt === 'f16' ? 1.0 : 0.25;
  // the nuclear stain
  let pr = progNuc; gl.useProgram(pr.p); ctxUniforms(pr, v); gl.uniform1f(pr.u.uGain, gain * 1.0);
  gl.bindVertexArray(C.vaoNuc); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.X.nNuc);
  // neurites: the full tracing when close, a lighter one when far
  const fine = umpx < 0.9, [p0, p1] = ctxRange(v, fine), n = Math.max(0, p1 - p0 - 1);
  const spine = smooth(0.42, 0.16, umpx);
  pr = progSeg; gl.useProgram(pr.p); ctxUniforms(pr, v);
  gl.uniform1f(pr.u.uExtra, spine > 0 ? 2.7 : 0.0); gl.uniform1f(pr.u.uMinPx, 0.55); gl.uniform1f(pr.u.uSpine, spine); gl.uniform1f(pr.u.uGain, gain);
  gl.bindVertexArray(C.vaoSeg); gl.bindBuffer(gl.ARRAY_BUFFER, fine ? C.fine : C.coarse);
  const o = p0 * 8;
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, o); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, o + 6); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.SHORT, false, 8, o + 8); gl.vertexAttribDivisor(2, 1);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.UNSIGNED_BYTE, false, 8, o + 14); gl.vertexAttribDivisor(3, 1);
  if (n > 0) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  // somata
  pr = progSoma; gl.useProgram(pr.p); ctxUniforms(pr, v); gl.uniform1f(pr.u.uGain, gain);
  gl.bindVertexArray(C.vaoSoma); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.N);
  gl.bindVertexArray(null);
  // to the screen, in World 1's colours (the fill) with the nuclei in blue
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height);
  pr = progCtxOut; gl.useProgram(pr.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, F.tex); gl.uniform1i(pr.u.uTex, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.uniform1i(pr.u.uLut, 1);
  const kn = (F.fmt === 'f16' ? 1.0 : 4.0) * 0.55 / Math.max(0.35, Math.pow(umpx, 0.55)), kd = (F.fmt === 'f16' ? 1.0 : 4.0) * 0.16;
  gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uKn, kn); gl.uniform1f(pr.u.uKd, kd);
  gl.uniform1f(pr.u.uDapi, 0.55 * (1 - 0.8 * smooth(420, 200, v.w)));
  gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.activeTexture(gl.TEXTURE0);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
}
const LAYNAME = { '1': ['Layer 1', 'dendritic tufts, few cells'], '2': ['Layer 2', ''], '3': ['Layer 3', 'pyramidal neurons'], '4A': ['4A', ''],
  '4B': ['4B', 'the stria of Gennari'], '4Ca': ['4Cα', 'input from the magnocellular LGN'], '4Cb': ['4Cβ', 'input from the parvocellular LGN'],
  '5': ['Layer 5', 'Meynert cells at its base'], '6': ['Layer 6', 'feedback to the thalamus'] };
function labelsCtx(v, a, add) {
  const C = D.ctx; if (!C || a < 0.3) return;
  const X = C.X, w = v.w, B = tr3(v.R), yOf = (dep, x) => X.doorDepth - dep - x * x / (2 * X.rcurv);
  if (w > 520 && w < 9000) {                         // the layers, named along the left edge
    const left = add3(v.c, mul3(B, [-0.5 * w + 0.075 * w, 0, 0]))[0];
    for (const [k, d0, d1] of X.layers) {
      const nm = LAYNAME[k]; if ((d1 - d0) / w * W < 15) continue;
      add(S_CTX, [left, yOf(0.5 * (d0 + d1), left), 0], nm[0], w < 3200 ? nm[1] : '', 5, k.startsWith('4C') ? 'warm' : '');
    }
    add(S_CTX, [left, yOf(X.thick + 160, left), 0], 'White matter', 'axons to and from the thalamus', 4, '');
    if (w < 7000) add(S_CTX, [0, yOf(-60, 0), 0], 'Pia', 'the surface of the brain', 4, '');
  }
  const d4c = 0.5 * (X.layers[5][1] + X.layers[6][2]);
  if (w > 700 && w < 9000) add(S_CTX, [0, yOf(d4c, 0) - 10, 0], 'Saturn’s image arrives here', `14 µm of retina → ${fmt(14 * M.ctx.mag / 1000, 1)} mm of cortex`, 9, 'warm', 0, T(S_CTX, [0, yOf(d4c, 0), 0], 900));
  if (w < 2600 && w > 60) for (const lb of X.labels) {
    const t = { v1pyr: ['Pyramidal neuron, human V1', 'Allen Institute: traced from a living-tissue slice'], rosehip: ['Rosehip cell', 'a human interneuron of layer 1 (Boldog et al. 2018)'],
                meynert: ['Meynert cell', 'a giant pyramid of the visual cortex'], astro: ['Astrocyte, human V1', 'GFAP and vimentin stain (Mechawar lab)'],
                stel: ['Spiny cell of layer 4C', 'receives the thalamus’s input'] }[lb.kind];
    if (t) add(S_CTX, lb.p, t[0], w < 1400 ? t[1] : '', 6, '', 0, T(S_CTX, lb.p, lb.kind === 'astro' ? 160 : 420));
  }
}
