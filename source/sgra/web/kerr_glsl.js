// Sgr A* on the GPU: the same equations as the reference code (source/sgra/kerr.py and riaf.py), in single precision.
// Shared by the Sgr A* module page and the Milky Way engine. Units: G = c = M = 1; frequencies in Hz, lengths in GM/c^2.
//
// Geodesics: Hamiltonian H = 1/2 g^{mu nu} p_mu p_nu in Cartesian Kerr-Schild form, g^{mu nu} = eta^{mu nu} - f l^mu l^nu,
// integrated with chart spin s = -a and p_T = -1: the past-directed ray of the hole of spin +a in OUTGOING Kerr-Schild
// coordinates (regular on the past horizon a backward-traced ray approaches; see kerr.py). Fourth-order Runge-Kutta,
// step h = eps r / max(1, |dx/dlambda|). Tested in P2-BH-KERR (shadow edge vs Bardeen 1973, a second code, invariants).
// Plasma: RIAF of Broderick et al. (2009), n_e = n0 r^-1.1 exp(-cot^2 theta / 2), T_e = T0 r^-0.84,
// B^2/8pi = n_e m_p c^2 / (6 r beta). Flow: Keplerian outside the ISCO, plunging inside with the ISCO's E and L, normalized
// at (r, theta) (W4-05); with uSub = 1, mixed with free fall as Pu, Akiyama & Asada (2016) do (W4-06). Emission: thermal synchrotron of Leung, Gammie & Noble (2011), averaged over pitch angles (8-point
// Gauss-Legendre); absorption by Kirchhoff's law; the transfer is accumulated as brightness temperature at the observed
// frequency, T_b = sum exp(-tau) S (1 - exp(-dtau)), S = (T_e / E_f) x / (e^x - 1), x = h nu_f / k T_e, E_f = nu_f / nu_obs.
// In these units no intermediate quantity leaves the range of a 32-bit float.
const KERR_GLSL = `
uniform float uA, uRh, uRisco, uEisco, uLisco;
uniform float uEps, uRout, uResc;
uniform int uMaxSteps;
uniform float uFlow, uN0, uT0, uBetaP, uNu, uL, uC2n, uTurb, uTime;
uniform float uSub, uSubA, uSubB;   // uSub = 1: sub-Keplerian flow of Pu, Akiyama & Asada (2016) with alpha = uSubA, beta = uSubB (W4-06)
uniform float uDisc, uDiscROut;      // uDisc = 1: an opaque thin disc in the equatorial plane from the ISCO to uDiscROut (W4-07); 0 elsewhere
float gDiscR = 0.0, gDiscEf = 0.0;   // set by kTrace when a ray ends on the disc (fate 2): hit radius, nu_fluid / nu_camera
const float GLMU[8] = float[8](0.019855072, 0.101666761, 0.237233795, 0.408282679, 0.591717321, 0.762766205, 0.898333239, 0.980144928);
const float GLSN[8] = float[8](0.999802869, 0.994818511, 0.971452586, 0.912855549, 0.806145528, 0.646674351, 0.439314685, 0.198282424);
const float GLW[8] = float[8](0.050614268, 0.111190517, 0.156853323, 0.181341892, 0.181341892, 0.156853323, 0.111190517, 0.050614268);

float ksR(vec3 X, float s, out float sq) {
  float w = dot(X, X) - s * s;
  sq = sqrt(w * w + 4.0 * s * s * X.z * X.z);
  return sqrt(0.5 * (w + sq));
}
// dX/dlambda and dp/dlambda (spatial covariant p, constant p_T = pt) for chart spin s
void kRhs(vec3 X, vec3 p, float pt, float s, out vec3 dX, out vec3 dP, out float r) {
  float sq; r = ksR(X, s, sq);
  float r2 = r * r, ra = r2 + s * s;
  float Ax = r * X.x + s * X.y, Ay = r * X.y - s * X.x;
  vec3 l = vec3(Ax / ra, Ay / ra, X.z / r);
  float iDn = 1.0 / (r2 * r2 + s * s * X.z * X.z);
  float f = 2.0 * r2 * r * iDn;
  float L = -pt + dot(l, p);
  vec3 rg = vec3(r * X.x / sq, r * X.y / sq, X.z * ra / (r * sq));
  float dfdr = 2.0 * r2 * iDn * (3.0 * s * s * X.z * X.z - r2 * r2) * iDn;
  vec3 fg = dfdr * rg; fg.z -= 4.0 * r2 * r * iDn * s * s * X.z * iDn;
  vec3 t = 2.0 * r * rg / (ra * ra);
  float dLx = p.x * ((rg.x * X.x + r) / ra - Ax * t.x) + p.y * ((rg.x * X.y - s) / ra - Ay * t.x) + p.z * (-X.z * rg.x / r2);
  float dLy = p.x * ((rg.y * X.x + s) / ra - Ax * t.y) + p.y * ((rg.y * X.y + r) / ra - Ay * t.y) + p.z * (-X.z * rg.y / r2);
  float dLz = p.x * (rg.z * X.x / ra - Ax * t.z) + p.y * (rg.z * X.y / ra - Ay * t.z) + p.z * (1.0 / r - X.z * rg.z / r2);
  float fL = f * L;
  dX = p - fL * l;
  dP = 0.5 * L * L * fg + fL * vec3(dLx, dLy, dLz);
}
// covariant null momentum with p_T = pt along unit direction d at X (chart spin s)
vec3 kNull(vec3 X, vec3 d, float pt, float s) {
  float sq; float r = ksR(X, s, sq); float ra = r * r + s * s;
  vec3 l = vec3((r * X.x + s * X.y) / ra, (r * X.y - s * X.x) / ra, X.z / r);
  float f = 2.0 * r * r * r / (r * r * r * r + s * s * X.z * X.z), c = dot(l, d);
  float A = 1.0 - f * c * c, B = 2.0 * f * c * pt, C = -(1.0 + f) * pt * pt;
  return d * (-B + sqrt(B * B - 4.0 * A * C)) / (2.0 * A);
}
// the illustrative turbulence: a log-normal texture carried round by the flow for one local orbit at a time and
// cross-faded with a second copy half an orbit apart (so differential rotation winds it into spirals without limit)
float hash1(float n) { return fract(sin(n * 12.9898 + 4.1414) * 43758.5453); }
// 16 modes: azimuthal numbers 1-8 and radial wavenumbers 6-30 per e-fold, of the sign that makes trailing spirals in a
// flow turning in +phi, amplitudes falling as m^-0.8: filaments stretched along the flow, as shear makes them in GRMHD
// simulations (an earlier version allowed m up to 24 at any sign, which drew radial spokes); normalized to unit variance
float turbField(float lr, float ph, float mu, float seed) {
  float g = 0.0, w2 = 0.0;
  for (int k = 0; k < 16; k++) {
    float fk = float(k);
    float m = 1.0 + floor(hash1(fk + 1.0) * 8.0), q = 6.0 + hash1(fk + 7.0) * 24.0, c = (hash1(fk + 13.0) - 0.5) * 6.0;
    float A = pow(m, -0.8);
    g += A * cos(m * ph + q * lr + c * mu + 6.2831853 * hash1(fk * 3.1 + seed)); w2 += A * A;
  }
  return g * inversesqrt(0.5 * w2);
}
float turb(vec3 X, float r, float mu) {
  if (uTurb <= 0.0) return 1.0;
  float Om = 1.0 / (r * sqrt(r) + uA), tOrb = uTime * Om / 6.2831853, ph = atan(X.y, X.x), lr = log(r);
  float t0 = fract(tOrb), t1 = fract(tOrb + 0.5);
  float g0 = turbField(lr, ph - 6.2831853 * t0, mu, floor(tOrb) * 1.618);
  float g1 = turbField(lr, ph - 6.2831853 * t1, mu, floor(tOrb + 0.5) * 1.618 + 0.5);
  float w0 = sin(3.1415927 * t0), w1 = sin(3.1415927 * t1);
  float g = (w0 * g0 + w1 * g1) * inversesqrt(w0 * w0 + w1 * w1 + 1e-6);
  return exp(uTurb * g - 0.5 * uTurb * uTurb);
}
// photon energy in the fluid frame (nu_fluid / nu_camera) for the traced momentum; ok = flow timelike there
float kFluidE(vec3 X, vec3 p, float pt, float r, out bool ok, out float cth) {
  float a = uA; cth = clamp(X.z / r, -1.0, 1.0); float s2 = 1.0 - cth * cth;
  float Om, vr = 0.0;
  if (r >= uRisco) Om = 1.0 / (r * sqrt(r) + a);
  else {
    float D0 = r * r - 2.0 * r + a * a, gtt = -(1.0 - 2.0 / r), gtp = -2.0 * a / r, gpp = r * r + a * a + 2.0 * a * a / r, grr = r * r / D0;
    float det = gtp * gtp - gtt * gpp, Gtt = -gpp / det, Gtp = gtp / det, Gpp = -gtt / det, E = uEisco, L = uLisco;
    float ut = -Gtt * E + Gtp * L, up = -Gtp * E + Gpp * L, num = -1.0 - Gtt * E * E + 2.0 * Gtp * E * L - Gpp * L * L;
    Om = up / ut; vr = -sqrt(max(num, 0.0) / grr) / ut;
  }
  float S = r * r + a * a * cth * cth, D = r * r - 2.0 * r + a * a;
  float gtt = -(1.0 - 2.0 * r / S), gtp = -2.0 * a * r * s2 / S, gpp = (r * r + a * a + 2.0 * a * a * r * s2 / S) * s2, grr = S / D;
  float den = -(gtt + 2.0 * gtp * Om + gpp * Om * Om + grr * vr * vr);
  ok = den > 0.0 && r > uRh;
  if (!ok) return 0.0;
  float ut = inversesqrt(den), ur = ut * vr, up = ut * Om, ra = r * r + a * a;
  if (uSub > 0.5) {
    // u^r and Omega mixed with free fall from rest at infinity (u^r_ff = -sqrt(2 r (r^2 + a^2)) / Sigma, Omega_ff = 2 a r / A),
    // then u^t from u.u = -1 with u^r given; as kerr.flow_u_bl(r, theta, a, alpha, beta)
    float urm = ur + (1.0 - uSubA) * (-sqrt(2.0 * r * ra) / S - ur);
    float Omm = Om + (1.0 - uSubB) * (2.0 * a * r / (ra * ra - a * a * D * s2) - Om);
    float d0 = -(gtt + 2.0 * gtp * Omm + gpp * Omm * Omm);
    ok = d0 > 0.0;
    if (!ok) return 0.0;
    ut = sqrt((1.0 + grr * urm * urm) / d0); ur = urm; up = ut * Omm;
  }
  float uT = ut - 2.0 * r / D * ur, upo = up - a / D * ur;
  vec3 lo = vec3((r * X.x - a * X.y) / ra, (r * X.y + a * X.x) / ra, X.z / r);
  return -pt * uT + dot(p, vec3(lo.x * ur - X.y * upo, lo.y * ur + X.x * upo, lo.z * ur));
}
// K_2(x) from Abramowitz & Stegun 9.8.1-9.8.8 (checked against scipy in P2-BH-EHT: 1.2e-7)
float besselK2(float x) {
  float K0, K1;
  if (x <= 2.0) {
    float t = (x / 3.75) * (x / 3.75), y = x * x / 4.0, lg = log(x / 2.0);
    float I0 = 1.0 + t * (3.5156229 + t * (3.0899424 + t * (1.2067492 + t * (0.2659732 + t * (0.0360768 + t * 0.0045813)))));
    float I1 = x * (0.5 + t * (0.87890594 + t * (0.51498869 + t * (0.15084934 + t * (0.02658733 + t * (0.00301532 + t * 0.00032411))))));
    K0 = -lg * I0 - 0.57721566 + y * (0.42278420 + y * (0.23069756 + y * (0.03488590 + y * (0.00262698 + y * (0.00010750 + y * 0.0000074)))));
    K1 = lg * I1 + (1.0 / x) * (1.0 + y * (0.15443144 + y * (-0.67278579 + y * (-0.18156897 + y * (-0.01919402 + y * (-0.00110404 + y * -0.00004686))))));
  } else {
    float z = 2.0 / x, e = exp(-x) * inversesqrt(x);
    K0 = e * (1.25331414 + z * (-0.07832358 + z * (0.02189568 + z * (-0.01062446 + z * (0.00587872 + z * (-0.00251540 + z * 0.00053208))))));
    K1 = e * (1.25331414 + z * (0.23498619 + z * (-0.03655620 + z * (0.01504268 + z * (-0.00780353 + z * (0.00325614 + z * -0.00068245))))));
  }
  return K0 + 2.0 * K1 / x;
}
// absorption coefficient times GM/c^2 (per unit fluid-frame path in M) and source brightness temperature at (r, theta)
void kPlasma(float r, float cth, float Ef, float tx, out float aL, out float ST) {
  float s2 = max(1.0 - cth * cth, 1e-6);
  float ne = uN0 * pow(r, -1.1) * exp(-0.5 * cth * cth / s2) * tx;
  float Te = uT0 * pow(r, -0.84), th = Te * 1.68637005e-10;
  aL = 0.0; ST = 0.0;
  if (ne < 1.0 || th < 0.05) return;
  float B = sqrt(0.006296914553 * ne / (r * uBetaP)), nuc = 2799248.99 * B, nus0 = (2.0 / 9.0) * nuc * th * th, nuf = uNu * Ef;
  float sum = 0.0;
  for (int k = 0; k < 8; k++) {
    float X = nuf / (nus0 * GLSN[k]);
    float F = pow(sqrt(X) + 1.88774862 * pow(X, 1.0 / 6.0), 2.0) * exp(-pow(X, 1.0 / 3.0));
    sum += GLW[k] * F / X;
  }
  float x = 4.799243e-11 * nuf / Te, em1 = x < 1e-3 ? x * (1.0 + 0.5 * x) : exp(min(x, 80.0)) - 1.0;
  aL = uC2n * ne * em1 * sum / (besselK2(1.0 / th) * Ef * Ef) * uL;
  ST = Te / Ef * x / em1;
}
// trace one ray from (X, p, pt); returns brightness temperature (K) at uNu and the escape state
// fate: 1 captured, 0 escaped, 2 ended on the thin disc (uDisc = 1), -1 unfinished; p: direction of an escaped ray (chart Cartesian)
float kTrace(inout vec3 X, inout vec3 p, float pt, out float fate, out float tauOut) {
  float s = -uA, Tb = 0.0, tau = 0.0; fate = -1.0;
  for (int i = 0; i < 6000; i++) {
    if (i >= uMaxSteps) break;
    vec3 k1x, k1p, k2x, k2p, k3x, k3p, k4x, k4p; float r, rr;
    kRhs(X, p, pt, s, k1x, k1p, r);
    float h = uEps * r / max(1.0, length(k1x));
    kRhs(X + 0.5 * h * k1x, p + 0.5 * h * k1p, pt, s, k2x, k2p, rr);
    kRhs(X + 0.5 * h * k2x, p + 0.5 * h * k2p, pt, s, k3x, k3p, rr);
    kRhs(X + h * k3x, p + h * k3p, pt, s, k4x, k4p, rr);
    vec3 Xn = X + h / 6.0 * (k1x + 2.0 * k2x + 2.0 * k3x + k4x), pn = p + h / 6.0 * (k1p + 2.0 * k2p + 2.0 * k3p + k4p);
    if (uFlow > 0.5 && tau < 30.0) {
      vec3 Xm = 0.5 * (X + Xn), pm = 0.5 * (p + pn); float sqm; float rm = ksR(Xm, s, sqm);
      if (rm < uRout && rm > uRh + 0.02) {
        bool ok; float cth; float Ef = kFluidE(Xm, pm, pt, rm, ok, cth);
        if (ok && Ef > 0.0) {
          float aL, ST; kPlasma(rm, cth, Ef, turb(Xm, rm, cth), aL, ST);
          float dtau = aL * Ef * h;
          Tb += exp(-tau) * ST * (1.0 - exp(-dtau)); tau += dtau;
        }
      }
    }
    // the thin disc (W4-07): the first crossing of z = 0 between the ISCO and uDiscROut stops the ray (an opaque disc; inside
    // the ISCO the plane is empty and the ray goes on). Crossing point by linear interpolation within the step; the gas
    // there moves on the circular orbit (kFluidE with uSub = 0 at theta = pi/2: Omega = 1/(r^1.5 + a)).
    if (uDisc > 0.5 && X.z * Xn.z < 0.0) {
      float fc = X.z / (X.z - Xn.z);
      vec3 Xc = X + fc * (Xn - X), pc = p + fc * (pn - p); Xc.z = 0.0;
      float sqc; float rc = ksR(Xc, s, sqc);
      if (rc >= uRisco && rc <= uDiscROut) {
        bool okc; float cthc; float Efc = kFluidE(Xc, pc, pt, rc, okc, cthc);
        if (okc && Efc > 0.0) { gDiscR = rc; gDiscEf = Efc; fate = 2.0; X = Xc; p = pc; break; }
      }
    }
    vec3 Xo = X; X = Xn; p = pn;
    float sq2; float rn = ksR(X, s, sq2);
    if (rn < uRh) { fate = 1.0; break; }
    if (rn > uResc && dot(X, X - Xo) > 0.0) {
      // the direction at infinity: the ray's tangent here, turned toward the hole by the bending still to come beyond r,
      // (2/b)(1 - cos psi) to first order in M/r (psi: angle from the radial direction, b: impact parameter). The chord of
      // the last step, used before, jumped between neighbouring pixels and drew rings in the star field.
      vec3 dX, dP; float rr; kRhs(X, p, pt, s, dX, dP, rr);
      vec3 d = normalize(dX), rh = normalize(X); float cp = dot(d, rh); vec3 tw = rh - cp * d; float tl = length(tw);
      float b = max(rn * tl, 1e-3);
      if (tl > 1e-6) d = normalize(d - (2.0 / b) * (1.0 - cp) * tw / tl);
      fate = 0.0; p = d; break;
    }
  }
  tauOut = tau;
  return Tb;
}
`;
if (typeof module !== 'undefined') module.exports = { KERR_GLSL };
