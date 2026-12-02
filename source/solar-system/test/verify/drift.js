global.window = globalThis; global.location = { search: "" }; globalThis.Astronomy = require("./ae.js");
const fs = require('fs'); const C = require('./core_node.js');
const moons = JSON.parse(fs.readFileSync('/home/claude/solar/data/moons.json')); const d = JSON.parse(fs.readFileSync(__dirname + '/drift.json'));
const PID = { Mars: 499, Jupiter: 599, Saturn: 699, Uranus: 799, Neptune: 899, Pluto: 999 };
for (const [id, rows] of Object.entries(d)) {
  const m = moons.find(x => x.id === +id); const out = [];
  for (const [jd, x, y, z] of rows) {
    let p = C.moonOffset(m, jd, C.planetPole(PID[m.planet]));
    let v = [x, y, z];
    if (m.bary) { const ch = moons.find(q => q.id === 901), rC = C.moonOffset(ch, jd, C.planetPole(999)), f = ch.GM / (869.6 + ch.GM); v = [x - f * rC[0], y - f * rC[1], z - f * rC[2]]; }
    const e = C.vlen(C.vsub(p, v)), ang = Math.acos(Math.min(1, (p[0]*v[0]+p[1]*v[1]+p[2]*v[2]) / C.vlen(p) / C.vlen(v))) * 180 / Math.PI;
    out.push((jd < 2461371.5 ? '1 yr before: ' : '6 mo after: ') + ang.toFixed(2).padStart(7) + ' deg');
  }
  console.log(String(id).padEnd(6), m.name.padEnd(10), out.join('   '));
}
