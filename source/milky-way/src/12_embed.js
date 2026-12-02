// ---------------------------------------------------------------- inside The Web Within
// The Web Within shows this engine for World 4 and hands the camera over in both directions. A view travels as
// { space: 'gal', P, R, U, B, w }: the pivot (kpc, this frame: x toward l = 270 deg, y from the Sun to the centre, z north),
// the view's right, up and back axes, and the width of the view at the pivot (kpc). The host is orthographic and this
// engine is not: the distance is chosen so that the width at the pivot is the same.
if (EMBED) {
  const tanH = () => Math.tan(cam.fov / 2) * VW() / Math.max(1, VH());
  const distFor = (w) => w / (2 * tanH()), widthFor = (d) => d * 2 * tanH();
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  let settleF = 0, firstShow = true, lastKey = '';
  function setViewE(v, keep) {
    // the host may send the same view every frame while it waits for this one to be ready: only a change counts
    const q = v.w * 0.002, key = [...v.P.map(x => Math.round(x / q)), ...v.B.map(x => x.toFixed(4)), ...v.R.map(x => x.toFixed(4)), Math.round(Math.log(v.w) * 300)].join();
    if (key === lastKey && keep) return; lastKey = key;
    fly = null; zoomVel = 0; cam.follow = false;
    cam.T = v.P.slice(); cam.D = Math.min(DMAX, Math.max(DMIN, distFor(v.w)));
    const F = v.B.map(x => -x);
    cam.pitch = Math.asin(Math.max(-1, Math.min(1, -F[2]))); cam.yaw = Math.atan2(F[0], F[1]);
    cam.roll = 0; const B0 = basis(); cam.roll = Math.atan2(dot(v.R, B0.U), dot(v.R, B0.R));    // the host's 'up' kept
    if (!keep) state.adaptReset = true;
    settleF = 0;
  }
  function viewNow() { const B = basis(); return { space: 'gal', P: cam.T.slice(), R: B.R.slice(), U: B.U.slice(), B: B.F.map(x => -x), w: widthFor(cam.D) }; }
  EMBED.exitTo = (kind) => { if (EMBED.paused || !EMBED.visible) return; zoomVel = 0; EMBED.onExit(kind, viewNow()); };
  // zooming: out past the host's threshold (the Local Group), or down onto the Sun (the stars Gaia measured) hands the view back
  EMBED.zoomed = (k) => {
    if (EMBED.hold || fly || !EMBED.visible) return;
    const w = widthFor(cam.D);
    if (k > 0 && w > EMBED.W_OUT) return EMBED.exitTo('out');
    if (k < 0 && w < EMBED.W_SUN) { const s = sunAt(state.t); if (Math.hypot(cam.T[0] - s[0], cam.T[1] - s[1], cam.T[2] - s[2]) < 0.35 * w + 0.03) EMBED.exitTo('sun'); }
  };
  EMBED.tick = () => { settleF++; };
  EMBED.api = {
    setView: setViewE, view: viewNow, distFor, widthFor,
    pause() { EMBED.paused = true; },
    resume() { EMBED.paused = false; if (!EMBED.looping) { EMBED.looping = true; lastT = performance.now(); requestAnimationFrame(render); } },
    settled: () => settleF > 8 && MAP.ready,
    shown() { if (firstShow) { firstShow = false; hint.style.opacity = 1; setTimeout(hideHint, 9000); } resize(); },
    home(n) { if (n === 4) { const v = VIEWS[0]; flyTo({ ...v, T: [0, -1.5, 0], D: distFor(44), roll: 0 }, 2.2); } },
    world: () => 4,
  };
}
