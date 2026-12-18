"""Painter toolkit for layered 2D animation shots.

Draw flat value/alpha layers (screen coordinates, with padding past the frame for
parallax), then hand them to export.py, which writes PNGs + anim.json.
The renderer does the camera, grain and dither, so layers here are plain greyscale art:
value 0 = ink black, 1 = paper white. Lighting is baked in with .mul().
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 960, 540          # design resolution (one dither pixel each); rendered at 2x

# Liberation fonts ship with the repo (SIL OFL), so text looks the same on every machine
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
SERIF_B = os.path.join(FONTS, "LiberationSerif-Bold.ttf")
SERIF = os.path.join(FONTS, "LiberationSerif-Regular.ttf")
MONO = os.path.join(FONTS, "LiberationMono-Regular.ttf")
SANS = os.path.join(FONTS, "LiberationSans-Regular.ttf")
SANS_B = os.path.join(FONTS, "LiberationSans-Bold.ttf")
# font roles; a style's "fonts" section (tools/style.py) maps them to its own files
ROLES = {"title": SANS_B, "body": SANS, "serif": SERIF, "serif_bold": SERIF_B, "mono": MONO}


def font(path_or_role, size, project="."):
    """A font file, or a role ("title", "body", "mono"...) looked up in the project's styles."""
    if path_or_role in ROLES:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import style
        path_or_role = os.path.expanduser(style.apply({}, "fonts", project).get(path_or_role, ROLES[path_or_role]))
    return ImageFont.truetype(path_or_role, size)


def fbm(w, h, cells=6, octaves=5, seed=0, sx=1.0, sy=1.0, gain=0.55):
    """Zero-mean, unit-std fractal noise. sx/sy stretch it (fibres, grain)."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, c = 1.0, cells
    for _ in range(octaves):
        cw = max(2, int(c * sx))
        ch = max(2, int(c * sy * h / w))
        small = r.random((ch, cw), dtype=np.float32)
        out += amp * np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))
        amp *= gain
        c *= 2
    return (out - out.mean()) / (out.std() + 1e-6)


class Canvas:
    """Premultiplied value + alpha planes. Draw calls use 'screen' coords;
    the canvas extends `pad` pixels past the frame on every side."""

    def __init__(self, w, h, px=0, py=0, seed=0):
        self.w, self.h, self.px, self.py = w, h, px, py
        self.p = np.zeros((h, w), np.float32)
        self.a = np.zeros((h, w), np.float32)
        self.seed = seed
        self._rough = None
        self._xy = None

    @property
    def XY(self):
        if self._xy is None:
            self._xy = np.meshgrid(np.arange(self.w, dtype=np.float32) - self.px,
                                   np.arange(self.h, dtype=np.float32) - self.py)
        return self._xy

    def _T(self, pts):
        return [(x + self.px, y + self.py) for x, y in pts]

    def _m(self):
        return Image.new("L", (self.w, self.h), 0)

    def put(self, m, v, alpha=1.0, blur=0.0, rough=0.0):
        if rough and not blur:
            blur = 1.2
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur))
        mk = np.asarray(m, np.float32) / 255.0
        if rough:
            if self._rough is None:
                self._rough = fbm(self.w, self.h, cells=self.w / 5, octaves=3, seed=self.seed + 99)
            mk = np.clip((mk - 0.5) * 3.0 + 0.5 + rough * self._rough, 0, 1) * (mk > 0.02)
        mk *= alpha
        if callable(v):
            X, Y = self.XY
            v = v(X, Y)
        self.p = self.p * (1 - mk) + v * mk
        self.a = self.a * (1 - mk) + mk

    def poly(self, pts, v, **kw):
        m = self._m(); ImageDraw.Draw(m).polygon(self._T(pts), fill=255); self.put(m, v, **kw)

    def rect(self, x0, y0, x1, y1, v, **kw):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], v, **kw)

    def ellipse(self, x0, y0, x1, y1, v, width=0, **kw):
        m = self._m(); d = ImageDraw.Draw(m)
        box = [x0 + self.px, y0 + self.py, x1 + self.px, y1 + self.py]
        if width:
            d.ellipse(box, outline=255, width=width)
        else:
            d.ellipse(box, fill=255)
        self.put(m, v, **kw)

    def line(self, pts, width, v, **kw):
        m = self._m(); ImageDraw.Draw(m).line(self._T(pts), fill=255, width=int(width), joint="curve")
        self.put(m, v, **kw)

    def text(self, xy, s, fnt, v, anchor="la", spacing=0, **kw):
        m = self._m()
        ImageDraw.Draw(m).text((xy[0] + self.px, xy[1] + self.py), s, font=fnt, fill=255, anchor=anchor)
        self.put(m, v, **kw)

    def full(self, v, **kw):
        self.rect(-self.px, -self.py, self.w - self.px, self.h - self.py, v, **kw)

    # whole-canvas ops ---------------------------------------------------
    def mul(self, f):
        if callable(f):
            X, Y = self.XY
            f = f(X, Y)
        self.p *= f

    def texture(self, k, **fbmkw):
        n = fbm(self.w, self.h, seed=self.seed + fbmkw.pop("seed", 0), **fbmkw)
        self.p *= 1 + k * n
        np.clip(self.p, 0, self.a, out=self.p)

    def paste(self, other, x, y, angle=0.0):
        """Composite another (unpadded) canvas with its top-left at screen (x, y), rotated about its centre."""
        P, A = Image.fromarray(other.p), Image.fromarray(other.a)
        if angle:
            P = P.rotate(angle, resample=Image.BICUBIC, expand=True)
            A = A.rotate(angle, resample=Image.BICUBIC, expand=True)
            x -= (P.size[0] - other.w) / 2
            y -= (P.size[1] - other.h) / 2
        P, A = np.asarray(P), np.clip(np.asarray(A), 0, 1)
        X0, Y0 = int(round(x + self.px)), int(round(y + self.py))
        h, w = P.shape
        sx0, sy0 = max(0, -X0), max(0, -Y0)
        dx0, dy0 = max(0, X0), max(0, Y0)
        dx1, dy1 = min(self.w, X0 + w), min(self.h, Y0 + h)
        if dx1 <= dx0 or dy1 <= dy0:
            return
        sl = (slice(dy0, dy1), slice(dx0, dx1))
        sp = P[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
        sa = A[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
        self.p[sl] = self.p[sl] * (1 - sa) + sp
        self.a[sl] = self.a[sl] * (1 - sa) + sa


class Layer(Canvas):
    def __init__(self, depth, pad=(320, 220), blend="over", seed=0, name=None):
        px, py = pad
        super().__init__(W + 2 * px, H + 2 * py, px, py, seed=seed)
        self.d = depth
        self.blend = blend
        self.name = name

    def rgba(self):
        """8-bit RGBA for export: grey tone (straight, not premultiplied) + coverage.
        Light layers ('add') store the light amount as tone with full alpha."""
        if self.blend == "add":
            v = np.clip(self.p, 0, 1)
            a = np.ones_like(v)
        else:
            a = np.clip(self.a, 0, 1)
            v = np.clip(np.divide(self.p, a, out=np.zeros_like(self.p), where=a > 1e-4), 0, 1)
        g = (v * 255 + 0.5).astype(np.uint8)
        return np.dstack([g, g, g, (a * 255 + 0.5).astype(np.uint8)])

    def freeze(self):
        np.clip(self.p, 0, None, out=self.p)
        self.P = Image.fromarray(self.p)
        self.A = Image.fromarray(self.a)

    def sample(self, cx, cy, zoom):
        s = 1 + (zoom - 1) * self.d
        k = 1 / s
        c = -W / 2 * k + W / 2 + cx * self.d + self.px
        f = -H / 2 * k + H / 2 + cy * self.d + self.py
        data = (k, 0, c, 0, k, f)
        p = np.asarray(self.P.transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR))
        if self.blend == "add":
            return p, None
        a = np.asarray(self.A.transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR))
        return p, a


# ---------------------------------------------------------------------------
# shared props

def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))


def blinds(X, Y, angle=-0.55, period=34, duty=0.55, soft=3.0, ox=0.0):
    """Venetian-blind light stripes: 1 in the light, 0 in the slat shadow."""
    u = (X - ox) * math.cos(angle) + Y * math.sin(angle)
    ph = (u / period) % 1.0
    edge = np.minimum(np.abs(ph - 0.0), np.abs(ph - 1.0))
    s = np.clip((duty / 2 - np.abs(ph - 0.5) + 0.0) * period / soft + 0.5, 0, 1)
    return s


def pool(X, Y, cx, cy, rx, ry, power=1.6):
    r = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
    return np.clip(1 - r, 0, 1) ** power


def desk(seed, pad):
    L = Layer(0.96, pad=pad, seed=seed)
    L.full(lambda X, Y: 0.30 + 0.05 * np.sin(Y / 23 + 0.4 * np.sin(X / 140)))
    L.texture(0.22, cells=3, sx=0.3, sy=10, octaves=5, seed=1)   # wood grain
    L.texture(0.08, cells=40, octaves=3, seed=2)
    return L


def lamp_and_blinds(cx, cy, rx, ry, base=0.18, slat=0.75, period=34):
    def f(X, Y):
        lamp = pool(X, Y, cx, cy, rx, ry)
        bl = blinds(X, Y, period=period)
        return base + 1.5 * lamp * (1 - slat + slat * bl)
    return f


def person(L, x, y, s, v, rim=None, body=420, **kw):
    """Head-and-shoulders silhouette; (x, y) is the head centre."""
    def shape(dx, dy, val):
        X, Y = x + dx, y + dy
        L.ellipse(X - 21 * s, Y - 29 * s, X + 21 * s, Y + 27 * s, val, **kw)
        L.ellipse(X - 25 * s, Y - 6 * s, X - 17 * s, Y + 8 * s, val, **kw)
        L.ellipse(X + 17 * s, Y - 6 * s, X + 25 * s, Y + 8 * s, val, **kw)
        L.rect(X - 10 * s, Y + 14 * s, X + 10 * s, Y + 46 * s, val, **kw)
        L.poly([(X - 24 * s, Y + 40 * s), (X + 24 * s, Y + 40 * s), (X + 72 * s, Y + 58 * s),
                (X + 88 * s, Y + 86 * s), (X + 96 * s, Y + body * s), (X - 96 * s, Y + body * s),
                (X - 88 * s, Y + 86 * s), (X - 72 * s, Y + 58 * s)], val, **kw)
    if rim:
        shape(0, 0, rim[2])
        shape(rim[0], rim[1], v)
    else:
        shape(0, 0, v)


def greek_lines(c, x0, y0, x1, y1, lh, v, rng, width=None):
    """Fake column text: rows of word-ish bars."""
    y = y0
    while y < y1:
        x = x0
        end = x1 - (rng.integers(0, (x1 - x0) // 2) if rng.random() < 0.12 else 0)
        while x < end:
            wlen = rng.integers(6, 28)
            c.rect(x, y, min(x + wlen, end), y + max(2, lh * 0.45), v)
            x += wlen + rng.integers(3, 6)
        y += lh




def dashed(c, a, b, n, width, v):
    pts = np.linspace(a, b, n * 2)
    for k in range(0, n * 2 - 1, 2):
        c.line([tuple(pts[k]), tuple(pts[k + 1])], width, v)
