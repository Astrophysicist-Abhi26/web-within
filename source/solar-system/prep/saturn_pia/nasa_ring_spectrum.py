"""NASA's PIA21611 2017 panel unwrapped around the registered pole: the brightness spectrum along planetographic 77-79 N
(green channel, linear), the same statistic as S2 on our mosaics. Diagnostic (INFO): are our m = 1, 2 real or ours?"""
import json, numpy as np, cv2
A, B = 60268.0, 54364.0; RC = A * A / B
R = json.load(open('register_fine.json')); P = cv2.imread('pia21611_2017.png')[..., ::-1].astype(float) / 255
lin = np.where(P <= 0.04045, P / 12.92, ((P + 0.055) / 1.055) ** 2.4)
NA = 1440; ang = np.radians(np.arange(NA) * 360.0 / NA)
out = {}
for proj in ('equidistant', 'stereographic'):
    rows = []
    for latg in np.arange(77.0, 79.0001, 0.05):
        th = np.radians(90 - latg)
        r_km = RC * th if proj == 'equidistant' else 2 * RC * np.tan(th / 2)
        rp = r_km / R['km_per_px']
        X = (R['cx'] + rp * np.cos(ang)).astype(np.float32)[None, :]; Y = (R['cy'] - rp * np.sin(ang)).astype(np.float32)[None, :]
        rows.append(cv2.remap(lin[..., 1].astype(np.float32), X, Y, cv2.INTER_LINEAR)[0])
    prof = np.mean(rows, 0); F = np.fft.rfft(prof - prof.mean()); Pw = np.abs(F[1:13]) ** 2
    amp = lambda m: float(2 * np.abs(F[m]) / prof.size / prof.mean())
    out[proj] = dict(strongest_m_2_12=int(np.argmax(Pw[1:12]) + 2), m6_over_median=float(Pw[5] / np.median(Pw[1:12])),
                     amp_m1=amp(1), amp_m2=amp(2), amp_m6=amp(6))
print(json.dumps(out, indent=1)); json.dump(out, open('nasa_ring_spectrum.json', 'w'), indent=1)
