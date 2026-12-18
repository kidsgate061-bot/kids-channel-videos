"""Voice a story script with the offline Kokoro TTS and write the timing the 3D scenes follow.

Lines may be plain text, {"text","voice"} dicts (dialogue), or {"pause": s} (silent shot).
Usage: python3 tools/narrate.py SCRIPT_JSON OUT_DIR [MODEL_DIR]
Writes OUT_DIR/narration.wav and OUT_DIR/timing.json ([{text, start, end}], seconds).
"""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

script, out = sys.argv[1], sys.argv[2]
md = sys.argv[3] if len(sys.argv) > 3 else "/tmp/claude-0/s/805711451866/scratchpad/tts"
os.makedirs(out, exist_ok=True)
s = json.load(open(script))
k = Kokoro(os.path.join(md, "kokoro.onnx"), os.path.join(md, "voices.bin"))
LEAD, GAP = s.get("lead", .5), s.get("gap", .45)
audio, timing, t = [np.zeros(int(LEAD * 24000))], [], LEAD
for line in s["lines"]:
    # a line is plain text (the narrator), or {"text", "voice", "who"} for a character,
    # or {"pause": seconds} for a silent shot (it still gets its own timing entry, so it gets its own shot)
    if isinstance(line, dict) and line.get("pause"):
        timing.append({"text": "", "start": round(t, 3), "end": round(t + line["pause"], 3)})
        audio.append(np.zeros(int(line["pause"] * 24000))); t += line["pause"]; continue
    voice = s.get("voice", "am_michael")
    if isinstance(line, dict): voice = line.get("voice", voice); line = line["text"]
    a, sr = k.create(line, voice=voice, speed=s.get("speed", 1.0), lang="en-us")
    # trim near-silence at both ends so the timing is tight
    idx = np.where(np.abs(a) > .01)[0]; a = a[max(0, idx[0] - 600): idx[-1] + 1200]
    d = len(a) / sr
    timing.append({"text": line, "start": round(t, 3), "end": round(t + d, 3)})
    audio += [a, np.zeros(int(GAP * sr))]; t += d + GAP
sf.write(os.path.join(out, "narration.wav"), np.concatenate(audio), 24000)
json.dump({"lines": timing, "duration": round(t + 1.2, 3)}, open(os.path.join(out, "timing.json"), "w"), indent=1)
print("narration", round(t, 2), "s")
