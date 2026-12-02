global.window = globalThis; global.location = { search: '' }; globalThis.Astronomy = require('./ae.js');
const fs = require('fs'); const C = require('./core_node.js');
const src = fs.readFileSync('/home/claude/solar/src/01_core.js', 'utf8');
const D2R = Math.PI / 180, GM = 2.9591220828559115e-4, AU = 149597870.7;
function kepler(M, e) { let E = e < 0.8 ? M : Math.PI; for (let k = 0; k < 50; k++) { const d = (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E)); E -= d; if (Math.abs(d) < 1e-14) break; } return E; }
function pos(el, jd) { const a = el.a, e = el.e, n = Math.sqrt(GM / (a * a * a)); const M = (el.ma * D2R + n * (jd - el.epoch)) % (2 * Math.PI), E = kepler(M, e);
  const xp = a * (Math.cos(E) - e), yp = a * Math.sqrt(1 - e * e) * Math.sin(E); const i = el.i * D2R, O = el.om * D2R, w = el.w * D2R;
  const cO = Math.cos(O), sO = Math.sin(O), ci = Math.cos(i), si = Math.sin(i), cw = Math.cos(w), sw = Math.sin(w);
  return [((cO * cw - sO * sw * ci) * xp + (-cO * sw - sO * cw * ci) * yp) * AU, ((sO * cw + cO * sw * ci) * xp + (-sO * sw + cO * cw * ci) * yp) * AU, (sw * si * xp + cw * si * yp) * AU]; }
const B = JSON.parse(fs.readFileSync('/home/claude/solar/data/bodies.json')).bodies;
const hz = { Bennu: [4591111.352911999, -197558293.7924861, -20883578.78841971], Ryugu: [75985597.89840673, -197067027.4617937, 13890216.77569648], Itokawa: [-104810947.832051, 173380115.2385989, 4522639.025025204], Eros: [86711169.39702927, -249456913.4672307, -13159980.73505618], Apophis: [104285959.0531314, -40008364.54455815, 4601314.512324909], Didymos: [160837903.613381, -32083493.7608525, -9734396.868771058], Arrokoth: [2855533929.561033, -5768800148.052077, 186828079.7313576] };
const E = C.helioAE(399, C.A.AstroTime.FromTerrestrialTime(2461371.5 - 2451545));
for (const [nm, v] of Object.entries(hz)) { const b = B.find(x => x.name === nm); const p = pos(b.el, 2461371.5); const d = Math.hypot(p[0] - v[0], p[1] - v[1], p[2] - v[2]); const dE = Math.hypot(v[0] - E[0], v[1] - E[1], v[2] - E[2]);
  console.log(nm.padEnd(9), 'epoch', b.el.epoch, 'error', Math.round(d).toString().padStart(9), 'km;', (d / dE * 206265 / 60).toFixed(2).padStart(8), 'arcmin as seen from Earth'); }
