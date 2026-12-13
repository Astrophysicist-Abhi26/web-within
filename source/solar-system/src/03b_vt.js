// ---------------------------------------------------------------- virtual textures: mission maps at full resolution
// A map is a pyramid of 256-px tiles (248 px of content + a 4-px border copied from the neighbours, so filtering never
// shows a seam); level k is q*2^k tiles across, level `top` is the mission's native resolution. Tiles travel in blocks
// of 8x8 (one 2048-px WebP). Loaded tiles live in two texture arrays (sRGB colour, linear data); a page table per map,
// one texel per finest tile (slot << 4 | level), tells the shader which loaded tile covers each point - where the finest
// is not loaded yet, its nearest loaded ancestor stands in. The view decides what loads: on each visible patch of a
// world, the level whose texels are about one screen pixel.
const VT = { C: 248, B: 4, S: 256, BL: 8, LV: 9, NONE: 0xFFFF, inflight: 0, MAXF: 6, frame: 1, maps: [], arrived: [] };
VT.small = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent) || MAXTEX < 16384;
VT.cap = { c: VT.small ? 160 : 512, d: VT.small ? 64 : 256 };
VT.ok = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS) >= 256 && !TEST_NOVT();
function TEST_NOVT() { return Q.has('novt'); }
function vtAtlas(kind) {
  const n = VT.cap[kind], t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY, VT.LV, kind === 'c' ? gl.SRGB8_ALPHA8 : gl.RGBA8, VT.S, VT.S, n);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  if (ANISO) gl.texParameterf(gl.TEXTURE_2D_ARRAY, ANISO.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(ANISO.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  return { t, n, kind, owner: new Array(n).fill(null), used: new Int32Array(n), free: Array.from({ length: n }, (_, i) => n - 1 - i), fmt: kind === 'c' ? gl.SRGB8_ALPHA8 : gl.RGBA8 };
}
VT.at = VT.ok ? { c: vtAtlas('c'), d: vtAtlas('d') } : null;
const VT_DUMMY = (() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texImage3D(gl.TEXTURE_2D_ARRAY, 0, gl.RGBA8, 1, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST); return t; })();
VT.fbo = gl.createFramebuffer();
VT.nullPT = (() => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, 1, 1, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, new Uint16Array([VT.NONE]));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); return t; })();

// a map's pyramid, from its manifest entry {q, top, fmt, blocks{'k_bx_by': url}}
function vtMap(b, layer) {
  if (!VT.ok) return null;
  const L = b.tex && b.tex[layer]; if (!L || !L.vt) return null;
  if (L._vt) return L._vt;
  const s = L.vt, nx = s.q << s.top, ny = nx >> 1;
  const m = { b, layer, q: s.q, top: s.top, nx, ny, fmt: s.fmt || 'c', blocks: s.blocks, bl: s.bl || VT.BL, bsh: Math.log2(s.bl || VT.BL), pt: new Uint16Array(nx * ny).fill(VT.NONE), res: new Map(), dirty: true, tex: null,
    want: [], wantSet: new Set(), lon0: L.lon0 ?? -180, east: L.east ?? 1, pending: new Set(), last: 0 };
  // (made on a spare unit: binding it on whatever unit is active could leave an integer texture under a float sampler)
  gl.activeTexture(gl.TEXTURE16); m.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, m.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, nx, ny, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, m.pt);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  L._vt = m; VT.maps.push(m); return m;
}
const vtKey = (k, x, y) => k * 1e8 + y * 1e4 + x;
const vtRows = (m, k) => ((m.q << k) + 1) >> 1;
function vtSetResident(m, k, tx, ty, slot) {
  m.res.set(vtKey(k, tx, ty), slot);
  const sh = m.top - k, x0 = tx << sh, y0 = ty << sh, n = 1 << sh, x1 = Math.min(x0 + n, m.nx), y1 = Math.min(y0 + n, m.ny);
  for (let y = y0; y < y1; y++) for (let x = x0, i = y * m.nx + x0; x < x1; x++, i++) { const e = m.pt[i]; if (e === VT.NONE || (e & 15) <= k) m.pt[i] = (slot << 4) | k; }
  m.dirty = true;
}
function vtEvict(A, slot) {
  const o = A.owner[slot]; if (!o) return; A.owner[slot] = null;
  const m = o.m, k = o.k; m.res.delete(vtKey(k, o.tx, o.ty));
  const sh = m.top - k, x0 = o.tx << sh, y0 = o.ty << sh, n = 1 << sh, x1 = Math.min(x0 + n, m.nx), y1 = Math.min(y0 + n, m.ny);
  for (let y = y0; y < y1; y++) for (let x = x0, i = y * m.nx + x0; x < x1; x++, i++) {
    if ((m.pt[i] >> 4) !== slot || (m.pt[i] & 15) !== k) continue;
    let e = VT.NONE; for (let j = k - 1; j >= 0; j--) { const s = m.res.get(vtKey(j, x >> (m.top - j), y >> (m.top - j))); if (s != null) { e = (s << 4) | j; break; } }
    m.pt[i] = e;
  }
  m.dirty = true;
}
function vtAlloc(A) {
  if (A.free.length) return A.free.pop();
  let best = -1, bu = VT.frame - 1;                 // the least recently used slot that this frame and the last did not need
  for (let i = 0; i < A.n; i++) if (A.used[i] < bu) { bu = A.used[i]; best = i; }
  if (best >= 0) vtEvict(A, best);
  return best;
}
// which tiles of map m the view needs: descend the pyramid from level 0, refining a visible tile while its texels
// would cover more than a pixel; the leaves (and their ancestors, as stand-ins) are wanted
function vtSelect(m, B, pxAng, budget) {
  const b = m.b, R = Math.max(...b.radii) + cloudTopOf(b), Mt = mT(b.M);
  const cb = mv(Mt, vsub(B.C, b.pos)), dc = vlen(cb), cn = vscl(cb, 1 / dc), Fb = mv(Mt, B.F);
  const latc = Math.asin(clamp(cn[2], -1, 1)), lonc = Math.atan2(cn[1], cn[0]);
  const halfDiag = Math.atan(Math.tan(cam.fov / 2) * Math.hypot(1, W / H)) + 0.04, horizon = R / dc - 0.03;
  const Qf = VT.small ? 1.6 : 1.1, want = [], set = new Set();
  let cur = []; for (let ty = 0; ty < vtRows(m, 0); ty++) for (let tx = 0; tx < m.q; tx++) cur.push([tx, ty]);
  for (let k = 0; k <= m.top && cur.length; k++) {
    const nk = m.q << k, hw = Math.PI / nk, next = [], sk = 2 * Math.PI * R / (nk * VT.C);
    for (const [tx, ty] of cur) {
      const lonC = (m.lon0 + m.east * 360 * (tx + 0.5) / nk) * D2R;
      const latN = Math.PI / 2 - 2 * Math.PI * ty / nk, latS = Math.max(-Math.PI / 2, Math.PI / 2 - 2 * Math.PI * (ty + 1) / nk);
      if (latN < -Math.PI / 2) continue;
      // the point of the tile nearest the camera's direction, and the horizon test
      let dl = lonc - lonC; dl = Math.atan2(Math.sin(dl), Math.cos(dl));
      const ls = clamp(latc, latS, latN), lo = lonC + clamp(dl, -hw, hw);
      const P = [R * Math.cos(ls) * Math.cos(lo), R * Math.cos(ls) * Math.sin(lo), R * Math.sin(ls)];
      if (vdot(P, cn) / R < horizon && k > 0) continue;
      // in the view cone?
      const latM = 0.5 * (latN + latS), Pc = [R * Math.cos(latM) * Math.cos(lonC), R * Math.cos(latM) * Math.sin(lonC), R * Math.sin(latM)];
      const v = vsub(Pc, cb), dv = vlen(v), rT = R * Math.hypot(hw * Math.cos(latM), 0.5 * (latN - latS)) * 1.25;
      if (k > 0 && Math.acos(clamp(vdot(v, Fb) / dv, -1, 1)) - Math.asin(Math.min(1, rT / dv)) > halfDiag) continue;
      const d = Math.max(vlen(vsub(P, cb)), 1e-3);
      const key = vtKey(k, tx, ty); set.add(key);
      if (k < m.top && sk / (d * pxAng) > Qf && want.length + next.length + 4 < budget) {
        for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) { const cx = 2 * tx + i, cy = 2 * ty + j; if (cy < vtRows(m, k + 1)) next.push([cx, cy]); }
      } else want.push([k, tx, ty, d]);
    }
    cur = next;
  }
  m.want = want; m.wantSet = set; m.last = VT.frame;
}
function vtTouch(m) {                                // keep what the view uses from being evicted
  const A = VT.at[m.fmt];
  for (const key of m.wantSet) { const s = m.res.get(key); if (s != null) A.used[s] = VT.frame; }
}
// requests: for each wanted tile, the coarsest tile on its chain that is not loaded yet; coarse levels first
function vtRequests(out) {
  for (const m of VT.maps) {
    if (m.last !== VT.frame) continue;
    for (const [k, tx, ty, d] of m.want) {
      let kk = 0, x = 0, y = 0, found = false;
      for (kk = 0; kk <= k; kk++) { x = tx >> (k - kk); y = ty >> (k - kk); if (!m.res.has(vtKey(kk, x, y))) { found = true; break; } }
      if (!found) continue;
      const bk = kk + '_' + (x >> m.bsh) + '_' + (y >> m.bsh); if (m.pending.has(bk)) continue;
      out.push({ m, k: kk, bk, d });
    }
  }
}
async function vtFetch(m, bk) {
  try {
    const url = m.blocks[bk]; if (!url) return;
    const r = await fetch(url); if (!r.ok) throw new Error(r.status);
    const bmp = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    VT.arrived.push({ m, bk, bmp });
  } catch (e) { console.warn('vt block', m.b.name, m.layer, bk, e); m.blocks[bk] = null; }
  finally { VT.inflight--; m.pending.delete(bk); }
}
// a block that arrived: into a scratch texture (with its mip chain), then the wanted tiles are copied level by level into the atlas
function vtUpload(m, bk, bmp) {
  const A = VT.at[m.fmt], [k, bx, by] = bk.split('_').map(Number), nk = m.q << k, rows = vtRows(m, k);
  const tiles = [];
  for (let j = 0; j < m.bl; j++) for (let i = 0; i < m.bl; i++) {
    const tx = bx * m.bl + i, ty = by * m.bl + j; if (tx >= nk || ty >= rows) continue;
    const key = vtKey(k, tx, ty); if (m.res.has(key)) continue;
    if (!m.wantSet.has(key) && k > 1) continue;      // levels 0 and 1 are always kept whole
    tiles.push([i, j, tx, ty]);
  }
  if (!tiles.length) { bmp.close(); return; }
  gl.activeTexture(gl.TEXTURE16); const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  gl.texImage2D(gl.TEXTURE_2D, 0, A.fmt, gl.RGBA, gl.UNSIGNED_BYTE, bmp); gl.generateMipmap(gl.TEXTURE_2D); bmp.close();
  const slots = [];
  for (const [i, j, tx, ty] of tiles) { const s = vtAlloc(A); if (s < 0) break; A.owner[s] = { m, k, tx, ty }; A.used[s] = VT.frame; slots.push([s, i, j, tx, ty]); }
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER, VT.fbo); gl.bindTexture(gl.TEXTURE_2D_ARRAY, A.t);
  for (let lv = 0; lv < VT.LV; lv++) {
    gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, lv);
    const sz = VT.S >> lv;
    for (const [s, i, j] of slots) gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY, lv, 0, 0, s, i * sz, j * sz, sz, sz);
  }
  gl.framebufferTexture2D(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, null, 0); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
  gl.deleteTexture(t);
  for (const [s, , , tx, ty] of slots) vtSetResident(m, k, tx, ty, s);
}
// once per frame, before drawing: what each visible map needs, what to fetch, what has arrived
function vtFrame(B, pxAng) {
  if (!VT.ok) return;
  VT.frame++;
  const active = [];
  for (const b of BODIES) {
    if (!b.onScreen || !b.tex || b.pxR < 1) continue;
    const list = b.id === 10 ? (sunChannel() === 'wl' ? ['wl', 'mag'] : [sunChannel()]) : ['albedo', 'albedo_pub', 'normal', 'clouds', 'night', 'radar', 'ir'];
    for (const layer of list) { const m = vtMap(b, layer); if (m && (b.id === 10 || vtLayerOn(b, layer))) active.push(m); }
  }
  for (const kind of ['c', 'd']) {
    const ms = active.filter(m => m.fmt === kind); if (!ms.length) continue;
    const budget = Math.floor(VT.cap[kind] * 0.8 / ms.length);
    for (const m of ms) { vtSelect(m, B, pxAng, budget); vtTouch(m); }
  }
  // uploads (a few per frame, so a burst of arrivals does not stall a frame)
  for (let n = 0; n < 3 && VT.arrived.length; n++) { const a = VT.arrived.shift(); vtUpload(a.m, a.bk, a.bmp); }
  // requests
  if (VT.inflight < VT.MAXF) {
    const req = []; vtRequests(req);
    req.sort((a, b) => a.k - b.k || a.d - b.d);
    for (const r of req) { if (VT.inflight >= VT.MAXF) break; if (r.m.pending.has(r.bk) || !r.m.blocks[r.bk]) continue; r.m.pending.add(r.bk); VT.inflight++; vtFetch(r.m, r.bk); }
  }
  gl.activeTexture(gl.TEXTURE16);
  for (const m of active) if (m.dirty) { gl.bindTexture(gl.TEXTURE_2D, m.tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, m.nx, m.ny, gl.RED_INTEGER, gl.UNSIGNED_SHORT, m.pt); m.dirty = false; }
}
function vtLayerOn(b, layer) {
  if (layer === 'clouds') return layers.clouds; if (layer === 'night') return layers.lights;
  if (layer === 'radar' || layer === 'ir') return !!underOf(b); if (layer === 'albedo_pub') return !underOf(b) && albOf(b) === 'albedo_pub';
  if (layer === 'albedo') return (!underOf(b) || b.under !== 'albedo') && albOf(b) === 'albedo';
  return true;
}
// bind a map's page table to a texture unit and describe it to the shader (nx, top, q, on)
function vtBind(u, unit, ptName, infoName, m) {
  const ok = !!(m && m.tex);                         // a map whose page table is not made yet reads as absent
  gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, ok ? m.tex : VT.nullPT); gl.uniform1i(u[ptName], unit);
  gl.uniform4i(u[infoName], ok ? m.nx : 1, ok ? m.top : 0, ok ? m.q : 1, ok ? 1 : 0);
}
function vtStats() { const s = {}; for (const k of ['c', 'd']) if (VT.at) s[k] = VT.at[k].n - VT.at[k].free.length; s.inflight = VT.inflight; s.maps = VT.maps.map(m => m.b.name + '/' + m.layer + ':' + m.res.size); return s; }
