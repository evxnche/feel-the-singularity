"""Words on screen. Each line arrives a word at a time and leaves all together."""
import json, os
import numpy as np
from engine import ATLAS

WARM = (0.93, 0.905, 0.865)


class Lettering:
    def __init__(s, E):
        s.E = E; s.d = os.path.join(ATLAS, "lines"); s.tex = {}
        with open(os.path.join(s.d, "meta.json"), encoding="utf-8") as fh: s.meta = json.load(fh)
        s.words = {}
        for k, m in s.meta.items():
            if k == "_hidden": continue
            W, cur = [], None
            for c, a, b in m["chars"]:
                if c == " ": cur = None; continue
                if cur is None: cur = [c, a, b]; W.append(cur)
                else: cur[0] += c; cur[2] = b
            s.words[k] = W

    def t(s, name):
        if name not in s.tex: s.tex[name] = s.E.texture_np(np.load(os.path.join(s.d, name + ".npy")), aniso=4.0)
        return s.tex[name]

    def width(s, name, size=None, i0=0, i1=None):
        m = s.meta[name]; W = s.words[name][i0:i1]; k = (size or m["size"]) / m["size"] / m["scale"]
        return (W[-1][2] - W[0][1]) * k

    def piece(s, name, xa, xb, x, y, k, col, soft=0.0):
        """draw texture columns xa..xb with xa landing on x; y is the middle of the line"""
        m = s.meta[name]; pad = 12
        a, b = max(xa - pad, 0), min(xb + pad, m["w"])
        s.E.sprite(s.t(name), (x + (a - xa) * k, y - m["h"] * k / 2, (b - a) * k, m["h"] * k), (a / m["w"], 0.0, b / m["w"], 1.0), col, soft)

    def line(s, name, x, y, alpha, align="c", size=None, i0=0, i1=None, col=WARM, gain=1.0):
        """alpha is a function of the word number, or a number"""
        m = s.meta[name]; W = s.words[name][i0:i1]; k = (size or m["size"]) / m["size"] / m["scale"]
        w = (W[-1][2] - W[0][1]) * k; x0 = x - (w / 2 if align == "c" else w if align == "r" else 0)
        for i, (_, a, b) in enumerate(W):
            q = alpha(i) if callable(alpha) else alpha
            if q <= 0.002: continue
            s.piece(name, a, b, x0 + (a - W[0][1]) * k, y, k, tuple(c * q * gain for c in col), soft=max(0.0, (1 - q)) * 5.0)

    def digits(s, text, x, y, alpha, size=34, col=WARM, gain=1.0, align="l"):
        k = size / 34 / 4; m = s.meta["d0"]; adv = (m["x1"] - m["x0"]) * k
        if align == "c": x -= adv * len(text) / 2
        for i, c in enumerate(text):
            m = s.meta["d" + c]; s.piece("d" + c, m["x0"], m["x1"], x + i * adv, y, k, tuple(q * alpha * gain for q in col))
