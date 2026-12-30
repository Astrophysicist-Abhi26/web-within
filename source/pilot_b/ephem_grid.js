// Pilot B ephemeris grid (science/prereg/PB-EPH_sun_moon_altitudes.json): geocentric apparent positions of the Sun and
// the Moon and Greenwich apparent sidereal time on a regular UTC grid, from Astronomy Engine (the library our Solar
// System engine uses, source/solar-system/test/verify/ae.js). source/pilot_b/ephem.py interpolates the grid and turns it
// into topocentric altitudes.
//
//   node ephem_grid.js AE_JS START_ISO END_ISO STEP_MINUTES OUT_PREFIX
//
// Writes OUT_PREFIX.f64 (little-endian float64, one row of 10 per epoch: unix seconds; Sun unit vector x, y, z and
// distance in AU; Moon unit vector x, y, z and distance in AU; GAST in degrees, not unwrapped), and OUT_PREFIX.json
// (the columns, the grid and the library's identity). Vectors are in the true equator and equinox of date:
// GeoVector (aberration corrected for the Sun; Astronomy Engine's GeoMoon for the Moon) rotated by Rotation_EQJ_EQD.
// UTC is used as UT1 (they differ by less than 0.9 s).
'use strict';
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const [aePath, startIso, endIso, stepMin, out] = process.argv.slice(2);
if (!out) { console.error('usage: node ephem_grid.js AE_JS START_ISO END_ISO STEP_MINUTES OUT_PREFIX'); process.exit(2); }
const A = require(path.resolve(aePath));
const t0 = Date.parse(startIso), t1 = Date.parse(endIso), step = Number(stepMin) * 60000;
if (!(t1 > t0) || !(step > 0)) throw new Error('bad grid');
const n = Math.floor((t1 - t0) / step) + 1, buf = new Float64Array(n * 10);
for (let k = 0; k < n; k++) {
  const ms = t0 + k * step, time = A.MakeTime(new Date(ms)), rot = A.Rotation_EQJ_EQD(time), o = k * 10;
  buf[o] = ms / 1000;
  [A.Body.Sun, A.Body.Moon].forEach((b, j) => {
    const v = A.RotateVector(rot, A.GeoVector(b, time, true)), d = Math.hypot(v.x, v.y, v.z);
    buf[o + 1 + 4 * j] = v.x / d; buf[o + 2 + 4 * j] = v.y / d; buf[o + 3 + 4 * j] = v.z / d; buf[o + 4 + 4 * j] = d;
  });
  buf[o + 9] = A.SiderealTime(time) * 15;
}
const bytes = Buffer.from(buf.buffer);
fs.writeFileSync(out + '.f64', bytes);
const aeBytes = fs.readFileSync(path.resolve(aePath));
fs.writeFileSync(out + '.json', JSON.stringify({
  columns: ['t_unix', 'sun_x', 'sun_y', 'sun_z', 'sun_au', 'moon_x', 'moon_y', 'moon_z', 'moon_au', 'gast_deg'],
  frame: 'true equator and equinox of date (Astronomy Engine Rotation_EQJ_EQD); geocentric; Sun aberration-corrected (GeoVector), Moon from GeoMoon',
  start_utc: new Date(t0).toISOString(), end_utc: new Date(t0 + (n - 1) * step).toISOString(), step_minutes: Number(stepMin), rows: n,
  library: path.basename(aePath), library_sha256: crypto.createHash('sha256').update(aeBytes).digest('hex'),
  node: process.version, f64_sha256: crypto.createHash('sha256').update(bytes).digest('hex')
}, null, 1));
console.log(JSON.stringify({ rows: n, out: out + '.f64' }));
