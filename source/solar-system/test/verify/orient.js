global.window = globalThis; global.location = { search: "" }; globalThis.Astronomy = require("./ae.js");
// sub-observer and sub-solar points seen from Earth's centre, with light time, compared with Horizons (quantities 14 and 15)
const fs = require('fs'); const C = require('./core_node.js'); const A = C.A;
const src = fs.readFileSync('/home/claude/solar/src/01_core.js', 'utf8');
const hz = JSON.parse(fs.readFileSync(__dirname + '/hzobs.json'));
const ROT = JSON.parse(fs.readFileSync('/home/claude/solar/data/rot.json', 'utf8')).bodies;
// rebuild rotModel/rotMatrix exactly as the engine does
const D2R = Math.PI / 180, EPS = 23.4392911 * D2R;
const rotX = (a) => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, -s, 0, s, c]; };
const rotZ = (a) => { const c = Math.cos(a), s = Math.sin(a); return [c, -s, 0, s, c, 0, 0, 0, 1]; };
const mm = (a, b) => { const r = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]; return r; };
const mT = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
const mv = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
function rotModel(id) { const r = ROT[String(id)]; if (!r || !r.PM) return null; const sys = id >= 100 && id < 1000 ? Math.floor(id / 100) : 0, S = sys ? (ROT[String(sys)] || {}) : {}, ang = S.NUT_PREC_ANGLES || null; const nd = (S.MAX_PHASE_DEGREE ? S.MAX_PHASE_DEGREE[0] : 1) + 1; return { ra: r.POLE_RA, dec: r.POLE_DEC, pm: r.PM, nra: r.NUT_PREC_RA, ndec: r.NUT_PREC_DEC, npm: r.NUT_PREC_PM, ang, nd }; }
function rotAngles(rm, tt) { const T = tt / 36525, d = tt; let ra = rm.ra[0] + rm.ra[1] * T + (rm.ra[2] || 0) * T * T, dec = rm.dec[0] + rm.dec[1] * T + (rm.dec[2] || 0) * T * T; let W = rm.pm[0] + rm.pm[1] * d + (rm.pm[2] || 0) * d * d;
  if (rm.ang) for (let i = 0, nd = rm.nd; i < rm.ang.length / nd; i++) { const a = (rm.ang[nd * i] + rm.ang[nd * i + 1] * T + (nd > 2 ? rm.ang[nd * i + 2] * T * T : 0)) * D2R, s = Math.sin(a), c = Math.cos(a); if (rm.nra && i < rm.nra.length) ra += rm.nra[i] * s; if (rm.ndec && i < rm.ndec.length) dec += rm.ndec[i] * c; if (rm.npm && i < rm.npm.length) W += rm.npm[i] * s; }
  return { ra, dec, W }; }
function rotMatrix(rm, tt) { const { ra, dec, W } = rotAngles(rm, tt); return mm(rotX(-EPS), mm(rotZ((ra + 90) * D2R), mm(rotX((90 - dec) * D2R), rotZ(W * D2R)))); }
let FL = 1; const latlon = (M, d) => { const v = mv(mT(M), d), n = Math.hypot(...v); const lc = Math.asin(v[2] / n); return [((Math.atan2(v[1], v[0]) / D2R) + 360) % 360, Math.atan(Math.tan(lc) * FL) / D2R]; };
const at = A.MakeTime(new Date('2026-11-27T00:00:00Z'));
const E = C.helioAE(399, at);
for (const [id, h] of Object.entries(hz)) {
  const rr = ROT[id] && ROT[id].RADII; FL = rr ? Math.pow(rr[0] / rr[2], 2) : 1; const rm = rotModel(+id); let P = +id === 10 ? [0, 0, 0] : C.helioAE(+id, at), lt = 0;
  for (let k = 0; k < 3; k++) { lt = C.vlen(C.vsub(P, E)) / 299792.458 / 86400; const a2 = A.AstroTime ? at.AddDays(-lt) : null; P = +id === 10 ? [0, 0, 0] : C.helioAE(+id, a2); }
  const a2 = at.AddDays(-lt), M = rotMatrix(rm, a2.tt);
  const toObs = C.vsub(E, P), toSun = C.vscl ? null : null; const n = Math.hypot(...toObs), dObs = toObs.map(x => x / n);
  const so = latlon(M, dObs), ss = +id === 10 ? [NaN, NaN] : latlon(M, P.map(x => -x / Math.hypot(...P)));
  const W = ['199', '499', '599', '699', '899'].includes(id); if (W) { so[0] = (360 - so[0]) % 360; ss[0] = (360 - ss[0]) % 360; }
  console.log(String(id).padEnd(4), 'sub-observer ours (' + (W ? 'W' : 'E') + ' lon, detic lat)', so.map(x => x.toFixed(3)).join(', ').padEnd(18), '| Horizons', h.obs.join(', ').padEnd(20), '| sub-solar ours', ss.map(x => x.toFixed(2)).join(', '), '| Horizons', h.sun.join(', '));
}
