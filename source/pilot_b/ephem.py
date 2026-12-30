"""Pilot B: topocentric altitudes of the Sun and the Moon for the night selection (science/pilot_B/PREREGISTRATION.md,
section 4: Sun below -18 deg, Moon below -5 deg), from the grid written by ephem_grid.js (Astronomy Engine, the library
of our Solar System engine). Validated against JPL Horizons by P2-PILOTB-EPH (science/prereg/PB-EPH_sun_moon_altitudes.json).

Method. The grid holds geocentric apparent unit vectors and distances of the Sun and the Moon in the true equator and
equinox of date, and Greenwich apparent sidereal time (GAST), every few minutes of UTC. For a reading at time t the
vectors, distances and the unwrapped GAST are interpolated linearly in time (the error of linear interpolation over
30 min is below 1e-4 deg for the Moon). The observer sits on the WGS84 ellipsoid at geodetic latitude phi, longitude
lambda and height h; with theta = GAST + lambda its position in the same frame is ((N + h) cos phi cos theta,
(N + h) cos phi sin theta, (N (1 - e^2) + h) sin phi), N = a / sqrt(1 - e^2 sin^2 phi), and the local vertical is
(cos phi cos theta, cos phi sin theta, sin phi). The altitude of a body is asin(n . (r - o) / |r - o|), r its geocentric
position: the topocentric geometric altitude of its centre, without refraction (the cuts lie at -18 and -5 deg).
UTC is used as UT1 (less than 0.9 s apart) and polar motion is neglected (under 0.5 arcsec). numpy only."""
import json
import pathlib

import numpy as np

AU_KM = 149597870.7
WGS84_A_KM = 6378.137
WGS84_F = 1 / 298.257223563
E2 = WGS84_F * (2 - WGS84_F)


class Grid:
    def __init__(self, prefix):
        prefix = str(prefix)
        self.meta = json.load(open(prefix + '.json'))
        a = np.fromfile(prefix + '.f64', dtype='<f8').reshape(-1, 10)
        if a.shape[0] != self.meta['rows']:
            raise ValueError('grid size does not match its .json')
        self.t = a[:, 0]
        self.step = float(self.meta['step_minutes']) * 60.0
        if not np.allclose(np.diff(self.t), self.step):
            raise ValueError('grid is not regular')
        self.sun = a[:, 1:5]
        self.moon = a[:, 5:9]
        self.gast = np.unwrap(np.radians(a[:, 9]))          # radians, continuous, so it can be interpolated

    def _weights(self, t):
        x = (np.asarray(t, dtype=float) - self.t[0]) / self.step
        i = np.floor(x).astype(np.int64)
        if i.size and (i.min() < 0 or i.max() > len(self.t) - 2):
            raise ValueError('time outside the ephemeris grid')
        return i, x - i

    def altitudes(self, t, lat_deg, lon_deg, h_km=0.0):
        """topocentric geometric altitudes in degrees of the Sun and the Moon at unix times t (seconds, UTC) for an
        observer at geodetic lat_deg, lon_deg (east positive) and height h_km; lat, lon and h may be scalars or arrays
        broadcastable to t. Returns (sun_alt, moon_alt)."""
        i, f = self._weights(t)
        phi = np.radians(np.broadcast_to(lat_deg, f.shape)).astype(float)
        lam = np.radians(np.broadcast_to(lon_deg, f.shape)).astype(float)
        h = np.broadcast_to(h_km, f.shape).astype(float)
        theta = self.gast[i] * (1 - f) + self.gast[i + 1] * f + lam
        cphi, sphi, cth, sth = np.cos(phi), np.sin(phi), np.cos(theta), np.sin(theta)
        N = WGS84_A_KM / np.sqrt(1 - E2 * sphi ** 2)
        obs = np.stack([(N + h) * cphi * cth, (N + h) * cphi * sth, (N * (1 - E2) + h) * sphi], axis=-1)
        up = np.stack([cphi * cth, cphi * sth, sphi], axis=-1)
        out = []
        for g in (self.sun, self.moon):
            v = g[i, :3] * (1 - f)[..., None] + g[i + 1, :3] * f[..., None]
            v /= np.linalg.norm(v, axis=-1, keepdims=True)
            d = (g[i, 3] * (1 - f) + g[i + 1, 3] * f) * AU_KM
            r = v * d[..., None] - obs
            out.append(np.degrees(np.arcsin(np.clip(np.sum(r * up, axis=-1) / np.linalg.norm(r, axis=-1), -1, 1))))
        return out[0], out[1]


def grid_sha256(prefix):
    import hashlib
    h = hashlib.sha256()
    with open(str(prefix) + '.f64', 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


if __name__ == '__main__':
    import sys
    g = Grid(sys.argv[1])
    print(json.dumps({k: g.meta[k] for k in ('start_utc', 'end_utc', 'step_minutes', 'rows', 'library_sha256')}))
