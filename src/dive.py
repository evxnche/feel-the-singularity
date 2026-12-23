"""Camera for the writing: from one typed line, out to all of it, then in, over the edge and down to the last moment."""
import numpy as np
from clock import T, ss, ss5, mix
from hole import R0, PITCH, H0, Pose, look

PULL = 81.31                     # the pull-back begins; the request is typed just before
WHOLE = 101.0                    # the whole thing is in view
GO = 108.0                       # the fall begins
CROSS = T - 13.0                 # r = 2, the horizon
SAID = T - 8.0                   # "you crossed the horizon five seconds ago."
PX = PITCH / 128.0
LOW = 1.5                        # aim a little under the hole, leaving room for a line of text
HA = H0 * 83.0 * 1598.6 / 128.0 / 834.0        # height at which the request is as wide as in the first scene


def sph(r, az, el):
    a, e = np.radians(az - 90), np.radians(el)
    return r * np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])


def _pull():
    t = np.arange(PULL, WHOLE + 1e-9, 1 / 480.0)
    v = ss(PULL, PULL + 8.5, t) * (1 - ss(WHOLE - 7.0, WHOLE, t)); e = np.cumsum(v); return t, e / e[-1]


PT, PE = _pull()
END = sph(27.0, 0.0, 9.0); D1 = float(np.linalg.norm(END - [0, -R0, 0])); EL1 = float(np.degrees(np.arctan2(END[2], -R0 - END[1])))
turn = lambda t: np.interp(t, [PULL, PULL + 6, WHOLE, T], [0.0, 2.0, 24.0, 92.0])       # how far the disk has turned


def radius(t):
    """distance from the centre during the fall; from the horizon on it is a free fall"""
    if t >= CROSS: return 2.0 * (max(T - t, 1e-7) / (T - CROSS)) ** (2 / 3)
    k = [GO, 110.4, 112.6, 114.8, 119.2, 121.8, 123.6, 125.3, CROSS]; v = [26.4, 22.6, 13.6, 9.55, 7.15, 5.15, 3.9, 2.85, 2.0]      # quick approach, a slower glide over the conversations, then the edge
    from scipy.interpolate import PchipInterpolator
    if not hasattr(radius, "f"): radius.f = PchipInterpolator(k, np.log(v))
    return float(np.exp(radius.f(t)))


def _drift():
    """during the glide the camera travels round with the writing, so that words come straight at us"""
    t = np.arange(GO, T, 1 / 240.0); r = np.array([max(radius(u) - 0.45, 2.0) for u in t]); tau = turn(t); rate = np.gradient(tau, t)
    w = ss(GO + 1.0, 113.5, t) * (1 - ss(121.0, 124.5, t)); om = rate * (r ** -1.5 - R0 ** -1.5 * np.exp(-tau / 25.0)); a = -np.degrees(np.cumsum(w * om) / 240.0); return t, a


def around(t):
    if not hasattr(around, "f"): around.f = _drift()
    return float(np.interp(t, *around.f)) - 14.0 * float(ss(CROSS - 4, T, t))


def edge(r):
    """angle between straight in and the rim of the black, for someone falling freely"""
    v = np.sqrt(2.0 / r); A, B, C = r * r + 27 * v * v, 54 * v, 27 - r * r
    c = (-B + np.sqrt(max(B * B - 4 * A * C, 0.0))) / (2 * A) if r < 3 else (-B - np.sqrt(max(B * B - 4 * A * C, 0.0))) / (2 * A)
    return 180.0 - np.degrees(np.arccos(np.clip(c, -1, 1)))


def height_angle(r):
    k = np.array([2.0, 2.45, 3.0, 3.7, 4.5, 5.3, 7.0, 10.0, 13.0, 16.0, 20.0, 26.4]); v = np.array([55.0, 45.0, 29.0, 13.0, 4.4, 2.25, 1.65, 1.35, 1.35, 1.9, 4.8, 9.0])
    from scipy.interpolate import PchipInterpolator
    return float(PchipInterpolator(np.log(k), v)(np.log(np.clip(r, 2.0, 26.4))))


def pose(t, caret_x=0.0):
    TT = t - PULL
    if t < WHOLE:
        e = float(np.interp(t, PT, PE)); d = HA * (D1 / HA) ** e; L = np.log(d)
        el = mix(90.0, EL1, float(ss(np.log(0.5), np.log(15.0), L))); a = np.radians(el)
        cx = caret_x * PX * (1 - float(ss5(PULL + 0.3, PULL + 6.0, t)))
        k = float(ss(np.log(1.2), np.log(16.0), L)); aim = np.array([cx, -R0 + R0 * k, -LOW * k]); p = np.array([cx, -R0, 0.0]) + d * np.array([0, -np.cos(a), np.sin(a)])
        return Pose(p, look(p, aim, [0, np.sin(a), np.cos(a)]), 50.0, 0.0, turn(t), TT)
    if t < GO:
        p = sph(mix(27.0, 26.4, float(ss(WHOLE, GO, t))), 0.0, 9.0)
        return Pose(p, look(p, [0, 0, -LOW], [0, 0, 1]), 50.0, 0.0, turn(t), TT)
    r = radius(t); el = height_angle(r); az = around(t)
    p = sph(r, az, el); out = p / np.linalg.norm(p); side = np.array([np.cos(np.radians(az)), np.sin(np.radians(az)), 0.0]); up = np.cross(side, -out)
    w = float(ss5(123.4, 130.5, t))                                   # turns from looking in to looking along
    off = float(np.interp(t, [123, 130, 133, 136, 138.5, T], [34.0, 27.0, 21.0, 11.0, 3.0, 0.0]))
    q = np.radians(w * (edge(min(r, 2.9)) + off)); f = -out * np.cos(q) + side * np.sin(q)
    dip = np.radians(10.0) * float(ss(GO + 1.5, GO + 5.0, t)) * (1 - float(ss(120.5, 124.0, t))) + np.arctan(LOW / 26.4) * (1 - float(ss(GO, GO + 3, t)))
    f = f * np.cos(dip) - up * np.sin(dip)
    fov = mix(50.0, 74.0, float(ss(GO + 1.0, 118.0, t)))
    bank = np.radians(-7.0 * float(ss(109.5, 112.5, t)) * (1 - float(ss(113.5, 118.0, t))) + 13.0 * float(ss(121.0, 124.0, t)) * (1 - float(ss(125.0, 129.5, t))))
    right = np.cross(f, up); right /= np.linalg.norm(right); up2 = np.cross(right, f); up3 = up2 * np.cos(bank) + right * np.sin(bank)
    fall = float(ss(np.log(15.0), np.log(3.3), np.log(r))) if t < CROSS else 1.0
    return Pose(p, look(p, p + f, up3), fov, min(fall, 1.0), turn(t), TT)
