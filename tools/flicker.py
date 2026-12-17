#!/usr/bin/env python3
"""Measure how restless a video is, so "calm" is a number and not an opinion.

    .venv/bin/python -I tools/flicker.py video.mp4 [--from 2.9] [--to 4] [--box x,y,w,h]   (box: fractions of the frame)

  restless   % of the picture whose brightness changes by more than 5 points (of 100) per frame step,
             averaged over the range. Measure a stretch where nothing is meant to move.
  changes/s  how many times a second the picture changes at all
  swing      % of brightness change that sits at 3 Hz and above, weighted by area (small = calm)
  flashes    most full-area flashes in any one second, WCAG 2.3.1 style: a pair of opposite changes
             of 10%+ relative luminance over 25%+ of the box. Must stay at 3 or fewer.
  glitches   moments when the picture changes and then jumps straight back within 3 drawings: something
             vanished or popped in by mistake. Must be none.
"""
import argparse
import json
import subprocess

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("video")
ap.add_argument("--from", dest="a", type=float, default=0)
ap.add_argument("--to", dest="b", type=float)
ap.add_argument("--box", default="0,0,1,1")
a = ap.parse_args()
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,width,height", "-of", "json", a.video],
                                 capture_output=True, text=True, check=True).stdout)["streams"][0]
num, den = map(int, info["r_frame_rate"].split("/"))
fps, W = num / den, 480
H = round(W * info["height"] / info["width"] / 2) * 2
cmd = ["ffmpeg", "-v", "error", "-ss", str(a.a), "-i", a.video] + (["-t", str(a.b - a.a)] if a.b else []) + ["-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"]
v = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.uint8).reshape(-1, H, W).astype(np.float32) / 255
x, y, w, h = (float(q) for q in a.box.split(","))
v = v[:, int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)]
d = np.abs(np.diff(v, axis=0))
changed = d.mean(axis=(1, 2)) > 0.0015
spec = np.abs(np.fft.rfft(v - v.mean(axis=0), axis=0)) * 2 / len(v)
hz = np.fft.rfftfreq(len(v), 1 / fps)
lum = v.reshape(len(v), -1) ** 2.2                                  # relative luminance, per pixel
step = np.diff(lum, axis=0)
big = np.where((step > 0.1).mean(1) > 0.25, 1, np.where((step < -0.1).mean(1) > 0.25, -1, 0))
flashes, n = 0, int(round(fps))
for i in range(max(1, len(big) - n + 1)):
    s = [q for q in big[i:i + n] if q]
    flashes = max(flashes, sum(p != q for p, q in zip(s, s[1:])) // 2 + (1 if len(s) == 1 else 0) * 0)
keep = [0] + [i + 1 for i in np.flatnonzero(d.mean(axis=(1, 2)) > 0.0015)]      # skip repeated frames
g, glitches, i = v[keep], [], 1
while i < len(g) - 1:
    out = np.abs(g[i] - g[i - 1])
    hit = out > 0.15
    back = next((k for k in (1, 2, 3) if i + k < len(g) and hit.mean() > 0.02 and (np.abs(g[i + k] - g[i - 1])[hit] < 0.08).mean() > 0.7), 0)
    if back:
        glitches.append(round(float(a.a + keep[i] / fps), 2))
    i += back or 1
print(f"restless {(d > 0.05).mean() * 100:5.2f}%   changes/s {changed.sum() / (len(d) / fps):4.1f}   swing {np.sqrt((spec[hz >= 3] ** 2).sum(0)).mean() * 100:5.2f}   flashes {flashes}   glitches {glitches or "none"}")
