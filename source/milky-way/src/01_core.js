// The Milky Way: a dynamical model rendered in WebGL2, its face-on light and dust taken from ESA's Gaia-based map.
// Mass model McMillan (2017); orbits in the epicycle approximation (Binney & Tremaine 2008, eqs. 3.91-3.95) with the
// frequencies of that potential; the spiral pattern rotating at Omega_p and the bar at Omega_b; young stars born where the
// map shows them and carried off by differential rotation. The map (ESA/Gaia/DPAC, Stefan Payne-Wardenaar, CC BY-SA 3.0
// IGO) gives the light of the disc seen from above and the lanes of dust; the third dimension comes from the measured
// thicknesses of the discs, the bar's own shape, the dust layer and the warp, checked against ESA's edge-on view.
const MODEL = /*__MODEL__*/;
const MAPS = /*__MAPS__*/;
const EMBED = typeof EMB !== 'undefined' ? EMB : null;
const Q = new URLSearchParams(EMBED ? EMBED.query || '' : location.search), TEST = Q.has('test');
const cv = document.getElementById('gl');
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: TEST });
const fail = (m) => { const e = document.getElementById('err'); e.style.display = 'flex'; e.textContent = m; throw new Error(m); };
if (!gl) fail('This page needs WebGL 2.');
const HDR = !!gl.getExtension('EXT_color_buffer_float'); const FLIN = !!gl.getExtension('OES_texture_float_linear');
const D2R = Math.PI / 180, MYR = 1.0227e-3;            // 1 km/s/kpc = 1.0227e-3 rad/Myr
// The Galaxy's frame constants come from the project's one constants file (decision D3, 3 Dec 2026): R0 = 8.277 kpc
// (GRAVITY Collaboration 2022), the Sun 20.8 pc above the plane (Bennett & Bovy 2019), its peculiar motion (U, V, W) from
// Schoenrich et al. (2010). ESA's map puts the Sun 8.2 kpc from the centre: build.py scales the map about the centre by
// R0 / 8.2 (MAPS.mapk) so its Sun lands at R0; Reid et al.'s arms (fitted with R0 = 8.15) are scaled by R0 / 8.15.
const CONST = /*__CONST__*/;
const R0 = CONST.R0_kpc, ZSUN = CONST.z_sun_kpc, USUN = CONST.sun_peculiar_UVW_kms, OMP = 28.2, OMB = 39.0, BAR0 = MAPS.bar0 * D2R;
const SP = MODEL.spiral;                               // two-armed stellar spiral fitted to Perseus and Scutum-Centaurus
const ARMS = MODEL.arms;                               // Reid et al. 2019, Table 2
// phones and tablets get a lighter load; a narrow window on a computer (a side panel) keeps full quality
const MOB = /Mobi|Android|iPhone|iPad/.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(navigator.userAgent));
const QUAL = Q.get('mwq') ? +Q.get('mwq') : TEST ? 0.12 : MOB ? 0.35 : 1.0;
const MAPN = Q.has('m4096') ? 4096 : (MOB || TEST || gl.getParameter(gl.MAX_TEXTURE_SIZE) < 4096) ? 2048 : 4096;
const DATA = (EMBED ? EMBED.base || '' : '') + 'data/';

// ---------------------------------------------------------------- frequencies of the potential (from physics.py)
const TB = MODEL.table, NT = 301, FT = new Float32Array(NT * 4);
function lerpTab(arr, R) { const x = (R - TB.R[0]) / (TB.R[1] - TB.R[0]); const i = Math.max(0, Math.min(arr.length - 2, Math.floor(x))), f = Math.min(1, Math.max(0, x - i)); return arr[i] * (1 - f) + arr[i + 1] * f; }
for (let j = 0; j < NT; j++) { const R = Math.max(j * 0.1, TB.R[0]); FT[4 * j] = lerpTab(TB.Om, R); FT[4 * j + 1] = lerpTab(TB.kap, R); FT[4 * j + 2] = lerpTab(TB.nu, R); FT[4 * j + 3] = lerpTab(TB.vc, R); }
const fq = (R) => { const x = Math.min(Math.max(R, 0), 30) * 10, i = Math.min(NT - 2, Math.floor(x)), f = x - i; const o = (k) => FT[4 * i + k] * (1 - f) + FT[4 * i + 4 + k] * f; return { Om: o(0), ka: o(1), nu: o(2), vc: o(3) }; };
// guiding-centre radius from angular momentum L = R vc(R)
function rGuide(L) { let lo = 0.01, hi = 60; for (let k = 0; k < 40; k++) { const m = 0.5 * (lo + hi); (m * fq(m).vc < L ? lo = m : hi = m); } return 0.5 * (lo + hi); }

// ---------------------------------------------------------------- colours: black body -> linear sRGB (CIE 1931 fits of Wyman et al. 2013)
function g3(l, m, s1, s2) { const t = (l - m) / (l < m ? s1 : s2); return Math.exp(-0.5 * t * t); }
function bbRGB(T) {
  let X = 0, Y = 0, Z = 0;
  for (let l = 380; l <= 780; l += 5) {
    const B = 1 / (Math.pow(l * 1e-9, 5) * (Math.exp(1.4388e-2 / (l * 1e-9 * T)) - 1));
    X += B * (1.056 * g3(l, 599.8, 37.9, 31.0) + 0.362 * g3(l, 442.0, 16.0, 26.7) - 0.065 * g3(l, 501.1, 20.4, 26.2));
    Y += B * (0.821 * g3(l, 568.8, 46.9, 40.5) + 0.286 * g3(l, 530.9, 16.3, 31.1));
    Z += B * (1.217 * g3(l, 437.0, 11.8, 36.0) + 0.681 * g3(l, 459.0, 26.0, 13.8));
  }
  const r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z, g = -0.9689 * X + 1.8758 * Y + 0.0415 * Z, b = 0.0557 * X - 0.2040 * Y + 1.0570 * Z;
  const k = 1 / Y; return [Math.max(r * k, 0), Math.max(g * k, 0), Math.max(b * k, 0)];          // unit luminance
}
const teffBV = (bv) => 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62));                   // Ballesteros (2012)
const BB = new Float32Array(256 * 4);
for (let i = 0; i < 256; i++) { const T = 1500 * Math.pow(40000 / 1500, i / 255), c = bbRGB(T); BB.set([c[0], c[1], c[2], 1], 4 * i); }

// ---------------------------------------------------------------- GL helpers
function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error(src.split('\n').map((l, i) => (i + 1) + ': ' + l).join('\n')); fail('Shader error: ' + gl.getShaderInfoLog(s)); } return s; }
function prog(vs, fs, names) {
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) fail('Link error: ' + gl.getProgramInfoLog(p));
  const u = {}; for (const n of names) u[n] = gl.getUniformLocation(p, n); return { p, u };
}
function tex2(w, h, ifmt, fmt, type, data, filt = gl.LINEAR, wrap = gl.CLAMP_TO_EDGE) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, ifmt, w, h, 0, fmt, type, data);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt === gl.LINEAR_MIPMAP_LINEAR ? gl.LINEAR : filt);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap); return t;
}
const FMT = HDR ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE];
function target(w, h, filt = gl.LINEAR) { const t = tex2(w, h, FMT[0], FMT[1], FMT[2], null, filt); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; }
const freqTex = tex2(NT, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, FT, gl.NEAREST);
const bbTex = tex2(256, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, BB, gl.NEAREST);
function quad() {
  if (!quad.v) { quad.v = gl.createVertexArray(); gl.bindVertexArray(quad.v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); }
  gl.bindVertexArray(quad.v); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
}
// can the map's light be held in floating point (R11G11B10F, rendered once from the 8-bit file)? If not, the shaders
// decode the logarithm themselves (mipmaps then average the logarithm: the far view is a little darker in the grain)
const LOGMAP = !HDR || (() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.R11F_G11F_B10F, 4, 4);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteTexture(t); return !ok; })();
const VS_QUAD = `#version 300 es
layout(location = 0) in vec2 aP; out vec2 vUV; void main() { vUV = aP * 0.5 + 0.5; gl_Position = vec4(aP, 0.0, 1.0); }`;

// 3-D turbulence (tiling, 64^3): R a smooth fBm, G ridged filaments; the interstellar medium is lognormal (see dustRho)
const noiseTex = (() => {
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
  const U = new Uint8Array(F.length);
  for (let c = 0; c < 2; c++) { let m = 0, q = 0, n = F.length / 2; for (let i = c; i < F.length; i += 2) { m += F[i]; q += F[i] * F[i]; } m /= n; const sd = Math.sqrt(q / n - m * m);
    for (let i = c; i < F.length; i += 2) U[i] = Math.max(0, Math.min(255, Math.round((0.5 + 0.16 * (F[i] - m) / sd) * 255))); }
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_3D, t); gl.texImage3D(gl.TEXTURE_3D, 0, gl.RG8, N, N, N, 0, gl.RG, gl.UNSIGNED_BYTE, U); gl.generateMipmap(gl.TEXTURE_3D);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, gl.REPEAT);
  return t;
})();
let seed = 12345; const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
const gauss = () => { let u = 0; while (u === 0) u = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd()); };
const sstep = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
