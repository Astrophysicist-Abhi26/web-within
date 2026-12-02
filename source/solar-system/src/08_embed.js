// ---------------------------------------------------------------- inside The Web Within
// The Web Within shows this engine for World 6 (the Solar System) and for Earth (World 7), and hands the camera over in
// both directions. A view travels as { space: 'ecl' | 'earth', P, R, U, B, w }: the pivot (heliocentric J2000 ecliptic
// km, or Earth-fixed km), the view's right, up and back axes in the same frame, and the width of the view at the pivot
// (km). The host is orthographic and this engine is not, so the distance is chosen to match what you see: the width of
// the view at the pivot, or, for a world at the pivot, the size of its disc; over Earth's surface, the scale of the ground.
if (EMBED) {
  const tanH = () => Math.tan(cam.fov / 2) * innerWidth / Math.max(1, innerHeight);
  // the camera's distance from the pivot for a view w km wide: 'plane' (a point in space), 'disc' (a world of radius R
  // at the pivot: its disc as wide as in the host), 'surf' (the ground below the camera at the host's scale, easing into
  // 'disc' once the whole world is in view)
  function distFor(w, R, mode) {
    const t = tanH();
    if (!R || mode === 'plane') return w / (2 * t);
    const disc = R / Math.sin(Math.atan(2 * R * t / w));
    if (mode !== 'surf') return disc;
    const surf = R + w / (2 * t), x = clamp(Math.log(w / (2 * R)) / Math.LN2, 0, 1);
    return Math.exp(Math.log(surf) * (1 - x) + Math.log(disc) * x);
  }
  function widthFor(d, R, mode) {                                  // the inverse (distFor grows with w)
    if (!R || mode === 'plane') return d * 2 * tanH();
    let lo = Math.log(R * 1e-7), hi = Math.log(d * 1e3 + R);
    for (let i = 0; i < 90; i++) { const m = 0.5 * (lo + hi); if (distFor(Math.exp(m), R, mode) > d) hi = m; else lo = m; }
    return Math.exp(0.5 * (lo + hi));
  }
  const IISC = [12.935, 77.567];                                   // planetocentric latitude, east longitude (deg)
  let lastWorld = 0, settleF = 0, firstShow = true;
  function toEcl(v) {                                              // a view in Earth-fixed km -> ecliptic
    if (v.space !== 'earth') return v;
    const E = BYID.get(399), M = E.M;
    return { space: 'ecl', P: vadd(E.pos, mv(M, v.P)), R: mv(M, v.R), U: mv(M, v.U), B: mv(M, v.B), w: v.w };
  }
  // the world at the middle of a view (within 2% of its width of the line of sight, near the pivot's depth), biggest first
  function pickBody(P, B, w) {
    let best = null;
    for (const b of BODIES) {
      if (!b.pos || b.kind === 'comet' || b.kind === 'ringpt' || b.R < 50) continue;
      const d = vsub(b.pos, P), along = vdot(d, B), lat = vlen(vsub(d, vscl(B, along)));
      if (lat < 0.02 * w + 0.05 * b.R && Math.abs(along) < Math.max(0.5 * w, 20 * b.R) && (!best || b.R > best.R)) best = b;
    }
    return best;
  }
  let lastKey = '';
  function setView(v0, keepExposure) {
    // the host may send the same view every frame while it waits for this one to be ready: only a change counts
    const q = v0.w * 0.002, key = [v0.space, ...v0.P.map(x => Math.round(x / q)), ...v0.B.map(x => x.toFixed(4)), ...v0.R.map(x => x.toFixed(4)), Math.round(Math.log(v0.w) * 300)].join();
    if (key === lastKey && keepExposure) return; lastKey = key;
    const v = toEcl(v0), r0 = vlen(v0.P);
    fly = null; zoomVel = 0;
    const onGround = v0.space === 'earth' && r0 > 6340 && r0 < 6400;      // the host's pivot on Earth's surface
    const nearE = v0.space === 'earth' && r0 < 3 * 6378.137;               // the pivot near Earth, off its surface
    let b = onGround || nearE ? BYID.get(399) : pickBody(v.P, v.B, v.w), dirv = v.B, dist;
    if (onGround) {                                                // over the ground: the camera above the pivot
      const C = vadd(v.P, vscl(v.B, distFor(v.w, b.R, 'surf') - b.R)), rel = vsub(C, b.pos);
      dist = vlen(rel); dirv = vscl(rel, 1 / dist);
    } else dist = b ? distFor(v.w, b.R, 'disc') : distFor(v.w, 0, 'plane');
    cam.target = b; cam.T = b ? null : v.P.slice();
    cam.dist = Math.max(dist, b ? minDist() : 1);
    cam.pitch = clamp(Math.asin(clamp(dirv[2], -1, 1)), -1.5699, 1.5699); cam.yaw = Math.atan2(dirv[1], dirv[0]);
    cam.roll = 0; const B0 = camBasis();
    cam.roll = Math.atan2(vdot(v.R, B0.U), vdot(v.R, B0.R));      // the host's 'up' kept: a roll about the line of sight
    state.sel = b;
    if (!keepExposure) state.adaptReset = true;
    settleF = 0;
  }
  function viewNow() {
    const B = camBasis(), t = cam.target, Bk = vscl(B.F, -1);
    if (t && (t.id === 399 || t.id === 301)) {
      const E = BYID.get(399), Mt = mT(E.M);
      const w = widthFor(cam.dist, t.R, t.id === 399 ? 'surf' : 'disc');
      if (w < 1e5 && vlen(vsub(t.pos, E.pos)) < 2e6) {
        const P = t.id === 399 ? vscl(vnorm(vsub(B.C, t.pos)), t.R) : vsub(t.pos, E.pos);    // the ground below the camera, or the Moon
        return { space: 'earth', P: mv(Mt, P), R: mv(Mt, B.R), U: mv(Mt, B.U), B: mv(Mt, Bk), w };
      }
    }
    const P = cam.T || (t ? t.pos : [0, 0, 0]);
    const w = t && t.kind !== 'ringpt' ? widthFor(cam.dist, t.R, 'disc') : widthFor(cam.dist, 0, 'plane');
    return { space: 'ecl', P: P.slice(), R: B.R, U: B.U, B: Bk, w };
  }
  const viewWidth = () => { const t = cam.target; return t && t.kind !== 'ringpt' ? widthFor(cam.dist, t.R, t.id === 399 ? 'surf' : 'disc') : widthFor(cam.dist, 0, 'plane'); };
  EMBED.exitTo = (kind) => { if (EMBED.paused || !EMBED.visible) return; zoomVel = 0; EMBED.onExit(kind, viewNow()); };
  // zooming: out past the host's threshold, or down onto Bengaluru, hands the view back (not while a world is held)
  EMBED.zoomed = (k) => {
    if (EMBED.hold || fly || !EMBED.visible) return;
    if (k > 0 && viewWidth() > EMBED.W_OUT_KM) return EMBED.exitTo('out');
    const t = cam.target;
    if (k < 0 && t && t.id === 399 && 2 * (cam.dist - t.R) * tanH() < EMBED.W_EIN_KM) {
      const ll = bodyLatLon(t, vnorm(vsub(cam.C, t.pos))), dLon = ((ll.lon - IISC[1]) % 360 + 540) % 360 - 180;
      if (Math.hypot(ll.lat - IISC[0], dLon * Math.cos(IISC[0] * D2R)) < 10) EMBED.exitTo('earth');      // over South India
    }
  };
  function setHud(n) {
    const e = document.getElementById('eyebrow'), h = document.getElementById('wname'), p = document.getElementById('wdesc');
    if (e) e.textContent = `World ${n} of 12`;
    if (h) h.textContent = n === 7 ? 'Earth' : 'The Solar System';
    if (p) p.textContent = n === 7 ? EMBED.desc7 : EMBED.desc6;
  }
  EMBED.tick = () => {
    settleF++;
    const t = cam.target || (fly && fly.b), n = t && (t.id === 399 || t.id === 301) && cam.dist < 1.2e6 ? 7 : 6;
    if (n !== lastWorld) { lastWorld = n; setHud(n); EMBED.onWorld(n); }
  };
  EMBED.api = {
    setView, view: viewNow, distFor, widthFor,
    pause() { EMBED.paused = true; },
    resume() { EMBED.paused = false; if (!EMBED.looping) { EMBED.looping = true; lastT = performance.now(); requestAnimationFrame(frame); } },
    settled: () => settleF > 8 && VT.inflight === 0 && texLoading === 0,
    shown() { if (firstShow) { firstShow = false; hint.style.opacity = 1; setTimeout(hideHint, 9000); } },
    // the world buttons for 6 and 7 while this engine is showing: the same framings as the host's
    home(n) {
      if (n === 6) { const S = BYID.get(10), y = 1.5157; flyTo(S, distFor(75 * AU, S.R, 'disc'), null, [Math.cos(y) * 9e-4, Math.sin(y) * 9e-4, 1]); }
      else { const E = BYID.get(399), la = IISC[0] * D2R, lo = IISC[1] * D2R;
        flyTo(E, distFor(16000, E.R, 'surf'), null, mv(E.M, [Math.cos(la) * Math.cos(lo), Math.cos(la) * Math.sin(lo), Math.sin(la)])); }
      infoEl.hidden = true;
    },
    world: () => lastWorld,
  };
}
