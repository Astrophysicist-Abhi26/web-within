// ======================= World 4 in full: the Milky Way engine =======================
// Views of the Milky Way narrower than ~150 kpc are handed to the Milky Way engine, built into this page (its own WebGL
// canvas and controls, in a shadow root over this one): ESA's Gaia-based map made three-dimensional, stars on real orbits,
// the Magellanic Clouds and the Galactic centre. The same camera crosses over, crossfaded once the engine's maps are in.
// Zooming out past ~260 kpc (the Local Group), or down onto the Sun below ~1.2 kpc (the stars Gaia measured, World 5),
// hands the view back here; so do the world buttons for other worlds. Where it cannot start, World 4 stays as drawn here.
const MWX = { st: 'off', api: null, boot: null, host: null, emb: null, t0: 0, tm: 0, failed: false, tries: 0 };
const MW_IN = 150, MW_OUT = 260, MW_SUN_IN = 2.5, MW_SUN_OUT = 1.2;      // kpc: widths of the view
function mwBoot() {
  if (MWX.boot || MWX.failed) return;
  if (!window.MWMAIN) { if (++MWX.tries < 40) setTimeout(mwBoot, 500); else MWX.failed = true; return; }
  const h = document.createElement('div'); h.id = 'mwHost'; h.className = 'sshost';
  document.body.insertBefore(h, document.querySelector('.railwrap'));
  MWX.host = h;
  MWX.emb = { host: h, base: 'mw/', query: '', paused: true, visible: false, hold: holdOn,
    W_OUT: MW_OUT, W_SUN: MW_SUN_OUT,
    desc4: 'ESA’s Gaia-based map of our Galaxy made three-dimensional: its light and dust in their measured layers, the bar and bulge in their own shape, stars on real orbits, the Magellanic Clouds and the black hole at the centre. Drag to turn, scroll to zoom; zoom out past 260 kpc for the Local Group, into the Sun for World 5.',
    onExit: (kind, v) => mwExit(kind, v),
    onWorld: n => { if (MWX.st === 'in' || MWX.st === 'on') setWorld(n, null); } };
  MWX.boot = window.MWMAIN(MWX.emb).then(api => { MWX.api = api; draw(); })
    .catch(e => { console.error('Milky Way engine:', e); MWX.failed = true; });
}
function mwWant() {             // is this a view the Milky Way engine should show?
  if (MWX.failed || pilot || ptrs.size || $('veil').classList.contains('on') || SSX.st !== 'off') return false;
  if (cam.s !== S_GAL || cam.w > MW_IN) return false;
  const c = cam.c; if (Math.hypot(c[0], c[1], c[2]) > 0.6 * cam.w + 60) return false;       // looking at Andromeda or beyond
  if (cam.w < MW_SUN_IN && Math.hypot(c[0], c[1] + M.R0, c[2]) < 0.35 * cam.w + 0.03) return false;   // at the Sun: World 5 is here
  return true;
}
function mwViewOut() {          // this camera as the engine takes it (the same frame: kpc, x toward l = 270 deg, y to the centre)
  const R = viewOf(cam.s).R;
  return { space: 'gal', R: [R[0], R[1], R[2]], U: [R[3], R[4], R[5]], B: [R[6], R[7], R[8]], P: cam.c.slice(), w: cam.w };
}
function mwApply(v) {           // the engine's camera, taken over here
  cam.s = S_GAL; cam.c = v.P.slice(); cam.w = v.w;
  const RVw = mm3([...v.R, ...v.U, ...v.B], tr3(F[S_GAL]));
  autoKey = ''; const qa = qAutoNow();
  cam.qu = qnorm(qmul(quatOf(RVw), qinv(qa))); RVkey = '';
  settle();
}
function mwCheck() {            // after each frame here
  if (MWX.st !== 'off') return;
  if (!MWX.boot && cam.s === S_GAL && cam.w < 3 * MW_IN) mwBoot();
  if (MWX.api && mwWant()) {
    MWX.st = 'warm'; MWX.t0 = performance.now(); MWX.emb.visible = false;
    MWX.api.setView(mwViewOut()); MWX.api.resume();
    requestAnimationFrame(mwTick);
  }
}
function mwTick() {             // the engine renders unseen, following this camera, until its view has settled
  if (MWX.st !== 'warm') return;
  if (!mwWant()) { MWX.st = 'off'; MWX.api.pause(); return; }
  MWX.api.setView(mwViewOut(), true);
  const t = performance.now() - MWX.t0;
  if ((MWX.api.settled() && t > 400) || t > 4000) { mwShow(); return; }
  requestAnimationFrame(mwTick);
}
function mwShow() {
  MWX.st = 'in'; MWX.emb.visible = true; MWX.emb.hold = holdOn;
  stopAuto(); closeMenu(); $('sheet').hidden = true; $('aboutBtn').setAttribute('aria-expanded', 'false');
  MWX.host.classList.add('on'); document.body.classList.add('ss-on');
  setWorld(4, null); MWX.api.shown();
  clearTimeout(MWX.tm); MWX.tm = setTimeout(() => { if (MWX.st === 'in') MWX.st = 'on'; }, 400);
}
function mwExit(kind, v) {      // the engine hands the view back: 'out' (the Local Group), 'sun' (World 5), 'nav' (a world button)
  if (MWX.st !== 'on' && MWX.st !== 'in') return;
  stopAuto(); mwApply(v);
  MWX.st = 'out'; MWX.emb.visible = false;
  document.body.classList.remove('ss-on'); MWX.host.classList.remove('on');
  shownKey = ''; resCache = null; draw();
  clearTimeout(MWX.tm); MWX.tm = setTimeout(() => { if (MWX.st === 'out') { MWX.st = 'off'; MWX.api.pause(); draw(); } }, 450);
}
setInterval(() => { if (MWX.st === 'off' && MWX.api && cam.s === S_GAL) mwCheck(); }, 700);   // a view left at rest
