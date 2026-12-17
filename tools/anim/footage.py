"""Put live footage through the project's animation look (same palette, Bayer dither,
grain, flicker and vignette as anim.json's shots), optionally next to a painted panel.

    from footage import Look, frames, finish, encode
    look = Look.from_project(project_dir)
    for t, gray in frames(src, t0, t1, crop=(x, y, w, h), size=(w2, h2)):  # gray: float32 0..1
        ...compose a 960x540 float image L...
        yield finish(L, frame_index, look)                                   # uint8 RGB at 2x
    encode(rgb_frames, dst, audio=(src, a_in, a_out, offset, total))

Grain and dither are computed at the design size (960x540) and scaled 2x with hard
pixels, exactly like the renderer's AnimFrame, so styled footage cuts against anim shots.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import style  # noqa: E402

W, H, UP, FPS = 960, 540, 2, 24


class Look:
    def __init__(self, d):
        # every effect off unless the look (or its styles: tools/style.py "anim") asks for it
        self.palette = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in d.get("palette", ["#000000", "#ffffff"])], np.uint8)
        self.dither = d.get("dither", "none")
        self.grain = d.get("grain", 0)
        self.flicker = d.get("flicker", 0)
        self.vignette = d.get("vignette", 0)
        self.dust = d.get("dust", 0)
        self.boil = d.get("boilFps", FPS)
        X, Y = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32))
        self.vig = np.clip(1 - self.vignette * np.sqrt(X ** 2 * 0.9 + Y ** 2 * 1.1) ** 2.4, 0, 1)
        b = np.array([[0, 2], [3, 1]])
        for _ in range(1 if self.dither == "bayer4" else 2):
            b = np.block([[4 * b, 4 * b + 2], [4 * b + 3, 4 * b + 1]])
        s = b.shape[0]
        self.thr = np.tile((b + 0.5) / (s * s), (H // s + 1, W // s + 1))[:H, :W].astype(np.float32)

    @classmethod
    def from_project(cls, project):
        """anim.json's look with its styles underneath (or the project's style.json if there's no anim.json)."""
        f = Path(project) / "anim.json"
        look = json.loads(f.read_text())["look"] if f.exists() else {}
        return cls(style.apply(look, "anim", project))


def frames(src, t0, t1, crop=None, size=(W, H), fps=FPS):
    """Yield (time, gray float32 HxW) for src between t0 and t1 seconds."""
    w, h = size
    vf = (f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else "") + f"scale={w}:{h}:flags=area,fps={fps},format=gray"
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(max(0, t0)), "-i", str(src), "-t", str(t1 - max(0, t0)),
                          "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    k = 0
    while True:
        buf = p.stdout.read(w * h)
        if len(buf) < w * h:
            break
        yield t0 + k / fps, np.frombuffer(buf, np.uint8).reshape(h, w).astype(np.float32) / 255
        k += 1
    p.wait()


def levels(gray, lo_pct=2, hi_pct=98, out=(0.03, 0.9), gamma=1.1):
    lo, hi = np.percentile(gray, [lo_pct, hi_pct])
    return np.clip((gray - lo) / max(1e-3, hi - lo), 0, 1) ** gamma * (out[1] - out[0]) + out[0]


def finish(L, k, look, exposure=1.0, gamma=1.0, fade=1.0):
    tick = int(k * look.boil / FPS)
    r = np.random.default_rng(1000 + tick * 7919)
    L = L * exposure * look.vig * (1 + look.flicker * r.standard_normal())
    L = L + r.normal(0, look.grain, (H, W)).astype(np.float32)
    for _ in range(int(r.integers(0, look.dust + 1))):
        x, y, s = r.integers(0, W), r.integers(0, H), r.integers(1, 3)
        L[max(0, y - s):y + s, max(0, x - s):x + s] = 0.0
    L = np.clip(L, 0, 1) ** gamma * fade
    K = len(look.palette)
    q = L * (K - 1)
    base = np.minimum(np.floor(q), K - 2)
    f = q - base
    lvl = (base + (f > look.thr)).astype(np.int32) if look.dither != "none" else np.rint(q).astype(np.int32)
    return look.palette[lvl].repeat(UP, 0).repeat(UP, 1)


def encode(rgb_frames, dst, audio=None, fps=FPS, voice_fx="highpass=f=100,lowpass=f=7500,acompressor=threshold=-20dB:ratio=3"):
    """audio = (src, a_in, a_out, offset_in_clip, clip_total): only a_in..a_out of src is heard,
    starting `offset` seconds into the clip, with short fades; the rest is silence."""
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * UP}x{H * UP}", "-r", str(fps), "-i", "-"]
    if audio:
        src, a_in, a_out, off, total = audio
        d = a_out - a_in
        # Silence then the line, joined explicitly (adelay after loudnorm proved unreliable).
        cmd += ["-ss", str(a_in), "-t", str(d), "-i", str(src), "-f", "lavfi", "-t", str(off), "-i", "anullsrc=r=48000:cl=mono",
                "-filter_complex",
                f"[1:a]{voice_fx},afade=t=in:d=0.08,afade=t=out:st={d - 0.15}:d=0.15,loudnorm=I=-16:TP=-2,"
                f"aresample=48000,aformat=channel_layouts=mono[v];[2:a]aformat=sample_rates=48000:channel_layouts=mono[s];"
                f"[s][v]concat=n=2:v=0:a=1,apad,atrim=0:{total}[a]", "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "14", "-tune", "grain", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dst)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    for rgb in rgb_frames:
        p.stdin.write(np.ascontiguousarray(rgb).tobytes())
        n += 1
    p.stdin.close()
    p.wait()
    return n
