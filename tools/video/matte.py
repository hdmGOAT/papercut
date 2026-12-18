#!/usr/bin/env python3
"""Cut a person out of footage, no green screen needed (Robust Video Matting, on the GPU).

    tools/audio/.venv-enhance/bin/python tools/video/matte.py footage/me.mp4 footage/me_cut.mov [--from 2] [--to 8] [--fast]

Writes ProRes 4444: the person with background colour cleaned off the edges, plus transparency.
--fast uses the small model. Prints numbers to judge the cut by:
  area jump    biggest frame-to-frame change in how much of the picture is the person. Over 8% usually
               means an arm or the head dropped out for a moment.
  edge jitter  how much the outline shakes against its own motion (0-100). Under 4 looks steady.
  holes        % of the person's inside that is see-through. Should be about 0.
Filming for it: even light, a plain background that doesn't match hair or clothes, a metre or two
in front of it, and little motion blur (shutter 1/100 or faster).
When overlaying with ffmpeg after -ss, start on an exact frame time (n / fps): otherwise the cut-out's
first frame comes slightly late and the first picture is missing the person.
Setup (once): npm run setup cutout. Weights: tools/video/models, from github.com/PeterL1n/RobustVideoMatting (GPL-3.0) release v1.0.0.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--from", dest="a", type=float, default=0)
ap.add_argument("--to", dest="b", type=float)
ap.add_argument("--fast", action="store_true")
a = ap.parse_args()

j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate:stream_side_data=rotation", "-of", "json", a.src],
                              capture_output=True, text=True, check=True).stdout)["streams"][0]
W, H, rate = j["width"], j["height"], j["avg_frame_rate"]
if any(abs(int(s.get("rotation", 0))) == 90 for s in j.get("side_data_list", [])):      # phone clips
    W, H = H, W
weights = HERE / "models" / f"rvm_{'mobilenetv3' if a.fast else 'resnet50'}_fp32.torchscript"
if not weights.exists():
    sys.exit(f"missing {weights}: npm run setup cutout")
dev = "cuda" if torch.cuda.is_available() else "cpu"
net = torch.jit.load(str(weights), map_location=dev).eval()
small = min(1.0, 512 / max(W, H))                      # the model finds the person at ~512 px, then refines at full size

read = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a.a), "-i", a.src] + (["-t", str(a.b - a.a)] if a.b else []) +
                        ["-map", "0:v:0", "-r", rate, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
tmp = Path(a.out).with_suffix(".part.mov")
write = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", rate, "-i", "-",
                          "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "8", "-vendor", "apl0", str(tmp)], stdin=subprocess.PIPE)
rec, n, t0, area, jitter, holes, prev = [None] * 4, 0, time.time(), [], [], [], []
with torch.inference_mode():
    while len(buf := read.stdout.read(W * H * 3)) == W * H * 3:
        x = torch.frombuffer(bytearray(buf), dtype=torch.uint8).to(dev).view(1, H, W, 3).permute(0, 3, 1, 2).float() / 255
        fgr, pha, *rec = net(x, *rec, small)
        write.stdin.write((torch.cat([fgr, pha], 1)[0].clamp(0, 1) * 255).round().byte().permute(1, 2, 0).contiguous().cpu().numpy().tobytes())
        p = F.interpolate(pha, scale_factor=min(1, 640 / W), mode="area")
        area.append(p.mean().item())
        solid = -F.max_pool2d(-(F.avg_pool2d(p, 9, 1, 4) > 0.9).float(), 9, 1, 4)
        holes.append(((p < 0.9) & (solid > 0)).float().sum().item() / max(1, solid.sum().item()))
        prev = (prev + [p])[-3:]
        if len(prev) == 3:
            edge = (F.max_pool2d(p, 5, 1, 2) - -F.max_pool2d(-p, 5, 1, 2)) > 0.5
            jitter.append(((prev[2] - 2 * prev[1] + prev[0]).abs() / 4 * edge).sum().item() / max(1, edge.sum().item()) * 100)
        n += 1
write.stdin.close()
if write.wait() or read.wait() or not n:
    sys.exit("ffmpeg failed")
tmp.rename(a.out)
jump = max((abs(q - p) / max(p, 0.01) * 100 for p, q in zip(area, area[1:])), default=0)
gpu = f", {torch.cuda.max_memory_allocated() / 1e9:.1f} GB GPU memory" if dev == "cuda" else ""
print(f"{a.out}  {n} frames at {n / (time.time() - t0):.0f} fps{gpu}")
print(f"area jump {jump:.1f}%   edge jitter {np.mean(jitter) if jitter else 0:.1f}   holes {np.mean(holes) * 100:.2f}%")
