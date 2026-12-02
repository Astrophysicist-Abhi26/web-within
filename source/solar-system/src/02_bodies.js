// ---------------------------------------------------------------- the bodies
const BODIES = [], BYID = new Map();
let MOONPHOTO = {}, TEXMAN = {}, RINGDATA = {}, SITES = null;
async function loadJSON(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }
// binary files are published as base64 text (x.bin -> x.b64.txt); decoded with a lookup table, ~100 MB/s
const B64 = (() => { const t = new Uint8Array(128); const a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; for (let i = 0; i < 64; i++) t[a.charCodeAt(i)] = i; return t; })();
function b64decode(s) {
  let n = s.length; while (n && (s.charCodeAt(n - 1) === 61 || s.charCodeAt(n - 1) < 33)) n--;
  const out = new Uint8Array(Math.floor(n * 3 / 4)); let o = 0, i = 0;
  for (; i + 4 <= n; i += 4) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12) | (B64[s.charCodeAt(i + 2)] << 6) | B64[s.charCodeAt(i + 3)]; out[o++] = v >> 16; out[o++] = (v >> 8) & 255; out[o++] = v & 255; }
  if (n - i === 2) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12); out[o++] = v >> 16; }
  else if (n - i === 3) { const v = (B64[s.charCodeAt(i)] << 18) | (B64[s.charCodeAt(i + 1)] << 12) | (B64[s.charCodeAt(i + 2)] << 6); out[o++] = v >> 16; out[o++] = (v >> 8) & 255; }
  return out.buffer.slice(0, o);
}
async function loadBin(u) { const v = u.replace(/\.bin$/, '.b64.txt'), r = await fetch(v); if (!r.ok) throw new Error(v + ' ' + r.status); return b64decode(await r.text()); }
const PLANET_OF = { Earth: 399, Mars: 499, Jupiter: 599, Saturn: 699, Uranus: 799, Neptune: 899, Pluto: 999 };
const GALILEAN = { 501: 'io', 502: 'europa', 503: 'ganymede', 504: 'callisto' };

function makeBody(d) {
  const b = Object.assign({ pos: [0, 0, 0], rel: [0, 0, 0], M: [1, 0, 0, 0, 1, 0, 0, 0, 1], dist: 1, pxR: 0, children: [] }, d);
  b.radii = b.radii || [b.R || 1, b.R || 1, b.R || 1];
  b.R = b.R || (b.radii[0] + b.radii[1] + b.radii[2]) / 3;
  b.rm = rotModel(b.id);
  b.p = b.p ?? 0.1; b.col = b.col || [0.5, 0.5, 0.5]; b.photo = b.photo || 'lunar';
  BODIES.push(b); BYID.set(b.id, b); return b;
}
async function loadBodies() {
  const [rot, moons, bd, tex] = await Promise.all([loadJSON('data/rot.json'), loadJSON('data/moons.json'), loadJSON('data/bodies.json'), loadJSON('data/textures.json').catch(() => ({}))]);
  ROT = rot.bodies; MOONPHOTO = bd.moonPhoto; TEXMAN = tex;
  for (const d of bd.bodies) makeBody(d);
  for (const m of moons) {
    if (m.id === 301) { Object.assign(BYID.get(301), { el: m }); continue; }
    const parent = PLANET_OF[m.planet], ph = MOONPHOTO[String(m.id)] || {};
    // irregular, distant moons are dark (albedo ~0.04-0.08); inner regular ones brighter
    const far = m.a > 0.1 * (m.planet === 'Jupiter' ? 5e7 : m.planet === 'Saturn' ? 3e7 : 2e7);
    makeBody(Object.assign({ id: m.id, name: m.name, kind: 'moon', parent, el: m, R: m.R || (far ? 1.5 : 4), radii: m.radii, p: ph.p ?? (far ? 0.05 : 0.10), photo: ph.photo || 'lunar', col: ph.col || (far ? [0.42, 0.40, 0.38] : [0.55, 0.53, 0.50]), GM: m.GM }, ph.x || {}));
  }
  for (const b of BODIES) if (b.parent && BYID.get(b.parent)) BYID.get(b.parent).children.push(b);
  for (const b of BODIES) b.tex = TEXMAN[String(b.id)] || null;
}
// the planet's mean pole at J2000 (for moons whose elements refer to the planet's equator)
function planetPole(id) { const rm = rotModel(id); return rm ? { ra: rm.ra[0], dec: rm.dec[0] } : { ra: 0, dec: 90 }; }

function updatePositions(ms) {
  const at = astroTime(ms), jd = at.tt + J2000;
  state.at = at; state.jd = jd;
  for (const b of BODIES) {
    if (b.id === 10) b.pos = [0, 0, 0];
    else if (AE_NAME[b.id]) b.pos = helioAE(b.id, at);
  }
  const jup = BYID.get(599), jm = A.JupiterMoons(at);
  for (const b of BODIES) {
    if (b.id === 10 || AE_NAME[b.id]) continue;
    if (GALILEAN[b.id]) { const s = jm[GALILEAN[b.id]]; b.pos = vadd(jup.pos, eqj2ecl(s.x * AU, s.y * AU, s.z * AU)); continue; }
    if (b.kind === 'moon' && b.el) { const P = BYID.get(b.parent); b.pos = vadd(P.pos, moonOffset(b.el, jd, planetPole(b.parent))); continue; }
    if (b.el && b.el.epoch) b.pos = keplerHelio(b.el, jd);
  }
  // Pluto and Charon circle their common barycentre, which lies outside Pluto (Astronomy Engine follows the barycentre):
  // Pluto swings ~2,100 km around it every 6.4 days; Nix, Styx, Kerberos and Hydra orbit the barycentre too
  const plu = BYID.get(999), cha = BYID.get(901);
  if (plu && cha && cha.el && cha.GM && plu.GM) {
    const bary = plu.pos, rC = vsub(cha.pos, bary), f = cha.GM / (plu.GM + cha.GM);
    plu.pos = vsub(bary, vscl(rC, f)); cha.pos = vadd(plu.pos, rC); state.plutoBary = bary; state.plutoF = f;
  }
  for (const b of BODIES) {
    if (b.rm) b.M = rotMatrix(b.rm, at.tt);
    else if (b.spinH) b.M = spinMatrix(b.spinH, at.tt, b.poleEcl);
    else if (b.kind === 'moon' && b.parent && BYID.get(b.parent)) {
      // synchronous rotation for moons without an IAU model: the prime meridian faces the planet
      const P = BYID.get(b.parent), r = vnorm(vsub(P.pos, b.pos)), z = BYID.get(b.parent).M.length ? [BYID.get(b.parent).M[2], BYID.get(b.parent).M[5], BYID.get(b.parent).M[8]] : [0, 0, 1];
      const y = vnorm(vcross(z, r)), zz = vcross(r, y); b.M = [r[0], y[0], zz[0], r[1], y[1], zz[1], r[2], y[2], zz[2]];
    }
  }
}
// sub-solar and sub-observer geometry for the info card
function bodyLatLon(b, dirEcl) { const v = mv(mT(b.M), dirEcl); return { lat: Math.asin(clamp(v[2] / vlen(v), -1, 1)) * R2D, lon: ((Math.atan2(v[1], v[0]) * R2D) + 360) % 360 }; }
