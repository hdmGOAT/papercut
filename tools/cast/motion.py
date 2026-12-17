"""Animation helpers for tools/blend scenes built with rig.Char: camera keys and follow-alongs,
group moves that never cross lanes, exits that clear the frame, and checks (overlaps, who is in frame).

    import sys; sys.path.insert(0, "../../tools/cast")
    from motion import beats, cam, follow, write
    b = beats("music/song.beats.json", 12.0, 20.5)      # beats in that span, on the shot's own clock
    keys = [cam(0, [0, -8, 2], [0, 0, 0.5], 35), *follow(a, 1.0, 4.0, off=[0, -6, 1.5])]
    write("scenes/shot.json", base, objs, keys, 35, duration=8.5, chars=[a, b], clock=12.0)

Positions and camera follow tools/blend/scene.py's own maths, so checks match the render.
"""
import json
import math
import os


def beats(path, t0=0.0, t1=float("inf")):
    """Beats from a beats.json (tools/beats.py) within [t0, t1), on a clock starting at t0."""
    return [round(x - t0, 3) for x in json.load(open(path)) if t0 - 1e-6 <= x < t1]


def without(objs, names, drop=()):
    """objs minus characters called names (their roots, parts, faces) and ids starting with drop."""
    names = set(names)
    def cast_part(o):
        i = o.get("id", "")
        return i in names or i.split("_")[0] in names or o.get("parent") in names
    return [o for o in objs if not cast_part(o) and not i_starts(o, drop)]


def i_starts(o, prefixes):
    return bool(prefixes) and o.get("id", "").startswith(tuple(prefixes))


def write(path, base, objs, keys, lens, duration, chars=(), on=None, skip=(), offsets=None, extra=(),
          clock=0.0, quiet=False):
    """A scene file: base's settings + objs + the characters + the camera. Also <name>.cues.json, the
    characters' sound cues (+ extra [(t, who, kind)]) shifted onto a wider clock (clock = when this
    shot starts in the song or edit). Prints overlaps and who is in frame at the start and end."""
    for c in chars:
        objs = objs + c.objects()
    s = {**base, "duration": duration, "objects": objs, "camera": {"lens": lens, "keys": keys}}
    if on:
        s["camera"]["on"] = on
    json.dump(s, open(path, "w"), indent=1)
    cues = sorted([(round(t + clock, 3), c.name, k) for c in chars for t, k in c.cues]
                  + [(round(t + clock, 3), w, k) for t, w, k in extra])
    json.dump(cues, open(os.path.splitext(path)[0] + ".cues.json", "w"))
    if not quiet:
        print(f"{os.path.splitext(os.path.basename(path))[0]}: {duration} s, {len(objs)} objects, {len(cues)} sound cues")
    check_gaps(chars, duration, skip)
    framing_report(list(chars), keys, lens, duration, offsets)
    return s


def rig(objs, prefix, rig_id, keys):
    """Move a group (ids starting with prefix) together: an empty at the origin carries them; keys are
    its offsets over time ({"t", "pos": [dx, dy, dz], "ease"...})."""
    kids = [o for o in objs if o.get("id", "").startswith(prefix) and "parent" not in o]
    for o in kids:
        o["parent"] = rig_id
    rest = [o for o in objs if o not in kids]
    # on ones: a moving prop stepped on twos stutters against a camera gliding on ones
    root = {"id": rig_id, "type": "empty", "pos": keys[0]["pos"], "keys": keys, "on": 1}
    return [root] + kids + rest


def cam(t, pos, at, lens=None, ease=None, hold=None):
    k = {"t": t, "pos": list(pos), "at": list(at)}
    if lens:
        k["lens"] = lens
    if ease:
        k["ease"] = ease
    if hold:
        k["hold"] = hold
    return k


def check_gaps(chars, D, skip=()):
    """Warn when two characters come closer than touching (bodies would pass into each other).
    Bumps are meant to touch: list those pairs' times in skip as (name, name, t0, t1)."""
    import math
    # (a character on a moving rig is checked in the rig's end place: fine when the rig ends at rest at 0)
    for i, a in enumerate(chars):
        for b in chars[i + 1:]:
            lim = a.radius + b.radius + 0.02
            worst = None
            for f in range(int(D * 24) + 1):
                t = f / 24
                if any({a.name, b.name} == {x, y} and t0 <= t <= t1 for x, y, t0, t1 in skip):
                    continue
                pa, pb = where(a, t), where(b, t)
                if abs(pa[2] - pb[2]) > 0.8:
                    continue
                d = math.dist(pa[:2], pb[:2])
                if d < lim and (worst is None or d < worst[0]):
                    worst = (d, t)
            if worst:
                print(f"  ! {a.name} and {b.name} overlap: {worst[0]:.2f} m apart at {worst[1]:.2f} s (touching = {lim:.2f})")


# -- where a character is (same maths as tools/blend/scene.py's track, so the camera can follow it)
EASES = {"settle": (0.3, 0.0, 0.0, 1.0), "snap": (0.12, 0.0, 0.0, 1.0), "glide": (0.45, 0.0, 0.25, 1.0),
         "inout": (0.42, 0.0, 0.58, 1.0), "linear": None}


def _ease(kind, u):
    u = min(1.0, max(0.0, u))
    p = EASES[kind] if isinstance(kind, str) else kind
    if p is None:
        return u
    x1, y1, x2, y2 = p
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        x = 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3
        lo, hi = (m, hi) if x < u else (lo, m)
    m = (lo + hi) / 2
    return 3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3


def where(c, t, offset=(0, 0, 0)):
    """A Char's root position at t (world space, plus offset e.g. for a parent rig)."""
    ks = []
    for k in sorted(c.keys, key=lambda k: k["t"]):
        ks.append(k)
        if k.get("hold"):
            ks.append({"t": k["t"] + k["hold"], "pos": k.get("pos"), "ease": "linear"})
    ks = [k for k in ks if k.get("pos") is not None]
    p = ks[0]["pos"]
    if t > ks[0]["t"]:
        p = ks[-1]["pos"]
        for a, b in zip(ks, ks[1:]):
            if t <= b["t"]:
                e = _ease(b.get("ease", "settle"), (t - a["t"]) / max(1e-6, b["t"] - a["t"]))
                p = [x + (y - x) * e for x, y in zip(a["pos"], b["pos"])]
                break
    return [a + b for a, b in zip(p, offset)]


def follow(c, t0, t1, off, look=(0, 0, 0.45), lens=None, smooth=0.5, step=0.2, ground=True):
    """Camera keys riding alongside a character from t0 to t1: the camera sits at its (smoothed) place
    + off and looks at it + look. Hops don't shake the frame (ground: height ignored)."""
    def sm(t):
        n = 7
        pts = [where(c, t + smooth * (i / (n - 1) - 0.5)) for i in range(n)]
        p = [sum(q[i] for q in pts) / n for i in range(3)]
        if ground:
            p[2] = c.keys[0]["pos"][2]
        return p
    out, t = [], t0
    while t < t1 + 1e-6:
        p = sm(t)
        out.append(cam(round(t, 3), [p[0] + off[0], p[1] + off[1], p[2] + off[2]],
                       [p[0] + look[0], p[1] + look[1], p[2] + look[2]], lens, ease="linear"))
        t += step
    return out


def formation(front, n, dx=1.2, back=1.1):
    """n spots behind the one at front: its own row stepping left by dx, and a row back by 'back' set half a
    step off, so nobody hides anyone. Nearest first, alternating rows."""
    out = []
    for i in range(n):
        k, r = divmod(i, 2)
        x = front[0] - dx * (k + 1) if r == 0 else front[0] - dx * k - dx / 2
        out.append([round(x, 3), round(front[1] + (back if r else 0), 3), front[2]])
    return out


def march(chars, vec, t0, stagger=0.08, **hop):
    """Everyone moves by the same vec, the front-most (largest x along vec) first: lanes never cross."""
    import math
    n = math.hypot(vec[0], vec[1]) or 1
    order = sorted(chars, key=lambda c: -(c.pos[0] * vec[0] + c.pos[1] * vec[1]) / n)
    hop = {"step": 0.85, "h": 0.2, "dur": 0.3, **hop}
    for k, c in enumerate(order):
        to = [c.pos[0] + vec[0], c.pos[1] + vec[1], c.pos[2]]
        c.travel(max(t0 + stagger * k, c.t + 0.05), to, **hop)


def text_layout(text, font, size, bevel=0.04, gap=0.06, space=0.32):
    """Where tools/blend "text" puts each letter (same rule): [{"ch", "x" (centre, from the text's centre),
    "w", "h" (top of the letter above its bottom)}], from the font's glyphs.json (tools/blend/glyphs.py)."""
    g = json.load(open(os.path.splitext(font)[0] + ".glyphs.json"))
    b = bevel * size
    out, x = [], 0.0
    for ch in text:
        if ch == " ":
            x += size * space
            continue
        x0, x1, y0, y1 = g[ch]
        w = (x1 - x0) * size + 2 * b
        out.append({"ch": ch, "x": x + w / 2, "w": w, "h": (y1 - y0) * size + 2 * b})
        x += w + size * gap
    width = x - size * gap
    for l in out:
        l["x"] = round(l["x"] - width / 2, 4)
    return out


def cam_at(keys, t, lens0):
    """Camera position, target and lens at t (as tools/blend/scene.py tracks them: default ease glide)."""
    ks = []
    for k in sorted(keys, key=lambda k: k["t"]):
        ks.append(k)
        if k.get("hold"):
            ks.append({**{f: v for f, v in k.items() if f not in ("hold", "ease")}, "t": k["t"] + k["hold"], "ease": "linear"})
    def tr(field, base=None):
        kk = [k for k in ks if field in k]
        if not kk:
            return base
        if t <= kk[0]["t"]:
            return kk[0][field]
        for a, b in zip(kk, kk[1:]):
            if t <= b["t"]:
                e = _ease(b.get("ease", "glide"), (t - a["t"]) / max(1e-6, b["t"] - a["t"]))
                va, vb = a[field], b[field]
                return [x + (y - x) * e for x, y in zip(va, vb)] if isinstance(va, list) else va + (vb - va) * e
        return kk[-1][field]
    return tr("pos"), tr("at"), tr("lens", lens0)


def screen_x(p, cam_pos, at, lens):
    """Horizontal screen position of world point p: -1 left edge .. 1 right edge (None if behind)."""
    import math
    f = [a - b for a, b in zip(at, cam_pos)]
    n = math.sqrt(sum(v * v for v in f)); f = [v / n for v in f]
    r = [f[1], -f[0], 0]; rn = math.hypot(r[0], r[1]) or 1; r = [v / rn for v in r]
    d = [a - b for a, b in zip(p, cam_pos)]
    z = sum(a * b for a, b in zip(d, f))
    if z <= 0.05:
        return None
    return sum(a * b for a, b in zip(d, r)) / z * lens / 18.0


def in_frame(c, t, keys, lens0, parent_offset=(0, 0, 0)):
    pos, at, lens = cam_at(keys, t, lens0)
    p = where(c, t, parent_offset)
    p = [p[0], p[1], p[2] + c.radius]
    x = screen_x(p, pos, at, lens)
    if x is None:
        return False
    # its half-width on screen
    import math
    dist = math.dist(p, pos)
    half = c.radius / dist * lens / 18.0
    return -1 - half < x < 1 + half


def framing_report(chars, keys, lens0, D, offsets=None):
    offsets = offsets or {}
    first = [c.name for c in chars if in_frame(c, 0.0, keys, lens0, offsets.get(c.name, (0, 0, 0)))]
    last = [c.name for c in chars if in_frame(c, D - 0.05, keys, lens0, offsets.get(c.name, (0, 0, 0)))]
    print(f"  in frame at the start: {', '.join(first) or 'nobody'}")
    print(f"  in frame at the end:   {', '.join(last) or 'nobody'}")


def settle(keys, t, lens0, D):
    """Stop the camera at t (where it is then) and hold it to the end: the cast can leave the frame."""
    pos, at, lens = cam_at(keys, t, lens0)
    kept = [k for k in keys if k["t"] < t - 1e-6]
    return kept + [cam(t, pos, at, lens, ease="linear"), cam(D, pos, at, lens, ease="linear")]


def leave(chars, t0, dx=7.0, stagger=0.04, step=1.6, dur=0.3):
    """Everyone hops off along +x (dx < 0: to the left), quick and springy, each as soon as it is free and t0 has come.
    Nobody may start so early that it catches the one ahead in its lane (same speed after that)."""
    v = step / (dur + 0.06)
    order = sorted(chars, key=lambda c: -c.pos[0])
    at = {id(c): list(c.pos) for c in order}          # where each stands before anyone moves
    went = []
    for k, c in enumerate(order):
        start = max(t0 + stagger * k, c.t + 0.05)
        for o, ts in went:
            touch = o.radius + c.radius + 0.2
            po, pc = at[id(o)], at[id(c)]
            if abs(po[1] - pc[1]) < touch:
                start = max(start, ts - (po[0] - pc[0] - touch) / v)
        went.append((c, start))
        if os.environ.get("LEAVE_DEBUG"):
            print(f"    leave {c.name} at {start:.2f} (busy until {c.t:.2f})")
        c.travel(start, [c.pos[0] + dx, c.pos[1], c.pos[2]], step=step, h=0.28, dur=dur)


def clear_exit(keys, chars, t, lens0, D, max_shift=3.0):
    """Settle the camera at t, slid along -x (and a touch tighter) just enough that chars (usually
    one is enough to carry the cut) have hopped out of frame by the cut."""
    pos, at, lens = cam_at(keys, t, lens0)
    kept = [k for k in keys if k["t"] < t - 1e-6]
    for i in range(0, int(max_shift / 0.2) + 1):
        s = -0.2 * i
        tl = lens * (1 + 0.04 * i)
        p2 = [pos[0] + s, pos[1], pos[2]]; a2 = [at[0] + s, at[1], at[2]]
        ks = kept + [cam(t, p2, a2, tl, ease="inout"), cam(D, p2, a2, tl, ease="linear")]
        if not any(in_frame(c, D - 0.05, ks, lens0) for c in chars):
            if i:
                print(f"  exit camera slid {s:.1f} m, lens {tl:.0f}")
            return ks
    print("  ! the exit does not clear: start it earlier")
    return ks
