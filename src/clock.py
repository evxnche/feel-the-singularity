"""One clock for picture and sound.

Everything in the film speeds up on the same law as the 1960 curve: rate = A / (T - t).
T is the moment of the singularity. PAIRS counts on/off blinks of the cursor (and beats of the heart).
"""
import numpy as np

FPS = 60
T = 140.0            # the singularity
END = 163.2
A = 48 / np.log(2)   # 48 blinks every time the remaining time halves (about 69 a second, one second before T)
FIRST = T - 128 * 2 ** (6 / 48)      # the cursor first lights up here, so that blinks fall on the chords
QUIET = 142.6        # the cursor comes back here


def pairs(t):
    """number of blinks since the start (fractional)"""
    t = np.asarray(t, float)
    return A * np.log((T - FIRST) / np.maximum(T - t, 1e-6))


def when(n):
    """time of blink number n"""
    return T - (T - FIRST) * np.exp(-np.asarray(n, float) / A)


def rate(t):
    return A / np.maximum(T - np.asarray(t, float), 1e-6)


def lit(t, soft=0.012):
    """is the cursor on? 0..1 with a few milliseconds of softness"""
    if t < FIRST: return 0.0
    if t < T:
        p = float(pairs(t)); f = p - np.floor(p); per = 1.0 / float(rate(t)); s = min(soft, per * 0.2)
        a = f * per; b = (f - 0.5) * per
        return float(np.clip(a / s, 0, 1) * (1 - np.clip(b / s, 0, 1)))
    if t < QUIET: return 0.0
    f = ((t - QUIET) / 2.0) % 1.0; a = f * 2.0; b = (f - 0.5) * 2.0
    return float(np.clip(a / soft, 0, 1) * (1 - np.clip(b / soft, 0, 1)))


def chord(j):
    """The music is one phrase of eight chords. Each time round takes half as long, so it runs out exactly at T."""
    return T - 128.0 * 2.0 ** (-np.asarray(j, float) / 8)


def ss(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def ss5(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def mix(a, b, w):
    return a + (b - a) * w


def _typing():
    """when each letter of the request is typed: bursts and small hesitations, like a person"""
    from corpus import PROMPT
    r = np.random.default_rng(23); t, out = 3.02, []
    for i, c in enumerate(PROMPT):
        out.append(t); nxt = PROMPT[i + 1:i + 2]
        t += float(np.clip(r.lognormal(np.log(0.082), 0.30), 0.045, 0.19)) + (0.045 if c == " " else 0) + (0.16 if PROMPT[:i + 1].endswith("feel ") else 0)
    return np.array(out)


KEYS = _typing()
ENTER = 9.35


def _flashes(speed):
    """when each hidden word shows: slow enough to read at first, one every frame at the end"""
    from corpus import HIDDEN
    t = [T]                                                          # worked out backwards from T
    for _ in HIDDEN: t.append(t[-1] - max(1 / FPS, (T - t[-1]) / speed))
    return np.array(t[::-1])


def _start_at(when, a=20.0, b=90.0):
    for _ in range(50):
        m = 0.5 * (a + b)
        if _flashes(m)[0] > when: b = m
        else: a = m
    return _flashes(m)


FLASHES = _start_at(T - 4.0)
