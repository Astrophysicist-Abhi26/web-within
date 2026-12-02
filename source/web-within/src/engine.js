(() => {
'use strict';
const $ = id => document.getElementById(id);
const canvas = $('gl');
const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, premultipliedAlpha: false, powerPreference: 'high-performance', depth: true });
if (!gl) { const d = document.createElement('div'); d.className = 'msg'; d.innerHTML = '<p class="gutter">This page draws with WebGL2, which this browser does not offer.<br>Try a current version of Chrome, Safari, Firefox or Edge.</p>'; document.body.appendChild(d); return; }

// ======================= GL helpers =======================
function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) + '\n' + src.slice(0, 600)); return s; }
function program(vs, fs, names) {
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; for (const n of names) u[n] = gl.getUniformLocation(p, n); return { p, u };
}
gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
// every 3-D program: view = uR * (p - uC); screen = view.xy / uS (device px), orthographic
const CAM = `#version 300 es
precision highp float;
uniform mat3 uR; uniform vec3 uC; uniform float uS; uniform vec2 uRes;
vec3 toView(vec3 p) { return uR * (p - uC); }
vec4 clipOf(vec2 v) { return vec4(v / (0.5 * uRes), 0.0, 1.0); }
`;
const CAMU = ['uR', 'uC', 'uS', 'uRes'];
// World 1: the simulated web, a periodic map on the plane z = 0 of the box, found per pixel along the line of sight
const progMap = program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`,
`#version 300 es
precision highp float;
uniform sampler2D uMap, uMap1, uLut; uniform mat3 uRT; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uA;
uniform vec4 uEnc; uniform float uBox; uniform vec4 uL1; uniform float uL1a; uniform float uDisp0;
out vec4 o;
float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
void main(){
  vec2 f = gl_FragCoord.xy - 0.5 * uRes;
  vec3 org = uC + uRT * vec3(f * uS, 0.0);
  vec3 d = uRT * vec3(0.0, 0.0, 1.0);
  float face = abs(d.z); if (face < 0.04) discard;
  vec3 p = org + d * (-org.z / d.z);
  vec2 uv = vec2(p.x / uBox, 1.0 - p.y / uBox);
  float v = texture(uMap, uv).r;
  if (uL1a > 0.0) {
    vec2 w = vec2(mod(p.x - uL1.x + 0.5 * uBox, uBox) - 0.5 * uBox, mod(p.y - uL1.y + 0.5 * uBox, uBox) - 0.5 * uBox) / uL1.z + 0.5;
    if (all(greaterThan(w, vec2(0.0))) && all(lessThan(w, vec2(1.0)))) {
      vec2 e = min(w, 1.0 - w); float a = smoothstep(0.0, 0.06, min(e.x, e.y)) * uL1a;
      v = mix(v, texture(uMap1, vec2(w.x, 1.0 - w.y)).r, a);
    }
  }
  v += (hash(gl_FragCoord.xy) - 0.5) / 255.0;
  float ld = uEnc.x + v * (uEnc.y - uEnc.x);
  float t = clamp((ld - uEnc.z) / (uEnc.w - uEnc.z), 0.0, 1.0);
  o = vec4(texture(uLut, vec2(t * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb * uA * smoothstep(0.04, 0.35, face), 1.0);
}`, ['uMap', 'uMap1', 'uLut', 'uRT', 'uC', 'uS', 'uRes', 'uA', 'uEnc', 'uBox', 'uL1', 'uL1a']);
// textured parallelogram in 3-D: centre + two half-axes, additive, optional feather and a cut-out where a finer level takes over
const progQuad = program(CAM + `
uniform vec3 uP, uU, uV; uniform vec2 uP2, uH2;
out vec2 vT; out vec2 vW;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vec3 p = uP + q.x * uU + q.y * uV; vT = q * 0.5 + 0.5; vW = uP2 + q * uH2;
  gl_Position = clipOf(toView(p).xy / uS); }`,
`#version 300 es
precision highp float;
uniform sampler2D uTex; uniform float uA; uniform float uFeather; uniform vec4 uCut; uniform float uCutA;
uniform sampler2D uDustT; uniform float uDustOn;     // a light map stored without its dust (the volume puts it back): darken it here
in vec2 vT; in vec2 vW; out vec4 o;
float box(vec2 p, vec4 c){ vec2 d = abs(p - c.xy) / c.z; float m = max(d.x, d.y); return 1.0 - smoothstep(1.0 - c.w, 1.0, m); }
void main(){
  vec3 col = texture(uTex, vec2(vT.x, 1.0 - vT.y)).rgb;
  if (uDustOn > 0.0) { float tq = texture(uDustT, vec2(vT.x, 1.0 - vT.y)).r; col *= 0.5 * (1.0 + exp(-4.0 * tq * tq)); }
  float e = 1.0;
  if (uFeather > 0.0) { vec2 d = min(vT, 1.0 - vT); e = smoothstep(0.0, uFeather, min(d.x, d.y)); }
  float cut = uCutA > 0.0 ? 1.0 - uCutA * box(vW, uCut) : 1.0;
  o = vec4(col * uA * e * cut, 1.0);
}`, [...CAMU, 'uP', 'uU', 'uV', 'uP2', 'uH2', 'uTex', 'uA', 'uFeather', 'uCut', 'uCutA', 'uDustT', 'uDustOn']);
// instanced sprites: glows, stars, NFW haloes, galaxies, packed catalogues
const progPts = program(CAM + `
layout(location=0) in vec3 aPos; layout(location=1) in float aSize; layout(location=2) in vec4 aCol; layout(location=3) in float aKind;
uniform float uMinPx, uMaxPx, uPxSize, uGain, uLmin, uPack;
uniform vec3 uSlab;       // soft slab in view depth: centre, sigma (off when <= 0), floor
uniform float uNear;      // depth in front of the pivot beyond which nothing is drawn (the camera's own position)
uniform sampler2D uPal;   // Teff palette for packed Gaia stars
out vec2 vQ; out vec4 vCol; out float vKind;
vec2 galLook(float l, float rphys) {   // log10 L_K and physical half-size in device px -> sprite radius, brightness
  float rpt = clamp(1.2 + 0.9 * (l - 10.3), 1.1, 3.4) * uPxSize;
  float res = smoothstep(0.8, 2.6, rphys / uPxSize);
  float apt = clamp(0.30 + 0.42 * (l - 10.5), 0.07, 1.15);
  float aph = clamp(0.55 * pow(10.0, 0.5 * (l - 11.0)), 0.05, 1.6);
  return vec2(min(max(rphys * 2.4, rpt), uMaxPx), mix(apt, aph, res));
}
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float r; vec4 col = aCol; float kind = aKind;
  vec3 v = toView(aPos * uPack);
  if (aKind > 10.5) {                 // a resolved star of a nearby galaxy: aSize = (log10 L + 6) * 20, colour index into the Teff palette
    float l = aSize / 20.0 - 6.0;
    r = clamp(0.8 + 0.28 * (l - 3.0), 0.7, 2.4) * uPxSize;
    col = vec4(texture(uPal, vec2(aCol.r * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb, clamp(0.05 * pow(10.0, 0.32 * (l - 3.0)), 0.012, 1.1) * uGain);
    kind = 1.0;
  } else if (aKind > 9.5) {           // a thin ring marker of fixed screen size (exoplanet hosts)
    r = -aSize * uPxSize; col.a = aCol.a * uGain; kind = 10.0;
  } else if (aKind > 8.5) {           // small body from the Minor Planet Center: aSize = (H + 2) * 8, orbit class in aCol.r
    float Hm = aSize / 8.0 - 2.0; int cl = int(aCol.r * 255.0 + 0.5);
    vec3 cc = cl == 0 ? vec3(1.0, 0.66, 0.42) : cl == 2 ? vec3(0.95, 0.86, 0.6) : cl == 3 ? vec3(0.78, 0.92, 0.62) : cl == 4 ? vec3(0.82, 0.76, 0.98) : cl >= 5 ? vec3(0.62, 0.76, 1.0) : vec3(0.84, 0.8, 0.74);
    r = 1.5 * uPxSize; col = vec4(cc, clamp(pow(10.0, -0.1 * (Hm - 11.0)), 0.15, 1.0) * uGain * (cl == 1 ? 1.0 : (cl >= 4 ? 4.0 : 1.6))); kind = 1.0;
  } else if (aKind > 7.5) {           // Gaia star: aSize = (log10 L + 6) * 20, colour index into the Teff palette
    float l = aSize / 20.0 - 6.0;
    r = clamp(1.1 + 0.7 * (l + 1.0), 0.95, 8.0) * uPxSize;
    col = vec4(texture(uPal, vec2(aCol.r * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb, l < uLmin ? 0.0 : clamp(0.42 + 0.22 * (l + 1.0), 0.16, 2.2) * uGain);
    kind = 1.0;
  } else if (aKind > 6.5) {           // 2MRS galaxy: aSize = (log10 L_K - 8) * 40, warmth in aCol.r
    float l = aSize / 40.0 + 8.0;
    vec2 g = galLook(l, 0.05 * pow(10.0, 0.33 * (l - 11.0)) / uS);
    r = g.x; col = vec4(mix(vec3(0.74, 0.83, 1.0), vec3(1.0, 0.83, 0.62), aCol.r), g.y * uGain);
    kind = 6.0;
  } else if (aKind > 4.5 && aKind < 5.5) {   // HYG star: aSize = (log10 L + 6) * 20, rgb in aCol
    float l = aSize / 20.0 - 6.0;
    r = clamp(0.9 + 0.9 * l, 0.8, 9.0) * uPxSize;
    col.a = l < uLmin ? 0.0 : clamp(0.2 + 0.3 * l, 0.06, 2.5) * uGain;
    kind = 1.0;
  } else {
    float rpx = aSize > 0.0 ? aSize / uS : -aSize * uPxSize;     // positive size: space units; negative: screen pixels
    r = clamp(rpx, uMinPx, uMaxPx);
    float boost = (aKind < 1.5 && rpx < uMinPx) ? max((rpx * rpx) / (uMinPx * uMinPx), 0.06) : 1.0;   // conserve light below a pixel
    col.a = aCol.a * uGain * boost;
    if (aKind > 5.5) { vec2 g = galLook(11.0 + 2.0 * log(max(aCol.a, 0.05) / 0.55) / log(10.0), rpx); r = g.x; col.a = g.y * uGain; }
  }
  if (uSlab.y > 0.0) { float t = (v.z - uSlab.x) / uSlab.y; col.a *= max(exp(-0.5 * t * t), uSlab.z); }
  col.a *= 1.0 - smoothstep(0.8 * uNear, uNear, v.z);
  vQ = q; vKind = kind; vCol = col;
  gl_Position = clipOf(v.xy / uS + q * r);
}`,
`#version 300 es
precision highp float;
in vec2 vQ; in vec4 vCol; in float vKind; out vec4 o;
uniform sampler2D uLut; uniform float uA;
vec3 lut(float t){ return texture(uLut, vec2(clamp(t, 0.0, 1.0) * (255.0/256.0) + 0.5/256.0, 0.5)).rgb; }
float nfw(float x){ // projected NFW surface density shape
  if (x < 0.999) return (1.0 - 2.0 / sqrt(1.0 - x * x) * atanh(sqrt((1.0 - x) / (1.0 + x)))) / (x * x - 1.0);
  if (x > 1.001) return (1.0 - 2.0 / sqrt(x * x - 1.0) * atan(sqrt((x - 1.0) / (x + 1.0)))) / (x * x - 1.0);
  return 1.0 / 3.0; }
void main(){
  float r = length(vQ); if (r > 1.0) discard;
  vec3 c; float a;
  if (vKind < 0.5) { a = exp(-r * r * 9.0); c = vCol.rgb; }
  else if (vKind < 1.5) { a = exp(-r * r * 14.0) + 0.06 * exp(-r * r * 3.0); c = vCol.rgb; }
  else if (vKind < 2.5) {
    float conc = vCol.r; float x = max(r * conc, 0.02);
    float v = log(nfw(x) / nfw(conc)) / log(10.0);
    c = lut(v / (vCol.g > 0.0 ? vCol.g : 2.6)); a = smoothstep(1.0, 0.75, r) * smoothstep(0.0, 0.25, v);
    o = vec4(c * a * vCol.a * uA, 1.0); return;
  } else if (vKind < 3.5) { a = smoothstep(1.0, 0.86, r); c = vCol.rgb * (0.55 + 0.45 * sqrt(max(1.0 - r * r, 0.0))); }
  else if (vKind < 4.5) { a = exp(-r * r * 3.0) * (1.0 - r); c = vCol.rgb; }
  else if (vKind > 9.5) { a = smoothstep(0.6, 0.76, r) * smoothstep(1.0, 0.86, r); c = vCol.rgb; }
  else { a = exp(-r * r * 12.0) + 0.14 * exp(-r * r * 3.5) * (1.0 - r); c = vCol.rgb; }
  o = vec4(c * a * vCol.a * uA, 1.0);
}`, [...CAMU, 'uMinPx', 'uMaxPx', 'uPxSize', 'uGain', 'uLmin', 'uPack', 'uLut', 'uA', 'uSlab', 'uPal', 'uNear']);
// lines in 3-D (orbits, boundaries)
const progLine = program(CAM + `
layout(location=0) in vec3 aPos;
void main(){ gl_Position = clipOf(toView(aPos).xy / uS); }`,
`#version 300 es
precision highp float;
uniform vec4 uCol; out vec4 o;
void main(){ o = vec4(uCol.rgb * uCol.a, 1.0); }`, [...CAMU, 'uCol']);
// World 2: flow lines of the Cosmicflows-4 velocity field (packed: int16 x 3, arc length u8 in 4 Mpc, code u8).
// Code k (1-6): the line ends in the basin it starts in (that basin's colour); 20 + k: it starts in basin k but the velocity
// field carries it into another basin (neutral grey: CF4's basins and velocity field disagree there; decision D1, 3 Dec 2026).
// Pulses travel downstream along each line; the Local Group's own line (code 10) is drawn brighter
const progFlow = program(CAM + `
layout(location=0) in vec3 aPos; layout(location=1) in float aS; layout(location=2) in float aB;
uniform float uPack, uNear; uniform vec3 uSlab;
out float vS, vW; flat out int vB;
void main(){
  vec3 v = toView(aPos * uPack);
  vS = aS; vB = int(aB + 0.5);
  float w = 1.0;
  if (uSlab.y > 0.0) { float t = (v.z - uSlab.x) / uSlab.y; w = max(exp(-0.5 * t * t), uSlab.z); }
  vW = (vB == 10 ? 1.0 : w) * (1.0 - smoothstep(0.8 * uNear, uNear, v.z));
  gl_Position = clipOf(v.xy / uS);
}`, `#version 300 es
precision highp float;
in float vS, vW; flat in int vB; out vec4 o;
uniform vec3 uCols[11]; uniform float uA, uTime, uLG;
void main(){
  float a;
  if (vB == 10) a = (0.6 + 0.75 * pow(fract(vS * 0.25 - uTime * 0.09), 6.0)) * uLG;     // a slow, soft pulse along the flow
  else a = 0.12 + 0.26 * pow(fract(vS * 0.125 - uTime * 0.035), 7.0);
  if (vB >= 20) a *= 0.85;                                                                 // lines that leave their basin
  vec3 c = vB >= 20 ? vec3(0.60, 0.62, 0.66) : (vB == 10 ? uCols[10] : mix(uCols[vB], vec3(1.0, 0.95, 0.88), 0.3));
  float k = min(a * vW * uA, 1.0);
  o = vec4(c * k, k);                  // premultiplied 'over': where lines bundle they saturate to their colour, not to white
}`, [...CAMU, 'uPack', 'uNear', 'uSlab', 'uCols', 'uA', 'uTime', 'uLG']);
// World 3: paths of the Local Group's galaxies over the past 2 billion years, from their measured motions
// (packed: int16 x 3 in 0.1 kpc, age u8 with 0 = today, class u8); pulses run along each path toward the galaxy
const progTrail = program(CAM + `
layout(location=0) in vec3 aPos; layout(location=1) in float aT; layout(location=2) in float aC;
uniform float uPack, uNear; uniform float uVis[8];
out float vT, vV; flat out int vC;
void main(){
  vec3 v = toView(aPos * uPack); vT = aT / 255.0; vC = int(aC + 0.5);
  vV = uVis[vC] * (1.0 - smoothstep(0.8 * uNear, uNear, v.z));
  gl_Position = clipOf(v.xy / uS);
}`, `#version 300 es
precision highp float;
in float vT, vV; flat in int vC; out vec4 o;
uniform vec3 uCols[8]; uniform float uA, uTime;
void main(){
  float fade = pow(1.0 - vT, 1.4), boost = vC >= 4 && vC <= 5 ? 2.6 : (vC == 3 ? 1.7 : 1.0);
  float a = fade * boost * (0.40 + 0.32 * pow(fract(vT * 6.0 + uTime * 0.045), 9.0));
  float k = min(a * vV * uA, 1.0);
  o = vec4(uCols[vC] * k, k);
}`, [...CAMU, 'uPack', 'uNear', 'uVis', 'uCols', 'uA', 'uTime']);
// World 2: the envelopes of the basins of attraction, lit at their rims like soap films
const progBasin = program(CAM + `
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aN;
uniform float uPack, uNear; uniform vec3 uSlab; out vec3 vN; out float vR, vZ, vW;
void main(){ vec3 p = aPos * uPack, v = toView(p); vN = uR * aN; vR = length(p); vZ = v.z;
  float t = uSlab.y > 0.0 ? (v.z - uSlab.x) / uSlab.y : 0.0; vW = max(exp(-0.5 * t * t), uSlab.z);
  gl_Position = clipOf(v.xy / uS); }`,
`#version 300 es
precision highp float;
in vec3 vN; in float vR, vZ, vW; out vec4 o;
uniform vec3 uCol; uniform float uA, uRf, uNear;
void main(){
  float f = 1.0 - abs(normalize(vN).z), f4 = f * f * f * f;
  float a = (0.006 + 0.30 * f4 * f4) * vW * (1.0 - smoothstep(0.72 * uRf, uRf, vR)) * (1.0 - smoothstep(0.8 * uNear, uNear, vZ));
  o = vec4(uCol * a * uA, 1.0);
}`, [...CAMU, 'uPack', 'uNear', 'uSlab', 'uCol', 'uA', 'uRf']);
// a disc galaxy as a volume: the face-on maps give the surface brightness and the dust; light and dust are spread
// over height with measured profiles (thin and young discs, a boxy/peanut or classical bulge, a thin dust layer)
// and integrated along each line of sight, front to back, so the disc thickens and its dust lane appears edge-on
const progVol = program(CAM + `
uniform vec3 uCen; uniform float uRb;
out vec2 vXY;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vec3 c = toView(uCen); vXY = c.xy + q * uRb;
  gl_Position = clipOf(vXY / uS); }`,
`#version 300 es
precision highp float;
uniform mat3 uR; uniform vec3 uC; uniform float uS;
uniform vec3 uCen; uniform mat3 uLoc;       // space -> galaxy frame (rows: disc x, disc y, normal)
uniform float uRmax, uH, uRtex, uGain, uDustK, uZt, uZy, uZd, uBar, uBarA, uBulgeR, uClassical, uSteps, uBulgeI;
uniform float uEk, uEg, uDg, uBn, uBb, uBp, uBq, uBarW, uDet, uDetS, uExp;
uniform sampler2D uEmit, uDust, uNoise;
in vec2 vXY; out vec4 o;
float sqr(float x){ return x * x; }
float sech2(float z, float h){ float e = exp(-2.0 * abs(z) / h); return 4.0 * e / ((1.0 + e) * (1.0 + e)) / (2.0 * h); }
void main(){
  mat3 RT = transpose(uR);
  vec3 org = uLoc * (uC + RT * vec3(vXY, 0.0) - uCen);
  vec3 d = uLoc * (RT * vec3(0.0, 0.0, -1.0));
  float t0 = -1e9, t1 = 1e9;
  if (abs(d.z) > 1e-4) { float ta = (-uH - org.z) / d.z, tb = (uH - org.z) / d.z; t0 = min(ta, tb); t1 = max(ta, tb); }
  else if (abs(org.z) > uH) discard;
  float b = dot(org, d), cc = dot(org, org) - uRmax * uRmax, disc = b * b - cc;
  if (disc <= 0.0) discard;
  float sq = sqrt(disc); t0 = max(t0, -b - sq); t1 = min(t1, -b + sq);
  if (t1 <= t0) discard;
  // samples crowd toward the mid-plane, where the thin layers are; a per-pixel offset turns banding into fine grain
  float jit = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  int n = int(uSteps);
  bool warp = abs(d.z) > 0.06;
  float tm = warp ? -org.z / d.z : 0.0, lam = warp ? 0.12 / abs(d.z) : 1.0;
  float wa = warp ? asinh((t0 - tm) / lam) : 0.0, wb = warp ? asinh((t1 - tm) / lam) : 1.0;
  vec3 C = vec3(0.0), T = vec3(1.0);
  const vec3 RED = vec3(0.80, 1.0, 1.25);     // extinction at the R, G, B channels relative to V (Cardelli et al. 1989, R_V = 3.1)
  float cb = cos(uBarA), sb = sin(uBarA);
  for (int i = 0; i < 96; i++) {
    if (i >= n || T.g < 0.01) break;
    float u = (float(i) + jit) / float(n), t, dt;
    if (warp) { float a = wa + u * (wb - wa); t = tm + lam * sinh(a); dt = lam * cosh(a) * (wb - wa) / float(n); }
    else { t = t0 + u * (t1 - t0); dt = (t1 - t0) / float(n); }
    vec3 p = org + d * t;
    vec2 uv = p.xy / (2.0 * uRtex) + 0.5;
    float inMap = (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? 0.0 : 1.0;
    uv.y = 1.0 - uv.y;
    vec3 e = inMap * uEk * pow(texture(uEmit, uv).rgb, vec3(uEg));
    float tau = inMap * uDustK * 4.0 * pow(texture(uDust, uv).r, uDg);
    // the young (thin-layer) share of the light from its colour: the measured maps (sqrt-encoded) mix an old-star colour
    // (1, 0.80, 0.58) and a young one (0.55, 0.70, 1), and (b - r) / g runs from -0.525 to 0.643 between them
    float young = uEg > 1.5 ? clamp(((e.b - e.r) / max(e.g, 1e-6) + 0.525) / 1.168, 0.0, 0.85) : clamp((e.b - e.r) * 2.5 + 0.1, 0.0, 0.85);
    if (uDet > 0.0) {                       // below a map texel: clumps of young stars and filaments of dust (noise, not data)
      vec4 n1 = texture(uNoise, p.xy / uDetS), n2 = texture(uNoise, p.xy / (uDetS * 0.29) + vec2(0.37, 0.61));
      float m1 = (n1.r - 0.5) + 0.6 * (n2.r - 0.5), m2 = (n1.g - 0.5) + 0.6 * (n2.g - 0.5);
      e *= max(0.0, 1.0 + uDet * (0.5 + 2.6 * young) * m1);
      tau *= max(0.0, 1.0 + uDet * 3.0 * m2);
    }
    float xb = cb * p.x + sb * p.y, yb = -sb * p.x + cb * p.y;
    float bul = 0.0, pb = 0.0;
    if (uBarW > 0.0) {                      // a bar thickened into a box/peanut: part of the map's light, spread over height
      bul = uBarW * exp(-sqr(xb / uBar) - sqr(yb / (0.42 * uBar)));
      float zx = 0.5 * min(abs(xb), 0.82 * uBar), s = 0.36;
      pb = 0.5 * (exp(-0.5 * sqr((p.z - zx) / s)) + exp(-0.5 * sqr((p.z + zx) / s))) / (2.5066 * s);
    }
    if (uBulgeI > 0.0) {                    // classical bulge: a 3-D Sersic spheroid (Prugniel & Simien 1997), not in the map
      float rb = max(length(vec3(p.xy, p.z / uBq)) / uBulgeR, 0.03);
      C += T * vec3(1.0, 0.80, 0.58) * uBulgeI * pow(rb, -uBp) * exp(-uBb * pow(rb, uBn)) * dt;
    }
    float pz = (1.0 - bul) * ((1.0 - young) * (0.88 * sech2(p.z, uZt) + 0.12 * exp(-abs(p.z) / (3.0 * uZt)) / (6.0 * uZt)) + young * sech2(p.z, uZy)) + bul * pb;
    C += T * e * pz * dt;
    T *= exp(-tau * sech2(p.z, uZd) * dt * RED);
  }
  // exposure: long edge-on paths are brighter, as in a photograph; a gentle film curve keeps the bulge and lanes readable
  float ex = 0.3 + 0.7 * abs(d.z);
  C = 1.0 - exp(-1.35 * C * ex * uExp);
  C *= uGain;
  o = vec4(C, 1.0);
}`, [...CAMU, 'uCen', 'uRb', 'uLoc', 'uRmax', 'uH', 'uRtex', 'uGain', 'uDustK', 'uZt', 'uZy', 'uZd', 'uBar', 'uBarA', 'uBulgeR', 'uClassical', 'uSteps', 'uEmit', 'uDust', 'uBulgeI', 'uEk', 'uEg', 'uDg', 'uBn', 'uBb', 'uBp', 'uBq', 'uBarW', 'uDet', 'uDetS', 'uExp', 'uNoise']);
// a planet or moon: an oblate spheroid drawn per pixel, lit by the Sun, with its surface map when one is loaded
const progGlobe = program(`#version 300 es
precision highp float;
uniform vec3 uCV; uniform float uRb; uniform float uS; uniform vec2 uRes;
out vec2 vXY;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vXY = q * uRb; gl_Position = vec4((uCV.xy + vXY) / uS / (0.5 * uRes), 0.0, 1.0); }`,
`#version 300 es
precision highp float;
uniform vec3 uCV; uniform float uRad, uFlat, uS; uniform mat3 uV2B;   // view -> body frame
uniform vec3 uSunB; uniform sampler2D uTex, uNight, uPday, uPnight; uniform int uHasTex, uHasNight, uType, uHasPatch; uniform vec3 uAlb, uAtm;
uniform float uAtmW, uGain, uW0, uOpac; uniform vec4 uRing, uPbox; uniform sampler2D uRingTex;
uniform vec3 uMoonB; uniform float uMoonK, uKey, uCityL;     // close to the ground at night: moonlight and city light as on the campus
uniform sampler2D uBlrG; uniform int uHasBlr; uniform vec4 uBlrGeo; uniform float uBlrHalf, uBlrKG;
in vec2 vXY; out vec4 o;
vec3 bspl(sampler2D t, vec2 uv) {          // cubic B-spline from four bilinear lookups (GPU Gems 2, ch. 20)
  vec2 sz = vec2(textureSize(t, 0)), p = uv * sz - 0.5, i = floor(p), f = p - i;
  vec2 w0 = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0, w1 = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0, w3 = f * f * f / 6.0, w2 = 1.0 - w0 - w1 - w3;
  vec2 g0 = w0 + w1, g1 = w2 + w3, h0 = (i - 0.5 + w1 / g0) / sz, h1 = (i + 1.5 + w3 / g1) / sz;
  return g0.y * (g0.x * textureLod(t, h0, 0.0).rgb + g1.x * textureLod(t, vec2(h1.x, h0.y), 0.0).rgb)
       + g1.y * (g0.x * textureLod(t, vec2(h0.x, h1.y), 0.0).rgb + g1.x * textureLod(t, h1, 0.0).rgb);
}
void main(){
  float k = 1.0 - uFlat;
  vec3 ob = uV2B * vec3(vXY, 4.0 * uRad), db = uV2B * vec3(0.0, 0.0, -1.0);
  vec3 os = vec3(ob.xy, ob.z / k), ds = vec3(db.xy, db.z / k);
  float a = dot(ds, ds), b = dot(os, ds), c = dot(os, os) - uRad * uRad, disc = b * b - a * c;
  float rr = length(vXY);
  // the surface point (off the disc: the closest point of the line of sight), found for every pixel so that the
  // texture derivatives are defined right up to the limb
  float t = (-b - sqrt(max(disc, 0.0))) / a;
  vec3 ps = os + ds * t, pb = vec3(ps.xy, ps.z * k);
  float lon = atan(pb.y, pb.x) - uW0, lat = atan(pb.z, k * k * length(pb.xy));     // geodetic latitude, as the maps use
  float u = lon / 6.2831853 + 0.5, ua = fract(u), ub = fract(u + 0.5) - 0.5;      // two parametrisations: one is smooth across the date line
  vec2 uv = vec2(ua, 0.5 - lat / 3.1415927);
  vec2 gx = vec2(abs(dFdx(ua)) <= abs(dFdx(ub)) ? dFdx(ua) : dFdx(ub), dFdx(uv.y));
  vec2 gy = vec2(abs(dFdy(ua)) <= abs(dFdy(ub)) ? dFdy(ua) : dFdy(ub), dFdy(uv.y));
  vec3 alb = uHasTex == 1 ? textureGrad(uTex, uv, gx, gy).rgb : uAlb;
  vec3 nl = uHasNight == 1 ? textureGrad(uNight, uv, gx, gy).rgb : vec3(0.0);
  vec2 pu = vec2((degrees(lon) - uPbox.x) / (uPbox.z - uPbox.x), (uPbox.w - degrees(lat)) / (uPbox.w - uPbox.y));
  vec2 pgx = dFdx(pu), pgy = dFdy(pu);
  if (uHasPatch == 1 && pu.x > 0.0 && pu.x < 1.0 && pu.y > 0.0 && pu.y < 1.0) {     // a finer map of one region
    vec2 e = min(pu, 1.0 - pu); float kk = smoothstep(0.0, 0.08, min(e.x, e.y));
    // magnified, the 500 m pixels are smoothed (a cubic B-spline) rather than shown as blocks
    float tx = max(length(pgx * vec2(textureSize(uPnight, 0))), length(pgy * vec2(textureSize(uPnight, 0)))), kb = smoothstep(0.7, 0.3, tx);
    vec3 pd = textureGrad(uPday, pu, pgx, pgy).rgb, pn = textureGrad(uPnight, pu, pgx, pgy).rgb;
    if (kb > 0.0) { pd = mix(pd, bspl(uPday, pu), kb); pn = mix(pn, bspl(uPnight, pu), kb); }
    alb = mix(alb, pd, kk); nl = mix(nl, pn, kk);
  }
  vec3 col = vec3(0.0); float alpha = 0.0;
  // thin atmosphere glow beyond the limb (scattered sunlight)
  if (uAtmW > 0.0) {
    float h = (rr - uRad) / (uAtmW * uRad);
    vec3 nb = normalize(uV2B * vec3(vXY / max(rr, 1e-9), 0.0));
    float lit = smoothstep(-0.25, 0.3, dot(nb, uSunB));
    if (h > 0.0) col += uAtm * exp(-h * 3.0) * lit * 0.9 * uGain;
  }
  if (disc > 0.0) {
    vec3 n = normalize(vec3(pb.xy, pb.z / (k * k)));
    if (uHasTex == 0 && uType == 2) {   // gas giant without a map: latitude bands
      float s = sin(lat * 18.0) * 0.5 + 0.5, s2 = sin(lat * 7.0 + 1.3) * 0.5 + 0.5;
      alb *= 0.82 + 0.18 * s * s2 + 0.06 * sin(lat * 41.0);
    }
    float mu0 = dot(n, uSunB), mu = max(dot(n, -db), 0.0);
    float lam = max(mu0, 0.0);
    float shade = uType == 3 ? (0.38 + 0.62 * pow(mu, 0.6)) : (uType == 2 ? pow(lam, 0.9) * pow(max(mu, 1e-3), 0.1) : lam);    // the Sun: limb darkening; gas giants: Minnaert
    // ring shadow on the globe
    if (uRing.x > 0.0 && abs(uSunB.z) > 1e-3) {
      float tr = -pb.z / uSunB.z;
      if (tr > 0.0) { vec2 hp = pb.xy + uSunB.xy * tr; float rh = length(hp) / uRad;
        if (rh > uRing.x && rh < uRing.y) shade *= 1.0 - 0.85 * texture(uRingTex, vec2((rh - uRing.x) / (uRing.y - uRing.x), 0.5)).a; }
    }
    col = alb * shade * uGain;
    float nightSide = 1.0 - smoothstep(-0.12, 0.05, mu0);
    col += nl * nightSide * 0.9 * (1.0 - uMoonK) * uGain;                    // city lights on the night side (NASA Black Marble)
    if (uMoonK > 0.0) {                    // seen from close by, the night side as the eye sees it under tonight's full Moon
      vec3 aL = pow(alb, vec3(2.2)); float lum = dot(aL, vec3(0.2126, 0.7152, 0.0722));
      vec3 scot = mix(vec3(lum), aL, 0.25) * vec3(0.60, 0.80, 1.30);
      vec3 L = scot * (0.19 * max(dot(n, uMoonB), 0.0) + 0.03) / 3.14159, glow = pow(nl, vec3(2.2)) * uCityL;
      if (uHasBlr == 1) {                  // greater Bengaluru's mapped streets, lit as in World 8 (where the satellite's glow saturates)
        vec2 xy = vec2((degrees(lon) - uBlrGeo.y) * uBlrGeo.z, (degrees(lat) - uBlrGeo.x) * uBlrGeo.w), bu = (xy + uBlrHalf) / (2.0 * uBlrHalf);
        bu.y = 1.0 - bu.y; vec2 be = min(bu, 1.0 - bu); float inb = smoothstep(0.0, 0.12, min(be.x, be.y));
        if (inb > 0.0) {
          vec4 t = texture(uBlrG, bu); float ra = t.r * t.r * uBlrKG, rm = t.g * t.g * uBlrKG;
          vec3 sc = mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.93, 0.82), clamp(rm / max(ra, 1e-5), 0.0, 1.0));
          ra = rm * 0.75 + max(ra - rm, 0.0) * 0.45;
          inb *= smoothstep(0.6, 1.0, uMoonK);
          L += (mix(vec3(0.16), mix(aL, vec3(lum), 0.65), 0.25) * min(pow(ra / 0.1, 1.5) * 0.1, 0.5) * 20.0 / 3.14159 + 0.09 * smoothstep(0.03, 0.12, ra)) * sc * inb;
          glow *= 1.0 - 0.88 * t.b * inb;
        }
      }
      L += glow * vec3(1.0, 0.78, 0.50);
      vec3 cN = L / (dot(L, vec3(0.2126, 0.7152, 0.0722)) + uKey); cN /= max(1.0, max(cN.r, max(cN.g, cN.b)));
      col += pow(cN, vec3(1.0 / 2.2)) * nightSide * uMoonK * uGain;
    }
    if (uAtmW > 0.0) col += uAtm * pow(1.0 - mu, 4.0) * smoothstep(-0.2, 0.4, mu0) * 0.8 * uGain;
    alpha = 1.0;
    gl_FragDepth = 0.5;
  } else {
    if (rr > uRad * (1.0 + 3.0 * uAtmW) + 1e-9) discard;
    gl_FragDepth = 0.9999;
  }
  o = vec4(col, alpha * uOpac);
}`, ['uCV', 'uRb', 'uS', 'uRes', 'uRad', 'uFlat', 'uV2B', 'uSunB', 'uTex', 'uNight', 'uHasTex', 'uHasNight', 'uType', 'uAlb', 'uAtm', 'uAtmW', 'uGain', 'uW0', 'uRing', 'uRingTex', 'uPday', 'uPnight', 'uPbox', 'uHasPatch', 'uOpac', 'uMoonB', 'uMoonK', 'uKey', 'uCityL', 'uBlrG', 'uHasBlr', 'uBlrGeo', 'uBlrHalf', 'uBlrKG']);
// planetary rings: the ring plane drawn per pixel, its brightness and opacity from the radial optical-depth profile,
// the planet's shadow cut out, and hidden where the globe is in front
const progRing = program(`#version 300 es
precision highp float;
uniform vec3 uCV; uniform float uRb; uniform float uS; uniform vec2 uRes;
out vec2 vXY;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vXY = q * uRb; gl_Position = vec4((uCV.xy + vXY) / uS / (0.5 * uRes), 0.0, 1.0); }`,
`#version 300 es
precision highp float;
uniform float uRad, uFlat; uniform mat3 uV2B; uniform vec3 uSunB; uniform vec4 uRing; uniform sampler2D uRingTex; uniform float uGain, uOpac;
in vec2 vXY; out vec4 o;
void main(){
  vec3 ob = uV2B * vec3(vXY, 0.0), db = uV2B * vec3(0.0, 0.0, -1.0);
  if (abs(db.z) < 1e-5) discard;
  float t = -ob.z / db.z; vec3 p = ob + db * t;
  float r = length(p.xy) / uRad; if (r < uRing.x || r > uRing.y) discard;
  vec4 rt = texture(uRingTex, vec2((r - uRing.x) / (uRing.y - uRing.x), 0.5));
  float mu = abs(db.z), mu0 = abs(uSunB.z);
  float tau = rt.a * 4.0;                                  // stored as tau / 4
  float opac = 1.0 - exp(-tau / max(mu, 0.02));
  // is the globe between this point and the viewer? (then hide)
  float k = 1.0 - uFlat; vec3 o2 = vec3(p.xy, p.z / k), d2 = -vec3(db.xy, db.z / k);
  float b = dot(o2, d2), aa = dot(d2, d2), cc = dot(o2, o2) - uRad * uRad, dsc = b * b - aa * cc;
  if (dsc > 0.0 && (-b - sqrt(dsc)) / aa > 0.0) discard;
  // planet shadow on the rings
  vec3 s2 = vec3(uSunB.xy, uSunB.z / k); b = dot(o2, s2); aa = dot(s2, s2); dsc = b * b - aa * cc;
  float lit = (dsc > 0.0 && (-b - sqrt(dsc)) / aa > 0.0) ? 0.04 : 1.0;
  bool sameSide = (db.z * uSunB.z) < 0.0;                    // viewer on the sunlit face
  float refl = (1.0 - exp(-tau / max(mu0, 0.02))) * (sameSide ? 1.0 : 0.35 * exp(-tau));
  vec3 col = rt.rgb * refl * lit * uGain;
  o = vec4(col * opac, opac * uOpac);
}`, ['uCV', 'uRb', 'uS', 'uRes', 'uRad', 'uFlat', 'uV2B', 'uSunB', 'uRing', 'uRingTex', 'uGain', 'uOpac']);

const lutTex = gl.createTexture();
{ const bin = atob(MAGMA), a = new Uint8Array(bin.length); for (let i = 0; i < a.length; i++) a[i] = bin.charCodeAt(i);
  gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, 256, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, a);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
const palTex = gl.createTexture();
{ const bin = atob(PALETTE), a = new Uint8Array(bin.length); for (let i = 0; i < a.length; i++) a[i] = bin.charCodeAt(i);
  gl.bindTexture(gl.TEXTURE_2D, palTex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, 256, 1, 0, gl.RGB, gl.UNSIGNED_BYTE, a);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
// a tileable noise texture for the galaxies' detail below a map texel: R clumps (fBm), G filaments (ridged), B, A spare.
// Finer octaves weigh more: the detail lives below the texel, not on top of the measured structure.
const noiseTex = (() => {
  const N = 256, F = new Float32Array(N * N * 4);
  let seed = 20261127; const rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  const OCT = [[16, 0.5], [32, 0.7], [64, 0.85], [128, 1.0]];
  const lat = [0, 1, 2, 3].map(() => OCT.map(([P]) => { const a = new Float32Array(P * P); for (let i = 0; i < a.length; i++) a[i] = rnd(); return a; }));
  const sm = t => t * t * (3 - 2 * t);
  for (let c = 0; c < 4; c++) for (let k = 0; k < OCT.length; k++) {
    const [P, amp] = OCT[k], a = lat[c][k];
    for (let y = 0; y < N; y++) { const fy = y * P / N, j = Math.floor(fy), ty = sm(fy - j), j0 = j % P, j1 = (j + 1) % P;
      for (let x = 0; x < N; x++) { const fx = x * P / N, i = Math.floor(fx), tx = sm(fx - i), i0 = i % P, i1 = (i + 1) % P;
        let n = (a[j0 * P + i0] * (1 - tx) + a[j0 * P + i1] * tx) * (1 - ty) + (a[j1 * P + i0] * (1 - tx) + a[j1 * P + i1] * tx) * ty;
        if (c === 1) n = 1 - Math.abs(2 * n - 1);
        F[(y * N + x) * 4 + c] += amp * n; } }
  }
  const out = new Uint8Array(N * N * 4);
  for (let c = 0; c < 4; c++) {        // each channel to mean 0.5, standard deviation 0.17
    let m = 0, q = 0; for (let i = c; i < F.length; i += 4) { m += F[i]; q += F[i] * F[i]; }
    m /= N * N; const sd = Math.sqrt(Math.max(q / (N * N) - m * m, 1e-9));
    for (let i = c; i < F.length; i += 4) out[i] = Math.max(0, Math.min(255, Math.round((0.5 + 0.17 * (F[i] - m) / sd) * 255)));
  }
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, out); gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
  return t;
})();
function dataTex(w, h, rgba) {          // small RGBA8 data texture (ring profiles)
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}

// instanced sprite sets: Float32 interleaved [x, y, z, size, r, g, b, a, kind]
function spriteSet(arr) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW);
  const st = 36;
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, st, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, st, 12); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, st, 16); gl.vertexAttribDivisor(2, 1);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.FLOAT, false, st, 32); gl.vertexAttribDivisor(3, 1);
  gl.bindVertexArray(null);
  return { vao, buf, n: arr.length / 9, pack: 1 };
}
// packed 8-byte records: three int16 coordinates, then two u8 (size code, colour code)
function packedSet(buf, kind, pack) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 8, 6); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, true, 8, 7); gl.vertexAttribDivisor(2, 1);
  gl.disableVertexAttribArray(3);
  gl.bindVertexArray(null);
  return { vao, n: buf.byteLength / 8, kind, pack };
}
// the old HYG records: [x i16, y i16 (0.02 pc), logL u8, rgb u8 x3] (no depth)
function hygSet(buf) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, buf, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 8, 4); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.UNSIGNED_BYTE, true, 8, 5); gl.vertexAttribDivisor(2, 1);
  gl.disableVertexAttribArray(3);
  gl.bindVertexArray(null);
  return { vao, n: buf.byteLength / 8, kind: 5.0, pack: 0.02 };
}
function lineSet(pts, loop) {           // pts: array of [x, y, z]
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
  const f = new Float32Array(pts.length * 3); pts.forEach((p, i) => { f[3 * i] = p[0]; f[3 * i + 1] = p[1]; f[3 * i + 2] = p[2] || 0; });
  gl.bufferData(gl.ARRAY_BUFFER, f, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);
  gl.bindVertexArray(null);
  return { vao, n: pts.length, loop };
}
const circle3 = (r, n, cx, cy, cz, ux, vx) => Array.from({ length: n }, (_, i) => { const a = i / n * 2 * Math.PI, c = Math.cos(a) * r, s = Math.sin(a) * r; return [cx + c * ux[0] + s * vx[0], cy + c * ux[1] + s * vx[1], cz + c * ux[2] + s * vx[2]]; });
const b64bytes = s => { const bin = atob(s), u8 = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i); return u8; };

// ======================= loading =======================
let inflight = 0, bytesLoaded = 0, bytesTotal = 0;
function showLoad() {
  const el = $('load');
  if (inflight > 0) { el.hidden = false; $('loadfill').style.width = (bytesTotal ? Math.min(100, 100 * bytesLoaded / bytesTotal) : 20) + '%'; $('loadtxt').textContent = bytesTotal ? `Loading ${(bytesLoaded / 1e6).toFixed(1)} / ${(bytesTotal / 1e6).toFixed(1)} MB` : 'Loading'; }
  else { el.hidden = true; bytesLoaded = bytesTotal = 0; }
}
async function fetchBytes(url) {
  inflight++; showLoad();
  try {
    const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
    const total = +r.headers.get('content-length') || 0; bytesTotal += total;
    if (!r.body || !r.body.getReader) { const b = await r.arrayBuffer(); bytesLoaded += b.byteLength; return b; }
    const rd = r.body.getReader(), parts = []; let got = 0;
    for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; bytesLoaded += value.length; showLoad(); }
    const out = new Uint8Array(got); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; }
    return out.buffer;
  } finally { inflight--; showLoad(); }
}
async function loadTex(url, opt = {}) {
  const b = await fetchBytes(url);
  const blob = new Blob([b]);
  let img; try { img = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch (e) { img = new Image(); img.src = URL.createObjectURL(blob); await img.decode(); }
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  if (opt.r8) gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, img);
  else if (opt.rgba) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
  else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, img);
  gl.generateMipmap(gl.TEXTURE_2D);
  if (opt.cpu) {        // a small copy kept in memory: the exposure of close views and the resolved stars read it
    const n = opt.cpu; let cv; try { cv = new OffscreenCanvas(n, n); } catch (e) { cv = document.createElement('canvas'); cv.width = cv.height = n; }
    const cx = cv.getContext('2d'); cx.imageSmoothingQuality = 'high'; cx.drawImage(img, 0, 0, n, n);
    t._cpu = { n, d: cx.getImageData(0, 0, n, n).data };
  }
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  const wrapS = opt.repeat || opt.wrapS ? gl.REPEAT : gl.CLAMP_TO_EDGE, wrapT = opt.repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrapS); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrapT);
  const ext = gl.getExtension('EXT_texture_filter_anisotropic'); if (ext) gl.texParameterf(gl.TEXTURE_2D, ext.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  if (img.close) img.close();
  draw();
  return t;
}
const loadJSON = async url => JSON.parse(new TextDecoder().decode(await fetchBytes(url)));
const loadPacked = async url => b64bytes(new TextDecoder().decode(await fetchBytes(url)));

// ======================= camera: a chain of spaces, one orientation, orthographic =======================
// Each space has its own units and axes. F[s] turns a space's axes into the common frame D (the Galactic
// display frame: X = -y_gal, Y = toward the Galactic centre, Z = north Galactic pole). The camera keeps one
// orientation in D, so turning the view in one world carries over exactly into the next.
const SP = M.spaces, LK = M.links, NS = SP.length, F = M.F;
const S_WEB = 0, S_LAN = 1, S_GAL = 2, S_SN = 3, S_SS = 4, S_EARTH = 5, S_IISC = 6, S_EYE = 7, S_CELL = 8, S_CTX = SP.findIndex(p => p.key === 'ctx'), S_WEB2 = NS - 1, S_LAST = NS - 2;
// the travel controls: the infinite loop (off: the zoom ends at the cosmic web and at the neurons), holding one world,
// and whether the world buttons jump or fly. Remembered per viewer when the browser allows it
const PREF = (() => { try { return JSON.parse(localStorage.getItem('webWithinPrefs') || '{}'); } catch (e) { return {}; } })();
let loopOn = PREF.loop === true, holdOn = false, holdN = 0, travel = PREF.travel === 'fly' ? 'fly' : 'jump';
const savePrefs = () => { try { localStorage.setItem('webWithinPrefs', JSON.stringify({ loop: loopOn, travel, flows: typeof FLOWS === 'undefined' ? true : FLOWS.on })); } catch (e) {} };
const doorOpen = k => k !== S_LAST || loopOn;      // the last doorway (neurons -> cosmic web) is the loop
const EYEQ = M.loop.eyeQ, WEB2OFF = M.loop.web2off;     // the view along the stargazer's eye; where the loop lands in World 1
const RE_A = 6378.137, RE_F = 1 / 298.257223563, RE_K = 1 - RE_F;      // WGS84
const cam = { s: 0, c: [69.4, 33.0, 0], w: 420, qu: [0, 0, 0, 1] };
let W = 1, H = 1, dpr = 1;
const I3 = [1, 0, 0, 0, 1, 0, 0, 0, 1];
const mul3 = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
const mulT3 = (m, v) => [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2], m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
const mm3 = (a, b) => { const o = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]; return o; };
const tr3 = m => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
const sub3 = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sc3 = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len3 = a => Math.hypot(a[0], a[1], a[2]);
const cross3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm3 = a => sc3(a, 1 / (len3(a) || 1));
function quatOf(m) {
  const [a, b, c, d, e, f, g, h, i] = m, t = a + e + i; let q;
  if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(h - f) / s, (c - g) / s, (d - b) / s, s / 4]; }
  else if (a > e && a > i) { const s = Math.sqrt(1 + a - e - i) * 2; q = [s / 4, (b + d) / s, (c + g) / s, (h - f) / s]; }
  else if (e > i) { const s = Math.sqrt(1 + e - a - i) * 2; q = [(b + d) / s, s / 4, (f + h) / s, (c - g) / s]; }
  else { const s = Math.sqrt(1 + i - a - e) * 2; q = [(c + g) / s, (f + h) / s, s / 4, (d - b) / s]; }
  const n = Math.hypot(...q); return q.map(x => x / n);
}
function matOf(q) {
  const [x, y, z, w] = q;
  return [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)];
}
function qmul(a, b) {
  return [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
          a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
}
const qaxis = (ax, ang) => { const s = Math.sin(ang / 2); return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(ang / 2)]; };
const qnorm = q => { const n = Math.hypot(...q); return q.map(x => x / n); };
function slerp(a, b, t) {
  let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]; if (d < 0) { b = b.map(x => -x); d = -d; }
  if (d > 0.9995) return qnorm(a.map((x, k) => x + t * (b[k] - x)));
  const th = Math.acos(d), s = Math.sin(th), wa = Math.sin((1 - t) * th) / s, wb = Math.sin(t * th) / s;
  return a.map((x, k) => wa * x + wb * b[k]);
}
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const band = (w, lo, hi, soft = 1.6) => smooth(lo / soft, lo, w) * (1 - smooth(hi, hi * soft, w));   // visible for lo < w < hi
// the automatic part of the orientation follows the scale: the supergalactic view down to the Local Group, the
// Galactic view of the Milky Way and the stars, the ecliptic view of the planets; your own turns are added on top
const ORI = M.orient;
function qAuto(lf) {
  if (lf >= ORI[0][0]) return ORI[0].slice(1);
  for (let k = 0; k < ORI.length - 1; k++) {
    const a = ORI[k], b = ORI[k + 1];
    if (lf <= a[0] && lf >= b[0]) { const t = smooth(0, 1, (a[0] - lf) / (a[0] - b[0])); return slerp(a.slice(1), b.slice(1), t); }
  }
  return ORI[ORI.length - 1].slice(1);
}
const lfov = () => Math.log10(cam.w * SP[cam.s].unitM);
const LOOPW = M.links[S_LAST].Ws / M.links[S_LAST].f * M.links[S_LAST].mult * 0.995;   // below this width in the last space the neurons have gone: back to space 0 (World 1 hands over above maxW1)
const loopReady = () => !!(S_CTX > 0 ? D.ctx : D.cell);
const qinv = q => [-q[0], -q[1], -q[2], q[3]];
function cIn(i) {             // the camera centre in space i (no rotation needed)
  let s = cam.s, c = cam.c;
  while (s < i) { c = toChild(s, c); s++; }
  while (s > i) { c = toParent(s - 1, c); s--; }
  return c;
}
function qLocalAt(p) {        // looking straight down on the ground under the Earth-fixed point p, north up
  const n = norm3([p[0], p[1], p[2] / (RE_K * RE_K)]);           // the ellipsoid normal: geodetic up
  const le = Math.hypot(n[0], n[1]), e = le > 1e-9 ? [-n[1] / le, n[0] / le, 0] : [1, 0, 0];   // east
  const nn = cross3(n, e), Fe = F[S_EARTH];                      // north
  return quatOf([...mul3(Fe, e), ...mul3(Fe, nn), ...mul3(Fe, n)]);
}
// near the ground the automatic part of the orientation becomes the local horizon frame under the pivot
const LOC = M.local;
let autoKey = '', autoQ = [0, 0, 0, 1];
function qAutoNow() {
  if (cam.s === S_WEB2) { if (autoKey !== 'web2') { autoKey = 'web2'; autoQ = EYEQ; } return autoQ; }
  const lf = lfov(); let ql = null, wl = 0;
  if (cam.s >= S_EARTH && lf < LOC[0]) {
    const c = cIn(S_EARTH), r = len3(c);
    wl = smooth(0, 1, (LOC[0] - lf) / (LOC[0] - LOC[1])) * (1 - smooth(1.6 * RE_A, 3 * RE_A, r));
    if (wl > 1e-4 && r > 1) ql = qLocalAt(c); else wl = 0;
  }
  const we = cam.s >= S_IISC ? smooth(-0.25, -1.1, lf) : 0;          // from 56 cm in, turn to look along the stargazer's line of sight
  const key = lf.toFixed(5) + (ql ? ql.map(x => x.toFixed(7)).join() + wl.toFixed(5) : '') + we.toFixed(5);
  if (key !== autoKey) { autoKey = key; autoQ = ql ? slerp(qAuto(lf), ql, wl) : qAuto(lf); if (we > 0) autoQ = slerp(autoQ, EYEQ, we); }
  return autoQ;
}
let RV = I3, RVkey = '';
function viewRot() {          // D -> view, cached per frame state
  const qa = qAutoNow(), key = autoKey + cam.qu.map(x => x.toFixed(7)).join();
  if (key !== RVkey) { RVkey = key; RV = matOf(qmul(cam.qu, qa)); }
  return RV;
}
const Rsp = i => mm3(viewRot(), F[i]);      // space i -> view
function toChild(k, p) { const L = LK[k]; return sc3(mul3(L.M, sub3(p, L.door)), L.mult); }
function toParent(k, p) { const L = LK[k]; return add3(L.door, sc3(mulT3(L.M, p), 1 / L.mult)); }
const PERSP = { on: true, fov: 1.0724 };       // eye distance = fov x view width (about 50 degrees across)
const perspK = w => PERSP.on ? smooth(9000, 2600, w) * smooth(0.06, 0.35, w) : 0;
function viewOf(i) {          // the camera expressed in space i
  let s = cam.s, c = cam.c, w = cam.w;
  while (s < i) { c = toChild(s, c); w *= LK[s].mult; s++; }
  while (s > i) { c = toParent(s - 1, c); w /= LK[s - 1].mult; s--; }
  const k = i === S_IISC ? perspK(w) : 0;
  return { c, w, s: w / W, R: Rsp(i), i, pE: k > 0.02 ? PERSP.fov * w / k : 0, pk: k };
}
function project(v, p) {      // space point -> [screen x, screen y, view depth]; perspective near the ground in World 8
  const d = mul3(v.R, sub3(p, v.c));
  if (v.pE > 0) { const f = v.pE / (v.pE - d[2]); if (f <= 0 || f > 60) return [-1e5, -1e5, d[2]]; return [W / 2 + d[0] * f / v.s, H / 2 - d[1] * f / v.s, d[2]]; }
  return [W / 2 + d[0] / v.s, H / 2 - d[1] / v.s, d[2]];
}
function doorPos(k, v) {      // the doorway in space k; the simulated web is periodic, so its nearest copy
  const d = LK[k].door;
  if (k !== S_WEB) return d;
  return [d[0] + 500 * Math.round((v.c[0] - d[0]) / 500), d[1] + 500 * Math.round((v.c[1] - d[1]) / 500), d[2]];
}
function doorFacing(k, v) {   // a doorway on the Earth's surface counts only on the side facing you
  if (k !== S_EARTH) return 1;
  const d = LK[k].door; return smooth(0.0, 0.12, dot3(d, viewDir(v.R)) / len3(d));
}
function linkBlend(k) {       // 0: parent only, 1: child only; only near the doorway itself
  if (!doorOpen(k)) return 0;
  const L = LK[k], v = viewOf(k), q = project(v, doorPos(k, v));
  const prox = (1 - smooth(0.45, 1.1, Math.hypot(q[0] - W / 2, q[1] - H / 2) / Math.max(W, H))) * doorFacing(k, v);
  const sw = smooth(0, 1, Math.log(L.Ws * L.f / v.w) / Math.log(L.f * L.f));
  return cam.s > k ? sw : sw * prox;       // once inside the child world, only the scale decides
}
function alphas() {
  const b = LK.map((_, k) => linkBlend(k));
  return SP.map((_, i) => (i > 0 ? b[i - 1] : 1) * (i < NS - 1 ? 1 - b[i] : 1));
}
function onScreen(v, p, margin) { const q = project(v, p); return Math.abs(q[0] - W / 2) < W * margin && Math.abs(q[1] - H / 2) < W * margin * H / W; }
const viewDir = (R) => [R[6], R[7], R[8]];        // the view axis (toward the viewer) in space coordinates
const doorVisible = (k, margin = 0.5) => { const v = viewOf(k); return doorFacing(k, v) > 0.5 && onScreen(v, doorPos(k, v), margin); };
const attrSeen = (v, a) => v.i !== S_EARTH || a.minW > 5000 || dot3(a.p, viewDir(v.R)) > 0.05 * len3(a.p);   // not behind the globe
function depthTo(p) {         // move the pivot along the line of sight to the depth of p (the picture does not change)
  const d = viewDir(Rsp(cam.s)), k = dot3(d, sub3(p, cam.c));
  cam.c = add3(cam.c, sc3(d, k));
}
// places you can zoom into within each space; minW is the closest framing
const ATTR = M.attr;
function nearAttractor(v, sx, sy, maxPx) {
  let best = null, bd = maxPx;
  for (const a of ATTR[v.i] || []) {
    if (a.minW >= v.w * 0.98 || !attrSeen(v, a)) continue;
    const q = project(v, a.p), d = Math.hypot(q[0] - sx, q[1] - sy);
    if (d < bd) { bd = d; best = a; }
  }
  return best;
}
let focusP = null;            // where turns pivot (a 3-D point in the current space), set by the world being looked at
function settle() {           // move the camera to the space whose scale it is in
  for (let guard = 0; guard < 8; guard++) {
    const s = cam.s;
    if (s < NS - 1 && doorOpen(s) && cam.w < LK[s].Ws && doorVisible(s, 0.75)) {
      if (s === S_WEB) { const d = doorPos(0, viewOf(0)); cam.c = [cam.c[0] - (d[0] - LK[0].door[0]), cam.c[1] - (d[1] - LK[0].door[1]), cam.c[2]]; }
      depthTo(LK[s].door);
      cam.c = toChild(s, cam.c); cam.w *= LK[s].mult; cam.s++; continue;
    }
    if (s > 0 && cam.w > LK[s - 1].Ws * LK[s - 1].f * LK[s - 1].mult) {
      cam.c = toParent(s - 1, cam.c); cam.w /= LK[s - 1].mult; cam.s--; continue;
    }
    if (s === S_WEB2 && cam.w < LOOPW) { cam.s = S_WEB; cam.c = add3(cam.c, WEB2OFF); continue; }     // the loop closes: World 1 again
    if (loopOn && s === S_WEB && cam.w > 0.7 * M.limits.maxW1 && typeof ensureOne === 'function') { ensureOne(S_LAST); ensureOne(S_LAST - 1); }
    if (loopOn && s === S_WEB && cam.w > M.limits.maxW1 && loopReady()) { cam.s = S_WEB2; cam.c = sub3(cam.c, WEB2OFF); continue; }
    break;
  }
  const s = cam.s;
  if (s === S_WEB) {
    cam.w = Math.min(cam.w, M.limits.maxW1);
    cam.c = [((cam.c[0] % 500) + 500) % 500, ((cam.c[1] % 500) + 500) % 500, cam.c[2]];
  }
  // how far in you may go here: a doorway, or any place near the middle of the screen
  const v = viewOf(s);
  let minW = M.limits.minW[s];
  if (s < NS - 1 && doorOpen(s) && doorVisible(s, 0.75)) minW = Math.min(minW, LK[s].Ws * 0.999);
  for (const a of ATTR[s] || []) if (a.minW < minW && attrSeen(v, a) && onScreen(v, a.p, 0.42)) minW = a.minW;
  if (s === S_EARTH && minW > M.limits.patchW) {        // where the 500 m maps are (around Bengaluru), you may go closer
    const h = earthHit(v), P = D.ssByName && D.ssByName.Earth.patch;
    if (h && P) { const lat = Math.atan2(h[2], RE_K * RE_K * Math.hypot(h[0], h[1])) * 180 / Math.PI, lon = Math.atan2(h[1], h[0]) * 180 / Math.PI;
      if (lon > P.box[0] && lon < P.box[2] && lat > P.box[1] && lat < P.box[3]) minW = M.limits.patchW; }
  }
  cam.w = Math.max(cam.w, minW);
  // pivot depth: the nearest place of interest near the middle, else the world's own focus
  let fp = null, fd = 0.45 * W;
  if (s < NS - 1 && doorOpen(s) && doorVisible(s, 0.5)) { const q = project(v, LK[s].door); fd = Math.hypot(q[0] - W / 2, q[1] - H / 2); fp = LK[s].door; }
  for (const a of ATTR[s] || []) { if (!attrSeen(v, a)) continue; const q = project(v, a.p), d = Math.hypot(q[0] - W / 2, q[1] - H / 2); if (d < fd && a.minW < cam.w * 3) { fd = d; fp = a.p; } }
  focusP = fp || worldFocus(s);
  if (s === S_EYE) focusP = eyeInside ? [0, 0, M.eye.retinaZ] : [0, 0, 0];
  if (focusP) depthTo(focusP);
  if (s === S_IISC && !pilot) clampTilt();
}
function worldFocus(s) {
  if (s === S_WEB) return [cam.c[0], cam.c[1], 0];
  if (s === S_LAN) return slabFocus();
  if (s === S_EARTH) return earthHit(viewOf(S_EARTH)) || [0, 0, 0];
  if (s === S_IISC) return iiscHit(viewOf(S_IISC));
  return [0, 0, 0];
}
function earthHit(v, sx = W / 2, sy = H / 2) {   // where the line of sight through a screen point meets the WGS84 ellipsoid (the side facing you)
  const d = viewDir(v.R), c = screenToSpace(sx, sy, v);
  const o = [c[0], c[1], c[2] / RE_K], dd = [d[0], d[1], d[2] / RE_K];
  const A = dot3(dd, dd), B = dot3(o, dd), C = dot3(o, o) - RE_A * RE_A, disc = B * B - A * C;
  if (disc < 0) return null;
  return add3(c, sc3(d, (-B + Math.sqrt(disc)) / A));
}
function iiscHit(v) {         // where the line of sight through the middle meets the campus terrain
  const d = viewDir(v.R); if (d[2] < 0.05) return null;
  let p = v.c;
  for (let it = 0; it < 4; it++) { const z = terrainH(p[0], p[1]); p = add3(v.c, sc3(d, (z - v.c[2]) / d[2])); }
  return p;
}
function screenToSpace(sx, sy, v) {     // the point at the pivot depth under a screen point
  const B = tr3(v.R);
  return add3(v.c, mul3(B, [(sx - W / 2) * v.s, -(sy - H / 2) * v.s, 0]));
}
function keepUnder(P, sx, sy) {          // after the camera changed, put P back under (sx, sy)
  const v = viewOf(cam.s), B = tr3(v.R);
  cam.c = sub3(P, mul3(B, [(sx - W / 2) * v.s, -(sy - H / 2) * v.s, 0]));
}
let steerOn = true;
function zoomAt(sx, sy, k) {      // k > 1 zooms in, about the screen point (sx, sy)
  const H0 = holdOn ? holdSnap() : null;
  const v0 = viewOf(cam.s), P = screenToSpace(sx, sy, v0);
  cam.w /= k; keepUnder(P, sx, sy);
  if (k > 1 && steerOn) {           // steer toward the doorway, or the place under your fingers, as you approach it
    const v = viewOf(cam.s); let target = null;
    if (cam.s < NS - 1 && doorOpen(cam.s)) {
      const L = LK[cam.s];
      if (cam.w < L.Ws * L.f * 6 && onScreen(v, L.door, 0.8)) target = L.door;
    }
    if (!target) { const a = nearAttractor(v, sx, sy, 0.3 * Math.max(W, H)); if (a) target = a.p; }
    if (!target && cam.s === S_SN) target = [0, 0, 0];
    if (target) {
      const d = sub3(target, cam.c), dir = viewDir(v.R), perp = sub3(d, sc3(dir, dot3(dir, d)));
      if (len3(perp) < cam.w * 1.6) { const g = 1 - Math.pow(k, -1.6); cam.c = add3(cam.c, sc3(perp, g)); }
    }
  }
  const w0 = cam.w * k, s0 = cam.s;
  settle();
  if (H0 && holdGuard(H0)) { draw(); return; }
  if (!loopOn && k < 1 && cam.s === S_WEB && cam.w >= M.limits.maxW1 * 0.999 && w0 >= M.limits.maxW1 * 0.98) say(`This is the largest structure: the cosmic web, ${fmt(M.limits.maxW1 * 1.4837, 0)} Mpc across. Turn on the infinite loop to zoom on past it, into the neurons.`, 'loopW');
  if (!loopOn && k > 1 && s0 === S_LAST && cam.s === S_LAST && cam.w <= M.limits.minW[S_LAST] * 1.001) say('The zoom ends here, among the neurons. Turn on the infinite loop to zoom on into the cosmic web.', 'loopN');
  draw();
}
function panBy(dx, dy) {
  const H0 = holdOn ? holdSnap() : null;
  const v = viewOf(cam.s), B = tr3(v.R); cam.c = sub3(cam.c, mul3(B, [dx * v.s, -dy * v.s, 0])); settle();
  if (H0) holdGuard(H0);
  draw();
}
// Hold this world: a step that would take you into another world is undone (with a margin, so the next world's
// cross-fade never gets far)
function worldAtScale(f) { const w0 = cam.w; cam.w = w0 * f; const n = mainWorld(); cam.w = w0; return n; }
function holdBreach() { return worldAtScale(1) !== holdN || worldAtScale(0.82) !== holdN || worldAtScale(1.22) !== holdN; }
function holdSnap() { return { s: cam.s, c: cam.c.slice(), w: cam.w, qu: cam.qu.slice(), ei: eyeInside, b: holdBreach() }; }
function holdGuard(S) {
  if (mainWorld() === holdN && (S.b || !holdBreach())) return false;
  cam.s = S.s; cam.c = S.c; cam.w = S.w; cam.qu = S.qu; eyeInside = S.ei; settle();
  say(`Holding World ${holdN}, ${M.worlds[holdN - 1].name}. Release “Hold this world” to go on.`, 'hold');
  return true;
}
let sayT = 0, sayKey = '', sayTimer = 0;
function say(msg, key) {         // a short note above the world buttons; the same note at most every few seconds
  const now = performance.now(); if (key === sayKey && now - sayT < 4000) return;
  sayKey = key; sayT = now; const el = $('toast'); el.textContent = msg; el.classList.remove('gone');
  clearTimeout(sayTimer); sayTimer = setTimeout(() => el.classList.add('gone'), 3600);
}
let userTurned = 0;
// on the campus the view turns like a turntable: about the vertical, and tilted toward the horizon but never past it
const MAXTILT = 84 * Math.PI / 180;
const upView = () => mul3(viewOf(S_IISC).R, [0, 0, 1]);          // the local vertical in view coordinates
function clampTilt() {
  const up = upView();
  if (up[2] >= Math.cos(MAXTILT) - 2e-3 && up[1] >= -0.03) return;
  const nv = mul3(viewOf(S_IISC).R, [0, 1, 0]);                   // keep the heading, drop the tilt
  cam.qu = qaxis([0, 0, 1], Math.atan2(-nv[0], nv[1]));
}
function rollAt(sx, sy, ang) {    // turn the view about the line of sight through a screen point (on the campus: about the vertical there)
  const P = screenToSpace(sx, sy, viewOf(cam.s)), ax = cam.s === S_IISC ? norm3(upView()) : [0, 0, 1];
  cam.qu = qnorm(qmul(qaxis(ax, ang), cam.qu)); keepUnder(P, sx, sy); userTurned = performance.now();
  settle(); draw();
}
function orbit(dx, dy) {          // turn the view about the pivot under the middle of the screen
  const k = 0.0065;
  if (cam.s === S_IISC) {
    const q1 = qnorm(qmul(qaxis(norm3(upView()), dx * k), cam.qu));
    cam.qu = qnorm(qmul(qaxis([1, 0, 0], dy * k), q1));
    const up = upView(); if (up[2] < Math.cos(MAXTILT) || up[1] < -0.03) cam.qu = q1;
  } else cam.qu = qnorm(qmul(qmul(qaxis([1, 0, 0], dy * k), qaxis([0, 1, 0], dx * k)), cam.qu));
  userTurned = performance.now();
  settle(); draw();
}
function tiltAngle() {            // how far the view is turned from the automatic one, in degrees
  const q = cam.qu; return 2 * Math.acos(Math.min(1, Math.abs(q[3]))) * 180 / Math.PI;
}

// ======================= world data =======================
const D = {};
const MAPS = {};
async function loadWeb() {
  const w1 = M.w1;
  MAPS.w1 = await loadTex(w1.thumb, { r8: true, repeat: true });
  const [L0, L1] = await Promise.all([loadTex(w1.L0, { r8: true, repeat: true }), w1.L1 ? loadTex(w1.L1, { r8: true }) : null]);
  MAPS.w1 = L0; MAPS.w1z = L1;
}
// World 2: 2MRS galaxies, Manticore clusters, the density glow; and the Local Volume galaxies it shares with World 3
const galCool = [0.74, 0.83, 1.0], galWarm = [1.0, 0.83, 0.62];
function galSprite(out, x, y, z, logL, warm, unit) {
  const half = 0.05 * Math.pow(10, 0.33 * (logL - 11)) * unit, amp = Math.min(1.6, Math.max(0.05, 0.55 * Math.pow(10, 0.5 * (logL - 11))));
  out.push(x, y, z, half, galCool[0] + (galWarm[0] - galCool[0]) * warm, galCool[1] + (galWarm[1] - galCool[1]) * warm, galCool[2] + (galWarm[2] - galCool[2]) * warm, amp, 6);
}
async function loadLan() {
  const [j, u8, g0, g1] = await Promise.all([loadJSON('data/w2.json'), loadPacked('data/w2_gal.txt'), loadTex('data/w2_glow_L0.webp'), loadTex('data/w2_glow_L1.webp')]);
  D.lanGal = packedSet(u8.buffer, 7.0, 0.02);
  const n = u8.length / 8, dv = new DataView(u8.buffer), gx = new Float32Array(n), gy = new Float32Array(n), gz = new Float32Array(n), gw = new Float32Array(n);
  for (let i = 0; i < n; i++) { gx[i] = dv.getInt16(i * 8, true) * 0.02; gy[i] = dv.getInt16(i * 8 + 2, true) * 0.02; gz[i] = dv.getInt16(i * 8 + 4, true) * 0.02; gw[i] = Math.pow(10, (u8[i * 8 + 6] / 40 + 8) - 11); }
  const nl = j.lv.length, FL = tr3(F[S_LAN]), gc = LK[S_LAN].door;     // display (kpc) -> SG (Mpc)
  const ax = new Float32Array(n + nl), ay = new Float32Array(n + nl), az = new Float32Array(n + nl), aw = new Float32Array(n + nl);
  ax.set(gx); ay.set(gy); az.set(gz); aw.set(gw);
  j.lv.forEach((g, k) => { const p = mul3(FL, [g[0], g[1], g[2]]); ax[n + k] = p[0] / 1000 + gc[0]; ay[n + k] = p[1] / 1000 + gc[1]; az[n + k] = p[2] / 1000 + gc[2]; aw[n + k] = Math.pow(10, g[3] - 11); });
  D.lanXYZ = { gx: ax, gy: ay, gz: az, gw: aw, n: n + nl };
  const cl = [];
  for (const c of j.clusters) { const lm = c[5], p = c[6]; cl.push(c[0], c[1], c[2], c[3] * 1.15, c[4], 4.6, 0, 0.6 * Math.pow(p, 1.3) * Math.min(1.0, 0.3 + 0.45 * (lm - 14)), 2); }
  D.clus = spriteSet(new Float32Array(cl));
  const lv = [];
  for (const g of j.lv) galSprite(lv, g[0], g[1], g[2], g[3], g[4], 1000);
  D.lvGal = spriteSet(new Float32Array(lv));
  D.lan = j; MAPS.lan0 = g0; MAPS.lan1 = g1;
  draw();
  loadCF4().catch(err => console.error(err));
}
async function loadOrbits() {
  const [m, u8] = await Promise.all([loadJSON('data/w3_orbits.json'), loadPacked('data/w3_orbits.txt')]);
  const nV = u8.length / 8, idx = new Uint32Array(nV + m.lens.length); let k = 0, v0 = 0;
  for (const n of m.lens) { for (let i = 0; i < n; i++) idx[k++] = v0 + i; idx[k++] = 0xFFFFFFFF; v0 += n; }
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, u8, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 8, 6);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, false, 8, 7);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  D.orbits3 = { vao, n: idx.length, m, byName: Object.fromEntries(m.objs.map(o => [o.n, o])) };
  draw();
}
// Cosmicflows-4: basins of attraction (Dupuy & Courtois 2023) and flow lines of the velocity field (Courtois et al. 2023)
async function loadCF4() {
  const [m, fl, bs] = await Promise.all([loadJSON('data/w2_cf4.json'), loadPacked('data/w2_flows.txt'), fetchBytes('data/w2_basins.txt').then(b => new TextDecoder().decode(b))]);
  // flow lines: one LINE_STRIP draw, lines separated by the primitive-restart index
  const nV = fl.length / 8, nI = nV + m.lens.length, idx = new Uint32Array(nI); let k = 0, v0 = 0;
  for (const n of m.lens) { for (let i = 0; i < n; i++) idx[k++] = v0 + i; idx[k++] = 0xFFFFFFFF; v0 += n; }
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, fl, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 8, 6);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, false, 8, 7);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  D.flows = { vao, n: nI };
  // basin envelopes: int16 positions (0.05 Mpc) and normals, uint32 triangles
  const [sv, si] = bs.split('|'), bv = b64bytes(sv), bi = b64bytes(si);
  const vao2 = gl.createVertexArray(); gl.bindVertexArray(vao2);
  const b2 = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b2); gl.bufferData(gl.ARRAY_BUFFER, bv, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 12, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.SHORT, true, 12, 6);
  const i2 = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, i2); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(bi.buffer), gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  D.basins = { vao: vao2 };
  const cols = new Float32Array(33); cols.set([0.5, 0.5, 0.5], 0);
  for (const b of m.basins) cols.set(b.col, 3 * b.k);
  cols.set([1.0, 0.93, 0.78], 30);
  D.cf4 = m; D.cf4cols = cols;
  draw();
}
// a measured spiral (M31, M33) as a volume: face-on maps of light and dust from the surveys, the classical bulge and the
// bar fitted to the 3.6-um light (see About), the layers' heights; the page reads the maps as light = ek * texel^eg
function galVol(sp, m, key) {
  const frame = s => { const u = s.u, v = s.v, n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; return [...u, ...v, ...n]; };
  const b = m.bulge || {};
  return { name: sp.name, cen: sp.pos, loc: frame(sp), rmax: m.rmax, h: m.h ?? 3.0, rtex: m.rtex, emit: key, dust: key + 'd',
    zt: m.zt ?? 0.6, zy: m.zy ?? 0.2, zd: m.zd ?? 0.15, bar: m.bar?.a ?? 1.0, barA: (m.bar?.ang ?? 0) * Math.PI / 180, barW: m.bar?.w ?? 0,
    bulgeR: b.R ?? 1.0, classical: 1, dustK: m.dustK ?? 1.0, bulgeI: b.I ?? 0, bul: { n: b.n ?? 2.2, b: b.b ?? 3.2, p: b.p ?? 0.734, q: b.q ?? 0.8 },
    ek: m.ek ?? 1, eg: m.eg ?? 1, dg: m.dg ?? 1, texel: 2 * m.rtex / (m.texN ?? 2048), autoExp: true, stars: m.stars };
}
const W4K = M.R0 / M.const.w4_texture_prep_R0_kpc;     // World 4's own textures: cut with the Sun at 8.15 kpc, drawn with the Sun at R0
async function loadGal() {
  const [g, L0, dust, L1, L2, m31, m31d, m33, m33d] = await Promise.all([loadJSON('data/w3.json'), loadTex('data/w4_mw_L0_v12.webp'), loadTex('data/w4_mw_dust_v12.webp', { r8: true }),
    loadTex('data/w4_mw_L1_v12.webp'), loadTex('data/w4_mw_L2_v12.webp'), loadTex(M.m31.emit, { cpu: 1024 }), loadTex(M.m31.dust, { r8: true, cpu: 512 }), loadTex(M.m33.emit, { cpu: 1024 }), loadTex(M.m33.dust, { r8: true, cpu: 512 })]);
  D.gal = g; Object.assign(MAPS, { L0, mwDust: dust, L1, L2, m31, m31d, m33, m33d });
  loadOrbits().catch(err => console.error(err));
  const hal = [];
  for (const h of g.halos) hal.push(h.pos[0], h.pos[1], h.pos[2], h.rtrunc ? Math.min(h.rtrunc * 1.6, h.R200) : h.R200, h.c, 0, 0, 0.55, 2);
  D.halos = spriteSet(new Float32Array(hal));
  const sub = [];
  for (const s of g.subs) { const m = Math.pow(10, s[3]); const r = 1.2 * Math.pow(m / 1e8, 1 / 3); sub.push(s[0], s[1], s[2], r, 6, 0, 0, 0.22, 2); }
  D.subs = spriteSet(new Float32Array(sub));
  const near = [], far = [];
  for (const d of g.gal) {
    const L = Math.pow(10, -0.4 * (d[4] - 4.83)), sb = L / (Math.PI * Math.max(d[3], 0.01) ** 2 * 1e6);   // surface brightness, Lsun / pc^2
    const amp = Math.min(1.2, 0.02 + 0.35 * Math.sqrt(sb / 50));
    (d[6] > 1500 ? far : near).push(d[0], d[1], d[2], Math.max(d[3] * 1.6, 0.02), 1.0, 0.9, 0.78, amp, 0);
  }
  D.dw = spriteSet(new Float32Array(near)); D.dwFar = spriteSet(new Float32Array(far));
  const gc = []; for (const c of g.gcs) gc.push(c[0], c[1], c[2], -1.6, 1.0, 0.93, 0.82, 0.55, 1);
  D.gcs = spriteSet(new Float32Array(gc));
  // the three spirals as volumes: the Milky Way at the origin; Andromeda and Triangulum tilted as measured
  const sp = g.spirals;
  const frame = s => { const u = s.u, v = s.v, n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; return [...u, ...v, ...n]; };
  D.vols = [
    // the face-on light is ESA's Gaia-based map; its textures were cut with the Sun at 8.15 kpc, so they are scaled by
    // R0 / 8.15 to put it at R0 (constants file, decision D3); the bar's peanut follows the map's bar, 18 deg from the Sun-centre line
    { name: 'Milky Way', cen: [0, 0, 0], loc: I3, rmax: 22, h: 2.2, rtex: 20 * W4K, emit: 'L0', dust: 'mwDust', zt: 0.3, zy: 0.1, zd: 0.1, bar: 2.2, barA: 71.8 * Math.PI / 180, bulgeR: 1.2, classical: 0, dustK: 1.0, dg: 2, texel: (40 / 4096) * W4K},
    galVol(sp[1], M.m31, 'm31'),
    galVol(sp[2], M.m33, 'm33'),
  ];
  // the resolved stars are drawn up once, a moment after loading, so the first close-up does not stall
  setTimeout(() => { for (const v of D.vols) if (v.stars && v._st === undefined) { v._st = galStars(v); } }, 1200);
  draw();
}
async function loadSN() {
  const [gaia, hyg, j, exo] = await Promise.all([loadPacked('data/w5_gaia.txt'), loadPacked(M.hyg.file), loadJSON('data/w5.json'), loadJSON(M.exo)]);
  D.gaia = packedSet(gaia.buffer, 8.0, 0.005);
  D.hyg = M.hyg.three ? packedSet(hyg.buffer, 8.0, M.hyg.pack) : hygSet(hyg.buffer);
  // stars known to have planets (NASA Exoplanet Archive, within 100 pc): a thin ring around each
  const f = []; for (const h of exo) f.push(h.p[0], h.p[1], h.p[2], -4.5, 0.45, 0.85, 1.0, 0.55, 10);
  D.exo = exo; D.exoSet = spriteSet(new Float32Array(f));
  D.sn = j; draw();
}
// Solar System: positions for 20:00 IST, 24 November 2026 from JPL Horizons; orbits are the osculating ellipses
async function loadSS() {
  const j = await loadJSON('data/w6v3.json');
  D.ss = j; D.ssByName = {}; for (const b of [...j.planets, ...j.moons]) D.ssByName[b.name] = b;
  loadPacked(j.mpc).then(u8 => { D.mpc = packedSet(u8.buffer, 9.0, 0.005); D.mpcN = u8.length / 8; draw(); }).catch(err => console.error(err));
  D.orbits = j.planets.map(p => ({ n: p.name, set: lineSet(p.orbit, true), col: p.orbcol, a: p.a }));
  const belt = (pts, col, a) => { const f = []; for (const p of pts) f.push(p[0], p[1], p[2], -1.0, col[0], col[1], col[2], a, 1); return spriteSet(new Float32Array(f)); };
  D.main = belt(j.belts.main, [0.78, 0.74, 0.68], 0.55); D.troj = belt(j.belts.trojans, [0.85, 0.75, 0.6], 0.55); D.kuiper = belt(j.belts.kuiper, [0.62, 0.72, 0.9], 0.45);
  const P = j.planets.find(p => p.name === 'Earth');
  D.moonOrbit = lineSet(j.moon_orbit_km, true);           // geocentric km
  D.helio = j.heliopause; D.ts = j.ts;
  D.oort = spriteSet(new Float32Array([0, 0, 0, 100000, 0.55, 0.62, 0.8, 0.5, 4]));
  // surface maps, when the kit has delivered them (otherwise each body is drawn from its measured colour)
  for (const b of [...j.planets, ...j.moons, j.sun]) {
    if (b.tex) loadTex(b.tex, { wrapS: true }).then(t => { b._tex = t; draw(); }).catch(() => {});
    if (b.night) loadTex(b.night, { wrapS: true }).then(t => { b._night = t; draw(); }).catch(() => {});
  }
  // Saturn's rings: radial optical-depth profile (Voyager and Cassini occultations, simplified) -> RGBA texture
  const sat = j.planets.find(p => p.name === 'Saturn'), R = sat.r, prof = j.rings.saturn, n = 1024, rgba = new Uint8Array(n * 4);
  const r0 = prof.r0, r1 = prof.r1;
  for (let i = 0; i < n; i++) {
    const r = (r0 + (r1 - r0) * (i + 0.5) / n) * R; let tau = 0, col = [0.8, 0.75, 0.65];
    for (const s of prof.seg) if (r >= s[0] && r < s[1]) { tau = s[2]; col = s[3]; }
    for (const g of prof.gaps) if (Math.abs(r - g[0]) < g[1] / 2) tau *= 0.03;
    const ripple = 1 + prof.ripple * Math.sin(r * 0.0021) * Math.sin(r * 0.00057 + 1.7);    // ringlet texture, illustrative
    tau = Math.max(0, tau * (r > 92000 && r < 117580 ? ripple : 1));
    rgba[4 * i] = col[0] * 255; rgba[4 * i + 1] = col[1] * 255; rgba[4 * i + 2] = col[2] * 255; rgba[4 * i + 3] = Math.min(255, tau / 4 * 255);
  }
  sat._ringTex = dataTex(n, 1, rgba); sat._ring = [r0, r1];
  const pts = [];
  for (const p of j.planets) pts.push(...p.pos, -1, p.col[0], p.col[1], p.col[2], 1, 1);
  D.planetPts = spriteSet(new Float32Array(pts));
  draw();
}
async function loadEarth() { M.earth.moonB = M.earth.moonB.flat ? M.earth.moonB.flat() : M.earth.moonB; }

// ======================= drawing =======================
const NEAR = 2.5;              // the camera sits this many view-widths in front of the pivot: nearer things are not drawn
const inFront = (v, p) => mul3(v.R, sub3(p, v.c))[2] > NEAR * v.w;
let raf = 0;
function draw() { if (!raf) raf = requestAnimationFrame(frame); }
function setCam(pr, v, rel) {   // rel: an anchor subtracted in double precision (camera centre relative to it)
  const c = rel ? sub3(v.c, rel) : v.c;
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uC, c[0], c[1], c[2]);
  gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
}
function quad3(v, tex, P, U, V, a, opt = {}) {
  const pr = progQuad; gl.useProgram(pr.p); setCam(pr, v);
  gl.uniform3f(pr.u.uP, ...P); gl.uniform3f(pr.u.uU, ...U); gl.uniform3f(pr.u.uV, ...V);
  const p2 = opt.p2 || [P[0], P[1]], h2 = opt.h2 || [len3(U), len3(V)];
  gl.uniform2f(pr.u.uP2, p2[0], p2[1]); gl.uniform2f(pr.u.uH2, h2[0], h2[1]);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(pr.u.uTex, 0);
  gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uFeather, opt.feather || 0);
  const c = opt.cut || [0, 0, 1, 0.1]; gl.uniform4f(pr.u.uCut, c[0], c[1], c[2], c[3]); gl.uniform1f(pr.u.uCutA, opt.cutA || 0);
  gl.uniform1f(pr.u.uDustOn, opt.dust ? 1 : 0);
  if (opt.dust) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, opt.dust); gl.uniform1i(pr.u.uDustT, 1); }
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
function sprites(v, set, a, opt = {}) {
  if (!set || a <= 0.002) return;
  const pr = progPts; gl.useProgram(pr.p); setCam(pr, v, opt.rel);
  gl.uniform1f(pr.u.uMinPx, (opt.minPx ?? 0.8) * dpr); gl.uniform1f(pr.u.uMaxPx, (opt.maxPx ?? 4000) * dpr); gl.uniform1f(pr.u.uPxSize, dpr);
  gl.uniform1f(pr.u.uGain, opt.gain ?? 1); gl.uniform1f(pr.u.uLmin, opt.lmin ?? -99); gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uPack, set.pack || 1);
  const sl = opt.slab || [0, 0, 0]; gl.uniform3f(pr.u.uSlab, sl[0], sl[1], sl[2] || 0);
  gl.uniform1f(pr.u.uNear, NEAR * v.w);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.uniform1i(pr.u.uLut, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, palTex); gl.uniform1i(pr.u.uPal, 2);
  if (set.kind != null) gl.vertexAttrib1f(3, set.kind);
  gl.bindVertexArray(set.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, opt.count ? Math.min(opt.count, set.n) : set.n); gl.bindVertexArray(null);
}
function lines(v, set, col, a, rel, unit = 1) {
  if (!set || a <= 0.002) return;
  const pr = progLine; gl.useProgram(pr.p);
  const c = rel ? sc3(sub3(v.c, rel), unit) : v.c;
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uC, c[0], c[1], c[2]);
  gl.uniform1f(pr.u.uS, v.s * unit / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform4f(pr.u.uCol, col[0], col[1], col[2], a);
  gl.bindVertexArray(set.vao); gl.drawArrays(set.loop ? gl.LINE_LOOP : gl.LINE_STRIP, 0, set.n); gl.bindVertexArray(null);
}
const facing = (v, axis) => Math.abs(dot3([v.R[6], v.R[7], v.R[8]], axis));   // 1 when a plane with this normal faces the viewer

// ---- World 1 ----
function drawWeb(v, a) {
  if (!MAPS.w1) return;
  const pr = progMap; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uRT, true, tr3(v.R)); gl.uniform3f(pr.u.uC, ...v.c);
  gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uA, a); gl.uniform4f(pr.u.uEnc, M.w1.enc[0], M.w1.enc[1], M.w1.disp[0], M.w1.disp[1]); gl.uniform1f(pr.u.uBox, 500.0);
  const z = M.w1.L1box; gl.uniform4f(pr.u.uL1, z[0], z[1], z[2], 0); gl.uniform1f(pr.u.uL1a, MAPS.w1z ? smooth(260, 120, v.w) : 0);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, MAPS.w1); gl.uniform1i(pr.u.uMap, 0);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, MAPS.w1z || MAPS.w1); gl.uniform1i(pr.u.uMap1, 2);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.uniform1i(pr.u.uLut, 1);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
}
// ---- World 2 ----
let slabZ = 0, slabT = 0, slabKey = '';
const slabSigma = w => Math.min(42, Math.max(3.5, 0.11 * w)) * (1 + 2.5 * (1 - smooth(0.0, 25.0, 90 - tiltAngle())));
function slabTarget(v) {      // view depth of the strongest concentration of galaxies along the line of sight through the middle
  const { gx, gy, gz, gw, n } = D.lanXYZ, w = v.w, R = v.R;
  const sig = slabSigma(w), bw = Math.max(0.75, sig * 0.4), Z = 140, nb = Math.ceil(2 * Z / bw);
  const h = new Float64Array(nb), rr = 0.3 * w, inv = 1 / (2 * rr * rr), lim = 2.5 * rr;
  const cx = v.c[0], cy = v.c[1], cz = v.c[2];
  for (let i = 0; i < n; i++) {
    const px = gx[i] - cx, py = gy[i] - cy, pz = gz[i] - cz;
    const dx = R[0] * px + R[1] * py + R[2] * pz; if (dx > lim || dx < -lim) continue;
    const dy = R[3] * px + R[4] * py + R[5] * pz; if (dy > lim || dy < -lim) continue;
    const z = R[6] * px + R[7] * py + R[8] * pz; if (z <= -Z || z >= Z) continue;
    const d2 = gx[i] * gx[i] + gy[i] * gy[i] + gz[i] * gz[i];
    h[Math.floor((z + Z) / bw)] += Math.pow(gw[i], 0.4) * Math.exp(-(dx * dx + dy * dy) * inv) / (1 + d2 / 3600);
  }
  const s = sig / bw, kr = Math.ceil(3 * s), k = []; for (let j = -kr; j <= kr; j++) k.push(Math.exp(-0.5 * (j / s) ** 2));
  let best = -1, bi = Math.floor(Z / bw);
  for (let b = 0; b < nb; b++) {
    let val = 0; for (let j = -kr; j <= kr; j++) { const q = b + j; if (q >= 0 && q < nb) val += h[q] * k[j + kr]; }
    const z = (b + 0.5) * bw - Z; val *= Math.exp(-0.5 * (z / 80) ** 2);
    if (val > best) { best = val; bi = b; }
  }
  return best > 0 ? ((bi + 0.5) * bw - Z) * (1 - smooth(140, 300, w)) : 0;
}
function updateSlab(v) {
  if (!D.lanXYZ) return 0;
  const key = `${v.c.map(x => x.toFixed(3)).join()},${v.w.toFixed(3)},${RVkey}`;
  if (key !== slabKey) { slabKey = key; slabT = slabTarget(v); }
  const d = slabT - slabZ;
  if (Math.abs(d) > 0.03 * slabSigma(v.w)) { slabZ += d * 0.22; draw(); } else slabZ = slabT;
  return slabZ;
}
function slabFocus() {        // the pivot in World 2: the galaxies at the slab's depth under the middle of the screen
  const v = viewOf(S_LAN); return add3(v.c, sc3(viewDir(v.R), slabZ));
}
function drawLan(v, a, door) {
  if (!D.lan) return;
  const w = v.w, face = facing(v, [0, 0, 1]);
  const ag = a * (0.38 + 0.62 * smooth(70, 280, w)) * smooth(8, 28, w) * smooth(0.55, 0.93, face);
  if (ag > 0.002) {
    const a1 = smooth(250, 140, w), L0 = D.lan.meta.glow.L0, L1 = D.lan.meta.glow.L1;
    quad3(v, MAPS.lan0, [0, 0, slabZ * 0], [L0, 0, 0], [0, L0, 0], ag, { cut: [0, 0, L1, 0.12], cutA: a1 });
    quad3(v, MAPS.lan1, [0, 0, 0], [L1, 0, 0], [0, L1, 0], ag * a1, { feather: 0.1 });
  }
  const zc = slabZ, sig = slabSigma(w);
  const q = project(v, door), prox = 1 - smooth(0.45, 1.0, Math.hypot(q[0] - W / 2, q[1] - H / 2) / W);
  const aOwn = a * (1 - (1 - smooth(10, 24, w)) * prox);
  sprites(v, D.clus, a * band(w, 3, 3000) * (0.45 + 0.4 * smooth(10, 80, w)), { slab: [zc, sig * 1.15, 0.0], minPx: 1.4 });
  sprites(v, D.lanGal, aOwn, { slab: [zc, sig, 0.0], gain: 1.35 });
  drawCF4(v, a, zc, sig);
}
const REDUCED = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
let animWant = false;                 // something on screen moves: keep drawing frames
function drawCF4(v, a, zc, sig) {
  if (!D.cf4 || !FLOWS.on) return;
  const w = v.w, m = D.cf4;
  const aB = a * band(w, 45, 5000) * 0.85, aF = a * band(w, 9, 520) * smooth(0.5, 0.9, a);
  if (aB > 0.002) {
    const pr = progBasin; gl.useProgram(pr.p); setCam(pr, v);
    gl.uniform1f(pr.u.uPack, m.pack); gl.uniform1f(pr.u.uNear, NEAR * v.w); gl.uniform1f(pr.u.uRf, 420.0); gl.uniform3f(pr.u.uSlab, zc, sig * 3.0, 0.12);
    gl.bindVertexArray(D.basins.vao);
    for (const b of m.basins) {
      gl.uniform3f(pr.u.uCol, ...b.col); gl.uniform1f(pr.u.uA, aB * (b.k === 1 ? 1.0 : 0.55));
      gl.drawElements(gl.TRIANGLES, b.ni, gl.UNSIGNED_INT, b.i0 * 4);
    }
    gl.bindVertexArray(null);
  }
  if (aF > 0.002) {
    const pr = progFlow; gl.useProgram(pr.p); setCam(pr, v);
    gl.uniform1f(pr.u.uPack, m.pack); gl.uniform1f(pr.u.uNear, NEAR * v.w);
    gl.uniform3f(pr.u.uSlab, zc, sig * 2.0, 0.025);
    gl.uniform3fv(pr.u.uCols, D.cf4cols); gl.uniform1f(pr.u.uA, aF * 0.9); gl.uniform1f(pr.u.uLG, smooth(700, 250, w));
    gl.uniform1f(pr.u.uTime, REDUCED ? 0 : performance.now() / 1000);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.bindVertexArray(D.flows.vao); gl.drawElements(gl.LINE_STRIP, D.flows.n, gl.UNSIGNED_INT, 0); gl.bindVertexArray(null);
    gl.blendFunc(gl.ONE, gl.ONE);
    if (!REDUCED) animWant = true;
  }
}
const FLOWS = { on: PREF.flows !== false };      // the moving lines: Cosmicflows-4 streams (World 2), satellite orbits (World 3)
// ---- galaxies as volumes ----
function drawVolume(v, g, a, gain = 1) {
  if (a <= 0.002 || !MAPS[g.emit] || inFront(v, g.cen)) return;
  const q = project(v, g.cen), rpx = g.rmax / v.s;
  if (q[0] + rpx < -50 || q[0] - rpx > W + 50 || q[1] + rpx < -50 || q[1] - rpx > H + 50) return;
  const pr = progVol; gl.useProgram(pr.p); setCam(pr, v);
  gl.uniform3f(pr.u.uCen, ...g.cen); gl.uniform1f(pr.u.uRb, g.rmax);
  gl.uniformMatrix3fv(pr.u.uLoc, true, g.loc);
  gl.uniform1f(pr.u.uRmax, g.rmax); gl.uniform1f(pr.u.uH, g.h); gl.uniform1f(pr.u.uRtex, g.rtex); gl.uniform1f(pr.u.uGain, a * gain);
  gl.uniform1f(pr.u.uDustK, g.dustK); gl.uniform1f(pr.u.uZt, g.zt); gl.uniform1f(pr.u.uZy, g.zy); gl.uniform1f(pr.u.uZd, g.zd);
  gl.uniform1f(pr.u.uBar, g.bar); gl.uniform1f(pr.u.uBarA, g.barA); gl.uniform1f(pr.u.uBulgeR, g.bulgeR); gl.uniform1f(pr.u.uClassical, g.classical); gl.uniform1f(pr.u.uBulgeI, g.bulgeI || 0);
  gl.uniform1f(pr.u.uSteps, Math.max(18, Math.round((rpx > 900 ? 56 : 72) * quality)));
  const B = g.bul || { n: 2.2, b: 3.2, p: 0.734, q: 0.8 };
  gl.uniform1f(pr.u.uEk, g.ek ?? 1); gl.uniform1f(pr.u.uEg, g.eg ?? 1); gl.uniform1f(pr.u.uDg, g.dg ?? 1);
  gl.uniform1f(pr.u.uBn, 1 / B.n); gl.uniform1f(pr.u.uBb, B.b); gl.uniform1f(pr.u.uBp, B.p); gl.uniform1f(pr.u.uBq, B.q);
  gl.uniform1f(pr.u.uBarW, g.barW ?? (g.classical ? 0 : 0.85));
  // below a texel of the map (once a texel covers more than about a pixel) the volume gains noise detail
  const tex = g.texel || 2 * g.rtex / 4096;
  gl.uniform1f(pr.u.uDet, smooth(0.8, 3.0, tex / v.s) * (g.det ?? 1)); gl.uniform1f(pr.u.uDetS, 32 * tex);
  gl.uniform1f(pr.u.uExp, g._exp ?? 1);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, MAPS[g.emit]); gl.uniform1i(pr.u.uEmit, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, MAPS[g.dust]); gl.uniform1i(pr.u.uDust, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, noiseTex); gl.uniform1i(pr.u.uNoise, 2);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
function mwLevels(v, a, k) {    // the nested face-on Milky Way maps; k: space units per kpc (1 in World 3/4, 1000 in World 5)
  if (!MAPS.L0) return;
  const R0 = M.R0, w = v.w / k;
  const a1 = smooth(34, 22, w), a2 = smooth(10, 6.5, w);
  const ox = 0, oy = k === 1 ? 0 : R0 * k, c1 = [ox, oy - R0 * k, 0], s1 = 5 * k, s2 = 1.5 * k;
  if (k === 1) quad3(v, MAPS.L0, [0, 0, 0], [20, 0, 0], [0, 20, 0], a, { cut: [c1[0], c1[1], s1, 0.12], cutA: a1, dust: MAPS.mwDust });
  quad3(v, MAPS.L1, c1, [s1, 0, 0], [0, s1, 0], a * (k === 1 ? a1 : 1), { feather: 0.06, cut: [c1[0], c1[1], s2, 0.15], cutA: a2 });
  quad3(v, MAPS.L2, c1, [s2, 0, 0], [0, s2, 0], a * a2, { feather: 0.08 });
}
// a camera's exposure for close views of a measured galaxy: the light around the view centre sets it, so the bulge and
// the inner disc keep their structure instead of burning out; far away the exposure is the page's usual one
function galLight(g, x, y) {      // face-on light at disc (x, y): the map (CPU copy) plus the classical bulge's column
  const c = MAPS[g.emit] && MAPS[g.emit]._cpu; if (!c) return 0;
  const n = c.n, i = Math.floor((x / (2 * g.rtex) + 0.5) * n), j = Math.floor((0.5 - y / (2 * g.rtex)) * n);
  let e = 0;
  if (i >= 0 && j >= 0 && i < n && j < n) { const k = 4 * (j * n + i); for (let q = 0; q < 3; q++) e += (g.ek ?? 1) * Math.pow(c.d[k + q] / 255, g.eg ?? 1) / 3; }
  if (g.bulgeI > 0) {
    const B = g.bul, R = Math.hypot(x, y) / g.bulgeR;
    if (!B.J0) { let J = 0; const dt = 0.002; for (let t = 0; t < 30; t += dt) { const r = Math.hypot(1, t); J += 2 * Math.pow(r, -B.p) * Math.exp(-B.b * Math.pow(r, 1 / B.n)) * dt; } B.J0 = J / Math.exp(-B.b); }
    e += B.q * g.bulgeR * B.J0 * g.bulgeI * Math.exp(-B.b * Math.pow(Math.max(R, 0.03), 1 / B.n)) * 0.79;
  }
  return e;
}
function galRayLight(g, v, ox, oy) {     // the page's own line-of-sight sum (no noise), on the CPU, for one ray of the view
  const R = v.R, L = g.loc, nn = Math.hypot(L[6], L[7], L[8]);
  const w0 = [v.c[0] + ox * R[0] + oy * R[3] - g.cen[0], v.c[1] + ox * R[1] + oy * R[4] - g.cen[1], v.c[2] + ox * R[2] + oy * R[5] - g.cen[2]];
  const dw = [-R[6], -R[7], -R[8]];
  const loc = a => [L[0] * a[0] + L[1] * a[1] + L[2] * a[2], L[3] * a[0] + L[4] * a[1] + L[5] * a[2], (L[6] * a[0] + L[7] * a[1] + L[8] * a[2]) / nn];
  const o = loc(w0), d = loc(dw);
  let t0 = -1e9, t1 = 1e9;
  if (Math.abs(d[2]) > 1e-4) { const ta = (-g.h - o[2]) / d[2], tb = (g.h - o[2]) / d[2]; t0 = Math.min(ta, tb); t1 = Math.max(ta, tb); } else if (Math.abs(o[2]) > g.h) return 0;
  const b = o[0] * d[0] + o[1] * d[1] + o[2] * d[2], cc = o[0] * o[0] + o[1] * o[1] + o[2] * o[2] - g.rmax * g.rmax, disc = b * b - cc;
  if (disc <= 0) return 0;
  t0 = Math.max(t0, -b - Math.sqrt(disc)); t1 = Math.min(t1, -b + Math.sqrt(disc)); if (t1 <= t0) return 0;
  const B = g.bul, n = 96, dt = (t1 - t0) / n, sech2 = (z, h) => { const e = Math.exp(-2 * Math.abs(z) / h); return 4 * e / ((1 + e) * (1 + e)) / (2 * h); };
  const c = MAPS[g.emit]._cpu, N = c.n, dc = MAPS[g.dust] && MAPS[g.dust]._cpu;
  let C = 0, T = 1;
  for (let i = 0; i < n && T > 0.01; i++) {
    const t = t0 + (i + 0.5) * dt, x = o[0] + d[0] * t, y = o[1] + d[1] * t, z = o[2] + d[2] * t;
    const ii = Math.floor((x / (2 * g.rtex) + 0.5) * N), jj = Math.floor((0.5 - y / (2 * g.rtex)) * N);
    let e = 0, tau = 0;
    if (ii >= 0 && jj >= 0 && ii < N && jj < N) {
      const k = 4 * (jj * N + ii); for (let q = 0; q < 3; q++) e += (g.ek ?? 1) * Math.pow(c.d[k + q] / 255, g.eg ?? 1) / 3;
      if (dc) { const M2 = dc.n, i2 = Math.floor(ii * M2 / N), j2 = Math.floor(jj * M2 / N); tau = g.dustK * 4 * Math.pow(dc.d[4 * (j2 * M2 + i2)] / 255, g.dg ?? 1); }
    }
    if (g.bulgeI > 0) { const rb = Math.max(Math.hypot(x, y, z / B.q) / g.bulgeR, 0.03); C += T * 0.79 * g.bulgeI * Math.pow(rb, -B.p) * Math.exp(-B.b * Math.pow(rb, 1 / B.n)) * dt; }
    C += T * e * (0.88 * sech2(z, g.zt) + 0.12 * Math.exp(-Math.abs(z) / (3 * g.zt)) / (6 * g.zt)) * dt;
    T *= Math.exp(-tau * sech2(z, g.zd) * dt);
  }
  return C * (0.3 + 0.7 * Math.abs(d[2]));
}
function galExposure(v, g) {
  if (!g.autoExp || !(MAPS[g.emit] && MAPS[g.emit]._cpu)) return 1;
  const near = smooth(g.rmax * 1.1, g.rmax * 0.35, v.w); if (near <= 0) return 1;
  // the light the page draws across the middle of the view (3 x 3 rays), as the film sees it; like a camera's metering,
  // the exposure keys on the log-average, so a bright bulge does not plunge the disc around it into darkness
  const r = 0.28 * v.w; let lg = 0;
  for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) lg += Math.log(Math.max(1.35 * galRayLight(g, v, a * r * W / Math.max(W, H), b * r * H / Math.max(W, H)), 0.02)) / 9;
  const k = Math.min(1, 0.55 / Math.exp(lg));
  return Math.exp(Math.log(Math.max(k, 0.01)) * near);
}
function stepExposure(v) {
  if (!D.vols) return;
  for (const g of D.vols) {
    const t = galExposure(v, g), c = g._exp ?? 1;
    g._exp = Math.abs(t - c) < 0.003 * t ? t : c * Math.pow(t / c, 0.3);     // eases over a few frames, in log
    if (g._exp !== t) animWant = true;
  }
}
// resolved stars of a measured galaxy, for close views: drawn from its own maps (young stars where the light is blue, old
// giants everywhere, the bulge's giants from its fitted profile), as representative bright stars, not a census
function galStars(g) {
  const c = MAPS[g.emit] && MAPS[g.emit]._cpu, opt = g.stars; if (!c || !opt) return null;
  let seed = opt.seed ?? 31; const rnd = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return (seed + 0.5) / 4294967296; };
  const n = c.n, cell = 2 * g.rtex / n, L = g.loc, nn = Math.hypot(L[6], L[7], L[8]);
  const wy = new Float64Array(n * n), wo = new Float64Array(n * n);
  for (let k = 0; k < n * n; k++) {
    const r = (g.ek ?? 1) * Math.pow(c.d[4 * k] / 255, g.eg ?? 1), gg = (g.ek ?? 1) * Math.pow(c.d[4 * k + 1] / 255, g.eg ?? 1), b = (g.ek ?? 1) * Math.pow(c.d[4 * k + 2] / 255, g.eg ?? 1);
    const yf = Math.min(1, Math.max(0, ((b - r) / Math.max(gg, 1e-6) + 0.525) / 1.168)), lum = (r + gg + b) / 3;
    wy[k] = (k ? wy[k - 1] : 0) + lum * yf; wo[k] = (k ? wo[k - 1] : 0) + lum * (1 - yf);
  }
  const pick = (cdf) => { const t = rnd() * cdf[cdf.length - 1]; let lo = 0, hi = cdf.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (cdf[m] < t) lo = m + 1; else hi = m; } return lo; };
  const Ny = opt.young ?? 0, No = opt.old ?? 0, Nb = opt.bulge ?? 0, N = Ny + No + Nb;
  const buf = new ArrayBuffer(N * 8), I16 = new Int16Array(buf), U8 = new Uint8Array(buf);
  const pal = T => Math.max(0, Math.min(255, Math.round(255 * Math.log(T / 2000) / Math.log(21))));
  const put = (i, x, y, z, Lsun, T) => {
    const X = x * L[0] + y * L[3] + z * L[6] / nn, Y = x * L[1] + y * L[4] + z * L[7] / nn, Z = x * L[2] + y * L[5] + z * L[8] / nn;
    I16[4 * i] = Math.round(X * 1000); I16[4 * i + 1] = Math.round(Y * 1000); I16[4 * i + 2] = Math.round(Z * 1000);
    U8[8 * i + 6] = Math.max(0, Math.min(255, Math.round((Math.log10(Lsun) + 6) * 20))); U8[8 * i + 7] = pal(T);
  };
  const sech2z = h => h * Math.atanh(Math.min(0.999999, Math.max(-0.999999, 2 * rnd() - 1)));
  let i = 0;
  for (let k = 0; k < Ny; k++, i++) {            // young: main-sequence O/B stars and blue supergiants, a few red supergiants
    const q = pick(wy), x = ((q % n) + rnd()) * cell - g.rtex, y = g.rtex - (Math.floor(q / n) + rnd()) * cell;
    const rsg = rnd() < 0.08, Ls = rsg ? 2e4 * Math.pow(10, rnd()) : 500 * Math.pow(1 - rnd() * (1 - Math.pow(600, -1)), -1), T = rsg ? 3500 + 700 * rnd() : 9000 + 26000 * rnd() * rnd();
    put(i, x, y, sech2z(g.zy * 0.8), Ls, T);
  }
  for (let k = 0; k < No; k++, i++) {            // old: red giants and the asymptotic giant branch, up to ~3000 Lsun
    const q = pick(wo), x = ((q % n) + rnd()) * cell - g.rtex, y = g.rtex - (Math.floor(q / n) + rnd()) * cell;
    put(i, x, y, sech2z(g.zt), 40 * Math.pow(1 - rnd() * (1 - Math.pow(75, -1.2)), -1 / 1.2), 3500 + 1400 * Math.pow(rnd(), 0.8));
  }
  if (Nb > 0 && g.bulgeI > 0) {                   // the classical bulge: radii from its 3-D profile (r^2 rho(r), tabulated)
    const B = g.bul, rs = [], cdf = []; let acc = 0;
    for (let t = 0; t < 600; t++) { const r = 0.004 * Math.pow(1.012, t) * g.bulgeR; const rb = r / g.bulgeR; acc += r * r * Math.pow(rb, -B.p) * Math.exp(-B.b * Math.pow(rb, 1 / B.n)) * r * 0.012; rs.push(r); cdf.push(acc); }
    for (let k = 0; k < Nb; k++, i++) {
      const t = rnd() * acc; let j = 0; while (cdf[j] < t) j++;
      const r = rs[j], cz = 2 * rnd() - 1, ph = 2 * Math.PI * rnd(), sz = Math.sqrt(1 - cz * cz);
      put(i, r * sz * Math.cos(ph), r * sz * Math.sin(ph), r * cz * B.q, 40 * Math.pow(1 - rnd() * (1 - Math.pow(75, -1.2)), -1 / 1.2), 3500 + 1300 * Math.pow(rnd(), 0.8));
    }
  }
  const set = packedSet(new Uint8Array(buf, 0, i * 8), 11.0, 0.001); set.n = i;
  return set;
}
function drawLocalVolume(v, aLV) {       // luminous objects shared by Worlds 2 and 3: drawn once, so the hand-off is exact
  if (aLV <= 0.002) return;
  const w = v.w;
  if (D.lvGal) sprites(v, D.lvGal, aLV * (D.vols ? 1 : 1), { gain: 1.35 });
  if (!D.gal) return;
  sprites(v, D.dwFar, aLV * band(w, 900, 60000), { minPx: 1.1, gain: 1.0 });
  sprites(v, D.dw, aLV * band(w, 8, 40000), { minPx: 0.9 });
  const fMW = facing(v, [0, 0, 1]), flat = smooth(0.955, 0.988, fMW) * smooth(60, 30, w);
  stepExposure(v);
  for (const g of D.vols) {
    const isMW = g.name === 'Milky Way';
    const aV = aLV * (isMW ? 1 - flat : 1) * smooth(0.5, 3, g.rmax / v.s);
    drawVolume(v, g, aV);
    if (g.stars && aV > 0.002 && !inFront(v, g.cen)) {     // resolved stars fade in as you come close
      const aS = aV * smooth(g.rmax * 0.75, g.rmax * 0.22, v.w);
      if (aS > 0.002) {
        if (g._st === undefined) g._st = galStars(g);
        if (g._st) sprites(v, g._st, aS, { rel: g.cen, gain: (g.stars.gain ?? 1) * Math.min(1.6, Math.pow(g.rmax * 0.3 / v.w, 0.25)) * (g._exp ?? 1) ** 0.5, minPx: 0.7 });
      }
    }
  }
  if (flat > 0.002) mwLevels(v, aLV * flat, 1);
}
function drawGal(v, a) {
  if (!D.gal) return;
  const w = v.w;
  sprites(v, D.halos, a * band(w, 160, 9000) * 0.75);
  sprites(v, D.subs, a * band(w, 220, 2500) * 0.6);
  sprites(v, D.gcs, a * band(w, 6, 900), { minPx: 1.0 });
  drawTrails(v, a);
}
const TRAIL_COLS = new Float32Array([0.55, 0.82, 1.0, 1.0, 0.72, 0.42, 0.86, 0.68, 1.0, 0.62, 0.95, 0.72, 1.0, 0.86, 0.62, 0.92, 0.72, 1.0, 1.0, 0.78, 0.48, 1, 1, 1]);
function drawTrails(v, a) {
  const O = D.orbits3; if (!O || !FLOWS.on || a <= 0.002) return;
  const w = v.w, sat = band(w, 70, 1800), far = band(w, 120, 9000), fld = band(w, 400, 9000);     // the satellites' paths fade out below ~70 kpc
  if (sat + far + fld < 0.002) return;
  const pr = progTrail; gl.useProgram(pr.p); setCam(pr, v);
  gl.uniform1f(pr.u.uPack, O.m.pack); gl.uniform1f(pr.u.uNear, NEAR * v.w);
  gl.uniform1fv(pr.u.uVis, new Float32Array([sat, sat, far, fld, far, far, sat, 0]));
  gl.uniform3fv(pr.u.uCols, TRAIL_COLS); gl.uniform1f(pr.u.uA, a * 0.85); gl.uniform1f(pr.u.uTime, REDUCED ? 0 : performance.now() / 1000);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.bindVertexArray(O.vao); gl.drawElements(gl.LINE_STRIP, O.n, gl.UNSIGNED_INT, 0); gl.bindVertexArray(null);
  gl.blendFunc(gl.ONE, gl.ONE);
  if (!REDUCED) animWant = true;
}
// ---- World 5 ----
function drawSN(v, a) {
  const w = v.w;
  const bg = smooth(150, 3200, w) * 0.65 * smooth(0.6, 0.95, facing(v, [0, 0, 1]));
  if (MAPS.L1 && bg > 0.002) mwLevels(v, a * bg * 0.85, 1000);
  if (D.hyg) {
    const gain = Math.min(1.25, Math.max(0.32, Math.pow(w / 40, -0.22)));
    const lmin = w > 900 ? 1.2 : (w > 250 ? 0.3 : -99);
    const flatH = M.hyg.three ? 1 : smooth(0.86, 0.97, facing(v, [0, 0, 1]));     // the old HYG file has no depths
    sprites(v, D.hyg, a * flatH, { minPx: 0.9, maxPx: 7, gain, lmin });
  }
  if (D.gaia) {
    const gain = Math.min(1.4, Math.max(0.35, Math.pow(w / 20, -0.25)));
    const lmin = w > 300 ? 0.5 : (w > 120 ? -1.0 : -99);
    sprites(v, D.gaia, a * smooth(400, 160, w), { minPx: 0.8, maxPx: 7, gain, lmin });
  }
  if (D.exoSet) sprites(v, D.exoSet, a * band(w, 0.25, 26) * 0.8, { gain: 1.0 });
}
// ---- World 6 and the planets ----
const KM_AU = 1 / 149597870.7;
function globe(v, b, pos, a, opt = {}) {   // opt: unit (space units per km), B (body axes in space coordinates), sunB, add
  if (b.B && b.B.length === 3) b.B = b.B.flat();
  const unit = opt.unit ?? KM_AU, B = opt.B || b.B;
  const rad = b.r * unit, rpx = rad / v.s;
  if (rpx < 1.2) return false;
  if (inFront(v, pos)) return true;
  const cv = mul3(v.R, sub3(pos, v.c));
  if (Math.abs(cv[0]) / v.s - rpx * 1.5 > W || Math.abs(cv[1]) / v.s - rpx * 1.5 > H) return true;
  const V2B = mm3(B, tr3(v.R));
  const sunB = opt.sun ? [0, 0, 1] : (opt.sunB || mul3(B, sc3(pos, -1 / Math.max(len3(pos), 1e-12))));
  if (rpx > 260) {                         // finer maps once the body is large on the screen
    if (b.texHi && !b._qT) { b._qT = 1; loadTex(b.texHi, { wrapS: true }).then(t => { b._texHi = t; draw(); }).catch(() => {}); }
    if (b.nightHi && !b._qN) { b._qN = 1; loadTex(b.nightHi, { wrapS: true }).then(t => { b._nightHi = t; draw(); }).catch(() => {}); }
  }
  const P = b.patch;
  if (P && rpx > 650 && !P._q) { P._q = 1; Promise.all([loadTex(P.day), loadTex(P.night)]).then(([d, n]) => { P._d = d; P._n = n; draw(); }).catch(() => {}); }
  const tex = b._texHi || b._tex, night = b._nightHi || b._night;
  const pr = progGlobe; gl.useProgram(pr.p);
  gl.uniform3f(pr.u.uCV, ...cv); gl.uniform1f(pr.u.uRb, rad * (1.0 + 3.2 * (b.atmW || 0)) * 1.02); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uRad, rad); gl.uniform1f(pr.u.uFlat, b.flat || 0);
  gl.uniformMatrix3fv(pr.u.uV2B, true, V2B); gl.uniform3f(pr.u.uSunB, ...sunB);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex || lutTex); gl.uniform1i(pr.u.uTex, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, night || lutTex); gl.uniform1i(pr.u.uNight, 1);
  const hasP = !!(P && P._d && rpx > 650);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, hasP ? P._d : lutTex); gl.uniform1i(pr.u.uPday, 3);
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, hasP ? P._n : lutTex); gl.uniform1i(pr.u.uPnight, 4);
  gl.uniform1i(pr.u.uHasPatch, hasP ? 1 : 0); gl.uniform4f(pr.u.uPbox, ...(P ? P.box : [0, 0, 1, 1]));
  gl.uniform1i(pr.u.uHasTex, tex ? 1 : 0); gl.uniform1i(pr.u.uHasNight, night ? 1 : 0); gl.uniform1i(pr.u.uType, b.type || 0);
  gl.uniform3f(pr.u.uAlb, ...b.col); gl.uniform3f(pr.u.uAtm, ...(b.atm || [0, 0, 0])); gl.uniform1f(pr.u.uAtmW, b.atmW || 0);
  gl.uniform1f(pr.u.uGain, a * (b.gain || 1)); gl.uniform1f(pr.u.uW0, 0); gl.uniform1f(pr.u.uOpac, Math.min(1, a));
  const wkm = v.w / unit, mk = opt.moonB ? smooth(150, 60, wkm) : 0;          // as the campus takes over, night as it is rendered there
  const IB = D.iisc, hasB = !!(opt.moonB && mk > 0 && IB && IB.blrT);
  gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, hasB ? IB.blrT : lutTex); gl.uniform1i(pr.u.uBlrG, 5); gl.uniform1i(pr.u.uHasBlr, hasB ? 1 : 0);
  if (hasB) { const o = IB.J.origin; gl.uniform4f(pr.u.uBlrGeo, o[0], o[1], 111320 * Math.cos(o[0] * Math.PI / 180), 110574); gl.uniform1f(pr.u.uBlrHalf, IB.BL.light.box[2]); gl.uniform1f(pr.u.uBlrKG, IB.BL.light.scale * NIGHT.lamp); }
  gl.uniform3f(pr.u.uMoonB, ...(opt.moonB || [0, 0, 1])); gl.uniform1f(pr.u.uMoonK, mk); gl.uniform1f(pr.u.uKey, keyAt(wkm * 1000)); gl.uniform1f(pr.u.uCityL, NIGHT.cityG);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, b._ring ? b._ringTex : lutTex); gl.uniform1i(pr.u.uRingTex, 2);
  gl.uniform4f(pr.u.uRing, b._ring ? b._ring[0] : 0, b._ring ? b._ring[1] : 0, 0, 0);
  // a globe hides what is behind it (painter's order, far to near); its atmosphere only adds light
  if (opt.add) gl.blendFunc(gl.ONE, gl.ONE); else gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  if (b._ring) {
    const rr = progRing; gl.useProgram(rr.p);
    gl.uniform3f(rr.u.uCV, ...cv); gl.uniform1f(rr.u.uRb, rad * b._ring[1]); gl.uniform1f(rr.u.uS, v.s / dpr); gl.uniform2f(rr.u.uRes, canvas.width, canvas.height);
    gl.uniform1f(rr.u.uRad, rad); gl.uniform1f(rr.u.uFlat, b.flat || 0); gl.uniformMatrix3fv(rr.u.uV2B, true, V2B); gl.uniform3f(rr.u.uSunB, ...sunB);
    gl.uniform4f(rr.u.uRing, b._ring[0], b._ring[1], 0, 0); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, b._ringTex); gl.uniform1i(rr.u.uRingTex, 2);
    gl.uniform1f(rr.u.uGain, a * 1.1); gl.uniform1f(rr.u.uOpac, Math.min(1, a));
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  gl.blendFunc(gl.ONE, gl.ONE); gl.activeTexture(gl.TEXTURE0);
  return true;
}
function posOf(b) { return b.parent ? add3(D.ssByName[b.parent].pos, sc3(b.rel, KM_AU)) : b.pos; }
function drawSS(v, a, aE = 0) {
  if (!D.ss) return;
  const w = v.w, J = D.ss;
  if (!D.ssByName) { D.ssByName = {}; for (const b of [...J.planets, ...J.moons]) D.ssByName[b.name] = b; }
  sprites(v, D.oort, a * band(w, 3000, 900000) * 0.5);
  if (!D.mpc) sprites(v, D.kuiper, a * band(w, 35, 2500), { minPx: 0.8, gain: 0.8 });
  for (const o of D.orbits) lines(v, o.set, o.col, a * band(w, o.a * 0.12, o.a * 140) * (o.n === 'Pluto' ? 0.35 : 0.5));
  if (D.mpc) sprites(v, D.mpc, a * band(w, 0.5, 2600), { minPx: 0.8, gain: Math.min(1.4, Math.max(0.06, 0.55 * Math.pow(w / 8, -0.7))) });
  else { sprites(v, D.main, a * band(w, 2.2, 45), { minPx: 0.8, gain: 0.8 }); sprites(v, D.troj, a * band(w, 4, 45), { minPx: 0.8, gain: 0.8 }); }
  const E = D.ssByName.Earth;
  lines(v, D.moonOrbit, [0.7, 0.7, 0.7], a * band(w, 0.0008, 0.06) * 0.5, E.pos, 1 / KM_AU);
  for (const m of J.moons) if (m.orbit_km && m.parent !== 'Earth') {
    if (!m._oset) m._oset = lineSet(m.orbit_km, true);
    const P = D.ssByName[m.parent], rr = len3(m.rel) * KM_AU;
    lines(v, m._oset, [0.65, 0.68, 0.75], a * band(w, rr * 0.3, rr * 40) * 0.4, P.pos, 1 / KM_AU);
  }
  // planets: points far away, globes when they are a few pixels across; drawn far to near, so moons pass behind
  sprites(v, D.planetPts, a, { minPx: 2.2, maxPx: 3.2, gain: 1.0 });
  const handed = aE >= 0.5;                 // Earth and the Moon now belong to World 7
  const bodies = [...J.planets, ...J.moons].filter(b => !(handed && (b.name === 'Earth' || b.parent === 'Earth'))).map(b => ({ b, p: posOf(b) }));
  bodies.sort((x, y) => mul3(v.R, sub3(x.p, v.c))[2] - mul3(v.R, sub3(y.p, v.c))[2]);   // far to near
  for (const { b, p } of bodies) {
    if (b.parent) { const q = project(v, p); if (q[0] < -200 || q[0] > W + 200 || q[1] < -200 || q[1] > H + 200) continue; }
    if (!globe(v, b, p, (b.name === 'Earth' || b.parent === 'Earth') ? a + aE : a) && b.parent) {
      const rr = len3(b.rel) * KM_AU;
      if (rr / v.s > 6) { if (!b._pt) b._pt = spriteSet(new Float32Array([0, 0, 0, -1, b.col[0], b.col[1], b.col[2], 0.9, 1])); sprites(v, b._pt, a * smooth(6, 14, rr / v.s), { minPx: 1.6, maxPx: 2.4, rel: p }); }
    }
  }
  // the Sun: a textured globe when resolved
  const S = J.sun;
  if (S.r * KM_AU / v.s > 2.5) globe(v, S, [0, 0, 0], a, { sun: true });
}
let SUNGLOW = null;
// adaptive quality: if frames come slowly while you move, the galaxy volumes take fewer samples; they recover when it is smooth
let quality = 1, lastF = 0, slow = 0, fast = 0;
function frame(now) {
  raf = 0;
  if (SSX.st === 'on' || MWX.st === 'on') return;     // the Solar System or Milky Way engine is showing
  const dtF = now - lastF; lastF = now;
  if (dtF > 36 && dtF < 250) { fast = 0; if (++slow > 4) { quality = Math.max(0.4, quality * 0.8); slow = 0; } }
  else if (dtF < 22) { slow = 0; if (++fast > 40) { quality = Math.min(1, quality * 1.1); fast = 0; } }
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0, 0, 0, 1); gl.clearDepth(1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  eyeState();
  const al = alphas();
  const views = SP.map((_, i) => viewOf(i));
  if (al[S_WEB] > 0.002) drawWeb(views[S_WEB], al[S_WEB]);
  if (al[S_LAN] > 0.002) { updateSlab(views[S_LAN]); drawLan(views[S_LAN], al[S_LAN], LK[S_LAN].door); }
  if (al[S_GAL] > 0.002) drawGal(views[S_GAL], al[S_GAL]);
  drawLocalVolume(views[S_GAL], Math.min(1, al[S_LAN] + al[S_GAL]));
  if (al[S_SN] > 0.002) drawSN(views[S_SN], al[S_SN]);
  if (al[S_SS] > 0.002) drawSS(views[S_SS], al[S_SS], al[S_EARTH]);
  if (al[S_SS] + al[S_EARTH] > 0.002) drawEarth(views[S_EARTH], al);
  if (al[S_IISC] > 0.002 && D.iisc) { gl.clear(gl.DEPTH_BUFFER_BIT); drawIISC(views[S_IISC], al[S_IISC]); const pk = views[S_IISC].pk; if (pk < 0.25) earthBackdrop(views[S_EARTH], al[S_IISC] * (1 - pk / 0.25)); }
  if (al[S_EYE] > 0.002) drawEye(views[S_EYE], al[S_EYE]);
  if (al[S_CELL] > 0.002) drawCell(views[S_CELL], al[S_CELL]);
  if (al[S_CTX] > 0.002) drawCtx(views[S_CTX], al[S_CTX]);
  if (al[S_WEB2] > 0.002) drawWeb(web2View(views[S_WEB2]), al[S_WEB2]);
  if (!SUNGLOW) SUNGLOW = spriteSet(new Float32Array([0, 0, 0, -9, 1.0, 0.95, 0.86, 1.0, 1]));
  const vs = views[S_SS], sunA = Math.max(al[S_SN], al[S_SS]) * (al[S_SN] + al[S_SS] > 0 ? 1 : 0);
  if (sunA > 0.01 && D.ss && D.ss.sun.r * KM_AU / vs.s < 6) sprites(vs, SUNGLOW, sunA, { minPx: 0.5, maxPx: 60 });
  gl.disable(gl.BLEND);
  overlay(views, al);
  if (animWant) { animWant = false; draw(); }
  ssCheck(); mwCheck();
}

// ======================= World 7: Earth · World 8: IISc at night =======================
// ---- Earth: Earth-fixed kilometres. The globe and the Moon are the same objects as in World 6, so the hand-off
// shares their maps and their lighting (the Sun's and the Moon's directions at 20:00 IST, 24 November 2026) ----
function drawEarth(v, al) {
  if (!D.ssByName) return;
  const aSS = al[S_SS], aE = al[S_EARTH], g = aSS + aE;
  if (g <= 0.002 || (aSS > 0.002 && aE < 0.5)) return;      // World 6 draws them until the hand-off is half done
  const E = D.ssByName.Earth, Mo = D.ssByName.Moon, me = M.earth;
  const zE = mul3(v.R, sub3([0, 0, 0], v.c))[2], zM = mul3(v.R, sub3(me.moon, v.c))[2];
  const dE = () => globe(v, E, [0, 0, 0], g, { unit: 1, B: I3, sunB: me.sun, moonB: norm3(me.moon) });
  const dM = () => globe(v, Mo, me.moon, g, { unit: 1, B: me.moonB, sunB: mul3(me.moonB, me.sun) });
  if (zM < zE) { dM(); dE(); } else { dE(); dM(); }
}
function earthBackdrop(v, a) {   // the rest of the Earth around the campus, drawn only where the campus is not
  if (!D.ssByName || a <= 0.002) return;
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(false);
  globe(v, D.ssByName.Earth, [0, 0, 0], a, { unit: 1, B: I3, sunB: M.earth.sun, moonB: norm3(M.earth.moon), add: true });
  gl.disable(gl.DEPTH_TEST); gl.depthMask(true);
}
const geoLL = p => { const lat = Math.atan2(p[2], RE_K * RE_K * Math.hypot(p[0], p[1])) * 180 / Math.PI, lon = Math.atan2(p[1], p[0]) * 180 / Math.PI; return [lat, lon]; };
function labelsEarth(v, a, add) {
  if (a < 0.3) return;
  const w = v.w, d = viewDir(v.R), seen = (p, m = 0.18) => dot3(p, d) > m * len3(p);
  const door = LK[S_EARTH].door;
  if (w < 26000 && seen(door, 0.1)) add(S_EARTH, door, 'Indian Institute of Science', w > 260 ? 'Bengaluru · zoom in for World 8' : 'the campus under the full Moon', 11, 'warm', w < 300 ? 9 : 0, homeT(8));
  for (const c of ATTR[S_EARTH]) {
    if (!c.city || !seen(c.p, 0.12) || w > 9000 || w < c.minW * 1.2) continue;
    if (c.name === 'Bengaluru' && w < 300) continue;
    add(S_EARTH, c.p, c.name, w < 2500 ? c.sub : '', c.name === 'Bengaluru' ? 9 : 6, '', 0, T(S_EARTH, c.p, c.minW * 1.25));
  }
  if (w > 2500) for (const g of M.earth.geo) if (seen(g[1], 0.3) && w < g[2] * 5) add(S_EARTH, g[1], g[0], '', 3, 'big', 0, T(S_EARTH, g[1], g[2]));
  const mp = M.earth.moon;
  if (w > 3000) add(S_EARTH, mp, 'The Moon', 'full tonight · 360,800 km away', 8, '', 0, T(S_EARTH, mp, 6000, { q: moonFromEarthQ() }));
}
let moonQ = null;
function moonFromEarthQ() {      // the turn that shows the Moon as it is seen from Earth tonight: full, north up
  if (moonQ) return moonQ;
  const Fe = F[S_EARTH], m = norm3(M.earth.moon), z = mul3(Fe, sc3(m, -1)), np = mul3(Fe, [0, 0, 1]);
  const y = norm3(sub3(np, sc3(z, dot3(np, z)))), x = cross3(y, z);
  moonQ = qnorm(qmul(quatOf([...x, ...y, ...z]), qinv(qAuto(Math.log10(6000 * 1000)))));
  return moonQ;
}

// ---- IISc: east-north-up metres from the centre of the Main Building ----
let IS = null;
function terrainH(x, y) {
  if (!IS) return 0;
  const { N, half, st, Hg } = IS;
  const c = Math.min(Math.max((x + half) / st, 0), N - 1.001), r = Math.min(Math.max((half - y) / st, 0), N - 1.001);
  const c0 = c | 0, r0 = r | 0, fc = c - c0, fr = r - r0, i = r0 * N + c0;
  return (1 - fr) * ((1 - fc) * Hg[i] + fc * Hg[i + 1]) + fr * ((1 - fc) * Hg[i + N] + fc * Hg[i + N + 1]);
}
// shared shader parts: one placement for the camera and for the Moon's shadow map, and the night lighting
const SC_V = `#version 300 es
precision highp float;
invariant gl_Position;
uniform mat3 uR; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uNearZ, uZr;
uniform int uPass; uniform mat3 uL; uniform vec4 uLbox; uniform vec2 uLz;
uniform vec3 uPer;         // perspective near the ground: eye distance from the pivot (0: orthographic), depth constants A, B
vec4 place(vec3 p) {
  if (uPass == 1) { vec3 l = uL * p; return vec4((l.xy - uLbox.xy) / uLbox.zw, (uLz.y - l.z) / (uLz.y - uLz.x) * 2.0 - 1.0, 1.0); }
  vec3 v = uR * (p - uC);
  if (uPer.x > 0.0) { float dz = uPer.x - v.z; return vec4(v.xy / uS / (0.5 * uRes), (uPer.y * dz + uPer.z) / uPer.x, dz / uPer.x); }
  return vec4(v.xy / uS / (0.5 * uRes), (uNearZ - v.z) / uZr * 2.0 - 1.0, 1.0);
}
`;
const SC_F = `#version 300 es
precision highp float;
precision highp sampler2DShadow;
uniform sampler2DShadow uShadow; uniform sampler2D uLight, uS2a, uS2b, uBMd, uBMn, uS2c, uBlr, uPsk, uPcl, uPmi;
uniform vec4 uBMbox, uLL, uCovBox, uBoxC, uBlrBox, uFog; uniform float uCityL, uBlrK; uniform vec3 uEye, uGaze, uTorch, uTorchAx;
uniform mat3 uL; uniform vec4 uLbox; uniform vec2 uLz;
uniform vec3 uMoon; uniform vec4 uLightBox, uBoxA, uBoxB; uniform float uLightK, uA, uKey, uWinK, uHasShadow, uW;
float moonShadow(vec3 p, vec3 n) {      // 1 in moonlight, 0 in the shadow of a building or a tree
  if (uHasShadow < 0.5) return 1.0;
  vec3 l = uL * (p + n * 0.5);
  vec2 uv = (l.xy - uLbox.xy) / uLbox.zw * 0.5 + 0.5;
  if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return 1.0;
  return texture(uShadow, vec3(uv, (uLz.y - l.z) / (uLz.y - uLz.x) - 0.00003));
}
float inBox(vec2 u, float f) { vec2 e = min(u, 1.0 - u); return smoothstep(0.0, f, min(e.x, e.y)); }
vec3 s2(vec2 xy) {                       // the ground's daylight colour (Sentinel-2): z17 over the campus, z15 around it, z14 over the city
  vec2 ua = (xy - uBoxA.xy) / (uBoxA.zw - uBoxA.xy); ua.y = 1.0 - ua.y;
  vec2 ub = (xy - uBoxB.xy) / (uBoxB.zw - uBoxB.xy); ub.y = 1.0 - ub.y;
  vec2 uc = (xy - uBoxC.xy) / (uBoxC.zw - uBoxC.xy); uc.y = 1.0 - uc.y;
  vec3 ca = texture(uS2a, ua).rgb, cb = texture(uS2b, ub).rgb, cc = texture(uS2c, uc).rgb;
  return mix(cc, mix(ca, cb, inBox(ub, 0.04)), inBox(ua, 0.03));
}
float s2Cover(vec2 xy) { vec2 uc = (xy - uBoxC.xy) / (uBoxC.zw - uBoxC.xy); return inBox(uc, 0.02); }
vec4 blr(vec2 xy) {                      // greater Bengaluru: r = street light (relative), g = that of the main roads, b = every street mapped here, a = inside the map
  vec2 u = (xy - uBlrBox.xy) / (uBlrBox.zw - uBlrBox.xy); u.y = 1.0 - u.y;
  vec4 t = texture(uBlr, u); return vec4(t.r * t.r * uBlrK, t.g * t.g * uBlrK, t.b, inBox(u, 0.02));
}
float gFog = 0.0;                        // haze toward the horizon (perspective views), set by each surface
float fogAt(vec3 p) { return uFog.w > 0.0 ? 1.0 - exp(-length(p - uEye) / uFog.w) : 0.0; }
// beyond the mapped streets the ground turns into the same 500 m maps (and city glow) as the globe around it
vec2 bmUV(vec2 xy) { vec2 ll = vec2(uLL.y + xy.x / uLL.z, uLL.x + xy.y / uLL.w); return vec2((ll.x - uBMbox.x) / (uBMbox.z - uBMbox.x), (uBMbox.w - ll.y) / (uBMbox.w - uBMbox.y)); }
float lampCover(vec2 xy) {             // 1 inside the area whose streets and buildings OpenStreetMap supplied
  vec4 d = vec4(xy.x - uCovBox.x, uCovBox.z - xy.x, xy.y - uCovBox.y, uCovBox.w - xy.y); return smoothstep(-40.0, 260.0, min(min(d.x, d.y), min(d.z, d.w))); }
vec3 lampLight(vec2 xy) {                // illuminance from the streetlights (relative to one lamp straight below)
  vec2 u = (xy - uLightBox.xy) / (uLightBox.zw - uLightBox.xy); u.y = 1.0 - u.y;
  vec3 t = texture(uLight, u).rgb; return t * t * uLightK;
}
vec3 toLin(vec3 c) { return pow(c, vec3(2.2)); }
vec3 torchLight(vec3 p, vec3 n) {      // the stargazer's red torch: 0.18 cd of deep red, beam ~cos^2; in units of the 20 lux of a streetlamp
  vec3 L = uTorch - p; float d2 = max(dot(L, L), 0.0025); L *= inversesqrt(d2);
  float beam = pow(max(dot(-L, uTorchAx), 0.0), 2.0);
  return vec3(1.0, 0.06, 0.02) * 0.18 * beam * max(dot(n, L), 0.0) / d2 / 20.0;
}
// Luminance in cd/m²: the full Moon gives 0.19 lux at normal incidence through the air at 31° altitude, the city's
// skyglow about 0.03 lux; under a streetlight about 20 lux; a lit window 20-60 cd/m². What a dark-adapted eye sees:
// moonlit surfaces lose colour and shift blue (the Purkinje shift), lamplight keeps its colour; the tone curve acts on
// luminance (Reinhard), so bright windows keep their hue instead of turning white
vec3 night(vec3 alb, float moonI, vec3 art, vec3 emis) {
  float lum = dot(alb, vec3(0.2126, 0.7152, 0.0722));
  vec3 scot = mix(vec3(lum), alb, 0.25) * vec3(0.60, 0.80, 1.30);
  vec3 L = (scot * (0.19 * moonI + 0.03) + mix(alb, vec3(lum), 0.65) * art * 20.0) / 3.14159 + emis;
  L = mix(L, uFog.rgb, gFog);
  vec3 c = L / (dot(L, vec3(0.2126, 0.7152, 0.0722)) + uKey);
  c /= max(1.0, max(c.r, max(c.g, c.b)));
  return pow(c, vec3(1.0 / 2.2)) * uA;
}
float h13(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h13(vec3(i, 1.0)), h13(vec3(i + vec2(1.0, 0.0), 1.0)), f.x), mix(h13(vec3(i + vec2(0.0, 1.0), 1.0)), h13(vec3(i + 1.0, 1.0)), f.x), f.y); }
`;
const SC_MB = `
vec3 mainBuilding(vec3 n, float kind, vec2 uv, vec3 p) {     // the Main Building (C. F. Stevens, 1908-1919): uv = metres from the wall's centre, height
  float x = uv.x, z = uv.y;
  float mi = max(dot(n, uMoon), 0.0) * moonShadow(p, n);
  vec3 art = lampLight(p.xy) * exp(-max(z, 0.0) / 7.0) * 0.8;
  vec3 granite = vec3(0.30, 0.30, 0.285), trim = vec3(0.38, 0.38, 0.36), em = vec3(0.0);
  float cr = floor(z / 0.55), jx = fract((x + 0.6 * mod(cr, 2.0)) / 1.2), jy = fract(z / 0.55);       // dressed-stone courses
  float joint = 1.0 - 0.22 * (1.0 - smoothstep(0.0, 0.05, min(jy, 1.0 - jy))) - 0.16 * (1.0 - smoothstep(0.0, 0.03, min(jx, 1.0 - jx)));
  vec3 alb = granite * joint * (0.9 + 0.2 * h13(vec3(floor(x / 1.2), cr, 5.0)));
  if (kind > 14.5 && kind < 15.5) {            // red clay tiles in courses down the slope
    float t = fract(p.z * 3.2); vec3 tile = vec3(0.34, 0.10, 0.06) * (0.8 + 0.3 * smoothstep(0.0, 0.3, t) * (1.0 - smoothstep(0.7, 1.0, t)));
    return night(tile, mi, vec3(0.0), em);
  }
  if (kind > 15.5 && kind < 16.5) return night(trim * joint, mi, art, em);
  if (kind > 16.5 && kind < 17.5) {            // bronze: dark, with a glint of moonlight
    float sp = pow(max(dot(reflect(-uMoon, n), normalize(uEye - p)), 0.0), 18.0);
    return night(vec3(0.10, 0.075, 0.05), mi + 3.0 * sp, art, em);
  }
  float bay = 3.6, bx = (fract(x / bay + 0.5) - 0.5) * bay, bi = floor(x / bay + 0.5);
  if (kind < 11.5 && ((z > 5.55 && z < 5.95) || (z > 10.9 && z < 11.6))) return night(trim, mi, art, em);   // string course, cornice
  if (kind < 10.5) {                           // the arcaded front: round arches over the verandah, some bays lit inside
    if (z > 0.05 && abs(bx) < 1.25 && (z < 3.55 || bx * bx + (z - 3.55) * (z - 3.55) < 1.5625)) {
      float lit = step(h13(vec3(bi, 3.0, 11.0)), 0.68);
      vec3 warm = vec3(1.0, 0.78, 0.52) * (6.0 + 9.0 * h13(vec3(bi, 5.0, 2.0))) * lit * smoothstep(4.8, 0.8, z);
      return night(vec3(0.05), 0.0, art * 0.3, warm * uWinK);
    }
  } else if (kind < 11.5 && z > 1.3 && z < 4.6 && abs(bx) < 0.62 && (z < 4.0 || bx * bx + (z - 4.0) * (z - 4.0) < 0.3844)) {
    float lit = step(h13(vec3(bi, 1.0, 17.0)), 0.18);
    return night(vec3(0.06), 0.0, art * 0.2, vec3(1.0, 0.74, 0.46) * 22.0 * lit * uWinK);
  }
  if (kind < 11.5 && z > 6.9 && z < 9.9 && abs(bx) < 0.62 && (z < 9.3 || bx * bx + (z - 9.3) * (z - 9.3) < 0.3844)) {
    float hw = h13(vec3(bi, 2.0, kind)), lit = step(hw, 0.14);
    vec3 wc = fract(hw * 91.7) < 0.5 ? vec3(0.78, 0.88, 1.0) : vec3(1.0, 0.72, 0.44);
    return night(vec3(0.06), 0.0, vec3(0.0), wc * 26.0 * lit * uWinK);
  }
  if (kind > 11.5 && kind < 12.5 && abs(x) < 0.45 && ((z > 18.0 && z < 21.0) || (z > 24.0 && z < 27.0))) return night(vec3(0.03), 0.0, vec3(0.0), em);
  if (kind > 12.5 && kind < 13.5) {            // the clock: a cream dial, its hands at eight o'clock
    vec2 q = vec2(x, z - 34.9); float r = length(q);
    if (r < 1.55) {
      vec3 dial = r > 1.42 ? vec3(0.08) : vec3(0.62, 0.60, 0.52);
      float hh = radians(240.0);
      vec2 dh = vec2(sin(hh), cos(hh)), dm = vec2(0.0, 1.0);
      if ((abs(q.x * dh.y - q.y * dh.x) < 0.07 && dot(q, dh) > 0.0 && r < 0.85) || (abs(q.x) < 0.05 && q.y > 0.0 && r < 1.25)) dial = vec3(0.05);
      float a = atan(q.x, q.y);
      if (r > 1.2 && r < 1.36 && fract(a / 0.5236 + 0.5) < 0.12) dial = vec3(0.07);
      return night(dial, mi, art, em);
    }
  }
  if (kind > 13.5 && kind < 14.5) {            // the belfry: two arched openings on each face
    float ax = abs(abs(x) - 1.55);
    if (ax < 0.85 && z > 39.2 && (z < 41.0 || ax * ax + (z - 41.0) * (z - 41.0) < 0.7225)) return night(vec3(0.02), 0.0, vec3(0.0), em);
  }
  if (kind > 17.5 && abs(x) < 1.8 && (z < 5.0 || x * x + (z - 5.0) * (z - 5.0) < 3.24))     // the entrance under the tower, lit
    return night(vec3(0.05), 0.0, art * 0.3, vec3(1.0, 0.8, 0.55) * 14.0 * uWinK * smoothstep(6.5, 1.0, z));
  return night(alb, mi, art, em);
}
`;
const SC_PS = `
vec3 person(vec3 n, float kind, vec2 uv, vec3 p) {        // the stargazer (World 9): MakeHuman body, kurta, trousers, hair, eyes; the mat
  vec3 v = normalize(uEye - p);
  float sh = moonShadow(p, n), mi = max(dot(n, uMoon), 0.0) * sh;
  vec3 art = lampLight(p.xy) * 0.85 + torchLight(p, n) * 1.6;
  if (kind > 29.5) {                                       // MakeHuman's skin and clothes maps (second version of the stargazer)
    float wrap = max((dot(n, uMoon) + 0.3) / 1.3, 0.0) * sh;
    if (kind < 30.5) {
      vec3 alb = toLin(texture(uPsk, uv).rgb) * 0.92;
      float spec = pow(max(dot(reflect(-uMoon, n), v), 0.0), 22.0) * 0.08 * sh;
      return night(alb, wrap + spec, art, vec3(0.0));
    }
    vec3 alb = toLin(texture(uPcl, uv).rgb);
    return night(alb, mix(mi, wrap, 0.5) * 0.95 + 0.04, art, vec3(0.0));
  }
  if (kind > 27.5) return night(vec3(0.3), 0.0, vec3(0.0), vec3(1.0, 0.05, 0.02) * 220.0);            // the torch's red lens
  if (kind > 26.5) return night(vec3(0.05, 0.05, 0.055), mi, art, vec3(0.0));                          // its black body
  if (kind > 25.5) {                                       // a woven straw (chatai) mat
    vec2 q = uv * 160.0; float wv = mod(floor(q.x) + floor((q.y + floor(q.x)) / 3.0), 2.0);      // a twill weave of split bamboo
    float str = mix(0.93, 1.04, wv) * (0.94 + 0.12 * h13(vec3(floor(q * vec2(1.0, 0.25)), 2.0))) * (0.9 + 0.1 * sin(fract(wv > 0.5 ? q.x : q.y) * 3.1416));
    float edge = smoothstep(0.0, 0.025, min(0.6 - abs(uv.x), 1.0 - abs(uv.y)));
    return night(vec3(0.50, 0.40, 0.22) * str * mix(0.55, 1.0, edge), mi, art, vec3(0.0));
  }
  if (kind > 24.5) return night(vec3(0.02, 0.015, 0.012), mi, art, vec3(0.0));               // eyelashes
  if (kind > 23.5) {                                       // the eyes, turned toward Saturn: sclera, very dark brown iris, pupil
    float c = dot(n, uGaze);
    vec3 alb = mix(vec3(0.60, 0.55, 0.51), vec3(0.055, 0.028, 0.014), smoothstep(0.918, 0.93, c));
    alb = mix(alb, vec3(0.004), smoothstep(0.974, 0.98, c));
    float spec = pow(max(dot(reflect(-uMoon, n), v), 0.0), 900.0);                          // the Moon's catchlight on the cornea
    return night(alb, mi * 0.9 + 0.1, art, vec3(spec * 60.0));
  }
  if (kind > 22.5) {                                       // short black hair with a little sheen
    float sp = pow(max(dot(reflect(-uMoon, n), v), 0.0), 10.0) * 0.3 * (0.6 + 0.8 * vnoise(p.xy * 2500.0));
    return night(vec3(0.028, 0.022, 0.018), mi + sp, art * 0.5, vec3(0.0));
  }
  if (kind > 21.5) return night(vec3(0.045, 0.055, 0.085) * (0.9 + 0.2 * vnoise(p.xy * 900.0)), mi * 0.85 + 0.08, art, vec3(0.0));   // denim
  float wrap = max((dot(n, uMoon) + 0.3) / 1.3, 0.0) * sh;             // light wraps a little past the terminator (cloth and skin scatter)
  if (kind > 20.5) return night(vec3(0.66, 0.63, 0.57) * (0.94 + 0.1 * vnoise(p.xy * 700.0 + p.z * 300.0)), wrap, art, vec3(0.0));  // cotton kurta
  vec3 alb = vec3(0.26, 0.15, 0.10);                       // skin, medium brown; brows and lips from the mesh's weights
  alb = mix(alb, vec3(0.035, 0.025, 0.02), clamp(uv.x * 1.3, 0.0, 0.92));
  alb = mix(alb, vec3(0.19, 0.075, 0.07), clamp(uv.y, 0.0, 1.0) * 0.75);
  float spec = pow(max(dot(reflect(-uMoon, n), v), 0.0), 18.0) * 0.12;
  return night(alb, wrap + spec, art, vec3(0.0));
}
`;
const SC_PC = `
vec4 personCard(vec3 n, float kind, vec2 uv, vec3 p) {    // eyes (35), lashes (34), brows (33), hair (32): MakeHuman's alpha maps
  vec4 t = texture(uPmi, uv); vec3 v = normalize(uEye - p);
  float sh = moonShadow(p, n), mi = max(dot(n, uMoon), 0.0) * sh;
  vec3 art = lampLight(p.xy) * 0.85 + torchLight(p, n) * 1.6, alb = toLin(t.rgb);
  if (kind > 34.5) {
    float spec = pow(max(dot(reflect(-uMoon, n), v), 0.0), 900.0);                         // the Moon's catchlight on the cornea
    if (t.a < 0.5) return vec4(night(vec3(0.0), 0.0, vec3(0.0), vec3(spec * 60.0)), step(0.02, spec));   // the clear cornea: only its reflection shows
    return vec4(night(alb * 0.8, mi * 0.9 + 0.1, art, vec3(spec * 60.0)), 1.0);
  }
  if (kind > 32.5) return vec4(night(alb, mi * 0.6 + 0.1, art * 0.6, vec3(0.0)), t.a);
  float sp = pow(max(dot(reflect(-uMoon, n), v), 0.0), 12.0) * 0.25;                         // hair: a little sheen in moonlight
  return vec4(night(alb, mi * 0.85 + sp + 0.05, art * 0.6, vec3(0.0)), t.a);
}
`;
const SC_U = ['uR', 'uC', 'uS', 'uRes', 'uNearZ', 'uZr', 'uPass', 'uL', 'uLbox', 'uLz', 'uPer'];
const SC_UF = [...SC_U, 'uPsk', 'uPcl', 'uPmi', 'uShadow', 'uLight', 'uS2a', 'uS2b', 'uMoon', 'uLightBox', 'uBoxA', 'uBoxB', 'uLightK', 'uA', 'uKey', 'uWinK', 'uHasShadow', 'uBMd', 'uBMn', 'uBMbox', 'uLL', 'uCityL', 'uCovBox',
  'uS2c', 'uBlr', 'uBoxC', 'uBlrBox', 'uBlrK', 'uFog', 'uEye', 'uW', 'uGaze', 'uTorch', 'uTorchAx'];
const TREE_V = `
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aT; layout(location=2) in vec2 aRH;
float tHash(vec2 t) { return fract(sin(dot(t, vec2(12.9898, 78.233))) * 43758.5453); }
// crown shapes of the campus's common trees, chosen at random for each crown (which species stands where is not mapped):
// 0 broad dome with a flat underside (rain tree, gulmohar, copper pod), 1 round and deep (mango, mahogany),
// 2 columnar, nearly to the ground (Indian mast, as on Ashoka Marg), 3 tall and open (silver oak, eucalyptus)
// r: radius at the widest, h: height of the top, rz / rzb: depth above / below the widest level
int crownKind(out float r, out float h, out float rz, out float rzb) {
  r = aRH.x; h = aRH.y; float k = fract(tHash(aT.xy) * 7.31);
  if (k < 0.50) { r *= 1.05; rz = 0.30 * h; rzb = 0.15 * h; return 0; }
  if (k < 0.76) { r *= 0.92; rz = 0.40 * h; rzb = 0.40 * h; return 1; }
  if (k < 0.88) { r *= 0.40; h *= 1.10; rz = 0.46 * h; rzb = 0.46 * h; return 2; }
  r *= 0.55; h *= 1.22; rz = 0.38 * h; rzb = 0.30 * h; return 3;
}
vec3 crown(out vec3 n, out float hz, out float kindF) {
  float r, h, rz, rzb; int kind = crownKind(r, h, rz, rzb);
  float k = tHash(aT.xy), t = aPos.z, s2 = max(1.0 - t * t, 0.0);
  vec2 sq = vec2(1.0 + 0.16 * (k - 0.5), 1.0 - 0.16 * (k - 0.5));
  float f = 1.0, fp = 0.0;                                  // the profile narrows toward the top for the columnar and tall kinds
  if (kind >= 2) { float a = kind == 2 ? -0.3 : -0.2, A = kind == 2 ? 0.6 : 0.4, x = clamp((t - a) / (1.0 - a), 0.0, 1.0);
    f = 1.0 - A * x * x * (3.0 - 2.0 * x); fp = -A * 6.0 * x * (1.0 - x) / (1.0 - a); }
  float zs = t > 0.0 ? rz : rzb, zc = aT.z + h - rz;
  vec3 p = vec3(aT.xy + aPos.xy * sq * r * f, zc + t * zs);
  n = normalize(vec3(zs * aPos.xy / sq, r * (f * t - fp * s2)));
  hz = (p.z - aT.z) / h; kindF = float(kind);
  return p;
}
`;
let progCard = null, progTer, progBld, progTree, progTrunk, progDTrunk, progLamp, progDTer, progDBld, progDTree, progSky, progStar, progMoonS;
function sceneProgs() {
  if (progTer) return;
  progTer = program(SC_V + `layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; out vec3 vP, vN;
void main(){ vP = aPos; vN = aNrm; gl_Position = place(aPos); }`, SC_F + `in vec3 vP, vN; out vec4 o;
void main(){
  vec3 n = normalize(vN); vec2 bu = bmUV(vP.xy);
  vec3 bmD = texture(uBMd, bu).rgb, bmN = texture(uBMn, bu).rgb;
  float cov = lampCover(vP.xy); vec4 bl = blr(vP.xy);
  vec3 alb = toLin(mix(bmD, s2(vP.xy), max(cov, s2Cover(vP.xy))));
  float mi = max(dot(n, uMoon), 0.0) * moonShadow(vP, n);
  // the city's streets: their light kept to the street (the roofs between stand above the lamps); arterials whiter, side streets warmer
  float ra = bl.r * bl.a, rm = bl.g * bl.a, px = max(length(fwidth(vP.xy)), 1e-3);
  vec3 sc = mix(vec3(1.0, 0.62, 0.30), vec3(1.0, 0.93, 0.82), clamp(rm / max(ra, 1e-5), 0.0, 1.0));
  float hs = smoothstep(2500.0, 9000.0, uW);
  ra = rm * mix(1.0, 0.75, hs) + max(ra - rm, 0.0) * mix(1.0, 0.45, hs);     // from high up the arterials stand out from the side streets
  float g = mix(1.0, 1.4, smoothstep(1500.0, 6000.0, uW));            // seen from high up, the light kept to the streets
  vec3 lc = lampLight(vP.xy); float ll = max(lc.r, max(lc.g, lc.b));
  vec3 art = (ll > 1e-5 ? lc * (min(pow(ll / 0.1, g) * 0.1, 0.5) / ll) : vec3(0.0)) * cov + min(pow(ra / 0.1, 1.5) * 0.1, 0.5) * (1.0 - cov) * sc;
  // the city's lamps as points of light, one every ~30 m where its streets are lit (the campus's are mapped one by one)
  vec3 spk = vec3(0.0);
  float vis = (1.0 - smoothstep(5.0, 9.0, px)) * bl.a;
  if (vis > 0.0) {
    vec2 i0 = floor(vP.xy / 28.0); float acc = 0.0, rd = max(1.2, 0.8 * px);
    for (int k = 0; k < 9; k++) {
      vec2 c = i0 + vec2(float(k % 3) - 1.0, float(k / 3) - 1.0);
      vec2 pt = (c + 0.15 + 0.7 * vec2(h13(vec3(c, 3.1)), h13(vec3(c, 8.9)))) * 28.0;
      vec2 dd = vP.xy - pt; float e = dot(dd, dd) / (rd * rd);
      if (e > 9.0) continue;
      float own = (1.0 - lampCover(pt)) + lampCover(pt) * smoothstep(3000.0, 8000.0, uW);
      acc += exp(-e) * smoothstep(0.035, 0.11, blr(pt).r) * own;
    }
    spk = acc * vis * 14.0 * (1.2 / rd) * (1.2 / rd) * mix(sc, vec3(1.0, 0.97, 0.92), 0.5);
  }
  // further up the points merge: their light stays, spread along the streets
  float far = smoothstep(4.0, 9.0, px) * bl.a;
  if (far > 0.0) spk += far * 0.09 * smoothstep(0.03, 0.12, ra * (1.0 - cov) + ll * cov) * mix(sc, vec3(1.0, 0.97, 0.92), 0.5);
  // grass and bare ground: a little texture where it is seen close up
  float gk = 1.0 - smoothstep(0.08, 0.3, px);
  if (gk > 0.0) alb *= 1.0 + gk * (0.22 * (vnoise(vP.xy * 2.7) - 0.5) + 0.16 * (vnoise(vP.xy * 0.37 + 5.0) - 0.5));
  // where no streets were downloaded (the south-east quarter, and beyond 12 km) the satellite's average glow, laid on the built-up ground
  float urb = clamp(dot(alb, vec3(0.2126, 0.7152, 0.0722)) * 9.0, 0.3, 1.3);
  vec3 glow = pow(bmN, vec3(2.2)) * uCityL * (1.0 - cov) * mix(0.75 * urb, 0.1, bl.b * bl.a) * vec3(1.0, 0.82, 0.60);
  gFog = fogAt(vP);
  // from high up, lit streets read as a glow rather than as the colours of the roofs under it: their light leaves a typical
  // pavement (albedo 0.16) instead of the satellite's daytime colour
  float hi = smoothstep(2500.0, 9000.0, uW);
  vec3 lum3 = vec3(dot(alb, vec3(0.2126, 0.7152, 0.0722)));
  art += torchLight(vP, n) * 1.6;
  o = vec4(night(alb, mi, art * (1.0 - hi), glow + spk + hi * mix(vec3(0.16), mix(alb, lum3, 0.65), 0.25) * art * 20.0 / 3.14159), 1.0);
}`, SC_UF);
  progCard = program(SC_V + `layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec2 aUV; layout(location=3) in vec3 aInfo;
out vec3 vP, vN; out vec2 vUV; flat out vec3 vInfo;
void main(){ vP = aPos; vN = aNrm; vUV = aUV; vInfo = aInfo; gl_Position = place(aPos); }`, SC_F + SC_PC + `in vec3 vP, vN; in vec2 vUV; flat in vec3 vInfo; out vec4 o;
void main(){
  vec3 n = normalize(gl_FrontFacing ? vN : -vN); gFog = fogAt(vP);
  vec4 c = personCard(n, vInfo.y, vUV, vP); if (c.a < 0.45) discard;
  o = vec4(c.rgb, 1.0);
}`, SC_UF);
  progBld = program(SC_V + `layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec2 aUV; layout(location=3) in vec3 aInfo;
out vec3 vP, vN; out vec2 vUV; flat out vec3 vInfo;
void main(){ vP = aPos; vN = aNrm; vUV = aUV; vInfo = aInfo; gl_Position = place(aPos); }`, SC_F + SC_MB + SC_PS + `in vec3 vP, vN; in vec2 vUV; flat in vec3 vInfo; out vec4 o;
void main(){
  vec3 n = normalize(vN); float id = vInfo.x, kind = vInfo.y, Hb = vInfo.z;
  gFog = fogAt(vP);
  if (kind > 19.5) { o = vec4(person(n, kind, vUV, vP), 1.0); return; }
  if (kind > 9.5) { o = vec4(mainBuilding(n, kind, vUV, vP), 1.0); return; }
  bool roof = n.z > 0.5; float hb = h13(vec3(id, 7.0, 3.0));
  vec3 alb;
  if (kind > 1.5) alb = (roof && kind < 2.5) ? vec3(0.42, 0.13, 0.08) : vec3(0.40, 0.40, 0.38);
  else if (roof) alb = mix(toLin(s2(vP.xy)), vec3(0.12 + 0.36 * h13(vec3(id, 1.0, 9.0))), 0.6);   // terraces: concrete, some whitewashed
  else {                                                                                          // walls: stone-faced, cream or white paint
    float t = h13(vec3(id, 4.0, 1.0));
    alb = (t < 0.4 ? vec3(0.36, 0.34, 0.30) : (t < 0.75 ? vec3(0.52, 0.48, 0.40) : vec3(0.58, 0.57, 0.54))) * (0.75 + 0.35 * hb);
  }
  float mi = max(dot(n, uMoon), 0.0) * moonShadow(vP, n);
  vec3 art = roof ? vec3(0.0) : lampLight(vP.xy) * exp(-max(vUV.y, 0.0) / 6.0) * 0.8;          // streetlights reach the lower walls
  vec3 em = vec3(0.0);
  if (!roof && Hb > 3.4) {               // windows: storeys of 3.2 m, bays of 3.1 m; some lit at eight in the evening
    float fl = floor((vUV.y - 0.7) / 3.2), fy = fract((vUV.y - 0.7) / 3.2), cl = floor(vUV.x / 3.1), fx = fract(vUV.x / 3.1);
    float band = step(0.0, fl) * step(vUV.y, Hb - 0.9);
    float inW = step(0.3, fy) * step(fy, 0.78) * step(0.24, fx) * step(fx, 0.76) * (1.0 - step(0.485, fx) * step(fx, 0.515)) * band;
    float hw = h13(vec3(id, fl, cl)), p = kind < 0.5 ? 0.34 : (kind < 1.5 ? 0.26 : 0.14);
    vec3 wc = fract(hw * 91.7) < 0.55 ? vec3(0.78, 0.88, 1.0) : vec3(1.0, 0.70, 0.40);
    float glow = 18.0 + 40.0 * fract(hw * 37.3), shade = 1.0 - 0.35 * smoothstep(0.45, 0.78, fy);
    em = wc * step(hw, p) * glow * shade * inW * uWinK;
    float aa = smoothstep(0.35, 1.1, max(fwidth(vUV.x), fwidth(vUV.y)));
    vec3 cw = night(alb, mi, art, vec3(0.0));
    o = vec4(mix(night(alb, mi, art, em), cw + vec3(0.95, 0.88, 0.78) * p * 0.24 * band * uA * uWinK, aa), 1.0);
    return;
  }
  o = vec4(night(alb, mi, art, em), 1.0);
}`, SC_UF);
  progTree = program(SC_V + TREE_V + `out vec3 vP, vN; out float vH; flat out vec2 vK;
void main(){ vec3 n; float hz, kd; vec3 p = crown(n, hz, kd); vP = p; vN = n; vH = hz; vK = vec2(kd, tHash(aT.xy)); gl_Position = place(p); }`, SC_F + `in vec3 vP, vN; in float vH; flat in vec2 vK; out vec4 o;
void main(){
  gFog = fogAt(vP);
  vec3 n0 = normalize(vN), n = n0;
  // leaf clumps about 1.4 m across: the nearest of jittered points in a 3-D grid; faded out where a clump would be a few pixels
  float fpx = length(fwidth(vP)), kc = 1.0 - smoothstep(0.16, 0.5, fpx), gap = 1.0, cv = 0.5;
  if (kc > 0.0) {
    vec3 q = vP / 1.1, b = floor(q - 0.5), c1 = vec3(0.0); float d1 = 9.0, d2 = 9.0, id1 = 0.0;
    for (int i = 0; i < 8; i++) {
      vec3 o3 = b + vec3(float(i & 1), float((i >> 1) & 1), float(i >> 2));
      vec3 c = o3 + 0.2 + 0.6 * vec3(h13(o3), h13(o3 + 19.7), h13(o3 + 41.3));
      float d = length(q - c);
      if (d < d1) { d2 = d1; d1 = d; c1 = c; id1 = h13(o3 + 7.7); } else if (d < d2) d2 = d;
    }
    vec3 cn = normalize(q - c1 + n0 * 0.45);
    n = normalize(mix(n0, normalize(n0 * 0.62 + cn * 0.42), kc));
    gap = mix(1.0, 0.64 + 0.36 * smoothstep(0.0, 0.25, d2 - d1), kc);
    cv = mix(0.5, id1, kc);
  }
  float kd = vK.x;
  vec3 kt = kd < 0.5 ? vec3(1.0) : (kd < 1.5 ? vec3(0.86, 0.96, 0.84) : (kd < 2.5 ? vec3(0.62, 0.80, 0.62) : vec3(1.18, 1.12, 1.08)));
  vec3 alb = (toLin(s2(vP.xy)) * 1.2 + vec3(0.004, 0.008, 0.003)) * kt * (0.78 + 0.44 * vK.y) * (0.86 + 0.28 * cv) * gap;
  alb = mix(vec3(dot(alb, vec3(0.2126, 0.7152, 0.0722))), alb, 2.2);     // keep some of the leaves' green through the night's grey
  float mi = max(dot(n, uMoon) * 0.85 + 0.15, 0.0) * moonShadow(vP, n0);
  float sp = pow(max(dot(reflect(-uMoon, n), normalize(uEye - vP)), 0.0), 10.0) * 0.5 * kc * gap;      // a sheen of moonlight on the leaves
  vec3 art = lampLight(vP.xy) * (1.0 - smoothstep(0.3, 0.8, vH)) * clamp(0.45 - 0.55 * n.z, 0.0, 1.0);   // lit from below near the lamps
  o = vec4(night(alb, mi + sp * step(0.0, dot(n0, uMoon)), art, vec3(0.0)), 1.0);
}`, SC_UF);
  // trunks: from the ground into the crown, bark lit by the Moon and from below by the lamps
  const TRUNK_V = SC_V + TREE_V + `out vec3 vP, vN;
void main(){
  float r, h, rz, rzb; int kind = crownKind(r, h, rz, rzb);
  float top = h - rz - rzb * 0.6, rt = 0.14 + 0.024 * aRH.y;
  vec3 p = vec3(aT.xy + aPos.xy * rt * (1.0 - 0.3 * aPos.z), aT.z - 0.4 + aPos.z * (top + 0.4));
  vP = p; vN = vec3(aPos.xy, 0.0); gl_Position = place(p);
}`;
  progTrunk = program(TRUNK_V, SC_F + `in vec3 vP, vN; out vec4 o;
void main(){
  gFog = fogAt(vP); vec3 n = normalize(vN);
  float mi = max(dot(n, uMoon), 0.0) * moonShadow(vP, n) * 0.6;
  vec3 art = lampLight(vP.xy) * 0.7;
  o = vec4(night(vec3(0.10, 0.085, 0.07), mi, art, vec3(0.0)), 1.0);
}`, SC_UF);
  const DEPTHF = `#version 300 es
precision highp float; out vec4 o; void main(){ o = vec4(0.0); }`;
  progDTer = program(SC_V + `layout(location=0) in vec3 aPos; void main(){ gl_Position = place(aPos); }`, DEPTHF, SC_U);
  progDBld = progDTer;
  progDTree = program(SC_V + TREE_V + `void main(){ vec3 n; float hz, kd; gl_Position = place(crown(n, hz, kd)); }`, DEPTHF, SC_U);
  progDTrunk = program(TRUNK_V, DEPTHF, SC_U);
  // the sky from the campus, 20:00 IST: moonlit and light-polluted, the city's glow low down, haze below the horizon (cd/m², toned as the ground)
  progSky = program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.9999, 1.0); }`, `#version 300 es
precision highp float;
uniform mat3 uRT; uniform float uPE, uS, uKey, uA; uniform vec2 uRes, uCity; uniform vec3 uMoon, uFogC; out vec4 o;
void main(){
  vec2 f = gl_FragCoord.xy - 0.5 * uRes;
  vec3 d = normalize(uRT * vec3(f * uS, -uPE));
  float h = d.z, ang = acos(clamp(dot(d, uMoon), -1.0, 1.0));
  vec3 zen = vec3(0.0026, 0.0040, 0.0080);
  float hz = exp(-max(h, 0.0) / 0.09), hz2 = exp(-max(h, 0.0) / 0.30);
  float cityW = 0.6 + 0.4 * max(0.0, dot(normalize(d.xy + 1e-6), uCity));
  vec3 L = zen * (1.0 + 1.4 * hz2) + vec3(1.0, 0.78, 0.55) * 0.030 * hz * cityW + vec3(0.80, 0.90, 1.0) * (0.020 * exp(-ang / 0.16) + 0.006 * exp(-ang / 0.7));
  if (h < 0.0) L = mix(L, uFogC, smoothstep(0.0, -0.02, h));
  vec3 c = L / (dot(L, vec3(0.2126, 0.7152, 0.0722)) + uKey);
  o = vec4(pow(c, vec3(1.0 / 2.2)) * uA, 1.0);
}`, ['uRT', 'uPE', 'uS', 'uKey', 'uA', 'uRes', 'uCity', 'uMoon', 'uFogC']);
  // stars and planets as points at infinity: aD direction (east, north, up), aM V magnitude, aC colour
  progStar = program(`#version 300 es
layout(location=0) in vec3 aD; layout(location=1) in float aM; layout(location=2) in vec3 aC;
uniform mat3 uR; uniform float uPE, uS, uPx, uLim, uA; uniform vec2 uRes; out vec2 vQ; out vec3 vCol;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vec3 v = uR * aD; float w = -v.z;
  float am = 1.0 / max(aD.z, 0.05);
  float fl = pow(10.0, -0.4 * (aM - 1.0)) * exp(-0.12 * (am - 1.0)) * smoothstep(uLim + 0.6, uLim - 0.5, aM + 0.3 * (am - 1.0)) * step(-0.01, aD.z);
  float r = clamp(1.1 + 1.0 * sqrt(fl), 1.1, 3.6) * uPx;
  vCol = mix(vec3(dot(aC, vec3(0.333))), aC, 0.55) * min(fl, 2.5) * uA; vQ = q;
  if (w <= 0.0 || fl < 0.004) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  gl_Position = vec4(v.xy * uPE / uS / (0.5 * uRes) + q * r / (0.5 * uRes) * w, 0.9999 * w, w);
}`, `#version 300 es
precision highp float; in vec2 vQ; in vec3 vCol; out vec4 o;
void main(){ float r = length(vQ); if (r > 1.0) discard; o = vec4(vCol * (exp(-r * r * 6.0) + 0.1 * exp(-r * r * 1.6)), 1.0); }`, ['uR', 'uPE', 'uS', 'uPx', 'uLim', 'uA', 'uRes']);
  // the full Moon: the LRO map on its disc (0.55 degrees across tonight) and a halo
  progMoonS = program(`#version 300 es
uniform mat3 uR; uniform vec3 uDir; uniform float uPE, uS, uRad; uniform vec2 uRes; out vec2 vQ;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vec3 v = uR * uDir; float w = -v.z; vQ = q * 6.0;
  if (w <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float rp = uRad * uPE / uS * 6.0;
  gl_Position = vec4(v.xy * uPE / uS / (0.5 * uRes) + q * rp / (0.5 * uRes) * w, 0.9998 * w, w);
}`, `#version 300 es
precision highp float; in vec2 vQ; uniform sampler2D uTex; uniform float uA, uHas; out vec4 o;
void main(){
  float r = length(vQ);
  if (r < 1.0) {
    float lat = asin(clamp(vQ.y, -1.0, 1.0)), lon = asin(clamp(vQ.x / max(cos(lat), 1e-3), -1.0, 1.0));
    vec3 c = uHas > 0.5 ? texture(uTex, vec2(lon / 6.2831853 + 0.5, 0.5 - lat / 3.1415927)).rgb * 1.25 : vec3(0.92);
    o = vec4(min(c, vec3(1.0)) * smoothstep(1.0, 0.96, r) * uA, 1.0); return;
  }
  o = vec4(vec3(0.85, 0.9, 1.0) * 0.22 * exp(-(r - 1.0) * 1.3) * uA, 1.0);
}`, ['uR', 'uDir', 'uPE', 'uS', 'uRad', 'uRes', 'uTex', 'uA', 'uHas']);
  progLamp = program(SC_V + `layout(location=0) in vec3 aP; layout(location=1) in vec2 aC; uniform float uPx, uUnit; out vec2 vQ; out vec3 vCol;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  vec4 c = place(aP * uUnit); float r = clamp(1.4 / (uS * c.w), 1.3 * uPx, 11.0 * uPx);
  vCol = (aC.x > 0.5 ? vec3(1.0, 0.62, 0.28) : vec3(1.0, 0.94, 0.86)) * aC.y * min(1.0, 2.0 / c.w + 0.25); vQ = q;
  gl_Position = vec4(c.xy + q * r / (0.5 * uRes) * c.w, c.z, c.w);
}`, `#version 300 es
precision highp float; in vec2 vQ; in vec3 vCol; uniform float uA, uLampK; out vec4 o;
void main(){ float r = length(vQ); if (r > 1.0) discard; o = vec4(vCol * (exp(-r * r * 10.0) + 0.16 * exp(-r * r * 2.2)) * uLampK * uA, 1.0); }`, [...SC_U, 'uPx', 'uA', 'uLampK', 'uUnit']);
}
// ear clipping for the roofs (footprints are simple polygons)
function earcut(P) {
  const n = P.length, idx = [...Array(n).keys()], tri = [];
  const ar = (a, b, c) => (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0]);
  const inside = (p, a, b, c) => { const A = P[a], B = P[b], C = P[c];
    const d1 = (B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0]), d2 = (C[0] - B[0]) * (p[1] - B[1]) - (C[1] - B[1]) * (p[0] - B[0]), d3 = (A[0] - C[0]) * (p[1] - C[1]) - (A[1] - C[1]) * (p[0] - C[0]);
    return d1 > 0 && d2 > 0 && d3 > 0; };
  let guard = 0;
  while (idx.length > 3 && guard++ < 4 * n) {
    let cut = false;
    for (let i = 0; i < idx.length; i++) {
      const a = idx[(i + idx.length - 1) % idx.length], b = idx[i], c = idx[(i + 1) % idx.length];
      if (ar(a, b, c) <= 1e-7) continue;
      let ok = true; for (const j of idx) { if (j !== a && j !== b && j !== c && inside(P[j], a, b, c)) { ok = false; break; } }
      if (!ok) continue;
      tri.push(a, b, c); idx.splice(i, 1); cut = true; break;
    }
    if (!cut) break;
  }
  for (let i = 1; i < idx.length - 1; i++) tri.push(idx[0], idx[i], idx[i + 1]);
  return tri;
}
function prism(n) {                       // a unit n-sided prism from z = 0 to 1, sides only (a trunk)
  const out = []; for (let i = 0; i < n; i++) {
    const a0 = 2 * Math.PI * i / n, a1 = 2 * Math.PI * (i + 1) / n, p0 = [Math.cos(a0), Math.sin(a0)], p1 = [Math.cos(a1), Math.sin(a1)];
    out.push(p0[0], p0[1], 0, p1[0], p1[1], 0, p1[0], p1[1], 1, p0[0], p0[1], 0, p1[0], p1[1], 1, p0[0], p0[1], 1);
  }
  return new Float32Array(out);
}
function ico(sub) {                       // a unit icosphere: flat vertex list (non-indexed)
  const t = (1 + Math.sqrt(5)) / 2;
  let V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].map(norm3);
  let Fc = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let s = 0; s < sub; s++) {
    const cache = {}, mid = (a, b) => { const k = a < b ? a + '_' + b : b + '_' + a; if (cache[k] == null) { cache[k] = V.length; V.push(norm3(sc3(add3(V[a], V[b]), 0.5))); } return cache[k]; };
    const F2 = []; for (const [a, b, c] of Fc) { const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a); F2.push([a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]); }
    Fc = F2;
  }
  const out = new Float32Array(Fc.length * 9); let k = 0;
  for (const f of Fc) for (const i of f) { out[k++] = V[i][0]; out[k++] = V[i][1]; out[k++] = V[i][2]; }
  return out;
}
async function loadIISc() {
  const [J, BL, SKY, PJ] = await Promise.all([loadJSON(M.iisc.file), loadJSON(M.iisc.blr), loadJSON(M.iisc.sky), M.iisc.person ? loadJSON(M.iisc.person) : null]);
  const [s2a, s2b, lightT, s2c, blrT] = await Promise.all([loadTex(M.iisc.s2[0]), loadTex(M.iisc.s2[1]), loadTex(J.light.file), loadTex(BL.s2.file), loadTex(BL.light.file)]);
  sceneProgs();
  const I = { s2a, s2b, lightT, s2c, blrT, J, BL, SKY };
  // terrain: SRTM on a 25 m grid
  const N = J.terrain.n, half = J.terrain.half, st = 2 * half / (N - 1), dem = new Uint16Array(b64bytes(J.terrain.dem).buffer), Hg = new Float32Array(N * N);
  for (let i = 0; i < N * N; i++) Hg[i] = dem[i] * J.terrain.q - J.terrain.off;
  Object.assign(I, { N, half, st, Hg });
  const TV = new Float32Array(N * N * 6);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const i = r * N + c, zl = Hg[r * N + Math.max(c - 1, 0)], zr = Hg[r * N + Math.min(c + 1, N - 1)], zu = Hg[Math.max(r - 1, 0) * N + c], zd = Hg[Math.min(r + 1, N - 1) * N + c];
    const gx = (zr - zl) / (2 * st), gy = (zu - zd) / (2 * st), nl = Math.hypot(gx, gy, 1);
    TV.set([-half + c * st, half - r * st, Hg[i], -gx / nl, -gy / nl, 1 / nl], i * 6);
  }
  const TI = new Uint32Array((N - 1) * (N - 1) * 6); let k = 0;
  for (let r = 0; r < N - 1; r++) for (let c = 0; c < N - 1; c++) { const a = r * N + c; TI.set([a, a + N, a + 1, a + 1, a + N, a + N + 1], k); k += 6; }
  I.ter = meshVAO(TV, TI, [[0, 3], [1, 3]], 24);
  { // greater Bengaluru: SRTM on a 125 m grid out to 14 km, with a hole where the campus terrain is
    const T2 = BL.terrain, N2 = T2.n, h2 = T2.half, s2 = 2 * h2 / (N2 - 1), d2 = new Uint16Array(b64bytes(T2.dem).buffer), G = new Float32Array(N2 * N2);
    for (let i = 0; i < N2 * N2; i++) G[i] = d2[i] * T2.q - T2.off;
    const V2 = new Float32Array(N2 * N2 * 6);
    for (let r = 0; r < N2; r++) for (let c = 0; c < N2; c++) {
      const i = r * N2 + c, x = -h2 + c * s2, y = h2 - r * s2;
      const zl = G[r * N2 + Math.max(c - 1, 0)], zr = G[r * N2 + Math.min(c + 1, N2 - 1)], zu = G[Math.max(r - 1, 0) * N2 + c], zd = G[Math.min(r + 1, N2 - 1) * N2 + c];
      const gx = (zr - zl) / (2 * s2), gy = (zu - zd) / (2 * s2), nl = Math.hypot(gx, gy, 1);
      const inner = Math.max(Math.abs(x), Math.abs(y)) < half;
      V2.set([x, y, G[i] - (inner ? 2.5 : 0), -gx / nl, -gy / nl, 1 / nl], i * 6);
    }
    const I2 = []; const inside = (r, c) => Math.max(Math.abs(-h2 + c * s2), Math.abs(h2 - r * s2)) <= half - 1;
    for (let r = 0; r < N2 - 1; r++) for (let c = 0; c < N2 - 1; c++) {
      if (inside(r, c) && inside(r + 1, c) && inside(r, c + 1) && inside(r + 1, c + 1)) continue;
      const a = r * N2 + c; I2.push(a, a + N2, a + 1, a + 1, a + N2, a + N2 + 1);
    }
    I.terB = meshVAO(V2, new Uint32Array(I2), [[0, 3], [1, 3]], 24);
    const lb = b64bytes(BL.lamps), n = lb.length / 8, dv = new DataView(lb.buffer), LP = new Float32Array(n * 5), u = BL.lampUnit;
    for (let i = 0; i < n; i++) LP.set([dv.getInt16(i * 8, true) * u, dv.getInt16(i * 8 + 2, true) * u, dv.getInt16(i * 8 + 4, true) * 0.25, lb[i * 8 + 6], lb[i * 8 + 7] / 100], i * 5);
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, LP, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12); gl.vertexAttribDivisor(1, 1);
    gl.bindVertexArray(null); I.lampsB = { vao, n };
  }
  { // the sky: stars and planets
    const st = [...SKY.stars, ...SKY.planets.filter(p => p.alt > -2 && ['Saturn', 'Jupiter', 'Mars', 'Venus', 'Mercury'].includes(p.n)).map(p => [...p.u, { Saturn: 0.9, Jupiter: -2.6, Mars: 1.0, Venus: -4.2, Mercury: -0.3 }[p.n], 1.0, 0.92, 0.78])];
    const f = new Float32Array(st.length * 7); st.forEach((x, i) => f.set(x, i * 7));
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, f, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0); gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 28, 12); gl.vertexAttribDivisor(1, 1);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 28, 16); gl.vertexAttribDivisor(2, 1);
    gl.bindVertexArray(null); I.stars = { vao, n: st.length };
  }
  // buildings: OpenStreetMap footprints extruded to their tagged (or typical) heights; walls carry storeys and bays
  const B = J.buildings; let nE = 0, nR = 0, nRI = 0;
  for (const b of B) { const n = b.p.length / 2; nE += n; if (b.cap) { nR += 3 * n; nRI += 3 * n; } else { nR += n; nRI += 3 * Math.max(n - 2, 0); } }
  const MBv = J.mb ? new Float32Array(b64bytes(J.mb.v).buffer) : new Float32Array(0), MBi = J.mb ? new Uint32Array(b64bytes(J.mb.i).buffer) : new Uint32Array(0);
  const PSv = PJ ? new Float32Array(b64bytes(PJ.v).buffer) : new Float32Array(0), PSi = PJ ? new Uint32Array(b64bytes(PJ.i).buffer) : new Uint32Array(0);
  const BV = new Float32Array((4 * nE + nR) * 11 + MBv.length + PSv.length), BI = new Uint32Array(6 * nE + nRI + MBi.length + PSi.length);
  let nv = 0, ni = 0, bx0 = 1e9, by0 = 1e9, bx1 = -1e9, by1 = -1e9;
  const put = (x, y, z, nx, ny, nz, u, w, id, kind, h) => { BV.set([x, y, z, nx, ny, nz, u, w, id, kind, h], nv * 11); return nv++; };
  B.forEach((b, id) => {
    const n = b.p.length / 2; if (n < 3) return;
    let P = []; for (let i = 0; i < n; i++) P.push([b.p[2 * i], b.p[2 * i + 1]]);
    let A = 0; for (let i = 0; i < n; i++) { const q = P[(i + 1) % n]; A += P[i][0] * q[1] - q[0] * P[i][1]; }
    if (A < 0) P.reverse();
    const g = b.g, top = g + b.h, base = g - 3;
    let s = 0;
    for (let i = 0; i < n; i++) {
      const p0 = P[i], p1 = P[(i + 1) % n], dx = p1[0] - p0[0], dy = p1[1] - p0[1], L = Math.hypot(dx, dy);
      bx0 = Math.min(bx0, p0[0]); bx1 = Math.max(bx1, p0[0]); by0 = Math.min(by0, p0[1]); by1 = Math.max(by1, p0[1]);
      if (L < 0.05) continue;
      const nx = dy / L, ny = -dx / L;
      const v0 = put(p0[0], p0[1], base, nx, ny, 0, s, base - g, id, b.k, b.h), v1 = put(p1[0], p1[1], base, nx, ny, 0, s + L, base - g, id, b.k, b.h);
      const v2 = put(p1[0], p1[1], top, nx, ny, 0, s + L, b.h, id, b.k, b.h), v3 = put(p0[0], p0[1], top, nx, ny, 0, s, b.h, id, b.k, b.h);
      BI.set([v0, v1, v2, v0, v2, v3], ni); ni += 6; s += L;
    }
    if (b.cap) {                          // a pyramidal cap (the Main Building's tower)
      const cx = P.reduce((a, q) => a + q[0], 0) / n, cy = P.reduce((a, q) => a + q[1], 0) / n, apex = [cx, cy, top + b.cap];
      for (let i = 0; i < n; i++) {
        const p0 = [P[i][0], P[i][1], top], p1 = [P[(i + 1) % n][0], P[(i + 1) % n][1], top], nn = norm3(cross3(sub3(p1, p0), sub3(apex, p0)));
        const a0 = put(...p0, ...nn, 0, b.h, id, b.k, b.h), a1 = put(...p1, ...nn, 0, b.h, id, b.k, b.h), a2 = put(...apex, ...nn, 0, b.h, id, b.k, b.h);
        BI.set([a0, a1, a2], ni); ni += 3;
      }
    } else {
      const v0 = nv; for (const q of P) put(q[0], q[1], top, 0, 0, 1, 0, b.h, id, b.k, b.h);
      for (const t of earcut(P)) BI[ni++] = v0 + t;
    }
  });
  if (MBv.length) { BV.set(MBv, nv * 11); for (let k = 0; k < MBi.length; k++) BI[ni + k] = MBi[k] + nv; nv += MBv.length / 11; ni += MBi.length; }
  if (PSv.length) { BV.set(PSv, nv * 11); for (let k = 0; k < PSi.length; k++) BI[ni + k] = PSi[k] + nv; nv += PSv.length / 11; ni += PSi.length; }
  I.person = PJ;
  I.bld = meshVAO(BV.subarray(0, nv * 11), BI.subarray(0, ni), [[0, 3], [1, 3], [2, 2], [3, 3]], 44);
  if (PJ && PJ.cv) {
    I.cards = meshVAO(new Float32Array(b64bytes(PJ.cv).buffer), new Uint32Array(b64bytes(PJ.ci).buffer), [[0, 3], [1, 3], [2, 2], [3, 3]], 44);
    Promise.all([loadTex(PJ.tex.skin), loadTex(PJ.tex.cloth), loadTex(PJ.tex.misc, { rgba: true })]).then(([sk, cl, mi]) => { I.ptex = { sk, cl, mi }; draw(); });
  }
  Object.assign(I, { bx0, by0, bx1, by1, cov: [bx0 + 30, by0 + 30, bx1 - 30, by1 - 30] });
  // tree crowns where the Sentinel-2 mosaic shows canopy (and the trees OpenStreetMap maps)
  const tb = b64bytes(J.trees), nT = tb.length / 8, tdv = new DataView(tb.buffer), TT = new Float32Array(nT * 5);
  for (let i = 0; i < nT; i++) TT.set([tdv.getInt16(i * 8, true) * 0.25, tdv.getInt16(i * 8 + 2, true) * 0.25, tdv.getInt16(i * 8 + 4, true) * 0.1, tb[i * 8 + 6] * 0.05, tb[i * 8 + 7] * 0.1], i * 5);
  const inst = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferData(gl.ARRAY_BUFFER, TT, gl.STATIC_DRAW);
  const treeVAO = mesh => {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, mesh, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, inst);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(1, 1);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 20, 12); gl.vertexAttribDivisor(2, 1);
    gl.bindVertexArray(null); return { vao, n: mesh.length / 3 };
  };
  I.tree0 = treeVAO(ico(0)); I.tree1 = treeVAO(ico(1)); I.trunk = treeVAO(prism(6)); I.nT = nT;
  // streetlights
  const lb = b64bytes(J.lamps), nL = lb.length / 8, ldv = new DataView(lb.buffer), LP = new Float32Array(nL * 5);
  for (let i = 0; i < nL; i++) LP.set([ldv.getInt16(i * 8, true) * 0.25, ldv.getInt16(i * 8 + 2, true) * 0.25, ldv.getInt16(i * 8 + 4, true) * 0.25, lb[i * 8 + 6], lb[i * 8 + 7] / 100], i * 5);
  { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, LP, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(0, 1);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12); gl.vertexAttribDivisor(1, 1);
    gl.bindVertexArray(null); I.lamps = { vao, n: nL }; }
  I.lightBox = J.light.box; I.boxA = J.s2.z15; I.boxB = J.s2.z17;
  for (let i = 0; i < nT; i++) { bx0 = Math.min(bx0, TT[i * 5] - 8); bx1 = Math.max(bx1, TT[i * 5] + 8); by0 = Math.min(by0, TT[i * 5 + 1] - 8); by1 = Math.max(by1, TT[i * 5 + 1] + 8); }
  buildShadow(I, bx0, by0, bx1, by1);
  const EP = D.ssByName && D.ssByName.Earth.patch;
  if (EP && !EP._q) { EP._q = 1; Promise.all([loadTex(EP.day), loadTex(EP.night)]).then(([d, n]) => { EP._d = d; EP._n = n; draw(); }).catch(() => {}); }
  IS = I; D.iisc = I; settle(); draw();
}
function meshVAO(V, Ix, attrs, stride) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, V, gl.STATIC_DRAW);
  let off = 0; for (const [loc, n] of attrs) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, stride, off); off += 4 * n; }
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, Ix, gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  return { vao, n: Ix.length };
}
// the Moon does not move tonight, so its shadow map is drawn once: buildings and tree crowns seen from the Moon
function buildShadow(I, x0, y0, x1, y1) {
  const lz = norm3(M.iisc.moon), lx = norm3(cross3([0, 0, 1], lz)), ly = cross3(lz, lx), Lm = [...lx, ...ly, ...lz];
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [-80, 95]) { const l = mul3(Lm, [x, y, z]); for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], l[k]); mx[k] = Math.max(mx[k], l[k]); } }
  const hx = (mx[0] - mn[0]) / 2, hy = (mx[1] - mn[1]) / 2, Sx = 4096, Sy = Math.min(4096, Math.ceil(4096 * hy / hx));
  I.L = { m: Lm, box: [(mx[0] + mn[0]) / 2, (mx[1] + mn[1]) / 2, hx, hy], z: [mn[2] - 5, mx[2] + 5] };
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, Sx, Sy);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, tex, 0);
  gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
  I.shadowOK = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
  if (I.shadowOK) {
    gl.viewport(0, 0, Sx, Sy); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(true); gl.disable(gl.BLEND);
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3.0);
    for (const [pr, m, inst] of [[progDBld, I.bld, 0], [progDTree, I.tree1, I.nT]]) {
      gl.useProgram(pr.p); gl.uniform1i(pr.u.uPass, 1); lightUniforms(pr, I);
      gl.bindVertexArray(m.vao);
      if (inst) gl.drawArraysInstanced(gl.TRIANGLES, 0, m.n, inst); else gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_INT, 0);
    }
    gl.bindVertexArray(null); gl.disable(gl.POLYGON_OFFSET_FILL); gl.disable(gl.DEPTH_TEST);
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height);
  I.shadow = tex;
}
function lightUniforms(pr, I) {
  gl.uniformMatrix3fv(pr.u.uL, true, I.L.m); gl.uniform4f(pr.u.uLbox, ...I.L.box); gl.uniform2f(pr.u.uLz, ...I.L.z);
}
function camUniforms(pr, v) {
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uC, v.c[0], v.c[1], v.c[2]);
  gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uNearZ, NEAR * v.w); gl.uniform1f(pr.u.uZr, NEAR * v.w + Math.min(40000, 3000 * v.w)); gl.uniform1i(pr.u.uPass, 0);
  if (v.pE > 0) {      // near and far planes: generous over the city, tight around the stargazer's face
    const n = v.pE < 100 ? Math.min(0.5, 0.05 * v.pE) : Math.max(0.5, 0.004 * v.pE), f = v.pE + Math.min(60000, 4000 * v.w);
    gl.uniform3f(pr.u.uPer, v.pE, (f + n) / (f - n), -2 * f * n / (f - n)); }
  else gl.uniform3f(pr.u.uPer, 0, 0, 0);
  // haze toward the horizon, in perspective only: the horizon sky's luminance, thickening over ~7 km
  const eye = add3(v.c, mulT3(v.R, [0, 0, v.pE > 0 ? v.pE : 1e5]));       // orthographic: an eye far along the line of sight
  if (pr.u.uEye) gl.uniform3f(pr.u.uEye, ...eye);
  if (pr.u.uW) gl.uniform1f(pr.u.uW, v.w);
  if (pr.u.uFog) gl.uniform4f(pr.u.uFog, ...FOG_L, v.pE > 0 ? 7000 / Math.max(v.pk, 0.05) : 0);
}
// the horizon's haze: the sky's luminance there, warmed by the city below it (cd/m²)
const FOG_L = [0.032, 0.0285, 0.027], CITY_DIR = [0.68, -0.73];
// key: the luminance the eye is adapted to (cd/m²). Over the campus that is moonlight and a few lamps; seen from 10 km up
// the eye adapts to the lit streets, so the moonlit ground between them goes dark as it does from an aircraft at night
const NIGHT = { key: 0.25, lamp: 0.24, win: 1.0, lampK: 1.0, city: 0.022, cityG: 0.02, keyNow: 0.25 };   // cityG: the city's mean luminance where Black Marble saturates
const keyAt = w => NIGHT.key * (1 + 2.2 * smooth(1800, 9000, w));
function sceneUniforms(pr, I, a) {
  lightUniforms(pr, I);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, I.s2a); gl.uniform1i(pr.u.uS2a, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, I.s2b); gl.uniform1i(pr.u.uS2b, 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, I.lightT); gl.uniform1i(pr.u.uLight, 2);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, I.shadow); gl.uniform1i(pr.u.uShadow, 3);
  gl.uniform3f(pr.u.uMoon, ...M.iisc.moon); gl.uniform4f(pr.u.uLightBox, ...I.lightBox); gl.uniform4f(pr.u.uBoxA, ...I.boxA); gl.uniform4f(pr.u.uBoxB, ...I.boxB);
  gl.uniform1f(pr.u.uLightK, I.J.light.scale * NIGHT.lamp); gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uKey, NIGHT.keyNow); gl.uniform1f(pr.u.uWinK, NIGHT.win);
  gl.uniform1f(pr.u.uHasShadow, I.shadowOK ? 1 : 0);
  const P = D.ssByName && D.ssByName.Earth.patch;
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, (P && P._d) || I.s2a); gl.uniform1i(pr.u.uBMd, 4);
  gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, (P && P._n) || I.s2a); gl.uniform1i(pr.u.uBMn, 5);
  gl.uniform4f(pr.u.uBMbox, ...M.iisc.nightBox); gl.uniform4f(pr.u.uLL, I.J.origin[0], I.J.origin[1], 111320 * Math.cos(I.J.origin[0] * Math.PI / 180), 110574);
  gl.uniform1f(pr.u.uCityL, (P && P._n) ? NIGHT.city : 0); gl.uniform4f(pr.u.uCovBox, ...I.cov);
  gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, I.s2c); gl.uniform1i(pr.u.uS2c, 6);
  gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, I.blrT); gl.uniform1i(pr.u.uBlr, 7);
  gl.uniform4f(pr.u.uBoxC, ...I.BL.s2.box); gl.uniform4f(pr.u.uBlrBox, ...I.BL.light.box); gl.uniform1f(pr.u.uBlrK, I.BL.light.scale * NIGHT.lamp);
  if (I.ptex) {                     // the stargazer's maps, for the programs that use them
    if (pr.u.uPsk) { gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D, I.ptex.sk); gl.uniform1i(pr.u.uPsk, 8); }
    if (pr.u.uPcl) { gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, I.ptex.cl); gl.uniform1i(pr.u.uPcl, 9); }
    if (pr.u.uPmi) { gl.activeTexture(gl.TEXTURE10); gl.bindTexture(gl.TEXTURE_2D, I.ptex.mi); gl.uniform1i(pr.u.uPmi, 10); }
    gl.activeTexture(gl.TEXTURE0);
  }
  if (pr.u.uGaze) gl.uniform3f(pr.u.uGaze, ...(I.person ? I.person.gaze : [0, 0, 1]));
  if (pr.u.uTorch) { gl.uniform3f(pr.u.uTorch, ...(I.person ? I.person.torch : [0, 0, -1e4])); gl.uniform3f(pr.u.uTorchAx, ...(I.person ? I.person.torchAx : [0, 0, 1])); }
}
function drawIISC(v, a) {
  const I = D.iisc; if (!I || a <= 0.002) return;
  const fine = v.w < 1600;
  NIGHT.keyNow = keyAt(v.w);
  gl.enable(gl.DEPTH_TEST); gl.depthRange(0, 0.49);
  // 1. depth of the nearest surface
  gl.disable(gl.BLEND); gl.colorMask(false, false, false, false); gl.depthMask(true); gl.depthFunc(gl.LESS);
  gl.useProgram(progDTer.p); camUniforms(progDTer, v);
  gl.bindVertexArray(I.ter.vao); gl.drawElements(gl.TRIANGLES, I.ter.n, gl.UNSIGNED_INT, 0);
  gl.bindVertexArray(I.terB.vao); gl.drawElements(gl.TRIANGLES, I.terB.n, gl.UNSIGNED_INT, 0);
  gl.bindVertexArray(I.bld.vao); gl.drawElements(gl.TRIANGLES, I.bld.n, gl.UNSIGNED_INT, 0);
  const tr = fine ? I.tree1 : I.tree0;
  gl.useProgram(progDTree.p); camUniforms(progDTree, v); gl.bindVertexArray(tr.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, tr.n, I.nT);
  const trunks = v.w < (v.pk > 0.3 ? 1500 : 500);
  if (trunks) { gl.useProgram(progDTrunk.p); camUniforms(progDTrunk, v); gl.bindVertexArray(I.trunk.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, I.trunk.n, I.nT); }
  // 2. its colour, added to what is already drawn (so the hand-off from the globe is a cross-fade)
  gl.colorMask(true, true, true, true); gl.depthMask(false); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  for (const [pr, m] of [[progTer, I.ter], [progTer, I.terB], [progBld, I.bld]]) {
    gl.useProgram(pr.p); camUniforms(pr, v); sceneUniforms(pr, I, a);
    gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, gl.UNSIGNED_INT, 0);
  }
  if (I.cards && I.ptex && v.w < 40) {          // the stargazer's eyes, hair, brows and lashes: alpha-mapped, drawn over the skin
    gl.useProgram(progCard.p); camUniforms(progCard, v); sceneUniforms(progCard, I, a);
    gl.depthMask(true); gl.blendFunc(gl.ONE, gl.ONE_MINUS_CONSTANT_ALPHA); gl.blendColor(0, 0, 0, a);
    gl.bindVertexArray(I.cards.vao); gl.drawElements(gl.TRIANGLES, I.cards.n, gl.UNSIGNED_INT, 0);
    gl.depthMask(false); gl.blendFunc(gl.ONE, gl.ONE);
  }
  gl.useProgram(progTree.p); camUniforms(progTree, v); sceneUniforms(progTree, I, a); gl.bindVertexArray(tr.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, tr.n, I.nT);
  if (trunks) { gl.useProgram(progTrunk.p); camUniforms(progTrunk, v); sceneUniforms(progTrunk, I, a); gl.bindVertexArray(I.trunk.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, I.trunk.n, I.nT); }
  // 3. the lamps themselves, hidden behind buildings and trees
  // (the campus's lamps fade as the city takes over, so the edge of the area mapped lamp by lamp does not show)
  gl.useProgram(progLamp.p); camUniforms(progLamp, v); gl.uniform1f(progLamp.u.uPx, dpr); gl.uniform1f(progLamp.u.uA, a); gl.uniform1f(progLamp.u.uLampK, NIGHT.lampK * (1 - 0.85 * smooth(2600, 9000, v.w))); gl.uniform1f(progLamp.u.uUnit, 1.0);
  gl.bindVertexArray(I.lamps.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, I.lamps.n);
  gl.uniform1f(progLamp.u.uLampK, NIGHT.lampK * 0.8); gl.bindVertexArray(I.lampsB.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, I.lampsB.n);
  gl.bindVertexArray(null); gl.depthRange(0, 1);
  // 4. the sky, only where nothing else is: the gradient, the stars and Saturn, the full Moon
  if (v.pk > 0.25) drawSky(v, a * smooth(0.25, 0.6, v.pk));
  gl.depthMask(true); gl.disable(gl.DEPTH_TEST);
  for (let u = 0; u < 6; u++) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, null); }
  gl.activeTexture(gl.TEXTURE0);
}
function drawSky(v, a) {
  const I = D.iisc, RT = tr3(v.R);
  gl.depthFunc(gl.LESS); gl.depthMask(false);
  let pr = progSky; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uRT, true, RT); gl.uniform1f(pr.u.uPE, v.pE); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uKey, NIGHT.keyNow); gl.uniform1f(pr.u.uA, a); gl.uniform2f(pr.u.uCity, ...CITY_DIR); gl.uniform3f(pr.u.uMoon, ...M.iisc.moon); gl.uniform3f(pr.u.uFogC, ...FOG_L);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  pr = progStar; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform1f(pr.u.uPE, v.pE); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uPx, dpr); gl.uniform1f(pr.u.uLim, 3.9); gl.uniform1f(pr.u.uA, a);
  gl.bindVertexArray(I.stars.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, I.stars.n); gl.bindVertexArray(null);
  const Mo = D.ssByName && D.ssByName.Moon, tex = Mo && (Mo._texHi || Mo._tex);
  pr = progMoonS; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uDir, ...M.iisc.moon); gl.uniform1f(pr.u.uPE, v.pE); gl.uniform1f(pr.u.uS, v.s / dpr);
  gl.uniform1f(pr.u.uRad, Math.tan(0.276 * Math.PI / 180)); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height); gl.uniform1f(pr.u.uA, a);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex || null); gl.uniform1i(pr.u.uTex, 0); gl.uniform1f(pr.u.uHas, tex ? 1 : 0);
  gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
const IISC_PRI = { 'Main Building': 12, 'JN Tata Auditorium': 8, 'JRD Tata Memorial Library': 8, 'Faculty Club': 6, 'Department of Physics': 7, 'Supercomputer Education and Research Centre': 7,
  'Centre for Nano Science and Engineering': 6, 'Solid State and Structural Chemistry Unit': 6, 'Department of Aerospace Engineering': 6, 'Molecular Biophysics': 6, 'Centre for Neuroscience': 6,
  'Department of Mathematics': 6, 'Mechanical Engineering': 5, 'Civil Engineering': 5, 'Chemical Engineering': 5, 'Department of Electrical Communication Engineering': 5, 'Centre for Earth Sciences': 5,
  'Jamsetji Tata statue': 7 };
function labelsIISc(v, a, add) {
  if (a < 0.3) return;
  const w = v.w;
  for (const b of ATTR[S_IISC]) {
    if (b.person) {                       // World 9: the stargazer on the lawn
      if (w < 160 && w > 0.5) add(S_IISC, b.p, 'The stargazer', 'looking up at Saturn', 11, 'warm', 0, T(S_IISC, M.worlds[8].home.slice(1, 4), 3.2));
      else if (w <= 0.5 && w > 0.09) add(S_IISC, b.p, 'His right eye', 'fixed on Saturn', 11, 'warm', 0, T(S_EYE, [0, 0, 0], 34));
      continue;
    }
    const pri = IISC_PRI[b.name] || 3, main = b.name === 'Main Building';
    if (b.poi ? w > 420 : (main ? w > 6000 : w > (pri > 4 ? 1500 : 800))) continue;
    if (v.pE > 0) {                       // in a tilted view, only names near enough to belong to what you are looking at
      const d = mul3(v.R, sub3(b.p, v.c)), f = v.pE / (v.pE - d[2]);
      if (f < (main ? 0.22 : (pri > 4 ? 0.5 : 0.72))) continue;
    }
    add(S_IISC, b.p, b.name, main ? 'C. F. Stevens, 1908–1919' : (b.poi ? 'Gilbert Bayes, 1922' : ''), pri, main ? 'warm' : '', 0, T(S_IISC, b.p, main ? 230 : b.minW * 2.2));
  }
}

// ======================= Worlds 10-12: the eye, the retina, the neurons =======================
// World 10: the stargazer's right eye, ray-traced in millimetres: the Navarro schematic eye (Escudero-Sanz & Navarro 1999),
// origin at the corneal apex, z out of the eye along his line of sight (toward Saturn), y toward his brow, x toward his nose.
const EYE_FS = `#version 300 es
precision highp float;
uniform mat3 uRT; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uA, uKey, uIn, uPup, uPupil, uFHalf;
uniform sampler2D uIris, uFundus;
uniform vec3 uMoon, uUp, uTorchE; uniform float uTorchLux, uTorchAng;
uniform vec4 uStar[40]; uniform vec3 uStarC[40]; uniform int uNS;
out vec4 o;
const float PI = 3.14159265;
const float RC1 = 7.72, QC1 = -0.26, RC2 = 6.50, ZC2 = -0.55, RLIMB = 5.85, ZIRIS = -3.6, RIRIS = 5.9;
const float RRET = 12.0, ZRC = -11.92, RSC = 12.0, ZSC = -13.0;
float sqr(float x) { return x * x; }
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h12(i), h12(i + vec2(1, 0)), f.x), mix(h12(i + vec2(0, 1)), h12(i + 1.0), f.x), f.y); }
float conic(vec3 o, vec3 d, float z0, float R, float Q, float rmax, out vec3 nrm) {   // conicoid x2 + y2 + (1+Q)s2 - 2Rs = 0, s = z0 - z
  float so = z0 - o.z, A = dot(d.xy, d.xy) + (1.0 + Q) * d.z * d.z;
  float B = 2.0 * (dot(o.xy, d.xy) - (1.0 + Q) * so * d.z + R * d.z), C = dot(o.xy, o.xy) + (1.0 + Q) * so * so - 2.0 * R * so;
  float disc = B * B - 4.0 * A * C; nrm = vec3(0.0, 0.0, 1.0);
  if (disc < 0.0) return -1.0;
  float sq = sqrt(disc), t = 1e9;
  for (int k = 0; k < 2; k++) {
    float tt = (-B + (k == 0 ? -sq : sq)) / (2.0 * A);
    if (tt <= 1e-4) continue;
    vec3 p = o + tt * d; float s = z0 - p.z;
    if (dot(p.xy, p.xy) > rmax * rmax || s * sign(R) < -1e-4 || abs(s) > abs(R)) continue;
    t = min(t, tt);
  }
  if (t > 1e8) return -1.0;
  vec3 p = o + t * d; float s = z0 - p.z; nrm = normalize(vec3(2.0 * p.xy, 2.0 * R - 2.0 * (1.0 + Q) * s));
  return t;
}
float sph(vec3 o, vec3 d, vec3 c, float R, bool far) { vec3 oc = o - c; float b = dot(oc, d), h = b * b - dot(oc, oc) + R * R; if (h < 0.0) return -1.0; h = sqrt(h); return far ? -b + h : -b - h; }
vec3 tone(vec3 L) { vec3 c = L / (dot(L, vec3(0.2126, 0.7152, 0.0722)) + uKey); c /= max(1.0, max(c.r, max(c.g, c.b))); return pow(c, vec3(1.0 / 2.2)); }
vec3 lit(vec3 alb, float E, vec3 emis) {                  // as on the campus: moonlight (lux) seen by a dark-adapted eye, plus emission (cd/m2)
  float lum = dot(alb, vec3(0.2126, 0.7152, 0.0722)); vec3 scot = mix(vec3(lum), alb, 0.3) * vec3(0.62, 0.80, 1.26);
  return scot * (0.19 * E + 0.03) / PI + emis; }
vec3 torch(vec3 alb, vec3 n) { return alb * vec3(1.0, 0.06, 0.02) * uTorchLux * max(dot(n, uTorchE), 0.0) / PI; }   // the red torch keeps its colour
vec3 sky(vec3 r) {                                        // the night sky reflected in the tear film (cd/m2): Moon, its halo, the city's glow
  float h = dot(r, uUp), ang = acos(clamp(dot(r, uMoon), -1.0, 1.0));
  vec3 L = h < 0.0 ? vec3(0.0015, 0.0016, 0.0018) : vec3(0.0026, 0.0040, 0.0080) * (1.0 + 1.4 * exp(-h / 0.3)) + vec3(1.0, 0.78, 0.55) * 0.03 * exp(-h / 0.09);
  return L + vec3(0.8, 0.9, 1.0) * 0.02 * exp(-ang / 0.16);
}
float lidUp(float x) { float u = (x - 0.5) / 14.0; return abs(u) >= 1.0 ? -0.4 : -0.4 + 4.9 * pow(1.0 - u * u, 0.55); }
float lidLo(float x) { float u = (x - 0.5) / 14.0; return abs(u) >= 1.0 ? -0.4 : -0.4 - 4.9 * pow(1.0 - u * u, 0.85); }
float skinZ(vec2 q) {                                     // the lids over the eyeball, the brow ridge above, the side of the nose, the cheek
  float r2 = dot(q, q), lid = r2 < 13.4 * 13.4 ? -13.0 + sqrt(13.4 * 13.4 - r2) : -40.0;
  float face = -7.5 + 7.0 * exp(-sqr((q.y - 17.0) / 5.5)) * exp(-sqr(q.x / 24.0)) + 14.0 * smoothstep(12.0, 27.0, q.x) * exp(-sqr(q.y / 18.0))
               - 2.0 * smoothstep(-9.0, -22.0, q.y);
  return max(lid, face);
}
vec3 fundus(vec2 xy) {                                    // the retina straight behind a point, as an ophthalmoscope lights it, and the sky's image on it
  vec3 o = vec3(xy, 0.0), d = vec3(0.0, 0.0, -1.0);
  float t = sph(o, d, vec3(0.0, 0.0, ZRC), RRET, true); if (t < 0.0) return vec3(0.0);
  vec3 q = o + t * d - vec3(0.0, 0.0, ZRC); float s = RRET * acos(clamp(-q.z / RRET, -1.0, 1.0));
  vec2 m = normalize(q.xy + 1e-9) * s;
  vec2 uv = vec2((m.x + uFHalf) / (2.0 * uFHalf), (uFHalf - m.y) / (2.0 * uFHalf));
  vec3 col = (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? vec3(0.35, 0.12, 0.05) : texture(uFundus, uv).rgb;
  float px = max(uS * 1.3, 0.006);
  for (int i = 0; i < 40; i++) {                          // stars and Saturn, imaged by the eye's optics (PSF ~14 um), at least a pixel or so
    if (i >= uNS) break;
    vec2 dd = m - uStar[i].xy; float r2 = dot(dd, dd) / (px * px);
    if (r2 > 30.0) continue;
    col += uStarC[i] * uStar[i].z * (0.006 / px) * (0.006 / px) * exp(-r2);
  }
  return col;
}
void main(){
  vec2 f = gl_FragCoord.xy - 0.5 * uRes;
  vec3 vd = uRT * vec3(0.0, 0.0, 1.0), org = uC + uRT * vec3(f * uS, 0.0) + vd * 80.0, d = -vd;
  vec3 col = vec3(0.0);
  // inside the eye: the fundus, straight on
  vec3 inside = vec3(0.0);
  if (uIn > 0.0) { vec3 p0 = org + d * ((org.z - 0.0) / max(-d.z, 1e-3)); inside = fundus(p0.xy); }
  if (uIn < 1.0) {
    // the skin and lids, or the eye between them
    vec3 p0 = org + d * ((org.z - 0.0) / max(-d.z, 1e-3));
    vec2 q = p0.xy;
    bool open = q.y < lidUp(q.x) && q.y > lidLo(q.x);
    if (!open) {
      float z = skinZ(q), e = 0.08;
      vec3 n = normalize(vec3(-(skinZ(q + vec2(e, 0.0)) - skinZ(q - vec2(e, 0.0))) / (2.0 * e), -(skinZ(q + vec2(0.0, e)) - skinZ(q - vec2(0.0, e))) / (2.0 * e), 1.0));
      vec3 alb = vec3(0.26, 0.15, 0.10) * (0.9 + 0.12 * vn(q * 7.0) + 0.06 * vn(q * 40.0));
      float du = q.y - lidUp(q.x), dl = lidLo(q.x) - q.y;
      alb *= 1.0 - 0.35 * exp(-sqr((du - 4.2) / 0.5)) * step(abs(q.x - 0.5), 14.0);          // the lid crease
      alb = mix(alb, vec3(0.30, 0.14, 0.11), exp(-abs(du) / 0.35) * step(0.0, du) + exp(-abs(dl) / 0.3) * step(0.0, dl));   // the wet, pinker lid margins
      // eyelashes: single curved hairs from the lid margins, longest at the middle, fanning out (seen nearly end-on, so short)
      float lash = 0.0;
      if (du > -0.2 && du < 5.5) {
        float k0 = floor((q.x - 0.5) / 0.42);
        for (int j = -7; j <= 7; j++) {
          float k = k0 + float(j), hk = h12(vec2(k, 7.0)), xr = 0.5 + (k + 0.5) * 0.42 + (hk - 0.5) * 0.25;
          float u = (xr - 0.5) / 13.5; if (abs(u) > 0.97) continue;
          vec2 r0 = vec2(xr, lidUp(xr)), dir = normalize(vec2(u * 0.9 + (hk - 0.5) * 0.3, 1.0));
          float L = (3.6 + 1.6 * h12(vec2(k, 3.0))) * (1.0 - 0.55 * u * u);
          vec2 dq = q - r0; float t = clamp(dot(dq, dir), 0.0, L);
          vec2 cpt = r0 + dir * t + vec2(dir.y, -dir.x) * (t * t / L) * 0.25 * sign(u + 1e-3);
          float wdt = 0.055 * (1.0 - 0.8 * t / L) + 0.012;
          lash = max(lash, smoothstep(wdt + 0.02, wdt * 0.4, length(q - cpt)) * (1.0 - 0.4 * t / L));
        }
      }
      if (dl > -0.2 && dl < 3.0) {
        float k0 = floor((q.x - 0.5) / 0.7);
        for (int j = -3; j <= 3; j++) {
          float k = k0 + float(j), hk = h12(vec2(k, 9.0)), xr = 0.5 + (k + 0.5) * 0.7 + (hk - 0.5) * 0.3;
          float u = (xr - 0.5) / 13.0; if (abs(u) > 0.9) continue;
          vec2 r0 = vec2(xr, lidLo(xr)), dir = normalize(vec2(u * 0.7, -1.0)); float L = 1.8 + 0.9 * hk;
          float t = clamp(dot(q - r0, dir), 0.0, L); float wdt = 0.04 * (1.0 - 0.7 * t / L) + 0.01;
          lash = max(lash, 0.85 * smoothstep(wdt + 0.02, wdt * 0.4, length(q - r0 - dir * t)));
        }
      }
      // the eyebrow: hairs sweeping toward the temple
      float by = q.y - (15.5 + 0.004 * (q.x + 3.0) * (q.x + 3.0) * 0.5);
      if (by > -2.5 && by < 4.0 && q.x > -24.0 && q.x < 15.0) {
        vec2 hh = vec2(q.x * 0.95 + by * 0.35, by * 1.0 - q.x * 0.28);
        float brow = smoothstep(0.55, 0.75, vn(vec2(hh.x * 0.35, hh.y * 5.5))) * smoothstep(-2.5, -0.5, by) * smoothstep(4.0, 1.5, by) * smoothstep(-24.0, -18.0, q.x) * smoothstep(15.0, 11.0, q.x);
        lash = max(lash, brow * 0.95);
      }
      alb = mix(alb, vec3(0.012, 0.01, 0.009), lash);
      float E = max(dot(n, uMoon), 0.0) * 0.9 + 0.1 * max((dot(n, uMoon) + 0.4) / 1.4, 0.0);
      float sp = pow(max(dot(reflect(-uMoon, n), vd), 0.0), 30.0) * 0.12 * (1.0 - lash);
      col = tone(lit(alb, E + sp, vec3(0.0)) + torch(alb, n) * 1.3);
    } else {
      vec3 n; float t = conic(org, d, 0.0, RC1, QC1, RLIMB, n);
      if (t > 0.0) {                                      // the cornea: its tear film reflects the sky and the Moon; through it, the iris and the pupil
        vec3 p = org + t * d, r = reflect(d, n);
        float c = max(dot(-d, n), 0.0), F = 0.025 + 0.975 * pow(1.0 - c, 5.0);
        vec3 Ls = sky(r);
        float am = acos(clamp(dot(r, uMoon), -1.0, 1.0)), sg = max(0.0048, 2.0 * uS / RC1 * 0.7);
        Ls += vec3(1.0, 0.97, 0.92) * 2200.0 * (0.0048 / sg) * (0.0048 / sg) * exp(-am * am / (sg * sg));
        float at = acos(clamp(dot(r, uTorchE), -1.0, 1.0)), st = max(uTorchAng, sg);
        Ls += vec3(1.0, 0.05, 0.02) * 220.0 * (uTorchAng / st) * (uTorchAng / st) * exp(-at * at / (st * st));
        vec3 dt = refract(d, n, 1.0 / 1.3771);
        vec3 n2; float t2 = conic(p, dt, ZC2, RC2, 0.0, 6.2, n2);
        vec3 p2 = t2 > 0.0 ? p + t2 * dt : p; vec3 da = t2 > 0.0 ? refract(dt, n2, 1.3771 / 1.3374) : dt;
        float ti = (ZIRIS - p2.z) / da.z; vec3 pi = p2 + ti * da; float ri = length(pi.xy);
        vec3 Lin;
        if (ri > uPupil) {                                // the iris: its fibres stretched to the dilated pupil; dark brown, lit by moonlight through the cornea
          float u = fract(atan(pi.y, pi.x) / (2.0 * PI)), vv = clamp((ri - uPupil) / (RIRIS - uPupil), 0.0, 1.0);
          vec3 alb = texture(uIris, vec2(u, vv)).rgb * 0.55;
          alb *= 1.0 - 0.6 * smoothstep(0.86, 1.0, vv);   // the darker limbal ring
          Lin = lit(alb, max(uMoon.z, 0.0) * 0.85, vec3(0.0)) + torch(alb, vec3(0.0, 0.0, 1.0)) * 0.9;
        } else {                                          // the pupil: black, unless we are diving through it
          Lin = vec3(0.0004, 0.0001, 0.0);
        }
        col = tone(Ls * F + Lin * (1.0 - F));
        if (ri <= uPupil && uPup > 0.0) col = mix(col, fundus(pi.xy * 1.12), uPup);
      } else {                                            // the sclera, wet and faintly veined
        float ts = sph(org, d, vec3(0.0, 0.0, ZSC), RSC, false);
        vec3 p = org + max(ts, 0.0) * d, n = normalize(p - vec3(0.0, 0.0, ZSC));
        float vein = smoothstep(0.78, 0.9, vn(p.xy * 2.2 + 3.0)) * smoothstep(5.8, 10.0, length(p.xy));
        vec3 alb = mix(vec3(0.62, 0.57, 0.53), vec3(0.55, 0.22, 0.18), vein * 0.5);
        alb *= 0.75 + 0.25 * smoothstep(13.0, 6.0, length(p.xy));       // shadowed toward the corners
        vec3 rs = reflect(d, n); float am = acos(clamp(dot(rs, uMoon), -1.0, 1.0)), sg = max(0.0048, 2.0 * uS / RSC * 0.7);
        vec3 em = vec3(1.0, 0.97, 0.92) * 2200.0 * 0.03 * (0.0048 / sg) * (0.0048 / sg) * exp(-am * am / (sg * sg));
        col = tone(lit(alb, max(dot(n, uMoon), 0.0) * 0.8 + 0.08, em) + torch(alb, n));
      }
    }
  }
  col = mix(col, inside, uIn);
  o = vec4(col * uA, 1.0);
}`;
let progEye = null, progCone = null, progNeu = null;
async function loadEye() {
  const E = await loadJSON(M.eye.file);
  const [iris, fun] = await Promise.all([loadTex(E.iris, { wrapS: true }), loadTex(E.fundus)]);
  progEye = progEye || program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, EYE_FS,
    ['uRT', 'uC', 'uS', 'uRes', 'uA', 'uKey', 'uIn', 'uPup', 'uPupil', 'uFHalf', 'uIris', 'uFundus', 'uMoon', 'uUp', 'uStar', 'uStarC', 'uNS', 'uTorchE', 'uTorchLux', 'uTorchAng']);
  const Me = M.links[6].M, up = [Me[2], Me[5], Me[8]];
  const st = E.stars.slice(0, 40), S4 = new Float32Array(160), SC = new Float32Array(120);
  st.forEach((s, i) => { S4.set([s.p[0], s.p[1], Math.pow(10, -0.4 * (s.m - 1.0)) * 0.9, 0], i * 4); SC.set(s.c, i * 3); });
  // the red torch, seen from the eye: direction in the eye's frame, illuminance, angular size of its lens
  const P = D.iisc && D.iisc.person ? D.iisc.person : await loadJSON(M.iisc.person), L = M.links[6];
  const tv = sub3(P.torch, L.door), td = len3(tv), te = norm3([L.M[0] * tv[0] + L.M[1] * tv[1] + L.M[2] * tv[2], L.M[3] * tv[0] + L.M[4] * tv[1] + L.M[5] * tv[2], L.M[6] * tv[0] + L.M[7] * tv[1] + L.M[8] * tv[2]]);
  const beam = Math.pow(Math.max(0, -(P.torchAx[0] * tv[0] + P.torchAx[1] * tv[1] + P.torchAx[2] * tv[2]) / td), 2);
  D.eye = { E, iris, fun, up, S4, SC, n: st.length, torchE: te, torchLux: P.torchCd * Math.max(beam, 0.3) / (td * td) * 3.0, torchAng: 0.016 / td };
  draw();
}
function drawEye(v, a) {
  const Y = D.eye; if (!Y || a <= 0.002) return;
  const pr = progEye; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uRT, true, tr3(v.R)); gl.uniform3f(pr.u.uC, ...v.c); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uKey, 0.05);
  gl.uniform3f(pr.u.uTorchE, ...Y.torchE); gl.uniform1f(pr.u.uTorchLux, Y.torchLux * 0.3); gl.uniform1f(pr.u.uTorchAng, Y.torchAng);
  gl.uniform1f(pr.u.uIn, eyeIn); gl.uniform1f(pr.u.uPup, smooth(13.0, 7.0, v.w));
  gl.uniform1f(pr.u.uPupil, Y.E.pupil / 2); gl.uniform1f(pr.u.uFHalf, Y.E.half);
  gl.uniform3f(pr.u.uMoon, ...Y.E.moonEye); gl.uniform3f(pr.u.uUp, ...Y.up);
  gl.uniform4fv(pr.u.uStar, Y.S4); gl.uniform3fv(pr.u.uStarC, Y.SC); gl.uniform1i(pr.u.uNS, Y.n);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, Y.iris); gl.uniform1i(pr.u.uIris, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, Y.fun); gl.uniform1i(pr.u.uFundus, 1);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.activeTexture(gl.TEXTURE0);
}
// World 11 (the fovea) and World 12 (its neurons), in micrometres from the foveola
async function loadCell() {
  const C = await loadJSON(M.cell.file);
  const rb = b64bytes(C.rec), n = C.n, dv = new DataView(rb.buffer), R = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) R.set([dv.getInt16(i * 8, true) * C.pack, dv.getInt16(i * 8 + 2, true) * C.pack, rb[i * 8 + 4] * 0.05, rb[i * 8 + 5], rb[i * 8 + 6] / 255], i * 5);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, R, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 20, 8); gl.vertexAttribDivisor(1, 1);
  gl.bindVertexArray(null);
  progCone = progCone || program(CAM + `
layout(location=0) in vec2 aP; layout(location=1) in vec3 aI; uniform float uPx; out vec2 vQ; out vec3 vCol; out float vLit;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float r = 0.5 * aI.x / uS, rr = max(r, 0.6 * uPx);
  float t = aI.y; vCol = t < 0.5 ? vec3(0.62, 0.64, 0.70) : (t < 1.5 ? vec3(1.0, 0.55, 0.42) : (t < 2.5 ? vec3(0.55, 0.92, 0.52) : vec3(0.48, 0.60, 1.0)));
  float s = length(aP) / 7.0; vLit = exp(-0.5 * s * s) + 0.06 * exp(-length(aP) / 30.0);      // Saturn's image: the eye's PSF, FWHM ~14 um, and a faint halo
  vCol *= aI.z * (t < 0.5 ? 0.55 : 1.0) * min(1.0, r / (0.6 * uPx)) * min(1.0, r / (0.6 * uPx));
  vQ = q * rr / max(r, 1e-6);
  gl_Position = clipOf(toView(vec3(aP, 0.0)).xy / uS + q * rr);
}`, `#version 300 es
precision highp float; in vec2 vQ; in vec3 vCol; in float vLit; uniform float uA; out vec4 o;
void main(){ float r2 = dot(vQ, vQ); if (r2 > 2.2) discard; vec3 c = mix(vCol, vec3(1.0, 0.9, 0.72) * length(vCol), min(vLit * 0.8, 0.8)); o = vec4(c * (exp(-r2 * 2.2) * 0.55) * (1.0 + 7.0 * vLit) * uA, 1.0); }`, [...CAMU, 'uPx', 'uA']);
  D.cell = { C, vao, n };
  draw();
}
function drawCell(v, a) {
  const C = D.cell; if (!C || a <= 0.002) return;
  // the fundus photograph behind, while the cells are still too small to see
  const Y = D.eye, kf = smooth(500, 1400, v.w);
  if (Y && kf > 0.01) { const h = Y.E.half * 1000; quad3(v, Y.fun, [0, 0, 0], [h, 0, 0], [0, h, 0], a * kf * 0.9); }
  // photoreceptors (World 11): as adaptive optics shows them, tinted by type (L red, M green, S blue, rods grey), Saturn's light on the fovea
  const kc = smooth(900, 450, v.w);
  if (kc > 0.01) {
    const pr = progCone; gl.useProgram(pr.p); setCam(pr, v); gl.uniform1f(pr.u.uPx, dpr); gl.uniform1f(pr.u.uA, a * kc);
    gl.bindVertexArray(C.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.n); gl.bindVertexArray(null);
  }
}
// ======================= World 12: neurons of the primary visual cortex =======================
// A block of human V1 at the occipital pole, 6 mm along the surface, 2.1 mm deep, 0.3 mm thick, in micrometres.
// The cells are real reconstructions of human neurons and astrocytes (NeuroMorpho.Org), drawn as a fluorescent fill
// would show them: brightness grows with the thickness of the process, spines and boutons appear when you are close,
// a nuclear stain (one optical section) shows the layers. The fill is shown with World 1's colour scale.
let progSeg = null, progSoma = null, progNuc = null, progCtxOut = null, ctxFB = null;
async function loadCtx() {
  const X = await loadJSON(M.ctx.file);
  const buf = (await loadPacked(X.bin)).buffer;
  const sub = k => buf.slice(X.idx[k][0], X.idx[k][0] + X.idx[k][1]);
  const mk = ab => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, ab, gl.STATIC_DRAW); return b; };
  const N = X.nCells, tb = sub('tab');
  const tabF = new Float32Array(tb, 0, N * 3), tabU = new Uint32Array(tb, N * 12, N * 4);
  // the lighter level for wide views: every third traced point (and every end) of each branch
  const fineB = new Uint8Array(sub('fine')), coarseB = new Uint8Array(fineB.length); let o = 0;
  for (let c = 0; c < N; c++) {
    const a = tabU[c * 4], b = tabU[c * 4 + 1], c0 = o >> 3; let run = a;
    for (let i = a; i < b; i++) {
      const last = (fineB[i * 8 + 7] & 128) === 0;
      if ((i - run) % 3 === 0 || last) { coarseB.set(fineB.subarray(i * 8, i * 8 + 8), o); coarseB[o + 7] = last ? (fineB[i * 8 + 7] & 127) : (fineB[i * 8 + 7] | 128); o += 8; }
      if (last) run = i + 1;
    }
    tabU[c * 4 + 2] = c0; tabU[c * 4 + 3] = o >> 3;
  }
  const C = { X, N, tabF, tabU, fine: mk(fineB), coarse: mk(coarseB.subarray(0, o)), soma: mk(sub('soma')), nuc: mk(sub('nuc')), nucb: mk(sub('nucb')),
              vaoSeg: gl.createVertexArray(), vaoSoma: gl.createVertexArray(), vaoNuc: gl.createVertexArray() };
  // somata and nuclei: fixed attribute layouts
  gl.bindVertexArray(C.vaoSoma); gl.bindBuffer(gl.ARRAY_BUFFER, C.soma);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, 6); gl.vertexAttribDivisor(1, 1);
  gl.bindVertexArray(C.vaoNuc); gl.bindBuffer(gl.ARRAY_BUFFER, C.nuc);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, 6); gl.vertexAttribDivisor(1, 1);
  gl.bindBuffer(gl.ARRAY_BUFFER, C.nucb); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, true, 1, 0); gl.vertexAttribDivisor(2, 1);
  gl.bindVertexArray(null);
  const HDR = `#version 300 es
precision highp float;
uniform mat3 uR; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uXH, uRc, uTop;
float edgeFade(vec3 p) { return smoothstep(uXH + 60.0, uXH - 900.0, abs(p.x)) * smoothstep(-2650.0 + uTop, -1500.0 + uTop, p.y + p.x * p.x / (2.0 * uRc)); }
`;
  // neurites: one quad per segment between consecutive points; caps only at the far end so joints are not counted twice
  progSeg = progSeg || program(HDR + `
layout(location=0) in vec3 aP0; layout(location=1) in vec2 aF0; layout(location=2) in vec3 aP1; layout(location=3) in vec2 aF1;
uniform float uExtra, uMinPx;
out vec2 vUV; out float vL, vR0, vR1, vB, vTy, vSp, vSeed, vAtt; out vec3 vW0, vW1;
void main(){
  float fl = aF0.y;
  if (fl < 128.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec3 p0 = aP0 * 0.1, p1 = aP1 * 0.1;
  vec3 a = uR * (p0 - uC), b = uR * (p1 - uC);
  vec2 d = b.xy - a.xy; float L = length(d); vec2 t = L > 1e-4 ? d / L : vec2(1.0, 0.0), n = vec2(-t.y, t.x);
  float r0 = aF0.x / 20.0, r1 = aF1.x / 20.0, rm = max(r0, r1);
  float ty = floor(mod(fl, 128.0) / 16.0), sp = mod(floor(fl / 8.0), 2.0);
  float hw = max(rm + (sp > 0.5 || ty < 0.5 ? uExtra : 0.0), uMinPx * uS) + 1.5 * uS;
  int c = gl_VertexID;
  float along = (c & 1) == 0 ? 0.0 : L + hw, across = (c & 2) == 0 ? -hw : hw;
  vec2 q = a.xy + t * along + n * across;
  vUV = vec2(along, across); vL = L; vR0 = r0; vR1 = r1;
  vB = (0.45 + 0.55 * mod(fl, 8.0) / 7.0) * edgeFade(p0);
  vTy = ty; vSp = sp; vSeed = fract(sin(dot(p0, vec3(12.9898, 78.233, 37.719))) * 43758.5453); vW0 = p0; vW1 = p1;
  vAtt = clamp(exp((0.5 * (a.z + b.z) - 160.0) / 420.0), 0.3, 1.0);
  gl_Position = vec4(q / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vUV; in float vL, vR0, vR1, vB, vTy, vSp, vSeed, vAtt; in vec3 vW0, vW1; uniform float uS, uSpine, uGain; out vec4 o;
float h1(float x) { return fract(sin(x * 91.3458 + vSeed * 47.453) * 43758.5453); }
float h3(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vnoise(vec3 p) {            // smooth value noise in the tissue's own coordinates: continuous across segments
  vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(h3(i), h3(i + vec3(1, 0, 0)), f.x), mix(h3(i + vec3(0, 1, 0)), h3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(h3(i + vec3(0, 0, 1)), h3(i + vec3(1, 0, 1)), f.x), mix(h3(i + vec3(0, 1, 1)), h3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float tube(float d, float r, float px) {          // projected thickness of a tube at distance d from its axis, softened by the optics
  float psf = max(0.9 * px, 0.36);                 // the microscope's blur (~0.18 um sigma) or a pixel, whichever is larger
  float rr = max(r, 0.5 * px), cover = pow(min(1.0, r / rr), 0.7);
  float e = max(rr * rr - d * d, 0.0);
  return (2.0 * sqrt(e) + 0.6 * psf * exp(-d * d / (psf * psf))) * cover * smoothstep(rr + psf, rr - 0.5 * psf, d);
}
void main(){
  float u = vUV.x, v = vUV.y, L = vL, px = uS;
  float tt = clamp(u / max(L, 1e-4), 0.0, 1.0), r = mix(vR0, vR1, tt);
  float du = max(u - L, 0.0), d = length(vec2(du, v));
  vec3 wp = mix(vW0, vW1, tt);
  float I = tube(d, r, px) * (0.84 + 0.32 * vnoise(wp / 2.6));      // fills are never perfectly even
  if (vSp > 0.5 && uSpine > 0.0 && L > 0.0) {              // dendritic spines, ~1 per um: mostly short, some thin with small heads
    float rho = 0.9, k0 = floor(u * rho);
    for (int j = -1; j <= 1; j++) {
      float k = k0 + float(j), h = h1(k), h2 = h1(k + 17.3), h3 = h1(k + 41.7), h4 = h1(k + 7.1);
      float us = (k + h) / rho; if (us < 0.0 || us > L) continue;
      float side = h2 < 0.5 ? -1.0 : 1.0, proj = abs(sin(h3 * 6.2832));
      float len = (0.35 + 1.5 * h4 * h4 * h4) * proj, rs = mix(vR0, vR1, us / L);     // lengths ~0.4-1.9 um (mean ~1.4 before projection)
      vec2 base = vec2(us, side * rs * 0.8), tip = vec2(us + (h - 0.5) * 0.7 * len, side * (rs + len));
      vec2 pa = vec2(u, v) - base, ba = tip - base; float hh = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-4), 0.0, 1.0);
      float dn = length(pa - ba * hh), hr = 0.16 + 0.2 * h3 * h3;
      I += uSpine * (0.8 * tube(dn, 0.08, px) + 0.85 * tube(length(vec2(u, v) - tip), hr, px));
    }
  }
  if (vTy < 0.5 && uSpine > 0.0 && L > 0.0) {             // boutons along axons, every ~5 um
    float rho = 0.2, k0 = floor(u * rho);
    for (int j = -1; j <= 1; j++) {
      float k = k0 + float(j), us = (k + h1(k + 3.3)) / rho; if (us < 0.0 || us > L) continue;
      I += uSpine * 0.7 * tube(length(vec2(u - us, v)), 0.25 + 0.2 * h1(k + 9.1), px);
    }
  }
  float typeGain = vTy < 0.5 ? 0.55 : (vTy > 2.5 && vTy < 3.5 ? 0.8 : 1.0);
  o = vec4(I * vB * vAtt * typeGain * uGain, 0.0, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uExtra', 'uMinPx', 'uSpine', 'uGain']);
  progSoma = progSoma || program(HDR + `
layout(location=0) in vec3 aP; layout(location=1) in vec2 aF; out vec2 vQ; out float vR, vB, vAtt, vKind; out vec2 vUp;
void main(){
  vec3 p = aP * 0.1, a = uR * (p - uC);
  float R = aF.x / 5.0 * 0.85, kind = floor(aF.y / 16.0); vR = R; vKind = kind;
  vec2 up = (uR * vec3(0.0, 1.0, 0.0)).xy; vUp = length(up) > 1e-3 ? normalize(up) : vec2(0.0, 1.0);
  vB = (0.45 + 0.55 * mod(aF.y, 16.0) / 7.0) * (kind > 2.5 ? 0.6 : 1.0) * edgeFade(p);
  vAtt = clamp(exp((a.z - 160.0) / 420.0), 0.3, 1.0);
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float hw = max(R * 1.6, 0.8 * uS) + 1.5 * uS; vQ = q * hw;
  gl_Position = vec4((a.xy + q * hw) / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vQ; in float vR, vB, vAtt, vKind; in vec2 vUp; uniform float uS, uGain; out vec4 o;
void main(){
  vec2 q = vQ;
  if (vKind < 0.5) { float y = dot(q, vUp), x = dot(q, vec2(-vUp.y, vUp.x));        // a pyramid's body narrows into its apical trunk
    y = y > 0.0 ? y * 0.62 : y * 1.08; x *= 1.0 + 0.55 * clamp(dot(vQ, vUp) / max(vR, 1e-3), 0.0, 1.4); q = vec2(x, y); }
  float d = length(q), psf = max(0.9 * uS, 0.36), rr = max(vR, 0.5 * uS), e = max(rr * rr - d * d, 0.0);
  float ch = 2.0 * sqrt(e), I = 7.0 * (1.0 - exp(-ch / 7.0)) * pow(min(1.0, vR / rr), 0.7) * smoothstep(rr + psf, rr - 0.5 * psf, d);
  float dn = length(vQ - vec2(0.0, -0.08 * vR)) / (0.52 * vR);
  I *= 1.0 - 0.22 * smoothstep(1.15, 0.75, dn) * smoothstep(1.5, 0.6, uS);
  o = vec4(I * vB * vAtt * uGain, 0.0, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uGain']);
  progNuc = progNuc || program(HDR + `
layout(location=0) in vec3 aP; layout(location=1) in vec2 aF; layout(location=2) in float aB; out vec2 vQ; out float vB, vSeed; out vec2 vAx;
void main(){
  vec3 p = aP * 0.1, a = uR * (p - uC);
  float s = aF.x / 10.0, el = floor(aF.y / 16.0) / 15.0 * 0.5, an = mod(aF.y, 16.0) / 15.0 * 3.14159;
  vAx = vec2(0.5 * s * (1.0 + el), 0.5 * s * (1.0 - el));
  vec2 ex = (uR * vec3(cos(an), sin(an), 0.0)).xy, ey = vec2(-ex.y, ex.x);
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float hw = max(vAx.x, 0.8 * uS) + 1.5 * uS;
  vQ = q * hw; vB = aB * 1.3 * edgeFade(p); vSeed = fract(sin(dot(p, vec3(12.98, 78.23, 37.71))) * 43758.5);
  vec2 off = ex * vQ.x + ey * vQ.y;
  gl_Position = vec4((a.xy + off) / uS / (0.5 * uRes), 0.0, 1.0);
}`, `#version 300 es
precision highp float;
in vec2 vQ; in float vB, vSeed; in vec2 vAx; uniform float uS, uGain; out vec4 o;
float hs(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1)) + vSeed * 91.7) * 43758.5); }
void main(){
  vec2 ax = max(vAx, vec2(0.5 * uS));
  float rho = length(vQ / ax);
  float I = sqrt(max(1.0 - rho * rho, 0.0)) * smoothstep(1.0 + 1.2 * uS / ax.x, 1.0 - 0.3 * uS / ax.x, rho);
  vec2 g = floor(vQ / 0.9); float chrom = 0.75 + 0.5 * hs(g) * smoothstep(0.6, 0.25, uS);   // chromatin clumps when you are close
  o = vec4(0.0, I * vB * chrom * uGain, 0.0, 1.0);
}`, ['uR', 'uC', 'uS', 'uRes', 'uXH', 'uRc', 'uTop', 'uGain']);
  progCtxOut = progCtxOut || program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, `#version 300 es
precision highp float;
uniform sampler2D uTex, uLut; uniform float uA, uKn, uKd, uDapi; uniform vec2 uRes; out vec4 o;
float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
void main(){
  vec4 t = texture(uTex, gl_FragCoord.xy / uRes);
  float n = 1.0 - exp(-t.r * uKn), dp = 1.0 - exp(-t.g * uKd);
  n = clamp(n + (hash(gl_FragCoord.xy) - 0.5) * 0.012, 0.0, 1.0);
  vec3 c = n > 0.004 ? texture(uLut, vec2(pow(n, 0.85) * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb * smoothstep(0.0, 0.05, n) : vec3(0.0);
  c += vec3(0.16, 0.34, 0.95) * dp * uDapi * (1.0 - 0.6 * n);
  o = vec4(c * uA, 1.0);
}`, ['uTex', 'uLut', 'uA', 'uKn', 'uKd', 'uDapi', 'uRes']);
  ctxFB = ctxFB || { fb: gl.createFramebuffer(), tex: gl.createTexture(), w: 0, h: 0, fmt: gl.getExtension('EXT_color_buffer_float') ? 'f16' : 'u8' };
  D.ctx = C;
  draw();
}
function ctxTarget() {
  const F = ctxFB, w = canvas.width, h = canvas.height;
  if (F.w !== w || F.h !== h) {
    gl.bindTexture(gl.TEXTURE_2D, F.tex);
    if (F.fmt === 'f16') gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, F.tex, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE && F.fmt === 'f16') { F.fmt = 'u8'; F.w = 0; gl.bindFramebuffer(gl.FRAMEBUFFER, null); return ctxTarget(); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); F.w = w; F.h = h;
  }
  return F;
}
function ctxUniforms(pr, v) {
  gl.uniformMatrix3fv(pr.u.uR, true, v.R); gl.uniform3f(pr.u.uC, v.c[0], v.c[1], v.c[2]);
  gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uXH, D.ctx.X.xh); gl.uniform1f(pr.u.uRc, D.ctx.X.rcurv); gl.uniform1f(pr.u.uTop, D.ctx.X.doorDepth);
}
function ctxRange(v, fine) {      // the cells whose somata lie near what is on screen (they are stored in order of x)
  const C = D.ctx, B = tr3(v.R), hw = 0.5 * v.w, hh = 0.5 * v.w * H / W;
  let xa = 1e9, xb = -1e9;
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) for (const dz of [-400, 400]) {
    const p = add3(v.c, mul3(B, [sx * hw, sy * hh, dz])); xa = Math.min(xa, p[0]); xb = Math.max(xb, p[0]);
  }
  xa -= 1100; xb += 1100;
  let i0 = 0, i1 = C.N - 1;
  { let lo = 0, hi = C.N; while (lo < hi) { const m = (lo + hi) >> 1; if (C.tabF[m * 3] < xa) lo = m + 1; else hi = m; } i0 = Math.min(lo, C.N - 1); }
  { let lo = 0, hi = C.N; while (lo < hi) { const m = (lo + hi) >> 1; if (C.tabF[m * 3] <= xb) lo = m + 1; else hi = m; } i1 = Math.max(lo - 1, i0); }
  const k = fine ? 0 : 2;
  return [C.tabU[i0 * 4 + k], C.tabU[i1 * 4 + k + 1]];
}
function drawCtx(v, a) {
  const C = D.ctx; if (!C || a <= 0.002) return;
  const F = ctxTarget(), umpx = v.s / dpr;          // micrometres per device pixel
  gl.bindFramebuffer(gl.FRAMEBUFFER, F.fb); gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendEquation(gl.MAX);
  const gain = F.fmt === 'f16' ? 1.0 : 0.25;
  // the nuclear stain
  let pr = progNuc; gl.useProgram(pr.p); ctxUniforms(pr, v); gl.uniform1f(pr.u.uGain, gain * 1.0);
  gl.bindVertexArray(C.vaoNuc); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.X.nNuc);
  // neurites: the full tracing when close, a lighter one when far
  const fine = umpx < 0.9, [p0, p1] = ctxRange(v, fine), n = Math.max(0, p1 - p0 - 1);
  const spine = smooth(0.42, 0.16, umpx);
  pr = progSeg; gl.useProgram(pr.p); ctxUniforms(pr, v);
  gl.uniform1f(pr.u.uExtra, spine > 0 ? 2.7 : 0.0); gl.uniform1f(pr.u.uMinPx, 0.55); gl.uniform1f(pr.u.uSpine, spine); gl.uniform1f(pr.u.uGain, gain);
  gl.bindVertexArray(C.vaoSeg); gl.bindBuffer(gl.ARRAY_BUFFER, fine ? C.fine : C.coarse);
  const o = p0 * 8;
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, o); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.UNSIGNED_BYTE, false, 8, o + 6); gl.vertexAttribDivisor(1, 1);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.SHORT, false, 8, o + 8); gl.vertexAttribDivisor(2, 1);
  gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.UNSIGNED_BYTE, false, 8, o + 14); gl.vertexAttribDivisor(3, 1);
  if (n > 0) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  // somata
  pr = progSoma; gl.useProgram(pr.p); ctxUniforms(pr, v); gl.uniform1f(pr.u.uGain, gain);
  gl.bindVertexArray(C.vaoSoma); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.N);
  gl.bindVertexArray(null); gl.blendEquation(gl.FUNC_ADD);
  // to the screen, in World 1's colours (the fill) with the nuclei in blue
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height);
  pr = progCtxOut; gl.useProgram(pr.p);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, F.tex); gl.uniform1i(pr.u.uTex, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.uniform1i(pr.u.uLut, 1);
  const kn = (F.fmt === 'f16' ? 1.0 : 4.0) * 0.36 * (1 + 0.5 * smooth(0.8, 4, umpx)) * (umpx < 0.3 ? Math.pow(0.3 / umpx, 0.3) : 1), kd = (F.fmt === 'f16' ? 1.0 : 4.0) * 0.9;
  gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uKn, kn); gl.uniform1f(pr.u.uKd, kd);
  gl.uniform1f(pr.u.uDapi, 0.42 * (1 - 0.75 * smooth(420, 200, v.w)));
  gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.activeTexture(gl.TEXTURE0);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
}
const LAYNAME = { '1': ['Layer 1', 'dendritic tufts, few cells'], '2': ['Layer 2', ''], '3': ['Layer 3', 'pyramidal neurons'], '4A': ['4A', ''],
  '4B': ['4B', 'the stria of Gennari'], '4Ca': ['4Cα', 'input from the magnocellular LGN'], '4Cb': ['4Cβ', 'input from the parvocellular LGN'],
  '5': ['Layer 5', 'Meynert cells at its base'], '6': ['Layer 6', 'feedback to the thalamus'] };
function labelsCtx(v, a, add) {
  const C = D.ctx; if (!C || a < 0.3) return;
  const X = C.X, w = v.w, B = tr3(v.R), yOf = (dep, x) => X.doorDepth - dep - x * x / (2 * X.rcurv);
  if (w > 520 && w < 9000) {                         // the layers, named along the left edge
    const left = add3(v.c, mul3(B, [0.5 * w - 0.25 * w, 0, 0]))[0];
    for (const [k, d0, d1] of X.layers) {
      const nm = LAYNAME[k]; if ((d1 - d0) / w * W < 15) continue;
      add(S_CTX, [left, yOf(0.5 * (d0 + d1), left), 0], nm[0], w < 3200 ? nm[1] : '', 5, k.startsWith('4C') ? 'warm' : '');
    }
    add(S_CTX, [left, yOf(X.thick + 160, left), 0], 'White matter', 'axons to and from the thalamus', 4, '');
    if (w < 7000) add(S_CTX, [0, yOf(-60, 0), 0], 'Pia', 'the surface of the brain', 4, '');
  }
  const d4c = 0.5 * (X.layers[5][1] + X.layers[6][2]);
  if (w > 700 && w < 9000) add(S_CTX, [0, yOf(d4c, 0) - 10, 0], 'Saturn’s image arrives here', `14 µm of retina → ${fmt(14 * M.ctx.mag / 1000, 1)} mm of cortex`, 9, 'warm', 0, T(S_CTX, [0, yOf(d4c, 0), 0], 900));
  if (w < 2600 && w > 60) for (const lb of X.labels) {
    const t = { v1pyr: ['Pyramidal neuron, human V1', 'Allen Institute: traced from a living-tissue slice'], rosehip: ['Rosehip cell', 'a human interneuron of layer 1 (Boldog et al. 2018)'],
                meynert: ['Meynert cell', 'a giant pyramid of the visual cortex'], astro: ['Astrocyte, human V1', 'GFAP and vimentin stain (Mechawar lab)'],
                stel: ['Spiny cell of layer 4C', 'receives the thalamus’s input'] }[lb.kind];
    if (t) add(S_CTX, lb.p, t[0], w < 1400 ? t[1] : '', 6, '', 0, T(S_CTX, lb.p, lb.kind === 'astro' ? 160 : 420));
  }
}

function labelsEye(v, a, add) {
  const Y = D.eye; if (!Y || a < 0.3) return;
  const w = v.w;
  if (!eyeInside) {
    if (w < 90) add(S_EYE, [0, -1.2, 0], 'Pupil', `${Y.E.pupil} mm open in the dark`, 8, '', 0, T(S_EYE, [0, 0, -23.92], 7));
    if (w < 60) add(S_EYE, [-4.6, 2.6, -3.0], 'Iris', 'very dark brown', 5, '');
    if (w < 60) add(S_EYE, [5.2, -6.3, -2.4], 'Cornea', '7.7 mm radius of curvature', 4, '');
    const m = Y.E.moonEye, nr = norm3([m[0], m[1], m[2] + 1]);
    if (w < 40) add(S_EYE, [nr[0] * 7.72, nr[1] * 7.72, 0], 'The Moon, reflected', 'in the tear film', 7, 'warm');
    return;
  }
  // inside: the fundus; the sky's image on it (inverted)
  const z = -23.92;
  add(S_EYE, [Y.E.disc[0], Y.E.disc[1] + 1.1, z], 'Optic disc', 'the blind spot', 7, '', 0, T(S_EYE, [Y.E.disc[0], Y.E.disc[1], z + 0.83], 4));
  if (w > 2.2) add(S_EYE, [0, 0, z], 'Fovea', 'Saturn’s image falls here', 9, 'warm', 0, T(S_CELL, [0, 0, 0], 70));
  for (const s of Y.E.stars) if (s.n && s.n !== 'Saturn' && w > 3) add(S_EYE, [s.p[0], s.p[1], z], s.n, 'its image', 4, '');
}
function labelsCell(v, a, add) {
  const C = D.cell; if (!C || a < 0.3) return;
  const w = v.w;
  if (w < 900 && w > 18) add(S_CELL, [0, 0, 0], 'Saturn’s light', 'on about 30 cones', 9, 'warm');
  if (w < 400 && w > 40) add(S_CELL, [0, -95, 0], 'Foveola', '199,000 cones per mm², no rods', 5, '');
  if (w < 900 && w > 60) add(S_CELL, [215, 150, 0], 'Rods begin', 'outside the rod-free zone, 0.35 mm across', 4, '');
}

// ======================= labels, title plate, scale =======================
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const fmt = (x, d = 0) => x.toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d });
function sup(n) { const m = { '-': '⁻', '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹' }; return String(n).split('').map(c => m[c] || c).join(''); }
function sci(x, d = 1) { const e = Math.floor(Math.log10(x)); return `${(x / Math.pow(10, e)).toFixed(d)} × 10${sup(e)}`; }
function lightText(m) {
  const ly = m / 9.4607e15;
  if (ly >= 1e9) return `${fmt(ly / 1e9, ly < 1e10 ? 2 : 1)} billion light-years`;
  if (ly >= 1e6) return `${fmt(ly / 1e6, ly < 1e7 ? 1 : 0)} million light-years`;
  if (ly >= 1e3) return `${fmt(ly / 1e3, ly < 1e4 ? 1 : 0)} thousand light-years`;
  if (ly >= 1) return `${fmt(ly, ly < 10 ? 1 : 0)} light-years`;
  const s = m / 299792458;
  if (s >= 86400) return `${fmt(s / 86400, 1)} light-days`;
  if (s >= 3600) return `${fmt(s / 3600, 1)} light-hours`;
  if (s >= 60) return `${fmt(s / 60, 1)} light-minutes`;
  return `${fmt(s, s < 10 ? 2 : 1)} light-seconds`;
}
function unitText(i, w) {
  if (i === S_WEB) return `${fmt(w * 1.4837, 0)} Mpc`;
  if (i === S_LAN) return `${fmt(w, w < 10 ? 1 : 0)} Mpc`;
  if (i === S_GAL) return w >= 1000 ? `${fmt(w / 1000, w < 10000 ? 2 : 1)} Mpc` : `${fmt(w, w < 10 ? 1 : 0)} kpc`;
  if (i === S_SN) return w >= 1 ? `${fmt(w, w < 10 ? 1 : 0)} pc` : `${fmt(w * 206264.8, 0)} AU`;
  if (i === S_EARTH) return w >= 1 ? `${fmt(w, w < 10 ? 1 : 0)} km` : `${fmt(w * 1000, 0)} m`;
  if (i === S_IISC) return w >= 1000 ? `${fmt(w / 1000, 2)} km` : (w >= 1 ? `${fmt(w, w < 10 ? 1 : 0)} m` : `${fmt(w * 100, w < 0.1 ? 1 : 0)} cm`);
  if (i === S_EYE) return w >= 10 ? `${fmt(w / 10, 1)} cm` : `${fmt(w, w < 1 ? 2 : 1)} mm`;
  if (i === S_CELL || i === S_CTX) return w >= 1000 ? `${fmt(w / 1000, 2)} mm` : `${fmt(w, w < 10 ? 1 : 0)} µm`;
  if (i === S_WEB2) return `${fmt(w * 1.4837, 0)} Mpc`;
  return w >= 1 ? `${fmt(w, w < 10 ? 2 : 0)} AU` : `${fmt(w * 149597870.7, 0)} km`;
}
const web2View = v => Object.assign({}, v, { c: add3(v.c, WEB2OFF) });     // space 9 is World 1's box, shifted
// the eye: outside it (World 10) or inside, looking at the fundus (World 11). You go in by zooming through the pupil, or by
// flying to a place inside; you come out when the whole eye would fit on the screen. The change is a short cross-fade.
let eyeInside = false, eyeIn = 0, eyeT = 0;
function eyeState() {
  if (cam.s > S_EYE) eyeInside = true; else if (cam.s < S_EYE) eyeInside = false;
  else if (cam.w < 5.5) eyeInside = true; else if (cam.w > 26) eyeInside = false;
  else if (pilot && (pilot.t.s > S_EYE || (pilot.t.s === S_EYE && pilot.t.p[2] < -12)) && cam.w < Math.max(pilot.t.w * 1.4, 8)) eyeInside = true;
  else if (pilot && pilot.t.s <= S_EYE && !(pilot.t.s === S_EYE && pilot.t.p[2] < -12)) eyeInside = false;
  const now = performance.now(), dt = Math.min(0.1, (now - (eyeT || now)) / 1000); eyeT = now;
  const tgt = eyeInside ? 1 : 0; eyeIn += (tgt - eyeIn) * (1 - Math.exp(-dt / 0.22));
  if (Math.abs(tgt - eyeIn) < 0.002) eyeIn = tgt; else animWant = true;
}
function mainWorld() {
  const s = cam.s, w = cam.w;
  if (s === S_WEB2) return linkBlend(S_LAST) > 0.5 ? 1 : 12;
  if (s === S_CTX) return linkBlend(S_CTX) > 0.5 ? 1 : 12;
  if (s === S_CELL) return linkBlend(S_CELL) > 0.5 ? 12 : 11;
  if (s === S_EYE) return linkBlend(S_EYE) > 0.5 || eyeInside ? 11 : 10;
  if (s === S_IISC) { if (linkBlend(S_IISC) > 0.5) return 10; const vi = viewOf(S_IISC), P = D.iisc && D.iisc.person; return w < 14 && (onScreen(vi, LK[S_IISC].door, 0.6) || (P && onScreen(vi, P.centre, 0.6))) ? 9 : 8; }
  if (s === S_WEB) return linkBlend(S_WEB) > 0.5 ? 2 : 1;
  if (s === S_LAN) return linkBlend(S_LAN) > 0.5 ? 3 : (linkBlend(S_WEB) < 0.5 ? 1 : 2);
  if (s === S_GAL) return w > 140 ? (linkBlend(S_LAN) < 0.5 ? 2 : 3) : 4;
  if (s === S_SN) return linkBlend(S_SN) > 0.5 ? 6 : 5;
  if (s === S_SS) return linkBlend(S_SS) > 0.5 ? 7 : 6;
  if (s === S_EARTH) return linkBlend(S_EARTH) > 0.5 ? 8 : 7;
  return 8;
}
function currentPlace() {     // a destination you are looking at takes the title plate; otherwise the world
  const n = mainWorld(), v = viewOf(cam.s);
  let best = null, bs = 0;
  for (const d of M.dest) {
    const dw = fitW(d.w, d.fitH);                                       // what flying there would show on this screen
    if (d.s !== cam.s || cam.w > dw * 3.2 || cam.w < dw * 0.02) continue;
    if (d.side && (d.side === 'in') !== eyeInside) continue;           // the eye: the outside, or the fundus seen through the pupil
    if (d.q) { const q = destQ(d), dq = Math.abs(q[0] * cam.qu[0] + q[1] * cam.qu[1] + q[2] * cam.qu[2] + q[3] * cam.qu[3]); if (dq < 0.97) continue; }
    const q = project(v, d.p), off = Math.hypot(q[0] - W / 2, q[1] - H / 2) / Math.min(W, H);
    if (off > 0.32) continue;
    const sc = (1 - off) * (1 - Math.abs(Math.log(cam.w / dw)) / 4);
    if (sc > bs) { bs = sc; best = d; }
  }
  if (!best && cam.s === S_SN && cam.w < 4 && D.exo) best = exoPlace(v);
  return { n, dest: best };
}
const exoCache = {};
function exoPlace(v) {          // the planet-hosting star nearest the middle of the screen, as a place with its planets listed
  let h = null, bd = 0.2 * Math.min(W, H);
  for (const e of D.exo) { if (e.d > 100) continue; const q = project(v, e.p); if (q[2] > NEAR * v.w) continue; const d = Math.hypot(q[0] - W / 2, q[1] - H / 2); if (d < bd) { bd = d; h = e; } }
  if (!h) return null;
  if (!exoCache[h.name]) {
    const pl = h.pl.map(p => `${p.n}${p.P ? ` ${p.P < 2 ? fmt(p.P * 24, 0) + ' h' : p.P < 1000 ? fmt(p.P, p.P < 10 ? 1 : 0) + ' d' : fmt(p.P / 365.25, 1) + ' yr'}` : ''}${p.R ? `, ${fmt(p.R, 1)} R⊕` : (p.M ? `, ${fmt(p.M, p.M < 10 ? 1 : 0)} M⊕` : '')}`);
    const yrs = [...new Set(h.pl.map(p => p.yr).filter(Boolean))].sort(), how = [...new Set(h.pl.map(p => p.how).filter(Boolean))];
    exoCache[h.name] = { group: 'A star with planets', name: h.name, desc: `${fmt(h.d * 3.2616, h.d < 10 ? 1 : 0)} light-years away${h.teff ? `, ${fmt(+h.teff, 0)} K` : ''}. ${h.pl.length === 1 ? 'One planet' : `${h.pl.length} planets`} (orbital period, size): ${pl.join('; ')}. Found by ${how.join(' and ').toLowerCase()}, ${yrs.length > 1 ? yrs[0] + '–' + yrs[yrs.length - 1] : yrs[0]}. NASA Exoplanet Archive.` };
  }
  return exoCache[h.name];
}
// label buttons are pooled so a tap lands on the same element across frames
const pool = [], labelBox = $('labels');
function labelEl(i) {
  while (pool.length <= i) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'lb'; b.hidden = true;
    const r = document.createElement('div'); r.className = 'ring'; r.hidden = true;
    b.addEventListener('click', e => { e.stopPropagation(); if (b._t) { dropHint(); flyTo(b._t); } });
    labelBox.appendChild(r); labelBox.appendChild(b); pool.push({ b, r });
  }
  return pool[i];
}
const placed = [];
let resCache = null, resT = 0;
function reserved() {
  const now = performance.now();
  if (resCache && now - resT < 500) return resCache;
  resT = now;
  resCache = ['.title', '.rail', '.nav', '.tr', '.scale', '#menu:not([hidden])'].map(q => document.querySelector(q)).filter(Boolean).map(e => { const r = e.getBoundingClientRect(); return [r.left - 4, r.top - 4, r.width + 8, r.height + 8]; });
  return resCache;
}
let shownKey = '';
function overlay(views, al) {
  const v = views[cam.s];
  const um = SP[cam.s].unitM, mPerPx = v.s * um, target = 110 * mPerPx;
  const p = Math.pow(10, Math.floor(Math.log10(target))); let len = 10 * p; for (const m of [1, 2, 5, 10]) if (m * p >= target) { len = m * p; break; }
  $('sbar').style.width = (len / mPerPx).toFixed(1) + 'px';
  const near = cam.s >= S_EARTH && cam.s !== S_WEB2;
  $('stxt').textContent = near ? (len >= 1000 ? `${fmt(len / 1000)} km` : len >= 1 ? `${fmt(len)} m` : len >= 0.01 ? `${fmt(len * 100)} cm` : len >= 1e-3 ? `${fmt(len * 1000)} mm` : `${fmt(len * 1e6)} µm`) : lightText(len);
  $('stxt2').textContent = `${sci(len, 0).replace('1 × ', '')} m`;
  const ta = tiltAngle();
  $('orient').textContent = ta > 1.5 ? `view turned ${fmt(ta)}° · tap the compass to reset` : '';
  $('resetV').classList.toggle('tilted', ta > 1.5);
  const roll = Math.atan2(RV[3], RV[0]);    // how the view's up has turned, for the compass needle
  $('needle').style.transform = `rotate(${(-roll * 180 / Math.PI).toFixed(1)}deg)`;
  const wm = v.w * um;
  $('readout').innerHTML = near ? `Field of view <b>${unitText(cam.s, v.w)}</b> · 10<sup>${(Math.log10(wm)).toFixed(1)}</sup> m` : `Field of view <b>${lightText(wm)}</b> · ${unitText(cam.s, v.w)} · 10<sup>${(Math.log10(wm)).toFixed(1)}</sup> m`;
  const place = currentPlace(), key = place.n + (place.dest ? place.dest.name : '');
  if (key !== shownKey) { shownKey = key; setWorld(place.n, place.dest); }
  // labels
  placed.length = 0;
  const cands = [];
  const add = (i, P, text, sub, pri, cls = '', ring = 0, tgt = null) => {
    const q = project(views[i], P);
    let sx = q[0], sy = q[1];
    if (i === S_WEB) { const vv = views[i]; const d = sub3(P, vv.c); d[0] -= 500 * Math.round(d[0] / 500); d[1] -= 500 * Math.round(d[1] / 500); const r = mul3(vv.R, d); sx = W / 2 + r[0] / vv.s; sy = H / 2 - r[1] / vv.s; }
    if (sx < -40 || sx > W + 40 || sy < -40 || sy > H + 40) return;
    if (q[2] > NEAR * views[i].w) return;
    cands.push({ sx, sy, text, sub, pri, cls, ring, tgt });
  };
  labelsWeb(views[S_WEB], al[S_WEB], add); labelsLan(views[S_LAN], al[S_LAN], add);
  labelsGal(views[S_GAL], al[S_GAL], Math.min(1, al[S_LAN] + al[S_GAL]), add);
  labelsSN(views[S_SN], al[S_SN], add); labelsSS(views[S_SS], al[S_SS], add);
  labelsEarth(views[S_EARTH], al[S_EARTH], add); labelsIISc(views[S_IISC], al[S_IISC], add);
  labelsEye(views[S_EYE], al[S_EYE], add); labelsCell(views[S_CELL], al[S_CELL], add); labelsCtx(views[S_CTX], al[S_CTX], add);
  cands.sort((a, b) => b.pri - a.pri);
  for (const r of reserved()) placed.push(r);
  const nres = placed.length; let k = 0;
  for (const c of cands) {
    const wd = Math.max(c.text.length * (c.cls === 'big' ? 9.6 : 7), (c.sub || '').length * 6.6) + 14, ht = c.sub ? 30 : 16;
    const x0 = c.sx + 8, y0 = c.sy - ht / 2;
    if (x0 + wd > W - 8 || y0 < 0) continue;
    if (placed.some(b => x0 < b[0] + b[2] && x0 + wd > b[0] && y0 < b[1] + b[3] && y0 + ht > b[1])) continue;
    placed.push([x0, y0, wd, ht]);
    if (placed.length - nres > 28) break;
    const { b, r } = labelEl(k++);
    const html = `${esc(c.text)}${c.sub ? `<em>${esc(c.sub)}</em>` : ''}`;
    if (b._h !== html) { b.innerHTML = html; b._h = html; }
    const cls = `lb ${c.cls}${c.tgt ? ' go' : ''}${b.classList.contains('hov') ? ' hov' : ''}`; if (b.className !== cls) b.className = cls;
    b.style.transform = `translate(${x0.toFixed(1)}px, ${y0.toFixed(1)}px)`; b.style.left = '0px'; b.style.top = '0px';
    b._t = c.tgt; b.hidden = false; b.tabIndex = c.tgt ? 0 : -1;
    b.setAttribute('aria-label', c.tgt ? `Fly to ${c.text}` : c.text);
    if (c.ring) { r.hidden = false; r.style.left = c.sx.toFixed(1) + 'px'; r.style.top = c.sy.toFixed(1) + 'px'; r.style.width = r.style.height = (2 * c.ring).toFixed(1) + 'px'; } else r.hidden = true;
  }
  for (let i = k; i < pool.length; i++) { pool[i].b.hidden = true; pool[i].r.hidden = true; pool[i].b._t = null; }
}
const T = (s, p, w, extra) => Object.assign({ s, p, w }, extra || {});
const destQ = d => d.q === 'moonFromEarth' ? moonFromEarthQ() : (d.q || [0, 0, 0, 1]);
const fitW = (w, fh) => fh ? Math.min(w, fh * W / H) : w;          // a tall subject on a tall screen: fit its height instead
const homeT = n => { const wd = M.worlds[n - 1], h = wd.home; return T(h[0], [h[1], h[2], h[3]], fitW(h[4], wd.fitH), { world: n }); };
function labelsWeb(v, a, add) {
  if (a < 0.3) return;
  for (const c of M.w1.clusters.slice(0, 6)) add(S_WEB, [c[0], c[1], 0], 'Galaxy cluster', `${sci(c[3] / 0.674)} M☉`, 5 + Math.log10(c[3] / 1e15), 'warm', 0, T(S_WEB, [c[0], c[1], 0], 40));
  const d = LK[S_WEB].door;
  add(S_WEB, d, 'A neighbourhood much like ours', 'zoom here: the simulation gives way to the real sky', 9, 'warm', 12, homeT(2));
}
function labelsLan(v, a, add) {
  if (a < 0.5 || !D.lan) return;
  const w = v.w, zc = slabZ, sig = slabSigma(w);
  for (const l of D.lan.labels) {
    if (w < l.w[0] || w > l.w[1]) continue;
    const q = project(v, l.p);
    if (l.k === 'cl' && Math.abs(q[2] - zc) > 2.2 * sig) continue;
    add(S_LAN, l.p, l.t, l.s, l.pri, l.k === 'big' ? 'big' : (l.k === 'cool' ? 'cool' : ''), 0, l.k === 'big' ? null : T(S_LAN, l.p, l.k === 'cl' ? 9 : Math.max(6, l.w[0] * 1.1)));
  }
  if (w > 9) add(S_LAN, LK[S_LAN].door, 'Local Group', w > 60 ? 'you are here' : 'the Milky Way, Andromeda and their dwarfs', 11, 'warm', w > 60 ? 7 : 0, homeT(3));
  const m = D.cf4;
  if (m && FLOWS.on && w > 40 && w < 4000) {
    for (const b of m.basins) {
      const nm = b.k === 1 ? 'Laniakea’s attractor' : `${b.name} basin`;
      add(S_LAN, b.att, nm, b.k === 1 ? `where our flow lines converge · ${fmt(b.cz)} km/s` : `${b.vol} million (Mpc/h)³ · attractor at ${fmt(b.cz)} km/s`, b.k === 1 ? 8.6 : 5.5, b.k === 1 ? 'warm' : '', 0, T(S_LAN, b.att, Math.max(40, w * 0.5)));
    }
    if (w > 150) for (const r of m.rep) add(S_LAN, r.p, r.name, 'a repeller: flows stream away from it', 3.5, 'cool', 0, null);
    if (w < 700) { const e = m.lg.end, mid = [e[0] * 0.45, e[1] * 0.45, e[2] * 0.45];
      add(S_LAN, mid, 'Our flow line', `the Local Group moves at ${fmt(m.lg.speed)} km/s toward Laniakea’s attractor`, 7.5, 'warm', 0, null); }
  }
}
const ARMS = [['Perseus Arm', 135, 9.9], ['Scutum–Centaurus Arm', 60, 5.6], ['Sagittarius–Carina Arm', 60, 6.6], ['Norma Arm', 40, 4.0], ['Outer Arm', 30, 13.0], ['Local Arm', 10, 8.6]];
function armXY(beta, R) { const b = beta * Math.PI / 180; return [-R * Math.sin(b), -R * Math.cos(b), 0]; }
function labelsGal(v, a, aLV, add) {
  if (!D.gal || (a < 0.3 && aLV < 0.3)) return;
  const w = v.w;
  if (aLV >= 0.3 && w < 40000) {
    add(S_GAL, [0, 0, 0], 'Milky Way', w > 140 ? 'our galaxy' : 'Galactic centre', 10, '', 0, w > 140 ? homeT(4) : T(S_GAL, [0, 0, 0], 6));
    for (const s of D.gal.spirals.slice(1)) {
      const dd = M.dest.find(d => d.name.startsWith(s.name.split(' ')[0]));
      const ob = D.orbits3 && D.orbits3.byName[s.name];
      const mv = ob ? (ob.vr < -60 ? ` · approaching at ${fmt(-ob.vr)} km/s` : ` · moving at ${fmt(Math.hypot(...ob.v))} km/s`) : '';
      add(S_GAL, s.pos, s.name, `${fmt(s.d)} kpc away${mv}`, 9, '', 0, dd ? T(dd.s, dd.p, dd.w) : T(S_GAL, s.pos, 60));
    }
    if (w > 5000) for (const g of D.gal.groups.slice(0, 12)) add(S_GAL, g.pos, g.name, `${fmt(g.d / 1000, 1)} Mpc away`, 5, 'big', 0, T(S_GAL, g.pos, 1500));
    if (D.lan && w > 1800) for (const g of D.lan.lv) if (g[5] && g[6] * 1000 < w * 0.9) add(S_GAL, [g[0], g[1], g[2]], g[5], `${fmt(g[6], 1)} Mpc`, 4 + (g[3] - 10), '', 0, T(S_GAL, [g[0], g[1], g[2]], 120));
    if (w < 3000) {
      const named = ['LMC', 'SMC', 'Sagittarius', 'Fornax', 'Sculptor', 'Draco', 'Ursa Minor', 'Carina', 'Leo I', 'Leo II', 'NGC 205', 'M 32', 'NGC 147', 'NGC 185', 'IC 10', 'NGC 6822', 'WLM', 'IC 1613', 'Sextans', 'Crater II', 'Antlia II', 'Bootes I', 'Phoenix', 'Leo A', 'Pegasus dIrr', 'NGC 3109', 'Andromeda I', 'Andromeda II', 'Andromeda XIX'];
      const full = { LMC: 'Large Magellanic Cloud', SMC: 'Small Magellanic Cloud', 'M 32': 'M32', 'NGC 205': 'M110 (NGC 205)' };
      for (const d of D.gal.gal) {
        const pri = named.indexOf(d[5]); if (pri < 0) continue;
        const near31 = len3(sub3([d[0], d[1], d[2]], D.gal.spirals[1].pos)) < 60;
        if (!near31 && d[6] > w * 1.2) continue;
        if (near31 && w > 400) continue;
        const ob = D.orbits3 && D.orbits3.byName[d[5]];
        add(S_GAL, [d[0], d[1], d[2]], full[d[5]] || d[5], `${fmt(d[6])} kpc from the Sun${ob ? ` · ${fmt(Math.hypot(...ob.v))} km/s` : ''}`, 3 - pri * 0.05, '', 0, T(S_GAL, [d[0], d[1], d[2]], Math.max(4, d[3] * 30)));
      }
    }
  }
  if (a < 0.3) return;
  if (w > 250 && w < 2500) add(S_GAL, [0, 230, 0], 'Dark-matter halo of the Milky Way', '≈1×10¹² M☉, radius ≈ 210 kpc', 4, 'warm');
  if (w < 140) {
    add(S_GAL, LK[S_GAL].door, 'Sun', `${M.R0} kpc from the centre · the next world`, 11, 'warm', Math.max(6, Math.min(16, 0.4 / v.s)), homeT(5));
    if (w > 12) for (const [n, b, Rr] of ARMS) { const p = armXY(b, Rr); add(S_GAL, p, n, '', 2, 'big', 0, T(S_GAL, p, 9)); }
    if (w > 15 && w < 70) add(S_GAL, [1.5, 3.2, 0], 'The bar', 'half-length 5 kpc · seen edge-on, a peanut', 3, 'big', 0, T(S_GAL, [0, 0, 0], 12));
  }
}
function labelsSN(v, a, add) {
  if (a < 0.3 || !D.sn) return;
  const w = v.w;
  add(S_SN, [0, 0, 0], 'Sun', w > 30 ? 'you are here' : 'G2 V star, 1 solar luminosity', 12, 'warm', w < 0.02 ? 0 : 7, homeT(6));
  const famous = { 'Proxima Centauri': 9, 'Rigil Kentaurus': 8.5, "Barnard's Star": 7, 'Sirius': 8, 'Wolf 359': 6, 'Procyon': 6, 'Altair': 6, 'Vega': 7, 'Arcturus': 6.5, 'Capella': 6, 'Aldebaran': 6, 'Regulus': 5.5, 'Fomalhaut': 5.5, 'Pollux': 5, 'Achernar': 5, 'Spica': 5, 'Canopus': 6, 'Betelgeuse': 6.5, 'Antares': 6, 'Polaris': 5.5, 'Rigel': 6.5, 'Deneb': 6.5, 'Bellatrix': 4, 'Alnilam': 4.5, 'Mimosa': 4 };
  for (const n of D.sn.named) {
    const f = famous[n[0]]; if (!f) continue;
    const d = n[3]; if (d > w * 0.75 || d < w * 0.004) continue;
    const p = M.star3[n[0]] || [n[1], n[2], 0];
    add(S_SN, p, n[0] === 'Rigil Kentaurus' ? 'Alpha Centauri A' : n[0], `${fmt(d * 3.2616, d * 3.26 < 100 ? 1 : 0)} light-years`, f, '', 0, T(S_SN, p, Math.max(0.4, d * 0.08)));
  }
  if (w > 60) for (const c of D.sn.clusters) if (c[3] < w * 0.8) { const p = M.cl3[c[0]] || [c[1], c[2], 0]; add(S_SN, p, c[0], `${fmt(c[3])} pc`, 5.2, 'cool', 0, T(S_SN, p, 18)); }
  if (w > 40 && w < 420) add(S_SN, [0, 100, 0], 'Gaia DR3: every star within 100 pc', '301,000 stars, cleaned of spurious detections', 4, 'big');
  if (D.exo && w < 70) {
    if (w > 12) add(S_SN, [0, -0.6 * w, 0], 'Rings: stars with known planets', `${fmt(D.exo.length)} within 100 pc · NASA Exoplanet Archive`, 3.5, 'cool');
    for (const h of D.exo) {
      if (h.d > w * 0.9 || h.d < w * 0.01) continue;
      const fam = EXO_FAMOUS[h.name];
      if (!fam && w > 9) continue;
      add(S_SN, h.p, h.name, `${h.pl.length === 1 ? '1 planet' : h.pl.length + ' planets'} · ${fmt(h.d * 3.2616, h.d < 10 ? 1 : 0)} ly`, (fam || 2) + 0.5 - h.d / 200, 'cool', 0, T(S_SN, h.p, 0.35));
    }
  }
}
const EXO_FAMOUS = { 'Proxima Cen': 7, 'TRAPPIST-1': 7, 'eps Eri': 6, 'tau Cet': 6, 'Ross 128': 5, 'GJ 273': 5, "Teegarden's Star": 5, 'Wolf 1061': 4, 'GJ 581': 5, 'GJ 667 C': 5,
  'LHS 1140': 5, '55 Cnc': 6, '51 Peg': 6.5, 'HD 189733': 5, 'HD 209458': 5.5, 'GJ 1214': 5, 'K2-18': 5.5, 'LTT 1445 A': 4, 'AU Mic': 5, 'bet Pic': 6, 'HR 8799': 6, '47 UMa': 5,
  'ups And': 5, '61 Vir': 4, 'GJ 876': 5, "Barnard's star": 6, 'eps Ind A': 5, 'Fomalhaut': 4, 'GJ 436': 4, 'HD 40307': 4, 'Kepler-444': 4, 'L 98-59': 4, 'LHS 3844': 4 };
function labelsSS(v, a, add) {
  if (a < 0.3 || !D.ss || !D.ssByName) return;
  const w = v.w, J = D.ss;
  add(S_SS, [0, 0, 0], 'Sun', w > 2000 ? '' : '1.39 million km across', 12, 'warm', 0, T(S_SS, [0, 0, 0], 0.03));
  for (const p of J.planets) {
    if (w > p.a * 160 || w < p.r * KM_AU * 4) continue;
    const r = len3(p.pos);
    add(S_SS, p.pos, p.name, p.name === 'Earth' ? (w < 0.02 ? '20:00 IST, 24 Nov 2026 · Bengaluru in night' : 'you are here') : `${fmt(r, r < 10 ? 2 : 1)} AU from the Sun`, p.name === 'Earth' ? 11 : 8, p.name === 'Earth' ? 'warm' : '', 0, T(S_SS, p.pos, p.view));
  }
  for (const m of J.moons) {
    const P = D.ssByName[m.parent], rr = len3(m.rel) * KM_AU;
    if (w > rr * 30 || w < m.r * KM_AU * 4) continue;
    add(S_SS, posOf(m), m.name, m.note || `${fmt(len3(m.rel))} km from ${m.parent}`, 7 - (m.r < 500 ? 1 : 0), '', 0, T(S_SS, posOf(m), m.view));
  }
  for (const s of J.craft) {
    const p = s.parent ? add3(D.ssByName[s.parent].pos, sc3(s.rel, KM_AU)) : s.pos;
    const sc = s.parent ? len3(s.rel) * KM_AU : len3(s.pos);
    if (w > sc * 25 || w < sc * 0.05) continue;
    add(S_SS, p, s.name, s.note, 6, 'cool', 0, T(S_SS, p, Math.max(sc * 0.4, 1e-4)));
  }
  if (w > 3 && w < 40) add(S_SS, [0, 2.75, 0], 'Main asteroid belt', D.mpc ? `${fmt(D.mpcN)} asteroids and comets where they are tonight (Minor Planet Center)` : 'Kirkwood gaps at Jupiter resonances', 4, 'big');
  if (w > 60 && w < 2500) add(S_SS, [0, -44, 0], 'Kuiper belt', 'plutinos at 39.4 AU', 4, 'big');
  if (J.ceres && w > 0.4 && w < 30) add(S_SS, J.ceres, 'Ceres', 'dwarf planet, 940 km', 5, '', 0, T(S_SS, J.ceres, 0.05));
  if (D.mpc && w > 6 && w < 60) {
    const jp = D.ssByName.Jupiter.pos, rot = a => [jp[0] * Math.cos(a) - jp[1] * Math.sin(a), jp[0] * Math.sin(a) + jp[1] * Math.cos(a), 0];
    add(S_SS, rot(Math.PI / 3), 'Trojans (L4)', 'leading Jupiter by 60°', 4, 'cool', 0, T(S_SS, rot(Math.PI / 3), 3.5));
    add(S_SS, rot(-Math.PI / 3), 'Trojans (L5)', 'trailing Jupiter by 60°', 4, 'cool', 0, T(S_SS, rot(-Math.PI / 3), 3.5));
  }
  if (w > 150 && w < 4000) add(S_SS, sc3(J.heliopause_dir, J.heliopause), 'Heliopause', 'Voyager 1 crossed it at 121 AU', 5, 'cool');
  if (w > 6000) add(S_SS, [0, 30000, 0], 'Oort cloud', 'inferred from comets, never seen', 5, 'big');
}

// ======================= title plate, rail, menu, sheet =======================
function setWorld(n, dest) {
  const w = M.worlds[n - 1];
  $('eyebrow').textContent = dest ? `World ${n} · ${dest.group}` : `World ${n} of 12`;
  $('wname').textContent = dest ? dest.name : w.name;
  $('wdesc').textContent = dest ? dest.desc : w.desc;
  document.querySelectorAll('#rail button').forEach(b => {
    const on = +b.dataset.n === n; b.setAttribute('aria-current', String(on));
    if (on && b.scrollIntoView) { try { b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); } catch (e) {} }
  });
}
{
  const rail = $('rail');
  for (const w of M.worlds) {
    const b = document.createElement('button'); b.type = 'button'; b.dataset.n = w.n;
    const st = w.state === 'later' ? w.desc : '';
    b.innerHTML = `<span class="n">${String(w.n).padStart(2, '0')}</span><span class="nm">${esc(w.name)}</span>${st ? `<span class="st">${esc(st)}</span>` : ''}`;
    b.disabled = w.state !== 'ready';
    b.title = w.state === 'ready' ? w.name : `Built in ${w.desc}`;
    b.addEventListener('click', () => { closeMenu(); dropHint(); goWorld(w.n); });
    rail.appendChild(b);
  }
  const menu = $('menu'); let html = '', g = '';
  M.dest.forEach((d, i) => { if (d.group !== g) { g = d.group; html += `<h3>${esc(g)}</h3>`; } html += `<button type="button" role="menuitem" data-i="${i}">${esc(d.name)}<em>${esc(d.short || '')}</em></button>`; });
  menu.innerHTML = html;
  menu.addEventListener('click', e => { const b = e.target.closest('button[data-i]'); if (!b) return; const d = M.dest[+b.dataset.i]; closeMenu(); dropHint(); go(T(d.s, d.p, fitW(d.w, d.fitH), { q: destQ(d), side: d.side })); });
}
// world buttons and destinations: jump straight there, or fly through every world in between (a place in the
// space you are already in is always flown to: it is near)
function go(t) { if (travel === 'jump' && t.s !== cam.s) jumpTo(t); else flyTo(t); }
let jumpTok = 0;
function jumpTo(t) {
  stopAuto(); const tok = ++jumpTok; if (t.s === S_SS || t.s === S_EARTH) ssBoot(); if (t.s === S_GAL) mwBoot();
  for (const k of [t.s - 1, t.s, t.s + 1]) if (k >= 0 && k < NS) ensureOne(k);
  const veil = $('veil'); veil.classList.add('on');
  setTimeout(async () => {
    const t0 = performance.now();
    while (!done[t.s] && performance.now() - t0 < 8000) { await new Promise(r => setTimeout(r, 120)); if (tok !== jumpTok) return; }
    if (tok !== jumpTok) return;
    cam.s = t.s; cam.c = t.p.slice(); cam.w = t.w; cam.qu = (t.q || (t.world ? [0, 0, 0, 1] : cam.qu)).slice();
    eyeInside = t.s > S_EYE || (t.s === S_EYE && t.p[2] < -12);
    settle(); if (holdOn) holdN = t.world || mainWorld();
    draw(); requestAnimationFrame(() => requestAnimationFrame(() => { veil.classList.remove('on'); draw(); }));
  }, 250);
}
function setTravel(m) { travel = m; $('mJump').setAttribute('aria-pressed', String(m === 'jump')); $('mFly').setAttribute('aria-pressed', String(m === 'fly')); savePrefs(); }
function setHold(on) {
  holdOn = on; $('holdBtn').setAttribute('aria-pressed', String(on)); if (SSX.emb) SSX.emb.hold = on; if (MWX.emb) MWX.emb.hold = on;
  if (on) { holdN = mainWorld(); say(`Holding World ${holdN}, ${M.worlds[holdN - 1].name}: zoom and pan stay inside it.`, 'holdOn'); }
}
function setLoop(on) {
  loopOn = on; $('loopBtn').setAttribute('aria-pressed', String(on)); savePrefs();
  if (!on && cam.s === S_WEB2) { cam.s = S_WEB; cam.c = add3(cam.c, WEB2OFF); }     // already past the doorway: back in World 1
  say(on ? 'Infinite loop on: zoom out past the cosmic web and you arrive among the neurons; zoom into the neurons and you arrive at the cosmic web.'
         : 'Infinite loop off: the zoom stops at the cosmic web and among the neurons.', 'loop');
  settle(); draw();
}
$('mJump').addEventListener('click', () => setTravel('jump'));
$('mFly').addEventListener('click', () => setTravel('fly'));
$('holdBtn').addEventListener('click', () => setHold(!holdOn));
$('loopBtn').addEventListener('click', () => setLoop(!loopOn));
function setFlows(on) {
  FLOWS.on = on; $('flowBtn').setAttribute('aria-pressed', String(on)); savePrefs();
  say(on ? 'Motion lines on: the Cosmicflows-4 streams (World 2) and the satellites\u2019 orbits (World 3) are drawn, with a slow pulse along them.'
         : 'Motion lines off.', 'flows');
  draw();
}
$('flowBtn').addEventListener('click', () => setFlows(!FLOWS.on));
$('flowBtn').setAttribute('aria-pressed', String(FLOWS.on));
setTravel(travel); $('loopBtn').setAttribute('aria-pressed', String(loopOn));
function closeMenu() { $('menu').hidden = true; $('goBtn').setAttribute('aria-expanded', 'false'); resCache = null; }
$('goBtn').addEventListener('click', () => { const m = $('menu'); if (m.hidden) { m.hidden = false; $('goBtn').setAttribute('aria-expanded', 'true'); resCache = null; const f = m.querySelector('button'); if (f) f.focus(); } else closeMenu(); });
function closeSheet() { $('sheet').hidden = true; $('aboutBtn').setAttribute('aria-expanded', 'false'); $('aboutBtn').focus(); }
$('aboutBtn').addEventListener('click', () => {
  const s = $('sheet'); closeMenu();
  if (s.hidden) { if (!s.dataset.built) { $('sheetIn').innerHTML = M.about; s.dataset.built = '1'; $('closeSheet').addEventListener('click', closeSheet); } s.hidden = false; $('aboutBtn').setAttribute('aria-expanded', 'true'); $('closeSheet').focus(); }
  else closeSheet();
});

// ======================= autopilot =======================
// across worlds it climbs or dives through the doorways; inside a world it follows the smooth zoom-and-pan path
// of van Wijk & Nuij (2003), so long trips zoom out first and back in
let pilot = null;
function flyTo(t) {
  stopAuto(); ensureLoaded(Math.max(t.s, cam.s)); if (t.s === S_SS || t.s === S_EARTH) ssBoot(); if (t.s === S_GAL) mwBoot();
  pilot = { t, last: performance.now(), path: null, q0: cam.qu.slice(), q1: t.q || (t.world ? [0, 0, 0, 1] : null), qt: 0 };
  requestAnimationFrame(pilotStep);
}
function pathTo(t) {
  const v = viewOf(cam.s), dir = viewDir(v.R), d = sub3(t.p, cam.c), perp = sub3(d, sc3(dir, dot3(dir, d)));
  const u1 = len3(perp), w0 = cam.w, w1 = t.w, rho = 1.4;
  let S, U, Wf;
  if (u1 < 1e-9 * w0) { const k = w1 < w0 ? -1 : 1; S = Math.abs(Math.log(w1 / w0)) / rho; U = () => 0; Wf = s => w0 * Math.exp(k * rho * s); }
  else {
    const b0 = (w1 * w1 - w0 * w0 + rho ** 4 * u1 * u1) / (2 * w0 * rho * rho * u1), b1 = (w1 * w1 - w0 * w0 - rho ** 4 * u1 * u1) / (2 * w1 * rho * rho * u1);
    const r0 = Math.log(-b0 + Math.sqrt(b0 * b0 + 1)), r1 = Math.log(-b1 + Math.sqrt(b1 * b1 + 1));
    S = (r1 - r0) / rho;
    U = s => w0 / (rho * rho) * (Math.cosh(r0) * Math.tanh(rho * s + r0) - Math.sinh(r0));
    Wf = s => w0 * Math.cosh(r0) / Math.cosh(rho * s + r0);
  }
  return { S, U, Wf, c0: cam.c.slice(), dirn: u1 > 0 ? sc3(perp, 1 / u1) : [0, 0, 0], u1, depth: sc3(dir, dot3(dir, d)), dur: Math.min(4200, Math.max(700, Math.abs(S) * 700)), t0: performance.now() };
}
function pilotStep(now) {
  if (!pilot) return;
  const dt = Math.min(0.05, (now - pilot.last) / 1000); pilot.last = now;
  const { t } = pilot, rate = (Math.abs(cam.s - t.s) > 1 ? 6.0 : 4.2) * dt;
  steerOn = false;
  const onGlobe = cam.s === S_EARTH && (t.s > S_EARTH || (t.s === S_EARTH && len3(t.p) > RE_A * 0.5 && len3(t.p) < RE_A * 1.5));
  if (onGlobe) {                    // turn the globe so the target faces you, looking down on it with north up
    const P = t.s > S_EARTH ? LK[S_EARTH].door : t.p, want = qmul(qLocalAt(P), qinv(qAutoNow()));
    cam.qu = slerp(cam.qu, want, 1 - Math.exp(-3.2 * dt)); pilot.q0 = cam.qu.slice(); pilot.qt = 0;
  } else if (pilot.q1) { pilot.qt = Math.min(1, pilot.qt + dt / (pilot.path ? Math.max(0.6, pilot.path.dur / 1000) : 1.4)); cam.qu = slerp(pilot.q0, pilot.q1, smooth(0, 1, pilot.qt)); }
  if (cam.s > t.s) {
    cam.w *= Math.exp(rate); settle();
  } else if (cam.s < t.s) {
    const L = LK[cam.s], v = viewOf(cam.s), dir = viewDir(v.R), d = sub3(L.door, cam.c), perp = sub3(d, sc3(dir, dot3(dir, d)));
    const g = 1 - Math.exp(-6 * dt); cam.c = add3(cam.c, sc3(perp, g)); depthTo(L.door);
    cam.w *= Math.exp(-rate); settle();
  } else {
    if (!pilot.path) pilot.path = pathTo(t);
    const P = pilot.path, u = Math.min(1, (now - P.t0) / P.dur), e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2, s = e * P.S;
    cam.c = add3(add3(P.c0, sc3(P.dirn, P.U(s))), sc3(P.depth, e)); cam.w = P.Wf(s);
    if (u >= 1) { cam.c = t.p.slice(); cam.w = t.w; if (pilot.q1 && !onGlobe) cam.qu = pilot.q1.slice(); if (t.s === S_EYE) eyeInside = t.p[2] < -12; settle(); pilot = null; steerOn = true; if (holdOn) holdN = t.world || mainWorld(); draw(); return; }
    settle();
    if (cam.s !== t.s) pilot.path = null;
  }
  steerOn = true;
  draw();
  requestAnimationFrame(pilotStep);
}

// ======================= input =======================
// one finger or the mouse: pan · pinch or scroll: zoom · two fingers twisting: rotate · two fingers sliding together:
// tilt and turn (orbit) · right-drag or Shift-drag: orbit · Q/E rotate, W/S/A/D orbit, R resets the view
let hinted = false;
function dropHint() { if (hinted) return; hinted = true; const h = $('hint'); h.classList.add('gone'); setTimeout(() => { h.hidden = true; }, 700); }
const ptrs = new Map(); let vel = [0, 0], lastT = 0, inert = 0, two = null, tapT = 0, tapX = 0, tapY = 0, anim = 0, spin = 0, mouseOrbit = false;
function stopAuto() { pilot = null; steerOn = true; cancelAnimationFrame(inert); cancelAnimationFrame(anim); cancelAnimationFrame(spin); }
function animateZoom(sx, sy, k, ms = 380) {
  cancelAnimationFrame(anim); const t0 = performance.now(); let done = 1;
  const st = now => { const u = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - u, 3), kk = Math.pow(k, e) / done; done *= kk; zoomAt(sx, sy, kk); ensureLoaded(cam.s + 1); if (u < 1) anim = requestAnimationFrame(st); };
  anim = requestAnimationFrame(st);
}
function animateTurn(fn, total, ms = 420) {      // smooth stepped turns for the buttons
  cancelAnimationFrame(spin); const t0 = performance.now(); let done = 0;
  const st = now => { const u = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - u, 3), d = total * e - done; done += d; fn(d); if (u < 1) spin = requestAnimationFrame(st); };
  spin = requestAnimationFrame(st);
}
function resetView() {
  stopAuto(); const q0 = cam.qu.slice(), t0 = performance.now(), P = screenToSpace(W / 2, H / 2, viewOf(cam.s));
  const st = now => { const u = Math.min(1, (now - t0) / 700); cam.qu = slerp(q0, [0, 0, 0, 1], smooth(0, 1, u)); keepUnder(P, W / 2, H / 2); settle(); draw(); if (u < 1) spin = requestAnimationFrame(st); };
  spin = requestAnimationFrame(st);
}
const ang = (a, b) => Math.atan2(b.y - a.y, b.x - a.x);
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('pointerdown', e => {
  dropHint(); stopAuto(); closeMenu();
  canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now() });
  vel = [0, 0]; lastT = performance.now();
  mouseOrbit = e.pointerType === 'mouse' && (e.button === 2 || e.shiftKey || e.altKey || e.ctrlKey);
  canvas.classList.add(mouseOrbit ? 'orbit' : 'drag');
  if (ptrs.size === 2) {
    const [a, b] = [...ptrs.values()];
    two = { d: Math.hypot(a.x - b.x, a.y - b.y), ang: ang(a, b), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, mode: null, acc: 0, d0: Math.hypot(a.x - b.x, a.y - b.y), ang0: ang(a, b), a0: { x: a.x, y: a.y }, b0: { x: b.x, y: b.y } };
  }
});
canvas.addEventListener('pointermove', e => {
  const p = ptrs.get(e.pointerId); if (!p) return;
  const nx = e.clientX, ny = e.clientY, dx = nx - p.x, dy = ny - p.y;
  if (ptrs.size === 1) {
    if (mouseOrbit) orbit(dx, dy);
    else { const now = performance.now(), dt = Math.max(1, now - lastT); panBy(dx, dy); vel = [0.8 * dx / dt + 0.2 * vel[0], 0.8 * dy / dt + 0.2 * vel[1]]; lastT = now; }
  }
  p.x = nx; p.y = ny;
  if (ptrs.size === 2 && two) {
    const [a, b] = [...ptrs.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y), an = ang(a, b), cx = (a.x + b.x) / 2, cy = (a.y + b.y) / 2;
    if (!two.mode) {   // decide what the gesture is from its first few pixels
      const ma = { x: a.x - two.a0.x, y: a.y - two.a0.y }, mb = { x: b.x - two.b0.x, y: b.y - two.b0.y };
      const la = Math.hypot(ma.x, ma.y), lb = Math.hypot(mb.x, mb.y);
      if (la + lb > 14) {
        const together = (ma.x * mb.x + ma.y * mb.y) / Math.max(1e-6, la * lb);
        const spread = Math.abs(d - two.d0) / two.d0, twist = Math.abs(Math.atan2(Math.sin(an - two.ang0), Math.cos(an - two.ang0)));
        two.mode = (together > 0.8 && spread < 0.07 && twist < 0.1) ? 'orbit' : 'pinch';
        canvas.classList.toggle('orbit', two.mode === 'orbit');
      }
    }
    if (two.mode === 'orbit') orbit(cx - two.x, cy - two.y);
    else if (two.mode === 'pinch') {
      panBy(cx - two.x, cy - two.y);
      zoomAt(cx, cy, d / two.d);
      const da = Math.atan2(Math.sin(an - two.ang), Math.cos(an - two.ang));
      if (Math.abs(da) > 1e-4) rollAt(cx, cy, -da);
      ensureLoaded(cam.s + 1);
    }
    two.d = d; two.ang = an; two.x = cx; two.y = cy;
  }
});
function endPtr(e) {
  if (!ptrs.has(e.pointerId)) return;
  const p = ptrs.get(e.pointerId);
  ptrs.delete(e.pointerId); if (ptrs.size < 2) two = null;
  if (ptrs.size === 0) {
    canvas.classList.remove('drag', 'orbit'); draw();
    const now = performance.now();
    if (!mouseOrbit && now - lastT < 60 && Math.hypot(vel[0], vel[1]) > 0.05) { let v = [vel[0] * 16, vel[1] * 16]; const glide = () => { v = [v[0] * 0.92, v[1] * 0.92]; panBy(v[0], v[1]); if (Math.hypot(v[0], v[1]) > 0.2) inert = requestAnimationFrame(glide); }; inert = requestAnimationFrame(glide); }
    const moved = Math.hypot(e.clientX - p.x0, e.clientY - p.y0);
    if (moved < 8 && now - p.t0 < 600) { const t = labelAt(e.clientX, e.clientY); if (t) { mouseOrbit = false; tapT = 0; flyTo(t); return; } }
    if (e.pointerType !== 'mouse' && moved < 12) { if (now - tapT < 300 && Math.hypot(e.clientX - tapX, e.clientY - tapY) < 30) { animateZoom(e.clientX, e.clientY, 3); tapT = 0; } else { tapT = now; tapX = e.clientX; tapY = e.clientY; } }
    mouseOrbit = false;
  }
}
canvas.addEventListener('pointerup', endPtr); canvas.addEventListener('pointercancel', endPtr);
function labelAt(x, y) {
  for (const { b } of pool) { if (b.hidden || !b._t) continue; const r = b.getBoundingClientRect(); if (x >= r.left - 6 && x <= r.right + 6 && y >= r.top - 6 && y <= r.bottom + 6) return b._t; }
  return null;
}
let hovEl = null;
canvas.addEventListener('pointermove', e => {     // hover feedback for names you can fly to (mouse only)
  if (e.pointerType !== 'mouse' || ptrs.size) return;
  let hit = null; for (const { b } of pool) { if (b.hidden || !b._t) continue; const r = b.getBoundingClientRect(); if (e.clientX >= r.left - 6 && e.clientX <= r.right + 6 && e.clientY >= r.top - 6 && e.clientY <= r.bottom + 6) { hit = b; break; } }
  if (hit !== hovEl) { if (hovEl) hovEl.classList.remove('hov'); hovEl = hit; if (hit) hit.classList.add('hov'); canvas.style.cursor = hit ? 'pointer' : ''; }
});
canvas.addEventListener('wheel', e => { e.preventDefault(); dropHint(); stopAuto(); const k = Math.exp(-e.deltaY * (e.deltaMode === 1 ? 0.05 : (e.ctrlKey ? 0.01 : 0.0016))); zoomAt(e.clientX, e.clientY, k); ensureLoaded(cam.s + 1); }, { passive: false });
// Safari trackpad rotation (and pinch, which also arrives as ctrl+wheel)
let gRot = 0;
window.addEventListener('gesturestart', e => { if (SSX.st === 'on' || MWX.st === 'on') return; e.preventDefault(); gRot = e.rotation || 0; });
window.addEventListener('gesturechange', e => { if (SSX.st === 'on' || MWX.st === 'on') return; e.preventDefault(); const r = e.rotation || 0; rollAt(e.clientX || W / 2, e.clientY || H / 2, -(r - gRot) * Math.PI / 180); gRot = r; });
window.addEventListener('gestureend', e => e.preventDefault());
canvas.addEventListener('dblclick', e => { stopAuto(); animateZoom(e.clientX, e.clientY, 3); });
// on-screen controls
const STEP = 15 * Math.PI / 180;
$('zin').addEventListener('click', () => { stopAuto(); animateZoom(W / 2, H / 2, 2.5); });
$('zout').addEventListener('click', () => { stopAuto(); animateZoom(W / 2, H / 2, 0.4); });
$('rotL').addEventListener('click', () => { stopAuto(); animateTurn(d => rollAt(W / 2, H / 2, d), STEP); });
$('rotR').addEventListener('click', () => { stopAuto(); animateTurn(d => rollAt(W / 2, H / 2, d), -STEP); });
$('tiltU').addEventListener('click', () => { stopAuto(); animateTurn(d => orbit(0, d), -STEP / 0.0065); });
$('tiltD').addEventListener('click', () => { stopAuto(); animateTurn(d => orbit(0, d), STEP / 0.0065); });
$('resetV').addEventListener('click', resetView);
{ // the orbit pad: drag inside it to turn the view; the knob shows the direction you are pushing
  const pad = $('pad'), knob = $('knob'); let pp = null;
  pad.addEventListener('pointerdown', e => { e.preventDefault(); dropHint(); stopAuto(); pad.setPointerCapture(e.pointerId); pp = { x: e.clientX, y: e.clientY }; });
  pad.addEventListener('pointermove', e => {
    if (!pp) return; const r = pad.getBoundingClientRect(), dx = e.clientX - pp.x, dy = e.clientY - pp.y; pp = { x: e.clientX, y: e.clientY };
    orbit(dx * 1.6, dy * 1.6);
    const kx = Math.max(-1, Math.min(1, (e.clientX - r.left) / r.width * 2 - 1)), ky = Math.max(-1, Math.min(1, (e.clientY - r.top) / r.height * 2 - 1));
    knob.style.left = (50 + 38 * kx) + '%'; knob.style.top = (50 + 38 * ky) + '%';
  });
  const up = () => { pp = null; knob.style.left = '50%'; knob.style.top = '50%'; };
  pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', up);
  pad.addEventListener('dblclick', resetView);
  pad.addEventListener('keydown', e => { const m = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key]; if (m) { e.preventDefault(); stopAuto(); orbit(m[0], m[1]); } });
}
window.addEventListener('keydown', e => {
  if (SSX.st === 'on' || SSX.st === 'in' || MWX.st === 'on' || MWX.st === 'in') return;
  if (e.target.closest && e.target.closest('input, button, [role=slider]')) { if (e.key === 'Escape') { closeMenu(); if (!$('sheet').hidden) closeSheet(); } return; }
  const k = e.key.toLowerCase();
  if (e.key === '+' || e.key === '=') animateZoom(W / 2, H / 2, 2);
  else if (e.key === '-') animateZoom(W / 2, H / 2, 0.5);
  else if (e.key.startsWith('Arrow')) {
    const d = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
    if (e.shiftKey) orbit(-d[0] * 20, -d[1] * 20); else panBy(d[0] * 60, d[1] * 60);
  }
  else if (k === 'q') animateTurn(d => rollAt(W / 2, H / 2, d), STEP);
  else if (k === 'e') animateTurn(d => rollAt(W / 2, H / 2, d), -STEP);
  else if (k === 'w') animateTurn(d => orbit(0, d), -STEP / 0.0065);
  else if (k === 's') animateTurn(d => orbit(0, d), STEP / 0.0065);
  else if (k === 'a') animateTurn(d => orbit(d, 0), -STEP / 0.0065);
  else if (k === 'd') animateTurn(d => orbit(d, 0), STEP / 0.0065);
  else if (k === 'r') resetView();
  else if (k === 'l') setLoop(!loopOn);
  else if (k === 'm') setFlows(!FLOWS.on);
  else if (k === 'h') setHold(!holdOn);
  else if (k === 'j') setTravel(travel === 'jump' ? 'fly' : 'jump');
  else if (e.key === 'Escape') { closeMenu(); if (!$('sheet').hidden) closeSheet(); }
});
function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  const oldW = W; W = window.innerWidth; H = window.innerHeight;
  canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
  if (oldW > 1) cam.w *= W / oldW;
  resCache = null; settle(); draw();
}
window.addEventListener('resize', resize);
const railEl = document.querySelector('.railwrap');
const setRail = () => { document.documentElement.style.setProperty('--rail-h', railEl.getBoundingClientRect().height + 'px'); resCache = null; };
if (self.ResizeObserver) new ResizeObserver(setRail).observe(railEl);
setRail();

/*__SSX__*/
// ======================= load in order of need =======================
const loaders = [loadWeb, loadLan, loadGal, loadSN, loadSS, loadEarth, loadIISc, loadEye, loadCell, ...(S_CTX > 0 ? [loadCtx] : []), async () => { await (started[S_WEB] || Promise.resolve()); }], started = [], done = [];
function ensureLoaded(i) { for (let k = 0; k <= Math.min(i, NS - 1); k++) ensureOne(k); }
function ensureOne(k) { if (!started[k]) { started[k] = loaders[k]().then(() => { done[k] = true; draw(); }).catch(err => { console.error(err); done[k] = true; }); } }
if (/[?&]test\b/.test(location.search)) window.__z = { cam, settle, draw, flyTo, viewOf, alphas, ensureLoaded, D, MAPS, orbit, rollAt, zoomAt, panBy, resetView, homeT, M, project, tiltAngle, NIGHT, qLocalAt, currentPlace, destQ, setLoop, setHold, setTravel, go, jumpTo, mainWorld, get pilot() { return pilot; }, get ssx() { return SSX; }, get mwx() { return MWX; }, ssViewOut, ssApply, mwViewOut, mwApply, goWorld, get loopOn() { return loopOn; }, get holdN() { return holdN; }, get done() { return done; }, get eyeInside() { return eyeInside; }, set eyeInside(v) { eyeInside = v; } };
resize();
{ const h = M.worlds[0].home; cam.s = h[0]; cam.c = [h[1], h[2], h[3]]; cam.w = h[4]; settle(); }
setWorld(1, null);
ensureLoaded(0);
setTimeout(() => ensureLoaded(1), 700); setTimeout(() => ensureLoaded(2), 1800); setTimeout(() => ensureLoaded(4), 3200);
draw();
})();

