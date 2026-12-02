// ---------------------------------------------------------------- shared GLSL: geometry, frequencies, the maps, bar, dust, light
const MAPS_GLSL = `
const float HIN = ${MAPS.in.toFixed(3)}, HOUT = ${MAPS.out.toFixed(3)}, LLO = ${MAPS.LO.toFixed(2)}, LHI = ${MAPS.HI.toFixed(2)}, TMX = ${MAPS.TMAX.toFixed(2)};
const float TXIN = ${(2 * MAPS.in / MAPN).toFixed(6)}, TXOUT = ${(2 * MAPS.out / MAPN).toFixed(6)};     // kpc per texel
`;
const COMMON = `${LOGMAP ? '#define LOGMAP' : ''}
precision highp float; precision highp sampler3D;
uniform sampler2D uFreq, uBB, uLin, uLout, uTin, uTout, uBarS; uniform sampler3D uNoise;
uniform float uT, uDust, uTurb, uDustK, uNucG;   // time (Myr), dust on/off, small-scale turbulence (0 far .. 1 close), dust scale, the nucleus's glow
const float MYR = 1.0227e-3, PI = 3.14159265;
const float OMP = ${OMP.toFixed(2)}, OMB = ${OMB.toFixed(2)}, BAR0 = ${BAR0.toFixed(5)}, R0 = ${R0.toFixed(4)};
${MAPS_GLSL}
vec4 freq(float R) { return texture(uFreq, vec2((clamp(R, 0.0, 30.0) * 10.0 + 0.5) / ${NT}.0, 0.5)); }
// Galactocentric azimuth beta: 0 toward the Sun, increasing in the direction of rotation (Reid et al. 2019);
// display frame: x toward l = 270 deg, y from the Sun to the centre, z to the north Galactic pole
vec2 polar(float R, float b) { return R * vec2(-sin(b), -cos(b)); }
float betaOf(vec2 p) { return atan(-p.x, -p.y); }
vec2 rotB(vec2 p, float db) { float c = cos(db), s = sin(db); return vec2(p.x * c + p.y * s, -p.x * s + p.y * c); }
float sech2(float x) { float e = exp(-2.0 * abs(x)); return 4.0 * e / ((1.0 + e) * (1.0 + e)); }
// the warp of the outer disc (Chen et al. 2019, classical Cepheids): z_w = 0.060 (R - 7.72)^1.33 sin(beta - 17.5 deg) kpc
// (ESA's edge-on view has the same: +1.3 kpc at l = 90 deg and -1.4 kpc at l = 270 deg, 18 kpc out)
float warpZ(float R, float b) { return R > 7.72 ? 0.060 * pow(R - 7.72, 1.33) * sin(b - 0.3054) : 0.0; }
// the bar frame: x along the bar (its near end at beta = 27 deg now, Wegg et al. 2015), rotating at Omega_b
vec2 barFrame(vec2 p) { vec2 q = rotB(p, -(BAR0 + OMB * MYR * uT)); return vec2(-q.y, q.x); }
// the bar and bulge: McMillan's bulge law on triaxial ellipsoids, a box/peanut lobe (X shape), and the thin long bar
float barRhoB(vec2 b, float z) {              // Msun / pc^3, in the bar's frame
  float ax = abs(b.x), ay = abs(b.y), az = abs(z);
  float re = sqrt(b.x * b.x + (b.y / 0.52) * (b.y / 0.52) + (z / 0.46) * (z / 0.46));
  float rho = 98.4 / pow(1.0 + re / 0.075, 1.8) * exp(-(re / 2.1) * (re / 2.1));
  float peanut = exp(-pow((az - 0.34 * min(ax, 1.6)) / (0.22 + 0.08 * ax), 2.0)) * exp(-pow(ax / 1.8, 2.0)) * exp(-pow(ay / 0.6, 2.0));
  float longbar = exp(-ay / 0.42 - az / 0.18) * smoothstep(0.8, 2.2, ax) * (1.0 - smoothstep(4.4, 5.2, ax));
  return rho + 2.6 * peanut + 0.32 * longbar;
}
float barRho(vec3 p) { return barRhoB(barFrame(p.xy), p.z); }
// the nuclear stellar disc (R ~ 150 pc, h ~ 45 pc, 1e9 Msun; Launhardt et al. 2002, Sormani et al. 2022) and the nuclear star
// cluster (2.5e7 Msun, r_eff 4.2 pc, flattened q = 0.7; Schoedel et al. 2014, Neumayer et al. 2020), Msun/pc^3
float nucRho(vec3 p) {
  float R = length(p.xy) * 1000.0, z = p.z * 1000.0, r = sqrt(R * R + (z / 0.7) * (z / 0.7));
  float nsd = 1e9 / (4.0 * PI * 90.0 * 90.0 * 45.0) * exp(-R / 90.0 - abs(z) / 45.0) * (1.0 - exp(-pow(R / 20.0, 2.0)) * 0.6);
  float nsc = 2.5e7 * 0.5 / (PI * 4.2 * 4.2 * 4.2) / (pow(r / 4.2 + 0.05, 1.8) * pow(1.0 + r / 4.2, 2.2)) * 0.35;
  return nsd + nsc;
}
// ---- the maps: ESA's Gaia-based face-on Milky Way, its light without the dust (Lsun(V)/pc^2) and the dust's face-on
// optical depth tau_V. At time t the bar region has turned with the bar (Omega_b) and the disc with its spiral pattern (Omega_p).
vec2 mapQ(vec2 p) { float w = 1.0 - smoothstep(3.6, 5.4, length(p)); return rotB(p, -mix(OMP, OMB, w) * MYR * uT); }
vec2 uvOf(vec2 q, float h) { return vec2(0.5 + q.x / (2.0 * h), 0.5 - q.y / (2.0 * h)); }
vec3 lightTex(sampler2D s, vec2 uv, float lod) {
#ifdef LOGMAP
  return pow(vec3(10.0), LLO + textureLod(s, uv, lod).rgb * (LHI - LLO));
#else
  return textureLod(s, uv, lod).rgb;
#endif
}
float tauTex(sampler2D s, vec2 uv, float lod) { float a = textureLod(s, uv, lod).r; return a * a * TMX; }
vec4 mapAt(vec2 q, float fp) {              // fp: the footprint (kpc) the sample stands for
  vec2 a = abs(q); float m = max(a.x, a.y);
  if (m > HOUT) return vec4(0.0);
  float wi = 1.0 - smoothstep(HIN - 0.45, HIN - 0.05, m);
  vec4 o = vec4(0.0);
  if (wi < 1.0) { vec2 uv = uvOf(q, HOUT); float l = log2(max(fp / TXOUT, 1.0)); o = vec4(lightTex(uLout, uv, l), tauTex(uTout, uv, l)); }
  if (wi > 0.0) { vec2 uv = uvOf(q, HIN); float l = log2(max(fp / TXIN, 1.0)); o = mix(o, vec4(lightTex(uLin, uv, l), tauTex(uTin, uv, l)), wi); }
  return o;
}
float youngOf(vec3 c) { return clamp((c.b / max(c.r, 1e-6) - 0.75) / 0.6, 0.0, 1.0); }    // the blue share: young stars
// the model's face-on light of the discs (Lsun/pc^2; thin M/L 1.4, thick 3.0; inside the bar the disc's stars are the bar's)
float discSig(float R) { return (640.0 * exp(-R / 2.5) + 61.0 * exp(-R / 3.02)) * smoothstep(1.2, 3.4, R); }
float barSig(vec2 p) { vec2 b = barFrame(p) / 12.0 + 0.5; return (b.x < 0.0 || b.y < 0.0 || b.x > 1.0 || b.y > 1.0) ? 0.0 : texture(uBarS, b).r; }
// light of the stars, Lsun(V) per pc^3: the map's light shared between the discs (thin and thick exponential layers, the
// young stars in a thinner one) and the bar/bulge (its own 3-D shape), so that seen from above it adds up to the map
uniform float uFP;                            // share of the light carried by the drawn star particles
uniform vec4 uRes;                            // focus (xyz) and radius of the region whose bright stars are drawn one by one
uniform float uResF;                          // the share of the old stars' light those stars carry
vec3 lightRho(vec3 p, vec4 m) {
  float R = length(p.xy); if (R > 21.0) return vec3(0.0);
  float b = betaOf(p.xy), z = p.z - warpZ(R, b);
  float yf = 0.55 * youngOf(m.rgb);
  float gold = 0.88 * sech2(z / 0.60) / 1.20 + 0.12 * sech2(z / 1.80) / 3.60;     // per kpc: isothermal sheets, scale heights 0.3 and 0.9 kpc
  float gy = sech2(z / 0.13) / 0.26;
  float sd = discSig(R), sb = 0.0, rb = 0.0;
  if (R < 6.2) { sb = barSig(p.xy); rb = barRho(p) / 2.2; }
  vec3 c = m.rgb * (rb + sd * mix(gold, gy, yf) * 1e-3) / max(sb + sd, 1e-3);
  if (R < 0.4) c += nucRho(p) / 1.6 * vec3(1.05, 0.98, 0.9) * smoothstep(0.4, 0.25, R) * uNucG;   // the nucleus, M/L ~ 1.6 (among its stars, they are drawn one by one)
  float res = uResF * (1.0 - smoothstep(0.8 * uRes.w, uRes.w, length(p - uRes.xyz)));
  return (1.0 - uFP) * (1.0 - res * (1.0 - yf)) * c;
}
// dust: tau_V per kpc. The map's face-on depth spread over a thin layer (a core of FWHM 0.17 kpc, the dark lane of ESA's
// edge-on view, and a wispy layer) that flares outward; up close, lognormal turbulence (supersonic turbulence gives a
// lognormal density, Vazquez-Semadeni 1994) carries the structure below the map's pixels, carried round by rotation
float dustRho(vec3 p, vec4 m) {
  float R = length(p.xy); if (R > 21.0 || m.a <= 0.0) return 0.0;
  float b = betaOf(p.xy), z = p.z - warpZ(R, b);
  float fl = R > R0 ? exp((R - R0) / 9.0) : 1.0, h = 0.095 * fl;
  float g = 0.8 * sech2(z / (2.0 * h)) / (4.0 * h) + 0.2 * sech2(z / (0.36 * fl)) / (0.72 * fl);
  if (R < 0.3) g = mix(sech2(z / 0.04) / 0.08, g, smoothstep(0.15, 0.3, R));      // the central molecular zone: a thin layer
  float d = m.a * g;
  if (uTurb > 0.001) {
    vec3 q = p; q.xy = rotB(q.xy, -freq(R).x * MYR * uT);
    float n = texture(uNoise, q * 6.1).r + 0.6 * texture(uNoise, q * 23.3 + 0.37).g + 0.35 * texture(uNoise, q * 71.0 + 0.71).r - 0.97;
    float s = 1.1 * uTurb; d *= exp(s * n / 0.195 - 0.5 * s * s);     // n has a standard deviation of 0.195: unit-variance lognormal
  }
  return d * uDustK;
}
`;

// per-star extinction: the dust between the camera and the star, sampled densely around the mid-plane crossing
const LOS = `
const vec3 RED = vec3(0.83, 1.0, 1.21);       // A_lambda / A_V at the R, G, B primaries (Cardelli et al. 1989, R_V = 3.1)
float losTau(vec3 a, vec3 b, int N) {
  vec3 d = b - a; float L = length(d); if (L < 1e-9) return 0.0;
  // only the part of the line inside the dusty disc (R < 21 kpc, |z| < 2 kpc) is sampled
  float t0 = 0.0, t1 = 1.0;
  if (abs(d.z) > 1e-9) { float ta = (-2.0 - a.z) / d.z, tb = (2.0 - a.z) / d.z; t0 = max(t0, min(ta, tb)); t1 = min(t1, max(ta, tb)); }
  else if (abs(a.z) > 2.0) return 0.0;
  float A = dot(d.xy, d.xy), B = dot(a.xy, d.xy), Cc = dot(a.xy, a.xy) - 441.0, D = B * B - A * Cc;
  if (A > 1e-12) { if (D <= 0.0) return 0.0; float sq = sqrt(D); t0 = max(t0, (-B - sq) / A); t1 = min(t1, (-B + sq) / A); }
  if (t1 <= t0) return 0.0;
  float dz = d.z * (t1 - t0);
  float tc = abs(d.z) > 1e-9 ? clamp(-a.z / d.z, t0, t1) : 0.5 * (t0 + t1);
  float lam = clamp(0.12 / max(abs(d.z), 1e-6), 0.004 * (t1 - t0), 50.0);
  float s0 = asinh((t0 - tc) / lam), s1 = asinh((t1 - tc) / lam), tau = 0.0;
  for (int i = 0; i < 12; i++) { if (i >= N) break;
    float s = mix(s0, s1, (float(i) + 0.5) / float(N)), t = tc + lam * sinh(s);
    vec3 q = a + d * t; tau += dustRho(q, mapAt(mapQ(q.xy), clamp(0.02 * L, 0.004, 0.2))) * lam * cosh(s) * (s1 - s0) / float(N); }
  return tau * L;
}`;
