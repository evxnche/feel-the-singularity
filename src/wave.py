"""Two thousand years of people as lights on a plain, and the curve that was drawn through them.

One year is one unit forward. Height is population: 20 units for every billion people.
History: McEvedy and Jones (US Census Bureau table) to 1950, United Nations after that.
Curve: von Foerster, Mora and Amiot 1960, N = 1.79e11 / (2026.87 - year) ^ 0.99
"""
import numpy as np
import moderngl

YINF = 2026.87
YEARS = [1, 200, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1650, 1700, 1750, 1800, 1850,
         1900, 1910, 1920, 1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2020, 2027]
MILL = [170, 190, 190, 190, 200, 210, 220, 240, 265, 320, 360, 360, 350, 425, 545, 545, 610, 720, 900, 1200,
        1625, 1750, 1860, 2070, 2300, 2500, 3015, 3695, 4448, 5328, 6172, 7022, 7887, 8369]
K = 0.020
people = lambda y: np.interp(y, YEARS, MILL)
curve = lambda y: 1.79e5 / np.maximum(YINF - np.asarray(y, float), 1e-4) ** 0.99
ground = lambda y: K * people(y)


GAP = 0.40       # the clear strip in front of the line, as an angle
PER = 3.0        # million people carried by one line of lights


def lineages(rng):
    """Lines of light through time. Each new one branches off an older one. When numbers fall, some go dark."""
    born, died, x0, x1, run = [], [], [], [], []
    alive = []
    def add(y, parent=None):
        if parent is None:
            a = b = rng.choice([-1, 1]) * (20 + abs(rng.normal(0, 430)))
        else:
            a = x_at(parent, y)
            step = rng.choice([-1, 1]) * (5 + rng.exponential(34) + (rng.random() < 0.22) * rng.exponential(260))
            b = a + step
            if abs(b) < 17: b = np.sign(a) * (17 + rng.exponential(12))
            if a * b < 0: b = -b
            if abs(b) > 1500: b = a - step
        born.append(y); died.append(9e9); x0.append(a); x1.append(b); run.append(rng.uniform(30, 120) if y < 1700 else rng.uniform(14, 50))
        alive.append(len(born) - 1)
    def x_at(i, y):
        t = min(max((y - born[i]) / run[i], 0.0), 1.0); t = t * t * (3 - 2 * t)
        return x0[i] + (x1[i] - x0[i]) * t
    for _ in range(int(people(1) / PER)):
        add(-200)
    for y in np.arange(5, 1961, 5.0):
        want = int(people(y) / PER)
        while len(alive) < want:
            add(y - rng.uniform(0, 5), alive[rng.integers(len(alive))])
        while len(alive) > want:
            died[alive.pop(rng.integers(len(alive)))] = y
    n60 = len(born)
    y = 1960.0
    while y < 2026.6:                                        # and as many again as the curve asked for
        y += 0.06 * (YINF - y)
        want = min(int(curve(y) / PER), 5200)
        while len(alive) < want:
            add(y - rng.uniform(0, 0.05) * (YINF - y), alive[rng.integers(len(alive))])
            run[-1] = 0.55 * (YINF - born[-1])
    return tuple(np.array(v, float) for v in (born, died, x0, x1, run)) + (n60,)


def build(seed=5):
    rng = np.random.default_rng(seed)
    born, died, x0, x1, run, n60 = lineages(rng)
    P, A, B = [], [], []
    def xs(i, y):
        t = np.clip((y - born[i]) / run[i], 0, 1); t = t * t * (3 - 2 * t)
        return x0[i] + (x1[i] - x0[i]) * t
    # three lights per line per generation: one light for every million people, in every generation
    gap = 25.0 / PER
    for i in range(n60):
        a, b = max(born[i], 1.0), min(died[i], 1960.0)
        if b <= a: continue
        k = np.arange(np.floor(a / gap), np.ceil(b / gap)) + rng.random()
        y = k * gap + rng.normal(0, 1.6, len(k)); y = y[(y >= a) & (y < b)]
        n = len(y)
        if not n: continue
        old = np.clip((y - 1780) / 160.0, 0, 1)
        temp = 1950 + rng.normal(0, 150, n) + old * (900 + rng.normal(0, 260, n)) + (rng.random(n) < 0.18 * old) * rng.uniform(900, 2800, n)
        P.append(np.stack([xs(i, y) + rng.normal(0, 0.5, n), ground(y) + rng.uniform(0, 0.8, n), y], 1))
        A.append(np.stack([temp, np.exp(rng.normal(-0.15, 0.55, n)), rng.random(n), np.zeros(n)], 1))
    hist = sum(len(p) for p in P)
    # after 1960: what really happened, same rule, and what the curve asked for
    live = np.where((died > 1960) & (np.arange(len(born)) < n60))[0]
    for y0 in np.arange(1960, 2026.8, 2.0):
        n = int(people(y0 + 1) * 2 / 25.0); y = rng.uniform(y0, min(y0 + 2, YINF), n)
        P.append(np.stack([x1[live[rng.integers(len(live), size=n)]] + rng.normal(0, 9, n), ground(y) + rng.uniform(0, .8, n), y], 1))
        A.append(np.stack([rng.choice([2700., 3000., 4200., 6000.], n) + rng.normal(0, 200, n), np.exp(rng.normal(-0.15, 0.55, n)), rng.random(n), np.full(n, 3.0)], 1))
    plain = sum(len(p) for p in P)
    # Higher up, the lines leave the wall and close into a tube around the way up. (angle, distance) for each line.
    top = 60000.0
    ends = np.where(died > 1960)[0]
    rank = np.argsort(np.argsort(np.abs(x1[ends]) + rng.normal(0, 60, len(ends)))) / len(ends)
    ang = np.sign(x1[ends]) * (GAP + (np.pi - GAP) * rank ** 0.8) + rng.normal(0, 0.10, len(ends)) * (rank > 0.55)
    rad = 34.0 * (700.0 / 34.0) ** (rng.random(len(ends)) ** 1.15)
    hue = np.exp(rng.normal(0, 0.30, len(ends))); amp = np.exp(rng.normal(-0.55, 1.05, len(ends)))
    for i, th, r, hu, am in zip(ends, ang, rad, hue, amp):
        ya = max(born[i], 1960.0); ha = float(K * curve(ya))
        if ha > top: continue
        hs = [ha + rng.random() * 9]
        while hs[-1] < top: hs.append(hs[-1] + (7.0 + 0.0042 * min(hs[-1], 4000) + 0.02 * max(hs[-1] - 4000, 0)) * rng.uniform(0.75, 1.3))
        h = np.array(hs[:-1]); n = len(h)
        if not n: continue
        y = YINF - (1.79e5 * K / h) ** (1 / 0.99)
        P.append(np.stack([xs(i, y) + rng.normal(0, 0.45, n), h, y], 1))
        warm = np.exp(-(h - 56) / 260.0); heat = 2450 * warm + (4300 + 2600 * np.clip(np.log(h / 300) / 4, 0, 1)) * (1 - warm)
        A.append(np.stack([heat * hu ** (1 - 0.6 * warm) * np.exp(rng.normal(0, .08, n)), np.exp(rng.normal(-0.3, 0.75, n)) * am ** (1 - warm), rng.random(n), np.ones(n)], 1))
        B.append(np.tile([th, r], (n, 1)))
    B.insert(0, np.zeros((plain, 2)))
    # the sky people used to have: scattered stars, and a galaxy made of tens of thousands of faint ones
    v = rng.normal(0, 1, (5200, 3)); v[:, 1] = np.abs(v[:, 1]) + 0.004; v[:, 2] = np.abs(v[:, 2]); I = 0.05 + 1.5 * rng.random(5200) ** 9
    T = rng.uniform(3400, 11000, 5200)
    lon = rng.uniform(-1.5, 1.5, 260000); lat = rng.normal(0, 0.115, 260000) * (1 + 0.5 * np.cos(lon * 1.7))
    w = np.zeros_like(lon); q = np.stack([lon * 6, lat * 9], 1)                     # clouds and dark lanes
    from scipy.ndimage import map_coordinates, gaussian_filter
    for k, amp_ in ((1.0, 1.0), (2.3, .6), (5.1, .4), (11.0, .25)):
        g = gaussian_filter(rng.normal(0, 1, (256, 256)), 1.0, mode="wrap"); g /= g.std()
        w += amp_ * map_coordinates(g, (q * k * 2.2 % 256).T, order=1, mode="wrap")
    lane = np.exp(-((lat - 0.018 * np.sin(lon * 5) - 0.012 * w) / 0.028) ** 2) * (0.5 + 0.5 * np.tanh(w + 0.6))
    keep = rng.random(len(lon)) < np.clip(0.34 + 0.30 * w, 0.02, 1) * (1 - 0.86 * lane)
    lon, lat = lon[keep][:90000], lat[keep][:90000]
    e1, tilt = np.array([0, 0, 1.0]), np.radians(63)                                # rises to the left of the line, leans across the sky
    d1 = np.array([np.cos(tilt) * 0.86, np.sin(tilt), 0.0]); d1 /= np.linalg.norm(d1)
    c0 = np.array([-0.42, 0.10, 0.90]); c0 /= np.linalg.norm(c0); d1 -= c0 * (d1 @ c0); d1 /= np.linalg.norm(d1); d2 = np.cross(c0, d1)
    m = (np.cos(lat) * np.cos(lon))[:, None] * c0 + (np.cos(lat) * np.sin(lon))[:, None] * d1 + np.sin(lat)[:, None] * d2
    m = m[m[:, 1] > 0.004]; nm = len(m)
    v = np.concatenate([v / np.linalg.norm(v, axis=1)[:, None], m]); I = np.concatenate([I, 0.020 + 0.085 * rng.random(nm) ** 5]); T = np.concatenate([T, rng.normal(5600, 1100, nm)])
    ns = len(v); P.append(v * 1000.0); A.append(np.stack([T, I, rng.random(ns), np.full(ns, 2.0)], 1)); B.append(np.zeros((ns, 2)))
    return np.concatenate([np.concatenate(P), np.concatenate(A), np.concatenate(B)], 1).astype("f4"), hist


def view(p, target, up=(0, 1, 0), roll=0.0):
    """camera matrix for x right, y up, z = year going away from us"""
    p, target = np.asarray(p, float), np.asarray(target, float)
    f = target - p; f /= np.linalg.norm(f)
    r = np.cross(up, f); r /= np.linalg.norm(r)              # left-handed world, so the order is swapped
    u = np.cross(f, r)
    c, s = np.cos(roll), np.sin(roll)
    r, u = c * r + s * u, c * u - s * r
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = r, u, -f
    m[:3, 3] = -m[:3, :3] @ p
    return m


class Wave:
    def __init__(s, E):
        s.E = E
        s.prog = E.program("lights.vert", "lights.frag")
        D, s.hist = build(); s.data = D
        s.n = len(D)
        vb = E.ctx.buffer(D.tobytes())
        s.vao = E.ctx.vertex_array(s.prog, [(vb, "3f 4f 2f /i", "i_p", "i_a", "i_b")])
        s.beam = E.ctx.program(vertex_shader="""#version 430
            uniform mat4 uV0, uV1; uniform float uFocal, uMid; uniform vec2 uRes, uJit; uniform vec4 uBox; // y0, y1, half width, year
            out vec2 v;
            void main(){ vec2 c = vec2((gl_VertexID & 1) * 2 - 1, gl_VertexID >> 1); v = c;
              vec3 P = vec3(c.x * uBox.z, mix(uBox.x, uBox.y, c.y), uBox.w);
              vec4 q = mix(uV0 * vec4(P, 1.0), uV1 * vec4(P, 1.0), uMid);
              gl_Position = vec4(q.xy * uFocal / (uRes * 0.5) + uJit / (uRes * 0.5) * -q.z, 0.0, -q.z); }""",
            fragment_shader="""#version 430
            in vec2 v; out vec4 o; uniform vec3 uCol; uniform float uTopFade;
            void main(){ o = vec4(uCol * mix(1.0, 1.0 - v.y * v.y, uTopFade), 0.0); }""")
        s.beam_vao = E.ctx.vertex_array(s.beam, [])

    def gather(s, v0, v1, fov, passes=6, year=0., time=0., beam=1.0, beam_top=None, beam_base=None, beam_fade=0.0, threads=0.0, **kw):
        E, ctx = s.E, s.E.ctx
        from engine import halton
        f = 0.5 * E.h / np.tan(np.radians(fov / 2))
        q = dict(uAhead=950., uWall=0., uFall=0., uKnee=56., uGain=3.6, uFocus=260., uAper=0.0, uStars=1.0, uHazeD=1500., uPool=0., uMinSig=0.62, uSnow=0., uWallGain=1.0, uTube=0.0)
        q.update(kw); pool = q.pop("uPool")
        m = lambda a: tuple(np.asarray(a, "f4").T.reshape(-1))
        E.set(s.prog, uV0=m(v0), uV1=m(v1), uFocal=f, uRes=(float(E.w), float(E.h)), uYear=year, uTime=time, **q)
        E.acc_fbo.use(); ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        base = 56.0 if beam_base is None else beam_base
        for i in range(passes):
            j = (halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5)
            E.set(s.prog, uJit=j, uPool=0.0)
            s.vao.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=s.n)
            if pool > 0 and i % 2 == 0:
                E.set(s.prog, uPool=pool * 2)
                s.vao.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=s.hist)
            if beam > 0:
                E.set(s.beam, uV0=m(v0), uV1=m(v1), uFocal=f, uRes=(float(E.w), float(E.h)), uJit=j, uMid=(i + 0.5) / passes,
                      uBox=(base, base + 87.5 if beam_top is None else beam_top, 2.6, YINF), uCol=(beam * 1.0, beam * 1.02, beam * 1.08), uTopFade=beam_fade)
                s.beam_vao.render(moderngl.TRIANGLE_STRIP, vertices=4)
            if threads > 0: s.talk(m(v0), m(v1), f, j, (i + 0.5) / passes, time, threads)
        ctx.disable(moderngl.BLEND); ctx.finish()
        E.n += passes

    def talk(s, v0, v1, f, j, mid, time, amount):
        """arcs of light from person to person, with something travelling along each"""
        E = s.E
        if not hasattr(s, "arcs"):
            rng = np.random.default_rng(8); D = s.data; near = np.where((D[:, 6] > 2.5) | ((D[:, 6] < 0.5) & (D[:, 2] > 1905)))[0]
            P = D[near][:, :3]; n = 5200; a = rng.integers(len(P), size=n); reach = 5 + rng.exponential(24, n) + (rng.random(n) < 0.10) * rng.exponential(170, n)
            want = P[a] + np.stack([rng.normal(0, 1, n) * reach, np.zeros(n), rng.normal(0, .35, n) * reach], 1); want[:, 2] = np.clip(want[:, 2], 1906, YINF - .2)
            from scipy.spatial import cKDTree
            b = cKDTree(P * [1, 0, 1]).query(want * [1, 0, 1])[1]; ok = a != b; A, B = P[a[ok]], P[b[ok]]
            R = np.stack([rng.random(len(A)), rng.random(len(A))], 1); s.narc = len(A)
            s.arcprog = E.program("arcs.vert", "arcs.frag"); s.arcs = E.ctx.vertex_array(s.arcprog, [(E.ctx.buffer(np.concatenate([A, B, R], 1).astype("f4").tobytes()), "3f 3f 2f /i", "i_a", "i_b", "i_r")])
        E.set(s.arcprog, uV0=v0, uV1=v1, uFocal=f, uRes=(float(E.w), float(E.h)), uJit=j, uMid=mid, uTime=time, uAmt=amount)
        s.arcs.render(moderngl.TRIANGLE_STRIP, vertices=50, instances=s.narc)
