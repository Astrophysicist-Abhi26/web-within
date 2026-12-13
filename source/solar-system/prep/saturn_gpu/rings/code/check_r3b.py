"""W6-SAT amendment 5: R3b's held-out tests. For each held-out set (T1 2016-03-27, T2 2016-10-11, T3 2007-06-12) the frames
are extracted exactly as the fit sets (ring_r3b.extract) and their lit-face I/F predicted from the UVIS optical depth and
the R3b table (r3b_model.predict, the page's function); per 500-km bin, median observed vs median predicted I/F (bins with
>= 30 pixels); the statistic is the median |pred/obs - 1| over the bins of each ring region."""
import sys, os, glob, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ring_r3b as rb, r3b_model as rm
R = os.path.expanduser('~/web_within_tmp/saturn/rings/'); O = R + 'out/'
Z = np.load(O + 'r3b_table.npz'); T = {f: dict(A=Z[f + '_A'], phase=Z[f + '_phase']) for f in rm.FILTS}
REG = dict(A_ring=(122500, 136700), B_ring=(99000, 117000), C_ring=(74490, 91980), Cassini_div=(117580, 122050))
out = {}
for d in sorted(glob.glob(R + 'raw_r3b/T*/')):
    name = os.path.basename(d.rstrip('/')); out[name] = {}
    for path in sorted(glob.glob(d + 'W*_CALIB.IMG')):
        flt, a, info = rb.extract(path)
        if flt not in rm.FILTS or a.shape[0] == 0: out[name].setdefault('skipped', []).append(info); continue
        r, IF, g, mu, mu0, ph = a[:, 0], a[:, 2], a[:, 3], a[:, 4], a[:, 5], a[:, 6]
        pred = rm.predict(T, flt, r, ph) * mu0 / (mu + mu0) * g
        e = np.arange(74000, 137001, 500.0); i = np.digitize(r, e) - 1; rows = []
        for k in range(len(e) - 1):
            q = (i == k) & np.isfinite(pred)
            if q.sum() < 30: continue
            o_, p_ = float(np.median(IF[q])), float(np.median(pred[q])); rows.append((float(0.5 * (e[k] + e[k + 1])), o_, p_, p_ / o_ - 1))
        rows = np.array(rows) if rows else np.zeros((0, 4))
        st = {}
        for nm, (lo, hi) in REG.items():
            q = (rows[:, 0] >= lo) & (rows[:, 0] < hi) if rows.size else np.zeros(0, bool)
            st[nm] = dict(median_abs_dev=float(np.median(np.abs(rows[q, 3]))) if q.any() else None, median_signed=float(np.median(rows[q, 3])) if q.any() else None, bins=int(q.sum()))
        out[name].setdefault(flt, []).append(dict(info=info, stats=st, bins=rows.tolist()))
        print(name, flt, info['file'], {k: v['median_abs_dev'] for k, v in st.items()}, flush=True)
json.dump(out, open(O + 'check_r3b.json', 'w'), indent=1); print('done')
