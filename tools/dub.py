"""Dub a finished episode into another language, keeping the picture and the shot timing.

Each translated line is voiced with a native Kokoro voice and fitted into the slot the English line had
(its start up to the next line's start), sped up a little when it runs long, so the talk animation,
the cuts and the music still match. Lines missing from the translation (silent shots) stay silent.

Usage: python3 tools/dub.py SCRIPT_JSON TRANS_JSON LANG WORK_DIR SRC_MP4 OUT_MP4
  LANG: es | hi | pt
  WORK_DIR: the episode's work dir (timing.json and bed.wav from finish_long.py)
  SRC_MP4: the finished English episode (its video stream is copied as is)
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

script, trans, lang, W, src, out = sys.argv[1:7]
MD = "/tmp/claude-0/s/805711451866/scratchpad/tts"
VOICES = {  # role -> (voice, speed factor)
    "es": {"narrator": ("em_alex", 1.0), "tiko": ("ef_dora", 1.08), "bo": ("em_santa", .95), "snap": ("em_alex", 1.12), "grumble": ("em_santa", .82)},
    "hi": {"narrator": ("hf_beta", 1.0), "tiko": ("hf_alpha", 1.08), "bo": ("hm_omega", .95), "snap": ("hm_psi", 1.1), "grumble": ("hm_omega", .8)},
    "pt": {"narrator": ("pm_alex", 1.0), "tiko": ("pf_dora", 1.08), "bo": ("pm_santa", .95), "snap": ("pm_alex", 1.12), "grumble": ("pm_santa", .82)},
}[lang]
LCODE = {"es": "es", "hi": "hi", "pt": "pt-br"}[lang]
s = json.load(open(script)); tr = json.load(open(trans)); tm = json.load(open(os.path.join(W, "timing.json")))
L = tm["lines"]; T = tm["duration"] + 1.5
k = Kokoro(os.path.join(MD, "kokoro.onnx"), os.path.join(MD, "voices.bin"))
base = s.get("speed", .92); SR = 24000
nar = np.zeros(int((T + 2) * SR)); long_ = []
for i, line in enumerate(s["lines"]):
    lid = line.get("id") if isinstance(line, dict) else None
    if lid not in tr: continue
    role = line.get("who") or "narrator"; voice, f = VOICES.get(role, VOICES["narrator"])
    slot = (L[i + 1]["start"] if i + 1 < len(L) else T) - L[i]["start"] - .12
    sp = base * f
    for _ in range(4):
        a, _sr = k.create(tr[lid], voice=voice, speed=min(sp, 1.5), lang=LCODE)
        idx = np.where(np.abs(a) > .01)[0]; a = a[max(0, idx[0] - 600): idx[-1] + 1200]
        if len(a) / SR <= slot or sp >= 1.5: break
        sp = sp * (len(a) / SR) / slot * 1.03
    if len(a) / SR > slot: long_.append((lid, round(len(a) / SR - slot, 2)))
    s0 = int(L[i]["start"] * SR); nar[s0:s0 + len(a)] += a[: len(nar) - s0]
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
nw = os.path.splitext(out)[0] + "_narration.wav"; sf.write(nw, nar, SR)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-i", nw, "-i", os.path.join(W, "bed.wav"),
                "-filter_complex", "[1:a]aresample=44100,volume=1.7,asplit=2[n][nk];[2:a]volume=1.0[m];"
                "[m][nk]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[md];[n][md]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out], check=True)
print("wrote", out, "| lines over their slot:", long_ or "none")
