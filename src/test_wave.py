import sys, time, numpy as np
from PIL import Image
from engine import Engine
from wave import *
out = sys.argv[1]; E = Engine(1920, 1080); Wv = Wave(E); print('lights', Wv.n, 'people lights', Wv.hist)
ims = []
def shot(name, z, h, tz, ty, fov=50, dz=1.8, fin={}, **kw):
    t = time.time(); y = ground(min(z, 1960)) + h
    v0, v1 = view([0, y, z], [0, ty, tz]), view([0, y, z + dz], [0, ty, tz + dz])
    E.clear(); Wv.gather(v0, v1, fov, year=z, **kw); E.resolve(); E.finish(**{**dict(exposure=1.0, bloom=.12), **fin}); im = E.image()
    print(name, round(time.time() - t, 2), 's mean', round(float(im.mean()), 2)); Image.fromarray(im).save(f'{out}/w_{name}.png'); ims.append(im)
shot('y1', 1, 36, 2027, 100, uPool=1.)
shot('y900', 900, 36, 2027, 100, uPool=1.)
shot('y1700', 1700, 44, 2027, 110, uPool=1., uStars=.4)
shot('wall0', 1760, 60, 1990, 130, uWall=.05, uPool=1., uStars=0., dz=.8, beam_top=9000, fov=58)
shot('wall1', 1850, 60, 2000, 260, uWall=.35, uPool=1., uStars=0., uHazeD=2500., dz=.4, beam_top=9000, fov=58)
shot('wall2', 1930, 90, 2016, 900, uWall=1., uPool=1., uStars=0., uHazeD=4000., dz=.2, beam_top=9000, fov=58)
s = Image.new('RGB', (1920, 720))
for i, im in enumerate(ims): s.paste(Image.fromarray(im).resize((640, 360), Image.LANCZOS), ((i % 3) * 640, (i // 3) * 360))
s.save(f'{out}/w_sheet.png')
