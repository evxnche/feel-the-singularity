"""Small off-screen renderer: average many jittered passes, add glow and film response, write frames."""
import json, os, subprocess, sys
import numpy as np
import moderngl

HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = os.environ.get("FILM_ATLAS", os.path.join(HERE, "..", "atlas"))


def halton(i, b):
    f, r = 1.0, 0.0
    while i > 0:
        f /= b
        r += f * (i % b)
        i //= b
    return r


class Engine:
    def __init__(self, w=1920, h=1080):
        kw = {"require": 430}
        if sys.platform.startswith("linux"):
            kw["backend"] = "egl"
        self.ctx = ctx = moderngl.create_standalone_context(**kw)
        self.w, self.h, self.scale = w, h, h / 1080.0
        self.vbo = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.box = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.sizes = {}
        self.hdr = ctx.texture((w, h), 4, dtype="f2")
        self.hdr.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.hdr.repeat_x = self.hdr.repeat_y = False
        self.hdr_fbo = ctx.framebuffer([self.hdr])
        self.out = ctx.texture((w, h), 4, dtype="f1")
        self.out_fbo = ctx.framebuffer([self.out])
        self.progs, self.vaos = {}, {}
        self.down, self.up = [], []
        a, b = w, h
        for _ in range(8):
            a, b = max(a // 2, 2), max(b // 2, 2)
            pair = []
            for _ in range(2):
                t = ctx.texture((a, b), 4, dtype="f2")
                t.filter = (moderngl.LINEAR, moderngl.LINEAR)
                t.repeat_x = t.repeat_y = False
                pair.append((t, ctx.framebuffer([t])))
            self.down.append(pair[0]); self.up.append(pair[1])
        self.p_down = self.program("quad.vert", "down.frag")
        self.p_up = self.program("quad.vert", "up.frag")
        self.p_fin = self.program("quad.vert", "finish.frag")
        self.p_blit = self.program("blit.vert", "blit.frag")
        self.p_copy = self.program("quad.vert", None, """#version 430
            in vec2 v_uv; out vec4 o; uniform sampler2D uTex; uniform float uK;
            void main(){ o = vec4(texelFetch(uTex, ivec2(gl_FragCoord.xy), 0).rgb * uK, 1.0); }""")
        self.p_grow = self.program("quad.vert", None, """#version 430
            in vec2 v_uv; out vec4 o; uniform sampler2D uTex; uniform float uK;
            void main(){ vec2 uv = v_uv * 0.5 + 0.5, n = vec2(textureSize(uTex, 0)), p = uv * n - 0.5, f = fract(p); p = floor(p) + 0.5;
              vec2 a = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0, b = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0, d = f * f * f / 6.0, c = 1.0 - a - b - d;
              vec2 s0 = a + b, s1 = c + d, t0 = (p - 1.0 + b / s0) / n, t1 = (p + 1.0 + d / s1) / n;
              vec3 soft = (textureLod(uTex, vec2(t0.x, t0.y), 0.0).rgb * s0.x + textureLod(uTex, vec2(t1.x, t0.y), 0.0).rgb * s1.x) * s0.y
                        + (textureLod(uTex, vec2(t0.x, t1.y), 0.0).rgb * s0.x + textureLod(uTex, vec2(t1.x, t1.y), 0.0).rgb * s1.x) * s1.y;
              vec3 near = textureLod(uTex, uv, 0.0).rgb; o = vec4(mix(soft, near, 0.5) * uK, 1.0); }""")
        self.n = 0; self.clear()

    # ------------------------------------------------------------ programs
    def program(self, vert, frag, src=None):
        key = (vert, frag, src)
        if key not in self.progs:
            rd = lambda f: open(os.path.join(HERE, "shaders", f), encoding="utf-8").read()
            self.progs[key] = self.ctx.program(vertex_shader=rd(vert), fragment_shader=src or rd(frag))
        return self.progs[key]

    def full(self, prog, target):
        target.use()
        if prog not in self.vaos:
            self.vaos[prog] = self.ctx.vertex_array(prog, [(self.vbo, "2f", "in_p")])
        self.vaos[prog].render(moderngl.TRIANGLES)

    @staticmethod
    def set(prog, **kw):
        for k, v in kw.items():
            if k in prog:
                if isinstance(v, np.ndarray):
                    v = tuple(float(x) for x in v.reshape(-1))
                prog[k].value = v

    # ------------------------------------------------------------ gathering light
    def clear(self, height=None):
        """start a new picture. A height below the film's own makes a slow, soft scene cheaper; resolve() enlarges it again"""
        h = min(height or self.h, self.h)
        if h not in self.sizes:
            w = int(round(self.w * h / self.h / 2)) * 2; t = self.ctx.texture((w, h), 4, dtype="f4")
            t.filter = (moderngl.LINEAR, moderngl.LINEAR); t.repeat_x = t.repeat_y = False
            self.sizes[h] = (t, self.ctx.framebuffer([t]), w)
        self.acc, self.acc_fbo, self.aw = self.sizes[h]; self.ah = h
        self.acc_fbo.use(); self.ctx.clear(0, 0, 0, 0); self.n = 0

    def gather(self, prog, spp, seed=0, weight=1.0, flush=8, **per):
        """Add spp jittered passes of a full-screen program."""
        ctx = self.ctx
        ctx.enable(moderngl.BLEND); ctx.blend_func = (moderngl.ONE, moderngl.ONE)
        for i in range(spp):
            self.set(prog, uJit=(halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5),
                     uSeed=(i * 0.61803398875 + seed * 0.754877) % 1.0, uRes=(float(self.aw), float(self.ah)))
            if "uPass" in prog:
                prog["uPass"].value = i + seed * 4096
            self.full(prog, self.acc_fbo)
            if i % flush == flush - 1:
                ctx.finish()
        ctx.disable(moderngl.BLEND)
        self.n += spp

    def resolve(self, gain=1.0):
        p = self.p_copy if self.ah == self.h else self.p_grow
        self.acc.use(0); self.set(p, uTex=0, uK=gain / max(self.n, 1)); self.full(p, self.hdr_fbo)

    def measure(self):
        """brightness of the picture before exposure: mean and a few percentiles"""
        src = self.hdr
        for i in range(5):
            src.use(0); self.set(self.p_down, uTex=0, uFirst=int(i == 0)); self.full(self.p_down, self.down[i][1]); src = self.down[i][0]
        a = np.frombuffer(self.down[4][1].read(components=4, dtype="f2"), "f2").reshape(-1, 4).astype("f8")
        y = np.nan_to_num(a[:, 0] * .2126 + a[:, 1] * .7152 + a[:, 2] * .0722); return [float(y.mean())] + [float(v) for v in np.percentile(y, [50, 80, 95, 99])]

    def black(self):
        self.hdr_fbo.use(); self.ctx.clear(0, 0, 0, 1)

    # ------------------------------------------------------------ flat drawing on top
    def rect(self, x, y, w, h, col):
        p = self.p_blit
        self.set(p, uDst=(x, y, w, h), uSrc=(0., 0., 1., 1.), uCol=tuple(col), uSolid=1, uSoft=0.0)
        self._add(p)

    def sprite(self, tex, dst, src, col, soft=0.0):
        tex.use(0)
        self.set(self.p_blit, uTex=0, uDst=dst, uSrc=src, uCol=tuple(col), uSolid=0, uSoft=soft)
        self._add(self.p_blit)

    def shade(self, x, y, w, h, amount):
        """darken a soft oval, so writing can be read on top of it"""
        if amount <= 0: return
        p = self.program("blit.vert", None, """#version 430
            in vec2 v_t; in vec2 v_q; out vec4 o; uniform float uAmt;
            void main(){ vec2 q = v_q * 2.0 - 1.0; float d = pow(pow(abs(q.x), 3.0) + pow(abs(q.y), 3.0), 1.0 / 3.0);
              o = vec4(vec3(uAmt * (1.0 - smoothstep(0.25, 1.0, d))), 0.0); }""")
        self.set(p, uDst=(x - w / 2, y - h / 2, w, h), uSrc=(0., 0., 1., 1.), uAmt=float(amount))
        self._add(p, (moderngl.ZERO, moderngl.ONE_MINUS_SRC_COLOR))

    def _add(self, prog, func=(moderngl.ONE, moderngl.ONE)):
        ctx = self.ctx
        self.hdr_fbo.use()
        ctx.enable(moderngl.BLEND); ctx.blend_func = func
        if ("box", prog) not in self.vaos:
            self.vaos[("box", prog)] = ctx.vertex_array(prog, [(self.box, "2f", "in_p")])
        self.vaos[("box", prog)].render(moderngl.TRIANGLE_STRIP)
        ctx.disable(moderngl.BLEND)

    # ------------------------------------------------------------ finishing
    def finish(self, exposure=1.0, bloom=0.10, grain=0.012, vig=0.35, seed=0, tint=(1., 1., 1.), fade=1.0, spread=0.62):
        src = self.hdr
        for i, (t, fb) in enumerate(self.down):
            src.use(0); self.set(self.p_down, uTex=0, uFirst=int(i == 0)); self.full(self.p_down, fb); src = t
        low = self.down[-1][0]
        for i in range(len(self.down) - 2, -1, -1):
            low.use(0); self.down[i][0].use(1)
            self.set(self.p_up, uLow=0, uHigh=1, uMix=spread)
            self.full(self.p_up, self.up[i][1]); low = self.up[i][0]
        self.hdr.use(0); low.use(1)
        self.set(self.p_fin, uTex=0, uBloom=1, uRes=(float(self.w), float(self.h)), uExposure=exposure, uBloomAmt=bloom,
                 uGrain=grain, uSeed=float(seed), uVig=vig, uScale=self.scale, uTint=tuple(tint), uFade=fade)
        self.full(self.p_fin, self.out_fbo)

    def image(self):
        d = np.frombuffer(self.out_fbo.read(components=3, dtype="f1", alignment=1), "u1").reshape(self.h, self.w, 3)
        return d[::-1]

    def texture_np(self, a, mips=True, aniso=16.0, dtype="f1", nearest=False):
        a = np.ascontiguousarray(a)
        comp = 1 if a.ndim == 2 else a.shape[2]
        t = self.ctx.texture((a.shape[1], a.shape[0]), comp, a.tobytes(), alignment=1, dtype=dtype)
        if nearest:
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        elif mips:
            t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = aniso
        else:
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        return t


class Writer:
    """Near-lossless intermediate file."""
    def __init__(self, path, w, h, fps=60, crf=6, enc=None):
        enc = enc or ["-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv444p"]
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
               "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-color_range", "tv", *enc, path]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def add(self, img):
        self.p.stdin.write(img.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg failed")
