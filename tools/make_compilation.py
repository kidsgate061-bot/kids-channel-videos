"""Weekly compilation (a long video, 3+ minutes) plus a custom 1280x720 thumbnail.

Usage: python3 tools/make_compilation.py OUT_DIR "THUMB TEXT" VIDEO1.mp4 VIDEO2.mp4 ...
Writes OUT_DIR/video.mp4 (1920x1080: each vertical Short centred on a blurred copy of itself)
and OUT_DIR/thumbnail.jpg (under 2 MB, as YouTube requires).
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

out, text, vids = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp()
parts = []
for i, v in enumerate(vids):
    p = os.path.join(tmp, f"{i:02d}.mp4"); parts.append(p)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", v, "-filter_complex",
                    "[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:5,eq=brightness=-0.08[bg];"
                    "[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "21", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", p], check=True)
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                "-movflags", "+faststart", os.path.join(out, "video.mp4")], check=True)

# thumbnail: three of the best moments side by side on a blurred backdrop, with a big title
frames = []
for i, v in enumerate(vids[:3]):
    f = os.path.join(tmp, f"t{i}.png")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v],
                               capture_output=True, text=True).stdout)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{dur * .55:.2f}", "-i", v, "-frames:v", "1", f], check=True)
    frames.append(Image.open(f).convert("RGB"))
W, H = 1280, 720
bg = frames[0].resize((W, int(W * frames[0].height / frames[0].width))).crop((0, 300, W, 300 + H)).filter(ImageFilter.GaussianBlur(25))
bg = ImageEnhance.Brightness(bg).enhance(.7)
cw = W // len(frames) - 30
for i, fr in enumerate(frames):
    ch = int(cw * 16 / 9); im = fr.resize((cw, ch)).crop((0, int(ch * .12), cw, int(ch * .12) + 560))
    ImageEnhance.Color(im).enhance(1.35)
    x = 15 + i * (cw + 30); bg.paste(ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.3)).enhance(1.1), (x, 150))
d = ImageDraw.Draw(bg)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 86)
size = 86
while d.textlength(text, font=font) > W - 60 and size > 40:
    size -= 4; font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
tw = d.textlength(text, font=font)
d.rectangle((0, 0, W, 140), fill=(250, 200, 20))
d.text(((W - tw) / 2, 70), text, font=font, fill=(15, 15, 15), anchor="lm")
bg.save(os.path.join(out, "thumbnail.jpg"), quality=88)
print("wrote", out)
