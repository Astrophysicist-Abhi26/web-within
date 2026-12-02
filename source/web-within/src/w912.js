
// ======================= Worlds 10-12: the eye, the retina, the neurons =======================
// World 10: the stargazer's right eye, ray-traced in millimetres: the Navarro schematic eye (Escudero-Sanz & Navarro 1999),
// origin at the corneal apex, z out of the eye along his line of sight (toward Saturn), y toward his brow, x toward his nose.
const EYE_FS = `#version 300 es
precision highp float;
uniform mat3 uRT; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uA, uKey, uIn, uPup, uPupil, uFHalf;
uniform sampler2D uIris, uFundus;
uniform vec3 uMoon, uUp;
uniform vec4 uStar[40]; uniform vec3 uStarC[40]; uniform int uNS;
out vec4 o;
const float PI = 3.14159265;
const float RC1 = 7.72, QC1 = -0.26, RC2 = 6.50, ZC2 = -0.55, RLIMB = 5.85, ZIRIS = -3.6, RIRIS = 5.9;
const float RRET = 12.0, ZRC = -11.92, RSC = 12.0, ZSC = -13.0;
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h12(i), h12(i + vec2(1, 0)), f.x), mix(h12(i + vec2(0, 1)), h12(i + 1.0), f.x), f.y); }
float conic(vec3 o, vec3 d, float z0, float R, float Q, float rmax, out vec3 nrm) {   // conicoid x2 + y2 + (1+Q)s2 - 2Rs = 0, s = z0 - z
  float so = z0 - o.z, A = dot(d.xy, d.xy) + (1.0 + Q) * d.z * d.z;
  float B = 2.0 * (dot(o.xy, d.xy) - (1.0 + Q) * so * d.z + R * d.z), C = dot(o.xy, o.xy) + (1.0 + Q) * so * so - 2.0 * R * so;
  float disc = B * B - 4.0 * A * C; nrm = vec3(0.0, 0.0, 1.0);
  if (disc < 0.0) return -1.0;
  float sq = sqrt(disc), t = 1e9;
  for (int k = 0; k < 2; k++) {
    float tt = (-B + (k == 0 ? -sq : sq)) / (2.0 * A);
    if (tt <= 1e-4) continue;
    vec3 p = o + tt * d; float s = z0 - p.z;
    if (dot(p.xy, p.xy) > rmax * rmax || s * sign(R) < -1e-4 || abs(s) > abs(R)) continue;
    t = min(t, tt);
  }
  if (t > 1e8) return -1.0;
  vec3 p = o + t * d; float s = z0 - p.z; nrm = normalize(vec3(2.0 * p.xy, 2.0 * R - 2.0 * (1.0 + Q) * s));
  return t;
}
float sph(vec3 o, vec3 d, vec3 c, float R, bool far) { vec3 oc = o - c; float b = dot(oc, d), h = b * b - dot(oc, oc) + R * R; if (h < 0.0) return -1.0; h = sqrt(h); return far ? -b + h : -b - h; }
vec3 tone(vec3 L) { vec3 c = L / (dot(L, vec3(0.2126, 0.7152, 0.0722)) + uKey); c /= max(1.0, max(c.r, max(c.g, c.b))); return pow(c, vec3(1.0 / 2.2)); }
vec3 lit(vec3 alb, float E, vec3 emis) {                  // as on the campus: moonlight (lux) seen by a dark-adapted eye, plus emission (cd/m2)
  float lum = dot(alb, vec3(0.2126, 0.7152, 0.0722)); vec3 scot = mix(vec3(lum), alb, 0.3) * vec3(0.62, 0.80, 1.26);
  return scot * (0.19 * E + 0.03) / PI + emis; }
vec3 sky(vec3 r) {                                        // the night sky reflected in the tear film (cd/m2): Moon, its halo, the city's glow
  float h = dot(r, uUp), ang = acos(clamp(dot(r, uMoon), -1.0, 1.0));
  vec3 L = h < 0.0 ? vec3(0.0015, 0.0016, 0.0018) : vec3(0.0026, 0.0040, 0.0080) * (1.0 + 1.4 * exp(-h / 0.3)) + vec3(1.0, 0.78, 0.55) * 0.03 * exp(-h / 0.09);
  return L + vec3(0.8, 0.9, 1.0) * 0.02 * exp(-ang / 0.16);
}
float lidUp(float x) { float u = (x - 0.5) / 14.0; return abs(u) >= 1.0 ? -0.4 : -0.4 + 4.9 * pow(1.0 - u * u, 0.55); }
float lidLo(float x) { float u = (x - 0.5) / 14.0; return abs(u) >= 1.0 ? -0.4 : -0.4 - 4.9 * pow(1.0 - u * u, 0.85); }
float skinZ(vec2 q) {                                     // the lids over the eyeball, the brow ridge above, the side of the nose, the cheek
  float r2 = dot(q, q), lid = r2 < 13.4 * 13.4 ? -13.0 + sqrt(13.4 * 13.4 - r2) : -40.0;
  float face = -7.5 + 7.0 * exp(-pow((q.y - 17.0) / 5.5, 2.0)) * exp(-pow(q.x / 24.0, 2.0)) + 14.0 * smoothstep(12.0, 27.0, q.x) * exp(-pow(q.y / 18.0, 2.0))
               - 2.0 * smoothstep(-9.0, -22.0, q.y);
  return max(lid, face);
}
vec3 fundus(vec2 xy) {                                    // the retina straight behind a point, as an ophthalmoscope lights it, and the sky's image on it
  vec3 o = vec3(xy, 0.0), d = vec3(0.0, 0.0, -1.0);
  float t = sph(o, d, vec3(0.0, 0.0, ZRC), RRET, true); if (t < 0.0) return vec3(0.0);
  vec3 q = o + t * d - vec3(0.0, 0.0, ZRC); float s = RRET * acos(clamp(-q.z / RRET, -1.0, 1.0));
  vec2 m = normalize(q.xy + 1e-9) * s;
  vec2 uv = vec2((m.x + uFHalf) / (2.0 * uFHalf), (uFHalf - m.y) / (2.0 * uFHalf));
  vec3 col = (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? vec3(0.35, 0.12, 0.05) : texture(uFundus, uv).rgb;
  float px = max(uS * 1.3, 0.006);
  for (int i = 0; i < 40; i++) {                          // stars and Saturn, imaged by the eye's optics (PSF ~14 um), at least a pixel or so
    if (i >= uNS) break;
    vec2 dd = m - uStar[i].xy; float r2 = dot(dd, dd) / (px * px);
    if (r2 > 30.0) continue;
    col += uStarC[i] * uStar[i].z * (0.006 / px) * (0.006 / px) * exp(-r2);
  }
  return col;
}
void main(){
  vec2 f = gl_FragCoord.xy - 0.5 * uRes;
  vec3 vd = uRT * vec3(0.0, 0.0, 1.0), org = uC + uRT * vec3(f * uS, 0.0) + vd * 80.0, d = -vd;
  vec3 col = vec3(0.0);
  // inside the eye: the fundus, straight on
  vec3 inside = vec3(0.0);
  if (uIn > 0.0) { vec3 p0 = org + d * ((org.z - 0.0) / max(-d.z, 1e-3)); inside = fundus(p0.xy); }
  if (uIn < 1.0) {
    // the skin and lids, or the eye between them
    vec3 p0 = org + d * ((org.z - 0.0) / max(-d.z, 1e-3));
    vec2 q = p0.xy;
    bool open = q.y < lidUp(q.x) && q.y > lidLo(q.x);
    if (!open) {
      float z = skinZ(q), e = 0.08;
      vec3 n = normalize(vec3(-(skinZ(q + vec2(e, 0.0)) - skinZ(q - vec2(e, 0.0))) / (2.0 * e), -(skinZ(q + vec2(0.0, e)) - skinZ(q - vec2(0.0, e))) / (2.0 * e), 1.0));
      vec3 alb = vec3(0.26, 0.15, 0.10) * (0.9 + 0.12 * vn(q * 7.0) + 0.06 * vn(q * 40.0));
      float du = q.y - lidUp(q.x), dl = lidLo(q.x) - q.y;
      alb *= 1.0 - 0.35 * exp(-pow((du - 4.2) / 0.5, 2.0)) * step(abs(q.x - 0.5), 14.0);          // the lid crease
      alb = mix(alb, vec3(0.30, 0.14, 0.11), exp(-du / 0.35) * step(0.0, du) + exp(-dl / 0.3) * step(0.0, dl));   // the wet, pinker lid margins
      // eyelashes: streaks running out from the lid margins
      float lash = 0.0;
      if (du > 0.0 && du < 9.0 && abs(q.x - 0.5) < 14.5) { float a = (q.x - 0.5) * 7.0 - du * (q.x - 0.5) * 0.06; lash = smoothstep(0.62, 0.8, vn(vec2(a, du * 0.55))) * (1.0 - du / 9.0); }
      if (dl > 0.0 && dl < 5.0 && abs(q.x - 0.5) < 13.5) { float a = (q.x - 0.5) * 5.5 + dl * (q.x - 0.5) * 0.05; lash = max(lash, smoothstep(0.68, 0.84, vn(vec2(a, dl * 0.7))) * (1.0 - dl / 5.0) * 0.8); }
      // the eyebrow: hairs sweeping toward the temple
      float by = q.y - (15.5 + 0.004 * (q.x + 3.0) * (q.x + 3.0) * 0.5);
      if (by > -2.5 && by < 4.0 && q.x > -24.0 && q.x < 15.0) {
        vec2 hh = vec2(q.x * 0.95 + by * 0.35, by * 1.0 - q.x * 0.28);
        float brow = smoothstep(0.55, 0.75, vn(vec2(hh.x * 0.35, hh.y * 5.5))) * smoothstep(-2.5, -0.5, by) * smoothstep(4.0, 1.5, by) * smoothstep(-24.0, -18.0, q.x) * smoothstep(15.0, 11.0, q.x);
        lash = max(lash, brow * 0.95);
      }
      alb = mix(alb, vec3(0.012, 0.01, 0.009), lash);
      float E = max(dot(n, uMoon), 0.0) * 0.9 + 0.1 * max((dot(n, uMoon) + 0.4) / 1.4, 0.0);
      float sp = pow(max(dot(reflect(-uMoon, n), vd), 0.0), 30.0) * 0.12 * (1.0 - lash);
      col = tone(lit(alb, E + sp, vec3(0.0)));
    } else {
      vec3 n; float t = conic(org, d, 0.0, RC1, QC1, RLIMB, n);
      if (t > 0.0) {                                      // the cornea: its tear film reflects the sky and the Moon; through it, the iris and the pupil
        vec3 p = org + t * d, r = reflect(d, n);
        float c = max(dot(-d, n), 0.0), F = 0.025 + 0.975 * pow(1.0 - c, 5.0);
        vec3 Ls = sky(r);
        float am = acos(clamp(dot(r, uMoon), -1.0, 1.0)), sg = max(0.0048, 2.0 * uS / RC1 * 0.7);
        Ls += vec3(1.0, 0.97, 0.92) * 2200.0 * (0.0048 / sg) * (0.0048 / sg) * exp(-am * am / (sg * sg));
        vec3 dt = refract(d, n, 1.0 / 1.3771);
        vec3 n2; float t2 = conic(p, dt, ZC2, RC2, 0.0, 6.2, n2);
        vec3 p2 = t2 > 0.0 ? p + t2 * dt : p; vec3 da = t2 > 0.0 ? refract(dt, n2, 1.3771 / 1.3374) : dt;
        float ti = (ZIRIS - p2.z) / da.z; vec3 pi = p2 + ti * da; float ri = length(pi.xy);
        vec3 Lin;
        if (ri > uPupil) {                                // the iris: its fibres stretched to the dilated pupil; dark brown, lit by moonlight through the cornea
          float u = fract(atan(pi.y, pi.x) / (2.0 * PI)), vv = clamp((ri - uPupil) / (RIRIS - uPupil), 0.0, 1.0);
          vec3 alb = texture(uIris, vec2(u, vv)).rgb * 0.55;
          alb *= 1.0 - 0.6 * smoothstep(0.86, 1.0, vv);   // the darker limbal ring
          Lin = lit(alb, max(uMoon.z, 0.0) * 0.85, vec3(0.0));
        } else {                                          // the pupil: black, unless we are diving through it
          Lin = vec3(0.0004, 0.0001, 0.0);
        }
        col = tone(Ls * F + Lin * (1.0 - F));
        if (ri <= uPupil && uPup > 0.0) col = mix(col, fundus(pi.xy * 1.12), uPup);
      } else {                                            // the sclera, wet and faintly veined
        float ts = sph(org, d, vec3(0.0, 0.0, ZSC), RSC, false);
        vec3 p = org + max(ts, 0.0) * d, n = normalize(p - vec3(0.0, 0.0, ZSC));
        float vein = smoothstep(0.78, 0.9, vn(p.xy * 2.2 + 3.0)) * smoothstep(5.8, 10.0, length(p.xy));
        vec3 alb = mix(vec3(0.62, 0.57, 0.53), vec3(0.55, 0.22, 0.18), vein * 0.5);
        alb *= 0.75 + 0.25 * smoothstep(13.0, 6.0, length(p.xy));       // shadowed toward the corners
        float sp = pow(max(dot(reflect(d, n), uMoon), 0.0), 400.0) * 400.0;
        col = tone(lit(alb, max(dot(n, uMoon), 0.0) * 0.8 + 0.08, vec3(sp * 0.025)));
      }
    }
  }
  col = mix(col, inside, uIn);
  o = vec4(col * uA, 1.0);
}`;
let progEye = null, progCone = null, progNeu = null;
async function loadEye() {
  const E = await loadJSON(M.eye.file);
  const [iris, fun] = await Promise.all([loadTex(E.iris, { wrapS: true }), loadTex(E.fundus)]);
  progEye = progEye || program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, EYE_FS,
    ['uRT', 'uC', 'uS', 'uRes', 'uA', 'uKey', 'uIn', 'uPup', 'uPupil', 'uFHalf', 'uIris', 'uFundus', 'uMoon', 'uUp', 'uStar', 'uStarC', 'uNS']);
  const Me = M.links[6].M, up = [Me[2], Me[5], Me[8]];
  const st = E.stars.slice(0, 40), S4 = new Float32Array(160), SC = new Float32Array(120);
  st.forEach((s, i) => { S4.set([s.p[0], s.p[1], Math.pow(10, -0.4 * (s.m - 1.0)) * 0.9, 0], i * 4); SC.set(s.c, i * 3); });
  D.eye = { E, iris, fun, up, S4, SC, n: st.length };
  draw();
}
function drawEye(v, a) {
  const Y = D.eye; if (!Y || a <= 0.002) return;
  const pr = progEye; gl.useProgram(pr.p);
  gl.uniformMatrix3fv(pr.u.uRT, true, tr3(v.R)); gl.uniform3f(pr.u.uC, ...v.c); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
  gl.uniform1f(pr.u.uA, a); gl.uniform1f(pr.u.uKey, 0.08);
  gl.uniform1f(pr.u.uIn, smooth(8.0, 4.5, v.w)); gl.uniform1f(pr.u.uPup, smooth(13.0, 8.0, v.w));
  gl.uniform1f(pr.u.uPupil, Y.E.pupil / 2); gl.uniform1f(pr.u.uFHalf, Y.E.half);
  gl.uniform3f(pr.u.uMoon, ...Y.E.moonEye); gl.uniform3f(pr.u.uUp, ...Y.up);
  gl.uniform4fv(pr.u.uStar, Y.S4); gl.uniform3fv(pr.u.uStarC, Y.SC); gl.uniform1i(pr.u.uNS, Y.n);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, Y.iris); gl.uniform1i(pr.u.uIris, 0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, Y.fun); gl.uniform1i(pr.u.uFundus, 1);
  gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.activeTexture(gl.TEXTURE0);
}
// World 11 (the fovea) and World 12 (its neurons), in micrometres from the foveola
async function loadCell() {
  const C = await loadJSON(M.cell.file);
  const [L0, L1] = await Promise.all([loadTex(C.L0, { r8: true }), loadTex(C.L1, { r8: true })]);
  const rb = b64bytes(C.rec), n = C.n, dv = new DataView(rb.buffer), R = new Float32Array(n * 5);
  for (let i = 0; i < n; i++) R.set([dv.getInt16(i * 8, true) * C.pack, dv.getInt16(i * 8 + 2, true) * C.pack, rb[i * 8 + 4] * 0.05, rb[i * 8 + 5], rb[i * 8 + 6] / 255], i * 5);
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, R, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 20, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 20, 8); gl.vertexAttribDivisor(1, 1);
  gl.bindVertexArray(null);
  progCone = progCone || program(CAM + `
layout(location=0) in vec2 aP; layout(location=1) in vec3 aI; uniform float uPx; out vec2 vQ; out vec3 vCol; out float vLit;
void main(){
  vec2 q = vec2((gl_VertexID & 1) == 0 ? -1.0 : 1.0, (gl_VertexID & 2) == 0 ? -1.0 : 1.0);
  float r = 0.5 * aI.x / uS, rr = max(r, 0.6 * uPx);
  float t = aI.y; vCol = t < 0.5 ? vec3(0.62, 0.64, 0.70) : (t < 1.5 ? vec3(1.0, 0.42, 0.30) : (t < 2.5 ? vec3(0.40, 0.95, 0.42) : vec3(0.40, 0.55, 1.0)));
  float s = length(aP) / 7.0; vLit = exp(-0.5 * s * s) + 0.06 * exp(-length(aP) / 30.0);      // Saturn's image: the eye's PSF, FWHM ~14 um, and a faint halo
  vCol *= aI.z * (t < 0.5 ? 0.55 : 1.0) * min(1.0, r / (0.6 * uPx)) * min(1.0, r / (0.6 * uPx));
  vQ = q * rr / max(r, 1e-6);
  gl_Position = clipOf(toView(vec3(aP, 0.0)).xy / uS + q * rr);
}`, `#version 300 es
precision highp float; in vec2 vQ; in vec3 vCol; in float vLit; uniform float uA; out vec4 o;
void main(){ float r2 = dot(vQ, vQ); if (r2 > 2.2) discard; o = vec4(vCol * (exp(-r2 * 2.2) * 0.55) * (1.0 + 9.0 * vLit) * uA, 1.0); }`, [...CAMU, 'uPx', 'uA']);
  progNeu = progNeu || program(`#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`, `#version 300 es
precision highp float;
uniform sampler2D uL0, uL1, uLut; uniform mat3 uRT; uniform vec3 uC; uniform float uS; uniform vec2 uRes; uniform float uA, uL1a;
uniform vec3 uB0, uB1; uniform vec4 uEnc; out vec4 o;
float hash(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
void main(){
  vec2 f = gl_FragCoord.xy - 0.5 * uRes;
  vec3 org = uC + uRT * vec3(f * uS, 0.0), d = uRT * vec3(0.0, 0.0, 1.0);
  if (abs(d.z) < 0.05) discard;
  vec3 p = org + d * (-org.z / d.z);
  vec2 w0 = (p.xy - uB0.xy) / uB0.z; if (any(lessThan(w0, vec2(0.0))) || any(greaterThan(w0, vec2(1.0)))) discard;
  vec2 e0 = min(w0, 1.0 - w0); float fade = smoothstep(0.0, 0.05, min(e0.x, e0.y)) * smoothstep(240.0, 330.0, length(p.xy));   // no neurons over the foveal pit
  float v = texture(uL0, vec2(w0.x, 1.0 - w0.y)).r;
  vec2 w1 = (p.xy - uB1.xy) / uB1.z;
  if (uL1a > 0.0 && all(greaterThan(w1, vec2(0.0))) && all(lessThan(w1, vec2(1.0)))) { vec2 e1 = min(w1, 1.0 - w1); v = mix(v, texture(uL1, vec2(w1.x, 1.0 - w1.y)).r, smoothstep(0.0, 0.08, min(e1.x, e1.y)) * uL1a); }
  v += (hash(gl_FragCoord.xy) - 0.5) / 255.0;
  float ld = uEnc.x + v * (uEnc.y - uEnc.x), t = clamp((ld - uEnc.z) / (uEnc.w - uEnc.z), 0.0, 1.0);
  o = vec4(texture(uLut, vec2(t * (255.0 / 256.0) + 0.5 / 256.0, 0.5)).rgb * uA * fade, 1.0);
}`, ['uL0', 'uL1', 'uLut', 'uRT', 'uC', 'uS', 'uRes', 'uA', 'uL1a', 'uB0', 'uB1', 'uEnc']);
  D.cell = { C, L0, L1, vao, n };
  draw();
}
function drawCell(v, a) {
  const C = D.cell; if (!C || a <= 0.002) return;
  // the fundus photograph behind, while the cells are still too small to see
  const Y = D.eye, kf = smooth(500, 1400, v.w);
  if (Y && kf > 0.01) { const h = Y.E.half * 1000; quad3(v, Y.fun, [0, 0, 0], [h, 0, 0], [0, h, 0], a * kf * 0.9); }
  // photoreceptors (World 11): as adaptive optics shows them, tinted by type (L red, M green, S blue, rods grey), Saturn's light on the fovea
  const kc = smooth(900, 450, v.w);
  if (kc > 0.01) {
    const pr = progCone; gl.useProgram(pr.p); setCam(pr, v); gl.uniform1f(pr.u.uPx, dpr); gl.uniform1f(pr.u.uA, a * kc);
    gl.bindVertexArray(C.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, C.n); gl.bindVertexArray(null);
  }
  // the neurons (World 12): a fluorescent label, in World 1's colours
  const kn = smooth(1700, 900, v.w);
  if (kn > 0.01) {
    const pr = progNeu, B0 = C.C.L0box, B1 = C.C.L1box; gl.useProgram(pr.p);
    gl.uniformMatrix3fv(pr.u.uRT, true, tr3(v.R)); gl.uniform3f(pr.u.uC, ...v.c); gl.uniform1f(pr.u.uS, v.s / dpr); gl.uniform2f(pr.u.uRes, canvas.width, canvas.height);
    gl.uniform1f(pr.u.uA, a * kn); gl.uniform1f(pr.u.uL1a, smooth(420, 260, v.w));
    gl.uniform3f(pr.u.uB0, B0[0], B0[1], B0[2]); gl.uniform3f(pr.u.uB1, B1[0], B1[1], B1[2]); gl.uniform4f(pr.u.uEnc, C.C.enc[0], C.C.enc[1], -0.9, 2.2);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, C.L0); gl.uniform1i(pr.u.uL0, 0);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, C.L1); gl.uniform1i(pr.u.uL1, 2);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lutTex); gl.uniform1i(pr.u.uLut, 1);
    gl.bindVertexArray(null); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.activeTexture(gl.TEXTURE0);
  }
}
function labelsEye(v, a, add) {
  const Y = D.eye; if (!Y || a < 0.3) return;
  const w = v.w;
  if (w > 7.5) {
    if (w < 90) add(S_EYE, [0, -1.2, 0], 'Pupil', `${Y.E.pupil} mm open in the dark`, 8, '', 0, T(S_EYE, [0, 0, -23.92], 7));
    if (w < 60) add(S_EYE, [-4.6, 2.6, -3.0], 'Iris', 'very dark brown', 5, '');
    if (w < 60) add(S_EYE, [5.2, -6.3, -2.4], 'Cornea', '7.7 mm radius of curvature', 4, '');
    const m = Y.E.moonEye, nr = norm3([m[0], m[1], m[2] + 1]);
    if (w < 40) add(S_EYE, [nr[0] * 7.72, nr[1] * 7.72, 0], 'The Moon, reflected', 'in the tear film', 7, 'warm');
    return;
  }
  // inside: the fundus; the sky's image on it (inverted)
  const z = -23.92;
  add(S_EYE, [Y.E.disc[0], Y.E.disc[1] + 1.1, z], 'Optic disc', 'the blind spot', 7, '', 0, T(S_EYE, [Y.E.disc[0], Y.E.disc[1], z + 0.83], 4));
  if (w > 2.2) add(S_EYE, [0, 0, z], 'Fovea', 'Saturn’s image falls here', 9, 'warm', 0, T(S_CELL, [0, 0, 0], 70));
  for (const s of Y.E.stars) if (s.n && s.n !== 'Saturn' && w > 3) add(S_EYE, [s.p[0], s.p[1], z], s.n, 'its image', 4, '');
}
function labelsCell(v, a, add) {
  const C = D.cell; if (!C || a < 0.3) return;
  const w = v.w, d = C.C.door;
  if (w < 900 && w > 18) add(S_CELL, [0, 0, 0], 'Saturn’s light', 'on about 30 cones', 9, 'warm');
  if (w < 400 && w > 40) add(S_CELL, [0, -95, 0], 'Foveola', '199,000 cones per mm², no rods', 5, '');
  if (w < 900 && w > 60) add(S_CELL, [215, 150, 0], 'Rods begin', 'outside the rod-free zone, 0.35 mm across', 4, '');
  if (w < 1800 && w > 120) add(S_CELL, [d[0], d[1], 0], 'Starburst amacrine and ganglion cells', 'a web of neurons', 8, 'warm', 0, T(S_CELL, [d[0], d[1], 0], 300));
}
