"""How NASA's PIA21611 (2017 panel) relates to our natural colour: per channel, NASA_lin = a * ours_lin + b, fitted over the
registered panel 2,000-13,000 km from the pole (linear = sRGB decoded). Writes the fit and a three-panel comparison:
NASA | ours as on the page | ours with NASA's fitted stretch."""
import sys, json, numpy as np, cv2
A_, B_ = 60268.0, 54364.0; RC = A_ * A_ / B_
G = cv2.imread(sys.argv[1])[..., ::-1].astype(float) / 255; P = cv2.imread(sys.argv[2])[..., ::-1].astype(float) / 255
R = json.load(open(sys.argv[3])); H, W = G.shape[:2]
dec = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
enc = lambda v: np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.clip(v, 0, None) ** (1 / 2.4) - 0.055)
y, x = np.mgrid[0:P.shape[0], 0:P.shape[1]].astype(np.float32)
rp = np.hypot(x - R['cx'], R['cy'] - y); ang = np.degrees(np.arctan2(R['cy'] - y, x - R['cx'])) * R['mirror']
rk = rp * R['km_per_px']; lam = (ang + R['rot_deg']) % 360
latg = 90 - np.degrees(rk / RC); latc = np.degrees(np.arctan((B_ / A_) ** 2 * np.tan(np.radians(latg))))
MY = ((90 - latc) / 180 * H - 0.5).astype(np.float32); MX = (lam / 360 * W - 0.5).astype(np.float32)
O = cv2.remap(G.astype(np.float32), MX, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(float)
Ol, Pl = dec(O), dec(P); m = (rk > 2000) & (rk < 13000)
fit = {}; S = np.zeros_like(Ol)
for k, c in enumerate('RGB'):
    a, b = np.polyfit(Ol[..., k][m], Pl[..., k][m], 1); fit[c] = dict(a=float(a), b=float(b), r=float(np.corrcoef(Ol[..., k][m], Pl[..., k][m])[0, 1]))
    S[..., k] = a * Ol[..., k] + b
res = Pl[m] - S[m]; fit['rms_linear'] = float(np.sqrt((res ** 2).mean())); fit['nasa_std_linear'] = float(Pl[m].std())
# the stretch NASA applied, read as contrast about the panel mean: (a * mean) / (a * mean + b)
for k, c in enumerate('RGB'):
    mu = Ol[..., k][m].mean(); fit[c]['contrast_gain'] = float(fit[c]['a'] * mu / (fit[c]['a'] * mu + fit[c]['b']))
print(json.dumps(fit, indent=1)); json.dump(fit, open('stretch_fit.json', 'w'), indent=1)
sep = np.zeros((P.shape[0], 6, 3))
out = np.concatenate([P, sep, O, sep, np.clip(enc(np.clip(S, 0, 1)), 0, 1)], 1)
cv2.imwrite('cmp3_pia21611.png', (out[..., ::-1] * 255).astype(np.uint8))
