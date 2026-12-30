"""Native vertical (1080x1920) story Short from frames rendered with VERT=1 (tools/tiko3d.py).

Step 1  python3 tools/make_vertical_short.py prep SPEC.json
        voices the narration lines, saves their lengths, and prints the FRAMES= ranges to render
        for each source folder (render them with VERT=1 FRAMES=... at STEP 2, then denoise).
Step 2  python3 tools/make_vertical_short.py build SPEC.json OUT.mp4

SPEC: {"long": the finished 16:9 mp4 (for the characters' own lines), "bed": music wav,
       "dirs": {"a": frames folder, "b": ...}, "voice", "speed",
       "segments": [{"src": s, "dir": "a", "say": narration, "text": big hook line (optional)},
                    {"src": s, "dir": "b", "dur": s, "orig": true, "caption": "..."}],
       "endcard": ["line 1", "line 2"]}
"""
import json, os, re, sys, glob, subprocess, textwrap, tempfile
import numpy as np, soundfile as sf

mode, specp = sys.argv[1], sys.argv[2]
spec = json.load(open(specp)); prep = specp.replace(".json", ".prep.json")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"; SR = 24000; FPS = 24
work = os.path.join(os.path.dirname(spec["long"]), "vshort_" + os.path.basename(specp).replace(".json", ""))
os.makedirs(work, exist_ok=True)

def fr(t): return int(t * FPS) + 1

if mode == "prep":
    from kokoro_onnx import Kokoro
    k = Kokoro("/tmp/claude-0/s/805711451866/scratchpad/tts/kokoro.onnx", "/tmp/claude-0/s/805711451866/scratchpad/tts/voices.bin")
    durs, ranges = [], {}
    for i, s in enumerate(spec["segments"]):
        if s.get("orig"): d = float(s["dur"])
        else:
            a, _ = k.create(s["say"], voice=spec.get("voice", "bm_fable"), speed=spec.get("speed", .95), lang="en-us")
            idx = np.where(np.abs(a) > .01)[0]; a = a[max(0, idx[0] - 600): idx[-1] + 1200]
            sf.write(os.path.join(work, f"v{i}.wav"), a, SR); d = len(a) / SR + .3
        durs.append(d); ranges.setdefault(s.get("dir", "a"), []).append(f"{fr(s['src'])}-{fr(s['src'] + d) + 2}")
    last = spec["segments"][-1]; ranges[last.get("dir", "a")].append(f"{fr(last['src'] + durs[-1])}-{fr(last['src'] + durs[-1]) + 2}")
    json.dump({"durs": durs, "ranges": ranges}, open(prep, "w"), indent=1)
    print("total", round(sum(durs) + 2.6, 1), "s")
    for d, r in ranges.items(): print(d, "FRAMES=" + ",".join(r))
    sys.exit()

P = json.load(open(prep)); durs = P["durs"]
bed, bsr = sf.read(spec["bed"], dtype="float32")
if bed.ndim > 1: bed = bed.mean(1)
EMO = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u2764]")
def esc(p): return p.replace(":", r"\:")
def dt(name, txt, width, size, col, y, box=False):
    out = []
    for j, ln in enumerate(textwrap.wrap(EMO.sub("", txt).strip(), width)):
        p = os.path.join(work, f"{name}_{j}.txt"); open(p, "w").write(ln)
        b = ":box=1:boxcolor=black@0.35:boxborderw=14" if box else ""
        out.append(f"drawtext=fontfile={FONT}:textfile={esc(p)}:fontsize={size}:fontcolor={col}:borderw=6:bordercolor=0x140a00{b}"
                   f":x=(w-text_w)/2:y={y + j * int(size * 1.3)}")
    return ",".join(out)
def frames(d, t0, t1):
    fs = sorted(glob.glob(os.path.join(spec["dirs"][d], "f_*.png")))
    sel = [f for f in fs if fr(t0) - 1 <= int(os.path.basename(f)[2:-4]) <= fr(t1) + 1]
    assert sel, (d, t0, t1)
    return sel
def clip(i, d, t0, dur, vf_extra, wav, out, hold=False):
    fs = frames(d, t0, t0 + dur)
    if hold: fs = fs[-1:]
    lst = os.path.join(work, f"l{i}.txt")
    open(lst, "w").write("".join(f"file '{f}'\nduration {2 / FPS}\n" for f in fs) + f"file '{fs[-1]}'\n")
    vf = "scale=1080:1920:flags=lanczos,minterpolate=fps=24:mi_mode=blend" + ("," + vf_extra if vf_extra else "") + ",format=yuv420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-vf", vf,
                    "-map", "0:v", "-map", "1:a", "-t", f"{dur}", "-r", "24", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k", out], check=True)

parts = []
for i, s in enumerate(spec["segments"]):
    d = durs[i]; wav = os.path.join(work, f"a{i}.wav")
    if s.get("orig"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{s['src']}", "-t", f"{d}", "-i", spec["long"], "-vn", "-ac", "1", "-ar", str(SR), wav], check=True)
    else:
        v, _ = sf.read(os.path.join(work, f"v{i}.wav"), dtype="float32"); b0 = int(s["src"] * bsr)
        seg = bed[b0: b0 + int(d * bsr)]; seg = np.interp(np.linspace(0, len(seg) - 1, int(d * SR)), np.arange(len(seg)), seg)
        mix = seg * .45; mix[: len(v)] += v; sf.write(wav, np.clip(mix, -1, 1), SR)
    vf = []
    if s.get("text"): vf.append(dt(f"t{i}", s["text"], 16, 92, "0xFFD65A", 280))
    cap = s.get("say") or s.get("caption")
    if cap: vf.append(dt(f"c{i}", cap, 24, 58, "white", 1240, box=True))
    p = os.path.join(work, f"p{i:02d}.mp4"); clip(i, s.get("dir", "a"), s["src"], d, ",".join(vf), wav, p); parts.append(p)
# end card: hold the last picture, darkened, with the next-part promise
last = spec["segments"][-1]; t = last["src"] + durs[-1]; e = spec["endcard"]; dur = 2.6
wav = os.path.join(work, "ae.wav"); b0 = int(min(t, len(bed) / bsr - dur) * bsr); sf.write(wav, bed[b0: b0 + int(dur * bsr)] * .6, bsr)
p = os.path.join(work, "p99.mp4"); img = frames(last.get("dir", "a"), t - .3, t)[-1]
vf = "scale=1080:1920:flags=lanczos,eq=brightness=-.18," + dt("e1", e[0], 16, 96, "0xFFD65A", 700) + "," + dt("e2", e[1], 22, 72, "white", 1050) + ",format=yuv420p"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "24", "-i", img, "-i", wav, "-vf", vf, "-map", "0:v", "-map", "1:a",
                "-t", f"{dur}", "-r", "24", "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k", p], check=True)
parts.append(p)
lst = os.path.join(work, "all.txt"); open(lst, "w").write("".join(f"file '{q}'\n" for q in parts))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", sys.argv[3]], check=True)
print("wrote", sys.argv[3])
