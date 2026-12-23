import sys, time, numpy as np
from PIL import Image
from engine import Engine
from hole import *
out = sys.argv[1]
which = sys.argv[2:]
E = Engine(1920, 1080); Hh = Hole(E)
def shot(name, pose, spp=24, **kw):
    fin = kw.pop('fin', {})
    t = time.time(); E.clear(); Hh.gather(pose, pose, spp, **kw); E.resolve(); E.finish(**fin); im = E.image()
    print(name, round(time.time() - t, 2), 's', 'mean', round(float(im.mean()), 2), flush=True)
    Image.fromarray(im).save(f'{out}/{name}.png')
def sph(r, az, el):   # az from the prompt side (-90 deg), el above the disk, degrees
    a = np.radians(az - 90); e = np.radians(el); return r * np.array([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
P = np.array([0, -R0, 0.0])
S = {
 'hold':  lambda: shot('hold', Pose(sph(27, 0, 9), look(sph(27, 0, 9), [0, 0, 0], [0, 0, 1]), 50, 0, 40, 60)),
 'hold2': lambda: shot('hold2', Pose(sph(24, 20, 24), look(sph(24, 20, 24), [0, 0, 0], [0.15, 0, 1]), 50, 0, 40, 60)),
 'near':  lambda: shot('near', Pose(P + [0, 0, H0], look(P + [0, 0, H0], P, [0, 1, 0]), 50, 0, 0, 0.0), uSky=0.0, uSpread=1.0),
 'near2': lambda: shot('near2', Pose(P + [0, 0, H0 * 4], look(P + [0, 0, H0 * 4], P, [0, 1, 0]), 50, 0, 0, 4.0), uSky=0.0),
 'near3': lambda: shot('near3', Pose(P + [0, 0, H0 * 16], look(P + [0, 0, H0 * 16], P, [0, 1, 0]), 50, 0, 1, 8.0), uSky=0.0),
 'mid':   lambda: shot('mid', Pose(P + [0, -3, 5], look(P + [0, -3, 5], P + [0, 5, 0], [0, 1, 0.4]), 50, 0, 10, 14.0)),
 'skim':  lambda: shot('skim', Pose([0, -9.5, .22], look([0, -9.5, .22], [0, -6.5, 0.0], [0, 0, 1]), 62, 0, 60, 60)),
 'in1':   lambda: shot('in1', Pose(sph(3, 0, 6), look(sph(3, 0, 6), [0, 0, 0], [0, 0, 1]), 80, 1, 60, 60)),
 'in2':   lambda: shot('in2', Pose(sph(1.2, 0, 6), look(sph(1.2, 0, 6), sph(1.2, 0, 6) + [1, .35, 0], [0, 0, 1]), 80, 1, 60, 60)),
 'in3':   lambda: shot('in3', Pose(sph(.1, 0, 6), look(sph(.1, 0, 6), sph(.1, 0, 6) + [1, 0, 0], [0, 0, 1]), 70, 1, 60, 60)),
}
for k in (which or S): S[k]()
