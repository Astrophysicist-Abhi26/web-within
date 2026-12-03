// ---------------------------------------------------------------- the Galactic centre and Sgr A*
// Down to the black hole: the young Arches and Quintuplet clusters, the circumnuclear disc and the ionised streamers of the
// minispiral (Sgr A West), the clockwise disc of young stars, the S-stars on the orbits measured by the Very Large Telescope
// (Gillessen et al. 2017, Table 3; S2 from GRAVITY 2020), and Sgr A* itself, ray-traced in Schwarzschild geometry: the shadow
// of the hole, the photon ring and a hot accretion flow, sized to what the Event Horizon Telescope measured (ring diameter
// 51.8 +- 2.3 microarcseconds, EHT 2022), shown at its wavelength of 1.3 mm in its false colour.
const BH = { M: CONST.sgra_mass_msun, R0g: R0 };          // GRAVITY 2022: mass (Msun); the orbits are scaled with the frame's R0 (8.277 kpc, the same paper)
const RG = BH.M * 1.47662 * 1e3 / 1.495978707e11 * 4.8481368e-9;        // GM/c^2 in kpc (6.35 million km)
const AU_KPC = 4.8481368e-9, YEAR_NOW = 2026.92;
const SGRA = tangentAt(266.41684, -29.00781);              // the sky at Sgr A*: north, east, and our line of sight
// S-stars: a ("), e, i, Omega, omega (deg), t_P, T (yr), type (e early, l late), m_K
const SSTARS = [['S1', 0.595, 0.556, 119.14, 342.04, 122.3, 2001.80, 166.0, 'e', 14.7], ['S2', 0.125058, 0.884649, 134.567, 228.171, 66.263, 2018.379, 16.0455, 'e', 13.95],
  ['S4', 0.357, 0.3905, 80.33, 258.84, 290.8, 1957.4, 77.0, 'e', 14.4], ['S6', 0.6574, 0.84, 87.24, 85.07, 116.23, 2108.61, 192.0, 'e', 15.4], ['S8', 0.4047, 0.8031, 74.37, 315.43, 346.7, 1983.64, 92.9, 'e', 14.5],
  ['S9', 0.2724, 0.644, 82.41, 156.6, 150.6, 1976.71, 51.3, 'e', 15.1], ['S12', 0.2987, 0.8883, 33.56, 230.1, 317.9, 1995.59, 58.9, 'e', 15.5], ['S13', 0.2641, 0.425, 24.7, 74.5, 245.2, 2004.86, 49.0, 'e', 15.8],
  ['S14', 0.2863, 0.9761, 100.59, 226.38, 334.59, 2000.12, 55.3, 'e', 15.7], ['S17', 0.3559, 0.397, 96.83, 191.62, 326.0, 1991.19, 76.6, 'l', 15.3], ['S18', 0.2379, 0.471, 110.67, 49.11, 349.46, 1993.86, 41.9, 'e', 16.7],
  ['S19', 0.52, 0.75, 71.96, 344.6, 155.2, 2005.39, 135, 'e', 16.0], ['S21', 0.219, 0.764, 58.8, 259.64, 166.4, 2027.40, 37.0, 'l', 16.9], ['S22', 1.31, 0.449, 105.76, 291.7, 95, 1996.9, 540, 'e', 16.6],
  ['S23', 0.253, 0.56, 48.0, 249, 39.0, 2024.7, 45.8, 'e', 17.8], ['S24', 0.944, 0.897, 103.67, 7.93, 290, 2024.50, 331, 'l', 15.6], ['S29', 0.428, 0.728, 105.8, 161.96, 346.5, 2025.96, 101.0, 'e', 16.7],
  ['S31', 0.449, 0.5497, 109.03, 137.16, 308.0, 2018.07, 108, 'e', 15.7], ['S33', 0.657, 0.608, 60.5, 100.1, 303.7, 1928, 192.0, 'e', 16.0], ['S38', 0.1416, 0.8201, 171.1, 101.06, 17.99, 2003.19, 19.2, 'l', 17.0],
  ['S39', 0.37, 0.9236, 89.36, 159.03, 23.3, 2000.06, 81.1, 'e', 16.8], ['S42', 0.95, 0.567, 67.16, 196.14, 35.8, 2008.24, 335, 'e', 17.5], ['S54', 1.20, 0.893, 62.2, 288.35, 140.8, 2004.46, 477, 'e', 17.5],
  ['S55', 0.1078, 0.7209, 150.1, 325.5, 331.5, 2009.34, 12.8, 'l', 17.5], ['S60', 0.3877, 0.7179, 126.87, 170.54, 29.37, 2023.89, 87.1, 'e', 16.3], ['S66', 1.502, 0.128, 128.5, 92.3, 134, 1771, 664, 'e', 14.8],
  ['S67', 1.126, 0.293, 136.0, 96.5, 213.5, 1705, 431, 'e', 12.1], ['S71', 0.973, 0.899, 74.0, 35.16, 337.8, 1695, 346, 'e', 16.1], ['S83', 1.49, 0.365, 127.2, 87.7, 203.6, 2046.8, 656, 'e', 13.6],
  ['S85', 4.6, 0.78, 84.78, 107.36, 156.3, 1930.2, 3580, 'l', 15.6], ['S87', 2.74, 0.224, 119.54, 106.32, 336.1, 611, 1640, 'e', 13.6], ['S89', 1.081, 0.639, 87.61, 238.99, 126.4, 1783, 406, 'l', 15.3],
  ['S91', 1.917, 0.303, 114.49, 105.35, 356.4, 1108, 958, 'e', 12.2], ['S96', 1.499, 0.174, 126.36, 115.66, 233.6, 1646, 662, 'e', 10.0], ['S97', 2.32, 0.35, 113.0, 113.2, 28, 2132, 1270, 'e', 10.3],
  ['S145', 1.12, 0.50, 83.7, 263.92, 185, 1808, 426, 'l', 17.5]];
// a Keplerian orbit on the sky (Thiele-Innes: x north, y east, z along the line of sight away from us) -> this frame, kpc
function sstarPos(s, year) {
  const [, a, e, inc, Om, om, tp, T] = s, M = 2 * Math.PI * (((year - tp) / T) % 1);
  let E = M; for (let k = 0; k < 30; k++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  const nu = 2 * Math.atan2(Math.sqrt(1 + e) * Math.sin(E / 2), Math.sqrt(1 - e) * Math.cos(E / 2)), r = a * (1 - e * Math.cos(E));
  const i = inc * D2R, O = Om * D2R, w = om * D2R, u = w + nu;
  const xN = r * (Math.cos(O) * Math.cos(u) - Math.sin(O) * Math.sin(u) * Math.cos(i)), yE = r * (Math.sin(O) * Math.cos(u) + Math.cos(O) * Math.sin(u) * Math.cos(i)), zL = r * Math.sin(u) * Math.sin(i);
  const s2k = BH.R0g * 1000 * AU_KPC;                                                        // 1 arcsec at R0 in kpc
  return [SGRA.N[0] * xN * s2k + SGRA.E[0] * yE * s2k + SGRA.n[0] * zL * s2k, SGRA.N[1] * xN * s2k + SGRA.E[1] * yE * s2k + SGRA.n[1] * zL * s2k, SGRA.N[2] * xN * s2k + SGRA.E[2] * yE * s2k + SGRA.n[2] * zL * s2k];
}
const GC = { vao: null, n: 0, nS: SSTARS.length, buf: null, att: null, ready: false };
function buildGC() {
  const A = [];
  const put = (p, size, T, L, type) => { A.push(p[0], p[1], p[2], size, Math.round(T) + Math.min(0.999, Math.max(0, (Math.log10(Math.max(L, 1e-3)) + 2) / 12)), type, 0, 0); };
  // the S-stars first (their positions are rewritten as time runs): early types are B stars of ~10 Msun (L_V ~ 1e3-1e4 Lsun)
  for (const s of SSTARS) { const ML = Math.pow(10, -0.4 * (s[9] - 2.5 - 14.0)); put(sstarPos(s, YEAR_NOW), 0, s[8] === 'e' ? 24000 : 3900, (s[8] === 'e' ? 6e3 : 2e3) * ML, 0); }
  const pc = 1e-3;
  // the clockwise disc of young stars: O and Wolf-Rayet stars 0.04-0.5 pc out (Paumard 2006; Yelda 2014: i = 130 deg, Omega = 96 deg)
  for (let k = 0; k < 160; k++) {
    const rr = (0.04 + 0.46 * Math.pow(rnd(), 1.6)) * 206264.806 / (BH.R0g * 1000);        // pc -> arcsec at R0
    const ang = 2 * Math.PI * rnd(), i = (130 + 12 * gauss()) * D2R, O = (96 + 12 * gauss()) * D2R;
    const xN = rr * (Math.cos(O) * Math.cos(ang) - Math.sin(O) * Math.sin(ang) * Math.cos(i)), yE = rr * (Math.sin(O) * Math.cos(ang) + Math.cos(O) * Math.sin(ang) * Math.cos(i)), zL = rr * Math.sin(ang) * Math.sin(i);
    const s2k = BH.R0g * 1000 * AU_KPC;
    put([0, 1, 2].map(j => SGRA.N[j] * xN * s2k + SGRA.E[j] * yE * s2k + SGRA.n[j] * zL * s2k), 0, rnd() < 0.3 ? 40000 : 28000, 2e4 + 2e5 * rnd() * rnd(), 0);
  }
  // the Arches and Quintuplet clusters (~1e4 Msun, 2-4 Myr old; 26 and 30 pc in projection from Sgr A*)
  for (const [l, b, n, r] of [[0.1217, 0.0188, 260, 0.35], [0.1604, -0.0591, 200, 0.6]]) {
    const C = [-R0 * Math.tan(l * D2R), 0.012 * gauss(), R0 * Math.tan(b * D2R)];         // at the Galactic centre's distance
    for (let k = 0; k < n; k++) { const rr = r * pc * Math.abs(gauss()) + 0.05 * pc, ct = 2 * rnd() - 1, ph = 2 * Math.PI * rnd(), st = Math.sqrt(1 - ct * ct);
      put([C[0] + rr * st * Math.cos(ph), C[1] + rr * st * Math.sin(ph), C[2] + rr * ct], 0, rnd() < 0.7 ? 30000 + 15000 * rnd() : 4000, 3e3 + 3e5 * Math.pow(rnd(), 6), 0); }
    put(C, 0.6 * pc, 30000, n * 2e4, 0);
  }
  // the circumnuclear disc: a clumpy ring of dense gas 1.5-4 pc out, inclined ~70 deg (Christopher et al. 2005), warm at its inner
  // edge (drawn as glowing clumps; its dark dust is in the map's central molecular zone) and the minispiral's three ionised
  // streamers falling through it (Zhao et al. 2009): the Northern Arm, the Eastern Arm and the Western Arc
  const T = SGRA, ring = (ang, r, inc, PA) => { const i = inc * D2R, O = PA * D2R, xN = r * (Math.cos(O) * Math.cos(ang) - Math.sin(O) * Math.sin(ang) * Math.cos(i)), yE = r * (Math.sin(O) * Math.cos(ang) + Math.cos(O) * Math.sin(ang) * Math.cos(i)), zL = r * Math.sin(ang) * Math.sin(i);
    return [0, 1, 2].map(j => T.N[j] * xN + T.E[j] * yE + T.n[j] * zL); };
  for (let k = 0; k < 900; k++) { const ang = 2 * Math.PI * rnd(), r = (1.6 + 2.2 * Math.pow(rnd(), 1.5)) * pc, p = ring(ang, r, 70, 25).map(v => v + 0.15 * pc * gauss());
    put(p, (0.12 + 0.2 * rnd()) * pc, 5000, 40 * Math.exp(gauss()), 3); }
  const arm = (pts, n, w) => { for (let k = 0; k < n; k++) { const t = rnd() * (pts.length - 1), i = Math.floor(t), f = t - i, a = pts[i], b = pts[Math.min(i + 1, pts.length - 1)];
    const p = [0, 1, 2].map(j => (a[j] * (1 - f) + b[j] * f) * pc + w * pc * gauss()); put(p, (0.05 + 0.08 * rnd()) * pc, 6000, 25 * Math.exp(0.6 * gauss()), 1); } };
  const sky = (n, e, z) => [0, 1, 2].map(j => T.N[j] * n + T.E[j] * e + T.n[j] * z);
  arm([[2.2, 0.6, -0.4], [1.5, 0.4, -0.2], [0.9, 0.2, 0], [0.4, 0.05, 0.1], [0.05, -0.15, 0.15], [-0.25, -0.45, 0.1]].map(q => sky(...q)), 520, 0.1);        // Northern Arm
  arm([[0.2, 1.4, 0.3], [0.1, 1.0, 0.2], [0.0, 0.6, 0.1], [-0.05, 0.25, 0.05], [-0.1, -0.05, 0]].map(q => sky(...q)), 360, 0.09);                         // Eastern Arm + Bar
  arm(Array.from({ length: 9 }, (_, k) => { const a = (-60 + k * 15) * D2R; return sky(1.5 * Math.sin(a), -1.5 * Math.cos(a) * 0.9, 0.4 * Math.cos(a)); }), 520, 0.08);   // Western Arc
  GC.att = new Float32Array(A); GC.n = GC.att.length / 8;
  GC.vao = gl.createVertexArray(); gl.bindVertexArray(GC.vao);
  GC.buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, GC.buf); gl.bufferData(gl.ARRAY_BUFFER, GC.att, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 32, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16);
  gl.bindVertexArray(null); GC.ready = true; GC.year = -1;
}
// the time near the black hole runs in years: the S-stars go round in decades
const gcMode = () => cam.D < 2e-4 && Math.hypot(...cam.T) < 2e-3;
function gcUpdate() {
  if (!GC.ready || GC.year === state.year) return;
  GC.year = state.year;
  SSTARS.forEach((s, k) => { const p = sstarPos(s, state.year); GC.att[8 * k] = p[0]; GC.att[8 * k + 1] = p[1]; GC.att[8 * k + 2] = p[2]; });
  gl.bindBuffer(gl.ARRAY_BUFFER, GC.buf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, GC.att.subarray(0, 8 * SSTARS.length));
}
extraPasses.push((B, VP, Mn, px) => {
  if (!GC.ready || !(layers.stars || layers.neb) || Math.hypot(B.C[0], B.C[1], B.C[2]) > 0.6) return;
  gcUpdate();
  gl.useProgram(P_SAT.p); bindCommon(P_SAT);
  gl.uniformMatrix4fv(P_SAT.u.uVP, false, VP); gl.uniform3fv(P_SAT.u.uCam, B.C); gl.uniform1f(P_SAT.u.uPxSr, px.pxSr); gl.uniform1f(P_SAT.u.uFocal, px.focal);
  gl.uniform1f(P_SAT.u.uGain, 1.0); gl.uniform1f(P_SAT.u.uLosN, TEST ? 4 : 7); gl.uniform1f(P_SAT.u.uNeb, layers.neb ? 1 : 0); gl.uniform1f(P_SAT.u.uNearK, 1.5); gl.uniform1f(P_SAT.u.uGcR, 0);
  gl.bindVertexArray(GC.vao); gl.drawArrays(gl.POINTS, 0, GC.n);
});
// ---- Sgr A*, ray-traced in the Kerr metric (task W4-05, 3 Dec 2026). The geodesics, the flow and the synchrotron
// transfer are the code of the Sgr A* module page (source/sgra/web/kerr_glsl.js), tested against a double-precision
// reference (P2-BH-KERR: shadow edge vs Bardeen 1973, an independent second code, invariants; P2-BH-GPU: the shader
// reproduces the reference image). Spin 0.94 and an axis 30 deg from our line of sight (i = 150 deg; EHT 2024, GRAVITY
// 2023); the RIAF of Broderick et al. (2009) with its density set to the 2.4 Jy ALMA measured at 230 GHz in 2017.
// Close to the hole (within 1,500 GM/c^2) every pixel is traced and the background comes from the Galactic-centre model
// seen from Sgr A* (the S-stars exactly, the rest in a sky map built from this file's particles plus the nuclear
// cluster's glow); farther away only rays that pass within a few Einstein radii are traced, the rest of the scene is
// left as drawn, and the weak bending outside the integrated sphere is added in closed form (W4-04, P2-BH-RAY).
/*__KERR_GLSL__*/
const SGA = (() => {
  const a = 0.94, rh = 1 + Math.sqrt(1 - a * a);
  const z1 = 1 + Math.cbrt(1 - a * a) * (Math.cbrt(1 + a) + Math.cbrt(1 - a)), z2 = Math.sqrt(3 * a * a + z1 * z1), ri = 3 + z2 - Math.sqrt((3 - z1) * (3 + z1 + 2 * z2));
  const q = ri ** 0.75 * Math.sqrt(ri ** 1.5 - 3 * Math.sqrt(ri) + 2 * a);
  const L = 6.6743e-8 * BH.M * 1.98847e33 / (2.99792458e10 ** 2);
  // the sub-Keplerian flow of Pu, Akiyama & Asada (2016), alpha = beta = 0.5 (W4-06); n0 from P2-BH-SUBK (run 20261203T214107):
  // 1.521e7 cm^-3 gives 2.40 Jy at 230 GHz with T0 = 3e11 K, beta = 10 (the Keplerian flow of W4-05 needed 1.161e7)
  return { a, rh, ri, E: (ri ** 1.5 - 2 * Math.sqrt(ri) + a) / q, Lz: (ri * ri - 2 * a * Math.sqrt(ri) + a * a) / q, L, n0: 1.5206294e7, T0: 3e11, beta: 10, nu: 2.3e11, C2n: 7.729305738792741e17 / (2.3e11 * 2.3e11), tg: L / 2.99792458e10, subA: 0.5, subB: 0.5 };
})();
const FS_BHT = `#version 300 es
precision highp float; precision highp sampler2D; precision highp samplerCube;
out vec4 o;
uniform vec2 uRes, uJit, uTan; uniform vec3 uCam, uR, uU, uF; uniform vec4 uE0, uE1, uE2, uE3;
uniform float uNear, uBmax, uPix, uScreen; uniform mat3 uDisk; uniform mat4 uVP; uniform sampler2D uS; uniform samplerCube uSky;
uniform vec4 uSS[40]; uniform int uNS; uniform vec3 uSkyK;
${KERR_GLSL}
vec3 gSky;                                                   // the scene's mean radiance (measured on the CPU, see bhSkyLevel)
// what lies in the direction vB (hole's frame) seen from the hole: the sky map, the S-stars as points, and where the
// camera is far enough away, the scene as drawn
vec3 bgDir(vec3 vB) {
  vec3 vw = normalize(uDisk * vB), c = texture(uSky, vw).rgb * gSky;
  float s2 = uPix * uPix;
  for (int i = 0; i < 40; i++) { vec4 s = uSS[i]; float g = max(2.0 * (1.0 - dot(vw, s.xyz)), 0.0);
    float on = (i < uNS && g < 40.0 * s2) ? 1.0 : 0.0;
    c += on * (s.w > 0.0 ? vec3(0.75, 0.85, 1.0) : vec3(1.0, 0.72, 0.45)) * abs(s.w) * gSky * exp(-0.5 * min(g / s2, 80.0)); }
  if (uScreen > 0.0) { vec4 q = uVP * vec4(vw * 1e4, 0.0) + uVP * vec4(0.0, 0.0, 0.0, 1.0); vec2 uv = q.xy / q.w * 0.5 + 0.5;
    if (q.w > 0.0 && uv.x >= 0.0 && uv.y >= 0.0 && uv.x <= 1.0 && uv.y <= 1.0) c = mix(c, texture(uS, uv).rgb, uScreen); }
  return c;
}
// first-order bending (Schwarzschild weak field, units M) of a straight segment between radii, for impact parameter b
float bendOut(float b, float r) { float c = sqrt(max(1.0 - b * b / (r * r), 0.0)); return (2.0 - 3.0 * c + c * c * c) / b; }
vec3 turnTo(vec3 v, vec3 x, float ang) { vec3 vn = normalize(v), w = -x + dot(x, vn) * vn; float wl = length(w); return wl > 1e-6 ? cos(ang) * vn + sin(ang) * w / wl : vn; }
void main() {
  vec2 ndc = (gl_FragCoord.xy + uJit) / uRes * 2.0 - 1.0;
  vec3 dW = normalize(uF + ndc.x * uTan.x * uR + ndc.y * uTan.y * uU);
  float r0 = length(uCam), b = max(length(cross(uCam, dW)), 1e-3);
  gSky = uSkyK;
  vec3 X, p; float pt, bendIn = 0.0;
  if (uNear > 0.5) {
    vec3 d = normalize(vec3(ndc.x * uTan.x, ndc.y * uTan.y, 1.0)); vec4 P = uE0 + d.x * uE1 + d.y * uE2 + d.z * uE3;
    X = uCam; pt = P.x; p = P.yzw;
  } else {
    if (b > uBmax) { o = vec4(0.0); return; }
    float Rin = max(80.0, 3.0 * b);
    if (dot(uCam, dW) > 0.0 || b > 0.95 * r0) {            // moving away, or passing outside the sphere: closed form only
      float tot = dot(uCam, dW) > 0.0 ? bendOut(b, r0) : (2.0 + 3.0 * sqrt(max(1.0 - b * b / (r0 * r0), 0.0)) - pow(sqrt(max(1.0 - b * b / (r0 * r0), 0.0)), 3.0)) / b;
      o = vec4(0.0, bgDir(turnTo(dW, uCam, tot))); return; }
    float tc = -dot(uCam, dW), sR = sqrt(max(Rin * Rin - b * b, 0.0)); X = uCam + dW * max(tc - sR, 0.0);
    float c0 = sqrt(max(1.0 - b * b / (r0 * r0), 0.0)), cR = sqrt(max(1.0 - b * b / (Rin * Rin), 0.0));
    bendIn = r0 > Rin ? (3.0 * (c0 - cR) - (c0 * c0 * c0 - cR * cR * cR)) / b : 0.0;
    pt = -1.0; p = kNull(X, dW, pt, -uA);
  }
  float fate, tau; float Tb = kTrace(X, p, pt, fate, tau);
  vec3 bg = vec3(0.0);
  if (fate == 0.0) { float bo = max(length(cross(X, p)), 1e-3); bg = bgDir(turnTo(p, X, bendOut(bo, length(X)) + bendIn)); }
  else if (fate < 0.0) bg = vec3(0.0);
  bg = min(bg, vec3(6.0e4));                                 // inside the half-float range of the targets
  if (any(isnan(bg)) || any(isinf(bg)) || fate != 0.0) bg = fate == 0.0 ? vec3(0.0) : bg * 0.0;
  if (isnan(Tb) || isinf(Tb)) Tb = 0.0;
  o = vec4(Tb * 1e-9, fate == 0.0 ? bg : vec3(0.0));
}`;
const FS_BHC = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o;
uniform sampler2D uS, uB, uAd; uniform vec3 uCam, uR, uU, uF; uniform vec2 uTan; uniform float uBmax, uAll, uFixEx, uFixW, uBeta, uTref, uGam, uFlow;
vec3 afmhot(float x) { return clamp(vec3(2.0 * x, 2.0 * x - 0.5, 2.0 * x - 1.0), 0.0, 1.0); }
void main() {
  vec2 n = vUV * 2.0 - 1.0; vec3 d = normalize(uF + n.x * uTan.x * uR + n.y * uTan.y * uU);
  if (uAll < 0.5 && length(cross(uCam, d)) > uBmax * 0.97) { o = texture(uS, vUV); return; }
  vec4 v = texture(uB, vUV);
  // the flow's 1.3 mm light in the EHT's false colour, converted to the engine's radiance under the current exposure, so
  // that it reads as that colour scale after the camera's stretch (as the Schwarzschild version did)
  float la = texture(uAd, vec2(0.5)).r, ex = exp(mix(log(clamp(0.012 / exp(la), 1e-6, 4e3)), log(uFixEx), uFixW));
  float x = pow(clamp(v.r * 1e9 / uTref, 0.0, 1.0), uGam);
  vec3 c = pow(afmhot(x), vec3(2.2)); float t = max((c.r + c.g + c.b) / 3.0, 1e-6), Iin = uBeta * sinh(t * asinh(1.0 / uBeta));
  o = vec4(v.gba + c * (Iin / t) / ex * uFlow, 1.0);
}`;
const P_BHT = prog(`#version 300 es
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, FS_BHT,
  ['uRes', 'uJit', 'uTan', 'uCam', 'uR', 'uU', 'uF', 'uE0', 'uE1', 'uE2', 'uE3', 'uNear', 'uBmax', 'uPix', 'uScreen', 'uDisk', 'uVP', 'uS', 'uSky', 'uSS', 'uNS', 'uSkyK',
   'uA', 'uRh', 'uRisco', 'uEisco', 'uLisco', 'uEps', 'uRout', 'uResc', 'uMaxSteps', 'uFlow', 'uN0', 'uT0', 'uBetaP', 'uNu', 'uL', 'uC2n', 'uTurb', 'uTime', 'uSub', 'uSubA', 'uSubB']);
const P_BHC = prog(VS_QUAD, FS_BHC, ['uS', 'uB', 'uAd', 'uCam', 'uR', 'uU', 'uF', 'uTan', 'uBmax', 'uAll', 'uFixEx', 'uFixW', 'uBeta', 'uTref', 'uGam', 'uFlow']);
// the accretion flow's axis: 30 deg from our line of sight, turning clockwise as seen from Earth (the sense of the flares
// GRAVITY followed, and of the young stars' disc): EHT's inclination of 150 deg
const DISK = (() => { const ax = v3.norm(v3.add(v3.sc(SGRA.n, Math.cos(30 * D2R)), v3.sc(SGRA.N, Math.sin(30 * D2R))));
  const e1 = v3.norm(v3.cross(ax, SGRA.E)), e2 = v3.cross(ax, e1); return new Float32Array([...e1, ...e2, ...ax]); })();
const toHole = (w) => [0, 1, 2].map(i => DISK[3 * i] * w[0] + DISK[3 * i + 1] * w[1] + DISK[3 * i + 2] * w[2]);   // world -> hole frame
// the sky seen from the hole: the nuclear cluster's glow (brighter toward the Galactic plane), a statistical field of its
// stars (illustrative) and this file's particles (the clockwise disc, the Arches and Quintuplet, the circumnuclear disc and
// minispiral); in units of the scene's mean radiance, set each frame from the scene itself
const BH_VAO = gl.createVertexArray();                     // an empty vertex array: the default one may have attributes enabled
const BHS = { cube: null, size: MOB ? 256 : 512, tB: null, tT: null, acc: 0, key: '', t: 0, lastNow: 0 };
function buildSkyCube() {
  const N = BHS.size, F = [];
  const dirs = [(u, v) => [1, -v, -u], (u, v) => [-1, -v, u], (u, v) => [u, 1, v], (u, v) => [u, -1, -v], (u, v) => [u, -v, 1], (u, v) => [-u, -v, -1]];
  const faces = dirs.map(() => new Float32Array(N * N * 4));
  for (let f = 0; f < 6; f++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const d = dirs[f](2 * (i + 0.5) / N - 1, 2 * (j + 0.5) / N - 1), l = Math.hypot(...d), z = d[2] / l, k = 4 * (j * N + i);
    const g = 0.55 + 1.6 * Math.exp(-0.5 * (Math.asin(z) / (6 * D2R)) ** 2);          // the plane of the nuclear disc
    faces[f][k] = g; faces[f][k + 1] = g * 0.78; faces[f][k + 2] = g * 0.62; faces[f][k + 3] = 1; }
  const splat = (w, rgb, amp) => { const a = w.map(Math.abs), m = Math.max(...a); let f, u, v;
    if (m === a[0]) { f = w[0] > 0 ? 0 : 1; u = (w[0] > 0 ? -w[2] : w[2]) / a[0]; v = -w[1] / a[0]; }
    else if (m === a[1]) { f = w[1] > 0 ? 2 : 3; u = w[0] / a[1]; v = (w[1] > 0 ? w[2] : -w[2]) / a[1]; }
    else { f = w[2] > 0 ? 4 : 5; u = (w[2] > 0 ? w[0] : -w[0]) / a[2]; v = -w[1] / a[2]; }
    const x = (u + 1) / 2 * N - 0.5, y = (v + 1) / 2 * N - 0.5, x0 = Math.round(x), y0 = Math.round(y);
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const X = x0 + dx, Y = y0 + dy; if (X < 0 || Y < 0 || X >= N || Y >= N) continue;
      const e = amp * Math.exp(-0.5 * ((X - x) ** 2 + (Y - y) ** 2) / 0.45), k = 4 * (Y * N + X); faces[f][k] += e * rgb[0]; faces[f][k + 1] += e * rgb[1]; faces[f][k + 2] += e * rgb[2]; } };
  let seed = 11; const r1 = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  for (let k = 0; k < 9000; k++) { const z = 2 * r1() - 1, ph = 2 * Math.PI * r1(), s = Math.sqrt(1 - z * z), t = r1();
    splat([s * Math.cos(ph), s * Math.sin(ph), z], t < 0.08 ? [0.7, 0.8, 1] : t < 0.55 ? [1, 0.74, 0.5] : [1, 0.6, 0.36], 1.2 * Math.pow(r1(), 7) * 40); }
  if (GC.att) for (let k = SSTARS.length; k < GC.n; k++) { const p = [GC.att[8 * k], GC.att[8 * k + 1], GC.att[8 * k + 2]], L = GC.att[8 * k + 4], type = GC.att[8 * k + 5], dd = Math.hypot(...p);
    if (dd < 1e-9) continue; const T = Math.floor(L);
    const rgb = type === 3 || type === 1 ? [1, 0.45, 0.62] : T > 20000 ? [0.72, 0.82, 1] : [1, 0.72, 0.45];
    splat(p.map(v => v / dd), rgb, type === 3 || type === 1 ? 2.5 : Math.min(60, 1.5e-5 * Math.pow(10, (L % 1) * 12 - 2) / (dd * 1e3) ** 2 + 4)); }
  if (!BHS.cube) BHS.cube = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_CUBE_MAP, BHS.cube);
  for (let f = 0; f < 6; f++) gl.texImage2D(gl.TEXTURE_CUBE_MAP_POSITIVE_X + f, 0, gl.RGBA16F, N, N, 0, gl.RGBA, gl.FLOAT, faces[f]);
  gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_CUBE_MAP, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
}
// the camera's frame near the hole: a static observer in the integration chart (metric eta + f l l, chart spin -a)
function bhTetrad(X, R3, U3, F3) {
  const s = -SGA.a, [x, y, z] = X, w = x * x + y * y + z * z - s * s, sq = Math.sqrt(w * w + 4 * s * s * z * z), r = Math.sqrt(0.5 * (w + sq)), ra = r * r + s * s;
  const l = [1, (r * x + s * y) / ra, (r * y - s * x) / ra, z / r], f = 2 * r ** 3 / (r ** 4 + s * s * z * z), eta = [-1, 1, 1, 1];
  if (f >= 0.98) return null;
  const lower = (v) => { const lv = l[0] * v[0] + l[1] * v[1] + l[2] * v[2] + l[3] * v[3]; return v.map((c, i) => eta[i] * c + f * l[i] * lv); };
  const dot = (u, v) => { const lu = lower(u); return lu[0] * v[0] + lu[1] * v[1] + lu[2] * v[2] + lu[3] * v[3]; };
  const e0 = [1 / Math.sqrt(1 - f), 0, 0, 0], es = [];
  for (const v3_ of [R3, U3, F3]) { let v = [0, ...v3_]; const g0 = dot(v, e0); v = v.map((c, i) => c + g0 * e0[i]);
    for (const e of es) { const g = dot(v, e); v = v.map((c, i) => c - g * e[i]); }
    const n = Math.sqrt(dot(v, v)); es.push(v.map(c => c / n)); }
  return [e0, ...es].map(lower);
}
// the scene's mean radiance before this pass (12 points near the screen's edges, read every 30 frames): the scale of the
// sky map, so that the hole's surroundings have the brightness of the scene the camera came from
const BHSKY = { v: [0, 0, 0], f: -1e9 };
function bhSkyLevel(src) {
  if (state.frame - BHSKY.f < 10 || !HDR) return BHSKY.v;
  const vals = [], px = new Float32Array(4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, src.f);
  for (let k = 0; k < 24; k++) { const a = 2 * Math.PI * k / 24, rr = k % 2 ? 0.30 : 0.44, x = Math.floor((0.5 + rr * Math.cos(a)) * src.w), y = Math.floor((0.5 + rr * Math.sin(a)) * src.h);
    gl.readPixels(x, y, 1, 1, gl.RGBA, gl.FLOAT, px); if (isFinite(px[0]) && px[0] < 6e4) vals.push([px[0], px[1], px[2]]); }
  if (vals.length) { vals.sort((p, q) => p[0] + p[1] + p[2] - q[0] - q[1] - q[2]); BHSKY.v = vals[vals.length >> 1]; }    // the median point
  BHSKY.f = state.frame; return BHSKY.v;
}
postPasses.push((B, VP, src, ad, bl) => {
  const dist = Math.hypot(B.C[0], B.C[1], B.C[2]), dM = dist / RG;
  const focal = H / (2 * Math.tan(cam.fov / 2)), thE = Math.sqrt(4 / Math.max(dM, 1e-6)) * focal;
  if (thE < 1.2) return null;                                        // the bending would not show
  const near = dM < 1500, p0 = proj(VP, [0, 0, 0]);
  if (!near && (!p0 || p0[0] < -0.5 * VW() || p0[0] > 1.5 * VW() || p0[1] < -0.5 * VH() || p0[1] > 1.5 * VH())) return null;
  if (!BHS.cube || (!BHS.gc && GC.ready)) { buildSkyCube(); BHS.gc = GC.ready; }
  const now = performance.now(), dt = BHS.lastNow ? Math.min(0.1, (now - BHS.lastNow) / 1000) : 0; BHS.lastNow = now;
  if (state.playing) BHS.t += dt * 60 / SGA.tg;                       // the flow turns at one minute of Sgr A* time per second
  // a quick picture at a quarter of the resolution while anything changes, then jittered passes at half resolution
  const camM = toHole(B.C.map(v => v / RG)), Rh = toHole(B.R), Uh = toHole(B.U), Fh = toHole(B.F);
  const skyL = bhSkyLevel(src), skyQ = Math.round(10 * Math.log10(1e-6 + skyL[0] + skyL[1] + skyL[2]));
  const key = [camM.map(v => v.toPrecision(7)), Fh.map(v => v.toFixed(5)), Uh.map(v => v.toFixed(5)), W, H, layers.neb, layers.stars, state.year.toFixed(3), BHS.t.toFixed(3), skyQ].join('|');
  if (key !== BHS.key) { BHS.key = key; BHS.acc = 0; }
  const still = BHS.acc > 0 || state.acc >= (TEST ? 1 : 3), sc = TEST ? 0.5 : (still ? (MOB ? 0.4 : 0.5) : 0.25);
  const tw = Math.max(1, Math.round(W * sc)), th = Math.max(1, Math.round(H * sc));
  if (!BHS.tB || BHS.tB.w !== tw || BHS.tB.h !== th) { for (const t of [BHS.tB, BHS.tT]) if (t) { gl.deleteTexture(t.t); gl.deleteFramebuffer(t.f); } BHS.tB = target(tw, th); BHS.tT = target(tw, th); BHS.acc = 0; }
  if (BHS.acc < (TEST ? 1 : 8)) {
    const U = P_BHT.u; gl.useProgram(P_BHT.p);
    const J = [[0, 0], [0.5, 0.5], [-0.5, 0.5], [0.5, -0.5], [-0.5, -0.5], [0.25, -0.1], [-0.2, 0.3], [0.1, -0.4]][BHS.acc];
    gl.uniform2f(U.uRes, tw, th); gl.uniform2f(U.uJit, J[0], J[1]);
    const ty = Math.tan(cam.fov / 2); gl.uniform2f(U.uTan, ty * W / H, ty);
    gl.uniform3fv(U.uCam, camM); gl.uniform3fv(U.uR, Rh); gl.uniform3fv(U.uU, Uh); gl.uniform3fv(U.uF, Fh);
    const T = near ? bhTetrad(camM, Rh, Uh, Fh) : null;
    gl.uniform1f(U.uNear, T ? 1 : 0); if (T) for (const [k, v] of [['uE0', T[0]], ['uE1', T[1]], ['uE2', T[2]], ['uE3', T[3]]]) gl.uniform4fv(U[k], v);
    const bmax = near ? 1e9 : Math.max(300, 6 * Math.sqrt(4 * dM));
    gl.uniform1f(U.uBmax, bmax); gl.uniform1f(U.uPix, 2 * ty / th);
    gl.uniform1f(U.uScreen, near ? sstep(800, 1500, dM) : 1); gl.uniformMatrix3fv(U.uDisk, false, DISK); gl.uniformMatrix4fv(U.uVP, false, VP);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(U.uS, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_CUBE_MAP, BHS.cube); gl.uniform1i(U.uSky, 1);
    // the S-stars: directions from the hole and their K-band brightness (the sky map is scaled in the shader by the scene's
    // mean radiance, measured on the scene before this pass, so the exposure cannot feed back on it)
    const SS = new Float32Array(160); let ns = 0;
    if (layers.stars) SSTARS.forEach((s, k) => { if (ns >= 40) return; const p = sstarPos(s, state.year), d0 = Math.hypot(...p); if (d0 < 1e-12) return;
      SS.set([p[0] / d0, p[1] / d0, p[2] / d0, (s[8] === 'e' ? 1 : -1) * 90 * Math.pow(10, -0.4 * (s[9] - 14))], 4 * ns++); });
    gl.uniform4fv(U.uSS, SS); gl.uniform1i(U.uNS, ns); gl.uniform3fv(U.uSkyK, skyL);
    gl.uniform1f(U.uA, SGA.a); gl.uniform1f(U.uRh, SGA.rh); gl.uniform1f(U.uRisco, SGA.ri); gl.uniform1f(U.uEisco, SGA.E); gl.uniform1f(U.uLisco, SGA.Lz);
    gl.uniform1f(U.uEps, MOB ? 0.03 : 0.022); gl.uniform1f(U.uRout, 60); gl.uniform1f(U.uResc, 400); gl.uniform1i(U.uMaxSteps, 1400);
    gl.uniform1f(U.uFlow, layers.neb ? 1 : 0); gl.uniform1f(U.uN0, SGA.n0); gl.uniform1f(U.uT0, SGA.T0); gl.uniform1f(U.uBetaP, SGA.beta); gl.uniform1f(U.uNu, SGA.nu);
    gl.uniform1f(U.uL, SGA.L); gl.uniform1f(U.uC2n, SGA.C2n); gl.uniform1f(U.uTurb, 0); gl.uniform1f(U.uTime, BHS.t);   // the smooth model the tests check
    gl.uniform1f(U.uSub, 1); gl.uniform1f(U.uSubA, SGA.subA); gl.uniform1f(U.uSubB, SGA.subB);
    gl.bindFramebuffer(gl.FRAMEBUFFER, BHS.tT.f); gl.viewport(0, 0, tw, th); gl.bindVertexArray(BH_VAO); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindFramebuffer(gl.FRAMEBUFFER, BHS.tB.f); gl.useProgram(P_COPY.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, BHS.tT.t); gl.uniform1i(P_COPY.u.uS, 0);
    if (BHS.acc > 0) { gl.enable(gl.BLEND); gl.blendFunc(gl.CONSTANT_ALPHA, gl.ONE_MINUS_CONSTANT_ALPHA); gl.blendColor(0, 0, 0, 1 / (BHS.acc + 1)); }
    quad(); gl.disable(gl.BLEND);
    if (still) BHS.acc++;
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, RT.lens.f); gl.viewport(0, 0, W, H); gl.useProgram(P_BHC.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(P_BHC.u.uS, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, BHS.tB.t); gl.uniform1i(P_BHC.u.uB, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, ad.t); gl.uniform1i(P_BHC.u.uAd, 2);
  gl.uniform3fv(P_BHC.u.uCam, camM); gl.uniform3fv(P_BHC.u.uR, Rh); gl.uniform3fv(P_BHC.u.uU, Uh); gl.uniform3fv(P_BHC.u.uF, Fh);
  gl.uniform2f(P_BHC.u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2));
  gl.uniform1f(P_BHC.u.uBmax, near ? 1e9 : Math.max(300, 6 * Math.sqrt(4 * dM))); gl.uniform1f(P_BHC.u.uAll, near ? 1 : 0);
  gl.uniform1f(P_BHC.u.uFixEx, 0.033); gl.uniform1f(P_BHC.u.uFixW, fixW(B)); gl.uniform1f(P_BHC.u.uBeta, toneBeta());
  gl.uniform1f(P_BHC.u.uTref, 7e10); gl.uniform1f(P_BHC.u.uGam, 0.62); gl.uniform1f(P_BHC.u.uFlow, layers.neb ? 1 : 0);
  quad();
  return RT.lens;
});
labelSources.push((VP, req, on) => {
  if (!GC.ready) return;
  const d = Math.hypot(...cam.T);
  if (cam.D < 0.03 && d < 0.01) {
    req.push(['arches', [proj(VP, [-R0 * Math.tan(0.1217 * D2R), 0, R0 * Math.tan(0.0188 * D2R)])], 'Arches cluster', '2.5 Myr old · 2×10⁴ M☉', 'pt', on && cam.D > 0.004]);
    req.push(['quint', [proj(VP, [-R0 * Math.tan(0.1604 * D2R), 0, R0 * Math.tan(-0.0591 * D2R)])], 'Quintuplet cluster', '4 Myr old', 'pt', on && cam.D > 0.004]);
    req.push(['cnd', [proj(VP, v3.sc(SGRA.N, 3e-3))], 'Circumnuclear disc', 'a ring of molecular gas 1.5–4 pc out', 'pt', on && cam.D > 2e-3 && cam.D < 0.012]);
    req.push(['mini', [proj(VP, v3.sc(SGRA.N, 1.2e-3))], 'Minispiral (Sgr A West)', 'ionised gas falling toward the hole', 'pt', on && cam.D > 6e-4 && cam.D < 6e-3]);
  }
  if (cam.D < 2e-4 && d < 1e-3) SSTARS.forEach((s, k) => { if (k < 14 || s[0] === 'S2') req.push(['ss' + s[0], [proj(VP, sstarPos(s, state.year))], s[0], s[0] === 'S2' ? `16.05-year orbit · pericentre 120 AU, 7,700 km/s` : '', 'pt', on && (s[0] === 'S2' || cam.D < 4e-5)]); });
  if (cam.D < 2e-6) req.push(['shadow', [proj(VP, v3.sc(B0x(), 6 * RG))], 'The shadow of Sgr A*', 'photon ring 52 µas across from Earth (EHT 2022)', 'pt', on]);
});
const B0x = () => basis().R;
// the S-stars' orbits, drawn when you are among them
let sOrbSvg = null;
labelSources.push((VP, req, on) => {
  const show = on && GC.ready && cam.D < 2e-4 && cam.D > 5e-8 && Math.hypot(...cam.T) < 1e-3;
  if (!show) { if (sOrbSvg) sOrbSvg.style.display = 'none'; return; }
  if (!sOrbSvg) { sOrbSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sOrbSvg.setAttribute('style', 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'); LBL.appendChild(sOrbSvg); }
  sOrbSvg.style.display = ''; let html = '';
  SSTARS.forEach((s, k) => { if (s[1] > 1.6) return; let d = '', pen = false;
    for (let j = 0; j <= 120; j++) { const q = proj(VP, sstarPos(s, s[6] + s[7] * j / 120)); if (!q) { pen = false; continue; } d += (pen ? 'L' : 'M') + q[0].toFixed(1) + ' ' + q[1].toFixed(1); pen = true; }
    html += `<path d="${d}" fill="none" stroke="${s[0] === 'S2' ? 'rgba(255,179,107,.8)' : 'rgba(170,200,255,.28)'}" stroke-width="${s[0] === 'S2' ? 1.3 : 0.8}"/>`; });
  sOrbSvg.innerHTML = html;
});
VIEWS.push({ name: 'The Galactic centre', sub: 'the central molecular zone, 600 pc across', T: [0, 0, 0], D: 0.55, yaw: 0.2, pitch: 0.45, dur: 3 },
  { name: 'The nuclear star cluster', sub: '25 million suns within 10 pc, the circumnuclear disc', T: [0, 0, 0], D: 0.012, yaw: 0.3, pitch: 0.35, dur: 3 },
  { name: 'The S-stars round Sgr A*', sub: 'the orbits the VLT measured; S2 goes round in 16 years', T: [0, 0, 0], D: 2.2e-5, yaw: 0.0, pitch: 0.05, dur: 3.5 },
  { name: 'Sgr A*, the black hole', sub: 'ray-traced: its shadow, photon ring and accretion flow (EHT, 1.3 mm)', T: [0, 0, 0], D: 6e-9, yaw: 0.0, pitch: 0.02, dur: 4 });
