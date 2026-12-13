// ---------------------------------------------------------------- render state
const P_BODY = prog(VS_BODY, FS_BODY), P_RING = prog(VS_RING, FS_RING), P_STAR = prog(VS_STAR, FS_POINT), P_DOT = prog(VS_DOT, FS_POINT);
const P_SKY = prog(VS_QUAD, FS_SKY), P_LINE = prog(VS_LINE, FS_LINE), P_AST = prog(VS_AST, FS_POINT);
const P_COPY = prog(VS_QUAD, FS_COPY), P_DOWN = prog(VS_QUAD, FS_DOWN), P_UP = prog(VS_QUAD, FS_UP), P_LUM = prog(VS_QUAD, FS_LUM), P_ADAPT = prog(VS_QUAD, FS_ADAPT), P_TONE = prog(VS_QUAD, FS_TONE);
const FC = 1 / Math.log2(FAR + 1);
const colMajor = (m) => new Float32Array([m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]]);
// city lights: the brightest city cores in VIIRS day/night band radiance (~60 nW cm^-2 sr^-1 = 6e-4 W m^-2 sr^-1) against
// a white Lambertian surface in full sunlight in the same 500-900 nm band (~520 W m^-2 / pi): 3.6e-6 of it, in the
// shader's units (sunlit albedo-1 radiance = E / pi) 1.2e-6. The eye adapts to them on the night side (subjectLum).
const EARTH_NIGHT = 1.2e-6;
const layers = { orbits: true, labels: true, asteroids: true, comets: true, stars: true, milkyway: true, atmos: true, clouds: true, lights: true, surface: false, field: false, wind: false, pub: true };
const cam = { target: null, dist: 4e4, yaw: -0.6, pitch: 0.25, roll: 0, fov: 45 * D2R, C: [0, 0, 0] };
let W = 1, H = 1, dpr = 1, RT = null;
function resize() {
  dpr = Math.min(devicePixelRatio || 1, 2); if (TEST) dpr = 1;
  W = Math.max(1, Math.round(innerWidth * dpr)); H = Math.max(1, Math.round(innerHeight * dpr)); cv.width = W; cv.height = H;
  RT = { main: target(W, H, gl.LINEAR, true), lum: (() => { const r = target(256, 256); gl.bindTexture(gl.TEXTURE_2D, r.t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return r; })(),
    ad: [target(1, 1, gl.NEAREST), target(1, 1, gl.NEAREST)], bl: [] };
  let w = W, h = H; for (let i = 0; i < 6; i++) { w = Math.max(1, w >> 1); h = Math.max(1, h >> 1); RT.bl.push(target(w, h)); }
  for (const a of RT.ad) { gl.bindFramebuffer(gl.FRAMEBUFFER, a.f); gl.clearColor(Math.log(1e-3), 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
  state.adaptReset = true;
}
function camBasis() {
  const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
  let v = [cp * cy, cp * sy, sp], up = [0, 0, 1];
  const T = cam.T || (cam.target ? cam.target.pos : [0, 0, 0]);
  const C = vadd(T, vscl(v, cam.dist)), F = vscl(v, -1);
  let R = vcross(F, up); R = vlen(R) < 1e-9 ? [1, 0, 0] : vnorm(R); let U = vcross(R, F);
  if (cam.roll) { const c = Math.cos(cam.roll), s = Math.sin(cam.roll), R2 = vadd(vscl(R, c), vscl(U, s)); U = vsub(vscl(U, c), vscl(R, s)); R = R2; }
  return { C, F, R, U };
}
function viewProj(B, rotOnly) {
  const f = 1 / Math.tan(cam.fov / 2), a = W / H;
  // camera-relative world -> view (rows R, U, -F) -> clip; depth is replaced by the logarithmic one in the shaders
  const V = [B.R[0], B.U[0], -B.F[0], 0, B.R[1], B.U[1], -B.F[1], 0, B.R[2], B.U[2], -B.F[2], 0, 0, 0, 0, 1];
  const P = [f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, -1, -1, 0, 0, -2, 0];
  const M = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) { let s = 0; for (let k = 0; k < 4; k++) s += P[k * 4 + r] * V[c * 4 + k]; M[c * 4 + r] = s; }
  return M;
}
// ---- Galactic <- ICRS (J2000) and ICRS <- ecliptic
const GAL_ICRS = [-0.0548755604, -0.8734370902, -0.4838350155, 0.4941094279, -0.4448296300, 0.7469822445, -0.8676661490, -0.1980763734, 0.4559837762];
const GAL_ECL = mm(GAL_ICRS, rotX(EPS));

// ---- stars (HYG) and the Milky Way map
let starVAO = null, NSTAR = 0, starNames = [], mwTex = null;
async function loadSky() {
  const buf = new Float32Array(await loadBin('data/stars.bin')); NSTAR = buf.length / 5;
  starVAO = gl.createVertexArray(); gl.bindVertexArray(starVAO);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
  starNames = await loadJSON('data/star_names.json').catch(() => []);
  const mw = TEXMAN.sky && TEXMAN.sky.milkyway; if (mw) loadTexture(mw.levels[mw.levels.length - 1].url, true).then(e => { mwTex = e; });
}

// ---- small bodies (SBDB): two attribute buffers per object, filled when the data file arrives
let astVAO = null, NAST = 0, AST_JD0 = 2461200.5, COMETS = [];
async function loadAsteroids() {
  const man = TEXMAN.smallbodies; if (!man) return;
  const parts = await Promise.all((man.files || []).map(f => loadBin(f)));
  const n = parts.reduce((s, p) => s + p.byteLength / 16, 0), all = new Uint8Array(n * 16); let o = 0; for (const p of parts) { all.set(new Uint8Array(p), o); o += p.byteLength; }
  NAST = n; AST_JD0 = man.jd0;
  if (man.comets) COMETS = (await loadJSON(man.comets)).data;
  if (!n) return;
  astVAO = gl.createVertexArray(); gl.bindVertexArray(astVAO); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 1, gl.FLOAT, false, 16, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_SHORT, true, 16, 4);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_SHORT, true, 16, 12);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.UNSIGNED_BYTE, false, 16, 14);
}
// class tints: main belt grey, near-Earth objects warm, Hildas and Trojans tan, centaurs and Kuiper-belt objects reddish
const AST_TINT = new Float32Array([0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40, 1.0, 0.62, 0.40,
  0.95, 0.85, 0.60, 0.80, 0.90, 0.60, 0.95, 0.70, 0.55, 0.90, 0.70, 0.60, 0.85, 0.82, 0.78, 0.85, 0.82, 0.78]);

// ---- rings: radial profiles (optical depth; colour and dust fraction) as 1-D textures
const RINGS = {};
function ringTextures(name, prof) {
  const n = prof.tau.length;
  // optical depth as a 1-D texture with its own averaged mip levels, so fine ringlets and their shadows do not alias
  const tau = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tau);
  let lv = new Float32Array(prof.tau), w = n, L = 0;
  const flin = !!gl.getExtension('OES_texture_float_linear');
  for (;;) { gl.texImage2D(gl.TEXTURE_2D, L, gl.R32F, w, 1, 0, gl.RED, gl.FLOAT, lv); if (w === 1) break;
    const h = new Float32Array(w >> 1); for (let i = 0; i < h.length; i++) h[i] = 0.5 * (lv[2 * i] + lv[2 * i + 1]); lv = h; w >>= 1; L++; }
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, flin ? gl.LINEAR_MIPMAP_LINEAR : gl.NEAREST_MIPMAP_NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, flin ? gl.LINEAR : gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const c = new Uint8Array(n * 4); for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) c[4 * i + k] = Math.round(255 * clamp(prof.col[4 * i + k], 0, 1));
  const col = tex2(n, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c, gl.LINEAR_MIPMAP_LINEAR); gl.generateMipmap(gl.TEXTURE_2D);
  // the rings' optical-depth-weighted mean albedo (luminance) and exponent, for the light they cast on the planet
  let sw = 0, sn = 0, st = 0; for (let i = 0; i < n; i++) { const t = Math.min(prof.tau[i], 3); sw += t * (0.2126 * prof.col[4 * i] + 0.7152 * prof.col[4 * i + 1] + 0.0722 * prof.col[4 * i + 2]); sn += t * 8 * prof.col[4 * i + 3]; st += t; }
  RINGS[name] = { tau, col, colData: c, Rin: prof.Rin, Rout: prof.Rout, opac: 1, src: prof.src || '', model: prof.model || '', note: prof.note || '',
    wMean: prof.model === 'data' && st > 0 ? 2 * sw / st : 0.55, nMean: prof.model === 'data' && st > 0 ? sn / st : 0.0 };   // (Saturn's colours are stored halved)
  if (prof.ringW) { RINGS[name].wMean = prof.ringW[0]; RINGS[name].nMean = prof.ringW[1]; }      // (Saturn R3b: fitted to the table's mean)
  // Saturn (W6-SAT R3b): A = wP/4 per 500-km bin and whole degree of phase, linear sRGB, stored as ln A in 16 bits
  if (prof.phase) loadBin(prof.phase.file).then(buf => {
    const q = new Uint16Array(buf), { nr, ndeg, lo, span } = prof.phase, t = new Float32Array(nr * ndeg * 4);
    for (let i = 0; i < nr * ndeg; i++) { for (let k = 0; k < 3; k++) t[4 * i + k] = Math.exp(lo + span * q[3 * i + k] / 65535); t[4 * i + 3] = 1; }
    gl.activeTexture(gl.TEXTURE16); const tx = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tx);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, ndeg, nr, 0, gl.RGBA, gl.FLOAT, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    RINGS[name].ph = tx; RINGS[name].phR = [prof.phase.r0, prof.phase.dr, nr];
  }).catch(e => console.warn('ring phase table', e));
  // the ~1 km profile and its averages (2, 4, 8 km) in one float texture, read with texelFetch (see FS_RING)
  if (prof.hi) loadBin(prof.hi).then(buf => {
    const q = new Uint16Array(buf), n = q.length, t = new Float32Array(n); for (let i = 0; i < n; i++) { const v = q[i] / 65535; t[i] = 8 * v * v; }
    const img = new Float32Array(4096 * 30); img.set(t); let lv = t, row = 16;
    for (const rows of [8, 4, 2]) { const h = new Float32Array(lv.length >> 1); for (let i = 0; i < h.length; i++) h[i] = 0.5 * (lv[2 * i] + lv[2 * i + 1]); img.set(h, row * 4096); row += rows; lv = h; }
    gl.activeTexture(gl.TEXTURE16); const hx = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, hx);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, 4096, 30, 0, gl.RED, gl.FLOAT, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    RINGS[name].hi = hx; RINGS[name].hiData = t;
  }).catch(e => console.warn('ring profile', e));
}
const ringVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); return v; })();

// ---- orbits: polylines relative to the parent, refreshed as time runs
const ORB = new Map();
const PERIOD = { 199: 87.969, 299: 224.701, 399: 365.256, 499: 686.98, 599: 4332.59, 699: 10759.22, 799: 30688.5, 899: 60182, 999: 90560 };
function buildOrbit(b, jd) {
  const N = 512, pts = new Float32Array((N + 1) * 3);
  if (PERIOD[b.id]) {
    const P = PERIOD[b.id];
    for (let i = 0; i <= N; i++) { const at = A.MakeTime(new Date((jd - 2440587.5 + (i / N - 0.5) * P) * 86400000)); const p = helioAE(b.id, at); pts.set(p, 3 * i); }
  } else if (b.kind === 'moon' && b.el && b.el.P) {
    const pp = planetPole(b.parent);
    for (let i = 0; i <= N; i++) { const p = moonOffset(b.el, jd + (i / N - 0.5) * b.el.P, pp); pts.set(p, 3 * i); }
  } else if (b.el && b.el.a && b.el.epoch) {
    const P = 365.25 * Math.pow(b.el.a, 1.5);
    for (let i = 0; i <= N; i++) { const p = keplerHelio(b.el, jd + (i / N - 0.5) * P); pts.set(p, 3 * i); }
  } else return null;
  let o = ORB.get(b.id); if (!o) { o = { vao: gl.createVertexArray(), buf: gl.createBuffer() }; ORB.set(b.id, o); gl.bindVertexArray(o.vao); gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); }
  gl.bindBuffer(gl.ARRAY_BUFFER, o.buf); gl.bufferData(gl.ARRAY_BUFFER, pts, gl.DYNAMIC_DRAW); o.jd = jd; o.n = N + 1; return o;
}

// ---- per-frame drawing
const dotBuf = gl.createBuffer(), dotVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, dotBuf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12); return v; })();
const PHOTO_ID = { lunar: 0, icy: 1, gas: 2, venus: 3, titan: 4, earth: 5, sun: 6 };
const SUN_L = 1 / (Math.PI * Math.pow(695700 / AU, 2));    // mean radiance of the solar disc when the irradiance at 1 AU is 1
function lambertPhase(a) { return (Math.sin(a) + (Math.PI - a) * Math.cos(a)) / Math.PI; }
// the parent planet as a light source for its moons: E = E_sun(planet) p Phi(alpha) (R / d)^2 (Lambert-sphere phase law),
// coloured by the planet's albedo spectrum (normalised to unit luminance, so E carries the visual brightness)
const LUMW = [0.2126, 0.7152, 0.0722];
const normLum = (c) => { const l = vdot(c, LUMW); return c.map(x => x / l); };
function planetLight(b) {
  const P = b.kind === 'moon' ? BYID.get(b.parent) : null; if (!P || P.id === 10) return null;
  const d = vsub(b.pos, P.pos), dl = vlen(d), toSun = vnorm(vscl(P.pos, -1)), a = Math.acos(clamp(vdot(toSun, vscl(d, 1 / dl)), -1, 1));
  const E = Math.pow(AU / vlen(P.pos), 2) * P.p * lambertPhase(a) * Math.pow(P.R / dl, 2), l = vdot(P.col, LUMW);
  return { P, E, col: P.col.map(c => c / l) };
}
// the share of the Sun a point sees past the occluders (disc overlap), plus the red light Earth's atmosphere bends into its umbra
const EARTH_RED = [2.0e-5, 5.0e-6, 1.0e-6];               // totality: ~13 magnitudes below the full Moon, deep red (Danjon L ~ 2)
function discOverlapCPU(rs, ro, d) {
  if (d >= rs + ro) return 0; if (d <= Math.abs(ro - rs)) return ro >= rs ? 1 : (ro * ro) / (rs * rs);
  const a = clamp((d * d + rs * rs - ro * ro) / (2 * d * rs), -1, 1), b = clamp((d * d + ro * ro - rs * rs) / (2 * d * ro), -1, 1);
  const A = rs * rs * Math.acos(a) + ro * ro * Math.acos(b) - 0.5 * Math.sqrt(Math.max(0, (-d + rs + ro) * (d + rs - ro) * (d - rs + ro) * (d + rs + ro)));
  return clamp(A / (Math.PI * rs * rs), 0, 1);
}
function sunlightAt(b) {
  const Ls = vscl(b.pos, -1), ds = vlen(Ls), rs = Math.asin(Math.min(1, 695700 / ds)); let f = 1, red = 0;
  for (const c of occludersFor(b)) { const Lo = vsub(c.pos, b.pos), dd = vlen(Lo); if (dd > ds || dd < c.R) continue;
    const ov = discOverlapCPU(rs, Math.asin(Math.min(1, c.R / dd)), Math.acos(clamp(vdot(Ls, Lo) / (ds * dd), -1, 1))); f *= 1 - ov; if (c.id === 399) red += vdot(EARTH_RED, LUMW) * ov; }
  return f + red;
}
function occludersFor(b) {
  const cand = [];
  const P = b.parent && BYID.get(b.parent);
  if (P && P.id !== 10) { cand.push(P); for (const s of P.children) if (s !== b && s.R > 150) cand.push(s); }
  for (const c of b.children) if (c.R > 150) cand.push(c);
  const sunDir = vnorm(vscl(b.pos, -1)), dS = vlen(b.pos), out = [];
  for (const c of cand) { const d = vsub(c.pos, b.pos), dl = vlen(d); if (dl > dS) continue; const sep = Math.acos(clamp(vdot(vnorm(d), sunDir), -1, 1)); if (sep < Math.asin(Math.min(1, c.R / dl)) + Math.asin(Math.min(1, (695700 + b.R) / dl)) + 0.02) out.push(c); }
  return out.slice(0, 6);
}
// Venus and Titan can be shown beneath their clouds (radar, near-infrared): a false view, switched on by the reader
const underOf = (b) => layers.surface && b.under && b.tex && b.tex[b.under] ? b.under : null;
// Saturn's hexagon as NASA published it (contrast-enhanced press map PIA21611), or the calibrated measurements (button off)
const albOf = (b) => layers.pub && b.tex && b.tex.albedo_pub && (VT.ok || b.tex.albedo_pub.levels) ? 'albedo_pub' : 'albedo';
const cloudTopOf = (b) => underOf(b) ? 0 : (b.cloudTop || 0);
// zonal winds at the cloud tops (m/s, System III), [latitude deg, speed] nodes - APPROXIMATE, read from the published
// profiles' jet positions and peaks: Jupiter after Porco et al. 2003 and Tollefson et al. 2017 (planetographic);
// Saturn after Sanchez-Lavega et al. 2000 and Garcia-Melendo et al. 2011 (planetocentric). To be replaced by the
// measured tables (Hubble OPAL/WFCJ, PDS Atmospheres) when they can be fetched.
const ZONAL = {
  599: [[-90, 0], [-70, 5], [-66, 15], [-63, -5], [-60, 15], [-57, -10], [-53, 25], [-49, -5], [-46, 20], [-42, -10], [-39, 25], [-35, -5], [-32, -25], [-26, 45], [-20, -60], [-16, -10], [-12, 30], [-7, 125], [-3, 80], [0, 55], [3, 80], [7, 130], [10, 70], [13, 20], [17, -30], [21, -20], [23.7, 155], [26, 10], [29, -5], [31, -20], [35.5, 35], [38, -10], [40, -20], [43, 20], [46, -5], [48.5, 30], [52, -10], [55, 15], [58, -10], [61, 10], [65, -5], [70, 5], [90, 0]],
  699: [[-90, 0], [-80, 40], [-73, -20], [-65, 80], [-58, -5], [-50, 40], [-45, 0], [-38, -30], [-32, 40], [-26, 150], [-20, 280], [-12, 380], [0, 420], [12, 380], [20, 280], [26, 150], [32, 40], [37, -20], [41, -30], [47, 110], [52, 0], [57, -20], [62, 120], [67, -10], [72, 30], [76, 100], [80, 20], [90, 0]],
};
const ZONAL4 = {}, WIND_T0 = Date.now();
for (const [id, nodes] of Object.entries(ZONAL)) {
  const a = new Float32Array(92);
  for (let i = 0; i <= 90; i++) { const la = -90 + 2 * i; let k = 0; while (k < nodes.length - 2 && nodes[k + 1][0] < la) k++; const [l0, u0] = nodes[k], [l1, u1] = nodes[k + 1]; a[i] = u0 + (u1 - u0) * clamp((la - l0) / (l1 - l0), 0, 1); }
  ZONAL4[id] = a;
}
function drawBody(b, B, VP, pxAng) {
  if (b.id === 10 && sunChannel() === 'wlc') return;        // the coronagraph view: the disc is behind the occulter
  const P = P_BODY, u = P.u, rel = b.rel;
  gl.useProgram(P.p);
  const under = underOf(b), top = cloudTopOf(b), photo = under ? 'lunar' : b.photo;
  const atm = !under && b.atmo && layers.atmos ? b.atmo : null;
  const sunHs = b.id === 10 ? SUN_HS[sunChannel()] || 0 : 0;   // an EUV corona above the Sun reaches ~12 scale heights
  const limb = b.id === 10 && sunHs > 0 && b.tex && b.tex.limb ? b.tex.limb[sunChannel()] : null;   // SDO's ring above the limb
  const bound = Math.max(Math.max(...b.radii) + top + (atm ? atm.top : 0) + 12 * sunHs, limb ? b.R * (limb.rmax + 0.02) : 0) * 1.03;
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, rel); gl.uniform1f(u.uBound, bound);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M));
  const rr = top ? b.radii.map(r => r + top) : b.radii;
  gl.uniform3fv(u.uRad, rr);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uSunR, 695700);
  gl.uniform1f(u.uE, Math.pow(AU / Math.max(vlen(b.pos), 1), 2)); gl.uniform1f(u.uSunL, SUN_L); gl.uniform1f(u.uPre, state.pre);
  gl.uniform1i(u.uPhoto, PHOTO_ID[photo] ?? 0);
  const Lp = b.L || [1, -0.019, 0.000242, -0.00000146]; gl.uniform4f(u.uL, Lp[0], Lp[1], Lp[2], Lp[3]);
  gl.uniform1f(u.uK, b.k || 0.9);
  const pxR = b.pxR;
  // textures
  const tA = layerTex(b, under || albOf(b), pxR), tN = under ? null : layerTex(b, 'normal', pxR), mA = vtMap(b, under || albOf(b));
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tA ? tA.t : white); gl.uniform1i(u.uTex, 0); gl.uniform1i(u.uHasTex, tA ? 1 : 0);
  const conv = (b.tex && b.tex[under || albOf(b)]) || {};
  // a map whose features drift (Jupiter's clouds follow the Great Red Spot's drift in System III): shift its origin with time
  const lon0 = (conv.lon0 ?? -180) + (conv.drift ? conv.drift.rate * (state.jd - conv.drift.jd) : 0);
  gl.uniform2f(u.uMap, lon0, conv.east ?? 1); gl.uniform1i(u.uGray, conv.gray ? 1 : 0);
  // albedo scale: the map's mean (linear) maps to the body's normal albedo; the colour multiplies grey maps
  const surge0 = photo === 'lunar' ? 1.45 : photo === 'icy' ? 1.25 : 1;
  let alb = photo === 'gas' || photo === 'venus' || photo === 'titan' ? b.p * (2 * (b.k || 0.9) + 1) / 2 : photo === 'earth' ? 0.85 : b.p / surge0;
  // Earth's map is already a surface reflectance (Blue Marble); the others are scaled so their mean is the measured albedo
  // (a map in tiles counts as much as a single texture: it is scaled the same way)
  const hasMap = !!(tA || mA), norm = hasMap && conv.mean && photo !== 'earth';
  if (norm) alb /= conv.mean;
  // colours carry hue only (unit luminance): the geometric albedo p alone sets how bright a world is in visible light
  const cn = b.colN || (b.colN = normLum(b.col));
  gl.uniform1f(u.uAlb, alb); gl.uniform3fv(u.uCol, hasMap ? (conv.gray && !under ? cn : [1, 1, 1]) : cn);
  gl.uniform3fv(u.uColF, norm ? cn.map(x => x * conv.mean) : cn);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tN ? tN.t : flatN); gl.uniform1i(u.uNrm, 1); gl.uniform1i(u.uHasNrm, tN ? 1 : 0); gl.uniform1f(u.uNrmS, (b.tex && b.tex.normal && b.tex.normal.strength) || 1);
  const tNi = layers.lights ? layerTex(b, 'night', pxR) : null, tC = layers.clouds ? layerTex(b, 'clouds', pxR) : null, tS = layerTex(b, 'water', pxR);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, tNi ? tNi.t : black); gl.uniform1i(u.uNight, 2); gl.uniform1i(u.uHasNight, tNi ? 1 : 0); gl.uniform1f(u.uNightS, EARTH_NIGHT);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, tC ? tC.t : black); gl.uniform1i(u.uCloud, 3); gl.uniform1i(u.uHasCloud, tC ? 1 : 0);
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, tS ? tS.t : black); gl.uniform1i(u.uSpec, 4); gl.uniform1i(u.uHasSpec, tS ? 1 : 0);
  // full-resolution tiles (virtual textures) where the manifest has a pyramid; the single maps above stand in meanwhile
  const mN = under ? null : vtMap(b, 'normal'), mC = layers.clouds ? vtMap(b, 'clouds') : null, mL = layers.lights ? vtMap(b, 'night') : null;
  gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D_ARRAY, VT.ok ? VT.at.c.t : VT_DUMMY); gl.uniform1i(u.uAtC, 8);
  gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D_ARRAY, VT.ok ? VT.at.d.t : VT_DUMMY); gl.uniform1i(u.uAtD, 9);
  vtBind(u, 10, 'uPtA', 'uVtA', mA); vtBind(u, 11, 'uPtN', 'uVtN', mN); vtBind(u, 12, 'uPtC', 'uVtC', mC); vtBind(u, 13, 'uPtL', 'uVtL', mL);
  { const wa = mA ? b.tex[under || albOf(b)].vt.waterA : 0; gl.uniform1i(u.uWaterA, wa === 2 ? 2 : wa ? 1 : 0); }
  // nothing is generated below a map's resolution (decision D18, 13 Dec 2026: data only): kind 0 for every world, so the
  // shader's detail paths stay off; the map's texel size is still passed (the card reports it)
  const kind = 0;
  // (the finer of the surface map and the relief map: below both, nothing was measured)
  let texKm = mA ? 2 * Math.PI * b.R / (VT.C * (mA.q << mA.top)) : tA ? 2 * Math.PI * b.R / tA.w : 2 * Math.PI * b.R / 256;
  if (mN) texKm = Math.min(texKm, 2 * Math.PI * b.R / (VT.C * (mN.q << mN.top)));
  gl.uniform4f(u.uDet, texKm, layers.detail === false ? 0 : kind, 1, (mA || tA) && conv.mean ? conv.mean : 1);
  gl.uniform1f(u.uTime, (state.t / 1000) % 864000);
  { const zw = kind === 4 && ZONAL4[b.id]; gl.uniform1f(u.uWindT, zw ? (state.t - WIND_T0) / 1000 : 0); if (zw) gl.uniform4fv(u.uWind4, zw); }
  { const v = kind === 4 && conv.vortex; gl.uniform4f(u.uVort, v ? v[0] : 0, v ? v[1] : 0, v ? v[2] : 0, v ? v[3] : 1); gl.uniform2f(u.uGasA, conv.gasA ?? (b.id === 599 ? 1 : 0.5), conv.gasS ?? 3.5); }
  gl.uniform1f(u.uCloudTex, 0);                       // Earth's clouds as VIIRS measured them, no generated cumulus (D18)
  // eclipses (and the red light in Earth's umbra), and the light of the parent planet on a moon's night side
  const occ = occludersFor(b), O = new Float32Array(24); occ.forEach((c, i) => O.set([c.rel[0], c.rel[1], c.rel[2], c.R], 4 * i));
  gl.uniform4fv(u.uOcc, O); gl.uniform1i(u.uNocc, occ.length);
  gl.uniform1i(u.uOccAtm, occ.findIndex(c => c.id === 399)); gl.uniform3fv(u.uOccRed, EARTH_RED);
  const pl = planetLight(b);
  if (pl) { gl.uniform3fv(u.uPS, pl.P.rel); gl.uniform1f(u.uPSE, pl.E); gl.uniform3fv(u.uPSC, pl.col); } else { gl.uniform3f(u.uPS, 0, 0, 1); gl.uniform1f(u.uPSE, 0); gl.uniform3f(u.uPSC, 0, 0, 0); }
  // atmosphere
  gl.uniform1i(u.uAtm, atm ? 1 : 0);
  if (atm) { const R0 = b.R + top; gl.uniform4f(u.uA0, R0, R0 + atm.top, atm.hR, atm.hM); gl.uniform3fv(u.uBR, atm.bR); gl.uniform3fv(u.uBM, atm.bM); gl.uniform3fv(u.uAM, atm.aM); gl.uniform4f(u.uA1, atm.g, atm.ozH || 25, atm.ozW || 15, 1); gl.uniform3fv(u.uOZ, atm.oz || [0, 0, 0]); gl.uniform1f(u.uAtmS, atm.gain || 1); }
  // multiple scattering: the atmosphere's tables, made once when it is first in view
  const lut = atm && atm._lut && Q.get('ss') == null ? atm._lut : null;
  gl.activeTexture(gl.TEXTURE14); gl.bindTexture(gl.TEXTURE_2D, lut ? lut.tr : black); gl.uniform1i(u.uTrL, 14);
  gl.activeTexture(gl.TEXTURE15); gl.bindTexture(gl.TEXTURE_2D, lut ? lut.ms : black); gl.uniform1i(u.uMsL, 15); gl.uniform1i(u.uHasLUT, lut ? 1 : 0);
  // ring shadow
  const ring = b.rings && RINGS[b.rings];
  gl.uniform1i(u.uRing, ring ? 1 : 0);
  if (ring) { gl.uniform3f(u.uRingN, b.M[2], b.M[5], b.M[8]); gl.uniform2f(u.uRingR, ring.Rin, ring.Rout); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, ring.tau); gl.uniform1i(u.uRingTau, 5);
    gl.uniform2f(u.uRingW, ring.wMean || 0.55, ring.nMean || 0.0); }
  // the Sun: the photosphere from the temperature of its layers (uPlanck); SDO's maps of the day (Carrington coordinates)
  // for sunspots and faculae, or one of SDO's extreme-ultraviolet channels shown as SDO sees it
  if (b.id === 10) {
    const ch = sunChannel(), S = b.tex || {};
    const mS = vtMap(b, ch === 'wl' ? 'wl' : ch), mM = ch === 'wl' ? vtMap(b, 'mag') : null;
    vtBind(u, 10, 'uPtA', 'uVtA', mS); vtBind(u, 11, 'uPtN', 'uVtN', mM); vtBind(u, 12, 'uPtC', 'uVtC', null); vtBind(u, 13, 'uPtL', 'uVtL', null);
    gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, PLANCK_TEX); gl.uniform1i(u.uPlanck, 7);
    const tL = limb ? texReady(limb.url, true) : null;
    gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, tL ? tL.t : black); gl.uniform1i(u.uLimb, 6); gl.uniform1i(u.uHasLimb, tL ? 1 : 0);
    if (tL) { gl.uniform1f(u.uLimbR, limb.rmax); gl.uniform3fv(u.uLimbO, limb.o); }
    gl.uniform1i(u.uSunMode, ch === 'wl' ? 0 : 1); gl.uniform1i(u.uSunVis, sunVis() ? 1 : 0); gl.uniform1f(u.uSunE, SUN_L); gl.uniform1f(u.uMagG, (S.mag && S.mag.gauss) || 200); gl.uniform1f(u.uSunHs, sunHs);
    gl.uniform1f(u.uTime, (state.t / 1000) % 864000);
    // sunspots live for days to weeks: the maps fade out two weeks away from the day they were made
    const dd = S.t0 ? (state.t - S.t0) / 86400000 : 0; gl.uniform1f(u.uSunDt, dd); gl.uniform1f(u.uSunFade, S.t0 ? clamp(1 - Math.abs(dd) / 14, 0, 1) : 0);
  }
  gl.bindVertexArray(cubeVAO); gl.drawArrays(gl.TRIANGLES, 0, 36);
}
// the emission scale height (km) of each SDO channel's plasma: hydrostatic H = kT/(mu m_H g) halved for n^2 -
// 171 A: Fe IX, ~0.7 MK; 193 A: Fe XII, ~1.5 MK; 211 A: Fe XIV, ~2 MK; 304 A: He II, the ~50,000 K transition region;
// 1700 A: the photosphere's ultraviolet continuum (a surface)
const SUN_HS = { a171: 22000, a193: 40000, a211: 52000, a304: 7000, a1700: 0, wl: 0 };
// which light the Sun is seen in: 'wl' (visible light, physical), or an SDO channel ('a171', 'a193', 'a304', ...)
function sunChannel() { const S = BYID.get(10).tex; return state.sunCh === 'wlc' ? 'wlc' : state.sunCh && S && S[state.sunCh] ? state.sunCh : 'wl'; }
// visible light in its true colour ('tc': white), or - the default when the Sun is what you look at - as observatories show it
const sunTrue = () => state.sunCh === 'tc';
const sunVis = () => { const t = cam.target || state.sel; return sunChannel() === 'wl' && !sunTrue() && !!t && t.id === 10; };
function drawRing(b, VP) {
  const ring = RINGS[b.rings]; if (!ring) return;
  const P = P_RING, u = P.u; gl.useProgram(P.p);
  const n = [b.M[2], b.M[5], b.M[8]], e1 = vnorm(vcross(n, [1, 0, 0].map((v, i) => v + (i === 1 ? 0.3 : 0)))), e2 = vcross(n, e1);
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, b.rel); gl.uniform3fv(u.uE1, e1); gl.uniform3fv(u.uE2, e2); gl.uniform1f(u.uRout, ring.Rout);
  const full = Math.abs(vdot(Array.from(b.rel), n)) < 0.2 * ring.Rout && vlen(b.rel) < 3 * ring.Rout;
  gl.uniform1i(u.uFull, full ? 1 : 0);
  if (full) { const Bc = camBasis(); gl.uniform3fv(u.uCR, Bc.R); gl.uniform3fv(u.uCU, Bc.U); gl.uniform3fv(u.uCF, Bc.F); gl.uniform2f(u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2)); }
  gl.uniform3fv(u.uN, n); gl.uniform2f(u.uR, ring.Rin, ring.Rout);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, ring.tau); gl.uniform1i(u.uTau, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, ring.col); gl.uniform1i(u.uRCol, 1);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uE, Math.pow(AU / vlen(b.pos), 2)); gl.uniform1f(u.uOpac, ring.opac); gl.uniform1f(u.uPre, state.pre);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform3fv(u.uRad, b.radii);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, ring.hi || black); gl.uniform1i(u.uTauHi, 2); gl.uniform1i(u.uHasHi, ring.hi && !Q.get('nohi') ? 1 : 0);
  gl.uniform1i(u.uRingModel, ring.model === 'data' ? 1 : 0);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, ring.ph || black); gl.uniform1i(u.uRPh, 3); gl.uniform1i(u.uHasPh, ring.ph ? 1 : 0);
  if (ring.ph) gl.uniform3f(u.uPhR, ring.phR[0], ring.phR[1], ring.phR[2]);
  gl.bindVertexArray(ringVAO); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
