"""A duvet over someone lying in bed, as a height map: a sheet stretched over legs and feet, then quilted and creased."""
import os
import numpy as np
from scipy.ndimage import gaussian_filter, zoom, map_coordinates
from engine import ATLAS

X0, X1, Z0, Z1 = -0.95, 0.95, 1.75, 4.45           # metres covered by the map
W, H = 608, 864
BONES = [                                          # legs, feet, body: ends and radius
    (-0.11, 0.60, 3.70, -0.16, 0.70, 3.06, 0.095), (-0.16, 0.70, 3.06, -0.18, 0.60, 2.55, 0.070), (-0.18, 0.61, 2.53, -0.235, 0.715, 2.47, 0.066),
    (0.11, 0.60, 3.70, 0.14, 0.61, 3.10, 0.095), (0.14, 0.61, 3.10, 0.12, 0.60, 2.52, 0.066), (0.12, 0.61, 2.50, 0.180, 0.735, 2.43, 0.066),
    (0.0, 0.62, 3.75, 0.0, 0.66, 4.4, 0.17)]


def height():
    f = os.path.join(ATLAS, "blanket.npy")
    if os.path.exists(f): return np.load(f)
    rng = np.random.default_rng(4)
    x, z = np.meshgrid(np.linspace(X0, X1, W), np.linspace(Z0, Z1, H)); cell = (X1 - X0) / W
    ex = np.maximum(np.abs(x) - 0.50, 0); ez = np.maximum(2.17 - z, 0); e = np.hypot(ex, ez)
    ob = 0.55 - 0.05 * (1 - np.sqrt(np.clip(1 - (e / 0.05) ** 2, 0, 1))); ob[e > 0.05] = -0.5
    for ax, ay, az, bx, by, bz, R in BONES:
        ux, uz = bx - ax, bz - az; t = np.clip(((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz), 0, 1)
        d2 = (x - ax - ux * t) ** 2 + (z - az - uz * t) ** 2; r = R + 0.02
        ob = np.maximum(ob, np.where(d2 < r * r, ay + (by - ay) * t + np.sqrt(np.maximum(r * r - d2, 0)), -0.5))
    edge = 0.30 + 0.03 * np.sin(9 * x + 2) + 0.02 * np.sin(23 * z)                    # the cover hangs over the sides
    u = None
    for k in (16, 8, 4, 2, 1):                                                        # coarse to fine
        o = ob[::k, ::k]; low = edge[::k, ::k]
        u = np.maximum(o, low) if u is None else zoom(u, (o.shape[0] / u.shape[0], o.shape[1] / u.shape[1]), order=1)[:o.shape[0], :o.shape[1]]
        side = (np.abs(x[::k, ::k]) > 0.74) | (z[::k, ::k] < 1.95)
        for _ in range({16: 400, 8: 300, 4: 220, 2: 120, 1: 60}[k]):
            v = 0.25 * (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1))
            sag = 0.10 * (k * cell) ** 2                                              # its own weight
            u = np.where(side, low, np.maximum(v - sag, o)); u[-1] = u[-2]
    u = gaussian_filter(u, 5.0)
    # stitched squares, puffed up between the seams
    warp = [gaussian_filter(rng.normal(0, 1, (H, W)), 60) * 60 * 0.012 for _ in range(2)]
    qx, qz = (x + warp[0]) / 0.215 + 0.43, (z + warp[1]) / 0.215
    puff = (np.abs(np.sin(np.pi * qx)) * np.abs(np.sin(np.pi * qz))) ** 0.6
    # creases: long soft ridges, mostly across the body, pulled towards the feet
    def ridge(sx, sz, s, ang):
        c, d = np.cos(ang), np.sin(ang); a, b = (x * c + z * d) * sx, (-x * d + z * c) * sz
        g = gaussian_filter(rng.normal(0, 1, (512, 512)), s, mode="wrap"); g /= g.std()
        n = map_coordinates(g, [a * 40 + 60, b * 40 + 60], order=3, mode="wrap"); return np.exp(-np.abs(n) * 2.2)
    fold = 0.55 * ridge(1.0, 3.2, 3.0, 0.25) + 0.45 * ridge(1.3, 4.0, 3.0, -0.55) + 0.35 * ridge(3.6, 1.1, 3.0, 0.1)
    press = np.clip((u - 0.62) / 0.12, 0, 1)                                          # tight over knees and feet
    u = u + 0.026 * gaussian_filter(puff, 3.0) * (1 - 0.45 * press) + 0.020 * gaussian_filter(fold, 2.5) * (1 - 0.5 * press)
    u = gaussian_filter(u, 1.2); u[(np.abs(x) > 0.80) | (z < 1.90)] = -1.0
    u = u.astype("f4"); np.save(f, u); return u


if __name__ == "__main__":
    import time
    t = time.time(); h = height(); print("blanket", h.shape, round(float(h.max()), 3), round(time.time() - t, 1), "s")
