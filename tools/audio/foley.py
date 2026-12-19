#!/usr/bin/env python3
"""Lay sounds on animation cues: touch sounds on the exact frame, little character chirps.

    .venv/bin/python tools/audio/foley.py <map.json> <cues.json>... -o foley.wav --length S [--post NAME]

cues.json: [[t, who, kind], ...] in seconds (an animation script writes them; times on the output clock).
map.json says what each kind sounds like, and how each character's voice sounds:

  {"kinds": {
     "land":     {"sound": "land", "db": -20, "gap": 0.07},       synthesized landing, pitched by size
     "hop":      null,                                            silent
     "bump":     {"sfx": "thock", "db": -12},                      any touch sound from sfx.py
     "register": {"file": "sfx/register.wav", "hit": 0.13, "db": -6},   a recorded take; hit = its contact
     "happy":    {"voice": "up", "db": -14},                       a chirp in the character's voice
     "wide":     {"voice": "jump"}, "star": {"voice": "trill"}},
   "voices": {"pap": {"f0": 620, "vowel": "i", "len": 0.14}, ...  (f0 Hz, vowel a e i o u, len s,
                     "wave": "saw" | "square", "breath": 0..1, "steps": n for a stepped robot beep)
              "nerd": {"say": true}},                               no chirps: this one talks (TTS, placed elsewhere)
   "sizes": {"pap": 1.0, "peekaboo": 1.6, ...},                       bigger lands lower
   "chirp_gap": 0.9, "crowd": [3, 0.35]}                              per-character rest; at most 3 chirps in 0.35 s

Dense cues thin themselves: a kind's "gap" drops any repeat closer than that (across characters).
Every placed sound gets its own seed, a little pitch and level jitter, so nothing sounds copied.
Output: mono 48 kHz, peaks under -1 dBFS (not loudness-normalized: mix it under the music after).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
import sfx  # noqa: E402

SR = sfx.SR
VOWELS = {"a": (800, 1200), "e": (500, 1900), "i": (320, 2400), "o": (480, 850), "u": (350, 700)}
CONTOURS = {
    "up":    lambda u: 1 + 0.45 * u ** 0.7,                          # a rising "pip!"
    "down":  lambda u: 1.35 - 0.35 * u,                              # "oh..."
    "jump":  lambda u: 1 + 0.9 * np.minimum(1, u / 0.25) - 0.35 * np.maximum(0, u - 0.25),  # "!?"
    "hop":   lambda u: 1 + 0.3 * np.sin(np.pi * u),                  # "hm?"
    "trill": lambda u: (1.15 + 0.25 * u) * (1 + 0.07 * np.sin(2 * np.pi * 5 * u)),  # "ooo!" wobbling up
    "two":   lambda u: np.where(u < 0.45, 1.0, 1.35),                # "uh-huh"
}


def land(r, size):
    """A soft body landing: a low thump that drops, a puff of air, a squish."""
    n = int(SR * 0.22)
    t = np.arange(n) / SR
    f = (150 + 160 * np.exp(-t / 0.018)) / size ** 0.6
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.045 * size ** 0.4))
    puff = sfx.bp(r.standard_normal(n), 250 / size ** 0.3, 1800 / size ** 0.3) * np.exp(-t / 0.025)
    return thump + 0.35 * puff


def chirp(r, v, contour, length=None):
    """A wordless little voice: a glottal-ish tone shaped by two vowel formants, or a robot beep."""
    L = (length or v.get("len", 0.14)) * r.uniform(0.9, 1.1)
    n = int(SR * L)
    u = np.linspace(0, 1, n)
    f0 = v["f0"] * r.uniform(0.95, 1.05) * CONTOURS[contour](u)
    if v.get("steps"):                                               # a stepped robot pitch
        f0 = v["f0"] * np.round(CONTOURS[contour](u) * v["steps"]) / v["steps"]
    ph = 2 * np.pi * np.cumsum(f0) / SR
    if v.get("wave") == "square":
        x = np.sign(np.sin(ph)) * 0.6 + 0.4 * np.sin(ph)
        x = sfx.lp(x, 4000)
    else:
        x = sum(np.sin(h * ph) / h ** 1.1 for h in range(1, 14) if h * f0.max() < SR / 2 - 500)
        f1, f2 = VOWELS[v.get("vowel", "a")]
        x = 1.0 * sfx.bp(x, f1 * 0.7, f1 * 1.3) + 0.6 * sfx.bp(x, f2 * 0.8, f2 * 1.25) + 0.15 * x
        if v.get("breath"):
            x += v["breath"] * sfx.bp(r.standard_normal(n), 1500, 6000) * np.abs(x).max()
    a = min(0.012, L / 4)
    e = np.minimum(1, u * L / a) * np.minimum(1, (1 - u) * L / 0.04) ** 1.5
    return x * e


def norm(x):
    return x / (np.abs(x).max() + 1e-12)


def build(m, cues, length, base=Path(".")):
    out = np.zeros(int(length * SR) + SR)
    kinds, voices, sizes = m.get("kinds", {}), m.get("voices", {}), m.get("sizes", {})
    files = {}
    last_kind, last_chirp, recent = {}, {}, []
    gap_c = m.get("chirp_gap", 0.9)
    crowd_n, crowd_t = m.get("crowd", [3, 0.35])
    placed = {}
    for i, (t, who, kind) in enumerate(sorted(cues)):
        spec = kinds.get(kind)
        if not spec or t >= length:
            continue
        r = np.random.default_rng(i * 7919 + int(t * 1000))
        if t - last_kind.get(kind, -9) < spec.get("gap", 0):
            continue
        db = spec.get("db", -12) + r.uniform(-1.5, 1.5) + spec.get("who_db", {}).get(who, 0)
        hit = 0.0
        if "voice" in spec:
            v = voices.get(who)
            if not v or v.get("say"):
                continue
            if t - last_chirp.get(who, -9) < gap_c:
                continue
            recent = [x for x in recent if t - x < crowd_t]
            if len(recent) >= crowd_n:
                continue
            x = chirp(r, v, v.get("contours", {}).get(spec["voice"], spec["voice"]))
            last_chirp[who] = t
            recent.append(t)
            hit = 0.01
        elif spec.get("sound") == "land":
            x = land(r, sizes.get(who, 1.0) * r.uniform(0.95, 1.05))
        elif "sfx" in spec:
            fn, secs = sfx.TOUCH[spec["sfx"]]
            x = fn(int(SR * secs), r)
        elif "file" in spec:
            p = base / spec["file"]
            if p not in files:
                y, sr = sf.read(p)
                y = y.mean(1) if y.ndim > 1 else y
                if sr != SR:
                    y = signal.resample_poly(y, SR, sr)
                files[p] = y
            x = files[p].copy()
            hit = spec.get("hit", 0.0)
        else:
            continue
        last_kind[kind] = t
        x = norm(x) * 10 ** (db / 20)
        start = t - hit
        if start < 0:
            x, start = x[int(-start * SR):], 0
        sfx.place(out, x, start)
        placed[kind] = placed.get(kind, 0) + 1
    out = out[:int(length * SR)]
    pk = np.abs(out).max()
    if pk > 10 ** (-1 / 20):
        out *= 10 ** (-1 / 20) / pk
    return out, placed


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("map")
    ap.add_argument("cues", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--length", type=float, required=True)
    ap.add_argument("--post", help="also post the result to the review page under this name")
    a = ap.parse_args()
    m = json.load(open(a.map))
    # styles (tools/style.py): the map's "style", else the project's style.json; their "foley" goes underneath
    sys.path.insert(0, str(Path(__file__).parent.parent))
    import style
    m = style.apply(m, "foley")
    cues = sum((json.load(open(c)) for c in a.cues), [])
    out, placed = build(m, cues, a.length, Path(a.map).parent.parent if Path(a.map).parent.name == "sounds" else Path("."))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out, out, SR, subtype="PCM_24")
    print(f"{a.out}: {len(cues)} cues -> " + ", ".join(f"{k} {v}" for k, v in sorted(placed.items())))
    if a.post:
        here = Path(__file__).resolve().parent
        subprocess.run([sys.executable, str(here.parent / "review" / "review.py"), "post", a.post, a.out], check=False)


if __name__ == "__main__":
    main()
