"""Cut a vertical 9:16 teaser Short from a finished landscape episode.

usage: python3 tools/make_teaser.py SRC.mp4 START END "TOP TEXT" OUT.mp4 [BOTTOM TEXT]
Layout: blurred full-frame background, the episode scaled to 1440 wide and centre-cropped
to 1080 (keeps 75% of the width), a bold caption on top and a "full episode" banner below.
"""
import subprocess, sys, os, tempfile
from PIL import Image, ImageDraw, ImageFont

src, ss, to, top, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
bottom = sys.argv[6] if len(sys.argv) > 6 else "FULL EPISODE ON OUR CHANNEL!"
W, H = 1080, 1920
F = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines


ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
f1 = ImageFont.truetype(F, 92)
ls = wrap(d, top, f1, W - 120); y = 250
for l in ls:
    tw = d.textlength(l, font=f1)
    d.text(((W - tw) / 2, y), l, font=f1, fill=(255, 221, 40), stroke_width=9, stroke_fill=(30, 20, 60))
    y += 112
f2 = ImageFont.truetype(F, 54)
bw = d.textlength(bottom, font=f2) + 80; bx = (W - bw) / 2; by = 1530
d.rounded_rectangle((bx, by, bx + bw, by + 100), 50, fill=(230, 40, 60))
d.text((bx + 40, by + 18), bottom, font=f2, fill="white")
tmp = tempfile.mkdtemp(); png = os.path.join(tmp, "ov.png"); ov.save(png)

vf = ("[0:v]split[a][b];"
      "[a]scale=-2:1920,crop=1080:1920,boxblur=30:3,eq=brightness=-0.08[bg];"
      "[b]scale=1440:-2,crop=1080:ih[fg];"
      "[bg][fg]overlay=0:(H-h)/2[v1];[v1][1:v]overlay=0:0,format=yuv420p[v]")
dur = to - ss
subprocess.run(["nice", "-n", "19", "ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-t", str(dur), "-i", src,
                "-loop", "1", "-i", png, "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
                "-af", f"afade=t=out:st={dur-0.6}:d=0.6", "-t", str(dur),
                "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-r", "24",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
print(out)
