"""Someone's bedroom, the night the curve said would be the last one."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from blanket import height
from clock import ss, ss5, mix
from engine import ATLAS

EYE = np.array([0.0, 1.13, 4.02]); AIM = np.array([0.0, 1.13, 0.0]); FOV = 45.0
SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
FONT5 = {"A": "01110100011000111111100011000110001", "D": "11110100011000110001100011000111110", "F": "11111100001000011110100001000010000", "I": "01110001000010000100001000010001110",
         "N": "10001110011010110011100011000110001", "O": "01110100011000110001100011000101110", "R": "11110100011000111110101001001010001", "S": "01111100001000001110000010000111110",
         "T": "11111001000010000100001000010000100", "V": "10001100011000110001100010101000100", "1": "00100011000010000100001000010001110", "3": "11110000010000101110000010000111110", "4": "00010001100101010010111110001000010", " ": "0" * 35}


def face(day, hhmm):
    """the front of a cheap red clock"""
    S = 4; W, H = 340 * S, 148 * S; im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im); on, off = (255, 46, 20), (9, 2, 1)
    def seg(x, y, w, h, t, name, c):
        g = t * .14; sl = lambda px, py: (px + (y + h - py) * 0.09, py); m = y + h / 2
        P = {"a": [(x + g, y), (x + w - g, y), (x + w - t - g, y + t), (x + t + g, y + t)], "d": [(x + t + g, y + h - t), (x + w - t - g, y + h - t), (x + w - g, y + h), (x + g, y + h)],
             "f": [(x, y + g), (x + t, y + t + g), (x + t, m - t / 2 - g), (x, m - g)], "b": [(x + w - t, y + t + g), (x + w, y + g), (x + w, m - g), (x + w - t, m - t / 2 - g)],
             "e": [(x, m + g), (x + t, m + t / 2 + g), (x + t, y + h - t - g), (x, y + h - g)], "c": [(x + w - t, m + t / 2 + g), (x + w, m + g), (x + w, y + h - g), (x + w - t, y + h - t - g)],
             "g": [(x + g, m), (x + t * .6 + g, m - t / 2), (x + w - t * .6 - g, m - t / 2), (x + w - g, m), (x + w - t * .6 - g, m + t / 2), (x + t * .6 + g, m + t / 2)]}[name]
        d.polygon([sl(*p) for p in P], fill=c)
    x, y, w, h, t = 40 * S, 14 * S, 47 * S, 82 * S, 9.5 * S
    for i, c in enumerate(hhmm):
        if c == ":":
            for q in (.32, .70): d.ellipse([x + 8 * S, y + h * q - 5 * S, x + 18 * S, y + h * q + 5 * S], fill=on)
            x += 25 * S; continue
        for k in "abcdefg": seg(x, y, w, h, t, k, on if k in SEG[c] else off)
        x += w + 15 * S
    p = 3.35 * S; x = 62 * S; y = 112 * S
    for c in day:
        b = FONT5[c]
        for r in range(7):
            for k in range(5):
                cx, cy = x + k * p, y + r * p; d.ellipse([cx, cy, cx + p * .82, cy + p * .82], fill=on if b[r * 5 + k] == "1" else off)
        x += p * 6.4
    a = np.asarray(im.resize((W // 2, H // 2), Image.LANCZOS), "f4") / 255
    return np.ascontiguousarray(np.concatenate([a ** 2.2, np.ones_like(a[..., :1])], -1).astype("f2"))


class Room:
    def __init__(s, E):
        s.E = E; s.p = E.program("quad.vert", "room.frag")
        h = height(); s.cover = E.ctx.texture((h.shape[1], h.shape[0]), 1, h.tobytes(), dtype="f4"); s.cover.repeat_x = s.cover.repeat_y = False
        import moderngl
        s.cover.filter = (moderngl.LINEAR, moderngl.LINEAR)
        s.faces = [E.texture_np(face("FRI 13 NOV", "23:59"), dtype="f2"), E.texture_np(face("SAT 14 NOV", "00:00"), dtype="f2")]

    @staticmethod
    def axes(pitch=0.0):
        a = np.radians(pitch); f = np.array([0, np.sin(a), -np.cos(a)]); r = np.array([1.0, 0, 0]); return np.stack([r, np.cross(-f, r), -f])

    def gather(s, door0, door1, spp, lamp=1.0, moon=0.0, clock=0.0, stickers=0.0, glow=None, man=(0, 0, 0, 0), reach=0.0, state=0, bounces=3, seed=0, pitch=0.0):
        s.cover.use(0); s.faces[state].use(1)
        s.E.set(s.p, uCover=0, uFace=1, uEye=tuple(EYE), uAxes=s.axes(pitch), uGlow=clock if glow is None else glow, uTan=float(np.tan(np.radians(FOV / 2))), uFocus=3.6, uLens=0.009, uDoor=door0, uDoor1=door1,
                uLamp=lamp, uMoon=moon, uClock=clock, uStickers=stickers, uMan=tuple(map(float, man)), uReach=float(reach), uBounces=bounces)
        s.E.gather(s.p, spp, seed, flush=2)
