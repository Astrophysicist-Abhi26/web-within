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
