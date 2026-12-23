import sys, time, numpy as np
from PIL import Image
from engine import Engine
from wave import *
import flight as F
from clock import *
out = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]
E = Engine(1920, 1080); Wv = Wave(E); print('lights', Wv.n)
EXPO = lambda t: float(np.exp(np.interp(t, [29, 31, 33, 35, 36.5, 38, 39.5, 40.3, 40.7, 40.92, 41], np.log([1.0, .8, .42, .26, .17, .12, .105, .14, .33, 4.0, 40]))))
ims = []
for t in ts:
    t0 = time.time(); a, fa, z, h, s = F.pose(t); b, fb, *_ = F.pose(t + .55 / 60)
    front = 0.0 if t < 29 else 30 + 90 * (t - 29) ** 2 * (1 + 40 * float(ss(32, 36, t))) + h * 2
    top = 143.5 + front * 3 if t > 29 else 143.5
    E.clear(); Wv.gather(a, b, 0.5 * (fa + fb), year=z, time=t, uWall=front, beam_top=top, beam=1.15 / EXPO(t) ** .9, uPool=1., uStars=1 - float(ss(14, 30, t)), uHazeD=1500 + 6000 * float(ss(33, 38, t)), uWallGain=1.1, uTube=1.)
    E.resolve(); E.finish(exposure=EXPO(t), bloom=.12); im = E.image(); ims.append(im)
    print(t, 'year', round(z, 1), 'height', round(h, 1), 'arc', round(s), round(time.time() - t0, 2), 's mean', round(float(im.mean()), 1))
    Image.fromarray(im).save(f'{out}/fl_{t:.2f}.png')
c = 4; r = -(-len(ims) // c); S2 = Image.new('RGB', (c * 480, r * 270))
for i, im in enumerate(ims): S2.paste(Image.fromarray(im).resize((480, 270), Image.LANCZOS), ((i % c) * 480, (i // c) * 270))
S2.save(f'{out}/fl_sheet.png')
