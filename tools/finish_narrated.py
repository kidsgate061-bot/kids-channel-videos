"""Finish a narrated 3D story: soft piano score + narration + word-group captions, encoded for Shorts.

Usage: python3 tools/finish_narrated.py WORK_DIR OUT_MP4
WORK_DIR holds the frames (f_*.png, every 2nd frame), narration.wav and timing.json.
The music is synthesized here: fully original.
"""
import json, os, subprocess, sys, wave, re
import numpy as np

W, OUT = sys.argv[1], sys.argv[2]
tm = json.load(open(os.path.join(W, "timing.json"))); T = tm["duration"]; SR = 44100
n = int((T + .5) * SR); mus = np.zeros(n)

def piano(f, dur, vel=1.0):
    k = int(dur * SR); t = np.arange(k) / SR
    w = sum(a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.2 + h * 1.1)) for h, a in ((1, 1), (2, .45), (3, .2), (4, .1)))
    return w * np.minimum(1, t * 300) * vel
def add(sig, t, v):
    s = int(t * SR); e = min(n, s + len(sig))
    if s < n: mus[s:e] += sig[: e - s] * v
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
# Am - F - C - G, a slow arpeggio with a soft melody on top: wistful, then hopeful
CH = [(57, [57, 60, 64, 69]), (53, [53, 57, 60, 65]), (48, [55, 60, 64, 67]), (55, [55, 59, 62, 67])]
MEL = [76, None, 72, None, 74, None, 71, None, 72, None, 69, None, 67, None, None, None]
beat = 60 / 72 / 2; t = 0.0; i = 0
lines = tm["lines"]
sad = (lines[5]["start"] - .2, lines[7]["start"] - .2) if len(lines) > 7 else (0, 0)
while t < T:
    bar = int(i // 8) % 4; root, notes = CH[bar]
    v = .55 if sad[0] <= t < sad[1] else 1.0
    if i % 8 == 0: add(piano(hz(root - 12), 4.0), t, .32 * v)
    add(piano(hz(notes[[0, 1, 2, 3, 2, 1, 2, 3][i % 8]]), 1.6), t, .16 * v)
    m = MEL[i % 16]
    if m and not (sad[0] <= t < sad[1]) and int(i // 16) % 2 == 1: add(piano(hz(m), 2.0), t, .13)
    t += beat; i += 1
if os.environ.get("SCORE") == "epic":
    # original epic score: low drone, war drums, a choir-like pad swell; quiet in the fall, big at the arrow, major at dawn
    mus = np.zeros(n); tt = np.arange(n) / SR
    L = lines; st = [l["start"] - .2 for l in L] + [T]
    def seg(i): return st[i], st[i + 1]
    def env(a, b, att=.6, rel=.8):
        e = np.clip((tt - a) / att, 0, 1) * np.clip((b - tt) / rel, 0, 1); return e
    def tone(freqs, a, b, v, vib=0.0, att=.6, rel=.8):
        e = env(a, b, att, rel); w = sum(np.sin(2 * np.pi * f * tt + vib * np.sin(2 * np.pi * 5.2 * tt)) / (k + 1) ** .3 for k, f in enumerate(freqs))
        return w * e * v
    def drum(t, v=1.0, f0=95):
        k = int(.7 * SR); x = np.arange(k) / SR
        w = np.sin(2 * np.pi * (f0 * x - 25 * x * x * 30) ) * np.exp(-x * 7) + np.random.RandomState(int(t * 100)).randn(k) * np.exp(-x * 30) * .25
        add(w * v, t, 1.0)
    D, F_, A_, Bb, C_ = 73.42, 87.31, 110.0, 116.54, 130.81
    a, b = seg(0); mus += tone([D / 2, D, A_], a, b + .3, .5)
    a, b = seg(1); mus += tone([D / 2, D, F_, A_], a, b + .3, .55, vib=.002)
    a, b = seg(2); mus += tone([Bb / 2, Bb, F_ * 2], a, b + .2, .6, att=.2)
    t = seg(1)[0]
    while t < seg(3)[0]:
        drum(t, .9 if t >= seg(2)[0] else .5); t += 60 / 90
    a, b = seg(3); mus += tone([D / 2], a, b, .25, att=1.0)
    a, b = seg(4); mus += tone([D * 2, F_ * 2, A_ * 2], a, seg(5)[1] + .3, .35, vib=.004, att=1.2)
    a, b = seg(5); mus += tone([D, A_, D * 4, F_ * 4], a, b + .3, .45, vib=.004, att=.3); drum(a, 1.2, 70)
    a, b = seg(6); mus += tone([C_ / 2, C_, D * 2], a, b + .2, .55, att=.2)
    t = a
    while t < b: drum(t, 1.0); t += 60 / 120
    drum(a + (b - a) * .48 + .6, 1.6, 60)
    a, b = seg(7); mus += tone([D / 2, D, 92.5, A_, D * 4, 92.5 * 4], a, T + .5, .55, vib=.003, att=.8, rel=1.8)
fade = np.minimum(1, np.minimum(np.arange(n) / SR / 1.0, (n / SR - np.arange(n) / SR) / 1.5))
mus = mus * np.clip(fade, 0, 1); mus = mus / (np.abs(mus).max() + 1e-9) * .22
with wave.open(os.path.join(W, "music.wav"), "w") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mus * 32767).astype(np.int16).tobytes())

# captions: groups of up to 3 words, each shown for its share of the line by length
caps = []
for ln in lines:
    if not ln["text"]: continue
    words = ln["text"].split(); groups = [" ".join(words[j:j + 3]) for j in range(0, len(words), 3)]
    tot = sum(len(g) + 2 for g in groups); t0 = ln["start"]; d = ln["end"] - ln["start"]
    for g in groups:
        t1 = t0 + d * (len(g) + 2) / tot; caps.append((t0, t1, g.upper())); t0 = t1
cd = os.path.join(W, "caps"); os.makedirs(cd, exist_ok=True)
font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
filt = ["hqdn3d=10:8:12:10", "scale=1080:1920:flags=lanczos", "unsharp=5:5:.4", "fps=30"]
for k, (a, b, g) in enumerate(caps):
    p = os.path.join(cd, f"{k:03d}.txt"); open(p, "w").write(g)
    filt.append(f"drawtext=fontfile={font}:textfile={p}:fontsize=74:fontcolor=white:borderw=7:bordercolor=black@0.95"
                f":x=(w-text_w)/2:y=h*0.70:enable='between(t,{a:.2f},{b:.2f})'")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "15", "-pattern_type", "glob", "-i", os.path.join(W, "f_*.png"),
                "-i", os.path.join(W, "narration.wav"), "-i", os.path.join(W, "music.wav"),
                "-filter_complex", f"[0:v]{','.join(filt)}[v];[1:a]aresample=44100,volume=1.6[n];[2:a]volume=1.0[m];[n][m]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]",
                "-map", "[v]", "-map", "[a]", "-t", f"{T:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT], check=True)
print("wrote", OUT)
