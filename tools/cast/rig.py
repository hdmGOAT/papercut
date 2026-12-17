"""Character rig for tools/blend scenes: simple bodies that move, blink, emote and interact.

    import sys; sys.path.insert(0, "../../tools/cast")
    from rig import Char, greet

    def blob(b):                                   # a body: parts in its own space (x right, -y front, z up)
        b.add("body", "sphere", [0, 0, 0.4], radius=0.4, color="#cfd8e3")
        b.face([0, -0.4, 0.45], "plain", 0.5, orbit=True)
        b.radius = 0.4                             # its footprint, for touching without overlapping

    Char.builders = {"blob": blob}                 # or subclass Char and set builders there
    a = Char("a", [0, 0, 0], kind="blob", cam=CAM)
    b = Char("b", [2, 0, 0], kind="blob", cam=CAM)
    a.auto_blink(0, 6); b.auto_blink(0, 6, seed=2)
    t = a.travel(0.5, [1.1, 0, 0])                 # little hops there; returns when it lands
    greet(a, b, t)
    objects += a.objects() + b.objects()

A character is an invisible root at its feet (id = its name) with every part parented to it, so moving,
turning and squashing the root moves the whole body, squashing in place. Its face is a sticker that
swaps pictures on exact frames: Char.face_path with the face's family and the state ("open", "blink",
"happy", "look_l"...), e.g. made by face.py. Call one character's actions in time order.

What a project decides (class attributes; subclass Char to change them):
  builders     kind -> function(body) that adds the parts
  vocal        expressions that also log a sound cue (for tools/audio/foley.py); default none
  static       expressions that don't blink
  face_path    where face pictures are
  squash       how much wider a landing squash gets (contact distances allow for it)
  face_casts   whether the face card casts a shadow on the body (default no: it reads as painted on)
Every action's timing and size are arguments with plain defaults.
"""
import math
import random
import zlib

RISE = [0.25, 0.7, 0.45, 1.0]     # leaving the ground: fast, slowing to the top
FALL = [0.55, 0.0, 0.75, 0.3]     # coming down: slow at the top, fast into the ground


def _rot(v, deg):
    a = math.radians(deg)
    return [v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2]]


def toward(pos, cam, dist):
    """A point dist m from pos along the line to the camera (so a face card never cuts into its body)."""
    d = [c - p for c, p in zip(cam, pos)]
    n = math.sqrt(sum(v * v for v in d)) or 1
    return [p + v / n * dist for p, v in zip(pos, d)]


class Body:
    """Collects a character's parts in its own frame (x right, -y front, z up), relative to its root."""
    def __init__(self, name):
        self.name, self.parts, self.face_spec, self.radius = name, [], None, 0.4

    def add(self, part, type_, local, rot=(0, 0, 0), **k):
        """A tools/blend object (any type and keys) as part of this body."""
        self.parts.append({"id": f"{self.name}_{part}", "type": type_, "pos": list(local), "rot": list(rot),
                           "parent": self.name, **k})

    def face(self, local, family, size, out=0.03, orbit=False):
        """The face card at local, stepped out toward the lens by `out` (clear of glasses, noses...).
        orbit: True for round bodies, the face swings round the body's axis to stay toward a moving
        camera; False prints it on the front, turning and foreshortening with the body."""
        self.face_spec = {"local": list(local), "family": family, "size": size, "out": out, "orbit": orbit}


class Char:
    builders = {}
    vocal = set()
    static = ("happy", "blink")
    face_path = "art/face/{family}_{state}.png"
    squash = 0.13
    face_casts = False

    def __init__(self, name, pos, turn=0, cam=(0, -10, 2), state="open", parent=None, enter=None, kind=None):
        self.name, self.kind = name, kind or name
        self.cam, self.parent, self.enter = list(cam), parent, enter
        self.b = Body(name)
        self.builders[self.kind](self.b)
        self.radius = self.b.radius
        self.pos, self.turn, self.t = list(pos), turn, 0.0
        self.keys = [{"t": 0, "pos": list(pos), "rot": [0, 0, turn], "scale": [1, 1, 1]}]
        self.faces = [(0.0, state)]          # (time, state) changes, not counting blinks
        self.blinks = []
        self.part_keys = {}
        self.cues = []                       # (t, kind) for sound: hop, land, bump, ...

    # -- timing helpers
    def _at(self, t):
        assert t >= self.t - 1e-6, f"{self.name}: actions must be in time order ({t} < {self.t})"
        self.t = t

    def _key(self, **k):
        self.keys.append(k)

    # -- body
    def hop(self, t, to=None, h=0.3, dur=0.4, turn=None, squash=1.0, crouch=0.08):
        """Crouch, leave, arc, land squashing (wider + shorter), recover. Returns the landing time."""
        self._at(t)
        p0, p1 = self.pos, list(to) if to else self.pos
        s = squash
        top = [(a + b) / 2 for a, b in zip(p0, p1)]
        top[2] = max(p0[2], p1[2]) + h
        land = t + crouch + dur
        r1 = self.turn if turn is None else turn
        self._key(t=t, pos=p0, scale=[1, 1, 1], rot=[0, 0, self.turn])
        self._key(t=t + crouch, pos=p0, scale=[1 + 0.1 * s, 1 + 0.1 * s, 1 - 0.14 * s], ease="inout")
        self._key(t=t + crouch + dur / 2, pos=top, scale=[1 - 0.06 * s, 1 - 0.06 * s, 1 + 0.1 * s], ease=RISE,
                  rot=[0, 0, (self.turn + r1) / 2])
        self._key(t=land, pos=p1, scale=[1, 1, 1], ease=FALL, rot=[0, 0, r1])
        self._key(t=land + 0.06, scale=[1 + self.squash * s, 1 + self.squash * s, 1 - 0.17 * s], ease="snap")
        self._key(t=land + 0.34, scale=[1, 1, 1], ease="settle")
        self.pos, self.turn = p1, r1
        self.cues += [(t + crouch, "hop"), (land, "land")]
        self.t = land
        return land

    def travel(self, t, to, step=0.75, h=0.2, dur=0.3, gap=0.06, face_dir=False):
        """Little hops toward 'to'. Returns when the last one lands."""
        d = math.dist(self.pos[:2], to[:2])
        n = max(1, round(d / step))
        p0 = list(self.pos)
        turn = None
        if face_dir:
            turn = math.degrees(math.atan2(to[0] - p0[0], -(to[1] - p0[1])))   # front is -y
        for i in range(1, n + 1):
            pt = [a + (b - a) * i / n for a, b in zip(p0, to)]
            t = self.hop(t, pt, h=h, dur=dur, squash=0.6, turn=turn) + gap
        return t - gap

    def turn_to(self, t, deg, dur=0.3):
        self._at(t)
        self._key(t=t, rot=[0, 0, self.turn])
        self._key(t=t + dur, rot=[0, 0, deg], ease="settle")
        self.turn = deg
        self.t = t + dur
        return t + dur

    def lean(self, t, deg, axis="y", dur=0.25, hold=0.4, back=0.3):
        """Tilt (y: sideways, x: forward/back) from the feet, hold, come back. Returns when back."""
        self._at(t)
        r = [0, 0, self.turn]
        r2 = list(r); r2["xyz".index(axis)] = deg
        self._key(t=t, rot=r)
        self._key(t=t + dur, rot=r2, ease="settle", hold=hold)
        self._key(t=t + dur + hold + back, rot=r, ease="inout")
        self.t = t + dur + hold + back
        return self.t

    def shiver(self, t, dur=0.5, amp=4):
        """A quick wobble (surprise, laughter): a few tilts that die away."""
        self._at(t)
        n = 5
        for i in range(n + 1):
            a = amp * (1 - i / n) * (1 if i % 2 else -1) if i < n else 0
            self._key(t=t + dur * i / n, rot=[0, a, self.turn], ease="inout")
        self.t = t + dur
        return self.t

    def wait(self, t):
        """Stay put until t (so later actions can't jump back)."""
        self._at(t)
        self._key(t=t, pos=self.pos, rot=[0, 0, self.turn], scale=[1, 1, 1])
        return t

    def part(self, part, keys):
        """Keys on one part, in the character's own space (base pose: the part's built pos/rot)."""
        self.part_keys.setdefault(f"{self.name}_{part}", []).extend(keys)

    def part_pose(self, part):
        p = next(x for x in self.b.parts if x["id"] == f"{self.name}_{part}")
        return list(p["pos"]), list(p["rot"])

    # -- face
    def express(self, t, state, hold=None, back="open"):
        """Change face at t; with hold, return to 'back' after. States in `vocal` also log a sound cue."""
        self.faces.append((t, state))
        if state in self.vocal:
            self.cues.append((t, state))
        if hold is not None:
            self.faces.append((t + hold, back))
        return t + (hold or 0)

    def blink(self, t):
        self.blinks.append(t)

    def auto_blink(self, t0, t1, seed=0, every=(2.2, 4.6), double=0.18):
        """Natural blinks, now and then a double. Same name + seed, same blinks, every run."""
        rnd = random.Random(zlib.crc32(self.name.encode()) % 1000 + seed)
        t = t0 + rnd.uniform(0.4, every[0])
        while t < t1:
            self.blinks.append(t)
            if rnd.random() < double:
                self.blinks.append(t + 0.25)
            t += rnd.uniform(*every)

    def screen_side(self, other):
        """'l' or 'r': where the other one is on screen, from this one."""
        f = [a - c for a, c in zip(self.pos, self.cam)]
        right = [f[1], -f[0], 0]                       # forward x up
        d = [b - a for a, b in zip(self.pos, other.pos)]
        return "r" if d[0] * right[0] + d[1] * right[1] > 0 else "l"

    def look_at(self, t, other, hold=None):
        return self.express(t, "look_" + self.screen_side(other), hold)

    # -- output
    def _face_swaps(self):
        ch = sorted(self.faces, key=lambda x: x[0])
        def state_at(t):
            st = ch[0][1]
            for tt, s in ch:
                if tt <= t + 1e-6:
                    st = s
            return st
        ev = [(t, s) for t, s in ch]
        for bt in self.blinks:
            st = state_at(bt)
            if st in self.static or any(bt - 0.05 < t < bt + 0.15 for t, _ in ch if t > 0):
                continue
            ev += [(bt, "blink"), (bt + 0.1, st)]       # 2-3 frames closed
        ev.sort(key=lambda x: x[0])
        fam = self.b.face_spec["family"]
        return [{"t": round(t, 4), "image": self.face_path.format(family=fam, state=s)} for t, s in ev]

    def objects(self):
        """The tools/blend objects: root, parts (with their keys), face card."""
        root = {"id": self.name, "type": "empty", "pos": self.keys[0]["pos"], "rot": [0, 0, self.keys[0]["rot"][2]],
                "keys": self.keys if len(self.keys) > 1 else []}
        if self.parent:
            root["parent"] = self.parent
        if self.enter is not None:
            root["enter"] = self.enter
        out = [root]
        for p in self.b.parts:
            p = dict(p)
            if p["id"] in self.part_keys:
                base = {"t": 0, "pos": p["pos"], "rot": p["rot"]}
                p["keys"] = [base] + self.part_keys[p["id"]]
            out.append(p)
        fs = self.b.face_spec
        if not fs:
            return out
        # the card steps toward the lens in the character's own space (camera brought into it)
        x0, y0, z0 = self.keys[0]["pos"]
        cl = _rot([self.cam[0] - x0, self.cam[1] - y0, self.cam[2] - z0], -self.keys[0]["rot"][2])
        swaps = self._face_swaps()
        face = {"id": f"{self.name}_face", "type": "sticker", "parent": self.name, "image": swaps[0]["image"],
                "swap": swaps[1:], "size": fs["size"], "pos": toward(fs["local"], cl, fs["out"]),
                "border": 0, "face": "camera", "lines": False}
        if not self.face_casts:
            face["cast"] = False
        lx, ly, lz = fs["local"]
        if fs["orbit"]:
            face["pos"], face["orbit"] = [lx, 0, lz], round(math.hypot(ly, 0) + fs["out"], 4)
        else:
            face.update(pos=[lx, ly - fs["out"], lz], rot=[0, 0, 0], face="fixed", lit=False)
        out.append(face)
        return out


def styled(cls=Char, names=None, project="."):
    """cls with its class settings taken from styles' "rig" section (names, else the project's
    style.json): e.g. {"rig": {"squash": 0.2, "vocal": ["happy"]}}."""
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import style
    s = style.load(names if names is not None else style.names_for(None, project), project).get("rig", {})
    conv = {"vocal": set, "static": tuple}
    return type(cls.__name__, (cls,), {k: conv.get(k, lambda v: v)(v) for k, v in s.items()})


# -- interactions between characters

def startle(c, t, away_from, dist=0.45):
    """Eyes wide, a quick jump back away from something, a shiver on landing. Returns when it settles."""
    d = [p - q for p, q in zip(c.pos, away_from.pos)]
    n = math.hypot(d[0], d[1]) or 1
    to = [c.pos[0] + d[0] / n * dist, c.pos[1] + d[1] / n * dist, c.pos[2]]
    c.express(t, "wide", hold=1.1)
    land = c.hop(t, to, h=0.28, dur=0.24, squash=0.7)
    c.cues.append((t, "startle"))
    return c.shiver(land + 0.02, dur=0.45, amp=5)


def lurch(c, t, toward, dist=0.6):
    """Rear back, then hop at someone: a jump-scare step. Returns when it lands."""
    d = [p - q for p, q in zip(toward.pos, c.pos)]
    n = math.hypot(d[0], d[1]) or 1
    to = [c.pos[0] + d[0] / n * dist, c.pos[1] + d[1] / n * dist, c.pos[2]]
    side = 1 if d[0] > 0 else -1
    back = c.lean(t, -7 * side, axis="y", dur=0.18, hold=0.12, back=0.06)
    return c.hop(back, to, h=0.2, dur=0.26, squash=1.1)


def greet(a, b, t, hold=1.2):
    """They catch each other's eye, then both hop, happy. Returns when they've landed."""
    a.look_at(t, b); b.look_at(t + 0.15, a)
    a.express(t + 0.5, "happy", hold=hold); b.express(t + 0.6, "happy", hold=hold)
    la = a.hop(t + 0.5, h=0.25); lb = b.hop(t + 0.62, h=0.22)
    return max(la, lb)


def bump(a, b, t):
    """a hops up beside b until their sides touch; b gets knocked a little hop and grins. Returns the end."""
    d = [q - p for p, q in zip(a.pos, b.pos)]
    n = math.hypot(d[0], d[1]) or 1
    gap = a.radius * (1 + a.squash) + b.radius + 0.03          # touching at the widest squash, not into it
    to = [b.pos[0] - d[0] / n * gap, b.pos[1] - d[1] / n * gap, a.pos[2]]
    land = a.hop(t, to, h=0.25, dur=0.36)
    a.cues.append((land, "bump"))
    knock = [b.pos[0] + d[0] / n * 0.25, b.pos[1] + d[1] / n * 0.25, b.pos[2]]
    b.express(land, "wide", hold=0.3, back="happy")
    end = b.hop(land, knock, h=0.12, dur=0.25, squash=0.8)
    b.express(end + 0.6, "open")
    return end


def follow_spots(anchor, n, spacing=1.0, back=0.9, side=None):
    """Where followers stand behind and beside the one in front (newest closest). side: None alternates
    left/right; -1 or 1 keeps them all on that side (out of the way of what's happening)."""
    spots = []
    for k in range(n):
        if side:
            spots.append([anchor[0] + side * (k + 1) * spacing, anchor[1] + back * (0.5 + 0.45 * k), anchor[2]])
            continue
        side_ = -1 if k % 2 == 0 else 1
        step = k // 2 + 1
        spots.append([anchor[0] + side_ * step * spacing, anchor[1] + back * step, anchor[2]])
    return spots
