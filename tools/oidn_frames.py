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

from PIL import ImageFilter
def cozy(a):
    """Warm film grade for the cozy stories (GRADE=cozy): soft highlight shoulder, bloom, warm tint, vignette."""
    a = np.maximum(a, 0); a = a * 1.08 / (1 + a * .18)                        # soft shoulder, no clipped skies
    hi = np.clip(a - .75, 0, None); h, w = a.shape[:2]
    b = np.asarray(Image.fromarray((np.clip(hi, 0, 4) * 60).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 90)), np.float32) / 60
    a = a + b * .35
    lum = a @ np.float32([.2126, .7152, .0722]); a = lum[..., None] + (a - lum[..., None]) * 1.12   # a little richer colour
    a = a * np.float32([1.04, 1.0, .93]) + np.float32([.006, .004, 0])                              # golden warmth, lifted shadows
    y, x = np.mgrid[0:h, 0:w]; r = ((x / w - .5) ** 2 + (y / h - .5) ** 2 * .6) * 2.2
    return a * np.clip(1 - r * .35, .6, 1)[..., None]
GRADE = os.environ.get("GRADE")
def srgb(a):
    if GRADE == "cozy": a = cozy(a)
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
