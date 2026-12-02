// ---------------------------------------------------------------- shaders
// All positions on the GPU are camera-relative kilometres; depth is logarithmic in the true distance (km), so a moon a
// few metres from the camera and Neptune 4.5 billion km away share one depth buffer.
const GLSL_HEAD = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D; precision highp sampler2DArray;
const float PI = 3.14159265358979;
uniform float uFC;                     // 1 / log2(FAR + 1)
float logDepth(float d) { return clamp(log2(1.0 + d) * uFC, 0.0, 1.0); }
`;
const VS_LOGPOS = `
uniform mat4 uVP;
vec4 project(vec3 w) { vec4 p = uVP * vec4(w, 1.0); float d = length(w); p.z = (2.0 * log2(1.0 + d) * uFC - 1.0) * p.w; return p; }
`;

// ---- ray-traced bodies (ellipsoids) with mission maps, relief, photometry, eclipses, ring shadows and atmospheres
const VS_BODY = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP;
uniform vec3 uC; uniform float uBound;
out vec3 vW;
void main() { vW = uC + aP * uBound; gl_Position = project(vW); }`;

const FS_BODY = GLSL_HEAD + `
in vec3 vW; out vec4 o;
uniform vec3 uC; uniform mat3 uM; uniform vec3 uRad;
uniform vec3 uSun; uniform float uSunR; uniform float uE;
uniform int uPhoto; uniform vec4 uL; uniform float uK; uniform float uAlb; uniform vec3 uCol; uniform vec3 uColF;
uniform sampler2D uTex; uniform int uHasTex; uniform vec2 uMap; uniform int uGray;
uniform sampler2D uNrm; uniform int uHasNrm; uniform float uNrmS;
uniform sampler2D uNight; uniform int uHasNight; uniform float uNightS;
uniform sampler2D uCloud; uniform int uHasCloud;
uniform sampler2D uSpec; uniform int uHasSpec;
uniform vec4 uOcc[6]; uniform int uNocc;
uniform int uAtm; uniform vec4 uA0; uniform vec3 uBR; uniform vec3 uBM; uniform vec3 uAM; uniform vec4 uA1; uniform vec3 uOZ; uniform float uAtmS;
uniform sampler2D uTrL, uMsL; uniform int uHasLUT;           // precomputed transmittance and multiple scattering (05d_atmo.js)
uniform int uRing; uniform vec3 uRingN; uniform vec2 uRingR; uniform sampler2D uRingTau;
uniform float uTime; uniform float uSunDt; uniform float uSunFade;
uniform float uSunL;
uniform vec3 uPS; uniform float uPSE; uniform vec3 uPSC;   // light from the parent planet (planetshine): position, irradiance, colour
uniform int uOccAtm; uniform vec3 uOccRed;                 // the occluder whose atmosphere bends red sunlight into its umbra (Earth)
uniform float uPre;                                        // pre-exposure: keeps dark scenes inside half-float precision
// virtual textures: page tables (albedo, normals, clouds, night lights) into the two tile atlases (sRGB colour, linear data)
uniform highp usampler2D uPtA, uPtN, uPtC, uPtL; uniform ivec4 uVtA, uVtN, uVtC, uVtL; uniform int uWaterA;
uniform highp sampler2DArray uAtC, uAtD;
vec4 vtLook(highp usampler2D pt, ivec4 vi, highp sampler2DArray at, vec2 uv, vec2 gx, vec2 gy) {
  int nx = vi.x, ny = vi.x / 2;
  ivec2 cell = clamp(ivec2(floor(uv * vec2(float(nx), float(ny)))), ivec2(0), ivec2(nx - 1, ny - 1));
  uint e = texelFetch(pt, cell, 0).r;
  if (e == 65535u) return vec4(-1.0);
  int k = int(e & 15u), sh = vi.y - k;
  float nk = float(nx >> sh);                              // tiles across at the level of the tile found
  vec2 f = uv * vec2(nk, nk * 0.5) - vec2(cell >> sh);     // where in that tile's content (0..1)
  vec2 st = (4.0 + clamp(f, -0.01, 1.01) * 248.0) / 256.0, sc = vec2(nk, nk * 0.5) * (248.0 / 256.0);
  return textureGrad(at, vec3(st, float(e >> 4u)), gx * sc, gy * sc);
}

// ---- helpers
vec2 raySphere(vec3 ro, vec3 rd, float R) { float b = dot(ro, rd); vec3 pm = ro - rd * b; float h = R * R - dot(pm, pm); if (h < 0.0) return vec2(1e30, -1e30); h = sqrt(h); return vec2(-b - h, -b + h); }
float angleBetween(vec3 a, vec3 b) { return atan(length(cross(a, b)), dot(a, b)); }
float discOverlap(float rs, float ro, float d) {          // fraction of a disc (radius rs) covered by a disc (ro) at separation d
  if (d >= rs + ro) return 0.0;
  if (d <= abs(ro - rs)) return ro >= rs ? 1.0 : (ro * ro) / (rs * rs);
  float a = clamp((d * d + rs * rs - ro * ro) / (2.0 * d * rs), -1.0, 1.0), b = clamp((d * d + ro * ro - rs * rs) / (2.0 * d * ro), -1.0, 1.0);
  float A = rs * rs * acos(a) + ro * ro * acos(b) - 0.5 * sqrt(max(0.0, (-d + rs + ro) * (d + rs - ro) * (d - rs + ro) * (d + rs + ro)));
  return clamp(A / (PI * rs * rs), 0.0, 1.0);
}
vec3 eclipse(vec3 P) {                                     // the share of the solar disc visible from P (umbra, penumbra)
  vec3 Ls = uSun - P; float ds = length(Ls); float rs = asin(min(1.0, uSunR / ds)); float f = 1.0; vec3 red = vec3(0.0);
  for (int i = 0; i < 6; i++) { if (i >= uNocc) break; vec3 Lo = uOcc[i].xyz - P; float dd = length(Lo); if (dd > ds || dd < uOcc[i].w) continue;
    float ro = asin(min(1.0, uOcc[i].w / dd)), dang = angleBetween(Ls, Lo); float ov = discOverlap(rs, ro, dang); f *= 1.0 - ov;
    if (i == uOccAtm && ov > 0.0) {                         // sunlight refracted through Earth's atmosphere: the red eclipsed Moon,
      float x = clamp(dang / max(ro - rs, 1e-6), 0.0, 1.0);   // darkest and deepest red at the centre of the shadow
      red += uOccRed.r * ov * (0.35 + 1.6 * x * x) * mix(vec3(1.0, 0.20, 0.045), vec3(1.0, 0.46, 0.17), x * x); } }
  return vec3(f) + red;
}
float ringShadow(vec3 P, vec3 L) {
  if (uRing == 0) return 1.0;
  float dn = dot(L, uRingN); if (abs(dn) < 1e-5) return 1.0;
  float s = dot(uC - P, uRingN) / dn; if (s <= 0.0) return 1.0;
  float r = length(P + L * s - uC), x = (r - uRingR.x) / (uRingR.y - uRingR.x);
  float g = max(abs(dFdx(x)), abs(dFdy(x)));                // the radial span of one pixel's shadow: filter to it
  if (x < -g || x > 1.0 + g) return 1.0;
  float tau = textureGrad(uRingTau, vec2(clamp(x, 0.0, 1.0), 0.5), vec2(g, 0.0), vec2(0.0)).r;
  float edge = smoothstep(-g, g, x) * (1.0 - smoothstep(1.0 - g, 1.0 + g, x));
  return mix(1.0, exp(-tau / abs(dn)), edge);
}
// ringshine: sunlight scattered by the lit face of the rings onto the planet - it lights Saturn's night side. The annulus
// is integrated in 4 x 12 patches: E = (E_sun / pi) sum I/F(tau, mu0, mu) cos(theta_P) cos(theta_Q) dA / d^2, with the
// patches in the planet's shadow left out. Returned without E_sun; the caller multiplies.
float ringShine(vec3 P, vec3 N, vec3 L) {
  if (uRing == 0) return 0.0;
  float sL = dot(L, uRingN); if (abs(sL) < 1e-3) return 0.0;
  vec3 nl = uRingN * sign(sL), rel = P - uC;
  if (dot(rel, nl) <= 0.0) return 0.0;                     // P is on the dark side of the ring plane
  vec3 e1 = normalize(cross(nl, abs(nl.x) < 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0))), e2 = cross(nl, e1);
  float mu0 = abs(sL), acc = 0.0, dr = (uRingR.y - uRingR.x) / 4.0, R2 = uRad.x * uRad.x;
  for (int i = 0; i < 4; i++) {
    float x = (float(i) + 0.5) / 4.0, r = mix(uRingR.x, uRingR.y, x), tau = textureLod(uRingTau, vec2(x, 0.5), 7.0).r;
    float dA = r * dr * 6.2831853 / 12.0;
    for (int j = 0; j < 12; j++) {
      float a = (float(j) + 0.5) * 0.5235988;
      vec3 Q = uC + (e1 * cos(a) + e2 * sin(a)) * r, d = Q - P; float dl2 = dot(d, d); vec3 dn = d * inversesqrt(dl2);
      float cP = dot(N, dn); if (cP <= 0.0) continue;
      vec3 qo = Q - uC; float bq = dot(qo, L); vec3 pq = qo - L * bq;
      if (bq < 0.0 && dot(pq, pq) < R2) continue;          // this part of the rings is in the planet's shadow
      float cQ = max(abs(dot(nl, dn)), 0.02);
      float IF = 0.55 / 4.0 * mu0 / (mu0 + cQ) * (1.0 - exp(-tau * (1.0 / mu0 + 1.0 / cQ)));
      acc += IF * cP * cQ * dA / dl2;
    }
  }
  return acc / PI;
}
// ---- atmosphere: single scattering, Rayleigh + Mie (+ ozone), planet-centred coordinates (km)
vec3 densAt(float h) { return vec3(exp(-h / uA0.z), exp(-h / uA0.w), max(0.0, 1.0 - abs(h - uA1.y) / max(uA1.z, 1.0))); }
vec3 extinct(vec3 d) { return uBR * d.x + (uBM + uAM) * d.y + uOZ * d.z; }
vec3 sunDepth(vec3 p, vec3 L) {
  vec2 t = raySphere(p, L, uA0.y); if (t.y <= 0.0) return vec3(0.0);
  vec2 g = raySphere(p, L, uA0.x * 0.9995); if (g.x > 0.0) return vec3(1e5);
  float ds = t.y / 5.0; vec3 acc = vec3(0.0);
  for (int i = 0; i < 5; i++) { vec3 q = p + L * (ds * (float(i) + 0.5)); acc += densAt(length(q) - uA0.x); }
  return acc * ds;
}
// the tables: transmittance to space T(r, mu) (Bruneton's parameterisation) and multiply-scattered light Psi_ms(h, mu_s)
vec3 trLUT(float r, float mu) {
  float Rg = uA0.x, Rt = uA0.y, H = sqrt(Rt * Rt - Rg * Rg), rho = sqrt(max(0.0, r * r - Rg * Rg));
  float d = max(0.0, -r * mu + sqrt(max(0.0, r * r * (mu * mu - 1.0) + Rt * Rt))), dmin = Rt - r, dmax = rho + H;
  return texture(uTrL, vec2((d - dmin) / max(dmax - dmin, 1e-6), rho / H)).rgb;
}
vec3 sunTrans(vec3 p, vec3 L) {                            // sunlight left at p (planet-centred), the Sun's disc setting softly
  float r = max(length(p), uA0.x), mu = dot(p, L) / r, muH = -sqrt(max(0.0, 1.0 - uA0.x * uA0.x / (r * r)));
  return trLUT(r, mu) * smoothstep(muH - 0.005, muH + 0.005, mu);
}
vec3 msLUT(vec3 p, vec3 L) { float r = length(p); return texture(uMsL, vec2(0.5 + 0.5 * dot(p, L) / r, clamp((r - uA0.x) / (uA0.y - uA0.x), 0.0, 1.0))).rgb; }
vec3 scatter(vec3 ro, vec3 rd, float t0, float t1, vec3 L, out vec3 T) {
  float mu = dot(rd, L), g = uA1.x;
  float pR = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
  float pM = 3.0 / (8.0 * PI) * (1.0 - g * g) * (1.0 + mu * mu) / ((2.0 + g * g) * pow(max(1e-4, 1.0 + g * g - 2.0 * g * mu), 1.5));
  if (uHasLUT == 1) {                                      // single + multiple scattering (Hillaire 2020), energy-conserving steps
    const int N = 20; float ds = (t1 - t0) / float(N); vec3 Tv = vec3(1.0), sum = vec3(0.0);
    for (int i = 0; i < N; i++) {
      vec3 p = ro + rd * (t0 + ds * (float(i) + 0.5)); vec3 d = densAt(length(p) - uA0.x), ext = extinct(d), Ts = exp(-ext * ds);
      vec3 Tsun = sunTrans(p, L), ms = msLUT(p, L);
      vec3 S = uBR * d.x * (pR * Tsun + ms) + uBM * d.y * (pM * Tsun + ms);
      sum += Tv * (S - S * Ts) / max(ext, vec3(1e-9)); Tv *= Ts;
    }
    T = Tv; return sum;
  }
  const int N = 14; float ds = (t1 - t0) / float(N); vec3 dv = vec3(0.0), sum = vec3(0.0);
  for (int i = 0; i < N; i++) {
    vec3 p = ro + rd * (t0 + ds * (float(i) + 0.5)); vec3 d = densAt(length(p) - uA0.x);
    vec3 dh = dv + d * ds * 0.5;
    vec3 tr = exp(-(extinct(dh) + extinct(sunDepth(p, L))));
    sum += tr * (uBR * d.x * pR + uBM * d.y * pM) * ds;
    dv += d * ds;
  }
  T = exp(-extinct(dv)); return sum;
}
// ---- photometry
float lunarL(float a) { float d = a * 57.29578; return clamp(uL.x + uL.y * d + uL.z * d * d + uL.w * d * d * d, 0.0, 1.0); }
vec3 texLook(sampler2D s, vec2 uv) {                        // seam-free sampling across the date line
  vec2 u2 = vec2(fract(uv.x + 0.5) - 0.5, uv.y);
  vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(u2), dy2 = dFdy(u2);
  if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
  return textureGrad(s, uv, dx, dy).rgb;
}
float cloudAt(vec2 uv, vec2 gx, vec2 gy) {
  if (uVtC.w == 1) { vec4 t = vtLook(uPtC, uVtC, uAtD, vec2(fract(uv.x), clamp(uv.y, 0.0, 1.0)), gx, gy); if (t.x >= 0.0) return t.r; }
  return uHasCloud == 1 ? texLook(uCloud, uv).r : 0.0;
}
vec3 nightAt(vec2 uv, vec2 gx, vec2 gy) {
  if (uVtL.w == 1) { vec4 t = vtLook(uPtL, uVtL, uAtC, uv, gx, gy); if (t.x >= 0.0) return t.rgb; }
  return uHasNight == 1 ? texLook(uNight, uv) : vec3(0.0);
}
// ---- the Sun. The photosphere is a grey atmosphere in radiative equilibrium: T^4 = 3/4 Teff^4 (tau + 2/3) (Eddington),
// and what we see at a point is the Planck radiance of the layer at optical depth tau = mu (Eddington-Barbier), so the
// limb is darker AND redder because we see shallower, cooler gas there. Granules, faculae and sunspots are temperature
// changes of that layer, turned into colour by the same Planck function (uPlanck: T -> linear sRGB, disc mean = 1).
uniform sampler2D uPlanck; uniform int uSunMode; uniform float uMagG; uniform float uSunE;
vec3 hash33(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
// cellular noise: distances to the nearest and second-nearest wandering feature points (granules are born, drift and fade
// on a time scale of ~5-10 minutes; here each point circles inside its cell with its own period)
float WH;                                                  // the hash of the nearest feature point (which granule)
vec3 hashm(vec3 c) { return hash33(mod(c, 289.0)); }        // cell indices wrapped, so far-from-origin cells hash as well as near ones
vec3 vnoise3(vec3 p) {                                     // smooth value noise, three channels, -0.5..0.5
  vec3 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(mix(hashm(i), hashm(i + vec3(1, 0, 0)), u.x), mix(hashm(i + vec3(0, 1, 0)), hashm(i + vec3(1, 1, 0)), u.x), u.y),
             mix(mix(hashm(i + vec3(0, 0, 1)), hashm(i + vec3(1, 0, 1)), u.x), mix(hashm(i + vec3(0, 1, 1)), hashm(i + vec3(1, 1, 1)), u.x), u.y), u.z) - 0.5;
}
vec2 worley(vec3 p, float t) {
  vec3 i = floor(p), f = fract(p); float d1 = 9.0, d2 = 9.0;
  for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = vec3(float(x), float(y), float(z)), h = hash33(i + c);
    vec3 o = 0.5 + 0.42 * sin(6.2831853 * (h + t * (0.55 + 0.45 * h.yzx)));
    vec3 r = c + o - f; float d = dot(r, r);
    if (d < d1) { d2 = d1; d1 = d; WH = h.z; } else if (d < d2) d2 = d;
  }
  return sqrt(vec2(d1, d2));
}
// generated: below the cloud map's resolution (VIIRS at ~5 km), a partly cloudy texel is drawn as cumulus-like puffs that
// cover that fraction of it - not as a uniform grey veil. Threshold rule: covered where the map's cover exceeds a local
// noise threshold that is close to uniform on 0..1, so the covered fraction stays what the satellite measured.
uniform float uCloudTex;
float cloudThr(vec3 X, float px) {
  vec3 Xw = X + vnoise3(X / 45.0 + 3.1) * 22.0;              // swirled, so the puffs gather in clusters and streets
  float n = 0.0, amp = 0.5, sc = 1.0 / 22.0;
  for (int o = 0; o < 5; o++) { n += amp * smoothstep(0.8, 2.5, 1.0 / (sc * px)) * vnoise3(Xw * sc + float(o) * 17.13).x; amp *= 0.62; sc *= 2.35; }
  return 0.5 + n * 2.4;
}
float cloudDetail(float c, vec3 X, float px, out float core) {
  core = 1.0;
  if (uCloudTex <= 0.0) return c;
  float w = smoothstep(1.3, 0.4, px / uCloudTex);
  if (w <= 0.0 || c <= 0.002 || c >= 0.998) return c;
  float u = cloudThr(X, px), d = smoothstep(u - 0.17, u + 0.17, c);
  core = mix(1.0, 0.8 + 0.2 * smoothstep(-0.1, 0.35, c - u), w);      // puff edges a little greyer (their own shadows)
  return mix(c, d, 0.85 * w);
}
float planckLum(float T) { return dot(texture(uPlanck, vec2((T - 2000.0) / 8000.0, 0.5)).rgb, vec3(0.2126, 0.7152, 0.0722)); }
// visible light as solar observatories show it (SDO/HMI continuum, DKIST): the intensity relative to the quiet centre of
// the disc through an orange colour table (stops in sRGB); the light itself is white (the true-colour view)
uniform int uSunVis;
vec3 solarCT(float I) {
  const float xs[8] = float[8](0.0, 0.15, 0.35, 0.55, 0.75, 0.92, 1.05, 1.2);
  const vec3 cs[8] = vec3[8](vec3(0.0), vec3(45.0, 12.0, 0.0), vec3(125.0, 45.0, 5.0), vec3(195.0, 95.0, 20.0), vec3(235.0, 150.0, 50.0),
                             vec3(252.0, 195.0, 95.0), vec3(255.0, 225.0, 150.0), vec3(255.0, 245.0, 210.0));
  float x = clamp(I, 0.0, 1.2); vec3 c = cs[7];
  for (int i = 0; i < 7; i++) if (x <= xs[i + 1]) { c = mix(cs[i], cs[i + 1], (x - xs[i]) / (xs[i + 1] - xs[i])); break; }
  return pow(c / 255.0, vec3(2.2));
}
uniform float uSunHs;                                      // emission scale height of the channel's plasma (km); 0: a surface
uniform sampler2D uLimb; uniform int uHasLimb; uniform float uLimbR; uniform vec3 uLimbO;   // SDO's view above the limb
float chapman(float x, float mu) { float y = sqrt(0.5 * x) * max(mu, 0.0); return sqrt(2.0 * x) / (y + sqrt(y * y + 1.2732395)); }
vec2 sunUV(vec3 n) {
  float lon = atan(n.y, n.x), lat = asin(clamp(n.z, -1.0, 1.0));
  vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI);
  float s2 = n.z * n.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
  return vec2(fract(uv.x - dl * uMap.y), uv.y);
}
vec3 sunSurface(vec3 Nb, vec3 Nw, vec3 V, vec2 uv, vec2 gx, vec2 gy) {
  float mu = max(dot(Nw, V), 0.0);
  // the photosphere turns faster at the equator than at the poles (Snodgrass & Ulrich 1990, sidereal deg/day); the body
  // frame turns at the Carrington rate (14.1844), so since the maps' reference time each latitude has drifted
  float s2 = Nb.z * Nb.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
  vec2 uvr = vec2(fract(uv.x - dl * uMap.y), uv.y);
  if (uSunMode == 1) {                                     // an SDO channel (AIA EUV/UV): the corona's own light
    vec4 t = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtC, uvr, gx, gy) : vec4(-1.0);
    vec3 I = t.x >= 0.0 ? t.rgb : vec3(0.02, 0.015, 0.01);
    // optically thin plasma above the surface, n^2 falling with height over Hs: looking in at a slant crosses more of it
    // (Chapman's grazing-incidence function), which is why the EUV disc brightens toward the limb
    return uSunE * I * (uSunHs > 0.0 ? chapman(696000.0 / uSunHs, mu) / chapman(696000.0 / uSunHs, 1.0) : 1.0);
  }
  float T = 5772.0 * pow(0.75 * (mu + 2.0 / 3.0), 0.25);  // Eddington-Barbier
  float fw = length(fwidth(Nb));                           // the pixel footprint on the unit sphere
  // ---- today's SDO/HMI flattened continuum (617 nm) as the ratio to the quiet Sun (sunspots), magnetograms (faculae)
  float spot = 1.0, B = 0.0, P = 0.0;
  vec4 c = vec4(-1.0);
  if (uSunFade > 0.0) {
    c = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtD, uvr, gx, gy) : vec4(-1.0);
    if (c.x >= 0.0) spot = mix(1.0, clamp(c.r / 0.8, 0.02, 1.0), uSunFade);
    vec4 m = uVtN.w == 1 ? vtLook(uPtN, uVtN, uAtD, uvr, gx, gy) : vec4(-1.0);
    if (m.x >= 0.0) B += uSunFade * abs(m.r - 0.5) * 2.0 * uMagG;
    // the fine structure of sunspots, below what HMI resolves - GENERATED (labelled on the card), from the physics of
    // spot MHD (Rempel 2012; Priest 2014 ch. 8; Borrero & Ichimoto 2011; SST and DKIST images). HMI's ~1 Mm blur turns
    // a spot into a soft dark blob; the real spot has a sharp outer edge (penumbra, I ~ 0.75-0.85 of the quiet Sun),
    // a sharp inner edge (umbra, I ~ 0.2-0.35), penumbral filaments ~0.2 Mm wide and several Mm long along the nearly
    // horizontal outward field (bright heads at the umbra, dark cores), and umbral dots ~0.3 Mm where convection
    // still pushes between the umbra's strong vertical field. Edges follow the measured spot (where HMI's ratio
    // crosses 0.93 and 0.62), roughened at ~1 Mm.
    float aF = smoothstep(2.0e-3, 3.5e-4, fw) * uSunFade;
    if (c.x >= 0.0 && spot < 0.975 && aF > 0.0) {
      vec3 e1 = cross(vec3(0.0, 0.0, 1.0), Nb); e1 = dot(e1, e1) > 1e-8 ? normalize(e1) : vec3(1.0, 0.0, 0.0); vec3 e2 = cross(Nb, e1);
      float d = 0.0016;                                   // ~1.1 Mm either side
      vec4 sa = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb + e1 * d)), gx, gy), sb = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - e1 * d)), gx, gy);
      vec4 sc = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb + e2 * d)), gx, gy), sd = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - e2 * d)), gx, gy);
      vec3 g = e1 * (sa.r - sb.r) + e2 * (sc.r - sd.r); float gl = length(g);
      float gOK = smoothstep(0.015, 0.06, gl);            // a clear outward direction (not at a pore's centre or a saddle)
      g = gl > 1e-5 ? g / gl : e1;                        // outward: toward the brighter photosphere
      // a penumbra needs an umbra inside it (pores, without one, have none): look ~3 Mm inward
      vec4 si = vtLook(uPtA, uVtA, uAtD, sunUV(normalize(Nb - g * 0.0042)), gx, gy);
      float hasU = smoothstep(0.80, 0.68, clamp(si.r / 0.8, 0.02, 1.0)); gOK *= hasU;
      vec3 X = Nb * 1437.0;                               // km / 484 (1 unit ~ 0.48 Mm)
      float cn = spot + 0.035 * vnoise3(X * 1.1).x + 0.02 * vnoise3(X * 3.3 + 5.0).x;
      float Pn = smoothstep(0.945, 0.915, cn);            // inside the penumbra's outer edge
      float Um = smoothstep(0.66, 0.60, cn - 0.03 * vnoise3(X * 2.2 + 11.0).x);
      // filaments: radial streaks around the spot, ~0.25 Mm across and several Mm long, lying along the outward field.
      // Around a spot the outward direction g turns with the angle about the spot's centre, so that angle is read from
      // g itself (filaments then stand square to the umbra's edge, as observed, whatever the spot's shape), and the
      // distance out from the brightness level; they drift outward (the Evershed flow, ~1-2 km/s)
      float th = atan(dot(g, e2), dot(g, e1));
      vec2 cs = vec2(cos(th), sin(th)) * 22.0;             // ~140 filaments around (noise period ~1/22 rad x 2)
      float rr = (0.95 - cn) * 9.0 - uTime / 2400.0;
      float fil = vnoise3(vec3(cs, rr)).x + 0.55 * vnoise3(vec3(cs * 2.1, rr * 1.7) + 7.0).x;
      float core = smoothstep(0.07, 0.0, abs(vnoise3(vec3(cs * 1.5, rr * 0.8) + 3.0).x)) * 0.5;
      float head = smoothstep(0.80, 0.70, cn) * smoothstep(0.62, 0.70, cn);
      float Ipen = mix(0.62, 0.80, hasU) + gOK * (0.30 * fil - 0.12 * core + 0.10 * head * (fil + 0.5));   // pores: darker, plain
      float Iumb = 0.24 + 0.06 * vnoise3(X * 0.7 + 2.0).x;
      vec2 wu = worley(Nb * 2300.0, uTime / 1500.0);     // umbral dots
      Iumb += 0.45 * (1.0 - smoothstep(0.03, 0.17, wu.x)) * step(0.6, WH);
      float Im = mix(mix(1.0, Ipen, Pn), Iumb, Um);
      spot = mix(spot, Im, aF); P = Pn * aF;
    }
  }
  // granulation: convection cells ~1 Mm across (Principles of Heliophysics 9.1), hot rising centres, cool narrow lanes;
  // brightness contrast ~15% at 550 nm at disc centre, weakening toward the limb. The strong field of spots and pores
  // stops it (inside the penumbra), and it shrinks and weakens in plage.
  float aG = smoothstep(0.75, 0.25, fw * 600.0) * (1.0 - P) * smoothstep(0.80, 0.95, spot);
  if (aG > 0.0) {
    // granules ~1-1.4 Mm across, rounded and irregular: the cells' centres wander, and the sampling point is carried by
    // slower, larger flows (mesogranulation), its lanes roughened at ~0.1 Mm
    vec3 p = Nb * 600.0;
    float tt = uTime / 900.0;
    p += 0.65 * vnoise3(p * 0.55 + vec3(0.0, 0.0, tt)) + 0.25 * vnoise3(p * 1.6 + vec3(tt, 3.1, 0.0)) + 0.07 * vnoise3(p * 6.0 - tt);
    vec2 w = worley(p, uTime / 600.0); float hg = WH;
    float r = w.x / max(w.y, 1e-4);                         // 0 at a granule's centre, 1 on the lane between two
    // Temperature at tau = 1 (radiative MHD models such as MURaM; DKIST and SST images): hot rising granules, brightest
    // inside and cooler toward their edges, with fine structure; cool sinking lanes ~0.1-0.2 Mm wide, sharp-edged,
    // widest where three granules meet; a few of the largest granules grow a dark centre before they split
    // ("exploding"); magnetic bright points, ~0.1-0.2 Mm, sit in some lanes. Contrast at 550 nm: ~15% rms.
    float lane = smoothstep(0.83, 0.97, r);
    float fine = vnoise3(p * 4.1 + tt * 3.0).x + 0.5 * vnoise3(p * 9.3 - tt * 2.0).x;
    float gT = 110.0 + 90.0 * (hg - 0.5) - 110.0 * smoothstep(0.25, 0.85, r) + 45.0 * fine;
    gT -= step(0.94, hg) * 160.0 * (1.0 - smoothstep(0.05, 0.4, r));
    float lT = -300.0 - 110.0 * fract(hg * 7.3) - 50.0 * fine;
    vec2 wb = worley(p * 0.7 + vec3(17.0), uTime / 600.0);
    float bp = (1.0 - smoothstep(0.035, 0.09, wb.x)) * lane * step(0.6, WH);
    T += aG * sqrt(mu) * (mix(gT, lT, lane) + 600.0 * bp);
  }
  // the supergranular network (~20-30 Mm): magnetic bright points gather in its lanes; seen as faint faculae toward the limb
  float aS = smoothstep(0.08, 0.02, fw * 25.0);
  if (aS > 0.0) { vec2 w = worley(Nb * 25.0, 0.0); B += aS * 60.0 * (1.0 - smoothstep(0.0, 0.10, w.y - w.x)); }
  // faculae: the hot walls of magnetic flux tubes, seen sideways near the limb (Wilson depression; Yeo et al. 2013)
  float fac = clamp(B / 400.0, 0.0, 1.0) * smoothstep(1.0, 0.25, mu) * (0.4 + 0.6 * smoothstep(0.0, 0.3, mu));
  T += 260.0 * fac;
  // sunspots: the observed intensity ratio at 617 nm read as a cooler layer, I ~ exp(-hc / lambda k T): umbrae ~4000 K
  if (spot < 0.999) T = 1.0 / (1.0 / T - log(spot) / 23320.0);
  if (uSunVis == 1) return uSunL * solarCT(planckLum(T) / planckLum(6104.0));      // 6104 K: the quiet centre (tau = mu = 1)
  return uSunL * texture(uPlanck, vec2((T - 2000.0) / 8000.0, 0.5)).rgb;
}

// ---- detail finer than the mission maps - GENERATED, and labelled so on the page: fresh craters in a power-law size
// distribution (N(>D) ~ D^-2; depth/diameter 0.2, raised rims and ejecta falling as r^-3: Pike 1977, Melosh 1989) and
// regolith roughness, faded in only where the map's texels are larger than the screen's pixels and only below the
// sizes the map itself resolves, so it never overrides what a spacecraft saw
uniform vec4 uDet;            // x: map texel (km), y: kind (0 none, 1 airless rock, 2 Mars, 3 icy, 4 gas giant, 5 cloud deck), z: strength
vec3 craters(vec3 X, float D, float seed, float dens, inout float bright) {
  float cs = 2.6 * D, R = length(X); vec3 q = X / cs, i = floor(q), g = vec3(0.0);
  for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = i + vec3(float(x), float(y), float(z)), h = hashm(c + seed);
    if (h.z > 0.5 * dens) continue;
    vec3 cp = normalize((c + 0.1 + 0.8 * h) * cs) * R;     // the crater's centre, on the surface
    float Rc = 0.5 * D * (0.55 + 0.45 * h.x); vec3 v = X - cp; float r = length(v), rr = r / Rc;
    if (rr > 3.0 || r < 1e-6) continue;
    float age = fract(h.y * 7.31), soft = mix(0.35, 1.0, age);   // older craters are shallower, their rims worn
    float depth = 0.2 * 2.0 * Rc * soft, rim = 0.036 * 2.0 * Rc * soft;
    float dh = rr < 1.0 ? 2.0 * depth * rr / Rc : -3.0 * rim * pow(rr, -4.0) / Rc;
    dh += rim * -2.0 * (rr - 1.0) / 0.0225 * exp(-(rr - 1.0) * (rr - 1.0) / 0.0225) / Rc;   // the raised rim
    g += dh * v / r;
    if (age > 0.85 && rr < 1.6) bright += 0.10 * (1.0 - smoothstep(0.0, 1.6, rr)) * (age - 0.85) / 0.15;   // fresh: brighter ejecta
  }
  return g;
}
vec3 bumps(vec3 X, float s) {                              // gradient of a smooth noise height field (slopes ~0.1)
  float e = 0.35 * s; vec3 a = X / s;
  float h0 = vnoise3(a).x, hx = vnoise3(a + vec3(0.35, 0.0, 0.0)).x, hy = vnoise3(a + vec3(0.0, 0.35, 0.0)).x, hz = vnoise3(a + vec3(0.0, 0.0, 0.35)).x;
  return vec3(hx - h0, hy - h0, hz - h0) / e * s * 0.35;
}
// ---- giant planets: cloud structure finer than the map - GENERATED, carried by the measured flow. Between the jets the
// clouds are drawn out into east-west streaks and curled into eddies (shear ~1e-5 /s: Voyager, Cassini, Juno); round a
// long-lived vortex (Jupiter's Great Red Spot, uVort: centre and size measured on the map) the streaks run with the
// anticyclonic flow and spiral slowly in, calm at its core and fastest in the collar (~150 m/s: Simon et al. 2018).
// Returns a shift of the map lookup (uv) - which draws the map's own colours out into filaments - and a brightness change.
uniform vec4 uVort; uniform vec2 uGasA;
uniform vec4 uWind4[23]; uniform float uWindT;   // zonal wind (m/s) every 2 deg of latitude from -90; seconds the bands have been carried
float zonalWind(float latDeg) { float fi = clamp((latDeg + 90.0) / 2.0, 0.0, 90.0); int i = int(floor(fi)); int j = min(i + 1, 90); return mix(uWind4[i / 4][i % 4], uWind4[j / 4][j % 4], fi - float(i)); }      // uGasA.x: strength (Jupiter 1, Saturn ~0.5); y: streak elongation
float ridge(float n) { return 1.0 - abs(2.0 * n); }       // 0..1, sharp crests where the noise crosses zero
// turbulent mixing folds the clouds into thin interleaved filaments of different colours (Juno, Cassini ISS): the
// lookup is shifted across the flow by a softened sawtooth of a flow-aligned noise, so each filament carries the colour
// of a neighbouring band and its edges stay sharp however close the camera comes
float saw(float n) { float f = fract(n) - 0.5; return f * smoothstep(0.5, 0.40, abs(f)) / 0.45; }
vec3 gasDetail(vec3 X, vec2 uv, float lat, float px, float tex) {
  float R = length(X), cl = max(cos(lat), 0.02);
  float kmU = 2.0 * PI * R * cl, kmV = PI * R;
  // the vortex frame: km east and north of its centre, scaled by its semi-axes
  float du = uv.x - uVort.x; du -= floor(du + 0.5);
  vec2 dkm = vec2(du * kmU * uMap.y, -(uv.y - uVort.y) * kmV);
  vec2 e = uVort.z > 0.0 ? dkm / uVort.zw : vec2(9.0);
  float rho = length(e), wv = 1.0 - smoothstep(1.15, 1.7, rho);
  float th = atan(e.y, e.x) + 3.6 * rho;                   // streaks spiral in
  float am = 0.5 * (uVort.z + uVort.w);
  vec2 rad = rho > 1e-3 ? normalize(e / uVort.zw) : vec2(1.0, 0.0), tan2 = vec2(-rad.y, rad.x);
  vec2 shift = vec2(0.0); float br = 0.0, norm = 0.0, tw = uTime / 7200.0;
  for (int o = 0; o < 8; o++) {
    float sc = 3.0 * tex * exp2(-float(o));
    float w = smoothstep(1.3, 3.0, sc / px); if (w <= 0.0) break;
    float a = exp2(-float(o) * 0.6);
    // zonal: x, y as they are (east-west), the latitude arc stretched (north-south fine), curled by a slower warp
    vec3 Z = vec3(X.x, X.y, lat * R * uGasA.y) / sc;
    Z += 1.2 * vnoise3(Z * 0.3 + vec3(float(o) * 3.1, tw, 0.0)) + 0.35 * vnoise3(Z * 0.9 + 5.0);
    vec3 nz = vnoise3(Z + float(o) * 7.7);
    vec2 sz = vec2(0.3 * nz.z, saw(nz.x * 2.2));
    float bz = 0.55 * (ridge(nz.y * 1.6) - 0.55) + 0.45 * nz.z;
    float bv = 0.0; vec2 sv = vec2(0.0);
    if (wv > 0.0) {                                      // round the vortex: slow along the flow, fast across it
      vec3 Vp = vec3(cos(th), sin(th), 0.0) * (rho * am / (2.6 * sc)) + vec3(0.0, 0.0, rho * am / sc);
      Vp += 1.3 * vnoise3(Vp * 0.3 + 11.0) + 0.45 * vnoise3(Vp * 1.1 + 2.0);
      vec3 nv = vnoise3(Vp + float(o) * 5.3);
      sv = rad * saw(nv.x * 2.2) + tan2 * 0.6 * nv.z;
      bv = (0.55 * (ridge(nv.y * 1.6) - 0.55) + 0.45 * nv.z) * mix(0.4, 1.0, smoothstep(0.15, 0.7, rho));   // a calmer core
      vec2 cw = worley(X / (0.9 * sc) + float(o) * 3.3, 0.0);             // small convective puffs (Juno)
      bv += 0.35 * (smoothstep(0.55, 0.15, cw.x) - 0.3) * smoothstep(0.3, 0.9, rho);
    }
    shift += w * a * sc * mix(sz, sv, wv);
    br += w * a * mix(bz, bv, wv); norm += a;
  }
  float f = smoothstep(1.4, 3.0, tex / px) * uGasA.x;
  shift *= 1.1 * f / sqrt(max(norm, 1.0));
  return vec3(shift.x * uMap.y / kmU, -shift.y / kmV, 0.75 * f * br / sqrt(max(norm, 1.0)));
}
// perturbs the body-frame normal Nb (and the brightness) at body-fixed point X (km); px: the pixel's footprint (km)
vec3 surfaceDetail(vec3 X, vec3 Nb, float px, float dens, inout float bright) {
  int kind = int(uDet.y + 0.5); if (kind == 0 || kind == 4 || kind == 5 || uDet.x <= 0.0) return Nb;
  float tex = uDet.x; if (tex < 1.6 * px) return Nb;       // the map is already as sharp as the screen
  vec3 g = vec3(0.0);
  float crat = kind == 2 ? 0.45 : kind == 3 ? 0.8 : 1.0;   // Mars: fewer, eroded craters; icy moons: softer
  for (int o = 0; o < 6; o++) {
    float D = 3.0 * tex * exp2(-float(o));
    float w = smoothstep(2.0, 5.0, D / px); if (w <= 0.0) break;
    g += w * crat * craters(X, D, float(o) * 17.0, dens, bright);
  }
  for (int o = 0; o < 3; o++) {
    float sc = tex * exp2(-float(o) * 1.3);
    float w = smoothstep(1.5, 4.0, sc / px); if (w <= 0.0) break;
    g += w * (kind == 2 ? 1.6 : 1.0) * bumps(X, sc);
    bright += w * 0.04 * vnoise3(X / sc + 9.0).x;
  }
  g -= Nb * dot(g, Nb);                                    // keep the slope tangent to the surface
  return normalize(Nb - g * uDet.z);
}

void main() {
  vec3 rd = normalize(vW);
  // ray -> ellipsoid in the body frame, scaled to a unit sphere
  mat3 Mt = transpose(uM);
  vec3 ob = Mt * (-uC) / uRad, db = Mt * rd / uRad;
  float a = dot(db, db), b = dot(ob, db);
  vec3 pm = ob - db * (b / a); float h2 = 1.0 - dot(pm, pm);
  float tHit = -1.0;
  if (h2 >= 0.0) { float th = sqrt(h2 / a), tm = -b / a; tHit = tm - th; if (tHit < 0.0) tHit = tm + th < 0.0 ? -1.0 : -2.0; }
  vec3 V = -rd, L = normalize(uSun - uC);
  vec3 col = vec3(0.0); float alpha = 1.0; float depthT = -1.0;
  if (tHit > 0.0) {
    vec3 P = rd * tHit, Pb = ob + db * tHit, X = Pb * uRad;
    vec3 Nb = normalize(Pb / uRad), Nw = normalize(uM * Nb);
    L = normalize(uSun - P);
    float lat = asin(clamp(X.z / length(X), -1.0, 1.0)), lon = atan(X.y, X.x);
    vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI);
    depthT = tHit;
    // texture-space derivatives that do not jump at the date line
    vec2 gx = dFdx(uv), gy = dFdy(uv);
    { vec2 u2 = vec2(fract(uv.x + 0.5), uv.y), gx2 = dFdx(u2), gy2 = dFdy(u2); if (dot(gx2, gx2) + dot(gy2, gy2) < dot(gx, gx) + dot(gy, gy)) { gx = gx2; gy = gy2; } }
    if (uPhoto == 6) { col = sunSurface(Nb, Nw, V, uv, gx, gy); alpha = 0.0; }
    else {
      vec3 alb = uColF; float waterA = -1.0; bool got = false;      // uColF: the map's mean colour while its tiles load
      vec2 uvA = uv;
      float gB = 0.0;
      vec3 Xw = X;
      // the bands move: each latitude carried east or west by its measured zonal wind (System III) for uWindT seconds -
      // the jets slide past each other and shear what lies between them. The Great Red Spot keeps its own place (its
      // drift is in the map's longitudes), the flow passing round it
      if (uWindT != 0.0 && uDet.y > 3.5 && uDet.y < 4.5) {
        float R = length(X), cl = max(cos(lat), 0.05), vm = 0.0;
        if (uVort.z > 0.0) { float du = uv.x - uVort.x; du -= floor(du + 0.5); vec2 e = vec2(du * 2.0 * PI * R * cl * uMap.y, -(uv.y - uVort.y) * PI * R) / uVort.zw; vm = 1.0 - smoothstep(1.05, 1.5, length(e)); }
        float dl = zonalWind(lat * 57.29578) * uWindT / 1000.0 / (R * cl) * (1.0 - vm);   // radians east
        uvA.x = fract(uvA.x - uMap.y * dl / (2.0 * PI));
        float c = cos(dl), s = sin(dl); Xw = vec3(c * X.x + s * X.y, -s * X.x + c * X.y, X.z);
      }
      if (uDet.y > 3.5 && uDet.y < 4.5 && uDet.x > 0.0) {   // generated: cloud structure finer than the map (gasDetail)
        float px = length(fwidth(X));
        if (uDet.x > 1.4 * px) { vec3 gd = gasDetail(Xw, uv, lat, px, uDet.x); uvA += gd.xy; gB = gd.z; gx *= 0.5; gy *= 0.5; }
      }
      if (uVtA.w == 1) { vec4 t = vtLook(uPtA, uVtA, uAtC, uvA, gx, gy); if (t.x >= 0.0) { alb = (uGray == 1 ? t.rrr : t.rgb) * uCol; got = true; if (uWaterA == 1) waterA = t.a; else if (uWaterA == 2) waterA = clamp(2.0 - 2.0 * t.a, 0.0, 1.0); } }
      if (!got && uHasTex == 1) { vec3 t = texLook(uTex, uv); alb = (uGray == 1 ? t.rrr : t) * uCol; }
      alb *= 1.0 + gB;
      if (uDet.y > 4.5) {                                  // generated: the faint texture of a cloud deck (contrast ~2% in visible light)
        float px = length(fwidth(X)), v = 0.0, amp = 0.0;
        for (int o = 0; o < 5; o++) {
          float sc = 400.0 * exp2(-float(o) * 1.6), w = smoothstep(1.5, 4.0, sc / px);
          v += w * vnoise3(X / sc * vec3(0.45, 0.45, 1.6) + float(o) * 3.7).x * exp2(-float(o) * 0.35); amp += w;
        }
        // convection cells where the Sun is overhead (Venus Express VMC, Titov et al. 2012)
        float sub = smoothstep(0.55, 0.9, dot(Nw, normalize(uSun - P)));
        if (sub > 0.0 && px < 8.0) { vec2 w = worley(X / 28.0, 0.0); v += sub * smoothstep(8.0, 2.0, px) * (smoothstep(0.0, 0.25, w.y - w.x) - 0.6) * 0.8; }
        alb *= 1.0 + 0.035 * v;
      }
      // relief from the elevation model: tangent-space normal map (east, north, up)
      vec3 N = Nw;
      if (uHasNrm == 1 || uVtN.w == 1) {
        vec4 tn = uVtN.w == 1 ? vtLook(uPtN, uVtN, uAtD, uv, gx, gy) : vec4(-1.0);
        vec3 nt = (tn.x >= 0.0 ? tn.rgb : uHasNrm == 1 ? texLook(uNrm, uv) : vec3(0.5, 0.5, 1.0)) * 2.0 - 1.0; nt.xy *= uNrmS;
        vec3 zb = vec3(uM[2]); vec3 east = normalize(cross(zb, Nw)); if (length(cross(zb, Nw)) < 1e-4) east = normalize(uM * vec3(0.0, 1.0, 0.0));
        vec3 north = cross(Nw, east); N = normalize(east * nt.x + north * nt.y + Nw * max(nt.z, 0.05));
      }
      if (uDet.y > 0.5 && uDet.y < 3.5) {                  // generated detail below the map's resolution (see uDet)
        // dark plains (lunar maria, young lava) carry fewer craters than bright old highlands
        float px = length(fwidth(X)), br = 0.0, rel = dot(alb, vec3(0.2126, 0.7152, 0.0722)) / max(uDet.w, 1e-3);
        vec3 Nd = surfaceDetail(X, Nb, px, mix(0.35, 1.0, smoothstep(0.55, 1.15, rel)), br);
        if (Nd != Nb) { vec3 dn = uM * Nd - Nw; N = normalize(N + dn); alb *= 1.0 + br; }
      }
      float mu0 = dot(N, L), mu = max(dot(N, V), 0.0), mu0g = dot(Nw, L), ph = acos(clamp(dot(L, V), -1.0, 1.0));
      float cl5 = 0.0;                                     // Earth's cloud cover here (for the city lights)
      vec3 shv = eclipse(P) * ringShadow(P, L) * smoothstep(-0.02, 0.06, mu0g);
      vec3 Ev = uE * shv; float E = uE * shv.r;
      vec3 rad = vec3(0.0);
      float m0 = max(mu0, 0.0);
      // light from the parent planet on the night side (earthshine on the Moon, Jupiter-light on Io, Saturn-light on its moons)
      vec3 Lps = normalize(uPS - P); float mps = max(dot(N, Lps), 0.0) * smoothstep(-0.05, 0.05, dot(Nw, Lps));
      vec3 psh = uPSC * (uPSE * mps / PI);
      if (uPhoto == 0 || uPhoto == 1) {                    // Lunar-Lambert (McEwen 1991) with an opposition surge
        float Lp = uPhoto == 0 ? lunarL(ph) : 0.35; float h = uPhoto == 0 ? 0.06 : 0.10, B0 = uPhoto == 0 ? 0.45 : 0.25;
        float surge = 1.0 + B0 / (1.0 + tan(ph * 0.5) / h);
        float IF = (Lp * 2.0 * m0 / (m0 + mu + 1e-4) + (1.0 - Lp) * m0) * surge;
        rad = alb * uAlb * (IF * Ev / PI + psh);
      } else if (uPhoto == 2 || uPhoto == 3 || uPhoto == 4) {  // Minnaert (giant planets, cloud decks, Titan's haze)
        float IF = pow(m0, uK) * pow(max(mu, 1e-3), uK - 1.0);
        // on the night side and near the terminator, the rings' own light (ringshine), a few per cent of sunlight
        float rs = mu0g < 0.25 ? ringShine(P, N, L) * uE * (1.0 - smoothstep(0.0, 0.25, mu0g)) : 0.0;
        rad = alb * uAlb * (IF * Ev / PI + psh + rs * vec3(0.98, 0.92, 0.84) / PI);
      } else if (uPhoto == 5) {                            // Earth: land, oceans with sun glint, clouds, city lights
        float water = waterA >= 0.0 ? waterA : uHasSpec == 1 ? texLook(uSpec, uv).r : 0.0;
        vec3 surf = alb * uAlb * m0 * E / PI;
        vec3 H = normalize(L + V); float nh = max(dot(Nw, H), 0.0), nv = max(dot(Nw, V), 1e-3), nl = max(dot(Nw, L), 0.0);
        float r2 = 0.13 * 0.13, a2 = r2 * r2, dd = nh * nh * (a2 - 1.0) + 1.0, D = a2 / (PI * dd * dd);
        float F = 0.02 + 0.98 * pow(1.0 - max(dot(H, V), 0.0), 5.0), G = 1.0 / (1.0 + sqrt(1.0 + a2 * (1.0 - nv * nv) / (nv * nv)));
        surf += water * vec3(D * F * G / (4.0 * nv) * E * smoothstep(0.0, 0.05, nl));
        float cl = 0.0;
        if (uHasCloud == 1 || uVtC.w == 1) {
          float pxk = length(fwidth(X)), core, core2;
          cl = cloudDetail(cloudAt(uv, gx, gy), X, pxk, core);
          // the shadow a cloud casts on the ground (clouds ~8 km high), shifted along the sun direction
          vec3 Lb = Mt * L; vec2 sh2 = vec2(-Lb.y, Lb.z) * 0.0013 / max(mu0g, 0.15);
          vec3 Xs = X + (Lb - Nb * dot(Lb, Nb)) * (8.0 / max(mu0g, 0.15));
          float cs = cloudDetail(cloudAt(uv + vec2(sh2.x / max(cos(lat), 0.05) / (2.0 * PI), -sh2.y / PI), gx, gy), Xs, pxk, core2);
          surf *= 1.0 - 0.75 * cs;
          vec3 cloudRad = vec3(0.92) * core * (0.6 * m0 + 0.4 * m0 * 2.0 / (m0 + mu + 1e-3) * 0.5) * E / PI * 1.15;
          surf = mix(surf, cloudRad, cl);
        }
        cl5 = cl;
        rad = surf;
      }
      // sunlight that reaches the ground through the atmosphere (reddened at the terminator)
      if (uAtm == 1) { vec3 pg = P - uC; float rg = max(length(pg), uA0.x);
        rad *= uHasLUT == 1 ? trLUT(rg, max(dot(pg, L) / length(pg), 0.0)) : exp(-extinct(sunDepth(pg, L))); }
      // city lights (VIIRS Black Marble) on the night side: emitted at the ground, so not dimmed by the sunlight's path
      // (the view path's own extinction is applied with the rest below); clouds over a city scatter most of its light
      if (uPhoto == 5 && (uHasNight == 1 || uVtL.w == 1)) {
        float dark = 1.0 - smoothstep(-0.12, 0.02, mu0g);
        if (dark > 0.0) rad += nightAt(uv, gx, gy) * uNightS * dark * (1.0 - 0.85 * cl5);
      }
      col = rad; alpha = 0.0;
    }
  }
  // the Sun in an EUV channel: the corona past the limb (both halves of the line of sight, so twice the limb's column)
  if (uPhoto == 6 && uSunMode == 1 && uSunHs > 0.0 && tHit <= 0.0) {
    float a2 = dot(db, db), tm = -dot(ob, db) / a2; vec3 pc = ob + db * tm; float bR = length(pc);
    float Hr = uSunHs / 696000.0;
    // SDO's own image of the corona above the limb, where the Sun is seen from within ~12-30 deg of the direction SDO saw
    // it from (in the Sun's turning frame: it fades as the Sun turns away, ~13 deg a day)
    vec3 oc = normalize(ob);
    float wv = uHasLimb == 1 ? smoothstep(0.866, 0.978, dot(oc, uLimbO)) : 0.0;
    if (tm <= 0.0 || bR > max(1.0 + 12.0 * Hr, wv > 0.0 ? uLimbR : 1.0)) discard;
    vec3 Nf = pc / bR; float latf = asin(clamp(Nf.z, -1.0, 1.0)), lonf = atan(Nf.y, Nf.x);
    vec2 uvf = vec2(fract(uMap.y * (lonf * 57.29578 - uMap.x) / 360.0), 0.5 - latf / PI);
    float s2 = Nf.z * Nf.z, dl = (14.713 - 2.396 * s2 - 1.787 * s2 * s2 - 14.1844) * uSunDt / 360.0;
    uvf.x = fract(uvf.x - dl * uMap.y);
    vec2 g1 = dFdx(uvf), g2 = dFdy(uvf);
    vec4 t = uVtA.w == 1 ? vtLook(uPtA, uVtA, uAtC, uvf, g1, g2) : vec4(-1.0);
    vec3 I = t.x >= 0.0 ? t.rgb : vec3(0.0);
    float x = 1.0 / Hr, col1 = sqrt(2.0 * PI * bR * x) * exp(-(bR - 1.0) * x);
    vec3 Ic = uSunE * I * col1 / chapman(x, 1.0);
    if (wv > 0.0 && bR < uLimbR) {
      // position angle from solar north toward east, as on SDO's images (north up, east left), and height above the limb
      vec3 q = pc / bR, Np = vec3(0.0, 0.0, 1.0) - oc * oc.z; Np = dot(Np, Np) > 1e-8 ? normalize(Np) : vec3(1.0, 0.0, 0.0);
      vec3 Wp = cross(Np, oc);
      float pa = atan(-dot(q, Wp), dot(q, Np)) / (2.0 * PI);
      vec2 uvL = vec2(fract(pa), clamp((bR - 1.0) / (uLimbR - 1.0), 0.0, 1.0)), u2 = vec2(fract(pa + 0.5), uvL.y);
      vec2 g1 = dFdx(uvL), g2 = dFdy(uvL), h1 = dFdx(u2), h2 = dFdy(u2);
      if (dot(h1, h1) + dot(h2, h2) < dot(g1, g1) + dot(g2, g2)) { g1 = h1; g2 = h2; }
      vec3 Io = uSunE * textureGrad(uLimb, uvL, g1, g2).rgb;
      Ic = mix(Ic, Io, wv * (1.0 - smoothstep(uLimbR - 0.03, uLimbR, bR)));
    }
    o = vec4(min(Ic * uPre, vec3(6.0e4)), 1.0); gl_FragDepth = 1.0; return;
  }
  // atmosphere along the view ray (also outside the disc: the limb glow)
  if (uAtm == 1 && tHit != -2.0) {
    vec3 ro = -uC; vec2 ta = raySphere(ro, rd, uA0.y);
    if (ta.y > 0.0) {
      float t0 = max(ta.x, 0.0), t1 = ta.y; if (tHit > 0.0) t1 = min(t1, tHit);
      if (t1 > t0) { vec3 T; vec3 S = scatter(ro, rd, t0, t1, L, T) * uE * uAtmS;
        if (tHit > 0.0) col = col * T + S; else { col = S; alpha = dot(T, vec3(0.3333)); depthT = -1.0; } }
      else if (tHit <= 0.0) discard;
    } else if (tHit <= 0.0) discard;
  } else if (tHit <= 0.0) discard;
  o = vec4(min(col * uPre, vec3(6.0e4)), alpha);
  gl_FragDepth = depthT > 0.0 ? logDepth(depthT) : 1.0;
}`;

// ---- planetary rings: radial optical-depth profile, single scattering on the lit and unlit faces, the planet's shadow
const VS_RING = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec2 aP;
uniform vec3 uC; uniform vec3 uE1; uniform vec3 uE2; uniform float uRout;
uniform int uFull; uniform vec3 uCR, uCU, uCF; uniform vec2 uTan;   // close to the ring plane: a full-screen pass, rays cut the plane
out vec3 vW;
void main() {
  if (uFull == 1) { vW = uCF + uCR * aP.x * uTan.x + uCU * aP.y * uTan.y; gl_Position = vec4(aP, 0.0, 1.0); return; }
  vW = uC + (uE1 * aP.x + uE2 * aP.y) * uRout; gl_Position = project(vW);
}`;
const FS_RING = GLSL_HEAD + `
in vec3 vW; out vec4 o;
uniform vec3 uC; uniform vec3 uN; uniform vec2 uR; uniform sampler2D uTau; uniform sampler2D uRCol;
uniform vec3 uSun; uniform float uE; uniform mat3 uM; uniform vec3 uRad; uniform float uOpac; uniform float uPre;
uniform sampler2D uTauHi; uniform int uHasHi;   // ~1 km profile and its averages: rows 0-15 65536 samples, 16-23 32768, 24-27 16384, 28-29 8192
uniform vec2 uNear;                              // the particle field is drawn one by one inside uNear.x..y km of the camera (0: off)
uniform float uTime; uniform vec2 uSpk;          // time (s); spokes: strength, and Saturn's magnetic-field rotation phase
uniform int uFull;
float hg(float g, float c) { return (1.0 - g * g) / pow(max(1e-4, 1.0 + g * g - 2.0 * g * c), 1.5); }
float tauLv(float x, int L) {
  int n = 65536 >> L, row0 = L == 0 ? 0 : L == 1 ? 16 : L == 2 ? 24 : 28;
  float fi = clamp(x * float(n) - 0.5, 0.0, float(n - 1)); int i0 = int(fi), i1 = min(i0 + 1, n - 1);
  float a = texelFetch(uTauHi, ivec2(i0 & 4095, row0 + (i0 >> 12)), 0).r, b = texelFetch(uTauHi, ivec2(i1 & 4095, row0 + (i1 >> 12)), 0).r;
  return mix(a, b, fi - float(i0));
}
// optical depth at x (0..1 across the rings) for a pixel spanning g: the 4096-sample profile and its mip levels when a
// pixel covers more than ~18 km, the 1-km profile (or its averages) when it covers less
float tauAt(float x, float g) {
  float lo = textureGrad(uTau, vec2(clamp(x, 0.0, 1.0), 0.5), vec2(g, 0.0), vec2(0.0)).r;
  if (uHasHi == 0) return lo;
  float L = log2(max(g * 65536.0, 1e-3));
  if (L >= 4.0) return lo;
  float Lc = max(L, 0.0); int l0 = int(floor(Lc)); float f = Lc - float(l0);
  float t0 = tauLv(x, l0), t1 = l0 + 1 >= 4 ? lo : tauLv(x, l0 + 1);
  return mix(t0, t1, f);
}
vec3 rhash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
float rnoise(vec3 p) {
  vec3 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(rhash(i).x, rhash(i + vec3(1, 0, 0)).x, u.x), mix(rhash(i + vec3(0, 1, 0)).x, rhash(i + vec3(1, 1, 0)).x, u.x), u.y),
             mix(mix(rhash(i + vec3(0, 0, 1)).x, rhash(i + vec3(1, 0, 1)).x, u.x), mix(rhash(i + vec3(0, 1, 1)).x, rhash(i + vec3(1, 1, 1)).x, u.x), u.y), u.z);
}
void main() {
  vec3 Q = vW;
  // (a huge quad seen from just above it loses its near part to the rasterizer's precision: there, each pixel's ray is cut
  // with the plane instead)
  if (uFull == 1) { vec3 rd = normalize(vW); float dn = dot(rd, uN), t = abs(dn) > 1e-9 ? dot(uC, uN) / dn : -1.0; Q = rd * max(t, 0.0); if (t <= 0.0) Q = rd * 1e12; }
  vec3 rel = Q - uC; float r = length(rel);
  float x = (r - uR.x) / (uR.y - uR.x), g = max(abs(dFdx(x)), abs(dFdy(x)));   // radial footprint of the pixel
  if (x < -g || x > 1.0 + g) discard;
  vec2 tc = vec2(clamp(x, 0.0, 1.0), 0.5);
  float edge = smoothstep(-g, g, x) * (1.0 - smoothstep(1.0 - g, 1.0 + g, x));
  float tau = tauAt(x, g) * uOpac * edge; vec4 rc = textureGrad(uRCol, tc, vec2(g, 0.0), vec2(0.0));
  vec3 V = -normalize(Q), L = normalize(uSun - Q);
  // ring-plane directions here: outward and prograde (the rings turn counterclockwise seen from the north)
  vec3 er = normalize(rel - uN * dot(rel, uN)), ep = cross(uN, er);
  // self-gravity wakes (A ring and outer B ring): ~60 m clumps canted ~21 deg from the orbital direction; looking along
  // them, the eye sees through the gaps between them - the rings' azimuthal brightness asymmetry (Colwell et al. 2006,
  // Hedman et al. 2007). Here as their averaged effect on the optical depth along the line of sight
  float rk = r;
  float wk = 0.32 * smoothstep(122300.0, 123500.0, rk) * (1.0 - smoothstep(133000.0, 136700.0, rk)) + 0.16 * smoothstep(108000.0, 112000.0, rk) * (1.0 - smoothstep(116500.0, 117500.0, rk));
  if (wk > 0.0) {
    vec3 wa = normalize(ep * 0.934 - er * 0.358), Vp = V - uN * dot(V, uN);
    float lv = length(Vp);
    if (lv > 1e-4) { float c = dot(Vp / lv, wa); tau *= 1.0 + wk * (1.0 - 2.0 * c * c) * (1.0 - abs(dot(V, uN))); }
  }
  // near the camera the particles themselves are drawn (05f_ringp.js): the averaged sheet gives way to them
  if (uNear.y > 0.0) tau *= smoothstep(uNear.x, uNear.y, length(Q));
  float mu = abs(dot(uN, V)), mu0 = abs(dot(uN, L));
  bool lit = dot(uN, V) * dot(uN, L) > 0.0;
  float c = dot(L, V);                                       // cos of the scattering angle from the sun to the eye = -cos(phase)
  float ph = acos(clamp(c, -1.0, 1.0));
  // ring particles: big icy blocks scatter backwards; fine dust (rc.a) forwards
  float P = mix(1.0 + 1.2 * exp(-ph / 0.5), 6.0 * hg(0.75, -c), rc.a);
  // spokes in the B ring (seasonal: near equinox, 2025): radial smudges of charged dust that turn with Saturn's magnetic
  // field (10.56 h) and shear out; dark in back-scattered light, bright looking toward the Sun - GENERATED (their
  // places are not known); strongest on the morning side, where they form
  if (uSpk.x > 0.0 && rk > 99000.0 && rk < 118000.0) {
    float ang = atan(dot(er, cross(uN, vec3(1.0, 0.0, 0.0))), dot(er, vec3(1.0, 0.0, 0.0) - uN * uN.x));
    float pm = ang - uSpk.y + (rk - 108000.0) * 2.2e-6 * (1.0 - 0.0);
    float sp = rnoise(vec3(cos(pm) * 9.0, sin(pm) * 9.0, rk / 9000.0)) * rnoise(vec3(cos(pm) * 31.0, sin(pm) * 31.0, rk / 2500.0 + 5.0));
    sp = smoothstep(0.30, 0.55, sp) * smoothstep(99000.0, 104000.0, rk) * (1.0 - smoothstep(114000.0, 118000.0, rk));
    vec3 Ls = normalize(uSun - uC); float lt = dot(er, normalize(Ls - uN * dot(Ls, uN)));                 // 1 at noon
    float dawn = dot(cross(uN, er), normalize(Ls - uN * dot(Ls, uN)));    // > 0 on the morning side
    sp *= uSpk.x * smoothstep(-0.3, 0.6, dawn) * smoothstep(-0.9, -0.2, lt + 0.4);
    P = P * (1.0 - 0.35 * sp) + 3.0 * sp * hg(0.6, -c);
  }
  float w0 = 0.55;
  mu = max(mu, 1e-3); mu0 = max(mu0, 1e-3);
  float IF;
  // the lit face: a clumpy layer (wakes and their gaps, Colwell et al. 2006), not a uniform one - the denser part covers more
  // of the ring where the optical depth is higher, so the brightness keeps following it even when the Sun is low (a
  // uniform layer would saturate and show no structure)
  if (lit) {
    float fd = clamp(0.5 + 0.28 * log(max(tau, 1e-4) / 0.6), 0.15, 0.92), td = tau / max(fd, 0.15) * 0.85, tt = tau * 0.15;
    float sm = 1.0 / mu0 + 1.0 / mu;
    IF = w0 * P / 4.0 * mu0 / (mu0 + mu) * (fd * (1.0 - exp(-td * sm)) + (1.0 - fd) * (1.0 - exp(-tt * sm)));
  }
  else IF = abs(mu - mu0) < 1e-3 ? w0 * P / 4.0 * tau / mu * exp(-tau / mu) : w0 * P / 4.0 * mu0 / (mu - mu0) * (exp(-tau / mu) - exp(-tau / mu0));
  // the planet's shadow on the rings (an ellipsoid between the point and the Sun)
  mat3 Mt = transpose(uM); vec3 ob = Mt * (Q - uC) / uRad, db = Mt * L / uRad;
  float aa = dot(db, db), bb = dot(ob, db); vec3 pm = ob - db * (bb / aa);
  float shadow = (bb < 0.0 && dot(pm, pm) < 1.0) ? smoothstep(0.97, 1.0, sqrt(dot(pm, pm))) : 1.0;
  vec3 col = rc.rgb * max(IF, 0.0) * uE * shadow / PI;
  float T = exp(-tau / mu);
  o = vec4(min(col * uPre, vec3(6.0e4)), T);
  gl_FragDepth = logDepth(length(Q));
}`;

// ---- points: stars (at infinity), and distant bodies too small to resolve
const VS_STAR = GLSL_HEAD + `
layout(location = 0) in vec3 aD; layout(location = 1) in vec2 aMC;
uniform mat4 uVPr; uniform float uPxSr; uniform float uGain; uniform sampler2D uBB; uniform float uMagLim;
out vec3 vC; out float vS;
void main() {
  if (aMC.x > uMagLim) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  vec4 p = uVPr * vec4(aD, 0.0); p.z = p.w * 0.9999999;
  float E = pow(10.0, -0.4 * (aMC.x + 26.74));             // irradiance relative to the Sun's at 1 AU
  float T = 4600.0 * (1.0 / (0.92 * aMC.y + 1.7) + 1.0 / (0.92 * aMC.y + 0.62));
  vec3 c = texture(uBB, vec2((log(T / 2000.0) / log(20.0) * 255.0 + 0.5) / 256.0, 0.5)).rgb;
  vC = c * E / uPxSr * uGain; vS = 0.7;
  gl_PointSize = 7.0; gl_Position = p;
}`;
const FS_POINT = `#version 300 es
precision highp float; in vec3 vC; in float vS; out vec4 o;
void main() { vec2 d = gl_PointCoord - 0.5; float r2 = dot(d, d) * 49.0; float w = exp(-0.5 * r2 / (vS * vS)) / (2.0 * 3.14159265 * vS * vS); o = vec4(min(vC * w, vec3(6.0e4)), 1.0); }`;
const VS_DOT = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aW; layout(location = 1) in vec3 aC;
uniform float uSize;
out vec3 vC; out float vS;
void main() { vC = aC; vS = 0.7; gl_PointSize = uSize; gl_Position = project(aW); }`;

// ---- the sky behind everything: the Milky Way (an all-sky map in Galactic coordinates) and the solar corona
const FS_SKY = GLSL_HEAD + `
in vec2 vUV; out vec4 o;
uniform vec3 uR; uniform vec3 uU; uniform vec3 uF; uniform vec2 uTan; uniform sampler2D uMW; uniform mat3 uGal; uniform float uMWG; uniform int uHasMW;
uniform vec3 uSunDir; uniform float uSunD; uniform float uCorL; uniform float uPre;
uniform sampler2D uCorS; uniform int uHasCorS; uniform mat3 uSunMt; uniform float uOcc;
// the corona's 3D shape from the day's magnetic model: angular distance (rad) from the current sheet at the source surface
float corS(vec3 b) {
  float lat = asin(clamp(b.z, -1.0, 1.0)), lon = atan(b.y, b.x);
  return texture(uCorS, vec2(fract(lon / (2.0 * PI) + 0.5), 0.5 - lat / PI)).r * 1.2;
}
float hsh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float plumes(vec3 b) {                                       // fine radial rays in the coronal holes
  vec2 q = vec2(atan(b.y, b.x) * 40.0, asin(clamp(b.z, -1.0, 1.0)) * 40.0); vec2 i = floor(q), f = fract(q); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 n = vUV * 2.0 - 1.0; vec3 d = normalize(uF + uR * n.x * uTan.x + uU * n.y * uTan.y);
  vec3 c = vec3(0.0);
  if (uHasMW == 1) {
    vec3 g = uGal * d; float l = atan(g.y, g.x), b = asin(clamp(g.z, -1.0, 1.0));
    vec2 uv = vec2(fract(0.5 - l / (2.0 * PI)), 0.5 - b / PI);
    c = textureLod(uMW, uv, 0.0).rgb * uMWG;
  }
  // the corona: sunlight scattered by free electrons (K) and dust (F), by impact parameter p of the line of sight
  // (Baumbach 1937, in units of the mean brightness of the solar disc); seen only when the disc itself is hidden
  // (beyond ~20 solar radii the dust term is the zodiacal light: 1e-13 of the disc at 1 AU, as observed)
  float ct = dot(d, uSunDir);
  float p = uSunD * (ct > 0.0 ? sqrt(max(0.0, 1.0 - ct * ct)) : 1.0) / 695700.0;
  if (p > 1.0) {
    float Kc = 1.425 * pow(p, -7.0) + 2.565 * pow(p, -17.0), Fc = 0.0532 * pow(p, -2.5);   // electrons (K), dust (F)
    float m = 1.0;
    // its shape: the line of sight integrated through an electron density n(r) (Baumbach-Allen) shaped by the day's
    // potential-field model - dense helmet streamers along the current sheet (wide at their base, narrowing to stalks
    // above 2.5 solar radii), coronal holes at ~1/4 of that, with plumes - each element weighted by Thomson scattering
    // (1 + cos^2 of the scattering angle, sunlight falling off as 1/r^2). The result rescales Baumbach's mean profile.
    if (uHasCorS == 1 && ct > 0.0 && p < 14.0) {
      vec3 S = uSunDir * uSunD, C0 = d * (ct * uSunD), q0 = (C0 - S) / 695700.0;
      float L = sqrt(max(1.0, 196.0 - p * p)), th0 = atan(L / p), num = 0.0, den = 0.0;
      for (int k = 0; k < 28; k++) {
        float th = th0 * (2.0 * (float(k) + 0.5) / 28.0 - 1.0), s = p * tan(th), w = p / (cos(th) * cos(th));
        vec3 y = q0 + d * s; float r = length(y);
        float n = 2.99 * pow(r, -16.0) + 1.55 * pow(r, -6.0) + 0.036 * pow(r, -1.5);
        float g = n * w * (1.0 + (s / r) * (s / r)) / (r * r);
        vec3 b = uSunMt * (y / r);
        float dh = corS(b), wd = mix(0.09, 0.6, exp(-(r - 1.0) / 0.9));
        float f = 0.25 * (0.55 + 0.9 * plumes(b)) + 1.45 * exp(-(dh / wd) * (dh / wd));
        num += g * f; den += g;
      }
      m = num / max(den, 1e-30);
    }
    float sh = ct > 0.0 ? 1.0 : 0.5 + 0.5 * (1.0 + ct);
    float I = Kc * m + Fc * (0.75 + 0.25 * m);
    // the coronagraph view is shown as coronagraph images are: through a radial filter that takes out most of the steep
    // fall with height (a thousandfold from 1.1 to 4 solar radii), so streamers and plumes stay visible far out
    if (uOcc > 0.0) I *= 0.070 / (Kc + Fc) * pow(p / 1.6, -1.2);
    c += uCorL * 1e-6 * I * vec3(1.0, 0.97, 0.93) * sh;
  }
  if (uOcc > 0.0 && ct > 0.0 && p < uOcc) c = vec3(0.0);    // a coronagraph's occulting disc
  o = vec4(min(c * uPre, vec3(6.0e4)), 1.0);
}`;

// ---- orbits (line strips, camera-relative)
const VS_LINE = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP;
uniform vec3 uO; uniform float uFadeR;
out float vF; out vec3 vP;
void main() { vec3 w = uO + aP; vF = smoothstep(uFadeR * 0.5, uFadeR * 3.0, length(w)); vP = w; gl_Position = project(w); }`;
// depth per fragment from the interpolated position: a segment millions of km long that passes behind a planet stays hidden
const FS_LINE = GLSL_HEAD + `
in float vF; in vec3 vP; out vec4 o; uniform vec3 uCol; void main() { o = vec4(uCol * vF, 1.0); gl_FragDepth = logDepth(length(vP)); }`;

// ---- small bodies: ~1.6 million asteroids and comets on Kepler orbits, solved on the GPU every frame
const VS_AST = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in float aA;                          // semi-major axis (AU)
layout(location = 1) in vec4 aE;                           // e, i/pi, node/2pi, perihelion/2pi
layout(location = 2) in float aM;                          // mean anomaly at JD0 / 2pi
layout(location = 3) in vec2 aHC;                          // 8 H, class
uniform float uDJ; uniform vec3 uCam; uniform float uPxSr; uniform float uGain; uniform float uShow;
uniform vec3 uTint[14];
out vec3 vC; out float vS;
void main() {
  float a = aA, e = aE.x, inc = aE.y * PI, O = aE.z * 2.0 * PI, w = aE.w * 2.0 * PI, H = aHC.x / 8.0;
  float n = 0.01720209895 / (a * sqrt(a));
  float M = mod(aM * 2.0 * PI + n * uDJ, 2.0 * PI), E = e < 0.8 ? M : PI;
  for (int k = 0; k < 10; k++) { E -= (E - e * sin(E) - M) / (1.0 - e * cos(E)); }
  float xp = a * (cos(E) - e), yp = a * sqrt(max(0.0, 1.0 - e * e)) * sin(E);
  float cO = cos(O), sO = sin(O), ci = cos(inc), si = sin(inc), cw = cos(w), sw = sin(w);
  vec3 p = vec3((cO * cw - sO * sw * ci) * xp + (-cO * sw - sO * cw * ci) * yp, (sO * cw + cO * sw * ci) * xp + (-sO * sw + cO * cw * ci) * yp, sw * si * xp + cw * si * yp) * 149597870.7;
  vec3 wv = p - uCam;
  float r = length(p) / 149597870.7, d = max(length(wv) / 149597870.7, 1e-9);
  float ph = acos(clamp(dot(normalize(p), normalize(wv)), -1.0, 1.0)), th = tan(ph * 0.5);
  // H, G magnitude system (Bowell et al. 1989), G = 0.15
  float P1 = exp(-3.33 * pow(th, 0.63)), P2 = exp(-1.87 * pow(th, 1.22));
  float m = H + 5.0 * log(r * d) / log(10.0) - 2.5 * log(0.85 * P1 + 0.15 * P2 + 1e-9) / log(10.0);
  float Eir = pow(10.0, -0.4 * (m + 26.74));
  vC = uTint[int(aHC.y)] * (Eir / uPxSr * uGain + uShow); vS = 0.7;
  gl_PointSize = 5.0; gl_Position = project(wv);
}`;

// ---- post: exposure (eye adaptation), bloom, filmic tone curve
const FS_COPY = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS; void main() { o = texture(uS, vUV); }`;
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
void main() { vec3 c = texture(uS, vUV).rgb; float l = min(dot(c, vec3(0.2126, 0.7152, 0.0722)), 50.0); o = vec4(log(l + 1e-12), 1.0, 0.0, 1.0); }`;
const FS_ADAPT = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uL, uPrev; uniform float uK, uLvl;
void main() { vec2 m = textureLod(uL, vec2(0.5), uLvl).rg; float cur = m.x / max(m.y, 1e-6), prev = texture(uPrev, vec2(0.5)).r; o = vec4(mix(prev, cur, uK), 0.0, 0.0, 1.0); }`;
const FS_TONE = `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS, uBl; uniform float uBias, uBloom, uKey, uLa, uPre, uCon, uFilm;
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
void main() {
  float ex = uKey / exp(uLa) * exp2(uBias) / uPre;          // the scene was written pre-exposed by uPre
  vec3 c = mix(texture(uS, vUV).rgb, texture(uBl, vUV).rgb, uBloom) * ex;
  // a steeper curve about mid-grey where the subject asks for it (the Sun close up, shown as solar telescopes show it)
  if (uCon != 1.0) { float l = max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-9); c *= uKey * pow(l / uKey, uCon) / l; }   // on luminance: hues stay as they are
  // far past white, colour runs out as it does on film: overexposed light (a sunlit limb behind city lights) goes white
  { float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l), 0.7 * smoothstep(1.2, 8.0, l)); }
  // a filmic curve for scenes, or - for the Sun's disc in visible light, as through a solar filter - a camera's linear
  // response with a short shoulder, so the limb darkening keeps its measured proportions
  vec3 lc = mix(c, 0.9 + 0.1 * (1.0 - exp(-(c - 0.9) / 0.1)), step(0.9, c));
  c = mix(lc, aces(c), uFilm);
  c = mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  o = vec4(c, 1.0);
}`;
