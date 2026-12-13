"""W6-SAT amendment 5 (R3b), the model: per 500-km radial bin (74,000-137,000 km) and filter, the median of A over the fit
pixels in each phase bin (edges 0, 2, 4, 7, 12, 25, 45, 58, 70, 85, 125 deg; >= 50 pixels, G > 0.02), with the bin's
median phase. predict(): ln A linear in phase between a radial bin's knots, constant beyond the first and last."""
import os, json, numpy as np
O = os.path.expanduser('~/web_within_tmp/saturn/rings/out/')
ER = np.arange(74000, 137001, 500.0); EA = np.array([0, 2, 4, 7, 12, 25, 45, 58, 70, 85, 125.0]); NR, NA = ER.size - 1, EA.size - 1
FILTS = ('RED', 'GRN', 'BL1')

def fit(Z):
    T = {}
    for f in FILTS:
        a = np.concatenate([Z[k] for k in Z.files if k.endswith('|' + f)])
        r, A, g, ph = a[:, 0], a[:, 1], a[:, 3], a[:, 6]
        ok = np.isfinite(A) & (A > 0) & (g > 0.02); r, A, ph = r[ok], A[ok], ph[ok]
        ir = np.clip(np.digitize(r, ER) - 1, 0, NR - 1); ia = np.digitize(ph, EA) - 1
        Am = np.full((NR, NA), np.nan); am = np.full((NR, NA), np.nan); n = np.zeros((NR, NA), int)
        key = ir * NA + ia; order = np.argsort(key, kind='stable'); key, A2, ph2 = key[order], A[order], ph[order]
        b = np.searchsorted(key, np.arange(NR * NA + 1))
        for c in range(NR * NA):
            i, j = divmod(c, NA)
            if j < 0 or j >= NA: continue
            s = slice(b[c], b[c + 1]); k = b[c + 1] - b[c]; n[i, j] = k
            if k >= 50: Am[i, j] = np.median(A2[s]); am[i, j] = np.median(ph2[s])
        T[f] = dict(A=Am, phase=am, n=n)
    return T

def predict(T, f, r, ph):
    Am, am = T[f]['A'], T[f]['phase']; ir = np.clip(((r - ER[0]) // 500).astype(int), 0, NR - 1)
    out = np.full(r.shape, np.nan)
    for i in np.unique(ir):
        v = np.isfinite(Am[i]); m = ir == i
        if v.sum() == 0: continue
        x, y = am[i, v], np.log(Am[i, v]); o = np.argsort(x)
        out[m] = np.exp(np.interp(ph[m], x[o], y[o]))
    return out

class Sets:                                    # the fit sets' files as one mapping 'set|filter' -> array
    def __init__(self):
        import glob
        self.d = {}
        for f in sorted(glob.glob(O + 'r3b_px_p*.npz')):
            n = os.path.basename(f)[7:-4]; Z = np.load(f); js = f[:-4] + '.json'
            for k in Z.files:
                a = Z[k]
                if os.path.exists(js):              # amendment 6: drop frames with < 1,000 usable pixels (rows are in frame order)
                    keep, pos = [], 0
                    for x in json.load(open(js))['frames']:
                        if x.get('filt') != k or 'error' in x: continue
                        rows = x['n'] if x.get('n_geo', 10 ** 9) >= 1000 else 0          # what extract() returned for the frame
                        if rows > 0 and x.get('n_geo', x['n']) >= 1000: keep.append(a[pos:pos + rows])
                        pos += rows
                    assert pos == a.shape[0], (f, k, pos, a.shape)
                    a = np.concatenate(keep) if keep else a[:0]
                self.d['%s|%s' % (n, k)] = a
        self.files = list(self.d)
    def __getitem__(self, k): return self.d[k]

if __name__ == '__main__':
    Z = Sets(); print('fit sets', sorted({k.split('|')[0] for k in Z.files})); T = fit(Z)
    np.savez_compressed(O + 'r3b_table.npz', **{'%s_%s' % (f, k): v for f in T for k, v in T[f].items()}, ER=ER, EA=EA)
    cov = {f: dict(cells_solved=int(np.isfinite(T[f]['A']).sum()), cells=int(NR * NA),
                   by_phase_bin=[int(np.isfinite(T[f]['A'][:, j]).sum()) for j in range(NA)]) for f in T}
    json.dump(cov, open(O + 'r3b_table.json', 'w'), indent=1); print(json.dumps(cov))
