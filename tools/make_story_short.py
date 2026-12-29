"""Build a vertical (1080x1920) story Short from a finished long video, following a chart script.

Usage: python3 tools/make_story_short.py SPEC.json OUT.mp4
SPEC: {"long": mp4, "bed": music/sfx wav of the long video (no voice), "voice": kokoro voice, "speed": 0.95,
       "segments": [{"src": seconds in long video, "say": narration, "text": big on-screen line (optional)},
                    {"src": s, "dur": s, "orig": true, "text": ...}  # keep the long video's own sound (dialogue)
                   ],
       "endcard": ["line 1", "line 2"]}
Layout: blurred fill behind a 4:3 picture, big hook text on top, burned-in captions under the picture.
"""
import json, os, sys, subprocess, textwrap, tempfile
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

spec, out = json.load(open(sys.argv[1])), sys.argv[2]
TTS = "/tmp/claude-0/s/805711451866/scratchpad/tts"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SR = 24000
tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
k = Kokoro(os.path.join(TTS, "kokoro.onnx"), os.path.join(TTS, "voices.bin"))
bed, bsr = sf.read(spec["bed"], dtype="float32")
if bed.ndim > 1: bed = bed.mean(1)

def esc(path): return path.replace(":", r"\:")
import re
EMO = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u2764]")
def dt(name, txt, width, size, col, y, bw):
    """one centred drawtext per wrapped line (emoji stripped: the font has none)"""
    out = []
    for j, ln in enumerate(textwrap.wrap(EMO.sub("", txt).strip(), width)):
        p = os.path.join(tmp, f"{name}_{j}.txt"); open(p, "w").write(ln)
        out.append(f"drawtext=fontfile={FONT}:textfile={esc(p)}:fontsize={size}:fontcolor={col}:borderw={bw}:bordercolor=0x140a00:x=(w-text_w)/2:y={y + j * int(size * 1.25)}")
    return ",".join(out)

parts = []
for i, s in enumerate(spec["segments"]):
    src = float(s["src"])
    if s.get("orig"):
        dur = float(s["dur"]); voice = None
    else:
        a, sr = k.create(s["say"], voice=s.get("voice", spec.get("voice", "bm_fable")), speed=spec.get("speed", .95), lang="en-us")
        idx = np.where(np.abs(a) > .01)[0]; a = a[max(0, idx[0] - 600): idx[-1] + 1200]
        voice = a; dur = len(a) / sr + .3
    wav = os.path.join(tmp, f"a{i}.wav")
    if voice is not None:
        b0 = int(src * bsr); seg = bed[b0: b0 + int(dur * bsr)]
        seg = np.interp(np.linspace(0, len(seg) - 1, int(dur * SR)), np.arange(len(seg)), seg) if len(seg) > 1 else np.zeros(int(dur * SR))
        mix = seg * .45; mix[: len(voice)] += voice
        sf.write(wav, np.clip(mix, -1, 1), SR)
        ain = ["-i", wav]
    else:
        ain = ["-ss", f"{src}", "-t", f"{dur}", "-i", spec["long"]]
    vf = ("[0:v]split[a][b];[a]crop=608:1080,scale=1080:1920,boxblur=30:3,eq=brightness=-.12[bg];"
          "[b]crop=1440:1080,scale=1080:810[fg];[bg][fg]overlay=0:520")
    if s.get("text"):
        vf += "," + dt(f"t{i}", s["text"], 18, 84, "0xFFD65A", 150, 7)
    cap = s.get("say") or s.get("caption")
    if cap:
        vf += "," + dt(f"c{i}", cap, 26, 56, "white", 1390, 5)
    vf += ",fps=24,format=yuv420p[v]"
    p = os.path.join(tmp, f"p{i:02d}.mp4")
    amap = "1:a" if voice is not None else "1:a"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{src}", "-t", f"{dur}", "-i", spec["long"], *ain,
                    "-filter_complex", vf, "-map", "[v]", "-map", amap, "-t", f"{dur}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k", p], check=True)
    parts.append(p)

# end card: last picture held, with the next-part promise
e = spec["endcard"]; last = spec["segments"][-1]; src = float(last["src"]) + float(last.get("dur", 2))
p = os.path.join(tmp, "p99.mp4"); dur = 3.2
vf = ("[0:v]trim=end_frame=1,loop=loop=-1:size=1,setpts=N/24/TB,split[a][b];[a]crop=608:1080,scale=1080:1920,boxblur=30:3,eq=brightness=-.2[bg];"
      "[b]crop=1440:1080,scale=1080:810,eq=brightness=-.15[fg];[bg][fg]overlay=0:520,"
      + dt("e1", e[0], 16, 92, "0xFFD65A", 230, 7) + "," + dt("e2", e[1], 22, 68, "white", 1420, 5) + ",fps=24,format=yuv420p[v]")
b0 = int(min(src, len(bed) / bsr - dur) * bsr); sf.write(os.path.join(tmp, "e.wav"), bed[b0: b0 + int(dur * bsr)] * .6, bsr)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{min(src, 200)}", "-i", spec["long"], "-i", os.path.join(tmp, "e.wav"),
                "-filter_complex", vf, "-map", "[v]", "-map", "1:a", "-t", f"{dur}", "-c:v", "libx264", "-crf", "19",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k", p], check=True)
parts.append(p)
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{q}'\n" for q in parts))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
print("wrote", out)
