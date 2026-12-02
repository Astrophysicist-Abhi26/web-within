// ---------------------------------------------------------------- atmospheres: precomputed transmittance and multiple scattering
// Per atmosphere, two small tables made on the GPU when the world first comes into view (Bruneton & Neyret 2008, in the form
// of Hillaire 2020): the transmittance from any height and direction to space, T(r, mu) (Bruneton's parameterisation,
// 256 x 64), and the light scattered any number of times, Psi_ms(h, mu_s) (32 x 32): second-order light L2 from an
// isotropic integral over all directions, and f_ms, the fraction re-scattered, summed as the series 1 + f + f^2 ... = 1/(1 - f).
const ATMO_GLSL = `
uniform vec4 uA0; uniform vec3 uBR; uniform vec3 uBM; uniform vec3 uAM; uniform vec4 uA1; uniform vec3 uOZ; uniform float uGAlb;
vec3 densAt(float h) { return vec3(exp(-h / uA0.z), exp(-h / uA0.w), max(0.0, 1.0 - abs(h - uA1.y) / max(uA1.z, 1.0))); }
vec3 extinct(vec3 d) { return uBR * d.x + (uBM + uAM) * d.y + uOZ * d.z; }
vec2 raySph(vec3 ro, vec3 rd, float R) { float b = dot(ro, rd); vec3 pm = ro - rd * b; float h = R * R - dot(pm, pm); if (h < 0.0) return vec2(1e30, -1e30); h = sqrt(h); return vec2(-b - h, -b + h); }
float distTop(float r, float mu) { return max(0.0, -r * mu + sqrt(max(0.0, r * r * (mu * mu - 1.0) + uA0.y * uA0.y))); }
`;
const FS_TRLUT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o;` + ATMO_GLSL + `
void main() {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg);
  float rho = H * vUV.y, r = sqrt(rho * rho + Rg * Rg), dmin = Rt - r, dmax = rho + H, d = dmin + vUV.x * (dmax - dmin);
  float mu = d == 0.0 ? 1.0 : clamp((H * H - rho * rho - d * d) / (2.0 * r * d), -1.0, 1.0);
  vec3 acc = vec3(0.0); const int N = 48; float ds = d / float(N);
  for (int i = 0; i < N; i++) { float s = ds * (float(i) + 0.5); float ri = sqrt(r * r + s * s + 2.0 * r * mu * s); acc += densAt(ri - Rg) * ds; }
  o = vec4(exp(-extinct(acc)), 1.0);
}`;
const FS_MSLUT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uTr;` + ATMO_GLSL + `
vec3 trans(float r, float mu) {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg), rho = sqrt(max(0.0, r * r - Rg * Rg));
  float d = distTop(r, mu), dmin = Rt - r, dmax = rho + H;
  return texture(uTr, vec2((d - dmin) / max(dmax - dmin, 1e-6), rho / H)).rgb;
}
void main() {
  float Rg = uA0.x, Rt = uA0.y, h = vUV.y * (Rt - Rg), r = Rg + h, mus = vUV.x * 2.0 - 1.0;
  vec3 ro = vec3(0.0, 0.0, r), L = vec3(sqrt(max(0.0, 1.0 - mus * mus)), 0.0, mus);
  vec3 L2 = vec3(0.0), fms = vec3(0.0);
  const int ND = 64, NS = 24;
  for (int k = 0; k < ND; k++) {                           // a Fibonacci sphere of directions
    float z = 1.0 - (float(k) + 0.5) * 2.0 / float(ND), ph = float(k) * 2.39996323, sz = sqrt(1.0 - z * z);
    vec3 rd = vec3(sz * cos(ph), sz * sin(ph), z);
    vec2 tg = raySph(ro, rd, Rg), tt = raySph(ro, rd, Rt);
    bool ground = tg.x > 0.0; float tmax = ground ? tg.x : max(tt.y, 0.0);
    float ds = tmax / float(NS); vec3 T = vec3(1.0);
    for (int i = 0; i < NS; i++) {
      vec3 p = ro + rd * (ds * (float(i) + 0.5)); float rp = length(p); vec3 d = densAt(rp - Rg);
      vec3 sig = uBR * d.x + uBM * d.y, ext = extinct(d), Ts = exp(-ext * ds);
      float muS = dot(p, L) / rp;
      vec2 tgs = raySph(p, L, Rg); float vis = (tgs.y > 0.0 && tgs.x > 0.0 && tgs.x < 1e29) ? 0.0 : 1.0;
      vec3 Tsun = trans(rp, muS) * vis;
      vec3 S = sig * Tsun / (4.0 * PI), Sint = (S - S * Ts) / max(ext, vec3(1e-9));
      L2 += T * Sint; fms += T * (sig - sig * Ts) / max(ext, vec3(1e-9));
      T *= Ts;
    }
    if (ground) { vec3 pg = ro + rd * tmax; float muG = dot(normalize(pg), L); L2 += T * trans(Rg, muG) * max(muG, 0.0) * uGAlb / PI; }
  }
  L2 /= float(ND); fms /= float(ND);
  o = vec4(L2 / (1.0 - fms), 1.0);
}`;
const P_TRLUT = prog(VS_QUAD, GLSL_HEAD + FS_TRLUT.replace('#version 300 es\nprecision highp float;', '')), P_MSLUT = prog(VS_QUAD, GLSL_HEAD + FS_MSLUT.replace('#version 300 es\nprecision highp float;', ''));
function atmoUniforms(u, b, atm) {
  const R0 = b.R + (b.cloudTop || 0);
  gl.uniform4f(u.uA0, R0, R0 + atm.top, atm.hR, atm.hM); gl.uniform3fv(u.uBR, atm.bR); gl.uniform3fv(u.uBM, atm.bM); gl.uniform3fv(u.uAM, atm.aM);
  gl.uniform4f(u.uA1, atm.g, atm.ozH || 25, atm.ozW || 15, 1); gl.uniform3fv(u.uOZ, atm.oz || [0, 0, 0]);
  if (u.uGAlb) gl.uniform1f(u.uGAlb, atm.ground ?? Math.min(0.6, b.p));
}
function atmoLUT(b) {
  const atm = b.atmo; if (!atm || !HDR) return null;
  if (atm._lut) return atm._lut;
  const tr = target(256, 64, gl.LINEAR), ms = target(32, 32, gl.LINEAR);
  gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
  gl.bindFramebuffer(gl.FRAMEBUFFER, tr.f); gl.viewport(0, 0, 256, 64); gl.useProgram(P_TRLUT.p); atmoUniforms(P_TRLUT.u, b, atm); quad();
  gl.bindFramebuffer(gl.FRAMEBUFFER, ms.f); gl.viewport(0, 0, 32, 32); gl.useProgram(P_MSLUT.p); atmoUniforms(P_MSLUT.u, b, atm);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tr.t); gl.uniform1i(P_MSLUT.u.uTr, 0); quad();
  for (const t of [tr.t, ms.t]) { gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  atm._lut = { tr: tr.t, ms: ms.t };
  return atm._lut;
}
