"""Face pictures for rig.Char, drawn from code so every expression of a set lines up exactly
(a swap never jumps). One "family" = one face design in every state.

    ../../.venv/bin/python ../../tools/cast/face.py plain art/face          # the plain default set
    # or in your own script, your own design:
    import face
    face.family("art/face", "round", size=(1024, 512),
                eyes=[(300, 262, 165, 196), (728, 262, 165, 196)], line=16, shine=True)

States (what Char.express and the interactions use): open, blink, look_l, look_r, look_up, look_down,
happy, wide, focus, star. Each eye is (cx, cy, rx, ry) in the picture's pixels; size it big or small,
add a mouth or cheeks with `extra(draw, state, ss)`; colours are RGBA.
"""
import math
import os
import sys

from PIL import Image, ImageDraw

INK = (27, 27, 31, 255)
WHITE = (255, 255, 255, 255)
STATES = ["open", "blink", "look_l", "look_r", "look_up", "look_down", "happy", "wide", "focus", "star"]
GAZE = {"open": (0.06, 0.08), "look_l": (-0.9, 0.08), "look_r": (0.9, 0.08), "look_up": (0.05, -0.85),
        "look_down": (0.05, 0.8), "wide": (0.0, 0.0), "focus": (0.0, 0.22), "star": (0.0, 0.05)}
SS = 2                                      # draw at 2x, scale down: smooth edges


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def eye(im, cx, cy, rx, ry, state, line, ink=INK, white=WHITE, pupil=0.52, shine=False):
    """One eye: white oval, ink rim, pupil (shine: two highlights in it), or a closed / happy line."""
    d = ImageDraw.Draw(im)
    if state == "blink":                    # closed: a soft downward curve, lids meeting
        d.arc([cx - rx * 0.95, cy - ry * 0.55, cx + rx * 0.95, cy + ry * 0.45], 15, 165, fill=ink, width=int(line * 1.25))
        return
    if state == "happy":                    # ^ : cheeks pushed up
        d.arc([cx - rx * 0.9, cy - ry * 0.35, cx + rx * 0.9, cy + ry * 0.75], 200, 340, fill=ink, width=int(line * 1.35))
        return
    if state == "wide":
        rx, ry, pupil = rx * 1.08, ry * 1.08, pupil * 0.62
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    e = ImageDraw.Draw(layer)
    e.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=white, outline=ink, width=line)
    dx, dy = GAZE[state]
    pr = rx * pupil
    px, py = cx + dx * (rx - pr - line), cy + dy * (ry - pr - line)
    if state == "star":
        star(e, px, py, pr * 1.25, ink)
        if shine:
            e.ellipse([px - pr * 0.2, py - pr * 0.55, px + pr * 0.1, py - pr * 0.25], fill=WHITE)
    else:
        e.ellipse([px - pr, py - pr, px + pr, py + pr], fill=ink)
        if shine:
            e.ellipse([px - pr * 0.55, py - pr * 0.62, px - pr * 0.05, py - pr * 0.12], fill=WHITE)
            e.ellipse([px + pr * 0.3, py + pr * 0.3, px + pr * 0.52, py + pr * 0.52], fill=WHITE)
    if state == "focus":                    # flat upper lid: concentrating
        lid = cy - ry * 0.2
        e.rectangle([cx - rx - line, cy - ry - line, cx + rx + line, lid], fill=(0, 0, 0, 0))
        e.line([cx - rx * 0.98, lid, cx + rx * 0.98, lid], fill=ink, width=int(line * 1.2))
    im.alpha_composite(layer)


def save(im, out, name):
    os.makedirs(out, exist_ok=True)
    im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    im.save(os.path.join(out, name + ".png"))


def family(out, name, size, eyes, line, extra=None, draw_eye=eye, **eye_args):
    """out/<name>_<state>.png for every state. eyes: [(cx, cy, rx, ry)] in pixels of `size`;
    extra(draw, state, ss) draws more (mouth, cheeks, brows) at SS times the size."""
    for st in STATES:
        im = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
        for cx, cy, rx, ry in eyes:
            draw_eye(im, cx * SS, cy * SS, rx * SS, ry * SS, st, line * SS, **eye_args)
        if extra:
            extra(ImageDraw.Draw(im), st, SS)
        save(im, out, f"{name}_{st}")


def style_args(project=".", names=None):
    """Eye settings from styles' "face" section (line is a scale on each family's own line width)."""
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import style
    s = style.load(names if names is not None else style.names_for(None, project), project).get("face", {})
    return {k: tuple(v) if k in ("ink", "white") else v for k, v in s.items()}


def plain(out, project="."):
    """The default set: two modest eyes, no mouth, no shine (unless the project's style says so)."""
    k = style_args(project)
    line = round(8 * k.pop("line", 1))
    family(out, "plain", (512, 256), [(170, 128, 58, 70), (342, 128, 58, 70)], line, **k)


if __name__ == "__main__":
    which, out = (sys.argv[1:] + ["plain", "art/face"])[:2]
    {"plain": plain}[which](out)
    print(f"{len(STATES)} faces in {out}")
