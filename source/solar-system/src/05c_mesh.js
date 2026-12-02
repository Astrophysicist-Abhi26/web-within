// ---------------------------------------------------------------- small bodies with their real shapes
// Shape models from spacecraft (Bennu: OSIRIS-REx, Itokawa: Hayabusa, Eros: NEAR Shoemaker, Vesta: Dawn) and from radar,
// drawn as meshes when they are big enough on screen, with the same Lunar-Lambert photometry as the other airless worlds.
const VS_MESH = GLSL_HEAD + VS_LOGPOS + `
layout(location = 0) in vec3 aP; layout(location = 1) in vec3 aN;
uniform vec3 uC; uniform mat3 uM; uniform float uS;
out vec3 vW; out vec3 vN; out vec3 vB;
void main() { vec3 pb = aP * uS; vB = pb; vW = uC + uM * pb; vN = uM * aN; gl_Position = project(vW); }`;
const FS_MESH = GLSL_HEAD + `
in vec3 vW; in vec3 vN; in vec3 vB; out vec4 o;
uniform vec3 uSun; uniform float uE; uniform float uAlb; uniform vec3 uCol; uniform vec4 uL; uniform float uPre;
uniform sampler2D uTex; uniform int uHasTex; uniform vec2 uMap; uniform int uGray;
uniform vec3 uC; uniform highp sampler2DShadow uShadow; uniform int uHasShadow; uniform vec3 uLx; uniform vec3 uLy; uniform vec3 uLz; uniform float uRmax;
// cast shadows: the body seen from the Sun in a depth map, compared with 3x3 percentage-closer filtering
float castShadow(vec3 q, vec3 N) {
  if (uHasShadow == 0) return 1.0;
  vec3 ls = vec3(dot(q, uLx), dot(q, uLy), dot(q, uLz)) / uRmax;
  vec3 sc = vec3(ls.xy * 0.5 + 0.5, 0.5 - 0.5 * ls.z);
  float bias = 0.0015 + 0.004 * (1.0 - max(dot(N, uLz), 0.0)); float sum = 0.0; vec2 px = vec2(1.0 / 2048.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) sum += texture(uShadow, vec3(sc.xy + vec2(x, y) * px, sc.z - bias));
  return sum / 9.0;
}
float lunarL(float a) { float d = a * 57.29578; return clamp(uL.x + uL.y * d + uL.z * d * d + uL.w * d * d * d, 0.0, 1.0); }
void main() {
  vec3 V = -normalize(vW), L = normalize(uSun - vW);
  vec3 Nf = normalize(cross(dFdx(vW), dFdy(vW))); if (dot(Nf, V) < 0.0) Nf = -Nf;     // the facet, for crisp relief
  vec3 N = normalize(mix(normalize(vN), Nf, 0.35));
  float mu0 = max(dot(N, L), 0.0), mu = max(dot(N, V), 0.0), ph = acos(clamp(dot(L, V), -1.0, 1.0));
  float Lp = lunarL(ph), surge = 1.0 + 0.45 / (1.0 + tan(ph * 0.5) / 0.06);
  float IF = (Lp * 2.0 * mu0 / (mu0 + mu + 1e-4) + (1.0 - Lp) * mu0) * surge;
  vec3 alb = uCol;
  if (uHasTex == 1) {                                        // a global map, looked up by planetocentric latitude and longitude
    vec3 d = normalize(vB); float lat = asin(clamp(d.z, -1.0, 1.0)), lon = atan(d.y, d.x);
    vec2 uv = vec2(fract(uMap.y * (lon * 57.29578 - uMap.x) / 360.0), 0.5 - lat / PI), u2 = vec2(fract(uv.x + 0.5) - 0.5, uv.y);
    vec2 dx = dFdx(uv), dy = dFdy(uv), dx2 = dFdx(u2), dy2 = dFdy(u2);
    if (dot(dx2, dx2) + dot(dy2, dy2) < dot(dx, dx) + dot(dy, dy)) { dx = dx2; dy = dy2; }
    vec3 t = textureGrad(uTex, uv, dx, dy).rgb; alb = (uGray == 1 ? t.rrr : t) * uCol;
  }
  vec3 col = alb * uAlb * IF * uE / PI * castShadow(vW - uC, N);
  o = vec4(min(col * uPre, vec3(6.0e4)), 0.0);
  gl_FragDepth = logDepth(length(vW));
}`;
const P_MESH = prog(VS_MESH, FS_MESH);
const VS_SHADOW = `#version 300 es
layout(location = 0) in vec3 aP; uniform mat3 uM; uniform float uS; uniform vec3 uLx; uniform vec3 uLy; uniform vec3 uLz; uniform float uRmax;
void main() { vec3 q = uM * (aP * uS); vec3 ls = vec3(dot(q, uLx), dot(q, uLy), dot(q, uLz)) / uRmax; gl_Position = vec4(ls.xy, -ls.z, 1.0); }`;
const FS_SHADOW = `#version 300 es
precision mediump float; out vec4 o; void main() { o = vec4(1.0); }`;
const P_SHADOW = prog(VS_SHADOW, FS_SHADOW);
const SHADOW = (() => {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT32F, 2048, 2048, 0, gl.DEPTH_COMPONENT, gl.FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0);
  const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return ok ? { t, f } : null;
})();
// the light-space basis for a body: z toward the Sun
function lightBasis(b) { const Lz = vnorm(vscl(b.pos, -1)), up = Math.abs(Lz[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0], Lx = vnorm(vcross(up, Lz)), Ly = vcross(Lz, Lx); return { Lx, Ly, Lz }; }
function renderShadow(b, m, lb) {
  if (!SHADOW) return false;
  const prevFB = gl.getParameter(gl.FRAMEBUFFER_BINDING), vp = gl.getParameter(gl.VIEWPORT);
  gl.bindFramebuffer(gl.FRAMEBUFFER, SHADOW.f); gl.viewport(0, 0, 2048, 2048); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LESS); gl.depthMask(true); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
  const u = P_SHADOW.u; gl.useProgram(P_SHADOW.p);
  gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform1f(u.uS, m.s); gl.uniform3fv(u.uLx, lb.Lx); gl.uniform3fv(u.uLy, lb.Ly); gl.uniform3fv(u.uLz, lb.Lz); gl.uniform1f(u.uRmax, m.s * 1.8);
  gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, m.type, 0); gl.bindVertexArray(null);
  gl.bindFramebuffer(gl.FRAMEBUFFER, prevFB); gl.viewport(vp[0], vp[1], vp[2], vp[3]); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND);
  return true;
}
const MESHES = new Map();
function meshFor(b) {
  if (!b.shape) return null;
  let m = MESHES.get(b.id); if (m) return m.ready ? m : null;
  m = { ready: false }; MESHES.set(b.id, m);
  loadBin(b.shape.url).then(buf => {
    const h = new Int32Array(buf, 0, 2), nv = h[0], nt = h[1], s = new Float32Array(buf, 8, 1)[0];
    const pos = new Int16Array(buf, 12, nv * 3), nrm = new Int8Array(buf, 12 + nv * 6, nv * 4);
    const off = 12 + nv * 10, idx = nv >= 65536 ? new Uint32Array(buf.slice(off, off + nt * 12)) : new Uint16Array(buf.slice(off, off + nt * 6));
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const pb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, pb); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 6, 0);
    const nb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, nb); gl.bufferData(gl.ARRAY_BUFFER, nrm, gl.STATIC_DRAW); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 4, 0);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    Object.assign(m, { vao, n: nt * 3, type: nv >= 65536 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, s, ready: true });
  }).catch(e => console.warn('shape', b.name, e));
  return null;
}
function drawMesh(b, m, VP) {
  const lb = lightBasis(b), sh = b.pxR > 25 && renderShadow(b, m, lb);
  const P = P_MESH, u = P.u; gl.useProgram(P.p);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, sh ? SHADOW.t : null); gl.uniform1i(u.uShadow, 1); gl.uniform1i(u.uHasShadow, sh ? 1 : 0);
  gl.uniform3fv(u.uLx, lb.Lx); gl.uniform3fv(u.uLy, lb.Ly); gl.uniform3fv(u.uLz, lb.Lz); gl.uniform1f(u.uRmax, m.s * 1.8);
  gl.uniform1f(u.uFC, FC); gl.uniformMatrix4fv(u.uVP, false, VP);
  gl.uniform3fv(u.uC, b.rel); gl.uniformMatrix3fv(u.uM, false, colMajor(b.M)); gl.uniform1f(u.uS, m.s);
  gl.uniform3fv(u.uSun, new Float32Array(vscl(cam.C, -1))); gl.uniform1f(u.uE, Math.pow(AU / Math.max(vlen(b.pos), 1), 2) * sunlightAt(b)); gl.uniform1f(u.uPre, state.pre);
  const Lp = b.L || [1, -0.019, 0.000242, -0.00000146]; gl.uniform4f(u.uL, Lp[0], Lp[1], Lp[2], Lp[3]);
  const tA = layerTex(b, 'albedo', b.pxR), conv = (b.tex && b.tex.albedo) || {};
  let alb = b.p / 1.45; if (tA && conv.mean) alb /= conv.mean;
  const cn = b.colN || (b.colN = normLum(b.col));
  gl.uniform1f(u.uAlb, alb); gl.uniform3fv(u.uCol, tA ? (conv.gray ? cn : [1, 1, 1]) : cn);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tA ? tA.t : white); gl.uniform1i(u.uTex, 0); gl.uniform1i(u.uHasTex, tA ? 1 : 0);
  gl.uniform2f(u.uMap, conv.lon0 ?? -180, conv.east ?? 1); gl.uniform1i(u.uGray, conv.gray ? 1 : 0);
  gl.disable(gl.CULL_FACE);                                  // both sides: decimation can flip a sliver, depth sorts it out
  gl.bindVertexArray(m.vao); gl.drawElements(gl.TRIANGLES, m.n, m.type, 0); gl.bindVertexArray(null);
  gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT);
}
