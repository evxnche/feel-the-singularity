"""Camera for the plain of lights: two thousand years at a steady speed, then up the curve, which has no top."""
import numpy as np
from clock import ss, ss5, mix
from wave import K, YINF, curve, view

GO, RIDE, CUT = 10.6, 33.0, 41.3       # starts moving, reaches 1960, reaches infinity


def _table():
    z = np.arange(-400.0, YINF - 59.8, 0.5); h = K * curve(z)
    hh = np.geomspace(h[-1], 4e7, 60000)[1:]
    zz = YINF - (1.79e5 * K / hh) ** (1 / 0.99)
    z, h = np.concatenate([z, zz]), np.concatenate([h, hh])
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(z), np.diff(h)))])
    return z, h, s


Z, H, S = _table()
arc = lambda z: float(np.interp(z, Z, S))
at = lambda s: (float(np.interp(s, S, Z)), float(np.interp(s, S, H)))


def _speed(V):
    t = np.arange(GO, CUT, 1 / 960.0)
    v = ss(GO, 15.5, t) * mix(V, 46.0, ss(27.0, 33.5, t)) + ss(31.0, 35.5, t) * 900.0 / np.maximum(CUT - t, 1e-3) ** 2
    return t, np.cumsum(v) / 960.0


def _fit():
    want = arc(1960.0) - arc(-20.0); lo, hi = 40.0, 300.0
    for _ in range(40):
        m = 0.5 * (lo + hi); t, s = _speed(m)
        if np.interp(RIDE, t, s) > want: hi = m
        else: lo = m
    return _speed(lo)


TT, SS = _fit()
s_of = lambda t: arc(-20.0) + float(np.interp(t, TT, SS))


def on_rail(s, c):
    """a point c above the surface, measured square to it, and that direction"""
    z, h = at(s); tau = max(YINF - z, 1e-9); k = 0.99 * h / tau
    n = np.array([0.0, 1.0, -k]) / np.hypot(1.0, k)
    return np.array([0.0, h, z]) + c * n, n


def climb(t):
    """the camera during the flight and the climb"""
    s = s_of(min(t, CUT - 1e-4)); z, h = at(s)
    c = mix(36.0, 44.0, float(ss(1850, 1990, z)))
    p, n = on_rail(s, c)
    ahead = mix(150.0, 70.0, float(ss(33, 37, t))) + 0.12 * max(h - 200, 0)
    q, n2 = on_rail(s + ahead, c * 0.9)
    d = q - p; d /= np.linalg.norm(d)
    far = np.array([0.0, 99.75, YINF]) - p; far /= np.linalg.norm(far)
    w = float(ss5(1420, 1830, z))
    d = d * w + far * (1 - w); d /= np.linalg.norm(d)
    up = n2 * w + np.array([0.0, 1.0, 0.0]) * (1 - w)
    dip = np.radians(21.0) * float(ss(30.0, 33.5, t)) * (1 - float(ss5(35.0, 39.6, t)))     # look down at the wall a little, so it fills the frame
    u = up - d * (up @ d); u /= np.linalg.norm(u)
    d = d * np.cos(dip) - u * np.sin(dip)
    fov = mix(50.0, 78.0, float(ss(34.0, 40.5, t)))
    return p, p + d, up, fov, z, h, s


def pose(t):
    p, q, up, fov, z, h, s = climb(t)
    return view(p, q, up), fov, z, h, s


SLOW0, SLOW1 = 64.0, 78.0


def hill(t):
    """back on the plain: up the slope that was really climbed, towards its edge, which is today"""
    from wave import ground
    w = float(ss(SLOW0 - 3.0, SLOW1 + 1.0, t)); z = mix(1868.0, 1962.0, w)
    g = float(np.mean([ground(z + d) for d in np.linspace(-26, 26, 27)])); p = np.array([0.0, g + mix(58.0, 88.0, w), z])
    top = np.array([0.0, 166.6, YINF]) - p; D = np.hypot(top[1], top[2])
    a = np.arctan2(top[1], top[2]) + np.arctan(30.0 / (540 / np.tan(np.radians(25)))) # the edge sits 30 px under the middle of the frame
    return view(p, p + np.array([0.0, np.sin(a), np.cos(a)])), 50.0, z
