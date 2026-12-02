// ---------------------------------------------------------------- beyond the disc: the Magellanic Clouds, the Sagittarius dwarf
// and its stream, the globular clusters and the dwarf galaxies, where they are measured to be. Each is a cloud of particles
// (from afar a soft glow, the light of many stars); when you come close to one, the stars nearest the focus are drawn one
// by one from its own density law, as for the disc.
// ICRS -> Galactic (Hipparcos; the rows of A_G^T in ESA 1997, Vol. 1, Sect. 1.5.3), then this frame
const AG = [[-0.0548755604, -0.8734370902, -0.4838350155], [0.4941094279, -0.4448296300, 0.7469822445], [-0.8676661490, -0.1980763734, 0.4559837762]];
const eqVec = (ra, dec) => { const a = ra * D2R, d = dec * D2R; return [Math.cos(d) * Math.cos(a), Math.cos(d) * Math.sin(a), Math.sin(d)]; };
const icrs2disp = (v) => { const g = AG.map(r => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]); return [-g[1], g[0], g[2]]; };
const SUNP = [0, -R0, ZSUN];
const eqPos = (ra, dec, d) => { const u = icrs2disp(eqVec(ra, dec)); return [SUNP[0] + d * u[0], SUNP[1] + d * u[1], SUNP[2] + d * u[2]]; };
function tangentAt(ra, dec) {          // the line of sight and the directions east and north on the sky, in this frame
  const a = ra * D2R, d = dec * D2R;
  return { n: icrs2disp(eqVec(ra, dec)), E: icrs2disp([-Math.sin(a), Math.cos(a), 0]), N: icrs2disp([-Math.sin(d) * Math.cos(a), -Math.sin(d) * Math.sin(a), Math.cos(d)]) };
}
const v3 = { add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sc: (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; } };
const Lsun = (MV) => Math.pow(10, -0.4 * (MV - 4.83));
const SATS = { list: [], vao: null, n: 0, nHII: 0, ready: false };
// a disc galaxy's frame from its centre (RA, Dec), the position angle of its line of nodes and its inclination (van der Marel
// 2001): u along the nodes, v in the disc plane tilted by i (its near side at PA Theta - 90 deg), w the disc's normal
function discFrame(ra, dec, PA, inc) {
  const T = tangentAt(ra, dec), th = PA * D2R, i = inc * D2R;
  const u = v3.add(v3.sc(T.E, Math.sin(th)), v3.sc(T.N, Math.cos(th)));
  const wsky = v3.add(v3.sc(T.E, Math.cos(th)), v3.sc(T.N, -Math.sin(th)));
  const v = v3.norm(v3.add(v3.sc(wsky, Math.cos(i)), v3.sc(T.n, Math.sin(i))));
  return { u, v, w: v3.norm(v3.cross(u, v)), T };
}
async function buildSats() {
  const cat = await fetch(DATA + 'mw_sats.json').then(r => r.json());
  const A = []; let nh = 0;
  const put = (p, size, T, L, type) => { A.push(p[0], p[1], p[2], size, Math.round(T) + Math.min(0.999, Math.max(0, (Math.log10(Math.max(L, 1e-3)) + 2) / 12)), type, 0, 0); };
  const S = (k) => Math.max(40, Math.round(k * Math.max(QUAL, 0.25)));
  // ---- the Large Magellanic Cloud: an inclined exponential disc (R_d 1.5 kpc), its off-centre bar, the northern arm, young
  // stars and HII regions (30 Doradus the largest), at 49.6 kpc (Pietrzynski et al. 2019); i = 26.2 deg, PA of the line of
  // nodes 154.5 deg (van der Marel & Kallivayalil 2014); M_V = -18.1
  {
    const ra = 80.894, dec = -69.756, d = 49.59, F = discFrame(ra, dec, 154.5, 26.2), C = eqPos(ra, dec, d), L = Lsun(-18.08);
    const at = (x, y, z) => v3.add(C, v3.add(v3.add(v3.sc(F.u, x), v3.sc(F.v, y)), v3.sc(F.w, z)));
    const sky = (r2, d2) => { const T = F.T, dx = (r2 - ra) * Math.cos(dec * D2R) * D2R * d, dy = (d2 - dec) * D2R * d;    // a sky position -> the disc plane
      const P = v3.add(v3.sc(T.E, dx), v3.sc(T.N, dy)); return [v3.dot(P, F.u), v3.dot(P, F.v) / Math.cos(26.2 * D2R)]; };
    const N = S(110000), bar = sky(80.0, -69.6), barPA = (122 - 154.5) * D2R;
    for (let i = 0; i < N; i++) {
      const u = rnd(); let x, y, z, T, Lw, size = 0.12;
      if (u < 0.72) { const R = -1.5 * Math.log(rnd() * rnd()), a = 2 * Math.PI * rnd(); if (R > 9) { i--; continue; } x = R * Math.cos(a); y = R * Math.sin(a); z = 0.35 * gauss(); T = 4300 + 1500 * rnd(); Lw = 1; }
      else if (u < 0.88) { const s = 1.6 * gauss(), t = 0.42 * gauss(); x = bar[0] + s * Math.cos(barPA) - t * Math.sin(barPA); y = bar[1] + s * Math.sin(barPA) + t * Math.cos(barPA); z = 0.3 * gauss(); T = 4800 + 1800 * rnd(); Lw = 2.4; }
      else {                       // young: along the bar and the northern arm (a log spiral from the bar's west end)
        if (rnd() < 0.45) { const s = 1.8 * gauss(), t = 0.3 * gauss(); x = bar[0] + s * Math.cos(barPA) - t * Math.sin(barPA); y = bar[1] + s * Math.sin(barPA) + t * Math.cos(barPA); }
        else { const ph = 2.4 * rnd(), R = 1.6 * Math.exp(0.35 * ph), a = -0.6 + ph; x = R * Math.cos(a) + 0.25 * gauss(); y = R * Math.sin(a) + 0.25 * gauss(); }
        z = 0.12 * gauss(); T = 9000 + 18000 * rnd() * rnd(); Lw = 0.7; size = 0.06;
      }
      put(at(x, y, z), size, T, L / N * Lw * Math.exp(0.8 * gauss() - 0.32), 0);
    }
    // HII regions: 30 Doradus (the Tarantula, ~200 pc), N11, N44, N59, N70, N79, N105, N113, N119, N120, N144, N158, N160, N180, N206
    const HII = [[84.676, -69.101, 0.10, 60], [74.25, -66.43, 0.05, 8], [80.63, -67.93, 0.04, 5], [83.40, -67.60, 0.03, 3], [85.83, -67.00, 0.03, 3], [72.30, -69.36, 0.03, 3],
      [77.40, -68.95, 0.02, 2], [78.40, -69.37, 0.02, 2], [79.30, -69.75, 0.02, 2], [79.62, -69.65, 0.02, 2], [81.45, -69.25, 0.025, 2], [84.10, -69.75, 0.03, 4], [84.95, -69.65, 0.03, 4], [86.72, -70.40, 0.02, 2], [82.50, -71.10, 0.03, 3]];
    for (const [r2, d2, rad, w] of HII) { const s = sky(r2, d2); for (let k = 0; k < 6; k++) { put(at(s[0] + rad * 0.5 * gauss(), s[1] + rad * 0.5 * gauss(), 0.03 * gauss()), rad * (0.6 + 0.5 * rnd()), 6000, L * 0.004 * w / 6, 1); nh++; } }
    SATS.list.push({ key: 'lmc', name: 'Large Magellanic Cloud', sub: '50 kpc · 2.7 billion M☉ of stars', C, r: 9, type: 1, F, Rd: 1.5, h: 0.35, rho0: 2.7e9 / (4 * Math.PI * 1.5e3 * 1.5e3 * 350), pri: 9 });
  }
  // ---- the Small Magellanic Cloud: an irregular, elongated along our line of sight (depth ~10 kpc in its north-east;
  // Subramanian & Subramaniam 2012, Ripepi et al. 2017), its young bar and the Wing toward the LMC; 62.4 kpc (Graczyk 2020)
  {
    const ra = 13.187, dec = -72.829, d = 62.44, T = tangentAt(ra, dec), C = eqPos(ra, dec, d), L = Lsun(-16.79);
    const lng = v3.norm(v3.add(v3.sc(T.n, 0.92), v3.add(v3.sc(T.E, 0.3), v3.sc(T.N, 0.25))));        // the long axis: mostly along the line of sight, toward the NE
    const sec = v3.norm(v3.cross(lng, T.N)), thr = v3.norm(v3.cross(lng, sec));
    const N = S(36000), barDir = v3.norm(v3.add(v3.sc(T.E, Math.sin(45 * D2R)), v3.sc(T.N, Math.cos(45 * D2R))));
    for (let i = 0; i < N; i++) {
      const u = rnd(); let p, Tm, Lw = 1, size = 0.12;
      if (u < 0.78) { p = v3.add(C, v3.add(v3.add(v3.sc(lng, 2.6 * gauss()), v3.sc(sec, 0.95 * gauss())), v3.sc(thr, 0.8 * gauss()))); Tm = 4600 + 1500 * rnd(); }
      else if (u < 0.92) { p = v3.add(C, v3.add(v3.add(v3.sc(barDir, 1.3 * gauss()), v3.sc(sec, 0.3 * gauss())), v3.sc(T.n, 0.8 * gauss()))); Tm = 9000 + 16000 * rnd() * rnd(); Lw = 1.5; size = 0.06; }
      else { const s = 1.5 + 2.5 * rnd(); p = v3.add(C, v3.add(v3.add(v3.sc(T.E, s * 0.95), v3.sc(T.N, 0.4 * gauss() - 0.3)), v3.sc(T.n, 0.6 * gauss()))); Tm = 9000 + 15000 * rnd() * rnd(); Lw = 1.3; size = 0.06; }
      put(p, size, Tm, L / N * Lw * Math.exp(0.8 * gauss() - 0.32), 0);
    }
    for (const [r2, d2, rad] of [[14.77, -72.18, 0.04], [11.92, -73.08, 0.03], [13.62, -72.70, 0.03], [16.30, -72.50, 0.025]]) {        // N66 (NGC 346), N19, N76, N83
      const P = eqPos(r2, d2, d); for (let k = 0; k < 4; k++) { put(v3.add(P, [rad * 0.5 * gauss(), rad * 0.5 * gauss(), rad * 0.5 * gauss()]), rad, 6000, L * 0.004 / 4, 1); nh++; } }
    SATS.list.push({ key: 'smc', name: 'Small Magellanic Cloud', sub: '62 kpc · 0.3 billion M☉ of stars', C, r: 6, type: 2, ax: [2.6, 0.95, 0.8], M: [lng, sec, thr], rho0: 3e8 / (Math.pow(2 * Math.PI, 1.5) * 2600 * 950 * 800), pri: 8 });
    // the Magellanic Bridge: young stars strung from the SMC's Wing to the LMC (Harris 2007; Belokurov et al. 2017)
    const B0 = eqPos(31.0, -73.5, 58), B1 = eqPos(62.0, -72.5, 51), NB = S(5000);
    for (let i = 0; i < NB; i++) { const t = rnd(), p = v3.add(v3.add(v3.sc(B0, 1 - t), v3.sc(B1, t)), [0.5 * gauss(), 0.5 * gauss(), 0.5 * gauss()]); put(p, 0.05, 9000 + 14000 * rnd() * rnd(), Lsun(-14.5) / NB * Math.exp(gauss() - 0.5), 0); }
  }
  // ---- the Sagittarius dwarf: its body (M54 at its heart, 26.3 kpc) and its tidal stream, traced by an orbit integrated in
  // this model's potential from its measured motion (Vasiliev & Belokurov 2020: v_los 142.6 km/s, proper motion -2.692,
  // -1.359 mas/yr); debris leads the dwarf on the inside of its orbit and trails it on the outside
  {
    const ra = 283.764, dec = -30.480, d = 26.3, T = tangentAt(ra, dec), C = eqPos(ra, dec, d);
    const k = 4.74047, vt = [k * d * -2.692, k * d * -1.359];
    const vh = v3.add(v3.add(v3.sc(T.n, 142.6), v3.sc(T.E, vt[0])), v3.sc(T.N, vt[1]));
    const vs = [-(fq(R0).vc + USUN[1]), USUN[0], USUN[2]];             // the Sun's velocity in this frame (x is toward l = 270 deg)
    const V0 = v3.add(vh, vs);
    // the potential: spherical, from this model's circular speed out to 30 kpc and its NFW halo beyond (refit, decision D2)
    const G = 4.30091e-6, vc30 = fq(29.9).vc, M30 = vc30 * vc30 * 29.9 / G;
    const HH = MODEL.params.halo, Mh = (r) => { const x = r / HH.rh; return 4 * Math.PI * HH.rho0 * HH.rh ** 3 * (Math.log(1 + x) - x / (1 + x)); };
    const acc = (p) => { const r = Math.hypot(p[0], p[1], p[2]), M = r < 29.9 ? fq(r).vc ** 2 * r / G : M30 - Mh(29.9) + Mh(r); return v3.sc(p, -G * M / (r * r * r)); };
    const KMS = 1.0227e-3;                                             // km/s -> kpc/Myr
    const orbit2 = (dir) => { const pts = [C.slice()]; let p = C.slice(), v = v3.sc(V0, dir * KMS); const h = 1, ka = KMS * KMS;
      for (let s = 0; s < 1800; s++) { v = v3.add(v, v3.sc(acc(p), h / 2 * ka)); p = v3.add(p, v3.sc(v, h)); v = v3.add(v, v3.sc(acc(p), h / 2 * ka)); pts.push(p.slice()); }
      return pts; };
    const fut = orbit2(1), past = orbit2(-1);
    SATS.sgrOrbit = { fut, past }; window.__sgr = SATS.sgrOrbit;
    const L = Lsun(-13.5), N = S(9000), NS = S(26000);
    const along = v3.norm(V0), r1 = v3.norm(v3.cross(along, C)), r2 = v3.norm(v3.cross(along, r1));
    for (let i = 0; i < N; i++) { const p = v3.add(C, v3.add(v3.add(v3.sc(along, 1.6 * gauss()), v3.sc(r1, 0.55 * gauss())), v3.sc(r2, 0.55 * gauss()))); put(p, 0.08, 4500 + 1300 * rnd(), L / N * Math.exp(0.8 * gauss() - 0.32), 0); }
    for (let i = 0; i < NS; i++) {
      const lead = rnd() < 0.5, tau = Math.min(1790, 40 + 650 * -Math.log(1 - 0.999 * rnd())), arr = lead ? fut : past, q = arr[Math.floor(tau)];
      const r = Math.hypot(q[0], q[1], q[2]), off = (lead ? -1 : 1) * (0.05 + 0.04 * tau / 100) * r * 0.12, w = 0.6 + 0.0015 * tau;
      const p = v3.add(q, v3.add(v3.sc(v3.norm(q), off), [w * gauss(), w * gauss(), w * gauss()]));
      put(p, 0.35, 4300 + 1500 * rnd(), L * 5.0 / NS * Math.exp(0.8 * gauss() - 0.32), 0);     // (shown 4 times brighter than it is)
    }
    SATS.list.push({ key: 'sgr', name: 'Sagittarius dwarf galaxy', sub: '26 kpc · being torn apart by the Milky Way', C, r: 5, type: 2, ax: [1.6, 0.55, 0.55], M: [along, r1, r2], rho0: 1e8 / (Math.pow(2 * Math.PI, 1.5) * 1600 * 550 * 550), pri: 7 });
  }
  // ---- the dwarf galaxies (Plummer spheres with their measured half-light radius, ellipticity and orientation) and the
  // globular clusters (King-like balls of stars), from the Local Volume Database (Pace 2024)
  for (const [name, ra, dec, d, MV, rh, ell, PA, key] of cat.dw) {
    if (key === 'lmc' || key === 'smc' || key === 'sagittarius_1') continue;
    const C = eqPos(ra, dec, d), T = tangentAt(ra, dec), L = Lsun(MV), a = rh / 1000, th = PA * D2R;
    const maj = v3.add(v3.sc(T.E, Math.sin(th)), v3.sc(T.N, Math.cos(th))), mnr = v3.add(v3.sc(T.E, Math.cos(th)), v3.sc(T.N, -Math.sin(th))), q = 1 - ell;
    const n = Math.max(12, Math.min(1500, Math.round(30 * Math.sqrt(L / 1e4)))) * (QUAL < 0.5 ? 0.5 : 1);
    for (let i = 0; i < n; i++) {
      const r = a / Math.sqrt(Math.pow(rnd(), -2 / 3) - 1) * 0.77, ct = 2 * rnd() - 1, ph = 2 * Math.PI * rnd(), st = Math.sqrt(1 - ct * ct);
      if (r > 8 * a) { i--; continue; }
      const p = v3.add(C, v3.add(v3.add(v3.sc(maj, r * st * Math.cos(ph)), v3.sc(mnr, r * st * Math.sin(ph) * q)), v3.sc(T.n, r * ct)));
      put(p, a * 0.25, 4400 + 1200 * rnd(), L / n * Math.exp(0.6 * gauss() - 0.18), 0);
    }
    SATS.list.push({ key, name, sub: `${d < 100 ? d.toFixed(0) : Math.round(d)} kpc · M_V ${MV.toFixed(1)}`, C, r: Math.max(0.2, 6 * a), type: 3, a, rho0: 0.4 * L * 2 / (4 / 3 * Math.PI * Math.pow(rh * 1.3, 3)), pri: MV < -9 ? 5 : MV < -6 ? 3 : 1, MV });
  }
  const GCN = { 'NGC 5139': 'ω Centauri', 'NGC 104': '47 Tucanae', 'NGC 6715': 'M54', 'NGC 6205': 'M13', 'NGC 6656': 'M22', 'NGC 6121': 'M4', 'NGC 7078': 'M15', 'NGC 5272': 'M3', 'NGC 5904': 'M5', 'NGC 6838': 'M71', 'NGC 6341': 'M92', 'NGC 6254': 'M10', 'NGC 6218': 'M12', 'NGC 7089': 'M2', 'NGC 6266': 'M62', 'NGC 6273': 'M19', 'NGC 6093': 'M80', 'NGC 1904': 'M79', 'NGC 4590': 'M68', 'NGC 5024': 'M53', 'NGC 6809': 'M55', 'NGC 6626': 'M28', 'NGC 6637': 'M69', 'NGC 6681': 'M70', 'NGC 6779': 'M56', 'NGC 6864': 'M75', 'NGC 7099': 'M30', 'NGC 6171': 'M107', 'NGC 6333': 'M9', 'NGC 6402': 'M14', 'NGC 4147': '' };
  for (const [name, ra, dec, d, MV, rh] of cat.gc) {
    const C = eqPos(ra, dec, d), L = Lsun(MV), a = rh / 1000, n = Math.max(8, Math.min(220, Math.round(14 * Math.sqrt(L / 1e4))));
    put(C, a * 0.8, 5200, L * 0.35, 2);                                                    // the unresolved core (type 2: gives way to the stars up close)
    for (let i = 0; i < n; i++) {
      const r = a / Math.sqrt(Math.pow(rnd(), -2 / 3) - 1) * 0.77, ct = 2 * rnd() - 1, ph = 2 * Math.PI * rnd(), st = Math.sqrt(1 - ct * ct);
      if (r > 12 * a) { i--; continue; }
      put([C[0] + r * st * Math.cos(ph), C[1] + r * st * Math.sin(ph), C[2] + r * ct], 0.0, 4100 + 1600 * rnd() + (rnd() < 0.12 ? 3500 : 0), L * 0.3 / n * Math.exp(0.7 * gauss() - 0.25), 2);
    }
    const nm = GCN[name] ? `${GCN[name]} (${name})` : name;
    SATS.list.push({ key: 'gc:' + name, name: nm, sub: `globular cluster · ${d.toFixed(1)} kpc · M_V ${MV.toFixed(1)}`, C, r: Math.max(0.01, 10 * a), type: 4, a, rho0: L * 1.8 / (4 / 3 * Math.PI * Math.pow(rh, 3)) * 0.6, pri: MV < -9 ? 4 : MV < -8 ? 2 : 0, MV, gc: true });
  }
  const F32 = new Float32Array(A);
  SATS.n = F32.length / 8; SATS.nHII = nh;
  SATS.vao = gl.createVertexArray(); gl.bindVertexArray(SATS.vao);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, F32, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 32, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16);
  gl.bindVertexArray(null);
  SATS.ready = true;
}
const VS_SAT = `#version 300 es
${COMMON}
${LOS}
layout(location = 0) in vec4 a0; layout(location = 1) in vec4 a1;
uniform mat4 uVP; uniform vec3 uCam; uniform float uPxSr, uFocal, uGain, uLosN, uNeb, uNearK, uGcR;
out vec3 vC; out float vSig; flat out float vNeb;
void main() {
  vec3 p = a0.xyz; float size = a0.w, Te = floor(a1.x), L = pow(10.0, fract(a1.x) * 12.0 - 2.0); bool hii = a1.y > 0.5 && a1.y < 1.5, gcp = a1.y > 1.5;
  vec3 dv = p - uCam; float dk = length(dv), dpc = dk * 1000.0;
  vec4 cp = uVP * vec4(p, 1.0);
  // each particle is the light of many stars spread over its size; close up it gives way to the stars drawn one by one
  float near = gcp ? (size > 0.0 ? smoothstep(uGcR * 3.0, uGcR * 30.0 + 1e-6, dk) : smoothstep(uGcR * 3.0, uGcR * 12.0 + 1e-6, dk)) : smoothstep(uNearK * size, uNearK * size * 4.0 + 1e-6, dk);
  if (cp.w <= 1e-9 || near < 0.001 || (hii && uNeb < 0.5)) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  float tau = uDust > 0.5 ? losTau(uCam, p, int(uLosN)) : 0.0;
  vec3 col = hii ? vec3(1.0, 0.27, 0.40) * 1.6 : texture(uBB, vec2((log(Te / 1500.0) / log(40000.0 / 1500.0) * 255.0 + 0.5) / 256.0, 0.5)).rgb;
  vec3 I = col * L / (4.0 * PI * dpc * dpc) / uPxSr * near * exp(-tau * RED) * uGain;
  float sig = max(0.75, size / dk * uFocal * 0.5);
  sig = min(sig, 40.0);
  gl_PointSize = min(2.0 * ceil(3.0 * sig) + 1.0, 241.0);
  vSig = sig; vC = I; vNeb = hii ? 1.0 + fract(a0.x * 37.1) : 0.0;
  gl_Position = cp;
}`;
const P_SAT = prog(VS_SAT, FS_STAR, ['uFreq', 'uBB', 'uNoise', 'uT', 'uDust', 'uFP', 'uVP', 'uCam', 'uPxSr', 'uFocal', 'uGain', 'uLosN', 'uNeb', 'uNearK', 'uGcR', ...MAPU]);
extraPasses.push((B, VP, Mn, px) => {
  if (!SATS.ready || !(layers.stars || layers.neb)) return;
  gl.useProgram(P_SAT.p); bindCommon(P_SAT);
  gl.uniformMatrix4fv(P_SAT.u.uVP, false, VP); gl.uniform3fv(P_SAT.u.uCam, B.C); gl.uniform1f(P_SAT.u.uPxSr, px.pxSr); gl.uniform1f(P_SAT.u.uFocal, px.focal);
  gl.uniform1f(P_SAT.u.uGain, 1.0); gl.uniform1f(P_SAT.u.uLosN, TEST ? 4 : 7); gl.uniform1f(P_SAT.u.uNeb, layers.neb ? 1 : 0);
  gl.uniform1f(P_SAT.u.uNearK, satNear ? 1.5 : 0.0); gl.uniform1f(P_SAT.u.uGcR, satNear && satNear.gc ? satNear.a : 0.0);
  gl.bindVertexArray(SATS.vao); gl.drawArrays(gl.POINTS, 0, SATS.n);
});
// the system nearest the point you look at, if you are close to it: its stars are then drawn one by one
let satNear = null;
function satFocus() {
  if (!SATS.ready) return null;
  let best = null, bd = 1e9;
  for (const s of SATS.list) { const d = Math.hypot(cam.T[0] - s.C[0], cam.T[1] - s.C[1], cam.T[2] - s.C[2]); if (d < s.r * 1.2 && cam.D < s.r * 3 && d / s.r < bd) { bd = d / s.r; best = s; } }
  satNear = best; return best;
}
labelSources.push((VP, req, on) => {
  if (!SATS.ready) return;
  const big = cam.D > 25;
  for (const s of SATS.list) {
    if (s.key === 'lmc' || s.key === 'smc') continue;              // (labelled with the disc's own labels)
    const d = Math.hypot(cam.T[0] - s.C[0], cam.T[1] - s.C[1], cam.T[2] - s.C[2]);
    let show = false;
    if (s.gc) show = (cam.D < 30 && d < 3 * cam.D && s.pri >= 2) || (cam.D < 8 && d < 2.5 * cam.D) || (d < 6 * s.r && cam.D < 0.6);
    else { const dc = Math.hypot(...basis().C.map((v, i) => v - s.C[i])); show = (big && s.pri >= 5) || (cam.D > 90 && s.pri >= 3 && s.MV < -8.5) || (cam.D > 250 && s.pri >= 3) || (dc < 3 * s.r && cam.D > 0.3 * s.r); }
    req.push(['sat:' + s.key, [proj(VP, s.C)], s.name, s.sub, 'pt', on && show]);
  }
});
VIEWS.push({ name: 'The Magellanic Clouds', sub: 'the Large and Small Clouds and the Bridge between them', T: v3.add(v3.sc(LMC, 0.6), v3.sc(SMC, 0.4)), D: 38, yaw: Math.atan2(LMC[0] - SMC[0], LMC[1] - SMC[1]) + 1.2, pitch: -18 * D2R, dur: 3 },
  { name: 'The Large Magellanic Cloud', sub: 'its bar, its arm and 30 Doradus, 50 kpc away', T: LMC, D: 13, yaw: 2.2, pitch: -40 * D2R, dur: 3 },
  { name: 'The Sagittarius dwarf and its stream', sub: 'a galaxy torn apart on its polar orbit', T: [0, 0, 0], D: 170, yaw: 1.45, pitch: 8 * D2R, dur: 3 },
  { name: 'ω Centauri', sub: 'the largest globular cluster, 5.4 kpc away', T: eqPos(201.697, -47.4795, 5.43), D: 0.07, yaw: 0.4, pitch: 0.3, dur: 3 });

// the system in focus as uniforms for the stars drawn one by one (see satRho in the shaders)
function satUniforms(P) {
  const s = satNear; if (!P.u.uSat) return;
  if (!s) { gl.uniform4f(P.u.uSat, 0, 0, 1, 1); return; }
  const M = s.F ? [s.F.u, s.F.v, s.F.w] : s.M ? s.M : [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  gl.uniform3fv(P.u.uSatC, s.C); gl.uniformMatrix3fv(P.u.uSatM, false, new Float32Array([...M[0], ...M[1], ...M[2]]));
  if (s.type === 1) gl.uniform4f(P.u.uSat, 1, s.rho0, s.Rd, s.h);
  else if (s.type === 2) { gl.uniform4f(P.u.uSat, 2, s.rho0, s.ax[0], s.ax[1]); gl.uniform1f(P.u.uSatC2, s.ax[2]); }
  else gl.uniform4f(P.u.uSat, 3, s.rho0, s.a, s.a);
}
function satRhoJS(p) {                  // Msun/pc^3 of the system in focus at p
  const s = satNear; if (!s) return 0;
  const d = [p[0] - s.C[0], p[1] - s.C[1], p[2] - s.C[2]];
  if (s.type === 1) { const x = v3.dot(d, s.F.u), y = v3.dot(d, s.F.v), z = v3.dot(d, s.F.w); return s.rho0 * Math.exp(-Math.hypot(x, y) / s.Rd - Math.abs(z) / s.h); }
  if (s.type === 2) { const x = v3.dot(d, s.M[0]) / s.ax[0], y = v3.dot(d, s.M[1]) / s.ax[1], z = v3.dot(d, s.M[2]) / s.ax[2]; return s.rho0 * Math.exp(-0.5 * (x * x + y * y + z * z)); }
  const r2 = v3.dot(d, d) / (s.a * s.a); return s.rho0 * Math.pow(1 + r2, -2.5);
}

// the Sagittarius stream's path: its orbit 1.2 Gyr back and forward, drawn as a guide (the stream itself is ~30 mag per
// square arcsecond, far too faint to see against the sky's own glow)
let sgrSvg = null;
labelSources.push((VP, req, on) => {
  const show = on && SATS.sgrOrbit && cam.D > 70;
  if (!show) { if (sgrSvg) sgrSvg.style.display = 'none'; return; }
  if (!sgrSvg) { sgrSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); sgrSvg.setAttribute('style', 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'); LBL.appendChild(sgrSvg); }
  sgrSvg.style.display = '';
  const path = (arr, n) => { let d = '', pen = false; for (let i = 0; i < Math.min(n, arr.length); i += 6) { const s = proj(VP, arr[i]); if (!s) { pen = false; continue; } d += (pen ? 'L' : 'M') + s[0].toFixed(1) + ' ' + s[1].toFixed(1); pen = true; } return d; };
  sgrSvg.innerHTML = `<path d="${path(SATS.sgrOrbit.fut, 1200)}" fill="none" stroke="rgba(150,190,255,.5)" stroke-width="1.1" stroke-dasharray="3 4"/><path d="${path(SATS.sgrOrbit.past, 1200)}" fill="none" stroke="rgba(255,179,107,.45)" stroke-width="1.1" stroke-dasharray="3 4"/>`;
  const q = SATS.sgrOrbit.fut[420]; if (q) req.push(['sgrpath', [proj(VP, q)], 'Sagittarius stream', 'the dwarf’s orbit: leading arm (blue), trailing (orange)', 'pt', true]);
});
