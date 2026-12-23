"""The film. Every frame is a pure function of its time, so any part can be drawn on its own and in any order.

    python film.py sheet out.png 10 41 24          contact sheet of 24 moments between two times
    python film.py sheet out.png @1.5,7,9.2        contact sheet of chosen moments
    python film.py frame out.png 36.0              one full frame
    python film.py render out.mkv 0 163.2          a stretch of film
Options: --size 1920x1080  --q 1.0  --fps 60  --wide 1920 (contact sheets)
         --enc x264 (near lossless), nvenc (the same on an nvidia card) or final (4k, ready to join and share)
         --room 1080 (height at which the slow bedroom is drawn before it is enlarged)
"""
import os, sys, time
import numpy as np
from PIL import Image
from clock import *
from engine import Engine, Writer
from lettering import Lettering, WARM
from corpus import PROMPT, HIDDEN

ENC = {"x264": None, "nvenc": "-c:v hevc_nvenc -preset p5 -tune hq -rc constqp -qp 9 -pix_fmt yuv444p -g 60".split(),
       "final": "-c:v libx264 -preset faster -crf 19 -maxrate 100M -bufsize 200M -pix_fmt yuv420p -profile:v high -level 5.2 -g 120 -aq-mode 3 -aq-strength 0.9 -x264-params stitchable=1".split()}
SHUT = 0.55 / FPS                                    # how long the shutter stays open
key = lambda t, *kv: float(np.interp(t, kv[0::2], kv[1::2]))
logkey = lambda t, *kv: float(np.exp(np.interp(t, kv[0::2], np.log(kv[1::2]))))


def words(t, t0, t1, step=0.105, rise=0.24, out=0.45):
    """opacity for each word: one after another in, all together out"""
    off = 1 - float(ss(t1, t1 + out, t))
    return lambda i: float(ss(t0 + i * step, t0 + i * step + rise, t)) * off


class Film:
    def __init__(s, w=1920, h=1080, q=1.0, room=None):
        s.E = Engine(w, h); s.q = q; s.room_height = room; s.L = Lettering(s.E); s._wave = s._hole = s._room = None

    @property
    def wave(s):
        if s._wave is None:
            from wave import Wave
            s._wave = Wave(s.E)
        return s._wave

    @property
    def hole(s):
        if s._hole is None:
            from hole import Hole
            s._hole = Hole(s.E)
        return s._hole

    @property
    def room(s):
        if s._room is None:
            from room import Room
            s._room = Room(s.E)
        return s._room

    def n(s, k):
        return max(1, int(round(k * s.q)))

    def say(s, name, t, t0, t1, x=960, y=540, ex=1.0, step=0.105, **kw):
        if t0 <= t <= t1 + 0.6: s.L.line(name, x, y, words(t, t0, t1, step), gain=0.95 / ex, **kw)

    def split(s, name, n, t, t0, t1, y, gap, ex=1.0, i0=0, i1=None, first=0, step=0.13):
        """a line of text broken around the vertical line"""
        if not (t0 <= t <= t1 + 0.6): return
        a = words(t, t0, t1, step); L = s.L
        L.line(name, 960 - gap, y, lambda i: a(i + first), "r", i0=i0, i1=n, gain=0.95 / ex)
        L.line(name, 960 + gap, y, lambda i: a(i + first + n - i0), "l", i0=n, i1=i1, gain=0.95 / ex)

    # ---------------------------------------------------------------- the frames
    def draw(s, t, dt=SHUT):
        """returns the settings for the finishing step"""
        if t < 10.0: return s.request(t)
        if t < 41.3: return s.flight(t, dt)
        if t < 49.2: return s.friday(t)
        if t < 64.9: return s.bedroom(t, dt)
        if t < 77.6: return s.slowing(t, dt)
        if t < T: return s.disk(t, dt)
        return s.coda(t)

    def caret(s, a, h=50.0, w=3.0, x=960.0, y=540.0):
        if a > 0: s.E.rect(x - w / 2, y - h / 2, w, h, (0.92 * a, 0.94 * a, a))

    def request(s, t):
        E = s.E; E.black()
        busy = KEYS[0] - 0.01 <= t < KEYS[-1] + 0.35
        s.typed(t, 1 - float(ss(ENTER, ENTER + 0.55, t)))
        s.caret(1.15 if busy else 1.15 * lit(t))
        return dict(exposure=1.0, bloom=0.10, grain=0.010)

    def typed(s, t, a, size=36.0):
        """the request, pushed out to the left by the cursor, which never moves"""
        n = int(np.searchsorted(KEYS, t, "right"))
        if n == 0 or a <= 0: return
        ch = s.L.meta["prompt"]["chars"]; k = size / 44 / 4
        ends = np.array([c[2] for c in ch]); pos = ends[n - 1]
        if n > 1: pos -= (ends[n - 1] - ends[n - 2]) * float(np.exp(-(t - KEYS[n - 1]) / 0.016))
        x1 = 960 - 7.0; g = 0.93 * a
        s.L.piece("prompt", ch[0][1], min(ends[n - 1], pos) - 6, x1 - (pos - ch[0][1]) * k, 540.0, k, (g, g, g * 1.01))

    def flight(s, t, dt):
        import flight as F
        run = lambda u: u if u < 40.95 else 40.95 + 0.14 * (1 - float(np.exp(-(u - 40.95) / 0.14)))      # the lights end at a height; stop just short of it and let the light itself run away
        E = s.E; a, fa, z, h, _ = F.pose(run(t)); b, fb, *_ = F.pose(run(t + dt)); z = z if t < 40.95 else F.pose(t)[2]
        ex = logkey(t, 29, 1.0, 31, .8, 33, .42, 35, .26, 36.5, .17, 38.2, .12, 39.8, .105, 40.6, .13, 40.95, .2, 41.1, .55, 41.2, 1.9, 41.3, 14)
        front = 0.0 if t < 29 else 30 + 90 * (t - 29) ** 2 * (1 + 40 * float(ss(32, 36, t))) + h * 2
        solid = float(ss(28.2, 29.2, t))
        E.clear()
        s.wave.gather(a, b, 0.5 * (fa + fb), passes=s.n(8), year=z, time=t, uWall=front, beam_top=143.5 + front * 3 * solid,
                      beam=1.15 / ex ** .9 * max(lit(t), solid), uPool=1.0, uStars=1.6 * (1 - float(ss(13.5, 28.5, t))),
                      uHazeD=mix(1500, 7500, float(ss(33, 38, t))), uWallGain=1.1, uTube=1.0)
        E.resolve()
        up = float(ss(10.0, 12.2, t))
        s.say("charted_0", t, 12.0, 17.0, y=286, ex=ex); s.say("charted_1", t, 13.2, 17.0, y=358, ex=ex)
        s.say("light_0", t, 18.6, 22.6, y=322, ex=ex)
        E.shade(960, 852, 700, 300, 0.80 * float(ss(30.0, 30.6, t)) * (1 - float(ss(34.0, 34.8, t))))
        for i0, n, i1, y, f in ((0, 2, 3, 818, 0), (3, 5, 6, 886, 3)):
            s.split("follow_0", n, t, 30.2, 34.0, y, mix(24, 38, float(ss(31, 34, t))), ex, i0=i0, i1=i1, first=f)
        E.shade(960, 886, 760, 200, 0.72 * float(ss(35.9, 36.5, t)) * (1 - float(ss(39.4, 40.0, t))))
        s.split("infinity_0", 3, t, 36.2, 39.4, 886, 46, ex)
        yr = float(ss(13.6, 14.6, t)) * (1 - float(ss(40.8, 41.2, t))) * 0.72 / ex; g = mix(9, 46, float(ss(29.5, 35, t)))
        s.L.line("year", 960 - g, 1000, yr, "r"); s.L.digits(str(int(max(z, 1))), 960 + g, 1000, yr)
        return dict(exposure=ex * up if t < 12.3 else ex, bloom=0.12, grain=0.012, vig=0.35)

    def friday(s, t):
        E = s.E; E.black()
        s.say("on_a_0", t, 42.8, 44.6)
        s.say("date_0", t, 45.2, 48.4, step=0.16)
        s.say("cite", t, 46.3, 48.4, y=628, ex=2.1, step=0.02)
        return dict(exposure=1.0, bloom=0.10, grain=0.010)

    def bedroom(s, t, dt):
        E = s.E; R = s.room
        door = lambda u: 0.95 * (1 - float(ss5(53.9, 57.0, u))) * (1 - 0.04 * float(ss(50.9, 51.6, u)))
        lamp = 1.0 if t < 58.0 else 0.0
        walk = float(ss(50.2, 51.7, t)); back = float(ss(54.0, 56.2, t))
        x = mix(0.62, -0.165, walk) - 0.36 * float(ss(54.1, 55.7, t)); z = 0.52 + 0.10 * back; lean = 0.10 * float(ss(51.8, 52.8, t)) * (1 - back) - 0.02
        bob = 0.012 * np.sin(np.pi * 2 * (t - 50.2) / 0.62) * float(ss(50.1, 50.4, t)) * (1 - float(ss(51.4, 51.8, t)))
        eyes = float(ss(58.0, 61.5, t)); ex = mix(1.0, 9.0, eyes ** 1.6) if t >= 58.0 else 1.0
        late = t >= 60.0; tilt = 17.0 * float(ss5(60.9, 65.4, t))
        E.clear(s.room_height)
        R.gather(door(t), door(t + dt), s.n(72 if lamp else 48), lamp=lamp, moon=0.034, clock=1.25 / ex ** 0.86, glow=1.25 * mix(1.0, .8, eyes), stickers=0.036 * mix(0.35, 1.0, eyes),
                 man=(x + bob, z, lean + bob, 1 if t < 57.4 and walk > 0 else 0), reach=float(ss(53.0, 53.9, t)), state=int(late), pitch=tilt, seed=int(round(t * FPS)))
        E.resolve()
        s.say("nothing_0", t, 62.0, 64.2, ex=ex)
        return dict(exposure=ex * float(ss(49.2, 50.2, t)) * (1 - float(ss(64.0, 64.9, t))), bloom=0.10, grain=0.011, vig=0.5)

    def slowing(s, t, dt):
        import flight as F
        E = s.E; a, f, z = F.hill(t); b, *_ = F.hill(t + dt); out = 1 - float(ss(75.9, 77.2, t))
        E.clear()
        s.wave.gather(a, b, f, passes=s.n(8), year=z, time=t, beam=0.0, uWall=3000.0, uFall=max(t - 64.6, 0.001) * 1.15, uKnee=62.0, uSnow=1.0, uWallGain=0.9, uTube=0.0,
                      uPool=0.6, uStars=0.0, uHazeD=1500.0, threads=float(ss(71.6, 76.4, t)))
        E.resolve(); ex = 0.62 * max(out, 0.004) ** 1.6
        E.shade(960, 322, 760, 210, 0.72 * float(ss(65.8, 66.6, t)) * (1 - float(ss(72.0, 73.5, t))))
        s.caret(1.15 / ex * lit(t))
        s.say("slowed_0", t, 66.0, 68.2, y=322, ex=ex); s.say("never_0", t, 69.0, 71.6, y=322, ex=ex); s.say("minds_0", t, 72.4, 76.0, y=322, ex=ex)
        return dict(exposure=ex * float(ss(64.4, 65.6, t)), bloom=0.12, grain=0.011, fade=1.0)

    def disk(s, t, dt):
        import dive as D
        E = s.E; H = s.hole; TT = t - D.PULL; a, b = (D.pose(u, H.caret_x(u - D.PULL)) for u in (t, t + dt))
        typing = -2.95 < TT < -0.6; blink = 0.0 if TT < H.typed[0][-1] + 0.12 else 1.0 if typing else lit(t)
        spread = 0.001 if TT < 0.2 else float(np.exp(np.interp(TT, [0.2, 1.4, 3.6, 6.4, 9.0], np.log([0.4, 2.2, 14.0, 90.0, 9000.0]))))
        edge = H.caret_x(TT) - 3.5 if TT < H.typed[0][-1] + 0.12 else 1e9
        E.clear(); dt = dt * float(ss(81.2, 82.2, t)) * (1 - 0.90 * float(ss(110.5, 113, t)) * (1 - float(ss(122, 125, t))))            # a quicker shutter, so letters can be made out
        b = D.pose(t + dt, H.caret_x(t + dt - D.PULL))
        if t >= 77.7:
            H.gather(a, b, s.n(20 if t < D.WHOLE else 24), seed=int(round(t * FPS)), uSpread=spread, uBlink=blink, uEdge=edge, uSky=float(ss(8.0, 13.0, TT)), uPlain=1 - float(ss(81.6, 84.6, t)), uReply=mix(0.72, 1.0, float(ss(84.5, 89.0, t))), **s.inside(t))
            E.resolve()
        else: E.black()
        ex = s.expo(t)
        if TT < H.typed[0][-1] + 0.12: s.caret(1.15 / ex * (1.0 if typing else lit(t)))
        s.say("forty_0", t, 77.7, 80.6, y=322, ex=ex)
        s.say("wrote_0", t, 101.6, 107.0, y=934, ex=ex); s.say("wrote_1", t, 103.6, 107.0, y=1000, ex=ex)
        X = 1090
        s.say("crossed_0", t, D.SAID, D.SAID + 2.3, x=X, y=506, ex=ex, align="l"); s.say("crossed_1", t, D.SAID + 0.55, D.SAID + 2.3, x=X, y=576, ex=ex, align="l")
        s.say("didnt_0", t, D.SAID + 2.95, FLASHES[0] - 0.45, x=X, y=540, ex=ex, align="l")
        i = int(np.searchsorted(FLASHES, t + 1e-6, "right")) - 1
        if 0 <= i < len(HIDDEN):
            s.L.line(s.L.meta["_hidden"][HIDDEN[i]], X, 540, 1.0, "l", size=mix(54, 104, float(ss(FLASHES[0] + 0.8, T, t))), gain=0.97 / ex)
        return dict(exposure=ex, bloom=0.12, grain=0.011)

    def inside(s, t):
        """how the disk is lit as we go in"""
        w = float(ss(119.0, 126.0, t)); return dict(uShiftPow=mix(2.4, 1.5, w), uAdapt=mix(3.4, 2.2, float(ss(112, 118, t))))

    def expo(s, t):
        return logkey(t, 81, 1.25, 86, 1.25, 90, 1.25, 92, 1.0, 95, .92, 100, 1.0, 112, 1.0, 118, .72, 122, .62, 125, .5, 128, .42, 136, .36, 138.6, .38, 139.2, .55, 139.6, 1.1, 139.8, 2.4, 139.93, 9.0, 140, 45.0)

    def coda(s, t):
        """the same cursor, and now it is the machine that types"""
        E = s.E; E.black(); busy = False
        for name, t0, t1 in (("ten_0", 146.6, 151.0), ("nobody_0", 152.8, 156.6)):
            W = s.L.words[name]; times = t0 + 0.15 * np.arange(len(W)); n = int(np.searchsorted(times, t, "right"))
            busy = busy or t0 - 0.02 <= t < times[-1] + 0.4
            if n == 0 or t > t1 + 0.7: continue
            k = 44 / s.L.meta[name]["size"] / 4; pos = W[n - 1][2] - (W[n - 1][2] - (W[n - 2][2] if n > 1 else W[0][1])) * float(np.exp(-(t - times[n - 1]) / 0.030))
            a = 1 - float(ss(t1, t1 + 0.6, t))
            for i in range(n):
                q = a * float(ss(times[i], times[i] + 0.16, t)); x = 960 - 9 - (pos - W[i][1]) * k
                s.L.piece(name, W[i][1], W[i][2], x, 540, k, tuple(c * q * 0.95 for c in WARM))
        s.caret((1.15 if busy else 1.15 * lit(t)) * (t < END - 0.02))
        return dict(exposure=1.0, bloom=0.10, grain=0.010 * float(t > QUIET - 1.0))

    def image(s, t, dt=SHUT):
        fin = s.draw(t, dt); s.E.finish(seed=int(round(t * FPS)) % 9973, **fin)
        return s.E.image()


def main():
    a = sys.argv[1:]; opt = {"--size": "1920x1080", "--q": "1", "--fps": "60", "--wide": "1920", "--enc": "x264", "--room": "0"}
    for k in list(opt):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    w, h = map(int, opt["--size"].split("x")); F = Film(w, h, float(opt["--q"]), int(opt["--room"]) or None); what, out = a[0], a[1]
    if what == "sheet":
        ts = [float(x) for x in a[2][1:].split(",")] if a[2][0] == "@" else list(np.linspace(float(a[2]), float(a[3]), int(a[4])))
        c = 4 if len(ts) > 9 else (3 if len(ts) > 4 else 2); cw = int(opt["--wide"]) // c; ch = cw * 9 // 16; r = -(-len(ts) // c)
        S = Image.new("RGB", (cw * c, ch * r)); slow = []
        for i, t in enumerate(ts):
            t0 = time.time(); im = F.image(t); slow.append(time.time() - t0)
            S.paste(Image.fromarray(im).resize((cw, ch), Image.LANCZOS), ((i % c) * cw, (i // c) * ch))
        S.save(out); print("moments", " ".join(f"{t:.2f}" for t in ts), "| seconds each", " ".join(f"{x:.2f}" for x in slow))
    elif what == "measure":
        for t in [float(x) for x in a[2][1:].split(",")]:
            F.draw(t); print(f"{t:7.2f}  mean {F.E.measure()[0]:.4f}  half {F.E.measure()[1]:.4f}  80% {F.E.measure()[2]:.4f}  95% {F.E.measure()[3]:.4f}  99% {F.E.measure()[4]:.4f}")
    elif what == "frame":
        Image.fromarray(F.image(float(a[2]))).save(out)
    elif what == "render":
        t0, t1, fps = float(a[2]), float(a[3]), float(opt["--fps"]); W = Writer(out, w, h, fps=opt["--fps"], enc=ENC[opt["--enc"]]); n0, n1 = int(round(t0 * fps)), int(round(t1 * fps)); st = time.time()
        for i in range(n0, n1):
            W.add(F.image(i / fps, 0.55 / fps))
            if (i - n0) % 120 == 0: print(f"{i / fps:7.2f}  {(i - n0) / max(time.time() - st, 1e-3):5.1f} frames a second", flush=True)
        W.close(); print("done", n1 - n0, "frames in", round(time.time() - st), "s")


if __name__ == "__main__":
    main()
