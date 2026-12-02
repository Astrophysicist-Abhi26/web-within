// ---------------------------------------------------------------- the stars: a sample drawn from the dynamical model
// Each particle is a star cluster's worth of light shown as one star; its orbit is evaluated on the GPU at every frame.
// a0, a1 (8 floats): disc  (Rg, beta_g0, X, alpha | Z, zeta, pop + response, Teff + logL/10)
//                    bar   (a, theta0, b/a, -    | Z, zeta, 2, ...)
//                    young (R_b, beta_b, age0, T_life | Z, zeta, 3 + .., ...)  halo (r, beta, cos theta, - | ...)
//                    HII   (R_b, beta_b, age0, T_life | Z, zeta, 5 + radius/60 pc, ...)
const NPOP = { thin: 520000, thick: 90000, bar: 210000, young: 300000, halo: 40000, hii: 9000 };
for (const k in NPOP) NPOP[k] = Math.max(200, Math.round(NPOP[k] * QUAL));
const packL = (T, logL) => Math.round(T) + Math.min(0.999, Math.max(0, (logL + 2) / 10));
// luminosity shares (Lsun V) in particles: thin disc ~1.6e10, thick 0.2e10, bar/bulge 0.9e10 (M/L ~ 1.4, 3, 2.2)
const LSH = { thin: 1.6e10, thick: 0.2e10, bar: 0.9e10, young: 0.35e10, halo: 0.03e10, hii: 0.15e10 };
let starVAO = null, NSTAR = 0, NHII = 0;
function sampleExpR(Rd, Rmax, hole) { for (;;) { const R = -Rd * Math.log(rnd() * rnd()); if (R < Rmax && (!hole || rnd() < Math.min(1, Math.max(0, (R - 1.2) / 2.2)))) return R; } }
function giantTeff(old) { const u = rnd(); return u < 0.62 ? 3700 + 1100 * Math.pow(rnd(), 0.7) : u < 0.88 ? 5300 + 900 * rnd() : (old ? 5900 + 400 * rnd() : 7200 + 3000 * rnd()); }
// a sampler over one channel of the birth map (densities stored as sqrt): returns display-frame positions (kpc)
function birthSampler(ch) {
  const B = MAP.births, n = B.n, cdf = new Float64Array(n * n); let s = 0;
  for (let i = 0; i < n * n; i++) { const v = B.px[4 * i + ch] / 255; s += v * v; cdf[i] = s; }
  const h = MAPS.out, px = 2 * h / n;                  // the birth map covers the outer map's extent (scaled by MAPS.mapk)
  return () => {
    const u = rnd() * s; let lo = 0, hi = n * n - 1;
    while (lo < hi) { const m = (lo + hi) >> 1; if (cdf[m] < u) lo = m + 1; else hi = m; }
    const r = Math.floor(lo / n), c = lo % n;
    return [-h + (c + rnd()) * px, h - (r + rnd()) * px];
  };
}
const betaOfJS = (x, y) => Math.atan2(-x, -y);
function buildParticles() {
  const NTOT = Object.values(NPOP).reduce((a, b) => a + b, 0) + MAP.hii.length;
  const ATT = new Float32Array(NTOT * 8); let ni = 0;
  const put = (a, b, c, d, e, f, g, h) => { ATT.set([a, b, c, d, e, f, g, h], 8 * ni); ni++; };
  // the disc: positions from the density, velocities from the Jeans/epicycle relations, then converted to epicycle elements
  function discStar(pop, Rd, zd, Rmax, sigR0, sigZ0, ageMin, ageMax, Ltot, N) {
    const R = sampleExpR(Rd, Rmax, true), b = 2 * Math.PI * rnd();
    const age = ageMin + (ageMax - ageMin) * rnd();
    // age-velocity relation sigma ~ age^0.35 (Aumer & Binney 2009); dispersions fall as exp(-R / 2Rd) (Lewis & Freeman 1989)
    const fa = Math.pow(age / 10, 0.35), fr = Math.exp(-(R - R0) / (2 * Rd));
    const sR = Math.max(6, sigR0 * fa * fr), sZ = Math.max(4, sigZ0 * fa * fr);
    const F = fq(R), kap = F.ka, Om = F.Om;
    const sP = sR * kap / (2 * Om);                                              // B&T eq. 3.100
    const va = sR * sR / (2 * F.vc) * (sP * sP / (sR * sR) - 1 + R / Rd + R / (2 * Rd)); // Stromberg, B&T eq. 4.228
    const vR = sR * gauss(), vP = F.vc - va + sP * gauss();
    const z = (rnd() < 0.5 ? -1 : 1) * -zd * fa * Math.log(1 - rnd() * 0.999), vz = sZ * gauss();
    const Rg = rGuide(R * vP), G = fq(Rg);
    const x = R - Rg, X = Math.hypot(x, vR / G.ka), al = Math.atan2(-vR / G.ka, x);       // x = X cos(kt + a), v_R = -kX sin(kt + a)
    const gam = 2 * G.Om / G.ka, bg = b + gam * X / Rg * Math.sin(al);              // B&T eq. 3.93a at t = 0
    const nuz = fq(R).nu, Z = Math.hypot(z, vz / nuz), ze = Math.atan2(-vz / nuz, z);
    // response to the spiral: cold stars follow the density wave, hot ones much less (reduction factor exp(-k^2 sR^2 / kappa^2))
    const k = 2 / (Rg * Math.tan(SP.pitch * D2R)), resp = Math.exp(-0.5 * Math.pow(k * sR / G.ka, 2));
    const T = giantTeff(age > 6), L = Ltot / N * Math.exp(0.9 * gauss() - 0.4);
    put(Rg, bg, X, al, Z, ze, pop + 0.999 * resp, packL(T, Math.log10(L)));
  }
  for (let i = 0; i < NPOP.thin; i++) discStar(0, 2.5, 0.30, 20, 38, 24, 0.5, 10, LSH.thin, NPOP.thin);
  for (let i = 0; i < NPOP.thick; i++) discStar(1, 3.02, 0.90, 20, 62, 44, 9, 12, LSH.thick * 0.5, NPOP.thick);   // drawn faint: the thick disc's light is mostly in the glow
  // the bar: stars on x1 loops elongated along the bar (axis ratio ~0.4-0.6), streaming prograde in the bar's frame
  for (let i = 0; i < NPOP.bar; i++) {
    let a; for (;;) { a = 0.05 + 5.0 * Math.pow(rnd(), 1.6); if (rnd() < Math.exp(-Math.pow(a / 2.4, 2)) + 0.35 * (a > 1.8 && a < 4.8 ? 1 : 0)) break; }
    const ba = a > 2.0 ? 0.2 + 0.3 * rnd() * rnd() + 0.12 * rnd() : 0.38 + 0.25 * rnd();     // a spread of shapes: no rim where loops stack
    const peak = a < 1.8 ? 0.12 + 0.32 * Math.min(a, 1.6) : 0.12;
    const Z = peak * Math.sqrt(-Math.log(1 - 0.98 * rnd())) * (a < 1.8 ? 1 : 0.8);
    const T = giantTeff(true), L = LSH.bar / NPOP.bar * Math.exp(0.9 * gauss() - 0.4);
    put(a, 2 * Math.PI * rnd(), ba, 0, Z, 2 * Math.PI * rnd(), 2.0, packL(T, Math.log10(L)));
  }
  // young stars, born in clusters where the map shows young (blue) light; each re-forms where it was born when it reaches
  // the end of its life (steady star formation). Today they sit where the map has them: a star of age tau was born
  // (Omega - Omega_p) tau behind, in the frame of the spiral pattern. Lives are kept short where that drift is fast, so the
  // pattern the map shows is not smeared as time runs.
  const young = birthSampler(0);
  {
    let n = 0;
    while (n < NPOP.young) {
      const [x, y] = young(), R = Math.hypot(x, y); if (R < 2.6 || R > 20.3) continue;
      const bm = betaOfJS(x, y), F = fq(R), dOm = Math.abs(F.Om - OMP) * MYR;
      const T_life = Math.min(120, Math.max(8, 0.25 / Math.max(dOm, 1e-6))) * (0.5 + 0.5 * rnd());
      const size = 8 + Math.floor(70 * Math.pow(rnd(), 2)), age0 = T_life * rnd(), rc = 0.012 + 0.03 * rnd();
      for (let j = 0; j < size && n < NPOP.young; j++, n++) {
        const xs = x + rc * gauss(), ys = y + rc * gauss(), Rs = Math.hypot(xs, ys), bs = betaOfJS(xs, ys);
        const Fs = fq(Rs), b0 = bs - (Fs.Om - OMP) * MYR * age0;
        const u = rnd(), T = u < 0.55 ? 11000 + 22000 * rnd() * rnd() : u < 0.9 ? 7500 + 3500 * rnd() : 3500 + 600 * rnd();
        const L = LSH.young / NPOP.young * (u > 0.9 ? 2.5 : 1) * Math.exp(1.2 * gauss() - 0.7);
        put(Rs, b0, age0, T_life, 0.03 + 0.07 * rnd(), 2 * Math.PI * rnd(), 3.0 + 0.5 * rnd(), packL(T, Math.log10(L)));
      }
    }
  }
  // the stellar halo: rho ~ r^-3.5, flattened q = 0.6, old metal-poor giants and blue horizontal-branch stars
  for (let i = 0; i < NPOP.halo; i++) {
    const r = 1.5 * Math.pow(1 - rnd(), -1 / 0.5) * 0.6, ct = 2 * rnd() - 1, st = Math.sqrt(1 - ct * ct);
    if (r > 80) { i--; continue; }
    const T = rnd() < 0.15 ? 8000 + 1500 * rnd() : 3900 + 1200 * rnd(), L = LSH.halo / NPOP.halo * Math.exp(gauss() - 0.5);
    put(r * st, 2 * Math.PI * rnd(), r * ct * 0.6, 0, 0, 0, 4.0, packL(T, Math.log10(L * 0.3)));     // drawn faint: each is a cluster's worth of giants
  }
  NSTAR = ni;
  // HII regions: the map's own, one by one (position, brightness, size), then more drawn from its HII density; the youngest
  // clusters (< ~10 Myr) light up their birth clouds
  const hiiAt = (x, y, Lh, rpc) => {
    const R = Math.hypot(x, y), T_life = 6 + 6 * rnd(), age0 = T_life * rnd(), b0 = betaOfJS(x, y) - (fq(R).Om - OMP) * MYR * age0;
    put(R, b0, age0, T_life, 0.015 * rnd(), 2 * Math.PI * rnd(), 5.0 + Math.min(0.999, Math.max(0.05, rpc / 60)), packL(6000, Math.log10(Lh)));
  };
  const fsum = MAP.hii.reduce((a, s) => a + s[2], 0), Lspot = LSH.hii * 0.35;
  for (const [x, y, f, r] of MAP.hii) hiiAt(x, y, Lspot * f / fsum, Math.max(5, 0.8 * r));
  const hs = birthSampler(1);
  for (let i = 0; i < NPOP.hii; i++) { const [x, y] = hs(); hiiAt(x, y, LSH.hii * 0.2 / NPOP.hii * Math.exp(gauss()), 5 + 14 * rnd() * rnd()); }
  NHII = ni - NSTAR;
  starVAO = gl.createVertexArray(); gl.bindVertexArray(starVAO);
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, ATT.subarray(0, ni * 8), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 32, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16);
  gl.bindVertexArray(null);
}

// the Sun: R0, z and its peculiar motion (U, V, W) from the constants file (8.277 kpc; 20.8 pc; 11.1, 12.24, 7.25 km/s)
const SUN = (() => {
  const F = fq(R0), vR = -USUN[0], vP = F.vc + USUN[1], z = ZSUN, vz = USUN[2];
  const Rg = rGuide(R0 * vP), G = fq(Rg), x = R0 - Rg, X = Math.hypot(x, vR / G.ka), al = Math.atan2(-vR / G.ka, x);
  const gam = 2 * G.Om / G.ka, nu = fq(R0).nu;
  return { Rg, X, al, gam, Om: G.Om, ka: G.ka, nu, Z: Math.hypot(z, vz / nu), ze: Math.atan2(-vz / nu, z), bg: gam * X / Rg * Math.sin(al) };
})();
function sunAt(t) {
  const S = SUN, ph = S.ka * MYR * t + S.al;
  const R = S.Rg + S.X * Math.cos(ph), b = S.bg + S.Om * MYR * t - S.gam * S.X / S.Rg * Math.sin(ph);
  return [-R * Math.sin(b), -R * Math.cos(b), S.Z * Math.cos(S.nu * MYR * t + S.ze)];
}
