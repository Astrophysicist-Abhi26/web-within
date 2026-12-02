// ---------------------------------------------------------------- the maps
// Light: log10 Lsun(V)/pc^2 in 8 bits (MAPS.LO..HI), decoded once into a floating-point texture so that the mipmaps average
// light, not its logarithm (a log average would darken the grain of the map from afar). Dust: sqrt(tau_V / TMAX).
const MAP = { ready: false, n: 0, births: null, hii: null, err: null, bytes: 0, total: 0 };
const blackTex = tex2(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
MAP.Lin = MAP.Lout = MAP.Tin = MAP.Tout = blackTex;
async function fetchBlob(url, track) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ': HTTP ' + r.status);
  if (!track || !r.body) return await r.blob();
  const rd = r.body.getReader(), parts = [];
  for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); MAP.bytes += value.length; }
  return new Blob(parts);
}
async function decodeImage(blob) {
  // an <img> keeps the file's values (no colour management for untagged files, no premultiplication without alpha)
  const u = URL.createObjectURL(blob), im = new Image(); im.src = u;
  try { await im.decode(); } finally { setTimeout(() => URL.revokeObjectURL(u), 0); }
  return im;
}
function texFromImage(im, mip) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im);
  if (mip) gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
const P_DECODE = !LOGMAP ? prog(VS_QUAD, `#version 300 es
precision highp float; in vec2 vUV; out vec4 o; uniform sampler2D uS;
void main() { o = vec4(pow(vec3(10.0), ${MAPS.LO.toFixed(2)} + texture(uS, vUV).rgb * ${(MAPS.HI - MAPS.LO).toFixed(2)}), 1.0); }`, ['uS']) : null;
function linearLight(logTex, n) {         // log-encoded RGBA8 -> R11G11B10F linear light with mipmaps
  const levels = Math.floor(Math.log2(n)) + 1, t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, levels, gl.R11F_G11F_B10F, n, n);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  gl.viewport(0, 0, n, n); gl.useProgram(P_DECODE.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, logTex); gl.uniform1i(P_DECODE.u.uS, 0); quad();
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f);
  gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}
// the bar model's face-on light (Lsun/pc^2) in the bar's frame over +-6 kpc (47 pc pixels): it shares the map's light
// between the bar and the discs. The same law as barRhoB in the shaders, integrated through the bar's height.
const barSTex = (() => {
  const N = 256, out = new Uint16Array(N * N), f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
  const half = (v) => { f32[0] = v; const x = u32[0], e = ((x >> 23) & 255) - 127 + 15, m = x & 0x7fffff;
    if (e <= 0) return 0; if (e >= 31) return 0x7bff; return (e << 10) | (m >> 13); };
  const rhoB = (bx, by, z) => { const ax = Math.abs(bx), ay = Math.abs(by), az = Math.abs(z);
    const re = Math.sqrt(bx * bx + (by / 0.52) ** 2 + (z / 0.46) ** 2);
    const rho = 98.4 / Math.pow(1 + re / 0.075, 1.8) * Math.exp(-((re / 2.1) ** 2));
    const pea = Math.exp(-(((az - 0.34 * Math.min(ax, 1.6)) / (0.22 + 0.08 * ax)) ** 2)) * Math.exp(-((ax / 1.8) ** 2)) * Math.exp(-((ay / 0.6) ** 2));
    const lb = Math.exp(-ay / 0.42 - az / 0.18) * sstep(0.8, 2.2, ax) * (1 - sstep(4.4, 5.2, ax));
    return rho + 2.6 * pea + 0.32 * lb; };
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const bx = ((i + 0.5) / N - 0.5) * 12, by = ((j + 0.5) / N - 0.5) * 12; let s = 0;
    // z from 0 to 3 kpc on a grid fine near the plane (the cusp and the thin long bar)
    for (let k = 0; k < 48; k++) { const u = (k + 0.5) / 48, z = 3 * u * u, dz = 6 * u / 48; s += 2 * rhoB(bx, by, z) * dz; }
    out[j * N + i] = half(s * 1000 / 2.2);
  }
  return tex2(N, N, gl.R16F, gl.RED, gl.HALF_FLOAT, out, gl.LINEAR);
})();
async function loadMaps() {
  const n = MAPN, files = [`mw_in_${n}.webp`, `mw_out_${n}.webp`, `mw_in_dust_${n}.webp`, `mw_out_dust_${n}.webp`, 'mw_births.png'];
  MAP.total = n === 4096 ? 8.6e6 : 2.6e6;
  const [bLin, bLout, bTin, bTout, bBirth, hii] = await Promise.all([...files.map(f => fetchBlob(DATA + f, true)), fetch(DATA + 'mw_hii.json').then(r => r.json())]);
  const [iLin, iLout, iTin, iTout, iBirth] = await Promise.all([bLin, bLout, bTin, bTout, bBirth].map(decodeImage));
  const lin = texFromImage(iLin, LOGMAP), lout = texFromImage(iLout, LOGMAP);
  MAP.Tin = texFromImage(iTin, true); MAP.Tout = texFromImage(iTout, true);
  if (!LOGMAP) { MAP.Lin = linearLight(lin, n); MAP.Lout = linearLight(lout, n); gl.deleteTexture(lin); gl.deleteTexture(lout); }
  else { MAP.Lin = lin; MAP.Lout = lout; }
  // the birth map, read back on the CPU: young stars (R) and HII regions (G), sqrt-encoded densities on 40 pc pixels
  const c = document.createElement('canvas'); c.width = iBirth.naturalWidth; c.height = iBirth.naturalHeight;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(iBirth, 0, 0);
  MAP.births = { n: c.width, px: x.getImageData(0, 0, c.width, c.height).data };
  MAP.hii = hii.hii.map(([x, y, f, r]) => [x * MAPS.mapk, y * MAPS.mapk, f, r]); MAP.n = n;     // map kpc -> frame kpc (R0 / 8.2)
}
