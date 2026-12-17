"""Score + encode a Pip story: reads cues.json written by tools/pip3d.py.

Usage: python3 tools/finish_story.py FRAMES_DIR OUT_MP4
Music changes with the story's moods (happy, sad, tense, calm, silly, jingle); sound effects land on cue.
All audio is synthesized here: fully original.
"""
import json, os, subprocess, sys, wave
import numpy as np

FR, OUT = sys.argv[1], sys.argv[2]
cues = json.load(open(os.path.join(FR, "cues.json")))
T = cues["duration"]; SR = 44100
a = np.zeros(int((T + 2) * SR)); rng = np.random.default_rng(1)

def add(sig, t, vol=1.0):
    s = int(max(0, t) * SR); e = min(len(a), s + len(sig)); a[s:e] += sig[: e - s] * vol
def env(n, atk=80, dec=4.0):
    tt = np.arange(n) / SR; return np.minimum(1, tt * atk) * np.exp(-tt * dec)
def tone(f, dur, dec=4.0, harm=.3, kind="sine"):
    n = int(dur * SR); tt = np.arange(n) / SR
    w = np.sin(2 * np.pi * f * tt) + harm * np.sin(4 * np.pi * f * tt)
    if kind == "bell": w += .4 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 6)
    return w * env(n, dec=dec)
def sweep(f0, f1, dur, dec=6):
    n = int(dur * SR); tt = np.arange(n) / SR; f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 200, dec)
def noise(dur, dec=40, lp=1):
    n = int(dur * SR); x = rng.normal(0, 1, n)
    if lp > 1: x = np.convolve(x, np.ones(lp) / lp, "same")
    return x * env(n, 400, dec)
st = lambda n: 261.63 * 2 ** (n / 12)

SFX = {
    "crack": lambda: noise(.05, 90) * .35, "pop": lambda: sweep(900, 200, .12, 30) * .4,
    "boing": lambda: (lambda tt: np.sin(2 * np.pi * np.cumsum(220 + 500 * (1 - np.exp(-tt * 12)) + 40 * np.sin(2 * np.pi * 18 * tt)) / SR) * np.exp(-tt * 7))(np.arange(int(.35 * SR)) / SR) * .45,
    "cheep": lambda: np.concatenate([sweep(2800, 3600, .08, 20), np.zeros(int(.04 * SR)), sweep(2900, 3800, .08, 20)]) * .22,
    "thud": lambda: (sweep(140, 50, .25, 14) + np.pad(noise(.08, 60, 20), (0, int(.25 * SR) - int(.08 * SR)))) * .55, "whoosh": lambda: noise(.5, 5, 30) * .25,
    "swish": lambda: noise(.25, 10, 15) * .18, "flap": lambda: np.concatenate([noise(.04, 80, 8) for _ in range(8)]) * .25,
    "dizzy": lambda: sum(tone(st(n), .9, 3, kind="bell") for n in (28, 31, 35)) * .08,
    "sparkle": lambda: np.concatenate([tone(st(n), .12, 12, kind="bell") for n in (24, 28, 31, 36, 40)]) * .18,
    "ding": lambda: tone(st(31), .8, 4, kind="bell") * .2, "tick": lambda: tone(st(24), .15, 25) * .25,
    "sad": lambda: sweep(500, 260, .9, 2) * .12, "roll": lambda: noise(1.4, 1.2, 60) * .12,
    "brr": lambda: sweep(300, 280, .6, 3) * (1 + np.sin(np.arange(int(.6 * SR)) / SR * 2 * np.pi * 30)) * .1,
    "rattle": lambda: np.concatenate([noise(.03, 120, 4) for _ in range(12)]) * .25,
    "kick": lambda: sweep(200, 60, .15, 25) * .6, "fall": lambda: sweep(1400, 300, .5, 2) * .12,
}

# ---- mood-driven music
MOODS = {  # (tempo bpm, scale steps, melody pattern, bass, instrument, volume)
    "happy": (132, [0, 2, 4, 5, 7, 9, 11, 12], [7, 9, 11, 9, 7, 4, 5, 7, 4, 2, 4, 0, 2, 7, 0, None], [0, -5, -3, -5], "sine", .15),
    "sad": (76, [0, 2, 3, 5, 7, 8, 10, 12], [4, None, 3, 2, 3, None, 0, None, 2, None, 1, 0, None, None, None, None], [-3, -7, -5, -8], "bell", .13),
    "tense": (150, [0, 1, 3, 5, 6, 8], [0, None, 1, None, 0, None, 2, None, 0, None, 1, None, 3, None, 2, None], [0, 0, 1, 0], "sine", .1),
    "calm": (96, [0, 2, 4, 7, 9, 12], [2, 4, 5, None, 4, 2, 3, None, 1, 2, 4, None, 3, None, 2, None], [0, -3, -5, -7], "bell", .13),
    "silly": (140, [0, 2, 4, 5, 7, 9, 11, 12], [0, 4, 0, 4, 7, None, 6, 5, 4, None, 2, None, 0, None, None, None], [0, -5, 0, -5], "sine", .14),
    "jingle": (126, [0, 2, 4, 5, 7, 9, 11, 12], [2, 2, 2, None, 2, 2, 2, None, 2, 4, 0, 1, 2, None, None, None], [0, -7, -5, -7], "bell", .15),
}
moods = sorted(cues["moods"]) + [[T, None]]
for (t0, m), (t1, _) in zip(moods, moods[1:]):
    bpm, sc_, mel, bass, inst, vol = MOODS[m]
    beat = 60 / bpm / 2; t, i = t0, 0
    while t < t1 - .05:
        n = mel[i % 16]
        if n is not None:
            add(tone(st(12 + sc_[n % len(sc_)] + 12 * (n // len(sc_))), beat * 1.7, 5 if inst == "sine" else 3, kind=inst), t, vol)
        if i % 4 == 0:
            add(tone(st(bass[(i // 8) % 4] - 12), beat * 3.6, 2.2, .5), t, vol)
        if m in ("happy", "silly", "jingle", "tense") and i % 2 == 0:
            add(noise(.02, 250), t, .03 if m != "jingle" else .06)
        t += beat; i += 1
for t, k in cues["sfx"]:
    add(SFX[k](), t)
a = np.clip(a / np.abs(a).max() * .9, -1, 1)[: int(T * SR)]
wav = OUT + ".wav"
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-pattern_type", "glob", "-i", os.path.join(FR, "f_*.png"),
                "-i", wav, "-vf", "hqdn3d=1.5:1.5:3:3,scale=1080:1920:flags=lanczos,fps=30", "-c:v", "libx264", "-preset", "slow",
                "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
os.remove(wav)
print(OUT)
