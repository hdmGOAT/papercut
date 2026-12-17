"""2D and 3D in one space: a rocket built from plain shapes, a dashed pen line that spirals around it
as it draws on, and flat stickers (drawn here from code) that sit in front of and behind it.

    ../../.venv/bin/python scenes/rocket.py                   # -> scenes/rocket.json + art/*.png
    ../../tools/blend/render.sh scenes/rocket.json --draft    # half-size video
"""
import json
import math
import os

from PIL import Image, ImageDraw

SS = 4                                                   # draw big, scale down: smooth edges


def art(name, size, draw):
    im = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), SS)
    os.makedirs("art", exist_ok=True)
    im.resize(size, Image.LANCZOS).save(f"art/{name}.png")


def star(d, s):
    c, r = 128 * s, 120 * s
    pts = [(c + (r if i % 2 == 0 else r * 0.45) * math.cos(-math.pi / 2 + i * math.pi / 5),
            c + (r if i % 2 == 0 else r * 0.45) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill="#ffc93c")


def planet(d, s):
    d.ellipse([60 * s, 40 * s, 196 * s, 176 * s], fill="#ff7b54")
    d.arc([10 * s, 85 * s, 246 * s, 135 * s], 160, 380, fill="#3d2c8d", width=12 * s)


def moon(d, s):
    d.ellipse([20 * s, 20 * s, 236 * s, 236 * s], fill="#8fd6c9")
    d.ellipse([80 * s, 0, 290 * s, 210 * s], fill=(0, 0, 0, 0))


art("star", (256, 256), star)
art("planet", (256, 216), planet)
art("moon", (256, 256), moon)

R = 0.34                                                 # rocket body radius
objs = [
    {"id": "pad", "type": "cylinder", "radius": 0.75, "depth": 0.12, "pos": [0, 0, 0.06], "color": "#c9c3b6"},
    {"id": "body", "type": "cylinder", "radius": R, "depth": 1.3, "pos": [0, 0, 0.82], "color": "#f4f1ea"},
    {"id": "band", "type": "cylinder", "radius": R + 0.01, "depth": 0.16, "pos": [0, 0, 1.2], "color": "#e94f37"},
    {"id": "nose", "type": "cone", "radius": R, "depth": 0.55, "pos": [0, 0, 1.745], "color": "#e94f37"},
    {"id": "window", "type": "cylinder", "radius": 0.12, "depth": 0.05, "pos": [0, -R, 0.95], "rot": [90, 0, 0], "color": "#3d2c8d"},
]
for i in range(3):                                       # fins
    a = 90 + i * 120
    x, y = 0.38 * math.cos(math.radians(a)), 0.38 * math.sin(math.radians(a))
    objs.append({"id": f"fin{i}", "type": "box", "size": [0.05, 0.34, 0.42], "pos": [x, y, 0.38],
                 "rot": [0, 0, a - 90], "color": "#e94f37"})

# the pen line: a helix that climbs around the rocket, drawn on in ink steps
pts = [[round(1.05 * math.cos(u), 3), round(1.05 * math.sin(u), 3), round(0.25 + 0.135 * u, 3)]
       for u in [k * 0.2 for k in range(int(2.4 * 2 * math.pi / 0.2))]]
objs.append({"id": "orbit", "type": "ribbon", "points": pts, "width": 0.05, "color": "#3d2c8d",
             "dash": [0.22, 0.12], "draw": [0.6, 3.6]})

for i, (img, size, pos, t, tilt) in enumerate([
        ("star", 0.42, [-1.15, -0.7, 2.15], 1.0, -10),
        ("planet", 0.62, [1.25, -0.4, 1.7], 1.8, 8),
        ("moon", 0.48, [0.85, 0.9, 2.45], 2.6, -6),          # behind the rocket: the body hides it as the camera turns
        ("star", 0.26, [-0.75, 0.8, 1.2], 3.2, 14)]):
    objs.append({"id": f"sticker{i}", "type": "sticker", "image": f"art/{img}.png", "size": size, "pos": pos,
                 "border": 0.05, "rot": [0, tilt, 0], "enter": t})

scene = {
    "size": [1920, 1080], "fps": 24, "duration": 6, "style": "printed",
    "background": "#f3ead8", "floor": {"color": "#f3ead8"}, "sun": {"dir": [0.6, 0.5, -1]},
    "camera": {"lens": 32, "keys": [
        {"t": 0, "pos": [-3.4, -5.6, 1.7], "at": [0, 0, 1.25]},
        {"t": 6, "pos": [2.6, -5.9, 2.4], "at": [0, 0, 1.3], "ease": "inout"}]},
    "objects": objs,
}
json.dump(scene, open("scenes/rocket.json", "w"), indent=1)
print(f"rocket: {len(objs)} objects")
