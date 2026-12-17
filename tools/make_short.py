"""Original animated kids Shorts generator (1080x1920).

Usage:
  python3 tools/make_short.py next          # render the next episode, bump state.json
  python3 tools/make_short.py preview N     # write a 4-frame preview strip of episode N (no state change)
  python3 tools/make_short.py list          # list the episode plan

Every visual and every note of music is generated here, so each video is fully original.
Output goes to videos/NNN-slug/ with video.mp4, thumbnail.png and details.json
(title, description, tags) ready for upload.
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state.json")
W, H, FPS, SR = 1080, 1920, 30, 44100
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
_fonts = {}
def font(sz):
    sz = max(8, int(sz))
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]

RAINBOW = [(255, 82, 82), (255, 171, 64), (255, 214, 0), (0, 200, 83), (41, 182, 246),
           (124, 77, 255), (255, 64, 129), (0, 191, 165), (255, 112, 67), (171, 71, 188)]
NAMED = [("RED", (240, 50, 50)), ("ORANGE", (255, 145, 0)), ("YELLOW", (255, 214, 0)),
         ("GREEN", (0, 190, 80)), ("BLUE", (30, 120, 255)), ("PURPLE", (140, 70, 220)),
         ("PINK", (255, 105, 180)), ("BROWN", (140, 85, 45)), ("BLACK", (35, 35, 35)),
         ("WHITE", (255, 255, 255))]
NUM_WORDS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]
ABC_WORDS = ["Apple", "Ball", "Cat", "Dog", "Egg", "Fish", "Goat", "Hat", "Igloo", "Jam", "Kite", "Lion",
             "Moon", "Nest", "Owl", "Pig", "Queen", "Rain", "Sun", "Tree", "Umbrella", "Van", "Whale",
             "Box", "Yo-yo", "Zebra"]
OUTLINE = (55, 55, 70)

# ---------------------------------------------------------------- drawing helpers
def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]

def face(d, x, y, s, dark=(35, 35, 35)):
    e = 16 * s
    for sx in (-30, 30):
        d.ellipse([x + sx * s - e / 2, y - 12 * s - e / 2, x + sx * s + e / 2, y - 12 * s + e / 2], fill=dark)
    d.arc([x - 28 * s, y - 4 * s, x + 28 * s, y + 34 * s], 20, 160, fill=dark, width=max(2, int(6 * s)))
    d.ellipse([x - 55 * s, y + 8 * s, x - 35 * s, y + 22 * s], fill=(255, 150, 170))
    d.ellipse([x + 35 * s, y + 8 * s, x + 55 * s, y + 22 * s], fill=(255, 150, 170))

def poly_reg(x, y, r, n, rot=-90, inner=None):
    pts = []
    for i in range(n * (2 if inner else 1)):
        a = math.radians(rot + i * 360 / (n * (2 if inner else 1)))
        rr = (inner if (inner and i % 2) else r)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    return pts

def shp(d, kind, x, y, s, col, withface=True):
    r = 100 * s
    ow = max(2, int(5 * s))
    if kind == "circle":
        d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=OUTLINE, width=ow)
    elif kind == "square":
        d.rounded_rectangle([x - r * .9, y - r * .9, x + r * .9, y + r * .9], radius=r * .15, fill=col, outline=OUTLINE, width=ow)
    elif kind == "rectangle":
        d.rounded_rectangle([x - r * 1.3, y - r * .75, x + r * 1.3, y + r * .75], radius=r * .12, fill=col, outline=OUTLINE, width=ow)
    elif kind == "oval":
        d.ellipse([x - r * 1.3, y - r * .8, x + r * 1.3, y + r * .8], fill=col, outline=OUTLINE, width=ow)
    elif kind == "triangle":
        d.polygon(poly_reg(x, y + r * .2, r * 1.15, 3), fill=col, outline=OUTLINE, width=ow)
    elif kind == "star":
        d.polygon(poly_reg(x, y + r * .05, r * 1.15, 5, inner=r * .5), fill=col, outline=OUTLINE, width=ow)
    elif kind == "diamond":
        d.polygon([(x, y - r * 1.2), (x + r * .85, y), (x, y + r * 1.2), (x - r * .85, y)], fill=col, outline=OUTLINE, width=ow)
    elif kind == "hexagon":
        d.polygon(poly_reg(x, y, r, 6, rot=0), fill=col, outline=OUTLINE, width=ow)
    elif kind == "pentagon":
        d.polygon(poly_reg(x, y + r * .05, r * 1.05, 5), fill=col, outline=OUTLINE, width=ow)
    elif kind == "heart":
        d.ellipse([x - r, y - r * .8, x + r * .05, y + r * .25], fill=col)
        d.ellipse([x - r * .05, y - r * .8, x + r, y + r * .25], fill=col)
        d.polygon([(x - r * .96, y - r * .1), (x + r * .96, y - r * .1), (x, y + r * 1.05)], fill=col)
    if withface:
        face(d, x, y - (0 if kind != "triangle" else -r * .25), s * (0.8 if kind in ("star", "triangle") else 1),
             dark=(240, 240, 240) if lum(col) < 60 else (35, 35, 35))

def obj(d, kind, x, y, s, col, t, i):
    """Countable objects. Each gently sways."""
    x += math.sin(t * 2.2 + i) * 10 * s
    y += math.sin(t * 3.1 + i * 1.7) * 6 * s
    r = 80 * s
    if kind == "balloon":
        d.line([x, y + r * 1.25, x + math.sin(t * 3 + i) * 15, y + r * 1.25 + 170 * s], fill=(90, 90, 90), width=4)
        d.polygon([(x - 12 * s, y + r * 1.4), (x + 12 * s, y + r * 1.4), (x, y + r * 1.2)], fill=col)
        d.ellipse([x - r, y - r * 1.25, x + r, y + r * 1.25], fill=col)
        d.ellipse([x - r * .55, y - r * .9, x - r * .2, y - r * .3], fill=tuple(min(255, c + 90) for c in col))
        face(d, x, y, s * .9)
    elif kind == "apple":
        d.line([x, y - r * .8, x + 8 * s, y - r * 1.3], fill=(110, 70, 30), width=max(3, int(9 * s)))
        d.ellipse([x + 5 * s, y - r * 1.35, x + 55 * s, y - r * 1.0], fill=(60, 180, 70))
        d.ellipse([x - r * 1.05, y - r * .85, x + r * .1, y + r], fill=col)
        d.ellipse([x - r * .1, y - r * .85, x + r * 1.05, y + r], fill=col)
        face(d, x, y + 10 * s, s * .85)
    elif kind == "fish":
        tail = [(x - r * .9, y), (x - r * 1.6, y - r * .6), (x - r * 1.6, y + r * .6)]
        d.polygon(tail, fill=col)
        d.ellipse([x - r * 1.1, y - r * .75, x + r * 1.1, y + r * .75], fill=col)
        d.ellipse([x - r * .2, y - r * .15, x + r * .6, y + r * .55], fill=tuple(min(255, c + 70) for c in col))
        e = 20 * s
        d.ellipse([x + r * .45 - e, y - r * .35 - e, x + r * .45 + e, y - r * .35 + e], fill=(255, 255, 255))
        d.ellipse([x + r * .5 - e / 2, y - r * .35 - e / 2, x + r * .5 + e / 2, y - r * .35 + e / 2], fill=(30, 30, 30))
        d.arc([x + r * .55, y - r * .05, x + r * .95, y + r * .3], 90, 200, fill=(30, 30, 30), width=max(2, int(5 * s)))
    elif kind == "ladybug":
        d.ellipse([x - r * .5, y - r * 1.25, x + r * .5, y - r * .4], fill=(35, 35, 35))
        d.ellipse([x - r, y - r * .8, x + r, y + r * 1.0], fill=col)
        d.line([x, y - r * .75, x, y + r * .98], fill=(35, 35, 35), width=max(2, int(6 * s)))
        for sx, sy in [(-.5, -.2), (.5, -.2), (-.45, .45), (.45, .45)]:
            q = r * .2
            d.ellipse([x + sx * r - q, y + sy * r - q, x + sx * r + q, y + sy * r + q], fill=(35, 35, 35))
        e = 10 * s
        for sx in (-.2, .2):
            d.ellipse([x + sx * r - e, y - r * .95 - e, x + sx * r + e, y - r * .95 + e], fill=(255, 255, 255))
    elif kind == "star":
        shp(d, "star", x, y, s * .8, col)
    elif kind == "heart":
        shp(d, "heart", x, y, s * .8, col, withface=False)
        face(d, x, y - 15 * s, s * .7)

# ---------------------------------------------------------------- backgrounds
def background(theme, t, rng_seed):
    rng = random.Random(rng_seed)
    if theme == "night":
        top, bot = np.array([20, 24, 70]), np.array([70, 60, 140])
    elif theme == "sea":
        top, bot = np.array([60, 190, 240]), np.array([10, 80, 170])
    else:
        top, bot = np.array([120, 200, 255]), np.array([215, 242, 255])
    g = np.linspace(0, 1, H)[:, None]
    arr = (top * (1 - g) + bot * g).astype(np.uint8)
    img = Image.fromarray(np.ascontiguousarray(np.broadcast_to(arr[:, None, :], (H, W, 3))))
    d = ImageDraw.Draw(img)
    if theme == "night":
        for _ in range(70):
            x, y, ph = rng.uniform(0, W), rng.uniform(0, H * .75), rng.uniform(0, 6)
            a = 3 + 3 * (0.5 + 0.5 * math.sin(t * 3 + ph))
            d.ellipse([x - a, y - a, x + a, y + a], fill=(255, 250, 200))
        d.ellipse([780, 90, 960, 270], fill=(255, 245, 190))
        d.ellipse([735, 70, 905, 240], fill=(30, 34, 82))
        d.rectangle([0, H - 200, W, H], fill=(40, 110, 70))
    elif theme == "sea":
        for _ in range(25):
            x, sp, r0 = rng.uniform(0, W), rng.uniform(60, 160), rng.uniform(6, 22)
            y = H - ((t * sp + rng.uniform(0, H)) % H)
            d.ellipse([x - r0, y - r0, x + r0, y + r0], outline=(220, 245, 255), width=3)
        d.rectangle([0, H - 200, W, H], fill=(240, 210, 140))
        for k in range(6):
            bx = 90 + k * 190
            sw = math.sin(t * 2 + k) * 25
            d.line([bx, H - 200, bx + sw, H - 420], fill=(40, 170, 90), width=18)
    else:
        for k in range(6):
            x0, y0, sc = rng.uniform(0, W), rng.uniform(80, 700), rng.uniform(.6, 1.3)
            cx = (x0 + t * 40 * sc) % (W + 400) - 200
            for dx, dy, r in [(0, 0, 70), (70, -30, 85), (150, 0, 70), (75, 20, 75)]:
                r *= sc
                d.ellipse([cx + dx * sc - r, y0 + dy * sc - r, cx + dx * sc + r, y0 + dy * sc + r], fill=(255, 255, 255))
        d.ellipse([-200, H - 320, W + 200, H - 120], fill=(124, 205, 90))
        d.rectangle([0, H - 220, W, H], fill=(124, 205, 90))
    return img, d

# ---------------------------------------------------------------- text
def text_c(d, y, s, sz, fill, scale=1.0):
    f = font(sz * scale)
    stroke = max(4, int(sz * scale * .05))
    sf = (40, 40, 60) if lum(fill) > 200 else (255, 255, 255)
    bb = d.textbbox((0, 0), s, font=f, stroke_width=stroke)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((W - w) / 2 - bb[0], y + (sz - h) / 2 - bb[1]), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf)

def fit(s, sz, maxw=980):
    while sz > 40 and ImageDraw.Draw(Image.new("RGB", (1, 1))).textbbox((0, 0), s, font=font(sz))[2] > maxw:
        sz -= 6
    return sz

def ease_back(t):
    t = min(max(t, 0), 1); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

SLOTS = [(180 + (i % 4) * 240 + (60 if (i // 4) % 2 else 0), 1100 + (i // 4) * 240) for i in range(10)]

# ---------------------------------------------------------------- episodes
OBJ_NAMES = {"balloon": ("Balloons", "🎈", "sky"), "apple": ("Apples", "🍎", "sky"), "fish": ("Fish", "🐟", "sea"),
             "ladybug": ("Ladybugs", "🐞", "sky"), "star": ("Stars", "⭐", "night"), "heart": ("Hearts", "💖", "sky")}
SHAPES = ["circle", "square", "triangle", "rectangle", "star", "heart", "oval", "diamond", "pentagon", "hexagon"]

def plan():
    eps = []
    for o in ["apple", "fish", "star", "ladybug", "heart", "balloon"]:
        eps.append({"type": "count", "obj": o})
        eps.append({"type": "colors", "shape": ["circle", "star", "heart", "square", "triangle", "diamond"][len(eps) // 2 % 6]})
        eps.append({"type": "shapes", "bg": ["sky", "night", "sea"][len(eps) % 3]})
        eps.append({"type": "countdown", "obj": o})
        eps.append({"type": "abc", "bg": ["sky", "night", "sea"][len(eps) % 3]})
    return eps

def episode(n):
    """n is 1-based overall episode number (episode 1 = the first balloon video already posted)."""
    p = plan()
    e = dict(p[(n - 2) % len(p)])
    e["n"] = n
    e["cycle"] = (n - 2) // len(p)
    return e

def build(e):
    """Return (segments, intro lines, outro lines, bg, per, meta)."""
    t = e["type"]
    if t in ("count", "countdown"):
        name, emo, bg = OBJ_NAMES[e["obj"]]
        cols = RAINBOW if e["obj"] in ("balloon", "star", "heart") else (
            [(235, 40, 40)] * 10 if e["obj"] in ("apple", "ladybug") else RAINBOW)
        order = list(range(10)) if t == "count" else list(range(9, -1, -1))
        segs = [{"big": str(k + 1), "word": NUM_WORDS[k], "col": RAINBOW[k], "nobj": k + 1} for k in order]
        if t == "count":
            intro, outro = ["Let's Count", name.upper() + "!"], ["YAY!", "You counted to 10!"]
            title = f"Count the {name} 1 to 10! {emo} Counting for Kids #shorts"
            desc = f"Let's count {name.lower()} from 1 to 10! {emo} A happy counting video for toddlers and preschoolers."
            tags = ["counting for kids", "count to 10", "numbers for kids", f"counting {name.lower()}", "learn numbers"]
        else:
            intro, outro = ["Countdown", "10 to 1!"], ["BLAST", "OFF!"]
            title = f"Countdown 10 to 1 with {name}! {emo} Count Backwards for Kids #shorts"
            desc = f"Count backwards from 10 to 1 with {name.lower()}! {emo} Then... BLAST OFF! Great practice for toddlers and preschoolers."
            tags = ["countdown for kids", "count backwards", "10 to 1", "numbers for kids", "learn numbers"]
        return dict(segs=segs, intro=intro, outro=outro, bg=bg, per=3.2, obj=e["obj"], objcols=cols,
                    title=title, desc=desc, tags=tags, mode="count")
    if t == "colors":
        segs = [{"big": nm, "word": "", "col": c, "shape": e["shape"]} for nm, c in NAMED]
        title = f"Learn Colors with {e['shape'].title()}s! 🌈 Colors for Toddlers #shorts"
        return dict(segs=segs, intro=["Let's Learn", "COLORS!"], outro=["YAY!", "You know your colors!"], bg="sky",
                    per=3.0, title=title, mode="shape",
                    desc="Learn 10 colors with happy shapes! 🌈 Red, orange, yellow, green, blue, purple, pink, brown, black and white.",
                    tags=["learn colors", "colors for kids", "colors for toddlers", "color names", "rainbow colors"])
    if t == "shapes":
        rng = random.Random(e["n"])
        cols = RAINBOW[:]; rng.shuffle(cols)
        segs = [{"big": s.upper(), "word": "", "col": cols[i], "shape": s} for i, s in enumerate(SHAPES)]
        return dict(segs=segs, intro=["Let's Learn", "SHAPES!"], outro=["YAY!", "You know your shapes!"], bg=e["bg"],
                    per=3.0, title="Learn Shapes for Kids! ⭐ Circle, Square, Triangle & More #shorts", mode="shape",
                    desc="Learn 10 shapes with happy faces! ⭐ Circle, square, triangle, rectangle, star, heart, oval, diamond, pentagon and hexagon.",
                    tags=["learn shapes", "shapes for kids", "shapes for toddlers", "shape names", "2d shapes"])
    if t == "abc":
        segs = [{"big": chr(65 + i) + chr(97 + i), "word": f"{chr(65 + i)} is for {ABC_WORDS[i]}", "col": RAINBOW[i % 10]}
                for i in range(26)]
        return dict(segs=segs, intro=["Let's Learn", "A B C!"], outro=["YAY!", "You know your ABCs!"], bg=e["bg"],
                    per=1.5, title="ABC for Kids! 🔤 Learn the Alphabet A to Z #shorts", mode="abc",
                    desc="Learn the alphabet from A to Z! 🔤 A is for Apple, B is for Ball... all the way to Z is for Zebra!",
                    tags=["abc for kids", "alphabet for kids", "learn abc", "a to z", "phonics for kids"])
    raise ValueError(t)

INTRO, OUTRO = 3.0, 4.0

def render_frame(cfg, e, t):
    segs, per = cfg["segs"], cfg["per"]
    total_seg = per * len(segs)
    img, d = background(cfg["bg"], t, e["n"])
    if t < INTRO:
        s = ease_back(t / .8)
        text_c(d, 230, cfg["intro"][0], 120, (255, 64, 129), scale=s)
        text_c(d, 380, cfg["intro"][1], fit(cfg["intro"][1], 150), (64, 130, 255), scale=s)
        if cfg["mode"] == "count":
            obj(d, cfg["obj"], W / 2, 1150, 2.3 * s, cfg["objcols"][0], t, 0)
        elif cfg["mode"] == "shape":
            shp(d, segs[0]["shape"], W / 2, 1150, 2.6 * s, segs[0]["col"])
        else:
            text_c(d, 950, "ABC", 300, RAINBOW[4], scale=s)
        return img
    lt_all = t - INTRO
    k = int(lt_all // per)
    if k < len(segs):
        seg, lt = segs[k], lt_all - k * per
        pop = ease_back(lt / .45)
        if cfg["mode"] == "count":
            for b in range(seg["nobj"]):
                sc = ease_back((lt - (.0 if b < seg["nobj"] - 1 or cfg["title"].startswith("Countdown") else 0)) / .45) \
                    if b == seg["nobj"] - 1 else 1.0
                x, y = SLOTS[b]
                obj(d, cfg["obj"], x, y, .95 * sc, cfg["objcols"][b], t, b)
            text_c(d, 200, seg["big"], 420, seg["col"], scale=pop)
            if lt > .4:
                text_c(d, 680, seg["word"], 120, seg["col"])
        elif cfg["mode"] == "shape":
            shp(d, seg["shape"], W / 2 + math.sin(t * 2) * 20, 1200 + math.sin(t * 3) * 15, 3.0 * pop, seg["col"])
            text_c(d, 300, seg["big"], fit(seg["big"], 190), seg["col"], scale=pop)
        else:
            text_c(d, 280, seg["big"], 460, seg["col"], scale=pop)
            if lt > .3:
                text_c(d, 1050, seg["word"], fit(seg["word"], 100), (255, 255, 255) if cfg["bg"] != "sky" else (60, 60, 90))
        return img
    lt = lt_all - total_seg
    s = ease_back(lt / .6)
    if cfg["mode"] == "count":
        for b in range(10 if not cfg["title"].startswith("Countdown") else 0):
            x, y = SLOTS[b]
            obj(d, cfg["obj"], x, y - max(0, lt - 1.5) ** 2 * 180, .95, cfg["objcols"][b], t, b)
    text_c(d, 300, cfg["outro"][0], fit(cfg["outro"][0], 330), (255, 64, 129), scale=s)
    text_c(d, 720, cfg["outro"][1], fit(cfg["outro"][1], 120), (64, 130, 255) if cfg["bg"] == "sky" else (255, 214, 0), scale=s)
    return img

def music(cfg, e, total, path):
    rng = random.Random(e["n"] * 31)
    key = rng.choice([1.0, 1.122, 1.189, 0.891, 1.335])
    beat = cfg["per"] / rng.choice([8, 6]) if cfg["per"] > 2 else cfg["per"] / 4
    scale = [261.63, 293.66, 329.63, 349.23, 392.0, 440.0, 493.88, 523.25]
    motif = [rng.choice([0, 2, 4, 4, 5, 7, 2, 4]) for _ in range(8)] + [rng.choice([0, 2, 4, 7]) for _ in range(8)]
    bass = [0, 4, 3, 4]
    audio = np.zeros(int((total + 1) * SR))
    def note(f, st, du, v=.18):
        n = int(du * SR); tt = np.arange(n) / SR
        env = np.minimum(1, tt * 60) * np.exp(-tt * 4)
        s = int(st * SR); seg = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * env * v
        audio[s:s + n] += seg[: len(audio) - s]
    def pop(st):
        n = int(.12 * SR); tt = np.arange(n) / SR
        f = 900 - 5000 * tt; s = int(st * SR)
        audio[s:s + n] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40) * .3
    tp, i = 0.0, 0
    while tp < total - .5:
        note(scale[motif[i % 16]] * 2 * key, tp, beat * .9)
        if i % 2 == 0:
            note(scale[bass[(i // 4) % 4]] / 2 * key, tp, beat * 1.8, .13)
        tp += beat; i += 1
    for k in range(len(cfg["segs"])):
        pop(INTRO + k * cfg["per"])
    end = INTRO + len(cfg["segs"]) * cfg["per"]
    for j, m in enumerate([0, 2, 4, 7]):
        note(scale[m] * 2 * key, end + j * .15, .6, .25)
    audio = np.clip(audio / max(1e-9, np.abs(audio).max()) * .9, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((audio[: int(total * SR)] * 32767).astype(np.int16).tobytes())

def slug(cfg):
    s = "".join(ch.lower() if ch.isalnum() else "-" for ch in cfg["title"].split("!")[0])
    return "-".join(filter(None, s.split("-")))[:50]

def render(n, outdir=None):
    e = episode(n)
    cfg = build(e)
    total = INTRO + cfg["per"] * len(cfg["segs"]) + OUTRO
    outdir = outdir or os.path.join(ROOT, "videos", f"{n:03d}-{slug(cfg)}")
    os.makedirs(outdir, exist_ok=True)
    wav = os.path.join(outdir, "music.wav")
    music(cfg, e, total, wav)
    mp4 = os.path.join(outdir, "video.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", mp4], stdin=subprocess.PIPE)
    for i in range(int(total * FPS)):
        p.stdin.write(render_frame(cfg, e, i / FPS).tobytes())
    p.stdin.close(); p.wait()
    os.remove(wav)
    render_frame(cfg, e, INTRO + cfg["per"] * (len(cfg["segs"]) - 1) + 1.5).save(os.path.join(outdir, "thumbnail.png"))
    details = {
        "episode": n, "type": e["type"], "title": cfg["title"][:100],
        "description": cfg["desc"] + "\n\nSubscribe for a new fun learning video every day: counting, colors, ABCs and shapes! 🌈"
                       "\n\n#shorts #kidslearning #toddlers #preschool #learning",
        "tags": cfg["tags"] + ["kids shorts", "toddler learning", "preschool", "educational video for kids", "baby learning"],
        "category_id": "27", "made_for_kids": True, "duration_s": total,
        "video_path": os.path.relpath(mp4, ROOT),
    }
    json.dump(details, open(os.path.join(outdir, "details.json"), "w"), indent=2, ensure_ascii=False)
    return outdir, details

def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"next_episode": 2, "uploads": [{"episode": 1, "video_id": "iJIbErth0f4",
                                             "title": "Count the Balloons 1 to 10! 🎈 Counting Song for Kids #shorts"}]}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "next"
    if cmd == "list":
        for i in range(2, 2 + len(plan())):
            print(i, build(episode(i))["title"])
    elif cmd == "preview":
        n = int(sys.argv[2]); e = episode(n); cfg = build(e)
        ts = [1.0, INTRO + cfg["per"] * 2 + 1, INTRO + cfg["per"] * (len(cfg["segs"]) - 1) + 1, INTRO + cfg["per"] * len(cfg["segs"]) + 1]
        frames = [render_frame(cfg, e, t).resize((270, 480)) for t in ts]
        strip = Image.new("RGB", (1080, 480))
        for i, f in enumerate(frames):
            strip.paste(f, (i * 270, 0))
        out = sys.argv[3] if len(sys.argv) > 3 else f"/tmp/preview_{n}.png"
        strip.save(out); print(out)
    else:
        st = load_state()
        outdir, det = render(st["next_episode"])
        st["next_episode"] += 1
        json.dump(st, open(STATE, "w"), indent=2, ensure_ascii=False)
        print(json.dumps({"dir": os.path.relpath(outdir, ROOT), **det}, ensure_ascii=False))
