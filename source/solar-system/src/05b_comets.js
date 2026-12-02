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
