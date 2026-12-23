"""The disk of writing and the black hole inside it."""
import json, os
import numpy as np
from engine import ATLAS

R0 = 7.6          # radius of the ring the prompt sits on
PITCH = 0.010     # distance between lines
H0 = PITCH * (1080 / 83.0) / (2 * np.tan(np.radians(25)))   # height at which a line is 83 px tall


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def look(p, target, up):
    """columns: right, up, back"""
    b = unit(np.asarray(p, float) - np.asarray(target, float))
    r = unit(np.cross(up, b))
    return np.stack([r, np.cross(b, r), b])      # rows here are the columns the shader wants


class Pose:
    def __init__(s, p, axes, fov=50.0, fall=0.0, tau=0.0, T=0.0):
        s.p, s.axes, s.tan, s.fall, s.tau, s.T = np.asarray(p, float), axes, float(np.tan(np.radians(fov / 2))), fall, tau, T

    @property
    def vel(s):
        r = np.linalg.norm(s.p)
        return (1.0 - s.fall) * min(np.sqrt(2.0 / r), 0.999 if s.fall < 1 else 9.0) * s.p / r


def reveal_map(name="page"):
    """For every spot on the page: when it gets written, and while which line the cursor sits on it."""
    with open(os.path.join(ATLAS, name + ".json"), encoding="utf-8") as fh:
        data = json.load(fh)
    rng = np.random.default_rng(13 if name == "page" else 14)
    main = name == "page"
    NX = 2048 if main else 2100
    m = np.zeros((64, NX, 4), "f4")
    m[:, :, 0] = 1e9; m[:, :, 1] = -1e9; m[:, :, 2] = 1e9
    ends = {}
    start = {}
    for k, who, direction, L in data["glyphs"]:
        rows = [g[3] for g in L]
        if k not in start:
            if k == 0 and main:
                start[k] = -2.9
            else:
                far = abs(np.mean(rows) - 32) / 32.0
                start[k] = float(rng.uniform(-5.0, 1.5) + 2.0 * far)
        t = start[k] if who == "h" else ends[k] + (3.0 if (k == 0 and main) else rng.uniform(0.35, 1.1))
        cps = (30.0 if (k == 0 and main) else rng.uniform(11, 17)) if who == "h" else (30.0 if (k == 0 and main) else rng.uniform(34, 60))
        times = []
        for i, g in enumerate(L):
            if who == "h":
                t += (1.0 / cps) * float(rng.uniform(0.6, 1.5)) * (1.5 if g[0] else 1.0)
                times.append(t)
            else:                                     # the machine writes a word at a time
                t += 1.0 / cps
                times.append(None if not g[0] and i < len(L) - 1 else t)
        if who == "m":
            nxt = t
            for i in range(len(times) - 1, -1, -1):
                if times[i] is None:
                    times[i] = nxt - 0.0
                else:
                    nxt = times[i]
            # a word appears all at once when its first letter is due
            j = 0
            while j < len(L):
                e = j
                while e < len(L) and not L[e][0]:
                    e += 1
                first = times[j - 1] if j > 0 else start.get(k, 0) if False else (times[j] - (e - j) / cps)
                for q in range(j, min(e + 1, len(L))):
                    times[q] = first
                j = e + 1
        ends[k] = t
        if k == 0 and main and who == "h":
            reveal_map.caret = (np.array(times), np.array([g[2] for g in L]), min(g[1] for g in L))
        by = {}
        for g, tm in zip(L, times):
            r = g[3]
            if r < 0 or r > 63:
                continue
            a, b = int(np.floor(g[1] / 4.0)), int(np.ceil(g[2] / 4.0))
            a, b = max(a, 0), min(b, NX)
            if b > a:
                m[r, a:b, 0] = np.minimum(m[r, a:b, 0], tm)
            by.setdefault(r, []).append(tm)
        x0 = min(g[1] for g in L)
        ca = max(int((x0 - 60) // 4), 0) if direction == "ltr" else max(int((min(g[1] for g in L) - 1900) // 4), 0)
        cb = min(ca + 512, NX)
        rs = sorted(by)
        for i, r in enumerate(rs):
            m[r, ca:cb, 2] = min(by[r]) - 0.02
            off = min(by[rs[i + 1]]) if i + 1 < len(rs) else (max(by[r]) + (0.4 if who == "h" and k != 0 else 1e6 if k == 0 and main and who == "m" else 1.2))
            if k == 0 and main and who == "h":
                off = 1e9 if False else ends[0] + 3.0
            m[r, ca:cb, 1] = off
            if k == 0 and main and who == "h":
                m[r, ca:cb, 3] = 1.0
    return m


class Hole:
    def __init__(s, E):
        s.E = E
        s.p = E.program("quad.vert", "hole.frag")
        a = np.load(os.path.join(ATLAS, "atlas.npy")); s.atlas = E.texture_np(a); del a
        a = np.load(os.path.join(ATLAS, "page.npy")); s.page = E.texture_np(a); del a
        s.rev = E.texture_np(reveal_map(), nearest=True, dtype="f4"); s.typed = reveal_map.caret
        a = np.load(os.path.join(ATLAS, "around.npy")); s.around = E.texture_np(a); del a
        s.rev2 = E.texture_np(reveal_map("around"), nearest=True, dtype="f4")
        s.base = dict(uAtlas=0, uPage=1, uReveal=2, uAround=3, uReveal2=4, uAdapt=3.4, uSolid=0.86, uRIn=4.7, uROut=17.5, uR0ring=R0, uPitch=PITCH, uSpread=1e6, uDisk=1.0,
                      uSky=1.0, uHaze=0.16, uCursor=5.0, uStream=1.0, uShiftPow=2.4, uTextGain=3.2, uBlack=0.0, uBlink=1.0, uPlain=0.0, uReply=1.0, uEdge=1e9)

    def caret_x(s, TT):
        """where the cursor stands while the request is typed, in page pixels from the middle"""
        t, x, x0 = s.typed; n = int(np.searchsorted(t, TT, "right"))
        if n == 0: return x0 - 4096.0
        snap = lambda v: np.ceil(v / 4.0) * 4.0                      # letters are revealed in steps of 4 page pixels
        p = snap(x[n - 1]); q = snap(x[n - 2]) if n > 1 else x0
        return p - (p - q) * float(np.exp(-(TT - t[n - 1]) / 0.016)) - 4096.0 + 7.3

    def gather(s, a, b, spp, seed=0, **over):
        s.atlas.use(0); s.page.use(1); s.rev.use(2); s.around.use(3); s.rev2.use(4)
        s.E.set(s.p, uTan0=a.tan, uTan1=b.tan, uP0=tuple(a.p), uP1=tuple(b.p), uR0=a.axes, uR1=b.axes,
                uV0=tuple(a.vel), uV1=tuple(b.vel), uTau0=a.tau, uTau1=b.tau, uT0=a.T, uT1=b.T, **{**s.base, **over})
        s.E.gather(s.p, spp, seed)
