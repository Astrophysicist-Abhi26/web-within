// ---------------------------------------------------------------- start
addEventListener('resize', () => { resize(); });
resize();
for (const v of VIEWS) addViewButton(v);
setView(TEST && Q.get('view') ? +Q.get('view') : 0, true);
if (TEST && Q.get('t')) state.t = Math.max(-3000, Math.min(3000, +Q.get('t') || 0));   // test-only parameters
if (TEST && Q.get('off')) for (const k of Q.get('off').split(',')) if (k in layers) layers[k] = false;
const loadEl = document.getElementById('loading');
const progress = () => { if (!MAP.ready && loadEl) { loadEl.textContent = `Loading the Galaxy · ${(Math.min(MAP.bytes, MAP.total) / 1e6).toFixed(1)} of ${(MAP.total / 1e6).toFixed(1)} MB`; setTimeout(progress, 200); } };
const booted = (async () => {
  progress();
  try { await loadMaps(); } catch (e) { MAP.err = e; console.error('Milky Way maps:', e); if (loadEl) loadEl.textContent = 'The maps could not be loaded: ' + e.message; throw e; }
  buildParticles();
  try { await buildSats(); } catch (e) { console.error('satellites:', e); }
  try { buildGC(); } catch (e) { console.error('Galactic centre:', e); }
  MAP.ready = true; state.acc = 0; state.hp = 0;
  if (loadEl) loadEl.hidden = true;
})();
window.__mw = { state, cam, layers, setView, VIEWS, sunAt, fq, flyTo, MAP, basis, galXYZ };
if (EMBED) { EMBED.looping = !EMBED.paused; if (EMBED.looping) requestAnimationFrame((t) => { lastT = t; render(t); }); booted.then(() => EMBED._ready && EMBED._ready(EMBED.api)).catch(e => EMBED._fail && EMBED._fail(e)); }
else requestAnimationFrame((t) => { lastT = t; render(t); });
