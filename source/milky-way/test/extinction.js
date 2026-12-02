// STALE (noted 3 Dec 2026): this ports dustRho of the v1 analytic engine (src/main.js = main_v1_analytic.js), which is no longer
// built; the shipped dust is src/02_glsl.js dustRho, driven by ESA's map. It still puts the Sun at 8.21 kpc. Kept for the record;
// not run by any check. Backlog MW-TEST-01: port it to the shipped shader or delete it.
// The model's visual extinction in the plane, seen from the Sun: a port of dustRho (src/main.js) at t = 0.
// Compares A_V per kpc with the measured 0.7-1.0 mag/kpc near the Sun (Lynga 1982 and others) and
// ~1.8 mag/kpc over a few kpc in the plane (Whittet 2003).
const fs = require('fs');
const A = JSON.parse(fs.readFileSync('/home/claude/galaxy/arms.json')).arms;
const D2R = Math.PI / 180;
const S = { 'Sct-Cen': 1.0, 'Perseus': 1.0, 'Sgr-Car': 0.85, 'Norma': 0.8, 'Outer': 0.6, 'Local': 0.6, '3-kpc': 0.45 };
const RIN = { '3-kpc': 3.2, 'Norma': 3.6, 'Sct-Cen': 3.6, 'Sgr-Car': 4.2, 'Local': 7.2, 'Perseus': 4.6, 'Outer': 9.0 };
const ROUT = { '3-kpc': 4.0, 'Norma': 16.0, 'Sct-Cen': 17.0, 'Sgr-Car': 16.0, 'Local': 10.2, 'Perseus': 18.0, 'Outer': 20.0 };
const ARMS = A.map(a => ({ bk: a[3] * D2R, Rk: a[4], t1: Math.tan(a[5] * D2R), t2: Math.tan(a[6] * D2R), w: a[7], s: S[a[0]], Rin: RIN[a[0]], Rout: ROUT[a[0]] }));
const ss = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
function armProfile(R, b, a, shift, wf) {
  let best = 0;
  for (let n = -2; n <= 2; n++) {
    const bb = b + 2 * Math.PI * n, t = bb <= a.bk ? a.t1 : a.t2, Ra = a.Rk * Math.exp(-(bb - a.bk) * t);
    if (Ra < a.Rin || Ra > a.Rout) continue;
    const w = Math.max(a.w * Math.pow(Ra / a.Rk, 0.7), 0.12) * wf, d = R - Ra + shift * w;
    const edge = ss(a.Rin, a.Rin + 0.8, Ra) * (1 - ss(a.Rout - 2.5, a.Rout, Ra));
    best = Math.max(best, a.s * edge * Math.exp(-0.5 * d * d / (w * w)));
  }
  return best;
}
// the noise texture, exactly as built on the page
const N = 64, F = new Float32Array(N * N * N * 2); let seed = 7; const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
for (const [P, amp] of [[4, 1.0], [8, 0.6], [16, 0.38], [32, 0.24]]) {
  const L = []; for (let c = 0; c < 2; c++) { const a = new Float32Array(P * P * P); for (let i = 0; i < a.length; i++) a[i] = rnd(); L.push(a); }
  const s = (t) => t * t * (3 - 2 * t);
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = x * P / N, fy = y * P / N, fz = z * P / N, ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz), tx = s(fx - ix), ty = s(fy - iy), tz = s(fz - iz);
    for (let c = 0; c < 2; c++) {
      const a = L[c], g = (i, j, k) => a[((k % P) * P + (j % P)) * P + (i % P)];
      const v = ((g(ix, iy, iz) * (1 - tx) + g(ix + 1, iy, iz) * tx) * (1 - ty) + (g(ix, iy + 1, iz) * (1 - tx) + g(ix + 1, iy + 1, iz) * tx) * ty) * (1 - tz)
        + ((g(ix, iy, iz + 1) * (1 - tx) + g(ix + 1, iy, iz + 1) * tx) * (1 - ty) + (g(ix, iy + 1, iz + 1) * (1 - tx) + g(ix + 1, iy + 1, iz + 1) * tx) * ty) * tz;
      F[((z * N + y) * N + x) * 2 + c] += amp * (c === 1 ? 1 - Math.abs(2 * v - 1) : v);
    }
  }
}
const U = new Float32Array(F.length);
for (let c = 0; c < 2; c++) { let m = 0, q = 0, n = F.length / 2; for (let i = c; i < F.length; i += 2) { m += F[i]; q += F[i] * F[i]; } m /= n; const sd = Math.sqrt(q / n - m * m);
  for (let i = c; i < F.length; i += 2) U[i] = Math.max(0, Math.min(255, Math.round((0.5 + 0.16 * (F[i] - m) / sd) * 255))) / 255; }
const wrap = (i) => ((i % N) + N) % N;
function tex(q, c) {                         // trilinear, REPEAT, level 0
  const f = q.map(v => v * N - 0.5), i = f.map(Math.floor), t = f.map((v, k) => v - i[k]);
  let out = 0;
  for (let dz = 0; dz < 2; dz++) for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) {
    const w = (dx ? t[0] : 1 - t[0]) * (dy ? t[1] : 1 - t[1]) * (dz ? t[2] : 1 - t[2]);
    out += w * U[((wrap(i[2] + dz) * N + wrap(i[1] + dy)) * N + wrap(i[0] + dx)) * 2 + c];
  }
  return out;
}
const sech2 = (x) => { const e = Math.exp(-2 * Math.abs(x)); return 4 * e / ((1 + e) * (1 + e)); };
const warpZ = (R, b) => R > 7.72 ? 0.060 * Math.pow(R - 7.72, 1.33) * Math.sin(b - 0.3054) : 0;
function dust(p, turb) {
  const R = Math.hypot(p[0], p[1]); if (R > 24) return 0;
  const b = Math.atan2(-p[0], -p[1]), z = p[2] - warpZ(R, b);
  let gas = 0; for (const a of ARMS) gas = Math.max(gas, armProfile(R, b, a, 0.45, 0.75));
  const h = 0.105 * (R > 8.2 ? Math.exp((R - 8.2) / 9) : 1);
  const d = Math.exp(-(R - 8.2) / 3.2) * ss(2.4, 4.0, R) * sech2(z / (2 * h)) * (0.18 + 4 * gas);
  if (!turb) return 0.9 * d;
  const n = tex(p.map(v => v * 0.9), 0) + 0.55 * tex(p.map(v => v * 4.1 + 0.37), 1) + 0.3 * tex(p.map(v => v * 15.3 + 0.71), 0) - 0.92;
  return 0.9 * d * Math.exp(2.4 * n - 0.55);
}
const SUN = [0, -8.21, 0.0208];
function AV(l, L, turb) {                    // A_V (mag) to distance L (kpc) at longitude l, latitude 0
  const d = [-Math.sin(l * D2R), Math.cos(l * D2R), 0], ds = 0.002; let tau = 0;
  for (let s = ds / 2; s < L; s += ds) tau += dust([SUN[0] + d[0] * s, SUN[1] + d[1] * s, SUN[2]], turb) * ds;
  return 1.086 * tau;
}
const stats = (a) => { const s = [...a].sort((x, y) => x - y); return { mean: a.reduce((x, y) => x + y, 0) / a.length, median: s[s.length >> 1], p10: s[Math.floor(0.1 * s.length)], p90: s[Math.floor(0.9 * s.length)] }; };
for (const L of [1, 2, 3]) {
  const t = [], s = [];
  for (let l = 0; l < 360; l += 2) { t.push(AV(l, L, true) / L); s.push(AV(l, L, false) / L); }
  const T = stats(t), Sm = stats(s);
  console.log(`to ${L} kpc: A_V per kpc  mean ${T.mean.toFixed(2)}  median ${T.median.toFixed(2)}  10-90% ${T.p10.toFixed(2)}-${T.p90.toFixed(2)}   (no turbulence: mean ${Sm.mean.toFixed(2)})`);
}
// the turbulence factor's mean (lognormal)
let m = 0, k = 0; for (let i = 0; i < 20000; i++) { const p = [Math.random() * 7, Math.random() * 7, Math.random() * 7]; const n = tex(p.map(v => v * 0.9), 0) + 0.55 * tex(p.map(v => v * 4.1 + 0.37), 1) + 0.3 * tex(p.map(v => v * 15.3 + 0.71), 0) - 0.92; m += Math.exp(2.4 * n - 0.55); k++; }
console.log('mean turbulence factor', (m / k).toFixed(3));
