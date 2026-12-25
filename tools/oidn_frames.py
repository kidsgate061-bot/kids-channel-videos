"""Denoise Blender multilayer EXR frames (DN=1 renders) with Intel OIDN, writing sRGB PNGs.
Usage: python3 tools/oidn_frames.py DIR [--keep]   (f_0001.exr -> f_0001.png, EXR emptied; skips done frames)"""
import sys, os, glob, numpy as np, OpenEXR, pyoidn
from PIL import Image

def chans(path):
    with OpenEXR.File(path, separate_channels=True) as f:
        return {k: np.asarray(v.pixels, dtype=np.float32) for k, v in f.parts[0].channels.items()}

def pick(c, *names):
    for n in names:
        for a, b2, c3 in (("R", "G", "B"), ("X", "Y", "Z")):
            keys = [k for k in c if k.endswith(n + "." + a)]
            if keys:
                b = keys[0][:-2]; return np.dstack([c[b + "." + a], c[b + "." + b2], c[b + "." + c3]])
    raise KeyError(names)

def srgb(a):
    a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)

def run(d, keep=False):
    for ex in sorted(glob.glob(os.path.join(d, "f_*.exr"))):
        png = ex[:-4] + ".png"
        if os.path.exists(png) or os.path.getsize(ex) == 0: continue
        try: c = chans(ex)
        except Exception as e: print("skip", ex, e); continue  # frame still being written
        col = pick(c, "Combined"); alb = pick(c, "Denoising Albedo"); nrm = pick(c, "Denoising Normal")
        out = pyoidn.denoise(np.ascontiguousarray(col), np.ascontiguousarray(np.clip(alb, 0, 1)),
                             np.ascontiguousarray(np.clip(nrm, -1, 1)), hdr=True)
        Image.fromarray((srgb(out) * 255 + .5).astype(np.uint8)).save(png + ".tmp.png"); os.replace(png + ".tmp.png", png)
        if not keep: open(ex, "w").close()  # keep an empty placeholder so a resumed Blender render skips this frame

if __name__ == "__main__":
    run(sys.argv[1], "--keep" in sys.argv)
