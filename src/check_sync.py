"""Does the sound land on the picture? Compares the two at moments where both change at once.

    python check_sync.py film.mp4
"""
import subprocess, sys
import numpy as np
from clock import *

F = sys.argv[1]; SR = 48000
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", F], capture_output=True, text=True, check=True).stdout.strip().strip(",").split("/")
FPS = float(r[0]) / float(r[1])
run = lambda *a: subprocess.run(["ffmpeg", "-loglevel", "error", *a, "-"], capture_output=True, check=True).stdout


def sound(t, span=0.12):
    """when the sound starts to rise fastest near t"""
    a = np.frombuffer(run("-ss", f"{max(t - 0.5, 0):.4f}", "-i", F, "-t", "1.0", "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le"), "f4")
    e = np.convolve(np.diff(a, prepend=a[:1]) ** 2, np.ones(96) / 96, "same"); d = np.log(e[96:] + 1e-8) - np.log(e[:-96] + 1e-8)
    x = np.arange(len(d)) / SR + 48 / SR - min(0.5, t); k = np.abs(x) < span; return t + x[k][int(np.argmax(d[k]))]


def picture(t, box, span=0.25):
    """the frame where a part of the picture changes most near t"""
    w, h, x, y = box; t0 = max(round((t - 0.5) * FPS), 0) / FPS; n = int(round((t + 0.5 - t0) * FPS))
    b = np.frombuffer(run("-ss", f"{max(t0 - 0.004, 0):.4f}", "-i", F, "-frames:v", str(n), "-an", "-vf", f"scale=960:540,crop={w}:{h}:{x}:{y},format=gray", "-f", "rawvideo"), "u1").reshape(-1, h * w).astype("f4").mean(1)
    d = np.abs(np.diff(b)); T0 = t0 + (np.arange(len(d)) + 1) / FPS; k = np.abs(T0 - t) < span; return T0[k][int(np.argmax(d[k]))]


CURSOR = (12, 36, 474, 252); ALL = (960, 540, 0, 0)
for name, t, box in (("cursor comes on, first tick", FIRST, CURSOR), ("second tick", float(when(1)), CURSOR), ("bedroom light goes off", 58.0, ALL), ("cursor comes back", QUIET, CURSOR), ("cursor, one blink later", QUIET + 2, CURSOR)):
    p, s = picture(t, box), sound(t); print(f"{name:30s} planned {t:8.3f}   picture {p:8.3f}   sound {s:8.3f}   sound is {1000 * (s - p):+6.1f} ms from the picture")
a = np.frombuffer(run("-ss", str(T - 0.5), "-i", F, "-t", "1.0", "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le"), "f4").reshape(-1, 2)
loud = np.nonzero(np.abs(a).max(1) > 0.01)[0]; print(f"loudest passage ends at {T - 0.5 + loud[-1] / SR:.4f}, planned {T:.4f}; after that the largest sample is {np.abs(a[int(0.55 * SR):]).max():.5f}")
v = np.frombuffer(run("-ss", f"{T - 0.1 - 0.004:.4f}", "-i", F, "-frames:v", "12", "-an", "-vf", "scale=160:90,format=gray", "-f", "rawvideo"), "u1").reshape(-1, 90 * 160).mean(1); print("picture brightness around it, frame by frame:", " ".join(f"{x:.0f}" for x in v))
