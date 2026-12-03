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
// ---- Sgr A*: a full-screen pass over the composited scene. Each pixel's ray is traced through the Schwarzschild metric
// (null geodesics in the form x'' = -3 h^2 x / r^5, h = |x x x'|, units of GM/c^2: the Binet equation u'' + u = 3u^2): rays that fall below r = 2 are the
// shadow; the others pick up the 1.3 mm light of a hot, geometrically thick accretion flow (emissivity ~ r^-2.5, Keplerian
// orbits, Doppler-boosted and gravitationally redshifted, g^3) and leave in a bent direction, where they see the scene
const FS_BH = `#version 300 es
precision highp float; precision highp sampler3D;
in vec2 vUV; out vec4 o;
uniform sampler2D uS, uBl, uAd; uniform sampler3D uNoise;
uniform vec3 uCamM, uR, uU, uF; uniform vec2 uTan; uniform mat4 uVP; uniform mat3 uDisk; uniform float uBmax, uFixEx, uFixW, uFlow, uTm, uDist, uBeta;
vec3 afmhot(float x) { return clamp(vec3(2.0 * x, 2.0 * x - 0.5, 2.0 * x - 1.0), 0.0, 1.0); }
void main() {
  vec2 n = vUV * 2.0 - 1.0;
  vec3 d = normalize(uF + n.x * uTan.x * uR + n.y * uTan.y * uU);
  vec3 x = uCamM, v = d;
  float b = length(cross(x, d));
  if (b > uBmax || (dot(x, d) > 0.0 && length(x) > 60.0)) { o = texture(uS, vUV); return; }
  // start the integration where the ray comes within Rin = max(80, 3b) M (straight before that: the bending outside Rin is
  // added after the loop, to first order in M; check P2-BH-RAY, task W4-04)
  float r = length(x), r0 = r, Rin = max(80.0, 3.0 * b);
  if (r > Rin) { float tc = -dot(x, d), s = sqrt(max(Rin * Rin - b * b, 0.0)); x += d * max(tc - s, 0.0); r = length(x); }
  vec3 hv = cross(x, v); float h2 = dot(hv, hv);
  float I = 0.0; bool cap = false;
  for (int i = 0; i < 360; i++) {
    r = length(x);
    if (r < 2.0) { cap = true; break; }
    if (r > Rin + 2.0 && dot(x, v) > 0.0) break;
    float dl = r > 40.0 ? 0.06 * r : clamp(0.06 * r, 0.015, 2.5);
    vec3 a = -3.0 * h2 * x / pow(r, 5.0);
    v += a * (0.5 * dl); x += v * dl; r = length(x);
    a = -3.0 * h2 * x / pow(r, 5.0); v += a * (0.5 * dl);
    if (uFlow > 0.0 && r < 40.0) {
      vec3 q = transpose(uDisk) * x; float rc = length(q.xy), H = 0.3 * rc + 0.3;
      float j = pow(max(r, 2.0), -3.6) * exp(-0.5 * q.z * q.z / (H * H)) * smoothstep(1.95, 2.4, r);
      // turbulence carried round at the Keplerian rate: the bright knots the EHT saw come and go within hours
      float om = pow(max(rc, 2.0), -1.5), ph = om * uTm;
      vec2 rq = vec2(q.x * cos(ph) + q.y * sin(ph), -q.x * sin(ph) + q.y * cos(ph));
      float nz = texture(uNoise, vec3(rq * 0.11, q.z * 0.2 + 0.37)).r * 1.2 + texture(uNoise, vec3(rq * 0.31, q.z * 0.5)).g * 0.6;
      j *= 0.25 + nz * nz * 1.6;
      vec3 vel = uDisk * (normalize(vec3(-q.y, q.x, 0.0) + 1e-6) * min(0.62, inversesqrt(max(rc, 1.5))));
      float g = sqrt(max(1.0 - 2.0 / r, 0.0)) / (inversesqrt(max(1.0 - dot(vel, vel), 1e-3)) * (1.0 + dot(vel, normalize(v))));
      I += g * g * g * j * dl;
    }
  }
  if (!cap) {                   // the bending on the straight parts outside the integrated region, to first order in M:
    // beyond radius R the ray still turns by (2 - 3c + c^3)/b, c = sqrt(1 - b^2/R^2), in these (Schwarzschild) coordinates
    // (from the first-order orbit u = sin(phi)/b + (1 + cos^2 phi)/b^2; checked numerically in P2-BH-RAY)
    float rx = length(x), bb = max(b, 1e-3);
    float cO = sqrt(max(1.0 - bb * bb / (rx * rx), 0.0)), cR = sqrt(max(1.0 - bb * bb / (Rin * Rin), 0.0)), c0 = sqrt(max(1.0 - bb * bb / (r0 * r0), 0.0));
    float dOut = (2.0 - 3.0 * cO + cO * cO * cO) / bb;
    float dIn = r0 > Rin ? (3.0 * (c0 - cR) - (c0 * c0 * c0 - cR * cR * cR)) / bb : 0.0;
    vec3 vn = normalize(v), w = -x + dot(x, vn) * vn; float wl = length(w);
    if (wl > 1e-6) { float da = dOut + dIn; v = length(v) * (cos(da) * vn + sin(da) * w / wl); }
  }
  vec3 bg = vec3(0.0);
  if (!cap) {                   // where the bent ray leaves for: the scene far away in that direction, as drawn
    vec4 c = uVP * vec4(normalize(v) * uDist * 1e4, 0.0) + uVP * vec4(0.0, 0.0, 0.0, 1.0);
    vec2 uv = c.xy / c.w * 0.5 + 0.5;
    if (c.w > 0.0 && uv.x >= 0.0 && uv.y >= 0.0 && uv.x <= 1.0 && uv.y <= 1.0) bg = texture(uS, uv).rgb;
    else {                      // a direction off the screen: the sky's average glow, and stars drawn from a hash of the direction
      vec3 dn = normalize(v), ad = abs(dn); vec2 f = ad.x > ad.y && ad.x > ad.z ? dn.yz / ad.x : ad.y > ad.z ? dn.xz / ad.y : dn.xy / ad.z;
      vec2 cell = floor(f * 160.0), fr = fract(f * 160.0) - 0.5; float hs = fract(sin(dot(cell + sign(dn.xy) * 17.0 + sign(dn.z) * 31.0, vec2(12.9898, 78.233))) * 43758.5453);
      vec2 off = vec2(fract(hs * 7.31), fract(hs * 3.17)) - 0.5;
      float st = hs > 0.82 ? exp(-dot(fr - off * 0.6, fr - off * 0.6) * 260.0) * pow((hs - 0.82) / 0.18, 3.0) * 6.0 : 0.0;
      vec3 avg = vec3(0.0);       // the sky's average, from the edges of the unbent picture (the hole sits near the middle)
      for (int k = 0; k < 12; k++) { float a = 6.2831853 * float(k) / 12.0; avg += texture(uS, 0.5 + 0.46 * vec2(cos(a), sin(a))).rgb; }
      avg /= 12.0;
      bg = avg * (0.9 + 14.0 * st);
    }
  }
  // the flow's light in the false colour of the EHT images, set against the camera's current exposure so it reads the same at any
  float la = texture(uAd, vec2(0.5)).r, ex = exp(mix(log(clamp(0.012 / exp(la), 1e-6, 4e3)), log(uFixEx), uFixW));
  // (the camera's stretch is undone here, so that the colours come out as the EHT's colour scale)
  vec3 c = pow(afmhot(I * 32.0), vec3(2.2)); float t = max((c.r + c.g + c.b) / 3.0, 1e-6), Iin = uBeta * sinh(t * asinh(1.0 / uBeta));
  o = vec4(bg + c * (Iin / t) / ex * uFlow, 1.0);
}`;
const P_BH = prog(VS_QUAD, FS_BH, ['uS', 'uBl', 'uAd', 'uNoise', 'uCamM', 'uR', 'uU', 'uF', 'uTan', 'uVP', 'uDisk', 'uBmax', 'uFixEx', 'uFixW', 'uFlow', 'uTm', 'uDist', 'uBeta']);
// the accretion flow's axis: 30 deg from our line of sight (the EHT favours a low inclination), turning clockwise as seen from
// Earth (the sense of the flares GRAVITY followed in 2018, and of the young stars' disc)
const DISK = (() => { const ax = v3.norm(v3.add(v3.sc(SGRA.n, Math.cos(30 * D2R)), v3.sc(SGRA.N, Math.sin(30 * D2R))));
  const e1 = v3.norm(v3.cross(ax, SGRA.E)), e2 = v3.cross(ax, e1); return new Float32Array([...e1, ...e2, ...ax]); })();
postPasses.push((B, VP, src, ad, bl) => {
  const dist = Math.hypot(B.C[0], B.C[1], B.C[2]), dM = dist / RG;
  const focal = H / (2 * Math.tan(cam.fov / 2)), thE = Math.sqrt(4 / Math.max(dM, 1e-6)) * focal;
  if (thE < 1.2) return null;                                        // the bending would not show
  const p = proj(VP, [0, 0, 0]); if (!p) return null;
  if (p[0] < -0.5 * VW() || p[0] > 1.5 * VW() || p[1] < -0.5 * VH() || p[1] > 1.5 * VH()) return null;
  gl.bindFramebuffer(gl.FRAMEBUFFER, RT.lens.f); gl.viewport(0, 0, W, H); gl.useProgram(P_BH.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src.t); gl.uniform1i(P_BH.u.uS, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, bl.t); gl.uniform1i(P_BH.u.uBl, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, ad.t); gl.uniform1i(P_BH.u.uAd, 2);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_3D, noiseTex); gl.uniform1i(P_BH.u.uNoise, 3);
  gl.uniform3f(P_BH.u.uCamM, B.C[0] / RG, B.C[1] / RG, B.C[2] / RG); gl.uniform3fv(P_BH.u.uR, B.R); gl.uniform3fv(P_BH.u.uU, B.U); gl.uniform3fv(P_BH.u.uF, B.F);
  gl.uniform2f(P_BH.u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2)); gl.uniformMatrix4fv(P_BH.u.uVP, false, VP); gl.uniformMatrix3fv(P_BH.u.uDisk, false, DISK);
  // rays passing farther than this impact parameter are bent by less than a pixel: copied as they are
  gl.uniform1f(P_BH.u.uBmax, Math.max(12, Math.min(dM, 8 * focal)));          // (a ray at impact parameter b is bent by 4/b radians)
  gl.uniform1f(P_BH.u.uFixEx, 0.033); gl.uniform1f(P_BH.u.uFixW, fixW(B)); gl.uniform1f(P_BH.u.uFlow, layers.neb ? 1 : 0);
  gl.uniform1f(P_BH.u.uTm, (performance.now() / 1000) * 120.0); gl.uniform1f(P_BH.u.uDist, dist); gl.uniform1f(P_BH.u.uBeta, toneBeta());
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
