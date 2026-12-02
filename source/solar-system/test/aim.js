// PRE helper for shot.js: point the camera at (lat, lon) on a body from 'alt' km above its surface
window.aim = (id, lat, lon, alt, dp) => {
  const b = __ss.BYID.get(id), D = Math.PI / 180, cl = Math.cos(lat * D);
  const nb = [cl * Math.cos(lon * D), cl * Math.sin(lon * D), Math.sin(lat * D)], M = b.M;
  const nw = [M[0] * nb[0] + M[1] * nb[1] + M[2] * nb[2], M[3] * nb[0] + M[4] * nb[1] + M[5] * nb[2], M[6] * nb[0] + M[7] * nb[1] + M[8] * nb[2]];
  __ss.cam.target = b; __ss.state.sel = b; __ss.cam.yaw = Math.atan2(nw[1], nw[0]); __ss.cam.pitch = Math.asin(nw[2]) + (dp || 0) * D; __ss.cam.dist = b.R + alt;
};
window.mapLon = (id, u) => { const b = __ss.BYID.get(id), c = b.tex.albedo; const lon0 = (c.lon0 ?? -180) + (c.drift ? c.drift.rate * (__ss.state.jd - c.drift.jd) : 0); return u * 360 / (c.east ?? 1) + lon0; };
const s = document.createElement('style'); s.textContent = '#hud,#top,#views,#list,#find,#info,#layers,#zoom,#time,#hint,#labels{display:none!important}'; document.head.appendChild(s);
