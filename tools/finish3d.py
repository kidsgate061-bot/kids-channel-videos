"""Add original music + sound effects to rendered 3D frames and encode a 1080x1920 Short.

Usage: python3 tools/finish3d.py FRAMES_DIR OUT_DIR
Timing must match tools/chicks3d.py (INTRO, PER, N, OUTRO, FPS=30, frames rendered every 2nd frame).
"""
import json, os, subprocess, sys, wave, random
import numpy as np

FR, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
INTRO, PER, N, OUTRO, FPS = 3.0, 3.2, 5, 3.5, 30
TOTAL = INTRO + N * PER + OUTRO
SR = 44100
a = np.zeros(int((TOTAL + 1) * SR))
rng = np.random.default_rng(5)

def add(sig, t, vol=1.0):
    s = int(t * SR); e = min(len(a), s + len(sig)); a[s:e] += sig[: e - s] * vol

def tone(f, dur, decay=4.0, harm=.3):
    tt = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, tt * 80) * np.exp(-tt * decay)
    return (np.sin(2 * np.pi * f * tt) + harm * np.sin(4 * np.pi * f * tt)) * env

def crack():
    n = int(.05 * SR); return rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 90)

def boing():
    tt = np.arange(int(.35 * SR)) / SR
    f = 220 + 500 * (1 - np.exp(-tt * 12)) + 40 * np.sin(2 * np.pi * 18 * tt)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)

def cheep(base=3000):
    out = []
    for k in range(2):
        tt = np.arange(int(.09 * SR)) / SR
        f = base + 1500 * np.sin(np.pi * tt / .09)
        out.append(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / .09))
        out.append(np.zeros(int(.05 * SR)))
    return np.concatenate(out)

# --- original bouncy melody (C major, 132 bpm) with bass + soft hi-hat
C4 = 261.63
def st(n): return C4 * 2 ** (n / 12)
mel = [12, 16, 19, 16, 17, 21, 19, 16, 14, 17, 16, 12, 14, 19, 12, None]
bass = [0, -5, -7, -5]
beat = 60 / 132 / 2
t, i = 0.0, 0
while t < TOTAL - .6:
    if mel[i % 16] is not None:
        add(tone(st(mel[i % 16]), beat * 1.6, 5), t, .16)
    if i % 4 == 0:
        add(tone(st(bass[(i // 8) % 4] - 12), beat * 3.5, 2.5, .5), t, .16)
    add(rng.normal(0, 1, int(.02 * SR)) * np.exp(-np.arange(int(.02 * SR)) / SR * 250), t, .03)
    t += beat; i += 1

for k in range(N):
    f0 = INTRO + k * PER
    for j in range(5):
        add(crack(), f0 + j * 5 / FPS + 2 / FPS, .35)
    add(boing(), f0 + 30 / FPS, .45)
    add(cheep(2800 + 250 * k), f0 + 40 / FPS, .22)
    add(tone(st(24 + [0, 2, 4, 5, 7][k]), .5, 6), f0 + 32 / FPS, .2)  # rising "ding" per number
end = INTRO + N * PER
for j, n in enumerate([24, 28, 31, 36]):
    add(tone(st(n), .8, 3), end + j * .12, .22)
for j in range(4):
    add(cheep(2600 + 300 * j), end + .6 + j * .3, .15)
a = np.clip(a / np.abs(a).max() * .9, -1, 1)[: int(TOTAL * SR)]
wav = os.path.join(OUT, "audio.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())

mp4 = os.path.join(OUT, "video.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-pattern_type", "glob", "-i",
                os.path.join(FR, "f_*.png"), "-i", wav,
                "-vf", "hqdn3d=1.5:1.5:3:3,scale=1080:1920:flags=lanczos,fps=30",
                "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", mp4], check=True)
os.remove(wav)
print(mp4)
