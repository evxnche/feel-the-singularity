"""Look at the sound, since it was made without being heard: pitch over time, loudness over time, anything odd."""
import sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy.signal import butter, sosfilt
from clock import T, chord

x, sr = sf.read(sys.argv[1], dtype="float32"); n = len(x); dur = n / sr; a, b = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (0, dur)
m = x.mean(1); H = int(sr * (b - a) / 1900); W = 8192; win = np.hanning(W); F = np.fft.rfftfreq(W, 1 / sr); fb = np.geomspace(28, 19000, 420); idx = np.searchsorted(F, fb); S = np.zeros((420, 1900), "f4")
for i in range(1900):
    c = int(a * sr) + i * H; s = m[max(c - W // 2, 0):c + W // 2]; s = np.pad(s, (0, W - len(s))) if len(s) < W else s; P = np.abs(np.fft.rfft(s * win)) ** 2
    for k in range(419): S[k, i] = P[idx[k]:max(idx[k + 1], idx[k] + 1)].max()
S = 10 * np.log10(S + 1e-9)
k1 = butter(2, 1500, "highpass", fs=sr, output="sos"); y = x + .58 * sosfilt(k1, x, axis=0); y = sosfilt(butter(2, 38, "highpass", fs=sr, output="sos"), y, axis=0); e = (y ** 2).sum(1); w = int(.4 * sr); c = np.concatenate([[0], np.cumsum(e.astype("f8"))])
tt = np.arange(0, dur - .4, .1); L = np.array([-0.691 + 10 * np.log10((c[int(t * sr) + w] - c[int(t * sr)]) / w + 1e-12) for t in tt])
fig, ax = plt.subplots(2, 1, figsize=(19.2, 10.8), dpi=100, gridspec_kw=dict(height_ratios=[3, 1], hspace=.08))
ax[0].imshow(S, origin="lower", aspect="auto", extent=(a, b, 0, 420), cmap="magma", vmin=S.max() - 85, vmax=S.max()); tk = [30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]; ax[0].set_yticks([np.interp(np.log(f), np.log(fb), np.arange(420)) for f in tk]); ax[0].set_yticklabels(tk)
for j in range(0, 60):
    t = float(chord(j)); 
    if a <= t <= b: ax[0].axvline(t, color="w", lw=.5, alpha=.35 if j % 8 else .9)
ax[1].plot(tt, L, "k", lw=1); ax[1].set_xlim(a, b); ax[1].set_ylim(-70, 0); ax[1].grid(alpha=.4); ax[1].set_ylabel("loudness"); ax[1].set_xticks(np.arange(np.ceil(a / 5) * 5, b, 5 if b - a > 40 else 1)); plt.savefig(sys.argv[2], bbox_inches="tight", pad_inches=.1)
print("loudness every 4 s:", " ".join(f"{int(t)}:{np.median(L[(tt >= t) & (tt < t + 4)]):.0f}" for t in range(0, int(dur), 4)))
d = np.abs(np.diff(x, axis=0)).max(1); j = np.argsort(d)[-8:]; print("sharpest jumps at", sorted({round(q / sr, 2) for q in j}), "largest", round(float(d.max()), 3)); z = np.abs(x[int(140.0 * sr):int(142.4 * sr)]).max(); print("silence after T, peak sample:", z, "| left/right balance dB", round(20 * np.log10(np.sqrt((x[:, 0] ** 2).mean()) / np.sqrt((x[:, 1] ** 2).mean())), 2))
