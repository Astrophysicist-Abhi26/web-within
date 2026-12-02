// ======================= Worlds 6 and 7 in full: the Solar System engine =======================
// Inside the Solar System (from ~200 AU in) and around Earth (views wider than ~12,000 km) the view is handed to the Solar System
// engine, built into this page (its own WebGL canvas and controls, in a shadow root over this one): the same camera,
// crossfaded once its maps for that view have arrived. Zooming out past ~400 AU, or down toward Bengaluru below ~6,000 km,
// hands the view back here; so do the world buttons for other worlds. Where it cannot start, World 6 stays as drawn here.
const SSX = { st: 'off', api: null, boot: null, host: null, emb: null, t0: 0, tm: 0, failed: false, tries: 0 };
const SS_IN_AU = 200, SS_EOUT_KM = 12000, AUKM = 149597870.7;      // Earth: the whole globe there, Bengaluru by night (below 6,000 km) here
function ssBoot() {
  if (SSX.boot || SSX.failed) return;
  if (!window.SSMAIN) { if (++SSX.tries < 40) setTimeout(ssBoot, 500); else SSX.failed = true; return; }
  const h = document.createElement('div'); h.id = 'ssHost'; h.className = 'sshost';
  document.body.insertBefore(h, document.querySelector('.railwrap'));
  SSX.host = h;
  SSX.emb = { host: h, base: 'ss/', query: 't=2026-11-24T14:30:00Z', paused: true, visible: false, hold: holdOn,
    W_OUT_KM: 2 * SS_IN_AU * AUKM, W_EIN_KM: SS_EOUT_KM / 2, iiscName: 'Indian Institute of Science · World 8',
    desc6: 'Every planet, moon, ring and comet where it is at the time shown, from the maps the missions made and the physics of each world. Drag to turn, scroll to zoom, double-click a world to fly there; zoom out past 400 AU to go on.',
    desc7: 'Earth at the time shown: NASA’s Blue Marble ground, the clouds VIIRS saw on 26 November 2026 (NOAA-20 and NOAA-21), city lights on the night side, and the Moon. Zoom into Bengaluru for World 8.',
    onExit: (kind, v) => ssExit(kind, v),
    onWorld: n => { if (SSX.st === 'in' || SSX.st === 'on') setWorld(n, null); } };
  SSX.boot = window.SSMAIN(SSX.emb).then(api => { SSX.api = api; draw(); })
    .catch(e => { console.error('Solar System engine:', e); SSX.failed = true; });
}
function ssWant() {             // is this a view the Solar System engine should show?
  if (SSX.failed || pilot || ptrs.size || $('veil').classList.contains('on') || MWX.st !== 'off') return false;
  if (cam.s === S_SS) return cam.w < SS_IN_AU;
  if (cam.s === S_EARTH) return cam.w > SS_EOUT_KM;
  return false;
}
function ssViewOut() {          // this camera as the engine takes it: the view's axes, the pivot, the width
  const R = viewOf(cam.s).R, o = { R: [R[0], R[1], R[2]], U: [R[3], R[4], R[5]], B: [R[6], R[7], R[8]] };
  return cam.s === S_SS ? Object.assign(o, { space: 'ecl', P: sc3(cam.c, AUKM), w: cam.w * AUKM }) : Object.assign(o, { space: 'earth', P: cam.c.slice(), w: cam.w });
}
function ssApply(v) {           // the engine's camera, taken over here
  const s = v.space === 'earth' ? S_EARTH : S_SS, k = s === S_SS ? 1 / AUKM : 1;
  cam.s = s; cam.c = sc3(v.P, k); cam.w = v.w * k;
  const RVw = mm3([...v.R, ...v.U, ...v.B], tr3(F[s]));
  autoKey = ''; const qa = qAutoNow();
  cam.qu = qnorm(qmul(quatOf(RVw), qinv(qa))); RVkey = '';
  settle();
}
function ssCheck() {            // after each frame here
  if (SSX.st !== 'off') return;
  if (!SSX.boot && cam.s >= S_SN && cam.s <= S_EARTH) ssBoot();
  if (SSX.api && ssWant()) {
    SSX.st = 'warm'; SSX.t0 = performance.now(); SSX.emb.visible = false;
    SSX.api.setView(ssViewOut()); SSX.api.resume();
    requestAnimationFrame(ssTick);
  }
}
function ssTick() {             // the engine renders unseen, following this camera, until its maps for the view are in
  if (SSX.st !== 'warm') return;
  if (!ssWant()) { SSX.st = 'off'; SSX.api.pause(); return; }
  SSX.api.setView(ssViewOut(), true);
  const t = performance.now() - SSX.t0;
  if ((SSX.api.settled() && t > 300) || t > 3500) { ssShow(); return; }
  requestAnimationFrame(ssTick);
}
function ssShow() {
  SSX.st = 'in'; SSX.emb.visible = true; SSX.emb.hold = holdOn;
  stopAuto(); closeMenu(); $('sheet').hidden = true; $('aboutBtn').setAttribute('aria-expanded', 'false');
  SSX.host.classList.add('on'); document.body.classList.add('ss-on');
  setWorld(SSX.api.world() || mainWorld(), null); SSX.api.shown();
  clearTimeout(SSX.tm); SSX.tm = setTimeout(() => { if (SSX.st === 'in') SSX.st = 'on'; }, 400);
}
function ssExit(kind, v) {      // the engine hands the view back: 'out' (past 400 AU), 'earth' (onto Bengaluru), 'iisc' (its label), 'nav'
  if (SSX.st !== 'on' && SSX.st !== 'in') return;
  stopAuto(); ssApply(v);
  SSX.st = 'out'; SSX.emb.visible = false;
  document.body.classList.remove('ss-on'); SSX.host.classList.remove('on');
  shownKey = ''; resCache = null; draw();
  clearTimeout(SSX.tm); SSX.tm = setTimeout(() => { if (SSX.st === 'out') { SSX.st = 'off'; SSX.api.pause(); draw(); } }, 450);
  if (kind === 'iisc') go(homeT(8));
}
setInterval(() => { if (SSX.st === 'off' && SSX.api && (cam.s === S_SS || cam.s === S_EARTH)) ssCheck(); }, 700);   // a view left at rest
function goWorld(n) {           // a world button
  if (SSX.st === 'on' || SSX.st === 'in') {
    if (n === 6 || n === 7) { SSX.api.home(n); return; }          // the engine flies there itself
    ssExit('nav', SSX.api.view());
  }
  if (MWX.st === 'on' || MWX.st === 'in') {
    if (n === 4) { MWX.api.home(4); return; }
    mwExit('nav', MWX.api.view());
  }
  const t = homeT(n); if (t.s === S_SS || t.s === S_EARTH) ssBoot(); if (t.s === S_GAL) mwBoot();
  go(t);
}
