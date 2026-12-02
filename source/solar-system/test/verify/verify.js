// compare the engine's positions with JPL Horizons (DE440 + satellite ephemerides) at 2026-11-27 00:00 TDB
global.window = globalThis; global.location = { search: '' };
const fs = require('fs'); const A = require('./ae.js'); global.Astronomy = A; window.Astronomy = A;
let src = fs.readFileSync('/home/claude/solar/src/01_core.js', 'utf8').replace('const Q = new URLSearchParams(location.search), TEST = Q.has(\'test\');', 'const Q = new URLSearchParams(\'\'), TEST = false;');
src += `\nROT = JSON.parse(require('fs').readFileSync('/home/claude/solar/data/rot.json','utf8')).bodies;
function planetPole(id) { const rm = rotModel(id); return rm ? { ra: rm.ra[0], dec: rm.dec[0] } : { ra: 0, dec: 90 }; }
module.exports = { A, helioAE, moonOffset, planetPole, eqj2ecl, AU, vlen, vsub, J2000 };`;
fs.writeFileSync(__dirname + '/core_node.js', src);
const C = require('./core_node.js');
const hz = JSON.parse(fs.readFileSync(__dirname + '/hz.json'));
const moons = JSON.parse(fs.readFileSync('/home/claude/solar/data/moons.json'));
const at = A.AstroTime.FromTerrestrialTime(2461371.5 - 2451545.0), jd = at.tt + C.J2000;
const GAL = { 501: 'io', 502: 'europa', 503: 'ganymede', 504: 'callisto' };
for (const [k, v] of Object.entries(hz)) {
  const [id, ctr] = k.split('@').map(Number); let p;
  if (ctr === 10) p = C.helioAE(id, at);
  else if (id === 301) p = C.vsub(C.helioAE(301, at), C.helioAE(399, at));
  else if (GAL[id]) { const s = A.JupiterMoons(at)[GAL[id]]; p = C.eqj2ecl(s.x * C.AU, s.y * C.AU, s.z * C.AU); }
  else { const m = moons.find(x => x.id === id); p = C.moonOffset(m, jd, C.planetPole(ctr)); }
  const d = C.vlen(C.vsub(p, v)), r = C.vlen(v);
  console.log(String(id).padEnd(4), 'about', String(ctr).padEnd(4), 'error', d.toFixed(0).padStart(9), 'km =', (d / r * 206265 / 3600).toFixed(4).padStart(8), 'deg as seen from the centre', id >= 100 && id < 1000 && id % 100 ? '(' + ((Math.atan2(p[1], p[0]) - Math.atan2(v[1], v[0])) * 180 / Math.PI).toFixed(3) + ' deg in longitude)' : '');
}
