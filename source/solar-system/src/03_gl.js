// ---------------------------------------------------------------- WebGL2
const cv = document.getElementById('gl');
const gl = cv.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: TEST });
const fail = (m) => { const e = document.getElementById('err'); e.style.display = 'flex'; e.textContent = m; throw new Error(m); };
if (!gl) fail('This page needs WebGL 2.');
const HDR = !!gl.getExtension('EXT_color_buffer_float'); gl.getExtension('OES_texture_float_linear');
const ANISO = gl.getExtension('EXT_texture_filter_anisotropic');
const MAXTEX = gl.getParameter(gl.MAX_TEXTURE_SIZE);
function sh(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.error(src.split('\n').map((l, i) => (i + 1) + ': ' + l).join('\n')); fail('Shader error: ' + gl.getShaderInfoLog(s)); } return s; }
function prog(vs, fs) {
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) fail('Link error: ' + gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i), nm = info.name.replace(/\[0\]$/, ''); u[nm] = gl.getUniformLocation(p, info.name); }
  return { p, u };
}
function tex2(w, h, ifmt, fmt, type, data, filt = gl.LINEAR, wrap = gl.CLAMP_TO_EDGE) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, ifmt, w, h, 0, fmt, type, data);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt === gl.LINEAR_MIPMAP_LINEAR ? gl.LINEAR : filt);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap); return t;
}
const FMT = HDR ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE];
function target(w, h, filt = gl.LINEAR, depth = false) {
  const t = tex2(w, h, FMT[0], FMT[1], FMT[2], null, filt); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  let d = null; if (depth) { d = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, d); gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT32F, w, h, 0, gl.DEPTH_COMPONENT, gl.FLOAT, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, d, 0); }
  return { t, f, w, h, d };
}
const VS_QUAD = `#version 300 es
layout(location = 0) in vec2 aP; out vec2 vUV; void main() { vUV = aP * 0.5 + 0.5; gl_Position = vec4(aP, 0.0, 1.0); }`;
const quadVAO = (() => { const v = gl.createVertexArray(); gl.bindVertexArray(v); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); return v; })();
function quad() { gl.bindVertexArray(quadVAO); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
// a unit cube (36 vertices) for the bounding boxes of ray-traced bodies
const cubeVAO = (() => {
  const P = [-1, -1, -1, 1, -1, -1, 1, 1, -1, -1, 1, -1, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1], I = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2, 0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5];
  const v = []; for (const i of I) v.push(P[3 * i], P[3 * i + 1], P[3 * i + 2]);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); return vao;
})();

// black body -> linear sRGB (CIE 1931 fits of Wyman et al. 2013), for star colours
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
  const k = 1 / Y; return [Math.max(r * k, 0), Math.max(g * k, 0), Math.max(b * k, 0)];
}
// white balance: the Sun (5772 K) is white, as the eye sees it in space
const SUNRGB = bbRGB(5772), WB = SUNRGB.map(c => 1 / c);
const teffBV = (bv) => 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62));       // Ballesteros (2012)
const BB = new Float32Array(256 * 4);
for (let i = 0; i < 256; i++) { const T = 2000 * Math.pow(40000 / 2000, i / 255), c = bbRGB(T); BB.set([c[0] * WB[0], c[1] * WB[1], c[2] * WB[2], 1], 4 * i); }
const bbTex = tex2(256, 1, gl.RGBA32F, gl.RGBA, gl.FLOAT, BB, gl.NEAREST);
// Planck radiance -> linear sRGB (absolute, white-balanced to the Sun: its light is white, the cooler limb warmer), 2000-10000 K, scaled so that the quiet Sun's disc,
// a grey atmosphere seen at tau = mu (T^4 = 3/4 Teff^4 (mu + 2/3)), averages a luminance of 1
const PLANCK_TEX = (() => {
  const rgbAbs = (T) => {
    let X = 0, Y = 0, Z = 0;
    for (let l = 380; l <= 780; l += 2) { const B = 1 / (Math.pow(l * 1e-9, 5) * (Math.exp(1.4388e-2 / (l * 1e-9 * T)) - 1));
      X += B * (1.056 * g3(l, 599.8, 37.9, 31.0) + 0.362 * g3(l, 442.0, 16.0, 26.7) - 0.065 * g3(l, 501.1, 20.4, 26.2));
      Y += B * (0.821 * g3(l, 568.8, 46.9, 40.5) + 0.286 * g3(l, 530.9, 16.3, 31.1));
      Z += B * (1.217 * g3(l, 437.0, 11.8, 36.0) + 0.681 * g3(l, 459.0, 26.0, 13.8)); }
    return [3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.2040 * Y + 1.0570 * Z].map((c, i) => Math.max(c, 0) * WB[i]);
  };
  const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  let mean = 0; const M = 100; for (let i = 0; i < M; i++) { const mu = (i + 0.5) / M; mean += 2 * mu * lum(rgbAbs(5772 * Math.pow(0.75 * (mu + 2 / 3), 0.25))) / M; }
  const N = 256, d = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) { const c = rgbAbs(2000 + 8000 * i / (N - 1)); d.set([c[0] / mean, c[1] / mean, c[2] / mean, 1], 4 * i); }
  return tex2(N, 1, gl.RGBA16F, gl.RGBA, gl.FLOAT, d, gl.LINEAR);
})();

// ---------------------------------------------------------------- image textures: equirectangular maps, loaded by level as you come close
const white = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255, 255, 255, 255]));
const flatN = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([128, 128, 255, 255]));
const black = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
const TEXCACHE = new Map();             // url -> {t, w, used, state}
let texBytes = 0, texLoading = 0; const TEXBUDGET = 900 * 1048576;
async function loadTexture(url, srgb) {
  let e = TEXCACHE.get(url); if (e) { e.used = performance.now(); return e; }
  e = { t: null, w: 0, used: performance.now(), state: 'loading' }; TEXCACHE.set(url, e); texLoading++;
  try {
    const r = await fetch(url); if (!r.ok) throw new Error(r.status);
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bmp);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    if (ANISO) gl.texParameterf(gl.TEXTURE_2D, ANISO.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ANISO.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
    e.t = t; e.w = bmp.width; e.h = bmp.height; e.bytes = bmp.width * bmp.height * 4 * 1.34; texBytes += e.bytes; bmp.close(); e.state = 'ready';
    evictTextures();
  } catch (err) { e.state = 'error'; console.warn('texture', url, err); }
  texLoading--;
  return e;
}
// a single texture by url: null until it has loaded (the first call starts the load)
function texReady(url, srgb) { const e = TEXCACHE.get(url); if (!e) { loadTexture(url, srgb); return null; } e.used = performance.now(); return e.state === 'ready' ? e : null; }
function evictTextures() {
  if (texBytes < TEXBUDGET) return;
  const list = [...TEXCACHE.entries()].filter(([u, e]) => e.state === 'ready' && e.w > 2048).sort((a, b) => a[1].used - b[1].used);
  for (const [u, e] of list) { if (texBytes < TEXBUDGET * 0.8) break; if (performance.now() - e.used < 3000) continue; gl.deleteTexture(e.t); texBytes -= e.bytes; TEXCACHE.delete(u); }
}
// pick the best ready level of a layer for the size the body has on screen, and ask for the next one
function layerTex(b, layer, pxR) {
  const L = b.tex && b.tex[layer]; if (!L || !L.levels) return null;
  let best = null;
  for (const lv of L.levels) {
    const e = TEXCACHE.get(lv.url);
    const want = lv.w <= 2048 || pxR * Math.PI * 2 > lv.w * 0.35;     // a level is wanted once the globe is big enough to use it
    if (want && !e) loadTexture(lv.url, layer !== 'normal' && layer !== 'height');
    if (e && e.state === 'ready') { e.used = performance.now(); if (!best || e.w > best.w) best = e; }
  }
  return best;
}
