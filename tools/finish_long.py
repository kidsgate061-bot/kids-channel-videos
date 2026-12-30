"""Finish a long-form 16:9 Small But Brave episode: original synthesized score by mood, sound effects, rain ambience, voices.

Usage: python3 tools/finish_long.py WORK_DIR OUT_MP4 [SRC_FPS=12]
WORK_DIR holds f_*.png (every 2nd frame of a 24 fps scene), narration.wav, timing.json and cues.json.
Everything audible except the voices is synthesized here: fully original.
"""
import json, os, subprocess, sys, wave
import numpy as np

W, OUT = sys.argv[1], sys.argv[2]
SRC_FPS = sys.argv[3] if len(sys.argv) > 3 else "12"
cues = json.load(open(os.path.join(W, "cues.json"))); T = cues["duration"]; SR = 44100
n = int((T + 1) * SR); tt = np.arange(n) / SR
rng = np.random.RandomState(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def put(buf, sig, t, v=1.0):
    s = int(t * SR); e = min(len(buf), s + len(sig))
    if 0 <= s < len(buf): buf[s:e] += sig[: e - s] * v

def env_ad(k, a=.005, d=1.0):
    x = np.arange(k) / SR
    return np.minimum(1, x / a) * np.exp(-x / d)

def pluck(f, dur=.6, bright=1.0):
    k = int(dur * SR); x = np.arange(k) / SR
    w = sum(a * np.sin(2 * np.pi * f * h * x) * np.exp(-x * (3 + h * 2.5 / bright)) for h, a in ((1, 1), (2, .5), (3, .25), (4, .12)))
    return w * np.minimum(1, x * 400)

def strings(f, dur, att=.9, rel=1.0):
    """Soft string section: detuned saws, low-passed, slow vibrato."""
    k = int(dur * SR); x = np.arange(k) / SR; w = np.zeros(k)
    for d in (-.004, 0, .005):
        ph = np.cumsum(f * (1 + d) * (1 + .003 * np.sin(2 * np.pi * 5.2 * x))) / SR; w += 2 * (ph % 1) - 1
    w = np.convolve(w, np.ones(24) / 24, "same")
    return w * np.clip(np.minimum(1, x / att) * np.minimum(1, (dur - x) / rel), 0, 1) * .5

def musicbox(f, dur=1.8):
    k = int(dur * SR); x = np.arange(k) / SR
    return (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * f * 3.01 * x) * np.exp(-x * 6)) * np.exp(-x * 2.2) * np.minimum(1, x * 900)

def pad(f, dur, att=.4, rel=.6):
    k = int(dur * SR); x = np.arange(k) / SR
    w = sum(np.sin(2 * np.pi * f * m * x + .3 * np.sin(2 * np.pi * .3 * x)) / (i + 1) for i, m in enumerate((1, 2, 1.5, 3)))
    e = np.minimum(1, x / att) * np.minimum(1, (dur - x) / rel)
    return w * np.clip(e, 0, 1)

def kick(f0=60):
    k = int(.35 * SR); x = np.arange(k) / SR
    return np.sin(2 * np.pi * (f0 * x + 90 * (1 - np.exp(-x * 30)) / 30)) * np.exp(-x * 9)

def snare():
    k = int(.2 * SR); x = np.arange(k) / SR
    return (rng.randn(k) * .6 + np.sin(2 * np.pi * 190 * x) * .5) * np.exp(-x * 18)

def hat():
    k = int(.05 * SR); return rng.randn(k) * np.exp(-np.arange(k) / SR * 80) * .4

# ------------------------------------------------------------------ score by mood
MOOD = {   # (bpm, chord roots/qualities as midi triads, style)
    "storm":   (80, [[50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 49, 52]], "drone"),
    "theme":   (112, [[60, 64, 67], [67, 71, 74], [57, 60, 64], [65, 69, 72]], "fanfare"),
    "happy":   (112, [[60, 64, 67], [67, 71, 74], [57, 60, 64], [65, 69, 72]], "bounce"),
    "tense":   (96, [[57, 60, 64], [57, 60, 65], [56, 59, 64], [57, 60, 64]], "pulse"),
    "sad":     (66, [[57, 60, 64], [53, 57, 60], [48, 52, 55], [52, 55, 59]], "piano"),
    "hope":    (84, [[53, 57, 60], [55, 59, 62], [57, 60, 64], [60, 64, 67]], "rise"),
    "action":  (132, [[50, 53, 57], [46, 50, 53], [48, 52, 55], [50, 53, 57]], "drive"),
    "triumph": (104, [[60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67]], "fanfare"),
    "funny":   (140, [[60, 64, 67], [62, 65, 69], [64, 67, 71], [65, 69, 72]], "bounce"),
    "sneaky":  (92, [[57, 60, 64], [58, 61, 65], [57, 60, 64], [56, 59, 63]], "pizz"),
    "cozy":    (76, [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]], "rise"),
    "tender":  (70, [[53, 57, 60], [60, 64, 67], [57, 60, 64], [55, 59, 62]], "piano"),
}
RICH = cues.get("rich", False)
mus = np.zeros(n)
moods = sorted(cues["moods"]) + [[T + .5, "end"]]
for (a, m), (b, _) in zip(moods, moods[1:]):
    bpm, chords, style = MOOD[m]; beat = 60 / bpm; seg = np.zeros(n); t = a; i = 0
    while t < b:
        ch = chords[(i // 8) % 4]; root = ch[0]
        if style in ("drone", "pulse") and i % 8 == 0:
            put(seg, pad(hz(root - 24), beat * 8 + .5), t, .5); put(seg, pad(hz(ch[2] - 12), beat * 8 + .5), t, .18)
        if style == "pulse": put(seg, pluck(hz(root - 12), .25), t, .35 if i % 2 == 0 else .2); put(seg, kick(50), t, .25 if i % 4 == 0 else 0)
        if style == "drone" and i % 4 == 0: put(seg, kick(45), t, .35)
        if style in ("bounce", "fanfare"):
            put(seg, pluck(hz(root - 12), .4), t, .35 if i % 2 == 0 else 0)
            put(seg, pluck(hz(ch[[0, 1, 2, 1][i % 4]]), .35, 1.6), t + (beat / 2 if style == "bounce" else 0), .22)
            if i % 4 == 0: put(seg, kick(70), t, .3)
            if i % 4 == 2: put(seg, snare(), t, .15)
            put(seg, hat(), t + beat / 2, .5)
            if style == "fanfare" and i % 8 == 0:
                for nt in ch: put(seg, pad(hz(nt + 12), beat * 7.5, .05, .8), t, .08)
        if style in ("piano", "rise"):
            if i % 8 == 0: put(seg, pluck(hz(root - 12), 3.5, .7), t, .35)
            put(seg, pluck(hz(ch[[0, 1, 2, 1, 2, 0, 1, 2][i % 8]] + (12 if style == "rise" and i // 8 % 4 >= 2 else 0)), 1.6, .7), t, .18)
            if style == "rise" and i % 8 == 0: put(seg, pad(hz(ch[2]), beat * 8, 1.0, 1.0), t, .06)
        if style == "drive":
            put(seg, pluck(hz(root - 12), .18), t, .35); put(seg, pluck(hz(root - 12), .18), t + beat / 2, .25)
            if i % 2 == 0: put(seg, kick(55), t, .45)
            if i % 4 == 2: put(seg, snare(), t, .3)
            put(seg, hat(), t + beat / 2, .7)
            if i % 8 == 0: put(seg, pad(hz(ch[1]), beat * 8, .3, .5), t, .12)
        if style == "pizz":
            line = [0, None, 3, None, 4, 3, None, 0]
            if line[i % 8] is not None: put(seg, pluck(hz(root - 12 + line[i % 8]), .2, .6), t, .4)
            if i % 4 == 0: put(seg, pluck(hz(root - 24), .3, .5), t, .3)
        if RICH and style in ("piano", "rise", "drone") and i % 8 == 0:      # warm strings under every chord
            for nt in ch: put(seg, strings(hz(nt), beat * 8 + .6), t, .07)
            put(seg, strings(hz(root - 12), beat * 8 + .6), t, .08)
        if RICH and m in ("tender", "cozy", "hope") and i % 2 == 0:          # music box melody from the chord
            mel = [2, 1, 0, 1, 2, 2, 1, 0][(i // 2) % 8]
            put(seg, musicbox(hz(ch[mel] + 24)), t, .1 if m != "hope" else .13)
        t += beat; i += 1
    s0, s1 = int(a * SR), min(n, int(b * SR) + int(.4 * SR))
    fade = np.ones(s1 - s0); f = min(len(fade) // 2, int(.4 * SR)); fade[:f] = np.linspace(0, 1, f); fade[-f:] = np.linspace(1, 0, f)
    mus[s0:s1] += seg[s0:s1] * fade
mus = mus / (np.abs(mus).max() + 1e-9) * .2

# ------------------------------------------------------------------ sound effects + rain bed
def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i in range(0, len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y
def lp_fast(x, k):   # moving average low-pass (vectorized)
    c = np.cumsum(np.insert(x, 0, 0)); y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(k - 1)])
def fx(kind):
    if kind == "thunder":
        k = int(3.5 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 60) * 6
        return nz * (np.minimum(1, x / .02) * np.exp(-x / 1.1)) + np.sin(2 * np.pi * 38 * x) * np.exp(-x / 1.5) * .5
    if kind == "splash":
        k = int(1.0 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 8)
        return nz * np.minimum(1, x / .01) * np.exp(-x / .25) * .8
    if kind == "whoosh":
        k = int(.8 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 6) * 2
        return nz * np.sin(np.pi * x / .8) ** 2
    if kind == "boing":
        k = int(.7 * SR); x = np.arange(k) / SR; f = 180 + 260 * np.exp(-x * 6) + 25 * np.sin(2 * np.pi * 14 * x)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 4) * .7
    if kind == "bonk":
        k = int(.5 * SR); x = np.arange(k) / SR
        return (np.sin(2 * np.pi * 120 * x) + .5 * np.sin(2 * np.pi * 310 * x)) * np.exp(-x * 14) + rng.randn(k) * np.exp(-x * 90) * .4
    if kind == "rumble":
        k = int(5.5 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 120) * 9
        return nz * np.minimum(1, x / .3) * np.minimum(1, (5.5 - x) / 1.0) * (.7 + .3 * np.sin(2 * np.pi * 2.2 * x))
    if kind == "water":
        k = int(4.0 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 20)
        return nz * .35 * (.6 + .4 * np.sin(2 * np.pi * 3 * x + rng.rand())) * np.minimum(1, x / .5) * np.minimum(1, (4 - x) / 1)
    if kind == "buzz":
        k = int(2.5 * SR); x = np.arange(k) / SR; ph = np.cumsum(230 + 20 * np.sin(2 * np.pi * 6 * x)) / SR
        return (2 * (ph % 1) - 1) * .25 * (.6 + .4 * np.sin(2 * np.pi * 30 * x)) * np.minimum(1, (2.5 - x) / .3)
    if kind == "stomp":
        k = int(.6 * SR); x = np.arange(k) / SR
        return (np.sin(2 * np.pi * (45 * x + 40 * (1 - np.exp(-x * 25)) / 25)) * np.exp(-x * 7) + lp_fast(rng.randn(k), 30) * 2 * np.exp(-x * 12)) * .9
    if kind == "roar":
        k = int(2.2 * SR); x = np.arange(k) / SR; f = 85 + 25 * np.sin(2 * np.pi * .8 * x) + 8 * rng.randn(k).cumsum() / np.sqrt(k)
        ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
        g = saw * (.6 + .4 * np.sin(2 * np.pi * 23 * x)) + lp_fast(rng.randn(k), 10) * 1.5
        return g * np.minimum(1, x / .15) * np.minimum(1, (2.2 - x) / .6) * .6
    if kind == "gulp":
        k = int(.35 * SR); x = np.arange(k) / SR; f = 420 * np.exp(-x * 7) + 90
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / .35) * .8
    if kind == "honk":
        k = int(.45 * SR); x = np.arange(k) / SR
        sq = np.sign(np.sin(2 * np.pi * 392 * x)) + np.sign(np.sin(2 * np.pi * 494 * x))
        return lp_fast(sq, 6) * .25 * np.minimum(1, x / .01) * np.minimum(1, (.45 - x) / .05)
    if kind == "flap":
        k = int(.7 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 12) * 3
        return nz * (np.sin(2 * np.pi * 11 * x) > .3) * np.minimum(1, (.7 - x) / .2) * .6
    if kind == "steam":
        k = int(1.2 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 4)
        return nz * .5 * np.minimum(1, x / .03) * np.exp(-x / .6)
    if kind == "vroom":
        k = int(1.6 * SR); x = np.arange(k) / SR; f = 55 + 70 * x / 1.6 + 6 * np.sin(2 * np.pi * 9 * x)
        ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
        return lp_fast(saw, 20) * .7 * np.minimum(1, x / .1) * np.minimum(1, (1.6 - x) / .4)
    if kind == "snore":
        k = int(1.1 * SR); x = np.arange(k) / SR; ph = np.cumsum(70 + 30 * x) / SR
        return (lp_fast(rng.randn(k), 30) * 3 + (2 * (ph % 1) - 1) * .3) * np.sin(np.pi * x / 1.1) ** 2 * .5
    if kind == "chime":
        k = int(2.5 * SR); x = np.arange(k) / SR
        return sum(np.sin(2 * np.pi * f * x) * np.exp(-x * (2 + j)) * a for j, (f, a) in enumerate(((1046, .5), (1318, .35), (1568, .3), (2093, .15)))) * .6
    if kind == "bell":
        k = int(1.6 * SR); x = np.arange(k) / SR
        return (np.sin(2 * np.pi * 880 * x) + .6 * np.sin(2 * np.pi * 2210 * x) + .3 * np.sin(2 * np.pi * 3520 * x)) * np.exp(-x * 3) * .45
    if kind == "hammer":
        k = int(.35 * SR); x = np.arange(k) / SR
        return (np.sin(2 * np.pi * 420 * x) * np.exp(-x * 30) + rng.randn(k) * np.exp(-x * 60) * .5) * .8
    if kind == "pop":
        k = int(.2 * SR); x = np.arange(k) / SR; f = 600 * np.exp(-x * 20) + 200
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 25) * .7
    if kind == "caw":
        k = int(.45 * SR); x = np.arange(k) / SR; f = 520 + 120 * np.sin(np.pi * x / .45)
        ph = np.cumsum(f) / SR; saw = 2 * (ph % 1) - 1
        return lp_fast(saw + rng.randn(k) * .6, 5) * np.sin(np.pi * x / .45) ** .5 * .45
    if kind == "creak":
        k = int(1.2 * SR); x = np.arange(k) / SR; f = 90 + 40 * np.sin(2 * np.pi * .7 * x)
        ph = np.cumsum(f) / SR
        return (2 * (ph % 1) - 1) * (np.sin(2 * np.pi * 28 * x) > 0) * np.sin(np.pi * x / 1.2) * .25
    if kind == "wind":
        k = int(4.0 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 25) * 5
        return nz * (.5 + .5 * np.sin(2 * np.pi * .35 * x)) * np.minimum(1, x / .8) * np.minimum(1, (4 - x) / 1.0) * .6
    if kind == "step":
        k = int(.22 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 10)
        return nz * (rng.rand(k) > .55) * np.exp(-x * 22) * .45
    if kind == "blanket":
        k = int(.7 * SR); x = np.arange(k) / SR; nz = lp_fast(rng.randn(k), 10) * 2
        return nz * np.sin(np.pi * x / .7) ** 2 * .5
    if kind == "sniff":
        k = int(.5 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 3)
        return nz * (np.sin(2 * np.pi * 6 * x) > 0) * np.sin(np.pi * x / .5) * .25
    if kind == "crunch":
        k = int(.3 * SR); x = np.arange(k) / SR; nz = rng.randn(k) - lp_fast(rng.randn(k), 6)
        return nz * (rng.rand(k) > .7) * np.exp(-x * 12) * .6
    if kind == "birds":
        k = int(2.0 * SR); out = np.zeros(k)
        for j in range(4):
            s0 = int(rng.rand() * 1.4 * SR); m = int(.12 * SR); x = np.arange(m) / SR
            f = 2600 + 900 * np.sin(2 * np.pi * (14 + 6 * rng.rand()) * x)
            out[s0:s0 + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * x / .12) * .25
        return out
    return np.zeros(10)
sfxb = np.zeros(n)
for t, kind in cues["sfx"]:
    put(sfxb, fx(kind), t, {"thunder": .55, "rumble": .5, "water": .6}.get(kind, .5))
rain = lp_fast(rng.randn(n), 3) * .9 - lp_fast(rng.randn(n), 40) * .3
rmask = np.zeros(n)
moodt = dict((m, a) for a, m in cues["moods"])
spans = cues.get("rain")
if spans is None:   # Ep1 (older cues file): storm in the hook and from the storm cue to the triumph
    spans = [(0, moodt["theme"]), (56.8, moodt["triumph"] + 2.5)]
for a, b in spans:
    s0, s1 = int(a * SR), int(b * SR); rmask[s0:s1] = 1
rmask = lp_fast(rmask, int(.5 * SR))
sfxb += rain * rmask * .05
def bedmask(a, b):
    m = np.zeros(n); m[int(a * SR):min(n, int(b * SR))] = 1; return lp_fast(m, int(.4 * SR))
for a, b, kind in cues.get("amb", []):
    if kind == "fire":     # crackle + low roar
        roar = lp_fast(rng.randn(n), 80) * 2.5
        crk = np.zeros(n); idx = rng.rand(n) > .9993
        crk[idx] = rng.randn(idx.sum()) * 3; crk = crk - lp_fast(crk, 3)
        sfxb += (roar * .05 + crk * .06) * bedmask(a, b)
    if kind == "wind":     # soft winter air
        w = lp_fast(rng.randn(n), 40) * 4; sw = .6 + .4 * np.sin(2 * np.pi * .12 * np.arange(n) / SR)
        sfxb += w * sw * .06 * bedmask(a, b)
    if kind == "storm":    # howling blizzard
        w = lp_fast(rng.randn(n), 18) * 4; sw = .5 + .5 * np.sin(2 * np.pi * .3 * np.arange(n) / SR)
        sfxb += w * sw * .09 * bedmask(a, b)

with wave.open(os.path.join(W, "bed.wav"), "w") as f:
    bed = np.clip(mus + sfxb, -1, 1)
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((bed * 32767).astype(np.int16).tobytes())

# Free voice polish (owner: free tools only): warmer tone, gentle compression, soft room so Kokoro sounds less dry.
VOICE = "" if os.environ.get("RAWVOICE") else "highpass=f=70,equalizer=f=180:t=q:w=1.2:g=2.5,equalizer=f=3200:t=q:w=1.5:g=-2,deesser=i=0.3,acompressor=threshold=0.12:ratio=2.5:attack=15:release=200:makeup=1.3,aecho=0.85:0.5:38|71:0.16|0.09,"
PAINT = "" if os.environ.get("NOPAINT") else "bilateral=sigmaS=4:sigmaR=0.08:planes=7,split[pb][pg];[pg]gblur=sigma=22[pl];[pb][pl]blend=all_mode=softlight:all_opacity=0.45,eq=saturation=1.15:brightness=0.02:contrast=1.04,colorbalance=rh=.02:bh=-.03,vignette=PI/7,"
flt = "hqdn3d=6:5:8:7,scale=1920:1080:flags=lanczos," + PAINT + "unsharp=5:5:.4," + ("" if SRC_FPS == "24" else "minterpolate=fps=24:mi_mode=blend,") + "format=yuv420p"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", SRC_FPS, "-pattern_type", "glob", "-i", os.path.join(W, "f_*.png"),
                "-i", os.path.join(W, "narration.wav"), "-i", os.path.join(W, "bed.wav"),
                "-filter_complex", f"[0:v]{flt}[v];[1:a]aresample=44100," + VOICE + "volume=1.7,asplit=2[n][nk];[2:a]volume=1.0[m];"
                                   "[m][nk]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[md];[n][md]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]",
                "-map", "[v]", "-map", "[a]", "-t", f"{T:.2f}", "-c:v", "libx264", "-crf", "21", "-preset", "medium",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("wrote", OUT)
