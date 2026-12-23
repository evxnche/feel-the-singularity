"""Turns corpus.py into textures.

atlas.png   8192 x 8192, 128 rows of 64 px. Long strips of writing, newest first.
page.png    8192 x 8192, 64 rows of 128 px. The close-up page around the prompt.
page.json   where every letter sits, so it can be typed on at the right moment.
lines/*.png the narrator's lines, 4x size.

Red channel is people, green channel is the machine. Needs Chrome for the shaping of
Arabic, Devanagari and so on.
"""
import html, json, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
import corpus as C

FONTS = os.environ.get("FILM_FONTS", "../fonts")
OUT = os.environ.get("FILM_ATLAS", "../atlas")
CHROME = os.environ.get("FILM_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")

FACES = {
    "geist": "Geist.ttf", "news": "Newsreader.ttf", "cun": "NotoSansCuneiform.ttf",
    "hie": "NotoSansEgyptianHieroglyphs.ttf", "gar": "EBGaramond.ttf", "san": "NotoSerifDevanagari.ttf",
    "zho": "NotoSerifSC.ttf", "jpn": "NotoSerifJP.ttf", "kor": "NotoSerifKR.ttf", "ara": "NotoNaskhArabic.ttf",
    "heb": "NotoSerifHebrew.ttf", "ben": "NotoSerifBengali.ttf", "tam": "NotoSerifTamil.ttf",
    "tha": "NotoSerifThai.ttf", "blk": "UnifrakturMaguntia.ttf", "old": "OldStandard.ttf",
    "tel": "SpecialElite.ttf", "cour": "CourierPrime.ttf", "vt": "VT323.ttf", "plexm": "IBMPlexMono-Light.ttf",
}
FALLBACK = "ara,heb,san,ben,tam,tha,jpn,zho,kor,'Segoe UI',sans-serif"
KIND = {  # font stack, size factor
    "cun": ("cun", .95), "hie": ("hie", 1.0), "grc": ("gar", 1.05), "lat": ("gar", 1.05), "san": ("san", .9),
    "zho": ("zho", .88), "jpn": ("jpn", .88), "kor": ("kor", .88), "ara": ("ara", .95), "blk": ("blk", 1.05),
    "old": ("old", 1.0), "tel": ("tel", .86), "vt": ("vt", 1.12), "mono": ("cour", .92), "web": ("Arial", .88),
}


def faces():
    f = os.path.abspath(FONTS).replace("\\", "/")
    out = []
    for name, file in FACES.items():
        weight = "font-weight:100 900;" if file in ("Geist.ttf", "Newsreader.ttf") else ""
        out.append(f"@font-face{{font-family:{name};src:url('file:///{f}/{file}');{weight}}}")
    return "\n".join(out)


def chrome(page, w, h, shot=None, transparent=False):
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(os.path.abspath(OUT), f"_page_{os.getpid()}.html")
    with open(src, "w", encoding="utf-8") as fh:
        fh.write(page)
    prof = os.path.join(tempfile.gettempdir(), f"film-chrome-{os.getpid()}")
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--disable-lcd-text", "--hide-scrollbars",
           "--allow-file-access-from-files", f"--user-data-dir={prof}", f"--window-size={w},{h}",
           "--force-device-scale-factor=1", "--virtual-time-budget=8000", "--force-color-profile=srgb"]
    cmd.append(f"--screenshot={os.path.abspath(shot)}" if shot else "--dump-dom")
    cmd.append("file:///" + src.replace("\\", "/"))
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=110)
    finally:                                                 # leave nothing behind
        shutil.rmtree(prof, ignore_errors=True); os.remove(src)
    return r.stdout.decode("utf-8", "replace")


def picture(page, w, h, dst, boxes):
    """Chrome sometimes takes the picture before the last lines are in. Every box (x0, x1, y0, y1) holds
    writing, so look in each one and take the picture again if any is empty."""
    for _ in range(8):
        chrome(page, w, h, dst)
        im = np.asarray(Image.open(dst).convert("RGB")).max(2)
        inside = [(max(int(x0), 0), min(int(x1), w), max(int(y0), 0), min(int(y1), h)) for x0, x1, y0, y1 in boxes]
        empty = sum(not (im[y0:y1, x0:x1] > 40).any() for x0, x1, y0, y1 in inside if x1 - x0 > 40 and y1 - y0 > 40)
        if not empty:
            return
        print("Chrome missed", empty, "of", len(boxes), "lines, trying again", flush=True)
    raise SystemExit("Chrome keeps missing lines of writing in " + dst)


# ---------------------------------------------------------------- the long strips

def strip_row(rng, items, width_chars=520):
    """A row of quotes one after another until it is wider than the texture."""
    parts, n = [], 0
    pool = list(items)
    while n < width_chars:
        rng.shuffle(pool)
        for kind, text, who in pool:
            fam, k = KIND.get(kind, (kind, 1.0))
            col = "#0f0" if who == "m" else "#f00"
            parts.append(f'<span style="font-family:{fam},{FALLBACK};font-size:{42 * k:.1f}px;color:{col}">'
                         f'{html.escape(text)}</span>')
            n += len(text) + 3
            if n >= width_chars:
                break
    return ('<div class="r"><span class="in" style="margin-left:-%dpx">' % rng.randrange(0, 300)
            + '<i></i>'.join(parts) + '</span></div>')


def build_atlas():
    rng = random.Random(1960)
    now = []
    KIND["geist"] = ("geist", .92)
    KIND["news"] = ("news", 1.02)
    for p, r in C.CONVERSATIONS:
        now.append((("geist", p, "h"), ("news", r, "m")))
    rows = []
    for _ in range(20):
        rows.append(strip_row(rng, [(k, t, "m") for k, t in C.TOKENS]))
    for _ in range(48):
        rng.shuffle(now)
        seq = [x for pair in now[:14] for x in pair]
        # keep each question next to its answer
        parts, n = [], 0
        for kind, text, who in seq:
            fam, k = KIND[kind]
            col = "#0f0" if who == "m" else "#f00"
            parts.append(f'<span style="font-family:{fam},{FALLBACK};font-size:{42 * k:.1f}px;color:{col}">'
                         f'{html.escape(text)}</span>')
        rows.append('<div class="r"><span class="in" style="margin-left:-%dpx">' % rng.randrange(0, 700)
                    + '<i></i>'.join(parts) + '</span></div>')
    for n, items in ((14, C.WEB), (16, C.MODERN), (12, C.PRINT), (18, C.ANCIENT)):
        for _ in range(n):
            rows.append(strip_row(rng, [(k, t, "h") for k, t in items], 1000))
    assert len(rows) == 128
    page = f"""<!doctype html><meta charset=utf-8><style>{faces()}
    body{{margin:0;background:#000;width:8192px}}
    .r{{height:64px;line-height:60px;width:8192px;overflow:hidden;white-space:nowrap;direction:ltr}}
    .in{{display:inline-block}} span{{unicode-bidi:isolate}} i{{display:inline-block;width:52px}}
    </style><body>{''.join(rows)}"""
    dst = os.path.join(OUT, "atlas.png")
    picture(page, 8192, 8192, dst, [(0, 8192, 64 * i, 64 * i + 64) for i in range(128)])
    im = Image.open(dst).convert("RGB")
    a = np.asarray(im)[:, :, :2]
    print("atlas", im.size, "coverage people %.3f machine %.3f" % (a[:, :, 0].mean() / 255, a[:, :, 1].mean() / 255))
    np.save(os.path.join(OUT, "atlas.npy"), np.ascontiguousarray(a))


# ---------------------------------------------------------------- the close-up page

PITCH, ROWH, SIZE = 2100, 128, 68


def convo(k, p, r):
    return (f'<div class="c" data-k="{k}"><div class="h" dir="auto">{html.escape(p)}</div>'
            f'<div class="m" dir="auto">{html.escape(r)}</div></div>')


def build_page():
    rng = random.Random(7)
    cv = list(C.CONVERSATIONS)
    human_first = cv[:38]
    rng.shuffle(cv)
    # the closest neighbours are hand picked so the first things to appear are clear
    near_up = [cv.index(x) for x in cv if x[0] in ("am i a bad mother",)]
    order_up = ["write a toast for my sister's wedding. she raised me", "i can't sleep",
                "is it too late to learn piano at 61", "I GOT THE JOB", "does this sound like an apology",
                "help me name a boat", "fix this before 9am please"]
    order_dn = ["why does my chest hurt at night", "am i a bad mother", "what's a good last meal for an old dog",
                "how do i tell my kids we're moving again", "prove there are infinitely many primes"]
    by = {p: (p, r) for p, r in C.CONVERSATIONS}
    used = set(order_up + order_dn)
    rest = [x for x in cv if x[0] not in used]
    cols = []
    k = 1
    up = ""
    for p in reversed(order_up):
        up += convo(k, *by[p]); k += 1
    dn = convo(0, C.PROMPT, C.REPLY_TO_PROMPT)
    for p in order_dn:
        dn += convo(k, *by[p]); k += 1
    left0 = "calc(4096px - var(--w)/2)"
    cols.append(f'<div class="col" style="left:{left0};bottom:{8192 - 31 * ROWH}px">{up}</div>')
    cols.append(f'<div class="col" style="left:{left0};top:{32 * ROWH}px">{dn}</div>')
    ri = 0
    for c, off in ((-1, 1), (1, 2)):
        body = ""
        for _ in range(16):
            body += convo(k, *rest[ri % len(rest)]); k += 1; ri += 1
        cols.append(f'<div class="col" style="left:calc({left0} + {c * PITCH}px);top:{-off * ROWH}px">{body}</div>')
    lay_out(cols, "page", 8192, 8192)
    # surroundings: four columns, repeats every 8400 px sideways and 64 rows down
    cols, k = [], 0
    for c in range(4):
        rng.shuffle(cv)
        body = "".join(convo(k * 100 + i, *x) for i, x in enumerate(cv[:22])); k += 1
        cols.append(f'<div class="col" style="left:{100 + c * PITCH}px;top:{-rng.randrange(0, 5) * ROWH}px">{body}</div>')
    lay_out(cols, "around", 8400, 8192)


def lay_out(cols, name, W, H):
    page = f"""<!doctype html><meta charset=utf-8><style>{faces()}
    :root{{--w:1600px}}
    body{{margin:0;background:#000;width:{W}px;height:{H}px;overflow:hidden;position:relative}}
    .col{{position:absolute;width:1880px}} .c{{margin-bottom:{ROWH}px}}
    .h,.m{{line-height:{ROWH}px;overflow-wrap:break-word;text-align:left}}
    .h{{font-family:geist,{FALLBACK};font-weight:400;font-size:{SIZE}px;color:#f00}}
    .m{{font-family:news,{FALLBACK};font-weight:400;font-size:{SIZE + 6}px;color:#0f0}}
    .h *,.m *{{line-height:0}}
    </style><body>{''.join(cols)}<script id=o type=x></script><script>
    document.fonts.ready.then(()=>{{
      const h=document.querySelector('.c[data-k="0"] .h'); const rg=document.createRange(); rg.selectNodeContents(h);
      const w={'rg.getBoundingClientRect().width' if name == 'page' else '1600'}; document.documentElement.style.setProperty('--w',w+'px');
      const out={{w:w,glyphs:[]}}; const seg=new Intl.Segmenter(undefined,{{granularity:'grapheme'}});
      for(const c of document.querySelectorAll('.c')) for(const d of c.children){{
        const tn=d.firstChild; const who=d.className; const L=[];
        for(const s of seg.segment(tn.data)){{ const r=document.createRange(); r.setStart(tn,s.index); r.setEnd(tn,s.index+s.segment.length);
          const b=r.getBoundingClientRect(); L.push([s.segment===' '?1:0,Math.round(b.left*10)/10,Math.round(b.right*10)/10,Math.floor((b.top+b.bottom)/2/{ROWH})]); }}
        out.glyphs.push([+c.dataset.k,who,getComputedStyle(d).direction,L]);
      }}
      document.getElementById('o').textContent=JSON.stringify(out);
    }});</script>"""
    dst = os.path.join(OUT, name + ".png")
    dom = chrome(page, W, H)
    a = dom.index('id="o"')
    raw = dom[dom.index(">", a) + 1: dom.index("</script>", a)]
    boxes = []
    for _, _, _, letters in json.loads(html.unescape(raw))["glyphs"]:
        for r in {q[3] for q in letters}:
            on = [q for q in letters if q[3] == r and not q[0]]
            if on:
                boxes.append((min(q[1] for q in on), max(q[2] for q in on), r * ROWH, r * ROWH + ROWH))
    picture(page, W, H, dst, boxes)
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as fh:
        fh.write(html.unescape(raw))
    im = np.asarray(Image.open(dst).convert("RGB"))[:, :, :2]
    np.save(os.path.join(OUT, name + ".npy"), np.ascontiguousarray(im))
    print(name, im.shape, "prompt width", json.loads(html.unescape(raw))["w"])


# ---------------------------------------------------------------- the narrator

def build_lines():
    """Each line at 4x, white on black, with the x position of every word."""
    d = os.path.join(OUT, "lines")
    os.makedirs(d, exist_ok=True)
    meta = {}
    jobs = []
    for key, lines in C.SAY.items():
        size = 78 if key == "date" else 54
        for i, t in enumerate(lines):
            jobs.append((f"{key}_{i}", t, "news", 300, size))
    jobs.append(("prompt", C.PROMPT, "geist", 300, 44))
    jobs.append(("cite", C.CITATION, "news", 400, 21))
    for y in range(0, 10):
        jobs.append((f"d{y}", str(y), "news", 300, 34))
    jobs.append(("year", "year", "news", 300, 34))
    words = sorted(set(C.HIDDEN))
    for i, w in enumerate(words):
        jobs.append((f"h{i}", w, "news", 300, 88))
    meta["_hidden"] = {w: f"h{i}" for i, w in enumerate(words)}
    S = 4
    rows, y = [], 0
    for name, t, fam, wt, size in jobs:
        H = int(size * 1.7) * S
        rows.append((name, y, H, size))
        y += H
    H = y
    body = ""
    for (name, t, fam, wt, size), (_, y0, h, _) in zip(jobs, rows):
        body += (f'<div data-n="{name}" style="top:{y0}px;height:{h}px;line-height:{h}px;font-family:{fam};'
                 f'font-weight:{wt};font-size:{size * S}px;font-optical-sizing:none;'
                 + ("font-variation-settings:'opsz' %d;" % min(72, max(6, size)) if fam == "news" else "")
                 + f'">{html.escape(t)}</div>')
    W = 7000
    page = f"""<!doctype html><meta charset=utf-8><style>{faces()}
    body{{margin:0;background:#000;color:#fff;width:{W}px;height:{H}px;overflow:hidden}}
    div{{position:absolute;left:40px;white-space:nowrap}}</style><body>{body}<script id=o type=x></script><script>
    document.fonts.ready.then(()=>{{const out={{}};
      for(const d of document.querySelectorAll('div')){{const tn=d.firstChild,L=[];const s=tn.data;
        for(let i=0;i<s.length;i++){{const r=document.createRange();r.setStart(tn,i);r.setEnd(tn,i+1);const b=r.getBoundingClientRect();L.push([s[i],b.left,b.right]);}}
        out[d.dataset.n]=L;}}
      document.getElementById('o').textContent=JSON.stringify(out);}});</script>"""
    dom = chrome(page, W, 2000)
    a = dom.index('id="o"')
    pos = json.loads(html.unescape(dom[dom.index(">", a) + 1: dom.index("</script>", a)]))
    # Chrome gets slow past 16k px tall, so take it in slices of whole lines
    shot = os.path.join(d, "_all.png")
    big = np.zeros((H, W), np.uint8)
    y0 = 0
    while y0 < H:
        y1 = max(y + h for _, y, h, _ in rows if y + h <= y0 + 8000)
        p2 = page.replace("body{margin:0;", f"body{{margin:0;margin-top:0;top:-{y0}px;position:absolute;")
        picture(p2, W, y1 - y0, shot, [(pos[n][0][1], pos[n][-1][2], y - y0, y + h - y0) for n, y, h, _ in rows if y0 <= y < y1])
        big[y0:y1] = np.asarray(Image.open(shot).convert("L"))[:y1 - y0]
        y0 = y1
    for name, y0, h, size in rows:
        chars = pos[name]
        x1 = int(max(c[2] for c in chars)) + 60
        crop = big[y0:y0 + h, 0:x1]
        np.save(os.path.join(d, name + ".npy"), crop)
        ink = np.where(crop.max(1) > 40)[0]
        meta[name] = {"w": x1, "h": h, "scale": S, "size": size, "x0": chars[0][1], "x1": chars[-1][2],
                      "chars": chars, "ink": [int(ink[0]), int(ink[-1])]}
    with open(os.path.join(d, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False)
    os.remove(shot)
    print("lines", len(rows), "sheet", big.shape)


if __name__ == "__main__":
    what = sys.argv[1:] or ["atlas", "page", "lines"]
    for w in what:
        {"atlas": build_atlas, "page": build_page, "lines": build_lines}[w]()
