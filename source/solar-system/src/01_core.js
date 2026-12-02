// The Solar System — a WebGL2 world built from mission data.
// Positions: VSOP87 / ELP / L1.2 via Astronomy Engine (D. Cross, MIT) for the Sun, planets, Pluto, the Moon and the
// Galilean moons; JPL mean elements for the other 456 moons; JPL Small-Body Database elements on Kepler orbits for
// asteroids and comets. Orientation: IAU WGCCRE 2015 rotation models (Archinal et al. 2018, NAIF pck00011).
// Frame: heliocentric J2000 ecliptic, kilometres, double precision on the CPU; the GPU only sees camera-relative values.
// Inside The Web Within the page is built into a host page, which passes EMB (its element, the start time, callbacks)
const EMBED = typeof EMB !== 'undefined' ? EMB : null;
const Q = new URLSearchParams(EMBED ? EMBED.query : location.search), TEST = Q.has('test');
const A = window.Astronomy;
const AU = 149597870.7, D2R = Math.PI / 180, R2D = 180 / Math.PI, EPS = 23.4392911 * D2R, CE = Math.cos(EPS), SE = Math.sin(EPS);
const LIGHT = 299792.458, J2000 = 2451545.0, FAR = 1e12;
const eqj2ecl = (x, y, z) => [x, y * CE + z * SE, -y * SE + z * CE];
const ecl2eqj = (x, y, z) => [x, y * CE - z * SE, y * SE + z * CE];
// --- vectors (double) and 3x3 matrices (row-major arrays)
const vadd = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], vsub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const vscl = (a, s) => [a[0] * s, a[1] * s, a[2] * s], vdot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const vcross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const vlen = (a) => Math.hypot(a[0], a[1], a[2]), vnorm = (a) => vscl(a, 1 / (vlen(a) || 1));
const mv = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
const mT = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
const mm = (a, b) => { const r = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]; return r; };
const rotX = (a) => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, -s, 0, s, c]; };
const rotZ = (a) => { const c = Math.cos(a), s = Math.sin(a); return [c, -s, 0, s, c, 0, 0, 0, 1]; };
const ECL_FROM_EQJ = rotX(-EPS);                        // v_ecl = Rx(-eps) v_eqj
const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
function kepler(M, e) { let E = e < 0.8 ? M : Math.PI; for (let k = 0; k < 30; k++) { const d = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E)); E -= d; if (Math.abs(d) < 1e-13) break; } return E; }

// --- time: the page keeps UTC milliseconds; Astronomy Engine converts to TT (and applies Delta T)
const T0 = Q.get('t') ? Date.parse(Q.get('t')) : Date.now();
const state = { t: T0, speed: 1, playing: true, frame: 0, sel: null };
const astroTime = (ms) => A.MakeTime(new Date(ms));

// --- IAU rotation models: body-fixed -> ecliptic J2000 rotation (Archinal et al. 2018; NAIF pck00011)
let ROT = {};
function rotModel(id) {
  const r = ROT[String(id)]; if (!r || !r.PM) return null;
  const sys = id >= 100 && id < 1000 ? Math.floor(id / 100) : 0, S = sys ? (ROT[String(sys)] || {}) : {}, ang = S.NUT_PREC_ANGLES || null;
  // the phase angles are polynomials in T of degree MAX_PHASE_DEGREE (Mars: 2, so three numbers per angle)
  const nd = (S.MAX_PHASE_DEGREE ? S.MAX_PHASE_DEGREE[0] : 1) + 1;
  return { ra: r.POLE_RA, dec: r.POLE_DEC, pm: r.PM, nra: r.NUT_PREC_RA, ndec: r.NUT_PREC_DEC, npm: r.NUT_PREC_PM, ang, nd };
}
function rotAngles(rm, tt) {                             // tt: days from J2000 (TT ~ TDB)
  const T = tt / 36525, d = tt;
  let ra = rm.ra[0] + rm.ra[1] * T + (rm.ra[2] || 0) * T * T, dec = rm.dec[0] + rm.dec[1] * T + (rm.dec[2] || 0) * T * T;
  let W = rm.pm[0] + rm.pm[1] * d + (rm.pm[2] || 0) * d * d;
  if (rm.ang) for (let i = 0, nd = rm.nd || 2; i < rm.ang.length / nd; i++) {
    const a = (rm.ang[nd * i] + rm.ang[nd * i + 1] * T + (nd > 2 ? rm.ang[nd * i + 2] * T * T : 0)) * D2R, s = Math.sin(a), c = Math.cos(a);
    if (rm.nra && i < rm.nra.length) ra += rm.nra[i] * s;
    if (rm.ndec && i < rm.ndec.length) dec += rm.ndec[i] * c;
    if (rm.npm && i < rm.npm.length) W += rm.npm[i] * s;
  }
  return { ra, dec, W };
}
function rotMatrix(rm, tt) {                             // columns: body x (prime meridian), y (90E), z (north pole) in ecliptic coordinates
  const { ra, dec, W } = rotAngles(rm, tt);
  return mm(ECL_FROM_EQJ, mm(rotZ((ra + 90) * D2R), mm(rotX((90 - dec) * D2R), rotZ(W * D2R))));
}
// a fixed spin for bodies without an IAU model (pole along the ecliptic north unless given)
function spinMatrix(periodH, tt, poleEcl) { const W = (tt * 24 / periodH) * 2 * Math.PI; return poleEcl ? mm(poleBasis(poleEcl), rotZ(W)) : rotZ(W); }
function poleBasis(z) { z = vnorm(z); const x = vnorm(vcross([0, 0, 1], z).some(Math.abs) ? vcross([0, 0, 1], z) : [1, 0, 0]), y = vcross(z, x); return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]; }

// --- ephemerides
const AE_NAME = { 199: 'Mercury', 299: 'Venus', 399: 'Earth', 499: 'Mars', 599: 'Jupiter', 699: 'Saturn', 799: 'Uranus', 899: 'Neptune', 999: 'Pluto', 301: 'Moon' };
function helioAE(id, at) { const v = A.HelioVector(AE_NAME[id], at); return eqj2ecl(v.x * AU, v.y * AU, v.z * AU); }
// heliocentric Kepler orbit from small-body elements (SBDB: J2000 ecliptic, degrees, AU, epoch JD TDB)
const GM_SUN_AU = 2.9591220828559115e-4;                // AU^3/day^2 (k^2)
function keplerHelio(el, jd) {
  const a = el.a, e = el.e, n = Math.sqrt(GM_SUN_AU / (a * a * a));
  const M = (el.ma * D2R + n * (jd - el.epoch)) % (2 * Math.PI), E = kepler(M, e);
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E);
  return orbitToEcl(xp, yp, el.i * D2R, el.om * D2R, el.w * D2R, AU);
}
function orbitToEcl(xp, yp, i, O, w, s) {
  const cO = Math.cos(O), sO = Math.sin(O), ci = Math.cos(i), si = Math.sin(i), cw = Math.cos(w), sw = Math.sin(w);
  const x = (cO * cw - sO * sw * ci) * xp + (-cO * sw - sO * cw * ci) * yp;
  const y = (sO * cw + cO * sw * ci) * xp + (-sO * sw + cO * cw * ci) * yp;
  const z = (sw * si) * xp + (cw * si) * yp;
  return [x * s, y * s, z * s];
}
// planetocentric position of a moon from JPL mean elements (a precessing ellipse in its reference plane)
function moonOffset(m, jd, planetPole) {
  const dt = jd - m.epochJD, ci = Math.cos(m.i * D2R);
  const dw = m.Pw ? Math.sign(5 * ci * ci - 1 || 1) * 360 / (m.Pw * 365.25) : 0;
  const dN = m.Pn ? -Math.sign(ci || 1) * 360 / (m.Pn * 365.25) : 0;
  // P is the sidereal period: the moon's longitude in the reference plane (node + argument of latitude) advances at 360/P,
  // so the mean anomaly runs slower by the precession of the periapsis and of the node
  const n = 360 / m.P - dw - ci * dN + (m.dn || 0);                // dn: a small correction fitted to Horizons
  const M = ((m.M + n * dt) % 360) * D2R, w = (m.w + dw * dt) * D2R, N = (m.node + dN * dt) * D2R;
  const E = kepler(M, m.e), xp = m.a * (Math.cos(E) - m.e), yp = m.a * Math.sqrt(1 - m.e * m.e) * Math.sin(E);
  const p = orbitToEcl(xp, yp, m.i * D2R, N, w, 1);
  if (m.frame === 'ecliptic') return p;
  // Laplace or equatorial plane: x axis at the plane's ascending node on the ICRF equator, z at its pole
  let ra = m.poleRA, dec = m.poleDec;
  if (ra == null || dec == null) { ra = planetPole.ra; dec = planetPole.dec; }
  const R = mm(ECL_FROM_EQJ, mm(rotZ((ra + 90) * D2R), rotX((90 - dec) * D2R)));
  return mv(R, p);
}
