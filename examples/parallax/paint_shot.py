"""A 2D parallax shot painted from code: paper-cut hills at dusk, a slow drifting camera.

    cp -r examples/parallax projects/ && cd projects/parallax     # the editor works on projects/<name>
    ../../.venv/bin/python paint_shot.py      # -> anim/layers/dusk/*.png + anim.json
    npm --prefix ../.. run draft              # edit.json plays it: {"src": "anim:dusk"}

Layers are greyscale (0 ink, 1 paper); anim.json's look turns tone into colour, with the plain look
by default. Try "look": {"style": "sepia-film"} or your own palette there.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/anim"))
from paint import W, H, Layer  # noqa: E402
from export import export      # noqa: E402


def ridge(x0, x1, base, amp, waves, seed, step=12):
    """A hill line from x0 to x1 around height `base`, closed along the bottom."""
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6.3, len(waves))
    pts = []
    for x in range(int(x0), int(x1) + step, step):
        y = base - sum(a * math.sin(x / w + p) for (w, a), p in zip(waves, ph)) * amp
        pts.append((x, y))
    return pts + [(x1, H + 400), (x0, H + 400)]


def tree(L, x, y, h, v):
    L.poly([(x, y - h), (x - h * 0.28, y), (x + h * 0.28, y)], v, rough=0.6)
    L.rect(x - 3, y - 2, x + 3, y + h * 0.12, v)


def dusk():
    sky = Layer(0.05, name="sky")
    sky.full(lambda X, Y: 0.22 + 0.62 * np.clip((Y + 200) / (H * 0.85), 0, 1) ** 1.6)
    sky.ellipse(640, 70, 740, 170, 0.97, blur=1.0)                   # the moon
    r = np.random.default_rng(3)
    for _ in range(40):
        x, y = r.uniform(-300, W + 300), r.uniform(-200, H * 0.45)
        sky.ellipse(x, y, x + 2.5, y + 2.5, 0.95)

    far = Layer(0.2, name="far hills")
    far.poly(ridge(-340, W + 340, 300, 1.0, [(90, 26), (37, 9)], 1), 0.5, rough=0.5)
    far.texture(0.04, cells=40, octaves=3)

    mid = Layer(0.45, name="village")
    mid.poly(ridge(-340, W + 340, 360, 1.0, [(120, 22), (45, 8)], 2), 0.38, rough=0.5)
    for i, x in enumerate((210, 268, 560, 612)):                       # little houses, lit windows
        y = 352 + 10 * math.sin(x / 70)
        mid.rect(x, y - 30, x + 40, y + 6, 0.3)
        mid.poly([(x - 5, y - 30), (x + 20, y - 48), (x + 45, y - 30)], 0.22)
        mid.rect(x + 14, y - 20, x + 24, y - 10, 0.95)

    near = Layer(0.8, name="near hills")
    near.poly(ridge(-340, W + 340, 430, 1.0, [(150, 26), (60, 10)], 4), 0.2, rough=0.6)
    for x in range(-260, W + 280, 46):
        y = 430 - 26 * math.sin(x / 150 + 1.3)
        tree(near, x + 17 * math.sin(x), y + 6, 46 + 22 * (0.5 + 0.5 * math.sin(x * 0.37)), 0.12)

    fore = Layer(1.4, pad=(420, 260), name="grass")
    fore.poly(ridge(-420, W + 420, 490, 1.0, [(70, 9), (19, 4)], 7, step=6), 0.04, rough=0.8)

    glow = Layer(0.05, blend="add", name="moonlight")
    glow.full(lambda X, Y: 0.08 * np.exp(-((X - 690) ** 2 + (Y - 120) ** 2) / (2 * 150.0 ** 2)))

    def cam(t):
        u = 0.5 - 0.5 * math.cos(math.pi * t)
        return (-110 + 220 * u, 10 - 20 * u, 1.0 + 0.07 * u)

    return [sky, glow, far, mid, near, fore], cam, {"dur": 6.0}


if __name__ == "__main__":
    export(os.path.dirname(os.path.abspath(__file__)), {"dusk": (dusk, {})})
