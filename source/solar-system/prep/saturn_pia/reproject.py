"""Our Saturn globe (saturn_globe_7936.png) in the geometry of NASA's PIA21611 2017 panel (register_fine.json), side by side,
and the per-channel relation between NASA's values and ours over the panel (2,000-13,000 km from the pole)."""
import sys, json, numpy as np, cv2
A, B = 60268.0, 54364.0; RC = A * A / B
G = cv2.imread(sys.argv[1])[..., ::-1].astype(np.float32); P = cv2.imread(sys.argv[2])[..., ::-1].astype(np.float32)
R = json.load(open(sys.argv[3])); H, W = G.shape[:2]
y, x = np.mgrid[0:P.shape[0], 0:P.shape[1]].astype(np.float32)
rp = np.hypot(x - R['cx'], R['cy'] - y); ang = np.degrees(np.arctan2(R['cy'] - y, x - R['cx'])) * R['mirror']
rk = rp * R['km_per_px']; lam = (ang + R['rot_deg']) % 360
latg = 90 - np.degrees(rk / RC); latc = np.degrees(np.arctan((B / A) ** 2 * np.tan(np.radians(latg))))
MY = ((90 - latc) / 180 * H - 0.5).astype(np.float32); MX = (lam / 360 * W - 0.5).astype(np.float32)
O = cv2.remap(G, MX, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
cv2.imwrite(sys.argv[4], np.concatenate([P, np.full((P.shape[0], 6, 3), 0, np.float32), O], 1)[..., ::-1].astype(np.uint8))
m = (rk > 2000) & (rk < 13000)
fit = {}
for k, c in enumerate('RGB'):
    a, b = np.polyfit(O[..., k][m], P[..., k][m], 1); r = np.corrcoef(O[..., k][m], P[..., k][m])[0, 1]
    fit[c] = dict(slope=float(a), offset=float(b), r=float(r), ours_mean=float(O[..., k][m].mean()), nasa_mean=float(P[..., k][m].mean()),
                  ours_std=float(O[..., k][m].std()), nasa_std=float(P[..., k][m].std()))
print(json.dumps(fit, indent=1)); json.dump(fit, open(sys.argv[4].replace('.png', '_fit.json'), 'w'), indent=1)
