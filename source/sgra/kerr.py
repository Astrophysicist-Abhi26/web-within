"""Kerr null geodesics for Sgr A*: the reference code (double precision, numpy).

Units: G = c = M = 1 (lengths in GM/c^2). Spin a along +z.

Geodesics are integrated from the Hamiltonian H = 1/2 g^{mu nu} p_mu p_nu in Cartesian Kerr-Schild coordinates
(Kerr & Schild 1965; e.g. Visser 2007, arXiv:0706.0622, eqs. 50-56), which are regular at the horizon:
    g^{mu nu} = eta^{mu nu} - f l^mu l^nu,   f = 2 r^3 / (r^4 + a^2 z^2),
    l_mu = (1, (r x + a y)/(r^2 + a^2), (r y - a x)/(r^2 + a^2), z/r),   l^t = -1,
    r from (x^2 + y^2)/(r^2 + a^2) + z^2/r^2 = 1.
    dx^i/dlambda = dH/dp_i = p_i - f L l_i,    dp_i/dlambda = -dH/dx^i = 1/2 (d_i f) L^2 + f L d_i L,   L = l^mu p_mu,
and p_t constant. Rays are traced backward from the camera. A past-directed ray cannot cross the future horizon,
so it is integrated in OUTGOING Kerr-Schild coordinates (T' = t - int 2r/Delta dr, phi' = phi - int a/Delta dr,
x' + i y' = (r - i a) sin(theta) e^{i phi'}), which are regular on the past horizon it approaches. The isometry
(t, phi) -> (-t, -phi) of the Kerr metric maps that chart onto the ingoing form above with a -> -a and T -> -T, so
the code integrates the ingoing form with chart spin s = -a and p_T = -1: this is the past-directed ray p = -k of a
photon of unit energy at infinity in the hole of spin +a. The arriving photon has L_z = -(x p_y - y p_x), and
Bardeen's (1973) image coordinate is alpha = -L_z / sin(i).

Fourth-order Runge-Kutta with step h = eps * r / max(1, |dx/dlambda|). Equatorial crossings are located inside the
step by secant iteration on single RK4 steps of adjustable length.

A second, independent formulation in Boyer-Lindquist coordinates (Carter's separable form of the same Hamiltonian,
integrated with scipy's DOP853) is in bl_trace(): it is used only to test this one (check P2-BH-KERR, test K2)."""
import numpy as np

# ---------------------------------------------------------------- Kerr facts (Bardeen, Press & Teukolsky 1972)
def horizon(a):
    return 1.0 + np.sqrt(1.0 - a * a)


def r_isco(a):
    """prograde innermost stable circular orbit (Bardeen, Press & Teukolsky 1972, eq. 2.21)"""
    z1 = 1 + (1 - a * a) ** (1 / 3) * ((1 + a) ** (1 / 3) + (1 - a) ** (1 / 3))
    z2 = np.sqrt(3 * a * a + z1 * z1)
    return 3 + z2 - np.sqrt((3 - z1) * (3 + z1 + 2 * z2))


def circ_EL(r, a):
    """energy and angular momentum per unit mass of the prograde circular equatorial orbit at r (BPT 1972, eq. 2.12-2.13)"""
    q = r ** 0.75 * np.sqrt(r ** 1.5 - 3 * np.sqrt(r) + 2 * a)
    return (r ** 1.5 - 2 * np.sqrt(r) + a) / q, (r * r - 2 * a * np.sqrt(r) + a * a) / q


def photon_orbit_radii(a):
    """equatorial prograde and retrograde circular photon orbits (BPT 1972, eq. 2.18)"""
    return 2 * (1 + np.cos(2 / 3 * np.arccos(-a))), 2 * (1 + np.cos(2 / 3 * np.arccos(a)))


def bardeen_curve(a, inc, n=40001):
    """the exact critical curve (the shadow's edge) for a distant observer at inclination inc (rad):
    alpha = -xi / sin(i), beta = +-sqrt(eta + a^2 cos^2 i - xi^2 cot^2 i), with
    xi = -(r^3 - 3 r^2 + a^2 r + a^2) / (a (r - 1)), eta = r^3 (4 a^2 - r (r - 3)^2) / (a^2 (r - 1)^2) (Bardeen 1973)."""
    if a < 1e-9:
        t = np.linspace(0, 2 * np.pi, n)
        return 3 * np.sqrt(3) * np.cos(t), 3 * np.sqrt(3) * np.sin(t)
    r1, r2 = photon_orbit_radii(a)
    r = np.linspace(r1, r2, n)
    xi = -(r ** 3 - 3 * r * r + a * a * r + a * a) / (a * (r - 1))
    eta = r ** 3 * (4 * a * a - r * (r - 3) ** 2) / (a * a * (r - 1) ** 2)
    b2 = eta + a * a * np.cos(inc) ** 2 - xi * xi / np.tan(inc) ** 2
    ok = b2 >= 0
    al, be = -xi[ok] / np.sin(inc), np.sqrt(b2[ok])
    return np.concatenate([al, al[::-1]]), np.concatenate([be, -be[::-1]])


# ---------------------------------------------------------------- Kerr-Schild Cartesian coordinates
def ks_r(x, y, z, a):
    w = x * x + y * y + z * z - a * a
    s = np.sqrt(w * w + 4 * a * a * z * z)
    return np.sqrt(0.5 * (w + s)), s


def ks_rhs(X, P, a):
    """X = (x, y, z), P = (p_t, p_x, p_y, p_z) covariant. Returns dX/dlambda, dP/dlambda (dp_t = 0) and r."""
    x, y, z = X
    pt, px, py, pz = P
    r, s = ks_r(x, y, z, a)
    r2 = r * r
    ra = r2 + a * a
    Ax, Ay = r * x + a * y, r * y - a * x
    lx, ly, lz = Ax / ra, Ay / ra, z / r
    Dn = r2 * r2 + a * a * z * z
    f = 2 * r2 * r / Dn
    L = -pt + lx * px + ly * py + lz * pz
    rx, ry, rz = r * x / s, r * y / s, z * ra / (r * s)               # dr/dx_i
    dfdr = 2 * (3 * r2 * Dn - 4 * r2 * r2 * r2) / (Dn * Dn)
    fx, fy, fz = dfdr * rx, dfdr * ry, dfdr * rz - 4 * r2 * r * a * a * z / (Dn * Dn)
    ra2 = ra * ra
    tx, ty, tz = 2 * r * rx / ra2, 2 * r * ry / ra2, 2 * r * rz / ra2
    dLx = px * ((rx * x + r) / ra - Ax * tx) + py * ((rx * y - a) / ra - Ay * tx) + pz * (-z * rx / r2)
    dLy = px * ((ry * x + a) / ra - Ax * ty) + py * ((ry * y + r) / ra - Ay * ty) + pz * (-z * ry / r2)
    dLz = px * (rz * x / ra - Ax * tz) + py * (rz * y / ra - Ay * tz) + pz * (1 / r - z * rz / r2)
    fL = f * L
    hL = 0.5 * L * L
    dX = np.array([px - fL * lx, py - fL * ly, pz - fL * lz])
    dP = np.array([np.zeros_like(pt), hL * fx + fL * dLx, hL * fy + fL * dLy, hL * fz + fL * dLz])
    return dX, dP, r


def ks_H(X, P, a):
    x, y, z = X
    pt, px, py, pz = P
    r, _ = ks_r(x, y, z, a)
    ra = r * r + a * a
    lx, ly, lz = (r * x + a * y) / ra, (r * y - a * x) / ra, z / r
    f = 2 * r ** 3 / (r ** 4 + a * a * z * z)
    L = -pt + lx * px + ly * py + lz * pz
    return 0.5 * (-pt * pt + px * px + py * py + pz * pz - f * L * L)


def rk4(X, P, h, a):
    k1x, k1p, _ = ks_rhs(X, P, a)
    k2x, k2p, _ = ks_rhs(X + 0.5 * h * k1x, P + 0.5 * h * k1p, a)
    k3x, k3p, _ = ks_rhs(X + 0.5 * h * k2x, P + 0.5 * h * k2p, a)
    k4x, k4p, _ = ks_rhs(X + h * k3x, P + h * k3p, a)
    return X + h / 6 * (k1x + 2 * k2x + 2 * k3x + k4x), P + h / 6 * (k1p + 2 * k2p + 2 * k3p + k4p)


def camera_basis(inc):
    """a distant observer at polar angle inc in the x-z plane: n points to the observer, e_a is the observer's right
    (Bardeen's +alpha), e_b the projected spin axis (+beta)"""
    s, c = np.sin(inc), np.cos(inc)
    return np.array([s, 0.0, c]), np.array([0.0, 1.0, 0.0]), np.array([-c, 0.0, s])


def null_momentum(X, d, a, pt=1.0):
    """covariant momentum with p_t = pt and spatial part k * d (d a unit vector), k solving H = 0"""
    r, _ = ks_r(X[0], X[1], X[2], a)
    ra = r * r + a * a
    l = np.array([(r * X[0] + a * X[1]) / ra, (r * X[1] - a * X[0]) / ra, X[2] / r])
    f = 2 * r ** 3 / (r ** 4 + a * a * X[2] ** 2)
    c = np.sum(l * d, axis=0)
    # -pt^2 + k^2 - f (-pt + k c)^2 = 0
    A = 1 - f * c * c
    B = 2 * f * c * pt
    C = -(1 + f) * pt * pt
    k = (-B + np.sqrt(B * B - 4 * A * C)) / (2 * A)
    return np.array([np.full_like(k, pt), k * d[0], k * d[1], k * d[2]])


def far_rays(alpha, beta, inc, a, R=1.0e5):
    """rays of a distant camera: start at distance R on parallel lines through the screen point (alpha, beta), heading
    for the hole. The offset from the true ray of a camera at infinity is about M b / R. inc and a may be arrays
    (one per ray)."""
    alpha, beta = np.atleast_1d(alpha).astype(float), np.atleast_1d(beta).astype(float)
    inc = np.broadcast_to(np.asarray(inc, float), alpha.shape)
    a = np.broadcast_to(np.asarray(a, float), alpha.shape)
    sn, cs = np.sin(inc), np.cos(inc)
    n = np.array([sn, np.zeros_like(sn), cs]); ea = np.array([np.zeros_like(sn), np.ones_like(sn), np.zeros_like(sn)])
    eb = np.array([-cs, np.zeros_like(sn), sn])
    X = R * n + alpha * ea + beta * eb
    d = -n
    return X, null_momentum(X, d, -a, pt=-1.0)                         # chart spin -a: see the module notes


def ks_to_bl(X, P, a):
    """position (r, theta) and covariant Boyer-Lindquist momentum (p_t, p_r, p_theta, p_phi) in the hole of spin a
    from the integration state (the ingoing form with chart spin -a and time reversed: see the module notes)"""
    x, y, z = X
    pT, px, py, pz = P
    a = -a
    r, _ = ks_r(x, y, z, a)
    ct = z / r
    st = np.sqrt(np.maximum(1 - ct * ct, 0))
    ra = r * r + a * a
    D = r * r - 2 * r + a * a
    scp, ssp = (r * x + a * y) / ra, (r * y - a * x) / ra        # sin(theta) cos(phi_KS), sin(theta) sin(phi_KS)
    pr = pT * 2 * r / D + px * (scp - a * y / D) + py * (ssp + a * x / D) + pz * ct
    cot = ct / np.maximum(st, 1e-300)
    pth = px * x * cot + py * y * cot - pz * r * st
    pph = -px * y + py * x
    return r, np.arccos(np.clip(ct, -1, 1)), np.array([-pT, pr, pth, pph])


def carter_Q(theta, Pbl, a):
    pt, pr, pth, pph = Pbl
    c, s = np.cos(theta), np.sin(theta)
    return pth * pth + c * c * (pph * pph / (s * s) - a * a * pt * pt)


# ---------------------------------------------------------------- the flow (Broderick et al. 2009)
def bl_metric(r, th, a):
    s2 = np.sin(th) ** 2
    S = r * r + a * a * np.cos(th) ** 2
    D = r * r - 2 * r + a * a
    gtt = -(1 - 2 * r / S)
    gtp = -2 * a * r * s2 / S
    gpp = (r * r + a * a + 2 * a * a * r * s2 / S) * s2
    return gtt, gtp, gpp, S / D, S, D


def flow_u_bl(r, th, a, alpha=None, beta=None):
    """contravariant BL four-velocity (u^t, u^r, u^phi) and a validity mask. Keplerian at radius r outside the ISCO,
    plunging inside it with the ISCO's E and L (both as functions of the BL radius r, taken from the equatorial
    plane), normalized at the actual (r, theta) (W4-05).
    With alpha and beta given: the sub-Keplerian flow of Pu, Akiyama & Asada (2016, ApJ 831, 4, flow ii), pre-registered
    in science/prereg/W4-06_subkeplerian.json: u^r = u^r_K + (1 - alpha)(u^r_ff - u^r_K) and
    Omega = Omega_K + (1 - beta)(Omega_ff - Omega_K), where u^r_K and Omega_K are the W4-05 flow's at (r, theta) and the
    free fall from rest at infinity with zero angular momentum has u^r_ff = -sqrt(2 r (r^2 + a^2)) / Sigma and
    Omega_ff = 2 a r / A (their flow iii); u^theta = 0 and u^t follows from u.u = -1 with u^r given. alpha = beta = 1
    gives the W4-05 flow again, alpha = beta = 0 pure free fall. Where the W4-05 flow is not timelike, u^r_K is
    undefined and the point carries no emission."""
    r = np.asarray(r, float)
    th = np.asarray(th, float)
    ri = r_isco(a)
    Om = 1.0 / (r ** 1.5 + a)
    vr = np.zeros_like(r)
    ins = r < ri
    if np.any(ins):
        E, L = circ_EL(ri, a)
        rr = r[ins]
        gtt, gtp, gpp, grr, S, D = bl_metric(rr, np.pi / 2, a)
        det = gtp * gtp - gtt * gpp                                  # inverse of the (t, phi) block
        Gtt, Gtp, Gpp = -gpp / det, gtp / det, -gtt / det
        ut = -Gtt * E + Gtp * L
        up = -Gtp * E + Gpp * L
        num = -1 - Gtt * E * E + 2 * Gtp * E * L - Gpp * L * L          # g^rr u_r^2 = g_rr (u^r)^2
        ur = -np.sqrt(np.maximum(num, 0) / grr)
        Om[ins] = up / ut
        vr[ins] = ur / ut
    gtt, gtp, gpp, grr, S, D = bl_metric(r, th, a)
    den = -(gtt + 2 * gtp * Om + gpp * Om * Om + grr * vr * vr)
    ok = (den > 0) & (r > horizon(a))
    ut = np.where(ok, 1 / np.sqrt(np.where(ok, den, 1.0)), 0.0)
    if alpha is None:
        return ut, ut * vr, ut * Om, ok
    urK = ut * vr
    ra = r * r + a * a
    ur_ff = -np.sqrt(2 * r * ra) / S
    Om_ff = 2 * a * r / (ra * ra - a * a * D * np.sin(th) ** 2)
    ur = urK + (1 - alpha) * (ur_ff - urK)
    Om2 = Om + (1 - beta) * (Om_ff - Om)
    d0 = -(gtt + 2 * gtp * Om2 + gpp * Om2 * Om2)
    ok2 = ok & (d0 > 0)
    ut2 = np.where(ok2, np.sqrt((1 + grr * ur * ur) / np.where(ok2, d0, 1.0)), 0.0)
    return ut2, np.where(ok2, ur, 0.0), ut2 * Om2, ok2


def flow_u_ks(X, a, alpha=None, beta=None):
    """the same four-velocity in the integration chart (outgoing Kerr-Schild, Cartesian): (u^T', u^x, u^y, u^z),
    with T' = t - int 2r/Delta dr and phi' = phi - int a/Delta dr, and the mask"""
    x, y, z = X
    r, _ = ks_r(x, y, z, a)
    th = np.arccos(np.clip(z / r, -1, 1))
    ut, ur, up, ok = flow_u_bl(r, th, a, alpha, beta)
    D = r * r - 2 * r + a * a
    D = np.where(np.abs(D) < 1e-12, 1e-12, D)
    uT = ut - 2 * r / D * ur
    upo = up - a / D * ur
    ra = r * r + a * a
    lx, ly, lz = (r * x - a * y) / ra, (r * y + a * x) / ra, z / r       # sin(th) cos(phi'), sin(th) sin(phi'), cos(th)
    return np.array([uT, lx * ur - y * upo, ly * ur + x * upo, lz * ur]), ok, r, th


def fluid_energy(X, P, a, alpha=None, beta=None):
    """photon energy in the fluid frame, nu_fluid / nu_infinity = p . u for the traced (past-directed) momentum p = -k,
    with p_T' = -P[0] in the outgoing chart"""
    u, ok, r, th = flow_u_ks(X, a, alpha, beta)
    return -P[0] * u[0] + P[1] * u[1] + P[2] * u[2] + P[3] * u[3], ok, r, th


# ---------------------------------------------------------------- tracing (vectorized over rays)
def trace(X, P, a, eps=0.02, r_esc=60.0, max_steps=40000, n_cross=2, on_step=None):
    """integrate rays until they fall through the horizon (fate 1) or leave outward beyond r_esc (fate 0); fate -1:
    ran out of steps. Records the first n_cross equatorial crossings (state at z = 0). on_step(idx, Xa, Pa, Xb, Pb, h)
    is called after each step for the active rays idx (for radiative transfer)."""
    N = X.shape[1]
    X, P = X.copy(), P.copy()
    fate = np.full(N, -1)
    aa = -np.broadcast_to(np.asarray(a, float), (N,)).copy()          # integrate in the chart of spin -a (one per ray)
    rh_all = horizon(aa)
    cross_r = np.full((n_cross, N), np.nan)
    cross_state = np.full((n_cross, 7, N), np.nan)
    ncr = np.zeros(N, int)
    steps = np.zeros(N, int)
    act = np.arange(N)
    for it in range(max_steps):
        if act.size == 0:
            break
        Xa, Pa = X[:, act], P[:, act]
        a, rh = aa[act], rh_all[act]
        dX, _, r = ks_rhs(Xa, Pa, a)
        h = eps * r / np.maximum(1.0, np.sqrt(np.sum(dX * dX, axis=0)))
        Xb, Pb = rk4(Xa, Pa, h, a)
        steps[act] += 1
        # equatorial crossings, refined by secant iteration on the step length
        sc = (Xa[2] * Xb[2] < 0) & (ncr[act] < n_cross)
        if np.any(sc):
            j = np.where(sc)[0]
            X0, P0, aj = Xa[:, j], Pa[:, j], a[j]
            lo, hi = np.zeros(j.size), h[j].copy()
            zlo, zhi = X0[2].copy(), Xb[2, j].copy()
            for _ in range(8):
                hm = lo - zlo * (hi - lo) / (zhi - zlo)
                hm = np.clip(hm, lo + 1e-15, hi - 1e-15)
                Xm, Pm = rk4(X0, P0, hm, aj)
                same = np.sign(Xm[2]) == np.sign(zlo)
                lo, zlo = np.where(same, hm, lo), np.where(same, Xm[2], zlo)
                hi, zhi = np.where(same, hi, hm), np.where(same, zhi, Xm[2])
            Xm, Pm = rk4(X0, P0, hm, aj)
            rm, _ = ks_r(Xm[0], Xm[1], Xm[2], aj)
            gi = act[j]
            k = ncr[gi]
            cross_r[k, gi] = rm
            cross_state[k, 0:3, gi] = Xm.T
            cross_state[k, 3:7, gi] = Pm.T
            ncr[gi] += 1
        if on_step is not None:
            on_step(act, Xa, Pa, Xb, Pb, h)
        X[:, act], P[:, act] = Xb, Pb
        rb, _ = ks_r(Xb[0], Xb[1], Xb[2], a)
        vr = np.sum(Xb * ks_rhs(Xb, Pb, a)[0], axis=0)                   # sign of dr/dlambda
        cap = rb < rh
        esc = (rb > r_esc) & (vr > 0)
        fate[act[cap]] = 1
        fate[act[esc]] = 0
        act = act[~(cap | esc)]
    return dict(fate=fate, X=X, P=P, cross_r=cross_r, cross_state=cross_state, steps=steps)


# ---------------------------------------------------------------- the independent code: Boyer-Lindquist, DOP853
def bl_rhs(lam, y, a):
    """y = (r, theta, p_r, p_theta) with p_t, p_phi constant (stored in bl_rhs.pt, .pph). Carter's form:
    2 Sigma H = Delta p_r^2 + p_th^2 + (p_ph / sin th + a sin th p_t)^2 - ((r^2 + a^2) p_t + a p_ph)^2 / Delta"""
    r, th, pr, pth = y
    pt, pph = bl_rhs.pt, bl_rhs.pph
    s, c = np.sin(th), np.cos(th)
    S = r * r + a * a * c * c
    D = r * r - 2 * r + a * a
    W = (r * r + a * a) * pt + a * pph
    V = pph / s + a * s * pt
    K = D * pr * pr + pth * pth + V * V - W * W / D
    dK_dr = (2 * r - 2) * pr * pr - 2 * W * 2 * r * pt / D + W * W * (2 * r - 2) / (D * D)
    dK_dth = 2 * V * (-pph * c / (s * s) + a * c * pt)
    dS_dr, dS_dth = 2 * r, -2 * a * a * c * s
    dH_dr = dK_dr / (2 * S) - K * dS_dr / (2 * S * S)
    dH_dth = dK_dth / (2 * S) - K * dS_dth / (2 * S * S)
    return [D * pr / S, pth / S, -dH_dr, -dH_dth]


def bl_trace(r0, th0, Pbl, a, n_cross=2, r_esc=60.0):
    """one ray, from a BL state, with scipy's DOP853 (rtol = atol = 1e-11). Returns fate and crossing radii/states."""
    from scipy.integrate import solve_ivp
    bl_rhs.pt, bl_rhs.pph = Pbl[0], Pbl[3]
    rh = horizon(a)

    def ev_eq(l, y, a): return y[1] - np.pi / 2
    def ev_hor(l, y, a): return y[0] - (rh + 1e-3)
    def ev_esc(l, y, a): return y[0] - r_esc if y[2] > 0 else -1.0
    ev_hor.terminal = True
    ev_esc.terminal = True
    ev_eq.terminal = False
    sol = solve_ivp(bl_rhs, (0, 4.0e5), [r0, th0, Pbl[1], Pbl[2]], method='DOP853', rtol=1e-11, atol=1e-11,
                    events=(ev_eq, ev_hor, ev_esc), args=(a,), dense_output=False)
    fate = 1 if len(sol.t_events[1]) else (0 if len(sol.t_events[2]) else -1)
    ys = sol.y_events[0][:n_cross] if len(sol.y_events[0]) else np.zeros((0, 4))
    return fate, ys
