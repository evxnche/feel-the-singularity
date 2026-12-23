"""The sound of the film, built from the same clock as the picture.

The music is one phrase of eight chords. Every time it comes round it takes half as long, so it is
played over 64 seconds, then 32, 16, 8, 4, 2, 1 ... and runs out exactly at T. The beat follows the same
law: it starts as the tick of a cursor, becomes a heartbeat, then drums, then a roll, then a note that
climbs past the top of human hearing at the last moment. After that there is digital silence.
"""
import os, sys, time
import numpy as np
from numba import njit
from scipy.signal import butter, sosfilt, oaconvolve, lfilter
from clock import T, END, QUIET, KEYS, ENTER, FLASHES, pairs, when, rate, chord, ss, mix
from instruments import index, ROOT, SR
import soundfile as sf

N = int(END * SR); X = np.arange(N) / SR
rng = np.random.default_rng(1960)
db = lambda x: 10 ** (np.asarray(x, float) / 20)
curve = lambda *kv: np.interp(X, kv[0::2], kv[1::2]).astype("f4")         # straight lines between (time, value) pairs
dbc = lambda *kv: db(np.interp(X, kv[0::2], kv[1::2])).astype("f4")
dba = lambda t, *kv: float(db(np.interp(t, kv[0::2], kv[1::2])))
bus = lambda: np.zeros((2, N), "f4")


# ------------------------------------------------------------------ playing recordings
@njit(cache=True, fastmath=True)
def _play(out, src, i0, n, p0, r0, r1, g, att, rel, la, lb, lx, gl, gr):
    """add one note: read position p0, speed gliding from r0 to r1, looping la..lb with a crossfade lx"""
    N = out.shape[1]; L = src.shape[1] - 2; p = p0; lr = np.log(r1 / r0) / max(n, 1); r = r0; k = np.exp(lr)
    for i in range(n):
        j = i0 + i
        if j >= N: break
        if p >= L: break
        if j >= 0:
            e = 1.0
            if i < att: e = 0.5 - 0.5 * np.cos(np.pi * i / att)
            if i > n - rel: q = (n - i) / rel; e *= q * q * (3 - 2 * q)
            a = int(p); f = p - a; s0 = src[0, a] + (src[0, a + 1] - src[0, a]) * f; s1 = src[1, a] + (src[1, a + 1] - src[1, a]) * f
            if lb > 0 and p > lb - lx:
                w = (p - (lb - lx)) / lx; q = p - (lb - la); a = int(q); f = q - a; c, d = np.cos(w * np.pi / 2), np.sin(w * np.pi / 2)
                s0 = s0 * c + (src[0, a] + (src[0, a + 1] - src[0, a]) * f) * d; s1 = s1 * c + (src[1, a] + (src[1, a + 1] - src[1, a]) * f) * d
            out[0, j] += s0 * e * g * gl; out[1, j] += s1 * e * g * gr
        p += r; r *= k
        if lb > 0 and p >= lb: p -= lb - la


class Band:
    def __init__(s):
        s.I = index(); s.mem = {}
        for r in s.I["piano"]: r["midi"] = 21.0 + 2 * int(r["file"][-7:-4])
        s.I["harp"] = [r for r in s.I["harp"] if "F7" not in r["file"]]
        for k in ("bass", "cello", "viola", "violin", "horn", "tuba", "organ"):
            for r in s.I[k]: r["midi"] = r.get("named", r["midi"]) + r.get("cents", 0) / 100

    def wav(s, r):
        f = r["file"]
        if f not in s.mem:
            x, _ = sf.read(os.path.join(ROOT, f), dtype="float32", always_2d=True)
            if x.shape[1] == 1: x = np.repeat(x, 2, 1)
            a = max(r["on"] - 200, 0); s.mem[f] = np.ascontiguousarray(x[a:].T); m = s.mem[f][:, 200:200 + int(.35 * r["sr"])]; r["early"] = float(np.sqrt((m ** 2).mean()))
        return s.mem[f]

    def pick(s, inst, midi, layer=None, alt=0):
        L = [r for r in s.I[inst] if layer is None or r["layer"] == layer] or s.I[inst]
        return sorted(L, key=lambda r: abs(r["midi"] - midi) + 0.01 * r["n"] / r["sr"] * -1)[alt if alt < len(L) else 0]

    def note(s, out, inst, midi, t, dur, gain=1.0, att=0.02, rel=0.2, pan=0.0, layer=None, alt=0, to=None, hold=True, cents=0.0, skip=0.0):
        """gain 1 is a comfortable -20 dB; to = glide to this pitch"""
        r = s.pick(inst, midi if to is None else 0.5 * (midi + to), layer, alt); x = s.wav(r); q = r["sr"] / SR; L = x.shape[1]
        g = gain * 0.1 / max(r["early"] if inst in ("piano", "harp") else r["rms"], 1e-3); r0 = q * 2 ** ((midi + cents / 100 - r["midi"]) / 12); r1 = r0 if to is None else q * 2 ** ((to + cents / 100 - r["midi"]) / 12)
        la = lb = lx = 0.0; p0 = skip * r["sr"]
        if hold and inst not in ("piano", "harp"):
            la, lb = 1.3 * r["sr"], min(L - 0.7 * r["sr"], 5.8 * r["sr"]); lx = 0.45 * r["sr"]
            if lb - la < 1.0 * r["sr"]: la, lb = 0.8 * r["sr"], L - 0.3 * r["sr"]; lx = 0.25 * r["sr"]
        a = np.pi / 4 * (1 + np.clip(pan, -1, 1)); n = int(dur * SR)
        _play(out, x, int(t * SR), n, float(p0), float(r0), float(r1), float(g), max(int(att * SR), 1), max(int(rel * SR), 1), float(la), float(lb), float(lx), float(np.cos(a) * 1.414), float(np.sin(a) * 1.414))

    def hit(s, out, name, t, gain=1.0, pitch=0.0, pan=0.0, dur=9.0, rel=1.0):
        """a drum or gong by file name; gain is the peak level"""
        for k in ("drum", "gong", "timp"):
            for r in s.I[k]:
                if os.path.basename(r["file"])[:-4] == name:
                    x = s.wav(r); a = np.pi / 4 * (1 + pan)
                    return _play(out, x, int(t * SR), int(dur * SR), 0.0, r["sr"] / SR * 2 ** (pitch / 12), r["sr"] / SR * 2 ** (pitch / 12), gain / r["peak"], 1, int(rel * SR), 0.0, 0.0, 0.0, float(np.cos(a) * 1.414), float(np.sin(a) * 1.414))
        raise KeyError(name)


# ------------------------------------------------------------------ made sounds
def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=-1).astype("f4")


def noise(n, color=0.0, stereo=True):
    x = rng.normal(0, 1, (2 if stereo else 1, n)).astype("f4")
    if color:
        F = np.fft.rfft(x, axis=1); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 20.0); F *= (f / 1000.0) ** (-color / 2); x = np.fft.irfft(F, n, axis=1).astype("f4")
    return x / x.std()


def put(out, x, t, gain=1.0, pan=0.0):
    i = int(t * SR); x = np.atleast_2d(x); n = x.shape[1]
    if i >= N or i + n <= 0: return
    a = np.pi / 4 * (1 + pan); g = (np.cos(a) * 1.414 * gain, np.sin(a) * 1.414 * gain); s0 = max(-i, 0); n = min(n, N - i)
    for c in (0, 1): out[c, i + s0:i + n] += (x[min(c, len(x) - 1), s0:n] * g[c]).astype("f4")


def click(freqs, decays, gains, n=0.12, grit=0.4, seed=0):
    """something small being struck"""
    r = np.random.default_rng(seed); t = np.arange(int(n * SR)) / SR; x = np.zeros_like(t)
    for f, d, g in zip(freqs, decays, gains): x += g * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / d)
    x += grit * r.normal(0, 1, len(t)) * np.exp(-t / 0.0016); x *= np.minimum(t / 0.0004, 1); return (x / np.abs(x).max()).astype("f4")


def key(seed):
    r = np.random.default_rng(seed); q = r.uniform(.9, 1.12)
    a = click([1750 * q, 3100 * q, 420 * q, 5200 * q], [.0045, .003, .010, .002], [.7, .5, .55, .3], .09, .5, seed); a = filt(a, "lowpass", 6500)
    b = np.zeros(int(.17 * SR), "f4"); b[:len(a)] += a; c = click([1300 * q, 2500 * q], [.004, .002], [.5, .3], .05, .3, seed + 1); i = int(r.uniform(.055, .085) * SR); b[i:i + len(c)] += 0.28 * c; return b


def thump(f0, f1, d, n=.5, body=.0):
    t = np.arange(int(n * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t / .018); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / d) * np.minimum(t / .003, 1)
    return x.astype("f4")


def hall(length=4.6, bright=5200, seed=3, pre=0.018):
    r = np.random.default_rng(seed); n = int(length * 1.25 * SR); t = np.arange(n) / SR; out = np.zeros((2, n + int(pre * SR)), "f4")
    for c in (0, 1):
        w = r.normal(0, 1, n); y = np.zeros(n)
        for lo, hi, k in ((30, 250, 1.10), (250, 900, 1.0), (900, 2600, .80), (2600, bright, .55)): y += sosfilt(butter(2, (lo, hi), "bandpass", fs=SR, output="sos"), w) * np.exp(-6.91 * t / (length * k))
        y *= np.minimum(t / .035, 1) ** .6
        for _ in range(9): i = int(r.uniform(.004, .075) * SR); y[i] += r.choice([-1, 1]) * r.uniform(.6, 1.6) * 3
        out[c, int(pre * SR):] = y / np.sqrt((y ** 2).sum())
    return out


def wet(x, ir):
    return np.stack([oaconvolve(x[c], ir[c])[:N] for c in (0, 1)]).astype("f4")


# ------------------------------------------------------------------ the phrase
D, E, F_, G, A, Bb, C, Cs, B = 2, 4, 5, 7, 9, 10, 0, 1, 11
CHORDS = [(D, (D, F_, A, E)), (E, (C, E, G)), (F_, (F_, A, C, G)), (G, (G, B, D)), (A, (A, C, E)), (Bb, (Bb, D, F_, A)), (C, (C, E, G, D)), (Cs, (A, Cs, E))]
THEME = [(69, 74, 76), (76, 74, 72), (72, 77, 79), (79, 77, 74), (76, 81, 83), (82, 81, 77), (79, 84, 86), (88, 85, 81)]      # an upward line: it never comes home, it only starts again higher
PLACE = (0.0, 3 / 6, 5 / 6)
at = lambda j, u=0.0: float(chord(j + u))
span = lambda j: at(j + 1) - at(j)


def ladder(j, lo, hi):
    pcs = CHORDS[j % 8][1]; return [m for m in range(int(lo), int(hi) + 1) if m % 12 in pcs]


def compose(only=None):
    Bd = Band(); S, P, O, U, K, FX, RM, AIR, DRY = (bus() for _ in range(9)); t0 = time.time()
    begun = t0; say = lambda m: print(f"  {time.time() - begun:5.1f}s {m}", flush=True)

    # ---- strings holding the harmony
    level = lambda t: dba(t, 0, -60, 10, -40, 12, -23, 22, -17, 30, -13, 36, -9, 41.2, -5, 41.3, -80, 56.9, -80, 57.0, -30, 62, -21, 66, -16, 71, -14.5, 75.5, -17, 76, -27, 81.3, -20, 86, -14, 90.6, -9, 94.7, -3.5, 98.5, -2, 102, -1.5, 105.1, -4, 107.3, -12,
                              108, -9, 113, -6, 118, -3, 122.6, -.5, 123.9, -1, 124.05, -17, 128, -19, 132, -17, 134, -11, 136, -6, 138, -2, 139.5, 0, 140, 0)
    centre = lambda t: float(np.interp(t, [0, 12, 30, 41, 57, 64, 76, 90, 95, 102, 108, 116, 124, 124.1, 132, 136, 139, 140], [52, 53, 58, 66, 55, 60, 57, 59, 60, 63, 55, 60, 66, 78, 80, 70, 76, 84]))
    width = lambda t: float(np.interp(t, [0, 30, 41, 57, 76, 90, 95, 124, 124.1, 132, 136, 140], [11, 13, 17, 10, 11, 14, 19, 19, 8, 9, 16, 22]))
    j = 0
    while T - at(j) > 0.045:
        t, L = at(j), span(j); bass, pcs = CHORDS[j % 8]; g = level(t + L * .4)
        if 3 <= j <= 4 or g < 1e-3: j += 1; continue
        c, w = centre(t + L * .5), width(t + L * .5); lift = (j / 8.0 - 1.0) * 0.0
        end = min(t + L * 1.0, 41.3) if j == 2 else t + L; xf = min(.28 * L, 1.4)
        for m in range(26, 105):
            pc = m % 12
            if pc not in pcs and not (pc == bass and m < 50): continue
            if m < 48 and pc != bass and (m + 5) % 12 != bass % 12 and m < 43: continue                       # keep the bottom clean
            a = np.exp(-0.5 * ((m - c) / w) ** 2) * (1.25 if pc == bass and m < 52 else 1.0) * (.62 if pc == pcs[-1] and len(pcs) == 4 else 1.0)
            if a < .05: continue
            for inst, lo, hi, pan in (("bass", 26, 43, .15), ("cello", 36, 62, .35), ("viola", 55, 76, .1), ("violin", 64, 104, -.35)):
                if not lo <= m <= hi: continue
                k = min(1.0, (m - lo + 2) / 5, (hi - m + 2) / 5); layer = {"bass": "13", "cello": "13", "viola": "12", "violin": "12"}[inst][int(g > .42)]
                Bd.note(S, inst, m, t - xf * .5 + rng.uniform(0, .05) * min(L, 1), L + xf, g * a * k * .42, att=max(min(xf, 1.6), .004), rel=max(xf, .004), pan=pan + rng.uniform(-.18, .18), layer=layer, cents=rng.uniform(-5, 5), skip=0.0 if L > .8 else .12)
        j += 1
    say(f"strings, {j} chords")

    # ---- the theme
    def theme(out, inst, j, gain, oct_=0, frac=1.0, **kw):
        for (m, u, nxt) in zip(THEME[j % 8], PLACE, PLACE[1:] + (1.0,)):
            t = at(j, u); Bd.note(out, inst, m + 12 * oct_, t, max((at(j, nxt) - t) * frac, .03), gain * (1.25 if inst in ("horn", "cello", "violin") else 1.0), **kw)
    pno = dict(hold=False, rel=.6, att=.002)
    for j in range(0, 3): theme(P, "piano", j, dba(at(j), 12, -8, 32, -3), 0, 2.4, layer="1", pan=-.12, **pno); theme(P, "piano", j, dba(at(j), 12, -16, 32, -9), -1, 2.4, layer="1", pan=-.1, **pno)
    for m, u, g in ((74, .466, -7), (79, .475, -11), (71, .72, -13)): Bd.note(P, "piano", m, at(3, u), 6, db(g), layer="1", **pno)                                          # the date
    for j in (5, 6, 7): theme(P, "piano", j, dba(at(j), 57, -30, 62, -14, 64, -10, 71, -8), 0 if j < 7 else 0, 2.2, layer="1", pan=-.1, **pno)
    for j in range(8, 16): theme(P, "piano", j, dba(at(j), 76, -7, 90, -7, 98, -10), 0, 2.0, layer="1" if j < 12 else "2", pan=-.1, **pno)
    for j in range(10, 16): theme(S, "cello", j, dba(at(j), 86, -16, 91, -9, 98, -5, 105, -6), -1, 1.05, att=.12, rel=.25, layer="3", pan=.3)
    for j in range(12, 16): theme(S, "violin", j, dba(at(j), 94, -10, 101, -5, 105, -7), 1, 1.05, att=.10, rel=.25, layer="2", pan=-.35); theme(O, "horn", j, dba(at(j), 94, -8, 101, -3, 105, -6), -1, 1.05, att=.09, rel=.25, layer="3", pan=.1)
    for j in range(16, 24): theme(O, "horn", j, dba(at(j), 108, -14, 116, -5, 123, -1), -1, 1.0, att=.05, rel=.12, layer="4", pan=.1); theme(S, "violin", j, dba(at(j), 108, -18, 116, -7, 123, -3), 1, 1.0, att=.05, rel=.12, layer="2", pan=-.3); theme(O, "horn", j, dba(at(j), 108, -17, 123, -4), 0, 1.0, att=.05, rel=.12, layer="4", pan=.15)
    for j in range(24, 40): theme(P, "piano", j, dba(at(j), 124, -13, 132, -11, 136, -7), 1, 2.5, layer="1", pan=.15, **pno); theme(P, "harp", j, dba(at(j), 124, -13, 132, -12, 136, -8), 1, 2.5, pan=-.25, **pno)
    for j in range(32, 60): theme(S, "violin", j, dba(at(j), 132, -14, 136, -5, 139, -1), 1, 1.0, att=.012, rel=.02, layer="2", pan=-.2, skip=.1)
    say("theme")

    # ---- broken chords: each new voice moves twice as fast as the last
    def broken(out, inst, j0, j1, per, lo, hi, gain, up=True, gate=1.6, pan=0.0, swing=.5, **kw):
        for j in range(j0, j1):
            La = ladder(j, lo + (j % 8) * .8, hi + (j % 8) * .8); n = len(La)
            for k in range(per):
                q = k % (2 * n - 2); i = q if q < n else 2 * n - 2 - q; t = at(j, k / per); d = at(j, (k + 1) / per) - t
                acc = 1.0 if k % (per // 2 if per >= 12 else 3) == 0 else .72 + .1 * rng.random()
                Bd.note(out, inst, La[i], t, max(d * gate, .035), gain(t) * acc, pan=pan + swing * (i / max(n - 1, 1) - .5), **kw)
    short = dict(att=.006, rel=.05, skip=.09)
    broken(P, "harp", 1, 3, 6, 50, 74, lambda t: dba(t, 22, -22, 33, -13, 41, -9), gate=3, hold=False, rel=.5)
    broken(P, "harp", 9, 16, 6, 50, 74, lambda t: dba(t, 81, -14, 95, -8, 105, -9), gate=3, hold=False, rel=.5, pan=-.3)
    broken(S, "viola", 10, 16, 12, 55, 76, lambda t: dba(t, 86, -20, 91, -13, 98, -9, 105, -10, 107.5, -20), layer="2", pan=.1, **short)
    broken(S, "violin", 11, 16, 24, 67, 91, lambda t: dba(t, 90.6, -24, 95, -14, 101, -10, 105, -11, 107.5, -22), layer="2", pan=-.3, gate=1.4, **short)
    broken(S, "cello", 16, 24, 12, 38, 62, lambda t: dba(t, 108, -13, 113, -6, 123, -2), layer="3", pan=.3, gate=1.2, att=.004, rel=.05, skip=.10)
    broken(S, "viola", 17, 24, 24, 55, 79, lambda t: dba(t, 110.6, -16, 116, -8, 123, -4), layer="2", pan=.05, gate=1.2, att=.004, rel=.04, skip=.10)
    broken(S, "violin", 20, 24, 48, 67, 96, lambda t: dba(t, 117, -16, 123, -6), layer="2", pan=-.3, gate=1.2, att=.003, rel=.03, skip=.10)
    broken(P, "harp", 24, 36, 12, 74, 98, lambda t: dba(t, 124, -13, 130, -14, 136, -8), gate=5, hold=False, rel=.25, swing=1.0)
    broken(P, "piano", 26, 40, 12, 72, 96, lambda t: dba(t, 126.5, -20, 132, -15, 136, -9), gate=5, hold=False, rel=.2, layer="1", swing=1.0)
    broken(S, "violin", 34, 48, 24, 67, 98, lambda t: dba(t, 133, -20, 136, -9, 138, -3), layer="2", gate=1.3, att=.002, rel=.015, skip=.11, swing=.9)
    say("broken chords")

    # ---- organ and low brass where the whole thing comes into view, and in the fall
    for j in list(range(11, 16)) + list(range(16, 24)) + list(range(36, 56)):
        t, L = at(j), span(j); bass, pcs = CHORDS[j % 8]; g = dba(t + L * .4, 90, -26, 93, -14, 95, -6, 101, -3, 105, -4, 107.5, -16, 108, -14, 116, -9, 123, -5, 136, -14, 139, -3)
        for m in range(36, 90):
            if m % 12 in pcs or (m < 48 and m % 12 == bass):
                if m < 47 and m % 12 != bass: continue
                Bd.note(O, "organ", m, t - .03, L + .10, g * .20 * np.exp(-0.5 * ((m - 58) / 17) ** 2), att=min(.16, .3 * L), rel=min(.3, .3 * L), pan=rng.uniform(-.4, .4), alt=0)
        for m, a in ((24 + bass + (12 if bass < 5 else 0), .8), (36 + bass + (12 if bass < 5 else 0), .5)):
            if j < 24: Bd.note(O, "tuba", m, t, L * 1.02, g * a * .55, att=min(.09, .2 * L), rel=min(.2, .3 * L), layer="3", pan=.2)
    say("organ, brass")

    # ---- a floor under everything: a sine on the bass note
    f = np.zeros(N); g = np.zeros(N); prev = 26 + 12
    for j in range(0, 84):
        i0, i1 = int(at(j) * SR), min(int(at(j + 1) * SR), int(T * SR)); m = 24 + CHORDS[j % 8][0]; m = m + 12 if m < 26 else m; f[i0:i1] = 440 * 2 ** ((m - 69) / 12)
    f[:int(12 * SR)] = f[int(12.1 * SR)]; f[f == 0] = 36.7; f = lfilter([.0007], [1, -.9993], f, zi=[f[0] * .9993])[0]
    ph = 2 * np.pi * np.cumsum(f) / SR
    lv = dbc(0, -90, 9.3, -90, 12, -36, 20, -30, 33, -25, 41.28, -16, 41.3, -120, 57, -120, 62, -32, 70, -26, 76, -34, 82, -30, 91, -23, 94.7, -16, 102, -14, 105, -16, 107.6, -28, 108, -20, 116, -18, 123.9, -14, 124.1, -30, 130, -30, 136, -24, 139, -26, 139.9, -40, 140, -120)
    U += (np.sin(ph) + .22 * np.sin(2 * ph) + .05 * np.sin(3 * ph)).astype("f4") * lv
    say("floor")

    # ---- the beat
    n = 0
    lub, dub = filt(thump(92, 47, .085), "lowpass", 180), filt(thump(110, 58, .055, .35), "lowpass", 230)
    tick, tock = filt(click([2050, 3300, 900], [.004, .002, .008], [.8, .4, .4], .06, .25, 5), "lowpass", 7000), filt(click([1500, 2500, 700], [.004, .002, .008], [.8, .4, .4], .06, .2, 6), "lowpass", 5000)
    typing = lambda t: KEYS[0] - .1 < t < KEYS[-1] + .5 or 78.3 < t < 80.7
    while True:
        t, t2 = float(when(n)), float(when(n + .5)); r = float(rate(t))
        if r > 34: break
        if t < 41.2 and not typing(t):
            g = dba(t, 0, -30, 9, -31, 14, -37, 30, -48); put(FX, tick, t, g); put(FX, tock, t2, g * .55) if t2 < 41.2 else None
        h = dba(t, 0, -80, 12, -46, 16, -32, 26, -24, 40, -17, 41.2, -17, 41.3, -120, 49.4, -120, 50.5, -21, 57, -19, 61, -22, 66, -29, 75, -34, 76, -80, 93, -80, 95, -26, 107.9, -26, 108, -90, 123.9, -90, 124.0, -21, 131.9, -17, 134, -14, 136, -12, 138, -20)
        if h > 1e-3: put(U, lub, t, h); put(U, dub, t2, h * .62)
        if 64.8 < t < 77.5: put(FX, tick, t, db(-39)); put(FX, tock, t2, db(-44))
        if 81 < t < 84.5: put(FX, tick, t, db(-36)); put(FX, tock, t2, db(-41))
        k = n % 6; g = dba(t, 94.6, -120, 94.7, -15, 101, -11, 105, -13, 107.5, -20, 108, -11, 112, -8.5, 118, -5.5, 123.9, -3, 124.0, -120, 131.9, -120, 132, -28, 134, -17, 136, -10, 138, -7)
        if 94.6 < t < 107.9 and k in (0, 3): Bd.hit(K, "bdrum_mp_1" if k else "bdrum_f_1", t, g * (1 if k == 0 else .6), dur=5); 
        if 107.95 < t < 123.95:
            Bd.hit(K, ("bdrum_ff_1", "bdrum_muted_mf_1", "bdrum_muted_mp_1", "bdrum_f_2", "bdrum_muted_mp_2", "bdrum_muted_mf_1")[k], t, g * (1.0, .42, .38, .8, .42, .55)[k], dur=3.0 if k % 3 == 0 else 1.0, rel=.4)
            Bd.hit(K, "bdrum_muted_pp_1" if k % 2 else "bdrum_muted_pp_2", t2, g * .26, pitch=4, dur=.6, rel=.2, pan=.25)
            if k in (0, 3, 5): 
                want = 24 + CHORDS[((n - 6) // 6) % 8][0] + (12 if CHORDS[((n - 6) // 6) % 8][0] < 5 else 0) + 0; Bd.hit(K, "Timpani3_Hit_v4_rr1_Sum", t, g * (.62 if k == 0 else .40), pitch=want - 37.4, pan=-.2, dur=2.5, rel=.6)
        if t >= 131.95:
            for q, a in ((t, 1.0), (t2, .7)): Bd.hit(K, ("bdrum_muted_mf_1", "bdrum_muted_mp_1", "bdrum_muted_mp_2")[n % 3], q, g * a * (.9 if k == 0 else .6), pitch=(n % 48) / 16, dur=.5, rel=.2, pan=rng.uniform(-.3, .3)); Bd.hit(K, "Timpani3_Hit_v3_rr1_Sum", q, g * a * .30, pitch=-3 + 12 * (T - 132 - (T - t)) / 8, dur=.6, rel=.25)
        n += 1
    say(f"beat, {n} blinks before it turns into a note")
    # once it is faster than hearing can count, the same beat is a note: the sum of its overtones
    i0, i1 = int((T - 5.0) * SR), int(T * SR) - 24; x = X[i0:i1]; ph = 2 * np.pi * pairs(x); f1 = rate(x); tone = np.zeros(len(x))
    for h in range(1, 65):
        a = np.where(f1 * h < 19000, 1.0, 0.0) * h ** -.92 / (1 + (f1 * h / 5200.0) ** 2) ** .35
        if a.max() < 1e-4: break
        tone += a * np.cos(h * ph)
    tone /= np.sqrt(np.convolve(tone ** 2, np.ones(2400) / 2400, "same") + 1e-3); e = np.interp(x, [T - 5, T - 4, T - 3, T - 2, T - 1, T - .3, T - .02, T], db([-70, -34, -21, -12.5, -8.5, -6.5, -6, -6]))
    wide = np.stack([tone, np.interp(x - .0007, x, tone)]) * e; U[:, i0:i1] += wide.astype("f4")
    say("the note at the end")

    # ---- strings sliding up without a top, twice: once for the curve of 1960, once for the fall
    def slide(t0, t1, blow, gain, n, base, spread, c, w, seed):
        q = np.random.default_rng(seed); step = .10; ts = np.concatenate([np.arange(t0, t1 - .8, step * 1.5), np.arange(t1 - .8, t1, .05)])
        lift = lambda t: 12 * np.log2((blow - t0) / np.maximum(blow - t, .004))
        for v in range(n):
            m0 = base + v * spread / n; jit = q.uniform(-.25, .25); pan = q.uniform(-.8, .8)
            for a, b in zip(ts[:-1], ts[1:]):
                p, r = m0 + lift(a) + jit, m0 + lift(b) + jit; o = 0
                while p + 12 * o > c + 2.6 * w: o -= 1
                p, r = p + 12 * o, r + 12 * o
                if r > 108 or p < 30: continue
                g_ = gain(a) * np.exp(-.5 * ((p - c) / w) ** 2); inst = "cello" if p < 58 else ("viola" if p < 70 else "violin")
                if g_ > .003: Bd.note(S, inst, p, a - .02, b - a + .06, g_, att=.045, rel=.045, pan=pan, to=r, hold=False, skip=.35 + q.uniform(0, 1.2), layer="3" if inst == "cello" else "2")
    slide(29.5, 41.3, 41.3, lambda t: dba(t, 29.5, -50, 33, -27, 37, -18, 40, -11, 41.3, -6), 12, 41, 36, 70, 15, 7)
    slide(112.0, 124.0, 126.0, lambda t: dba(t, 112, -50, 116, -26, 121, -17, 124, -13), 8, 45, 36, 74, 13, 8)
    slide(132.5, 139.95, 140.0, lambda t: dba(t, 132.5, -46, 135, -24, 138, -10, 139.9, -3), 14, 41, 36, 74, 16, 9)
    Bd.hit(K, "bdrum_roll_long1", 34.8, db(-13), dur=6.5, rel=.02); Bd.hit(K, "gong_roll_medium_f", 31.5, db(-19), dur=9.78, rel=.02)
    for name, t, g in (("gong_hit_mf", 94.7, -14), ("gong_hit_f", 101.9, -13), ("bdrum_fff_1", 94.74, -6), ("bdrum_ff_1", 101.94, -7), ("gong_hit_mp", 108.0, -17), ("bdrum_fff_2", 108.0, -5), ("gong_hit_ff", 123.95, -14), ("bdrum_fff_1", 124.0, -4)): Bd.hit(K, name, t, db(g), dur=12, rel=4)
    say("slides")

    # ---- small things close by
    for i, t in enumerate(KEYS): put(FX, key(100 + i), t - .004, db(-19) * rng.uniform(.7, 1.1), rng.uniform(-.22, .22))
    put(FX, key(7), ENTER, db(-14)); put(FX, filt(thump(160, 90, .03, .2), "lowpass", 500), ENTER, db(-20))
    from hole import reveal_map; reveal_map(); again = reveal_map.caret[0] + 81.31
    for i, t in enumerate(again): put(FX, key(300 + i), t - .004, db(-20) * rng.uniform(.7, 1.1), rng.uniform(-.22, .22))
    # everybody else typing: from a few keys to rain to surf
    t = 82.2; bank = [key(500 + i) for i in range(40)]
    while t < 93:
        lam = 5 * np.exp((t - 82.2) * .62); t += rng.exponential(1 / lam); far = min(1.0, 14 / lam) ** .62
        put(FX, bank[rng.integers(40)], t, db(-23) * far * rng.uniform(.4, 1.2), rng.uniform(-.95, .95))
        if lam > 900: break
    e = dbc(0, -120, 88, -120, 90.5, -44, 94.5, -29, 101, -31, 107, -37, 110, -34, 114, -27, 119, -23, 123.6, -21, 124.6, -46, 128, -60, 140, -60, 140.01, -120)
    sea = noise(N, .35); body = filt(sea, "bandpass", (700, 5200), 1); swell = 1 + .35 * filt(noise(N, 0, False), "lowpass", .35)[0] * 180; AIR += body / body.std() * e * np.clip(swell, .4, 1.8); del sea, body
    # air over the plain: follows the speed of the flight and the height of the climb
    w = noise(N, 1.0); lo = filt(w, "bandpass", (90, 420), 1); hi = filt(w, "bandpass", (500, 3800), 1)
    AIR += lo / lo.std() * dbc(0, -120, 10, -120, 13, -45, 20, -39, 33, -36, 39, -27, 41.29, -19, 41.3, -120) + hi / hi.std() * dbc(0, -120, 11, -120, 16, -56, 28, -50, 34, -46, 39, -32, 41.0, -22, 41.29, -17, 41.3, -120)
    rum = filt(noise(N, 2.0), "bandpass", (24, 85)); AIR += rum / rum.std() * dbc(0, -120, 91, -120, 94.7, -27, 102, -25, 107.5, -33, 108, -27, 123, -20, 124.2, -24, 127, -27, 132, -26, 139, -20, 139.99, -18, 140, -120)
    AIR += hi / hi.std() * dbc(0, -120, 124, -120, 126, -58, 132, -52, 136, -40, 138.5, -28, 139.5, -17, 139.97, -9, 140, -120); del w, lo, hi, rum
    say("keys, surf, air")

    # ---- the bedroom
    q = noise(int(16 * SR), 1.4); q = filt(q, "lowpass", 420); q /= q.std(); e = np.interp(np.arange(q.shape[1]) / SR, [0, .9, 14.7, 15.7, 16], [0, 1, 1, 0, 0]); put(RM, q * e, 49.2, db(-50))
    hs = filt(noise(int(9 * SR), .8), "bandpass", (300, 3200), 1); hs /= hs.std(); tt = 49.2 + np.arange(hs.shape[1]) / SR; put(RM, hs * np.interp(tt, [49.2, 50.2, 54, 56.6, 57.0, 58, 58.02, 60], [0, 1, 1, .35, .05, .05, 0, 0]), 49.2, db(-54))
    hum = np.sin(2 * np.pi * 100 * (tt - 49.2)) + .4 * np.sin(2 * np.pi * 200 * (tt - 49.2)); put(RM, (hum * np.interp(tt, [49.2, 50.2, 56.6, 57, 58, 58.01], [0, 1, 1, .25, .25, 0])).astype("f4"), 49.2, db(-57))
    for i, (t, g) in enumerate(((49.95, -31), (50.55, -28), (51.15, -27), (51.72, -30), (54.35, -34), (55.1, -36))):                      # feet on a wooden landing
        put(RM, filt(thump(120, 62, .045, .3), "lowpass", 300), t, db(g + 7), .25 - .1 * i); put(RM, filt(click([310, 520, 840], [.02, .012, .008], [.6, .4, .3], .15, .5, 40 + i), "lowpass", 900), t + .012, db(g - 5), .25 - .1 * i)
    def creak(t0, dur, g, f0_, f1_, seed):                                  # wood and hinge: a run of tiny slips
        r = np.random.default_rng(seed); y = np.zeros(int((dur + .2) * SR)); t = 0.0
        while t < dur:
            u = t / dur; f = f0_ + (f1_ - f0_) * u + 14 * np.sin(9 * u); t += (1 / f) * r.uniform(.86, 1.16); i = int(t * SR); y[i:i + 3] += r.uniform(.4, 1) * np.sin(np.pi * u) ** .6 if i + 3 < len(y) else 0
        z = sum(a * sosfilt(butter(1, (c * .93, c * 1.07), "bandpass", fs=SR, output="sos"), y) for c, a in ((640, 1), (1130, .8), (1890, .5), (2750, .25))); put(RM, (z / np.abs(z).max()).astype("f4"), t0, db(g), -.05)
    creak(51.35, .5, -41, 46, 38, 1); creak(54.0, .9, -37, 62, 88, 2); creak(55.6, .8, -40, 84, 58, 3)
    lat = click([1900, 3150, 4700, 820], [.010, .007, .004, .014], [.8, .6, .3, .5], .14, .4, 9); put(RM, lat, 56.93, db(-27)); put(RM, lat, 57.0, db(-21)); put(RM, filt(thump(190, 96, .05, .3), "lowpass", 420), 57.0, db(-14))
    sw = click([2600, 1450, 3900], [.004, .007, .003], [.7, .7, .3], .07, .6, 12); put(RM, filt(sw, "lowpass", 3000), 58.0, db(-27), .2); put(RM, filt(sw, "lowpass", 2500), 58.045, db(-34), .2)
    put(RM, filt(click([3400, 5200], [.003, .002], [.8, .3], .04, .1, 13), "lowpass", 8000), 60.0, db(-32), .55)
    say("bedroom")

    # ---- lights falling like snow, then lights talking to each other
    t = 64.7
    while t < 72.5:
        t += rng.exponential(1 / np.interp(t, [64.7, 66.2, 68.5, 72.5], [4, 15, 9, 1])); j = max(int(np.floor(8 * np.log2(128 / (T - t)))), 0); u = np.interp(t, [64.7, 72.5], [97, 74]) + rng.normal(0, 5)
        La = ladder(j, u - 8, u + 8); Bd.note(P, "harp" if rng.random() < .5 else "piano", La[rng.integers(len(La))], t, 2.0, db(rng.uniform(-25, -15)), pan=rng.uniform(-.9, .9), layer=None if rng.random() < .5 else "1", hold=False, rel=.8, att=.002)
    t = 71.4
    while t < 76.6:
        t += rng.exponential(1 / np.interp(t, [71.4, 76.6], [1.6, 11])); j = int(np.floor(8 * np.log2(128 / (T - t)))); La = ladder(j, 76, 98); a = rng.integers(len(La)); p = rng.uniform(-.95, .95)
        for k, (d, pp) in enumerate(((0, p), (rng.uniform(.10, .22), -p))): Bd.note(P, "harp", La[(a + k * rng.choice([1, 2, -1])) % len(La)], t + d, 1.2, db(-17 - 4 * k), pan=pp, hold=False, rel=.5, att=.002)
    say("snow, talk")

    # ---- each hidden word is a click; at the end they are a buzz
    wd = [filt(click([1500 * 2 ** (i / 24), 2700], [.004, .002], [.8, .3], .03, .3, 700 + i), "lowpass", 7000) for i in range(24)]
    for i, t in enumerate(FLASHES[:-1]): put(FX, wd[i % 24], t, dba(t, 136, -20, 138, -23, 140, -25), rng.uniform(-.2, .2))

    # ---- after: the cursor again
    t = QUIET
    while t < END - .1: 
        busy = 146.5 < t < 147.7 or 152.7 < t < 153.5
        if not busy: put(DRY, tick, t, db(-22)); put(DRY, tock, t + 1.0, db(-27))
        t += 2.0
    from corpus import SAY
    for name, t0 in (("ten", 146.6), ("nobody", 152.8)):
        for i in range(len(SAY[name][0].split())): put(DRY, filt(key(900 + i), "lowpass", 2600), t0 + .15 * i, db(-21))
    Q = bus()
    for m, t, g in ((50, 146.6, -13), (57, 146.62, -15), (69, 146.64, -9), (74, 148.0, -10), (76, 149.4, -11), (78, 152.8, -8), (62, 152.82, -15), (54, 152.8, -17), (76, 154.2, -12), (74, 155.6, -10), (50, 155.6, -17), (38, 155.62, -18)): Bd.note(Q, "piano", m, t, 9.0, db(g), layer="1", hold=False, rel=4, att=.002, pan=-.05)
    for m, g in ((38, -20), (45, -22), (50, -21), (57, -23), (66, -24)): Bd.note(Q, "cello" if m > 40 else "bass", m, 146.6 if m != 66 else 152.6, 12.5 if m != 66 else 6.5, db(g), att=2.5, rel=4.5, pan=rng.uniform(-.4, .4), layer=None)
    say("after")
    return dict(S=S, P=P, O=O, U=U, K=K, FX=FX, RM=RM, AIR=AIR, DRY=DRY, Q=Q)


def mixdown(B):
    big, small = hall(4.4), hall(.45, 4200, 11, .004)
    cut = int(T * SR); gate = np.ones(N, "f4"); gate[cut - 24:cut] = np.linspace(1, 0, 24); gate[cut:] = 0
    def stop(x):                                       # the first time it reaches infinity, everything stops but the room rings on
        i = int(41.3 * SR); return x
    dry = B["S"] * .80 + B["P"] * .95 + B["O"] * .80 + B["K"] * .95 + B["U"] + B["FX"] + B["AIR"] + B["RM"]
    k = int(41.3 * SR); quiet = np.ones(N, "f4"); quiet[k:k + 240] = np.linspace(1, 0, 240); quiet[k + 240:int(44 * SR)] = 0; dry *= quiet
    send = (B["S"] * .30 + B["P"] * .42 + B["O"] * .30 + B["K"] * .20 + B["FX"] * .035 + B["AIR"] * .06); send[:, k:int(41.32 * SR)] = 0
    m = (dry + wet(filt(send, "highpass", 70), big) * 1.25 + wet(B["RM"], small) * .5) * gate
    m += B["DRY"] + (B["Q"] * .9 + wet(B["Q"] * .5, big) * 1.2) * (X >= cut / SR)
    return m


def loud(x):
    """loudness over time (ten readings a second), the way broadcasters measure it"""
    y = x + .58 * filt(x, "highpass", 1500); y = filt(y, "highpass", 38); c = np.concatenate([[0], np.cumsum((y.astype("f8") ** 2).sum(0))]); t = np.arange(0, N, SR // 10); a, b = np.maximum(t - SR // 5, 0), np.minimum(t + SR // 5, N)
    return t / SR, -0.691 + 10 * np.log10((c[b] - c[a]) / (b - a) + 1e-9)


SHAPE = [(0.4, -40), (2.9, -33), (8, -33), (9.4, -31), (12, -30), (22, -27), (30, -24), (36, -18.5), (39, -14), (41.3, -9),          # how loud each moment should feel
         (41.31, -24), (44, -38), (45.2, -28), (49, -36), (51, -33), (57, -31), (61, -31.5), (63.9, -27), (68, -24.5), (73, -23), (76, -26), (78.5, -31), (81.3, -29), (86, -25), (90.6, -20.5), (94.7, -12.5), (99, -11), (102, -10), (105, -12), (107.9, -22),
         (108, -19), (112, -18), (118, -13), (123.95, -9), (124, -20), (125.5, -27), (131, -26.5), (133, -22.5), (136, -16), (138, -10), (139.2, -7.5), (140, -6.5)]
PARTS = [0, 41.3, 94.7, 108.0, 124.0, 140.0]


def ride(m):
    """a slow hand on the volume, following SHAPE, never moving across a cut"""
    from scipy.ndimage import gaussian_filter1d
    t, L = loud(m); want = np.interp(t, *zip(*SHAPE)); g = np.zeros_like(L)
    for a, b in zip(PARTS[:-1], PARTS[1:]):
        k = (t >= a) & (t < b); w = 10 ** (L[k] / 10); ok = (L[k] > -62).astype(float); s = 16 if b < 100 else (7 if b < 130 else 5)
        avg = 10 * np.log10(gaussian_filter1d(w * ok, s, mode="nearest") / np.maximum(gaussian_filter1d(ok, s, mode="nearest"), 1e-3) + 1e-9)
        d = np.clip(want[k] - avg, -14, 14); g[k] = gaussian_filter1d(d, s * .6, mode="nearest")
    e = np.empty(N, "f4")
    for a, b in zip(PARTS[:-1], PARTS[1:]): k = (t >= a) & (t < b); i, j = int(a * SR), int(b * SR); e[i:j] = np.interp(X[i:j], t[k], g[k])
    e[int(T * SR):] = np.median(g[(t > 100) & (t < 140)]) * 0; return m * db(e).astype("f4"), (t, g)


def table(B):
    ed = [(3, 8), (13, 30), (33, 41), (45, 49), (50, 57), (62, 70), (71, 76), (78, 90), (95, 105), (109, 116), (117, 123.9), (124.5, 131), (132, 136), (136, 139.9), (146, 158)]
    print("            " + " ".join(f"{a:.0f}-{b:.0f}".rjust(8) for a, b in ed))
    for k, v in B.items():
        t, L = loud(v); print(f"{k:10s}  " + " ".join((f"{10 * np.log10(np.mean(10 ** (L[(t >= a) & (t < b)] / 10))):.0f}" if (L[(t >= a) & (t < b)] > -75).any() else ".").rjust(8) for a, b in ed))


def master(m, target=-15.0, ceiling=-1.2):
    """bring it to a normal listening level without letting peaks through"""
    import pyloudnorm
    k = np.interp(X, [136.5, 138.5, 139.6, 140], [0, .9, 2.6, 3.4]).astype("f4"); i0, i1 = int(136.5 * SR), int(T * SR); u = m[:, i0:i1]; d = 1 + k[i0:i1]     # near the end the sound itself starts to overload
    pk = np.sqrt((u ** 2).mean()) * 3; m[:, i0:i1] = np.tanh(u / pk * d) * pk / np.tanh(d) * (1 + .15 * k[i0:i1] / 3.4)
    m = filt(m, "highpass", 22); L = pyloudnorm.Meter(SR).integrated_loudness(m.T); m = m * db(target - L)
    for _ in range(3):
        c = db(ceiling); p = np.abs(m).max(0); w = int(.004 * SR); from_ = np.maximum(p / c, 1.0)
        from scipy.ndimage import maximum_filter1d, gaussian_filter1d
        g = 1 / gaussian_filter1d(maximum_filter1d(from_, 2 * w + 1), w * .5).astype("f4"); rel = np.exp(-1 / (.12 * SR)); g = _release(g, rel); m = m * g; m = np.clip(m, -c, c)
        L = pyloudnorm.Meter(SR).integrated_loudness(m.T)
        if abs(L - target) < .3: break
        m = m * db(np.clip(target - L, -3, 3))
    cut = int(T * SR); m[:, cut:int((QUIET - .05) * SR)] = 0; return np.clip(m, -db(ceiling), db(ceiling)), L


@njit(cache=True)
def _release(g, a):
    y = np.empty_like(g); s = 1.0
    for i in range(len(g)):
        s = g[i] if g[i] < s else 1 - (1 - s) * a if 1 - (1 - s) * a < g[i] else g[i]; y[i] = s
    return y


if __name__ == "__main__":
    out = sys.argv[1]; t = time.time(); B = compose(); print("parts done", round(time.time() - t, 1), "s")
    if len(sys.argv) > 2: np.savez(sys.argv[2], **{k: v[:, ::1].astype("f2") for k, v in B.items()})
    table(B); m = mixdown(B); m, (t_, g_) = ride(m); print("volume moves, dB:", " ".join(f"{q:.0f}:{np.interp(q, t_, g_):+.0f}" for q in (5, 15, 25, 35, 40, 47, 53, 60, 67, 74, 80, 88, 97, 103, 110, 120, 127, 134, 138, 139.8)))
    m, L = master(m); sf.write(out, m.T, SR, subtype="PCM_24"); print("written", out, "loudness", round(L, 1), "peak", round(20 * np.log10(np.abs(m).max()), 2), "in", round(time.time() - t, 1), "s")
