import sys, time
from PIL import Image
from engine import Engine
from room import *
out = sys.argv[1]; E = Engine(960, 540); t = time.time(); R = Room(E); print("built", round(time.time() - t, 1), "s")
def shot(name, spp, fin={}, **kw):
    t = time.time(); E.clear(); d = kw.pop("door"); R.gather(d, d, spp, **kw); E.resolve(); E.finish(**{**dict(exposure=1.0, bloom=.10, grain=.008), **fin}); im = E.image()
    print(name, round((time.time() - t) / spp * 1000, 1), "ms a pass, mean", round(float(im.mean()), 2), flush=True); Image.fromarray(im).save(f"{out}/r_{name}.png")
which = sys.argv[2:] or ["man", "reach", "dark", "up"]
if "open" in which: shot("open", 64, door=.9, lamp=1.0, moon=.02, clock=1.2)
if "man" in which: shot("man", 64, door=.95, lamp=1.0, moon=.02, clock=1.2, man=(-.16, .50, .0, 1), reach=0)
if "reach" in which: shot("reach", 64, door=.5, lamp=1.0, moon=.02, clock=1.2, man=(-.10, .55, -.03, 1), reach=1.)
if "line" in which: shot("line", 64, door=.14, lamp=1.0, moon=.02, clock=1.2)
if "dark" in which: shot("dark", 64, door=0.0, lamp=0.0, moon=.03, clock=.28, glow=1.4, stickers=.02, state=1, fin=dict(exposure=5.0))
if "up" in which: shot("up", 64, door=0.0, lamp=0.0, moon=.03, clock=.28, glow=1.4, stickers=.03, state=1, pitch=17, fin=dict(exposure=5.0))
s = Image.new("RGB", (1920, 1080))
for i, n in enumerate(which[:4]): s.paste(Image.open(f"{out}/r_{n}.png"), ((i % 2) * 960, (i // 2) * 540))
s.save(out + "/r_sheet.png")
