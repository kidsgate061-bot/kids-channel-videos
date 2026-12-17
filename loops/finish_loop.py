"""Add ASMR-style sound to a rendered loop and encode it. Usage: python3 loops/finish_loop.py FRAMES_DIR OUT_MP4"""
import json, os, subprocess, sys, wave
import numpy as np

FR, OUT = sys.argv[1], sys.argv[2]
cues = json.load(open(os.path.join(FR, "cues.json"))); T = cues["duration"]; SR = 44100
a = np.zeros(int((T + 2) * SR)); rng = np.random.default_rng(3)
def add(sig, t, v=1.0):
    s = int(t * SR); e = min(len(a), s + len(sig)); a[s:e] += sig[: e - s] * v
def tt(d): return np.arange(int(d * SR)) / SR
def tock(p):        # wooden/plastic tap that rises in pitch
    x = tt(.12); f = 700 * 2 ** (p / 24)
    return (np.sin(2 * np.pi * f * x) * .7 + np.sin(2 * np.pi * f * 2.3 * x) * .3) * np.exp(-x * 45) + rng.normal(0, 1, len(x)) * np.exp(-x * 300) * .3
def click():
    x = tt(.2); return (np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 60) + rng.normal(0, 1, len(x)) * np.exp(-x * 500)) * .9
def chime():
    x = tt(1.6); return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * d) for f, d in [(1046.5, 2.5), (1568, 3), (2093, 4)]) * .25
def marble(p):
    x = tt(.25); f = 2200 + 150 * (p % 7)
    return (np.sin(2 * np.pi * f * x) + .5 * np.sin(2 * np.pi * f * 2.7 * x)) * np.exp(-x * 30) * .5
def sweep():
    x = tt(1.4); n = np.convolve(rng.normal(0, 1, len(x)), np.ones(40) / 40, "same")
    return n * np.sin(np.pi * x / 1.4) * .6
def whoosh(): x = tt(.45); return np.convolve(rng.normal(0, 1, len(x)), np.ones(25) / 25, "same") * np.sin(np.pi * x / .45) * .9
def bonk():
    x = tt(.3); f = 320 * np.exp(-x * 4); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 12) * .9
def nope():
    x = tt(.7); return np.sin(2 * np.pi * (500 + 120 * np.sign(np.sin(2 * np.pi * 8 * x))) * x) * np.exp(-x * 3) * .25
def boing():
    x = tt(.4); f = 200 + 350 * (1 - np.exp(-x * 10)) + 45 * np.sin(2 * np.pi * 16 * x); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 6) * .5
def plop():
    x = tt(.25); f = 900 * np.exp(-x * 9) + 200; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 18) * .7
def squeeze():
    x = tt(.7); f = 300 + 900 * x; return np.sin(2 * np.pi * np.cumsum(f) / SR) * (.5 + .5 * np.sin(2 * np.pi * 22 * x)) * np.exp(-x * 1.5) * .25
def tiptoe(): return np.concatenate([tock(p) * .4 for p in (10, 14, 10, 14, 10, 14)][:6])
FX = {"whoosh": lambda p: whoosh(), "bonk": lambda p: bonk(), "nope": lambda p: nope(), "boing": lambda p: boing(), "plop": lambda p: plop(),
      "squeeze": lambda p: squeeze(), "spin": lambda p: whoosh() * .6, "tiptoe": lambda p: tiptoe(), "pop": lambda p: plop(),
"tock": tock, "click": lambda p: click(), "chime": lambda p: chime(), "marble": marble, "sweep": lambda p: sweep()}
# soft ambient pad that loops cleanly (whole number of cycles in T)
x = np.arange(int(T * SR)) / SR
for f in (130.81, 196.0, 261.63):
    k = round(f * T) / T
    a[: len(x)] += np.sin(2 * np.pi * k * x) * .035 * (1 + .3 * np.sin(2 * np.pi * x / T))
for t, kind, p in cues["sfx"]:
    add(FX[kind](p), t)
a = np.clip(a / np.abs(a).max() * .9, -1, 1)[: int(T * SR)]
wav = OUT + ".wav"
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-pattern_type", "glob", "-i", os.path.join(FR, "f_*.png"),
                "-i", wav, "-vf", "hqdn3d=1.5:1.5:3:3,scale=1080:1920:flags=lanczos,fps=30", "-c:v", "libx264", "-preset", "slow",
                "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
os.remove(wav); print(OUT)
