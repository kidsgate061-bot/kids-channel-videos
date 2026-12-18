#!/bin/sh
# Strong spatial denoise for low-sample Cycles frames (no OIDN in this Blender build).
# Usage: tools/denoise_frames.sh WORK_DIR   (keeps originals in WORK_DIR/orig)
W=$1; mkdir -p "$W/orig"; for f in "$W"/f_*.png; do [ -e "$W/orig/$(basename $f)" ] || cp "$f" "$W/orig/"; done
ls "$W"/orig/f_*.png | xargs -P4 -I{} sh -c 'ffmpeg -y -loglevel error -i {} -vf "median=radius=2,nlmeans=s=14:p=7:r=21,unsharp=5:5:.6" "'"$W"'/$(basename {})"'
