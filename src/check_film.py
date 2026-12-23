"""Look for trouble in a finished stretch of film: sudden jumps, flashing that could harm people, frozen parts."""
import subprocess, sys
import numpy as np
path, fps, off = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; w, h = 160, 90
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
a = np.frombuffer(p.stdout.read(), "u1").reshape(-1, h, w); L = (a / 255.0) ** 2.2; n = len(a); d = np.abs(np.diff(L, axis=0)).mean((1, 2)); jump = [(round(off + (i + 1) / fps, 2), round(float(d[i]), 3)) for i in np.argsort(d)[-12:][::-1]]
print(n, "frames; biggest changes from one frame to the next:", jump)
# flashing: pairs of opposite brightness swings of 10% or more with the darker one under 80%, over a quarter of the picture (the broadcast rule), more than 3 in a second is unsafe
B = L.reshape(n, h // 10, 10, w // 10, 10).mean((2, 4)); worst = (0, 0)
state = np.zeros(B.shape[1:]); ext = B[0].copy(); hits = np.zeros((n,) + B.shape[1:], bool)
for i in range(1, n):
    up, dn = B[i] - ext, ext - B[i]; f = ((state <= 0) & (up >= .1) & (ext < .8)); g = ((state >= 0) & (dn >= .1) & (B[i] < .8)); hits[i] = f | g; ch = f | g
    ext = np.where(ch, B[i], np.where(state > 0, np.maximum(ext, B[i]), np.where(state < 0, np.minimum(ext, B[i]), ext))); state = np.where(f, 1, np.where(g, -1, state))
k = int(fps); c = np.cumsum(hits.astype(int), 0)
for i in range(k, n):
    cnt = (c[i] - c[i - k]) / 2.0; share = (cnt > 3).mean()
    if share > worst[0]: worst = (float(share), off + i / fps)
print("largest share of the picture flashing more than 3 times a second:", round(worst[0] * 100, 1), "% at", round(worst[1], 2), "s (the safety limit is 25%)")
still = [round(off + i / fps, 1) for i in range(0, n - k, k) if d[i:i + k].max() < 1e-6]; print("seconds where nothing moves at all:", still)
m = a.mean((1, 2)); print("average brightness each 4 s:", " ".join(f"{int(off + i / fps)}:{m[i:i + int(4 * fps)].mean():.0f}" for i in range(0, n, int(4 * fps))))
