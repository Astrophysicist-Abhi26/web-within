// ---------------------------------------------------------------- programs
const VS_STAR = `#version 300 es
${COMMON}
${LOS}
layout(location = 0) in vec4 a0; layout(location = 1) in vec4 a1;
uniform mat4 uVP; uniform vec3 uCam; uniform float uPxSr, uFocal, uGain, uLosN, uFar, uNeb;
uniform float uB8, uTanP, uYoung;
out vec3 vC; out float vSig; flat out float vNeb;
void main() {
  int pop = int(a1.z); float resp = fract(a1.z);
  float Te = floor(a1.w), L = pow(10.0, fract(a1.w) * 10.0 - 2.0), alpha = 1.0, rad = 0.0;
  if (pop != 3 && pop != 5) L *= uFP / 0.45;          // the old populations' particles carry the share uFP of their light
  vec3 p;
  if (pop <= 1) {                               // the disc: epicycles (B&T 3.91, 3.93a) + forced spiral response (3.147)
    float Rg = a0.x; vec4 f = freq(Rg);
    float ph = f.y * MYR * uT + a0.w, gam = 2.0 * f.x / max(f.y, 1.0);
    float bg = a0.y + f.x * MYR * uT;
    float R = Rg + a0.z * cos(ph), b = bg - gam * a0.z / Rg * sin(ph);
    float th = 2.0 * (bg - OMP * MYR * uT - uB8) + 2.0 * log(Rg / 8.0) / uTanP;
    float k = 2.0 / (Rg * uTanP), amp = smoothstep(2.5, 4.0, Rg) * (1.0 - smoothstep(12.0, 15.0, Rg));
    R -= min(0.34 * resp, 0.45) / k * amp * sin(th);
    float z = a1.x * cos(freq(R).z * MYR * uT + a1.y);
    p = vec3(polar(R, b), z + warpZ(R, b));
  } else if (pop == 2) {                        // the bar: x1 loops in the frame rotating at Omega_b
    float a = a0.x; vec4 f = freq(a);
    float th = a0.y + (f.x - OMB) * MYR * uT, bb = BAR0 + OMB * MYR * uT;
    vec2 xb = vec2(a * cos(th), a * a0.z * sin(th));
    p = vec3(xb.x * polar(1.0, bb) + xb.y * polar(1.0, bb + 0.5 * PI), a1.x * cos(0.7 * f.z * MYR * uT + a1.y));
  } else if (pop == 3 || pop == 5) {            // young stars and HII regions: born on the arm, carried by Omega(R)
    float Rb = a0.x, age = mod(a0.z + uT, a0.w), tb = uT - age; vec4 f = freq(Rb);
    float b = a0.y + OMP * MYR * tb + f.x * MYR * age;
    float z = a1.x * cos(f.z * MYR * age + a1.y);
    p = vec3(polar(Rb, b), z + warpZ(Rb, b));
    alpha = smoothstep(0.0, 1.0, age) * (1.0 - smoothstep(a0.w * 0.85, a0.w, age));
    if (pop == 3) { L *= pow((age + 2.0) / 10.0, -1.0) * uYoung; Te = mix(Te, min(Te, 6500.0), smoothstep(40.0, 180.0, age)); }
    else { alpha *= uNeb; rad = 0.003 + 0.06 * fract(a1.z) * (0.8 + 0.4 * age / a0.w); }
  } else {                                       // the stellar halo
    p = vec3(polar(a0.x, a0.y), a0.z);
  }
  vec3 dv = p - uCam; float dk = length(dv), dpc = dk * 1000.0;
  vec4 cp = uVP * vec4(p, 1.0);
  if (cp.w <= 1e-9 || alpha < 0.001) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  // each particle stands for a cluster's worth of light; close up it would be a false super-star, so it fades below ~120 pc
  float near = pop == 5 ? smoothstep(0.015, 0.08, dk) : smoothstep(0.03, 0.16, dk) * uFar;   // a nebula fades as you enter it
  if (alpha * near < 0.001) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  float tau = uDust > 0.5 ? losTau(uCam, p, int(uLosN)) : 0.0;
  vec3 col = (pop == 5) ? vec3(1.0, 0.27, 0.40) * 1.6 : texture(uBB, vec2((log(Te / 1500.0) / log(40000.0 / 1500.0) * 255.0 + 0.5) / 256.0, 0.5)).rgb;
  float flux = L / (4.0 * PI * dpc * dpc);                    // Lsun / pc^2
  vec3 I = col * flux / uPxSr * alpha * near * exp(-tau * RED) * uGain;   // surface brightness in a one-pixel footprint
  float sig = 0.75;
  if (pop == 5) { float rpx = rad / dk * uFocal; sig = max(0.75, rpx * 0.6); }
  gl_PointSize = min(2.0 * ceil(3.0 * sig) + 1.0, 96.0);
  vSig = sig; vC = I; vNeb = pop == 5 ? 1.0 + fract(a0.y * 13.7) : 0.0;
  gl_Position = cp;
}`;
const FS_STAR = `#version 300 es
precision highp float; precision highp sampler3D;
uniform sampler3D uNoise;
in vec3 vC; in float vSig; flat in float vNeb; out vec4 o;
void main() {
  vec2 d = (gl_PointCoord - 0.5) * (2.0 * ceil(3.0 * vSig) + 1.0);
  float r2 = dot(d, d), g = exp(-0.5 * r2 / (vSig * vSig)) / (6.2832 * vSig * vSig);
  if (vNeb > 0.5) {                     // an HII region: ionised gas in a turbulent cloud, bright rims and dark globules
    vec3 q = vec3(gl_PointCoord * 1.7, vNeb * 0.37);
    float n = texture(uNoise, q).g * 0.65 + texture(uNoise, q * 3.1).r * 0.35;
    g *= clamp(0.15 + 2.4 * pow(n, 2.2), 0.0, 3.0);
  }
  o = vec4(vC * g, 1.0);
}`;
const FS_VOL = `#version 300 es
${COMMON}
in vec2 vUV; out vec4 o;
uniform vec3 uCam, uR, uU, uF; uniform vec2 uTan, uOff; uniform float uSteps, uFrame, uGlow, uPixAng, uNear;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uFrame * 0.6180339) * 43758.5453); }
const vec3 RED = vec3(0.83, 1.0, 1.21);
void main() {
  vec2 n = vUV * 2.0 - 1.0 + uOff;            // uOff: a sub-pixel jitter of the ray, so still frames refine the edges
  vec3 d = normalize(uF + n.x * uTan.x * uR + n.y * uTan.y * uU);
  // the bounding volume: |z| < 4 kpc (the bulge, thick disc, warp) and R < 21 kpc (the map)
  const float ZB = 4.0, RB = 21.0;
  float t0 = 0.0, t1 = 1e9;
  if (abs(d.z) > 1e-7) { float ta = (-ZB - uCam.z) / d.z, tb = (ZB - uCam.z) / d.z; t0 = max(t0, min(ta, tb)); t1 = min(t1, max(ta, tb)); }
  else if (abs(uCam.z) > ZB) { o = vec4(0.0); return; }
  float A = dot(d.xy, d.xy), B = dot(uCam.xy, d.xy), Cc = dot(uCam.xy, uCam.xy) - RB * RB, disc = B * B - A * Cc;
  if (disc <= 0.0 || A < 1e-12) { if (Cc > 0.0) { o = vec4(0.0); return; } }
  else { float sq = sqrt(disc); t0 = max(t0, (-B - sq) / A); t1 = min(t1, (-B + sq) / A); }
  if (t1 <= t0) { o = vec4(0.0); return; }
  int N = int(uSteps); float jit = hash(gl_FragCoord.xy);
  bool inside = abs(uCam.z) < 1.5 && length(uCam.xy) < RB;
  // samples: from inside the disc, logarithmic in distance (fine near you, coarse far away); from outside, dense
  // around the mid-plane crossing (a sinh map with a 0.2-kpc scale height) so the thin dust layer is never stepped over
  float tc = abs(d.z) > 1e-7 ? clamp(-uCam.z / d.z, t0, t1) : 0.5 * (t0 + t1);
  float lam = clamp(0.2 / max(abs(d.z), 1e-3), 0.05, 1e4);
  float sa = asinh((t0 - tc) / lam), sb = asinh((t1 - tc) / lam);
  float la = log(max(t0, uNear)), lb = log(t1);
  float kfp = uPixAng / sqrt(max(abs(d.z), 0.02));
  vec3 C = vec3(0.0), T = vec3(1.0);
  for (int i = 0; i < 160; i++) { if (i >= N) break;
    float u = (float(i) + jit) / float(N), t, dt;
    if (inside) { t = exp(mix(la, lb, u)); dt = t * (lb - la) / float(N); }
    else { float s = mix(sa, sb, u); t = tc + lam * sinh(s); dt = lam * cosh(s) * (sb - sa) / float(N); }
    vec3 p = uCam + d * t; vec4 m = mapAt(mapQ(p.xy), t * kfp);
    vec3 j = uGlow * lightRho(p, m);
    float dtau = uDust * dustRho(p, m) * dt;
    vec3 att = exp(-dtau * RED);
    vec3 w = dtau > 1e-4 ? (1.0 - att) / (dtau * RED) : vec3(1.0);   // emission within a step, dimmed by that step's dust
    C += T * j * w * dt * (1000.0 / (4.0 * PI));
    T *= att; if (T.g < 0.002) break;
  }
  o = vec4(C, 1.0);
}`;
const FS_COPY = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; void main() { o = texture(uS, vUV); }`;
// bloom: the glare of a camera's optics, a small share of the light spread by a mip pyramid
const FS_DOWN = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; uniform vec2 uPx;
void main() { vec3 c = texture(uS, vUV).rgb * 0.5;
  c += 0.125 * (texture(uS, vUV + uPx * vec2(-1, -1)).rgb + texture(uS, vUV + uPx * vec2(1, -1)).rgb + texture(uS, vUV + uPx * vec2(-1, 1)).rgb + texture(uS, vUV + uPx * vec2(1, 1)).rgb);
  o = vec4(min(c, vec3(6e4)), 1.0); }`;
const FS_UP = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; uniform vec2 uPx;
void main() { vec3 c = vec3(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) c += texture(uS, vUV + uPx * vec2(x, y)).rgb * (x == 0 && y == 0 ? 4.0 : (x == 0 || y == 0 ? 2.0 : 1.0));
  o = vec4(c / 16.0, 1.0); }`;
const FS_LUM = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS;
void main() { vec3 c = texture(uS, vUV).rgb; float l = dot(c, vec3(0.2126, 0.7152, 0.0722)), w = 1e-4 + clamp(l / 0.05, 0.0, 1.0);
  o = vec4(w * log(l + 1e-4), w, 0.0, 1.0); }      // the eye meters the lit part of the view; empty sky does not count`;
const FS_ADAPT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uL, uPrev; uniform float uK, uLvl;
void main() { vec2 m = textureLod(uL, vec2(0.5), uLvl).rg; float cur = m.x / max(m.y, 1e-6), prev = texture(uPrev, vec2(0.5)).r; o = vec4(mix(prev, cur, uK), 0.0, 0.0, 1.0); }`;
const FS_TONE = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS, uBl, uAd; uniform float uBias, uBloom, uManual, uBeta, uFixEx, uFixW;
void main() {
  float la = texture(uAd, vec2(0.5)).r;
  // seen from outside, the Galaxy has a fixed exposure: its surface brightness is the same from any distance, and the
  // light of the map comes out as in ESA's picture; from inside, the eye adapts to what it sees
  float ex = uManual > 0.0 ? uManual : exp(mix(log(clamp(0.012 / exp(la), 1e-6, 4e3)), log(uFixEx), uFixW));
  vec3 c = mix(texture(uS, vUV).rgb, texture(uBl, vUV).rgb, uBloom) * ex * exp2(uBias);
  // the asinh stretch astronomers use for galaxy images (Lupton et al. 2004): linear when faint, logarithmic when
  // bright, applied to the intensity so colours keep their hue; then a soft shoulder into white
  float I = max((c.r + c.g + c.b) / 3.0, 1e-8), beta = uBeta;
  float f = asinh(I / beta) / asinh(1.0 / beta);
  c = c * (f / I);
  float m = max(c.r, max(c.g, c.b)); if (m > 1.0) c = mix(c / m, vec3(1.0), clamp((m - 1.0) * 0.6, 0.0, 1.0));
  c = clamp(c, 0.0, 1.0);
  c = mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  o = vec4(c, 1.0);
}`;
const MAPU = ['uLin', 'uLout', 'uTin', 'uTout', 'uBarS', 'uTurb', 'uDustK', 'uNucG'];
const P_STAR = prog(VS_STAR, FS_STAR, ['uFreq', 'uBB', 'uNoise', 'uT', 'uDust', 'uVP', 'uCam', 'uPxSr', 'uFocal', 'uGain', 'uLosN', 'uFar', 'uNeb', 'uB8', 'uTanP', 'uYoung', 'uFP', ...MAPU]);
const P_VOL = prog(VS_QUAD, FS_VOL, ['uFreq', 'uBB', 'uNoise', 'uT', 'uDust', 'uCam', 'uR', 'uU', 'uF', 'uTan', 'uOff', 'uSteps', 'uFrame', 'uGlow', 'uFP', 'uRes', 'uResF', 'uPixAng', 'uNear', ...MAPU]);
const P_COPY = prog(VS_QUAD, FS_COPY, ['uS']), P_DOWN = prog(VS_QUAD, FS_DOWN, ['uS', 'uPx']), P_UP = prog(VS_QUAD, FS_UP, ['uS', 'uPx']);
const P_LUM = prog(VS_QUAD, FS_LUM, ['uS']), P_ADAPT = prog(VS_QUAD, FS_ADAPT, ['uL', 'uPrev', 'uK', 'uLvl']), P_TONE = prog(VS_QUAD, FS_TONE, ['uS', 'uBl', 'uAd', 'uBias', 'uBloom', 'uManual', 'uBeta', 'uFixEx', 'uFixW']);
function bindCommon(P) {
  const T = (unit, target, tex, name) => { if (!P.u[name]) return; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, tex); gl.uniform1i(P.u[name], unit); };
  T(0, gl.TEXTURE_2D, freqTex, 'uFreq'); T(2, gl.TEXTURE_2D, bbTex, 'uBB'); T(3, gl.TEXTURE_3D, noiseTex, 'uNoise');
  T(5, gl.TEXTURE_2D, MAP.Lin, 'uLin'); T(6, gl.TEXTURE_2D, MAP.Lout, 'uLout'); T(7, gl.TEXTURE_2D, MAP.Tin, 'uTin'); T(8, gl.TEXTURE_2D, MAP.Tout, 'uTout'); T(9, gl.TEXTURE_2D, barSTex, 'uBarS');
  gl.uniform1f(P.u.uT, state.t); gl.uniform1f(P.u.uDust, layers.dust ? 1 : 0); gl.uniform1f(P.u.uFP, fpShare());
  if (P.u.uTurb) gl.uniform1f(P.u.uTurb, turbAmt()); if (P.u.uDustK) gl.uniform1f(P.u.uDustK, state.dustK);
  if (P.u.uNucG) gl.uniform1f(P.u.uNucG, sstep(Math.log10(3e-4), Math.log10(4e-3), Math.log10(Math.max(cam.D, 1e-12))));
  if (P.u.uRes) { const L0 = state.lev && state.lev[0], a = layers.stars ? 1 - farness() : 0; gl.uniform4f(P.u.uRes, cam.T[0], cam.T[1], cam.T[2], L0 ? L0.r : 0); gl.uniform1f(P.u.uResF, L0 ? Math.min(0.92, L0.frac) * a : 0); }
}
