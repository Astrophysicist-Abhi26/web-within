/* The Web Within II, service worker (build 11.0). The page is network-first; every other file is kept under
   a key carrying its content hash, so a new version fetches only what changed. */
const VERSION = '11.0';
const FILES = {"data/blr.json":["77f7f7dbf43e",700257],"data/blr_light.webp":["21f375b1d96f",1277354],"data/blr_s2_z14.webp":["02cb4537c6b3",766340],"data/callisto_1k.webp":["0d51a478f18a",147982],"data/charon_1k.webp":["bcf5e00d245f",53878],"data/deimos_1k.webp":["b4fb117aff62",29542],"data/dione_1k.webp":["699e6e710539",65534],"data/earth_day_2k.webp":["7b32f04ad221",268726],"data/earth_day_8k.webp":["822790f62468",2833194],"data/earth_day_blr.webp":["3faba122a14b",351602],"data/earth_night_2k.webp":["691ac4ade0df",86362],"data/earth_night_4k.webp":["1a4a4eb17e3e",297198],"data/earth_night_blr.webp":["fa0716f9168d",501384],"data/enceladus_1k.webp":["3868a51c977c",53742],"data/europa_1k.webp":["f2d61d9fe5e0",71086],"data/ganymede_1k.webp":["a7a64c21754c",114572],"data/iapetus_1k.webp":["cfb6385dd040",28434],"data/iisc3.json":["fe0b526a3abd",2074165],"data/iisc4.json":["f3b85598e3d7",2099343],"data/iisc_light.webp":["e22af57510a4",269840],"data/iisc_s2_z15.webp":["a9079e6d838a",273316],"data/iisc_s2_z17.webp":["cf6e85b7e50f",85732],"data/iisc_sky.json":["be16302b41dd",16878],"data/io_1k.webp":["cd31be64e45c",57384],"data/jupiter_2k.webp":["d7aa82712d33",151248],"data/jupiter_4k.webp":["1f0682de309e",281510],"data/mars_2k.webp":["0150c0c9f993",488478],"data/mars_4k.webp":["53390593129a",1541938],"data/moon_2k.webp":["e19e7513e3b8",305664],"data/moon_4k.webp":["a023068e8a71",1330406],"data/neptune_1k.webp":["dc6a399b39b1",40834],"data/oberon_1k.webp":["7e82e9b8d57b",21794],"data/phobos_1k.webp":["db0cb6a9afb7",86020],"data/pluto_1k.webp":["67d46825aa31",58928],"data/rhea_1k.webp":["92e6134b26c1",48778],"data/saturn_1k.webp":["7dd9b0f50710",41236],"data/sun.webp":["ea41fd8d520a",114700],"data/tethys_1k.webp":["c5a6265871c3",90244],"data/titania_1k.webp":["c16c8c73cd4b",29420],"data/triton_1k.webp":["25a9d0f89762",21104],"data/w10_eye.json":["c490be8021a3",4806],"data/w10_iris.webp":["938cf0435079",11182],"data/w11_cells.json":["29c6361ee4e3",367230],"data/w11_fundus.webp":["22979349a0e9",279396],"data/w12_ctx.json":["8e8f63f52f20",2777],"data/w12_ctx.txt":["05e535c53a82",12716264],"data/w1_L0.webp":["e34cd4b2dbe0",4461928],"data/w1_L1.webp":["062c25f84548",4344842],"data/w1_t.webp":["375f9b8d626e",86018],"data/w2.json":["5699a6c33278",81835],"data/w2_basins.txt":["49eba1c5f9f4",399841],"data/w2_cf4.json":["1ba0db3e443b",9822],"data/w2_flows.txt":["df4ea30b36c1",394712],"data/w2_gal.txt":["d753ddd0e8e3",461196],"data/w2_glow_L0.webp":["24d2e2775883",181800],"data/w2_glow_L1.webp":["c1648cb663a4",191526],"data/w3.json":["38e4052927ad",69902],"data/w3_m31.webp":["318a4c3bbf0a",42828],"data/w3_m31_dust.webp":["e84b72a0ebed",39374],"data/w3_m33.webp":["abfe8ac3d4e1",59876],"data/w3_m33_dust.webp":["70047b9ed81b",15412],"data/w3_orbits.json":["0132b997e998",8218],"data/w3_orbits.txt":["ed52e6e6244a",169144],"data/w4_mw_L0.webp":["188250d7eddc",480906],"data/w4_mw_L1.webp":["0776745505ca",229866],"data/w4_mw_L2.webp":["3a3ff7ec9c94",84968],"data/w4_mw_dust.webp":["a863f3080e2a",93566],"data/w5.json":["f4d2fff24052",17751],"data/w5_exo.json":["1f69d00603b3",281518],"data/w5_gaia.txt":["0c86daeedabe",3211480],"data/w5_hyg3.txt":["4c5c0e5c8acb",830412],"data/w6_mpc.txt":["17ddf735bc05",2259480],"data/w6v3.json":["fe64f4e4cec0",544956],"data/w9_cloth.webp":["1b7e492a974c",159584],"data/w9_misc.webp":["d3d8920adba9",104306],"data/w9_person.json":["935d7f939c6b",1708333],"data/w9_skin.webp":["1254ba88f908",116766],"icons/apple-touch-icon.png":["4d7a548f2025",30574],"icons/favicon-32.png":["9aaad775263c",2394],"icons/icon-192.png":["9e41303721ec",34289],"icons/icon-512.png":["c1cfa2a1d103",228739],"icons/icon-maskable-512.png":["b82a6af1d2ea",234106],"manifest.webmanifest":["15305f4b9560",870]};
const CORE = 'webwithin-core', DATA = 'webwithin-data';
const SCOPE = self.registration.scope, SP = new URL(SCOPE).pathname;
const keyOf = p => SCOPE + p + '?h=' + FILES[p][0];
function keyFor(url) {
  const u = new URL(url);
  if (u.origin !== self.location.origin || !u.pathname.startsWith(SP)) return null;
  const p = decodeURIComponent(u.pathname.slice(SP.length));
  return FILES[p] ? keyOf(p) : null;
}
const isPage = url => { const p = new URL(url).pathname; return p === SP || p === SP + 'index.html'; };
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const core = await caches.open(CORE);
    try { const r = await fetch(SCOPE, { cache: 'no-cache' }); if (r.ok) await core.put(SCOPE, r); } catch (x) {}
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith('webwithin-') && k !== CORE && k !== DATA) await caches.delete(k);
    const d = await caches.open(DATA), want = new Set(Object.keys(FILES).map(keyOf));
    for (const r of await d.keys()) if (!want.has(r.url)) await d.delete(r);     // files of older versions
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  if (r.mode === 'navigate' && r.url.startsWith(SCOPE)) { e.respondWith(page(e)); return; }
  const k = keyFor(r.url);
  if (k) { e.respondWith(file(r, k)); return; }
  const h = new URL(r.url).hostname;
  if (h === 'fonts.googleapis.com' || h === 'fonts.gstatic.com') e.respondWith(font(r));
});
async function page(e) {
  const core = await caches.open(CORE);
  const net = fetch(e.request).then(res => { if (res.ok && isPage(e.request.url)) core.put(SCOPE, res.clone()); return res; });
  e.waitUntil(net.then(() => {}, () => {}));
  const saved = await core.match(SCOPE);
  if (!saved) return net.catch(() => new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="background:#000;color:#ddd;font:16px sans-serif;padding:24px">The Web Within needs a connection the first time it opens.', { headers: { 'content-type': 'text/html; charset=utf-8' } }));
  // a slow or absent network: the saved copy after 3.5 s (the fresh one is still stored when it arrives)
  return Promise.race([net.catch(() => saved), new Promise(ok => setTimeout(() => ok(saved), 3500))]);
}
async function file(r, k) {
  const d = await caches.open(DATA);
  const hit = await d.match(k);
  if (hit) return hit;
  const res = await fetch(r);
  if (res.status === 200) d.put(k, res.clone());
  return res;
}
async function font(r) {
  const hit = await caches.match(r, { ignoreVary: true });
  if (hit) return hit;
  try { const res = await fetch(r); if (res.ok || res.type === 'opaque') (await caches.open(CORE)).put(r, res.clone()); return res; }
  catch (x) { return Response.error(); }
}
