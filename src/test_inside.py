import sys, numpy as np
from PIL import Image, ImageDraw
from engine import Engine
from hole import *
from dive import sph
E = Engine(960, 540); Hh = Hole(E); out = sys.argv[1]
def shot(r, el, yaw, fov=74, expo=.4, roll=0):
    p = sph(r, 20, el); o = p / np.linalg.norm(p); a = np.radians(20); side = np.array([np.cos(a), np.sin(a), 0.]); up = np.cross(side, -o); up /= np.linalg.norm(up); up *= np.sign(up[2])
    q = np.radians(yaw); f = -o * np.cos(q) + side * np.sin(q)
    P = Pose(p, look(p, p + f, up), fov, 1.0, 50, 50); E.clear(); Hh.gather(P, P, 8); E.resolve(); E.finish(exposure=expo); im = Image.fromarray(E.image()).resize((480, 270), Image.LANCZOS)
    ImageDraw.Draw(im).text((6, 4), f"r {r}  above {el}  turn {yaw}", fill=(255, 255, 0)); return im
rows = []
for el in (5, 28, 55): rows += [shot(r, el, y) for r, y in ((2.6, 30), (1.8, 90), (1.0, 90), (.3, 90))]
rows += [shot(r, 28, y) for r, y in ((1.8, 140), (1.2, 180), (.6, 140), (.05, 90))]
S = Image.new("RGB", (1920, 1080))
for i, im in enumerate(rows): S.paste(im, ((i % 4) * 480, (i // 4) * 270))
S.save(out + "/inside.png")
