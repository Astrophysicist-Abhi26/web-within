// ---------------------------------------------------------------- stars up close: generated where you look, as real stars
// The luminosity function of the solar neighbourhood (Bahcall & Soneira 1980) scaled by the model's stellar density and by
// the map's light; the space around the point you look at is cut into cells co-rotating with the local circular speed,
// and each cell draws its own stars from a hash (the same stars every time you come back).
const BS = MODEL.bs80;                                   // cumulative n(< M_V) per pc^3
const nBright = (M) => { const i = Math.max(0, Math.min(BS.M.length - 2, Math.floor((M - BS.M[0]) / (BS.M[1] - BS.M[0])))); const f = (M - BS.M[i]) / (BS.M[1] - BS.M[i]); return BS.cum[i] * (1 - f) + BS.cum[i + 1] * f; };
const Mlim = (n) => { let lo = -6, hi = 16; for (let k = 0; k < 40; k++) { const m = 0.5 * (lo + hi); (nBright(m) < n ? lo = m : hi = m); } return 0.5 * (lo + hi); };
// the share of the V light in stars brighter than M (the solar neighbourhood's luminosity function)
const LCUM = (() => { const a = [0]; for (let i = 1; i < BS.M.length; i++) { const Mm = 0.5 * (BS.M[i] + BS.M[i - 1]); a.push(a[i - 1] + (BS.cum[i] - BS.cum[i - 1]) * Math.pow(10, -0.4 * (Mm - 4.83))); } return a.map(v => v / a[a.length - 1]); })();
const lightBright = (M) => { const i = Math.max(0, Math.min(BS.M.length - 2, Math.floor((M - BS.M[0]) / (BS.M[1] - BS.M[0])))); const f = Math.min(1, Math.max(0, (M - BS.M[i]) / (BS.M[1] - BS.M[i]))); return LCUM[i] * (1 - f) + LCUM[i + 1] * f; };
const CDF = new Float32Array(256 * 4); { const M = []; for (let i = 0; i < 256; i++) M.push(-6 + 22 * i / 255); const c = M.map(nBright); for (let i = 0; i < 256; i++) CDF[4 * i] = c[i]; }
const cdfTex = tex2(256, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, CDF, gl.NEAREST);
const KCELL = TEST ? 120 : MOB ? 220 : 420, CR = TEST ? 3 : 5, CZ = 2, NLEV = TEST ? 3 : MOB ? 4 : 5;
const cellVAO = gl.createVertexArray(), cellBuf = gl.createBuffer(); let nCells = 0;
const VS_CLOSE = `#version 300 es
${COMMON}
${LOS}
layout(location = 0) in vec3 aCell;
uniform mat4 uVP; uniform vec3 uCam, uFoc, uSatC; uniform vec4 uSat; uniform mat3 uSatM; uniform float uSatC2, uK, uPxSr, uGain, uS, uOmL, uMlim, uNsun, uA, uLosN, uC0, uRhoSun; uniform sampler2D uCdf;
out vec3 vC; out float vSig; flat out float vNeb;
uint hu(uint x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
float h1(inout uint s) { s = hu(s); return float(s & 0xffffffu) / 16777216.0; }
float rhoStar(vec3 p) {                            // Msun / pc^3 (McMillan 2017 discs + the bar + the nucleus)
  float R = length(p.xy), z = p.z - warpZ(R, betaOf(p.xy));
  return (896.0 / 0.6 * exp(-abs(z) / 0.3 - R / 2.5) + 183.0 / 1.8 * exp(-abs(z) / 0.9 - R / 3.02)) / 1000.0 * smoothstep(1.2, 3.4, R) + barRho(p) + nucRho(p);
}
// the satellite in focus, if any (the LMC's disc, an ellipsoid, a Plummer sphere): Msun/pc^3
float satRho(vec3 p) {
  int t = int(uSat.x); if (t == 0) return 0.0;
  vec3 d = transpose(uSatM) * (p - uSatC);       // (the rows of uSatM are the system's axes)
  if (t == 1) return uSat.y * exp(-length(d.xy) / uSat.z - abs(d.z) / uSat.w);
  if (t == 2) { vec3 q = d / vec3(uSat.z, uSat.w, uSatC2); return uSat.y * exp(-0.5 * dot(q, q)); }
  return uSat.y * pow(1.0 + dot(d, d) / (uSat.z * uSat.z), -2.5);
}
float teffOfM(float M) { float lt = M < 0.0 ? 4.0 - 0.1088 * M : (M < 5.0 ? 4.0 - 0.0488 * M : 3.756 - 0.0424 * (M - 5.0)); return pow(10.0, lt); }
void main() {
  uint s = hu(uint(int(aCell.x) * 73856093) ^ hu(uint(int(aCell.y) * 19349663) ^ hu(uint(int(aCell.z) * 83492791 + gl_VertexID * 2654435761))));
  vec3 pr = (aCell + vec3(h1(s), h1(s), h1(s))) * uS;          // in the co-rotating frame
  vec3 p = vec3(rotB(pr.xy, uOmL * MYR * uT), pr.z);
  float R = length(p.xy);
  vec4 m = mapAt(mapQ(p.xy), 0.02);
  // the map's light against the model's at this place: the arms hold more stars than the smooth model, the gaps fewer
  float sm = discSig(R) + (R < 6.2 ? barSig(p.xy) : 0.0);
  float arm = R < 20.0 ? clamp(dot(m.rgb, vec3(0.2126, 0.7152, 0.0722)) / max(sm, 1e-3) / 0.75, 0.35, 3.0) : 1.0;
  float yf = youngOf(m.rgb);
  float rho = (rhoStar(p) * arm + satRho(p)) / uRhoSun;   // relative to the Sun's neighbourhood
  float u = h1(s), mu = uNsun * rho * pow(uS * 1000.0, 3.0) / uK;
  // the absolute magnitude from the luminosity function, truncated at uMlim; bright stars follow the young arms
  float target = uC0 + h1(s) * uNsun, M = -6.0;          // this level's magnitude band, from the cumulative counts
  for (int k = 0; k < 8; k++) { float step = 22.0 / pow(2.0, float(k + 1)); if (texture(uCdf, vec2((M + step + 6.0) / 22.0 * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).r < target) M += step; }
  if (M < -0.5) mu *= 0.15 + 2.6 * yf;
  if (u > mu || M > uMlim) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  float giant = M < 3.5 ? smoothstep(3.5, 0.5, M) * 0.65 * (1.0 - smoothstep(-0.5, -3.0, M) * clamp(yf * 2.0, 0.0, 1.0)) : 0.0;
  float Te = h1(s) < giant ? 3800.0 + 1300.0 * h1(s) : teffOfM(M + 0.4 * (h1(s) - 0.5));
  float L = pow(10.0, -0.4 * (M - 4.83));
  vec3 dv = p - uCam; float dk = length(dv), dpc = dk * 1000.0;
  vec4 cp = uVP * vec4(p, 1.0);
  if (cp.w <= 1e-12) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  float tau = uDust > 0.5 ? losTau(uCam, p, int(uLosN)) : 0.0;
  vec3 col = texture(uBB, vec2((log(Te / 1500.0) / log(40000.0 / 1500.0) * 255.0 + 0.5) / 256.0, 0.5)).rgb;
  float edge = 1.0 - smoothstep(${CR - 1}.0, ${CR}.0, length(pr / uS - (floor(uFoc) + 0.5)));
  vC = col * L / (4.0 * PI * max(dpc * dpc, 1e-8)) / uPxSr * exp(-tau * RED) * uGain * uA * edge;
  vSig = 0.75; vNeb = 0.0;
  gl_PointSize = 7.0; gl_Position = cp;
}`;
const P_CLOSE = prog(VS_CLOSE, FS_STAR, ['uFreq', 'uBB', 'uNoise', 'uT', 'uDust', 'uFP', 'uVP', 'uCam', 'uPxSr', 'uGain', 'uS', 'uOmL', 'uMlim', 'uNsun', 'uA', 'uLosN', 'uCdf', 'uFoc', 'uC0', 'uRhoSun', 'uK', 'uSat', 'uSatC', 'uSatM', 'uSatC2', ...MAPU]);
const RHO_SUN = 896 / 0.6 / 1000 * Math.exp(-R0 / 2.5) + 183 / 1.8 / 1000 * Math.exp(-R0 / 3.02);
function closeCells(s) {                                 // the cells around the point you look at (co-rotating frame)
  const R = Math.hypot(cam.T[0], cam.T[1]), OmL = satNear || R > 22 ? 0 : fq(Math.max(R, 0.5)).Om, a = -OmL * MYR * state.t, c = Math.cos(a), sn = Math.sin(a);
  const fr = [cam.T[0] * c + cam.T[1] * sn, -cam.T[0] * sn + cam.T[1] * c, cam.T[2]];
  const f = fr.map(v => v / s), base = f.map(Math.floor), cells = [];
  for (let k = -CZ; k <= CZ; k++) for (let j = -CR; j <= CR; j++) for (let i = -CR; i <= CR; i++) if (i * i + j * j <= CR * CR) cells.push(base[0] + i, base[1] + j, base[2] + k);
  return { s, OmL, f, cells: new Float32Array(cells) };
}
// the stellar density relative to the Sun's neighbourhood (the same law as rhoStar in the shaders)
function nucRhoJS(p) {
  const R = Math.hypot(p[0], p[1]) * 1000, z = p[2] * 1000, r = Math.sqrt(R * R + (z / 0.7) ** 2);
  const nsd = 1e9 / (4 * Math.PI * 90 * 90 * 45) * Math.exp(-R / 90 - Math.abs(z) / 45) * (1 - Math.exp(-((R / 20) ** 2)) * 0.6);
  const nsc = 2.5e7 * 0.5 / (Math.PI * 4.2 ** 3) / (Math.pow(r / 4.2 + 0.05, 1.8) * Math.pow(1 + r / 4.2, 2.2)) * 0.35;
  return nsd + nsc;
}
function rhoRelAt(p) {
  const R = Math.hypot(p[0], p[1]), b = Math.atan2(-p[0], -p[1]), z = p[2] - (R > 7.72 ? 0.060 * Math.pow(R - 7.72, 1.33) * Math.sin(b - 0.3054) : 0);
  const disc = (896 / 0.6 * Math.exp(-Math.abs(z) / 0.3 - R / 2.5) + 183 / 1.8 * Math.exp(-Math.abs(z) / 0.9 - R / 3.02)) / 1000 * sstep(1.2, 3.4, R);
  const a = -(BAR0 + OMB * MYR * state.t), c = Math.cos(a), s = Math.sin(a), qx = p[0] * c + p[1] * s, qy = -p[0] * s + p[1] * c;
  const bx = -qy, by = qx, ax = Math.abs(bx), ay = Math.abs(by), az = Math.abs(p[2]);
  const re = Math.sqrt(bx * bx + (by / 0.52) ** 2 + (p[2] / 0.46) ** 2);
  const bul = 98.4 / Math.pow(1 + re / 0.075, 1.8) * Math.exp(-((re / 2.1) ** 2));
  const pea = Math.exp(-(((az - 0.34 * Math.min(ax, 1.6)) / (0.22 + 0.08 * ax)) ** 2)) * Math.exp(-((ax / 1.8) ** 2)) * Math.exp(-((ay / 0.6) ** 2));
  const lb = Math.exp(-ay / 0.42 - az / 0.18) * sstep(0.8, 2.2, ax) * (1 - sstep(4.4, 5.2, ax));
  return (disc + bul + 2.6 * pea + 0.32 * lb + nucRhoJS(p) + satRhoJS(p)) / RHO_SUN;
}
function planLevels() {                   // magnitude bands per level: the finest cells hold the faintest stars
  const aClose = layers.stars ? 1 - farness() : 0;
  state.lev = [];
  if (aClose <= 0.01) return;
  // where stars are crowded (the bulge has ~1000 times the Sun's density) the bands move brighter, so the stars drawn
  // one by one are the bright giants that stand out in a real crowded field; the cube root keeps the field dense
  const rr = Math.cbrt(Math.max(0.05, Math.min(3e6, rhoRelAt(cam.T))));
  state.boost = Math.max(1, Math.min(4, Math.round(rr)));          // and up to 4 times more stars per cell where it is crowded
  const s0 = Math.pow(2, Math.round(Math.log2(Math.max(cam.D / 3.5, 2e-7))));
  // levels from the finest cells up to ~0.5 kpc: a factor 4 apart, or more when the finest cells are tiny (first-person views)
  const ratio = Math.max(4, Math.pow(0.5 / s0, 1 / (NLEV - 1)));
  const levs = []; for (let k = 0; k < NLEV; k++) { const s = s0 * Math.pow(ratio, k); if (s > 1.2 && k > 0) break; levs.push(s); }
  // the brightest stars go to the largest cells, fainter bands to finer cells nearer the focus: each level is filled
  // to half its capacity at the Sun's density, so you see a magnitude-limited sky, as a telescope would
  let Mb = -6; const out = [];
  for (let k = levs.length - 1; k >= 0 && Mb < 16; k--) {
    const s = levs[k], cap = 0.5 * KCELL * state.boost / Math.pow(s * 1000, 3) / rr, Mf = Math.min(16, Mlim(nBright(Mb) + cap));
    out.push({ s, M0: Mb, M1: Mf, r: CR * s, frac: lightBright(Mf) }); Mb = Mf;
  }
  state.lev = out.reverse();                     // finest first
}
