"""Print pass for tools/blend renders: puts the fill pass and the line pass back together
the way ink on paper would, so the frame stops looking like a clean CG render.

  - misregistration: the fill plate sits a few pixels off the line plate (fills bleed
    past lines on one side, leave paper on the other), and wanders by a pixel on ink frames
  - paper: a fixed fibre texture, the sheet everything is printed on
  - grain: changes on ink frames only, stronger in mid and dark tones than in highlights

Called by scene.py with a job file; settings come from the scene's "print" block (each effect
is off unless given; tools/blend/looks/printed.json is a starting point):
  "print": {"misreg": [3, -2], "jitter": 0.8, "paper": 0.06, "grain": 0.05, "seed": 3,
            "dither": {"levels": 5, "cell": 2}}
  - dither (optional): ordered 4x4 Bayer dither to `levels` per channel, each dither
    pixel `cell` px at 1080p. Paper texture and grain then show as a dot pattern, even
    on plain white.
  "print": false   # plain composite, no print effects
Pixel amounts are at 1080p and scale with the render size.
"""
import json
import sys

import numpy as np
from PIL import Image

job = json.load(open(sys.argv[1]))
P = job["print"]
OFF = P is False
P = {} if OFF else P
MIS = P.get("misreg", [0, 0])         # every effect is 0 unless the scene (or its look) asks for it
JIT = P.get("jitter", 0)
PAPER = P.get("paper", 0)
GRAIN = P.get("grain", 0)
SEED = P.get("seed", 3)
STEP = job["ink_step"]
DITHER = P.get("dither")
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 + 1 / 32


def dither(img, levels, cell):
    h, w = img.shape[:2]
    th = np.tile(BAYER, (h // (4 * cell) + 1, w // (4 * cell) + 1))
    th = np.repeat(np.repeat(th, cell, 0), cell, 1)[:h, :w, None]
    n = levels - 1
    return np.floor(img * n + th) / n


def noise_field(h, w, cells, rng):
    """Smooth value noise: random grid of `cells` across the width, bicubic up."""
    gh, gw = max(2, round(cells * h / w)), max(2, cells)
    g = rng.random((gh, gw), dtype=np.float32)
    return np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), np.float32)


def paper_texture(h, w, s):
    """Fixed sheet: soft blotches, horizontal-ish fibres, fine tooth. Mean 0, ~unit range."""
    rng = np.random.default_rng(SEED)
    blot = noise_field(h, w, 9, rng) - 0.5
    fib = np.asarray(Image.fromarray(rng.random((max(2, h // max(1, round(3 * s))), max(2, w // max(1, round(40 * s)))),
                                                dtype=np.float32)).resize((w, h), Image.BICUBIC), np.float32) - 0.5
    tooth = rng.random((h, w), dtype=np.float32) - 0.5
    t = 0.5 * blot + 0.35 * fib + 0.25 * tooth
    return t / (np.abs(t).max() + 1e-6)


def shift(img, dx, dy):
    """Integer shift with edge pixels repeated (no wrap)."""
    h, w = img.shape[:2]
    p = max(abs(dx), abs(dy)) + 1
    pad = np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")
    return pad[p - dy:p - dy + h, p - dx:p - dx + w]


paper = None
for fr in job["frames"]:
    fill = np.asarray(Image.open(fr["fill"]).convert("RGB"), np.float32) / 255
    h, w = fill.shape[:2]
    s = w / 1920
    ink_frame = (fr["f"] - 1) // STEP
    rng = np.random.default_rng(SEED * 100003 + ink_frame)
    if not OFF:
        jx, jy = rng.uniform(-JIT, JIT, 2)
        fill = shift(fill, round((MIS[0] + jx) * s), round((MIS[1] + jy) * s))
    out = fill
    if fr.get("line"):
        line = np.asarray(Image.open(fr["line"]).convert("RGBA"), np.float32) / 255
        a = line[..., 3:4]
        out = out * (1 - a) + line[..., :3] * a
    if not OFF:
        if paper is None or paper.shape != (h, w):
            paper = paper_texture(h, w, s)
        lum = out @ np.array([0.299, 0.587, 0.114], np.float32)
        out = out * (1 - PAPER * (0.5 + 0.5 * paper[..., None]))   # paper only darkens
        gs = max(1, round(1.6 * s))   # grain particle ~1.6 px at 1080p
        g = rng.standard_normal((h // gs + 1, w // gs + 1), dtype=np.float32)
        g = np.repeat(np.repeat(g, gs, 0), gs, 1)[:h, :w]
        weight = 0.35 + 0.65 * (1 - lum)
        out = out + (GRAIN * weight * g)[..., None]
    if DITHER:
        out = dither(np.clip(out, 0, 1), DITHER.get("levels", 5), max(1, round(DITHER.get("cell", 2) * s)))
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(fr["out"], compress_level=1)
