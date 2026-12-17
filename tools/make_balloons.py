"""Original animated kids Short: "Count the Balloons 1 to 10" (1080x1920, ~41s).
All visuals and music are generated here, so the video is fully original."""
import math, random, subprocess, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "videos", "001-count-the-balloons")
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
f_big = ImageFont.truetype(FONT, 420)
f_mid = ImageFont.truetype(FONT, 120)
f_sm = ImageFont.truetype(FONT, 80)

WORDS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]
COLORS = [(255, 82, 82), (255, 171, 64), (255, 235, 59), (105, 240, 174), (64, 196, 255),
          (124, 77, 255), (255, 64, 129), (0, 230, 118), (255, 145, 0), (179, 136, 255)]
INTRO, PER, OUTRO = 3.0, 3.4, 4.0
TOTAL = INTRO + PER * 10 + OUTRO
N = int(TOTAL * FPS)

random.seed(7)
# balloon slots: fixed positions for balloons 1..10
SLOTS = [(180 + (i % 4) * 240 + (60 if (i // 4) % 2 else 0), 1150 + (i // 4) * 230) for i in range(10)]
CLOUDS = [(random.uniform(0, W), random.uniform(80, 700), random.uniform(0.6, 1.3)) for _ in range(6)]


def ease_back(t):
    t = min(max(t, 0), 1); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def sky(t):
    img = Image.new("RGB", (W, H))
    top, bot = np.array([120, 200, 255]), np.array([210, 240, 255])
    g = np.linspace(0, 1, H)[:, None]
    arr = (top * (1 - g) + bot * g).astype(np.uint8)
    img = Image.fromarray(np.repeat(arr[:, None, :], W, axis=1).reshape(H, W, 3))
    d = ImageDraw.Draw(img)
    for x, y, s in CLOUDS:
        cx = (x + t * 40 * s) % (W + 400) - 200
        for dx, dy, r in [(0, 0, 70), (70, -30, 85), (150, 0, 70), (75, 20, 75)]:
            r = r * s
            d.ellipse([cx + dx * s - r, y + dy * s - r, cx + dx * s + r, y + dy * s + r], fill=(255, 255, 255))
    d.rectangle([0, H - 220, W, H], fill=(124, 205, 90))
    d.ellipse([-200, H - 320, W + 200, H - 120], fill=(124, 205, 90))
    return img, d


def balloon(d, x, y, col, scale, t, idx):
    sway = math.sin(t * 2.2 + idx) * 12
    x = x + sway
    rw, rh = 85 * scale, 105 * scale
    if scale <= 0.02:
        return
    d.line([x, y + rh, x + math.sin(t * 3 + idx) * 15, y + rh + 190 * scale], fill=(90, 90, 90), width=4)
    d.polygon([(x - 14 * scale, y + rh + 12 * scale), (x + 14 * scale, y + rh + 12 * scale), (x, y + rh - 6 * scale)], fill=col)
    d.ellipse([x - rw, y - rh, x + rw, y + rh], fill=col)
    d.ellipse([x - rw * 0.5, y - rh * 0.7, x - rw * 0.15, y - rh * 0.2], fill=tuple(min(255, c + 90) for c in col))
    # cute face
    e = 18 * scale
    d.ellipse([x - 32 * scale - e / 2, y - 10 * scale - e / 2, x - 32 * scale + e / 2, y - 10 * scale + e / 2], fill=(40, 40, 40))
    d.ellipse([x + 32 * scale - e / 2, y - 10 * scale - e / 2, x + 32 * scale + e / 2, y - 10 * scale + e / 2], fill=(40, 40, 40))
    d.arc([x - 30 * scale, y, x + 30 * scale, y + 40 * scale], 20, 160, fill=(40, 40, 40), width=max(2, int(6 * scale)))


def text_c(d, y, s, font, fill, stroke=10, scale=1.0):
    bbox = d.textbbox((0, 0), s, font=font, stroke_width=stroke)
    w = bbox[2] - bbox[0]
    d.text(((W - w) / 2, y), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=(255, 255, 255))


def frame(i):
    t = i / FPS
    img, d = sky(t)
    k = int((t - INTRO) // PER) if t >= INTRO else -1
    k = min(k, 9)
    # balloons shown so far
    for b in range(10):
        start = INTRO + b * PER
        if t < start:
            continue
        sc = ease_back((t - start) / 0.5)
        x, y = SLOTS[b]
        if t > INTRO + 10 * PER + 1.5:  # outro: float away
            y -= (t - (INTRO + 10 * PER + 1.5)) ** 2 * 180
        balloon(d, x, y, COLORS[b], sc, t, b)
    if t < INTRO:
        s = ease_back(t / 0.8)
        text_c(d, 250, "Let's Count", f_mid, (255, 64, 129))
        text_c(d, 400, "BALLOONS!", f_mid, (64, 130, 255))
        balloon(d, W / 2, 1100, COLORS[0], 2.2 * s, t, 0)
    elif k <= 9 and t < INTRO + 10 * PER:
        lt = t - INTRO - k * PER
        pop = ease_back(lt / 0.45)
        num = str(k + 1)
        nf = ImageFont.truetype(FONT, max(10, int(420 * pop)))
        bbox = d.textbbox((0, 0), num, font=nf, stroke_width=16)
        d.text(((W - (bbox[2] - bbox[0])) / 2, 200 + (420 - (bbox[3] - bbox[1])) / 2), num, font=nf,
               fill=COLORS[k], stroke_width=16, stroke_fill=(255, 255, 255))
        if lt > 0.4:
            text_c(d, 690, WORDS[k], f_mid, COLORS[k])
    else:
        text_c(d, 300, "YAY!", f_big, (255, 64, 129), stroke=16)
        text_c(d, 760, "You counted to 10!", f_sm, (64, 130, 255))
    return img


# ---------- original music: cheerful bouncy tune + pop on every balloon ----------
SR = 44100
audio = np.zeros(int(TOTAL * SR) + SR)
def note(freq, start, dur, vol=0.18):
    n = int(dur * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt * 60) * np.exp(-tt * 4)
    tone = (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(4 * np.pi * freq * tt)) * env * vol
    s = int(start * SR); audio[s:s + n] += tone
def pop(start):
    n = int(0.12 * SR); tt = np.arange(n) / SR
    f = 900 - 5000 * tt
    audio[int(start * SR):int(start * SR) + n] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40) * 0.35

C, D, E, F, G, A = 523.25, 587.33, 659.25, 698.46, 783.99, 880.0
melody = [C, E, G, E, F, A, G, E, D, F, E, C, D, G, C, C]
bass = [130.81, 196.0, 174.61, 196.0]
beat = 0.425  # 4 beats per counting section of 3.4s / 2
tpos, mi = 0.0, 0
while tpos < TOTAL - 0.5:
    note(melody[mi % len(melody)], tpos, beat * 0.9)
    if mi % 2 == 0:
        note(bass[(mi // 4) % 4], tpos, beat * 1.8, 0.14)
    tpos += beat; mi += 1
for b in range(10):
    pop(INTRO + b * PER)
for j, f in enumerate([C, E, G, 1046.5]):
    note(f, INTRO + 10 * PER + j * 0.15, 0.6, 0.25)
audio = np.clip(audio / max(1, np.abs(audio).max()) * 0.9, -1, 1)
wav = os.path.join(OUT, "music.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((audio[: int(TOTAL * SR)] * 32767).astype(np.int16).tobytes())

# ---------- render ----------
out = os.path.join(OUT, "count_the_balloons_1_to_10.mp4")
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                      "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                      "-c:a", "aac", "-b:a", "160k", "-shortest", out], stdin=subprocess.PIPE)
for i in range(N):
    p.stdin.write(frame(i).tobytes())
p.stdin.close(); p.wait()
# thumbnail
frame(int((INTRO + 9 * PER + 1.5) * FPS)).save(os.path.join(OUT, "thumbnail.png"))
print("done", out)
