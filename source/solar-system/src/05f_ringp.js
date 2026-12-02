// ---------------------------------------------------------------- Saturn's rings up close: the particles themselves
// The A ring seen from a few metres to a few km - GENERATED (no spacecraft has resolved single ring particles), from what
// was measured: icy particles from ~1 cm to ~5 m, sizes N(a) ~ a^-3 (q = 3: Zebker et al. 1985 from Voyager radio
// occultations; Cuzzi et al. 2009), filling the measured optical depth at that radius, in a layer ~10 m thick (Colwell
// et al. 2009), drawn together by their own gravity into wakes ~60 m apart (the Toomre wavelength 4 pi^2 G sigma /
// Omega^2) and canted ~21 deg from the orbital direction (Salo 1995; Colwell et al. 2006; Hedman et al. 2007). Each
// particle is placed by a hash on a grid that moves with the ring's Keplerian orbit, so the field holds still around a
// camera orbiting with it. Particles too small to see make a sunlit haze that hides what lies far along the layer.
const FS_RINGP = GLSL_HEAD + `
in vec2 vUV; out vec4 o;
uniform vec3 uR, uU, uF; uniform vec2 uTan;       // camera basis (world) and the half-field tangents
uniform mat3 uLoc;                               // world -> local: outward, prograde, north
uniform vec3 uCam;                               // the camera in the local frame (m)
uniform vec3 uLs;                                // toward the Sun (local, unit)
uniform float uSatE;                             // light from Saturn's dayside, as a fraction of sunlight
uniform float uWs;                               // +1: y is prograde; -1: retrograde (seen from the south face)
uniform float uE; uniform float uPre; uniform float uTau; uniform vec3 uAlb; uniform float uSun; uniform float uFar; uniform float uPx;
const float SZ = 3.5;                            // vertical spread of the layer (m, 1 sigma)
vec4 h4(vec3 p) { vec4 q = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099)); q += dot(q, q.wzxy + 33.33); return fract((q.xxyz + q.yzzw) * q.zywx); }
float wakes(vec2 p) {                            // self-gravity wakes: elongated clumps ~60 m apart, canted 21 deg
  p.y *= uWs; vec2 a = vec2(0.358, 0.934);       // across the wakes (outward and forward)
  float s = dot(p, a) / 62.0, t = dot(p, vec2(a.y, -a.x)) / 260.0;
  float w = 0.5 + 0.5 * sin(6.2831853 * (s + 0.25 * sin(t * 6.2831853 * 0.7 + floor(s) * 1.7)));
  float br = h4(vec3(floor(s), floor(t + h4(vec3(floor(s), 3.0, 1.0)).x), 7.0)).x;       // clumps break up along their length
  return w * mix(0.35, 1.0, step(0.25, br));
}
// a particle: an ellipsoid (axes a, sy a, sz a, turned by th about the vertical); hit distance along the ray or 1e9
float hitE(vec3 ro, vec3 rd, vec3 c, float a, vec3 sh) {
  float cs = cos(sh.z), sn = sin(sh.z); vec3 s = vec3(1.0, sh.x, sh.y) * a;
  vec3 o = ro - c; o = vec3(cs * o.x + sn * o.y, -sn * o.x + cs * o.y, o.z) / s;
  vec3 d = vec3(cs * rd.x + sn * rd.y, -sn * rd.x + cs * rd.y, rd.z) / s;
  float A = dot(d, d), b = dot(o, d), q = dot(o, o) - 1.0, h = b * b - A * q;
  if (h <= 0.0) return 1e9;
  float t = (-b - sqrt(h)) / A; return t > 0.0 ? t : 1e9;
}
vec3 normE(vec3 X, vec3 c, float a, vec3 sh) {
  float cs = cos(sh.z), sn = sin(sh.z); vec3 s = vec3(1.0, sh.x, sh.y) * a, o = X - c;
  vec3 l = vec3(cs * o.x + sn * o.y, -sn * o.x + cs * o.y, o.z) / (s * s);
  return normalize(vec3(cs * l.x - sn * l.y, sn * l.x + cs * l.y, l.z));
}
// one size class: particles a1..a2 (m) on a grid of cells S m wide (at most one each, kept inside its cell), traced
// along the ray between t0 and t1 with a 2-D DDA; returns the nearest hit (t, and the particle: centre, size, shape)
float cls(vec3 ro, vec3 rd, float t0, float t1, float S, float a1, float a2, float pk, float id, int nmax, out vec4 P, out vec3 Sh) {
  P = vec4(0.0); Sh = vec3(1.0);
  vec2 p = (ro.xy + rd.xy * t0) / S, d = rd.xy;
  vec2 c = floor(p), st = sign(d), inv = 1.0 / max(abs(d), vec2(1e-6));
  vec2 tm = abs(((c + max(st, 0.0)) - p) * S * inv * st), td = S * inv;
  float t = t0;
  for (int i = 0; i < 64; i++) {
    if (i >= nmax || t > t1) break;
    vec4 h = h4(vec3(c, id));
    vec2 cw = (c + 0.5) * S;
    float pr = pk * (0.35 + 1.3 * wakes(cw));
    if (h.x < pr && dot(cw, cw) > 16.0) {
      float u = h.y, a = pow(1.0 / (a1 * a1) - u * (1.0 / (a1 * a1) - 1.0 / (a2 * a2)), -0.5);
      a = min(a, 0.45 * S);
      vec2 j = c * S + a + (S - 2.0 * a) * h.zw;
      vec4 h2 = h4(vec3(c + 17.0, id + 3.0));
      float z = SZ * clamp(sqrt(-2.0 * log(max(h2.x, 1e-4))) * cos(6.2831853 * h2.y), -2.6, 2.6);
      vec3 sh = vec3(0.68 + 0.32 * h2.z, 0.5 + 0.4 * h2.w, 6.2831853 * fract(h.x * 13.7 + h.y * 7.1));
      float th = hitE(ro, rd, vec3(j, z), a, sh);
      if (th < 1e8 && th > max(t0 - 2.0 * a, 0.0) && th < t1 + 2.0 * a) { P = vec4(j, z, a); Sh = sh; return th; }
    }
    if (tm.x < tm.y) { t = t0 + tm.x; tm.x += td.x; c.x += st.x; } else { t = t0 + tm.y; tm.y += td.y; c.y += st.y; }
  }
  return 1e9;
}
float vn(vec3 p) {
  vec3 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h4(i).x, h4(i + vec3(1, 0, 0)).x, u.x), mix(h4(i + vec3(0, 1, 0)).x, h4(i + vec3(1, 1, 0)).x, u.x), u.y),
             mix(mix(h4(i + vec3(0, 0, 1)).x, h4(i + vec3(1, 0, 1)).x, u.x), mix(h4(i + vec3(0, 1, 1)).x, h4(i + vec3(1, 1, 1)).x, u.x), u.y), u.z);
}
float fsun(float z) { return 0.5 * (1.0 - sign(uLs.z) * tanh(0.8 * z / SZ)); }     // fraction of the layer between z and the Sun
void main() {
  vec2 n = vUV * 2.0 - 1.0; vec3 dw = normalize(uF + uR * n.x * uTan.x + uU * n.y * uTan.y);
  vec3 rd = normalize(uLoc * dw), ro = uCam;
  float zmax = 3.0 * SZ + 5.0;
  // the stretch of the ray inside the layer
  float t0 = 0.0, t1 = uFar;
  if (abs(rd.z) > 1e-6) { float ta = (zmax - ro.z) / rd.z, tb = (-zmax - ro.z) / rd.z; t0 = max(min(ta, tb), 0.0); t1 = min(max(ta, tb), uFar); }
  else if (abs(ro.z) > zmax) t1 = -1.0;
  if (t1 <= t0) { o = vec4(0.0, 0.0, 0.0, 1.0); return; }
  // sizes: N(a) da = C a^-3 da per m^2 of ring, C from the optical depth (1 cm .. 5 m)
  float C = uTau / (3.14159265 * log(500.0));
  float best = 1e9; vec4 Pb = vec4(0.0), P; vec3 Shb = vec3(1.0), Sh;
  // the boulder the camera circles (~5 m across), at the centre of the field
  { vec3 sh0 = vec3(0.82, 0.66, 0.6); float th = hitE(ro, rd, vec3(0.0, 0.0, 0.6), 2.4, sh0); if (th < best) { best = th; Pb = vec4(0.0, 0.0, 0.6, 2.4); Shb = sh0; } }
  float A1[4] = float[4](1.8, 0.55, 0.17, 0.05), A2[4] = float[4](5.0, 1.8, 0.55, 0.17), SS[4] = float[4](14.0, 4.5, 1.4, 0.42);
  int NM[4] = int[4](48, 56, 56, 40);
  float tauU = 0.0, tauHit = 0.0;                // the unresolved particles' optical depth along the ray (in all, and before the hit)
  for (int k = 0; k < 4; k++) {
    float a1 = A1[k], a2 = A2[k], S = SS[k];
    float pk = min(0.97, 0.5 * C * (1.0 / (a1 * a1) - 1.0 / (a2 * a2)) * S * S);
    float tk = min(t1, min(best, sqrt(a1 * a2) / (uPx * 1.2)));                 // beyond tk this class is below a pixel
    float th = tk > t0 ? cls(ro, rd, t0, tk, S, a1, a2, pk, float(k) * 31.0, NM[k], P, Sh) : 1e9;
    if (th < best) { best = th; Pb = P; Shb = Sh; }
    // what this class leaves unresolved: from where its march ended to where the layer ends (or the hit)
    float kap = C * 3.14159265 * log(a2 / a1) / (2.5 * SZ);
    float tend = max(min(t0 + float(NM[k]) * S * 0.7, tk), t0);
    tauU += kap * max(t1 - tend, 0.0); tauHit += kap * max(min(best, t1) - tend, 0.0);
  }
  float kap4 = C * 3.14159265 * log(5.0) / (2.5 * SZ);                       // 1-5 cm: never resolved
  tauU += kap4 * (t1 - t0); tauHit += kap4 * max(min(best, t1) - t0, 0.0);
  // light: the Sun (through the layer above, and Saturn's shadow), Saturn's dayside, and the layer's own glow
  float mu0 = max(abs(uLs.z), 0.02), mu = max(abs(rd.z), 0.02);
  vec3 col = vec3(0.0); float T;
  // the unresolved particles seen as a layer: single scattering on the lit or the unlit face (as FS_RING), for the share
  // of the optical depth they hold along this ray, thickened and thinned by the wakes where the ray crosses the layer
  float tz = abs(rd.z) > 1e-4 ? -ro.z / rd.z : -1.0;
  float wk = tz > 0.0 ? 0.35 + 1.3 * wakes(ro.xy + rd.xy * tz) : 1.0;
  tauU *= wk; tauHit *= wk;
  float tn = min(tauU * mu, 8.0), ph = acos(clamp(dot(-rd, uLs), -1.0, 1.0)), Pp = 1.0 + 1.2 * exp(-ph / 0.5);
  // the lit face (looking into the layer against the sunlight) and the unlit one, blended across the horizontal so a
  // camera inside the layer sees no seam
  float IFl = 0.55 * Pp / 4.0 * mu0 / (mu0 + mu) * (1.0 - exp(-tn * (1.0 / mu0 + 1.0 / mu)));
  float IFu = abs(mu - mu0) < 1e-3 ? 0.55 * Pp / 4.0 * tn / mu * exp(-tn / mu) : 0.55 * Pp / 4.0 * mu0 / (mu - mu0) * (exp(-tn / mu) - exp(-tn / mu0));
  float IF = mix(IFu, IFl, smoothstep(-0.25, 0.25, -rd.z * sign(uLs.z)));
  vec3 haze = uAlb / 0.62 * max(IF, 0.0) * uE * uSun / 3.14159265;
  if (best < 1e8) {
    vec3 X = ro + rd * best, N = normE(X, Pb.xyz, Pb.w, Shb);
    vec4 hb = h4(Pb.xyz * 3.7 + 1.0);
    // lumpy, regolith-covered surfaces: icy aggregates, not polished spheres (two octaves of smooth bumps)
    vec3 q = (X - Pb.xyz) / Pb.w * 2.2 + hb.xyz * 40.0, gN = vec3(0.0);
    for (int k = 0; k < 2; k++) {
      float e = 0.15, v0 = vn(q);
      gN += (vec3(vn(q + vec3(e, 0.0, 0.0)), vn(q + vec3(0.0, e, 0.0)), vn(q + vec3(0.0, 0.0, e))) - v0) / e * (k == 0 ? 0.30 : 0.12);
      q = q * 2.7 + 5.0;
    }
    N = normalize(N - (gN - N * dot(gN, N)));
    float spot = vn(q * 0.6);                                                    // darker and brighter patches of ice
    float Ts = exp(-uTau * fsun(Pb.z) / mu0) * mix(0.55, 1.0, hb.w);          // shadows of the particles nearer the Sun
    float m0 = max(dot(N, uLs), 0.0), mv = max(dot(N, -rd), 0.0);
    float brdf = 0.6 * m0 + 0.4 * 2.0 * m0 / (m0 + mv + 1e-3) * 0.5;          // Lambert and Lommel-Seeliger
    vec3 alb = uAlb * (0.75 + 0.4 * hb.x) * (0.85 + 0.3 * spot) * vec3(1.0, 0.98 + 0.04 * hb.y, 0.95 + 0.08 * hb.z);
    vec3 sat = vec3(0.98, 0.9, 0.76) * uSatE * max(dot(N, vec3(-1.0, 0.0, 0.0)) * 0.7 + 0.3, 0.0) * 0.4;
    // light scattered among the particles: from the sunlit layer, strongest on faces turned toward the lit face
    float glow = 0.16 * (1.0 - exp(-uTau)) * mu0 * 4.0 * (0.45 + 0.55 * max(N.z * sign(uLs.z), 0.0)) * (0.6 + 0.4 * (1.0 - fsun(Pb.z)));
    col = alb * uE * (uSun * Ts * brdf + sat + glow) / 3.14159265;
    float Th = exp(-tauHit);
    col = col * Th + haze * (1.0 - Th) / max(1.0 - exp(-tauU), 1e-4);
    T = 0.0;
  } else {
    T = exp(-tauU);
    col = haze;
  }
  o = vec4(min(col * uPre, vec3(6.0e4)), T);
}`;
const P_RINGP = prog(VS_QUAD, FS_RINGP);
// the camera's target inside the A ring: a point that orbits Saturn with the particles (Keplerian, with Saturn's J2)
let RINGPT = null;
const RP_R = 128940;                                        // km from Saturn's centre: the middle A ring, between waves
function ringFrame(S) { const n = [S.M[2], S.M[5], S.M[8]], e1 = vnorm(vcross(n, [1, 0.3, 0])), e2 = vcross(n, e1); return { n, e1, e2 }; }
function ringOmega(r) { const GM = 37931207.7, J2 = 0.0162907, R = 60330; return Math.sqrt(GM / (r * r * r) * (1 + 1.5 * J2 * (R / r) * (R / r))); }
function updateRingPoint() {
  if (!RINGPT) return;
  const S = BYID.get(699), f = ringFrame(S), ph = RINGPT.phi0 + ringOmega(RINGPT.r) * (state.t - RINGPT.t0) / 1000;
  const er = vadd(vscl(f.e1, Math.cos(ph)), vscl(f.e2, Math.sin(ph))), ep = vadd(vscl(f.e1, -Math.sin(ph)), vscl(f.e2, Math.cos(ph)));
  // n: the normal toward the face the Sun lights (so 'up' in the view is away from the layer, on the lit side)
  const sd = vdot(vnorm(vscl(S.pos, -1)), f.n) >= 0 ? 1 : -1, n = vscl(f.n, sd);
  RINGPT.pos = vadd(S.pos, vscl(er, RINGPT.r)); RINGPT.er = er; RINGPT.ep = vscl(ep, sd); RINGPT.n = n; RINGPT.ws = sd; RINGPT.M = S.M;
}
const ringFrameOn = () => !!RINGPT && (cam.target === RINGPT || (!!fly && fly.b === RINGPT));
// the camera's angles from the ring's frame back to the ecliptic one (leaving the ring)
function ringAnglesToWorld() {
  const cp = Math.cos(cam.pitch), v = [cp * Math.cos(cam.yaw), cp * Math.sin(cam.yaw), Math.sin(cam.pitch)];
  const w = vadd(vadd(vscl(RINGPT.er, v[0]), vscl(RINGPT.ep, v[1])), vscl(RINGPT.n, v[2]));
  cam.yaw = Math.atan2(w[1], w[0]); cam.pitch = Math.asin(clamp(w[2], -1, 1));
}
function makeRingPoint() {
  const S = BYID.get(699); if (!S || !S.M) return null;
  const f = ringFrame(S), sun = vnorm(vscl(S.pos, -1));
  const sp = vnorm(vsub(sun, vscl(f.n, vdot(sun, f.n)))), az = Math.atan2(vdot(sp, f.e2), vdot(sp, f.e1));
  RINGPT = { id: -699, name: 'Saturn\'s A ring', kind: 'ringpt', R: 0.0025, radii: [0.0025, 0.0025, 0.0025], p: 0.5, parent: 699, r: RP_R, phi0: az + 0.7, t0: state.t, rel: new Float32Array(3), dist: 1 };
  updateRingPoint(); return RINGPT;
}
// fly into the ring: the camera ~25 m out from a boulder, a little above the layer on its sunlit face, Saturn beyond
function flyToRing() {
  const P = RINGPT || makeRingPoint(); if (!P) return;
  updateRingPoint();
  const S = BYID.get(699), up = 1;
  flyTo(P, 0.045, 4.5, [0.80, -0.25, up * 0.55]);
  // the flight runs in the ring's frame: the start angles re-expressed in it
  const cp = Math.cos(fly.aP), v = [cp * Math.cos(fly.aY), cp * Math.sin(fly.aY), Math.sin(fly.aP)];
  const aY = Math.atan2(vdot(v, P.ep), vdot(v, P.er)), aP = Math.asin(clamp(vdot(v, P.n), -1, 1));
  const lk = vnorm([0.80, -0.25, up * 0.55]), bY = Math.atan2(lk[1], lk[0]), dY = ((bY - aY + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  fly.aY = aY; fly.aP = aP; fly.bY = aY + dY; fly.bP = Math.asin(lk[2]); cam.yaw = aY; cam.pitch = aP;
  state.sel = S; openInfo(S);
}
// Saturn's shadow on the point (an ellipsoid between it and the Sun)
function inSaturnShadow(P, S) {
  const L = vnorm(vscl(P, -1)), Mt = mT(S.M), d = vsub(P, S.pos);
  const o = mv(Mt, d).map((x, i) => x / S.radii[i]), v = mv(Mt, L).map((x, i) => x / S.radii[i]);
  const a = vdot(v, v), b = vdot(o, v), c = vdot(o, o) - 1, h = b * b - a * c;
  return h > 0 && -b - Math.sqrt(h) > 0 ? 0 : 1;
}
function ringParticlesActive() {
  if (!RINGPT || layers.rings === false) return false;
  if (!(cam.target === RINGPT || (fly && fly.b === RINGPT))) return false;
  const d = vsub(cam.C, RINGPT.pos); return Math.abs(vdot(d, RINGPT.n)) < 3 && vlen(d) < 20;
}
function drawRingParticles(B) {
  if (!ringParticlesActive()) return;
  const S = BYID.get(699), P = RINGPT, d = vsub(B.C, P.pos);
  const cl = [vdot(d, P.er) * 1000, vdot(d, P.ep) * 1000, vdot(d, P.n) * 1000];
  const sun = vnorm(vscl(P.pos, -1)), Ls = [vdot(sun, P.er), vdot(sun, P.ep), vdot(sun, P.n)];
  const ring = RINGS.saturn, x = (P.r - ring.Rin) / (ring.Rout - ring.Rin);
  const tau = ring.hiData ? ring.hiData[Math.round(x * (ring.hiData.length - 1))] : 0.6;
  const ci = Math.round(x * (ring.colData.length / 4 - 1)) * 4, alb = [0, 1, 2].map(k => ring.colData[ci + k] / 255 * 0.62);
  const sinr = Math.min(1, S.R / P.r), lit = 0.5 * (1 + vdot(vnorm(vscl(S.pos, -1)), P.er));
  gl.useProgram(P_RINGP.p); const u = P_RINGP.u;
  gl.uniform3fv(u.uR, B.R); gl.uniform3fv(u.uU, B.U); gl.uniform3fv(u.uF, B.F); gl.uniform2f(u.uTan, Math.tan(cam.fov / 2) * W / H, Math.tan(cam.fov / 2));
  gl.uniformMatrix3fv(u.uLoc, false, new Float32Array([P.er[0], P.ep[0], P.n[0], P.er[1], P.ep[1], P.n[1], P.er[2], P.ep[2], P.n[2]]));
  gl.uniform3fv(u.uCam, cl); gl.uniform3fv(u.uLs, Ls); gl.uniform1f(u.uWs, P.ws || 1); gl.uniform1f(u.uSatE, 0.5 * sinr * sinr * lit);
  gl.uniform1f(u.uE, Math.pow(AU / vlen(P.pos), 2)); gl.uniform1f(u.uPre, state.pre); gl.uniform1f(u.uTau, tau); gl.uniform3fv(u.uAlb, alb);
  gl.uniform1f(u.uSun, inSaturnShadow(P.pos, S)); gl.uniform1f(u.uFar, 1500); gl.uniform1f(u.uPx, 2 * Math.tan(cam.fov / 2) / H);
  gl.disable(gl.DEPTH_TEST); gl.blendFunc(gl.ONE, gl.SRC_ALPHA);
  quad();
  gl.enable(gl.DEPTH_TEST);
}
