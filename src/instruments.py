"""Recorded instruments (VSCO 2 Community Edition, public domain). Finds the true pitch of every recording, then plays them at any pitch."""
import json, os, re, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import soundfile as sf
from numba import njit

ROOT = os.environ.get("FILM_SAMPLES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "samples", "vsco"))
SR = 48000
FOLD = {"bass": "Strings/Solo Contrabass/SusVib", "cello": "Strings/Cello Section/susvib", "viola": "Strings/Viola Section/susvib", "violin": "Strings/Violin Section/susVib",
        "horn": "Brass/F Horn/sus", "tuba": "Brass/Tuba/sus", "organ": "Keys/Organ/Quiet", "harp": "Strings/Harp", "piano": "Keys/Upright Piano", "timp": "Percussion/Timpani",
        "drum": "VSCO 1 Percussion/drums/bass", "gong": "VSCO 1 Percussion/varMetal/Gong"}
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def f0(x, sr, lo=24.0, hi=2400.0):
    """pitch by the YIN method, and how sure it is (0 is certain)"""
    n = min(len(x), int(sr * 0.75)); x = x[:n].astype("f8") - x[:n].mean(); W = n // 2; F = 1 << int(np.ceil(np.log2(2 * n)))
    a = np.fft.rfft(x, F); b = np.fft.rfft(x[:W][::-1], F); r = np.fft.irfft(a * b, F)[W - 1:W - 1 + W]
    c = np.concatenate([[0], np.cumsum(x * x)]); e = c[W:W + W] - c[:W]; d = e[0] + e - 2 * r; d[0] = 0
    m = d * np.arange(W) / np.maximum(np.cumsum(d), 1e-12); m[0] = 1; t0, t1 = int(sr / hi), min(int(sr / lo), W - 2)
    k = np.where(m[t0:t1] < 0.12)[0]
    if len(k): i = t0 + k[0]; 
    else: i = t0 + int(np.argmin(m[t0:t1]))
    while i + 1 < t1 and m[i + 1] < m[i]: i += 1
    p, q, s = m[i - 1], m[i], m[i + 1]; g = 0.5 * (p - s) / (p - 2 * q + s) if p - 2 * q + s else 0
    return sr / (i + g), float(m[i])


def look(path):
    x, sr = sf.read(path, dtype="float32", always_2d=True); m = x.mean(1); h = 256; e = np.sqrt(np.convolve(m * m, np.ones(h) / h, "same") + 1e-14); pk = e.max(); on = int(np.argmax(e > pk * 0.03))
    s = m[on + int(sr * .35): on + int(sr * 1.3)]; s = s if len(s) > sr * .3 else m[on:on + int(sr * .8)]; f, c = f0(s, sr); body = m[on + int(sr * .3): on + int(sr * 2.0)]; 
    return dict(f=f, sure=c, on=on, n=len(m), sr=sr, peak=float(np.abs(x).max()), rms=float(np.sqrt((body ** 2).mean())) if len(body) else float(e.mean()))


def index():
    dst = os.path.join(ROOT, "..", "pitch.json")
    if os.path.exists(dst): return json.load(open(dst))
    jobs = [(k, d, f) for k, d in FOLD.items() for f in sorted(os.listdir(os.path.join(ROOT, d))) if f.lower().endswith(".wav")]
    with ThreadPoolExecutor(6) as ex: R = list(ex.map(lambda j: look(os.path.join(ROOT, j[1], j[2])), jobs))
    out = {}
    for (k, d, f), r in zip(jobs, R):
        r["file"] = d + "/" + f; r["midi"] = 69 + 12 * np.log2(r["f"] / 440.0); g = re.search(r"_([A-G]#?)(-?\d)_", f)
        if g:                                                    # trust the letter in the name, take the octave from the sound
            pc = NOTE[g.group(1)]; near = round((r["midi"] - pc) / 12) * 12 + pc; r["named"] = near; r["cents"] = float(100 * (r["midi"] - near))
        v = re.search(r"_v(\d)|dyn(\d)|_(pp|p|mp|mf|f|ff)[_.]", f); r["layer"] = next((x for x in v.groups() if x), "") if v else ""
        out.setdefault(k, []).append(r)
    json.dump(out, open(dst, "w")); return out


if __name__ == "__main__":
    I = index()
    for k, L in I.items():
        bad = [(os.path.basename(r["file"]), round(r["midi"], 2), round(r.get("cents", 0)), round(r["sure"], 2)) for r in L if abs(r.get("cents", 0)) > 40 or r["sure"] > .25]
        ms = [r["midi"] for r in L]; print(f"{k:7s} {len(L):3d} recordings, notes {min(ms):.1f} to {max(ms):.1f}, layers {sorted(set(r['layer'] for r in L))}, doubtful {len(bad)}: {bad[:6]}")
