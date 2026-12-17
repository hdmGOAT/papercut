#!/usr/bin/env python3
"""Procedural sound effects and ambience beds (no samples, no licensing).

    .venv/bin/python tools/audio/sfx.py <kind> [seconds] <out.wav> [--seed N]
    .venv/bin/python tools/audio/sfx.py --list

On the timeline, use src "sfx:<kind>" and the sound is made for you.

Beds and textures are levelled to ~ -30 dBFS RMS and need a length. Touch sounds (tick, thock,
stamp...) have their own length, peak at -6 dBFS, and hit on their first sample, so an item's
start time is the moment of contact. Except the moves: whoosh and page peak halfway, slide lands
at 0.4 s. Give repeats different seeds so they don't sound copied (the timeline does it for you).

Recipes: new sounds as layers in JSON, no code (see "recipes" below; layer types in --list).
    .venv/bin/python tools/audio/sfx.py try <recipe> [-n 4]            seeds side by side on the review page
    .venv/bin/python tools/audio/sfx.py try <recipe> --vary bell.decay=0.6,1,1.6   one change, A/B
    .venv/bin/python tools/audio/sfx.py try <recipe> --set bell.gain=0.4 --set length=1.5
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000


# ---------- building blocks ----------
def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "lowpass", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "highpass", fs=SR, output="sos"), x)


def brown(n, r):
    x = np.cumsum(r.standard_normal(n))
    return hp(x, 20)


def pink(n, r):
    w = r.standard_normal(n)
    b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


def slow(n, r, rate=0.3, depth=1.0):
    """Smooth random 0..1 modulation."""
    k = max(4, int(n / SR * rate * 4) + 4)
    pts = r.random(k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    x = lp(x, max(0.05, rate), 1)
    return 1 - depth + depth * (x - x.min()) / (np.ptp(x) + 1e-9)


def env(n, a, d):
    """Attack/decay envelope, seconds."""
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4))


def place(out, x, t):
    i = int(t * SR)
    if i >= len(out):
        return
    m = min(len(x), len(out) - i)
    out[i:i + m] += x[:m]


def level(x, rms_db):
    rms = np.sqrt(np.mean(x ** 2)) + 1e-12
    return x * (10 ** (rms_db / 20) / rms)


def click(r, f=3000, q=0.004, amp=1.0):
    n = int(SR * q * 6)
    x = r.standard_normal(n) * env(n, 0.0003, q)
    return bp(x, f * 0.6, min(f * 1.6, SR / 2 - 100)) * amp


def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[:len(x)] += x
    return out


def tone(f, n, harm=(1,), phase=0.0):
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * h * t + phase * h) / h for h in harm)


# ---------- sounds ----------
def projector(n, r):
    """Film projector: soft 24 fps shutter flutter + motor hum + whir."""
    t = np.arange(n) / SR
    flutter = (0.5 + 0.5 * np.sin(2 * np.pi * 24 * t)) ** 6
    whir = bp(r.standard_normal(n), 500, 2500) * (0.3 + 0.7 * flutter)
    hum = 0.25 * tone(50, n, (1, 2, 3))
    out = whir + hum + 0.4 * bp(r.standard_normal(n), 2000, 6000) * flutter
    return level(out, -32)


def crackle(n, r):
    """Vinyl/optical-track crackle + hiss."""
    out = 0.15 * hp(r.standard_normal(n), 3000)
    k = int(n / SR * 9)
    for _ in range(k):
        place(out, click(r, r.uniform(1500, 7000), r.uniform(0.0008, 0.003), r.uniform(0.3, 3) ** 2), r.uniform(0, n / SR))
    return level(out, -36)


def room(n, r):
    """Quiet indoor room tone."""
    return level(lp(brown(n, r), 300) + 0.05 * lp(pink(n, r), 1500), -38)


def hall(n, r):
    """Big room air with a low, distant crowd murmur."""
    air = lp(pink(n, r), 1200) * slow(n, r, 0.1, 0.3)
    mur = np.zeros(n)
    for _ in range(14):                                   # voices, each a syllable-modulated band
        f = r.uniform(250, 700)
        syl = (np.clip(np.sin(2 * np.pi * r.uniform(3, 5.5) * np.arange(n) / SR + r.uniform(0, 6)), 0, 1) ** 2) * slow(n, r, 0.4, 0.9)
        mur += bp(r.standard_normal(n), f, f * 2.2) * syl
    return level(air + 0.6 * lp(mur, 1500), -36)


def machine(n, r):
    """Electromechanical room: mains hum, fans, and occasional relays."""
    out = 0.5 * tone(60, n, (1, 2, 3, 5)) * slow(n, r, 0.2, 0.15) + bp(r.standard_normal(n), 120, 900) * 0.6
    for _ in range(int(n / SR * 0.7)):
        place(out, click(r, r.uniform(1200, 2500), 0.006, 4.0), r.uniform(0, n / SR))
    return level(out, -32)


def motors(n, r):
    """Servo motors turning potentiometers: whirring glides, ratchets, a relay at each stop."""
    out = np.zeros(n)
    t = r.uniform(0.2, 0.8)
    while t < n / SR - 1:
        d = r.uniform(0.6, 1.6)
        m = int(d * SR)
        f0, f1 = r.uniform(180, 320), r.uniform(260, 520)
        f = np.linspace(f0, f1, m)
        ph = 2 * np.pi * np.cumsum(f) / SR
        w = sum(np.sin(ph * h) / h for h in (1, 2, 3, 4)) + 0.6 * bp(r.standard_normal(m), 800, 3000)
        e = np.minimum(1, np.arange(m) / (0.08 * SR)) * np.minimum(1, (m - np.arange(m)) / (0.12 * SR))
        teeth = 0.7 + 0.3 * np.sign(np.sin(ph * 0.05))       # gear ratchet
        place(out, w * e * teeth * 0.5, t)
        place(out, click(r, 1800, 0.008, 3.0), t + d)
        t += d + r.uniform(0.4, 1.8)
    return level(out, -24)


def relay(n, r):
    """One heavy relay/switch: a clunk with a short metallic ring."""
    out = np.zeros(n)
    place(out, mix(click(r, 700, 0.02, 20), click(r, 2400, 0.006, 8)), 0.02)
    m = int(0.25 * SR)
    place(out, tone(1800, m, (1, 2.7)) * env(m, 0.001, 0.05) * 0.15, 0.02)
    place(out, click(r, 1500, 0.008, 6), 0.11)                # the armature settling
    return level(out, -26)


def tubes(n, r):
    """Vacuum tube rack: 60 Hz buzz with odd harmonics, slight crackle."""
    t = np.arange(n) / SR
    buzz = np.tanh(3 * np.sin(2 * np.pi * 60 * t)) + 0.3 * np.tanh(4 * np.sin(2 * np.pi * 180 * t))
    out = bp(buzz, 60, 2000) * slow(n, r, 0.15, 0.2) + 0.3 * crackle(n, r) * 30
    return level(out, -32)


def city(n, r):
    """Distant night city through a window: traffic rumble swells, faint wind."""
    rum = lp(brown(n, r), 220) * slow(n, r, 0.08, 0.6)
    wind = bp(pink(n, r), 300, 1200) * slow(n, r, 0.05, 0.8) * 0.2
    return level(rum + wind, -34)


def clock(n, r):
    """Wall clock ticking."""
    out = np.zeros(n)
    for k, t in enumerate(np.arange(0.3, n / SR, 1.0)):
        place(out, click(r, 3200 if k % 2 else 2600, 0.006, 1.0), t)
    return level(out + 1e-4 * r.standard_normal(n), -42)


def paper(n, r):
    """Newspaper handling: rustles and a page turn."""
    out = np.zeros(n)
    t = r.uniform(0.1, 0.5)
    while t < n / SR - 0.5:
        d = r.uniform(0.15, 0.6)
        m = int(d * SR)
        x = bp(r.standard_normal(m), 1500, 7000) * (np.abs(lp(r.standard_normal(m), 30)) * 6) * np.hanning(m)
        place(out, x, t)
        t += d * r.uniform(0.4, 1.2) + (r.uniform(0.5, 2.5) if r.random() < 0.3 else 0)
    return level(out, -24)


def typewriter(n, r):
    """Typing in bursts, a bell and carriage return at line ends."""
    out = np.zeros(n)
    t, col = 0.3, 0
    while t < n / SR - 0.5:
        clack = mix(click(r, r.uniform(1800, 3200), 0.005, 3), 0.4 * click(r, 600, 0.01, 2))
        place(out, clack, t)
        col += 1
        if col > r.integers(35, 55):
            place(out, tone(2100, int(0.6 * SR)) * env(int(0.6 * SR), 0.001, 0.25) * 0.3, t + 0.15)
            m = int(0.5 * SR)
            place(out, bp(r.standard_normal(m), 400, 3000) * np.hanning(m) * 0.8, t + 0.4)
            t += 1.2
            col = 0
        else:
            t += r.uniform(0.07, 0.2) + (r.uniform(0.3, 0.9) if r.random() < 0.08 else 0)
    return level(out, -24)


def pencil(n, r):
    """Pencil strokes on paper."""
    out = np.zeros(n)
    t = 0.3
    while t < n / SR - 0.5:
        d = r.uniform(0.2, 0.9)
        m = int(d * SR)
        x = bp(r.standard_normal(m), 3000, 9000) * (0.5 + 0.5 * np.abs(np.sin(np.linspace(0, r.uniform(4, 14), m)))) * np.hanning(m)
        place(out, x, t)
        t += d + r.uniform(0.15, 1.2)
    return level(out, -28)


def powerdown(n, r):
    """A big switch, then the room's hum and fans winding down to silence."""
    t = np.arange(n) / SR
    k = np.clip(1 - t / (n / SR * 0.7), 0, 1) ** 1.5
    f = 60 * (0.35 + 0.65 * k)
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = sum(np.sin(ph * h) / h for h in (1, 2, 3, 5)) * k
    fan = bp(r.standard_normal(n), 120, 900) * k
    out = 0.5 * hum + 0.6 * fan
    place(out, mix(click(r, 900, 0.03, 30), click(r, 2500, 0.01, 10)), 0.05)
    return level(out, -28)


def water(n, r):
    """Night water: lapping against a hull, slow swells, wind, rigging creaks."""
    swell = slow(n, r, 0.12, 0.8)
    lap = lp(r.standard_normal(n), 700) * (np.abs(np.sin(np.pi * np.arange(n) / SR * r.uniform(0.35, 0.5))) ** 3) * swell
    wash = bp(pink(n, r), 400, 3000) * swell * 0.25
    wind = bp(pink(n, r), 200, 900) * slow(n, r, 0.04, 0.9) * 0.3
    out = lap + wash + wind
    for _ in range(int(n / SR * 0.15)):                    # rope / wood creaks
        m = int(r.uniform(0.3, 0.8) * SR)
        f = np.linspace(r.uniform(180, 260), r.uniform(220, 380), m)
        ph = 2 * np.pi * np.cumsum(f) / SR
        cr = signal.sawtooth(ph) * (np.abs(lp(r.standard_normal(m), 40)) * 4) * np.hanning(m)
        place(out, bp(cr, 300, 2500) * 0.15, r.uniform(0, n / SR - 1))
    return level(out, -30)


def drone(n, r):
    """Low unresolved pad for tension under the narration."""
    t = np.arange(n) / SR
    out = sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * a for f, a in ((55, 1), (55.4, 0.8), (82.4, 0.5), (110.3, 0.25), (164.8, 0.12)))
    out = out * slow(n, r, 0.05, 0.4) + 0.15 * lp(pink(n, r), 400)
    return level(out, -32)


# ---------- touch sounds: a sharp transient, a short material body, a small tail ----------
def modes(n, r, freqs, decays, amps):
    """A struck object: a few ringing partials, each slightly off so no two hits are the same."""
    t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * r.uniform(0.97, 1.03) * t) * np.exp(-t / (d * r.uniform(0.85, 1.15)))
               for f, d, a in zip(freqs, decays, amps))


def snapn(n, r, lo, hi, d):
    """The contact itself: a very short band of noise at full level from the first sample."""
    return bp(r.standard_normal(n), lo, hi) * np.exp(-np.arange(n) / SR / d)


def sweep(n, r, f0, f1, q=0.5):
    """Noise through a moving band, for things sliding through air or over a surface."""
    out, size = np.zeros(n), 1024
    win = np.hanning(size)
    for i in range(-size // 2, n, size // 2):
        f = f0 * (f1 / f0) ** np.clip(i / n, 0, 1)
        g = bp(r.standard_normal(size * 2), f * (1 - q / 2), min(f * (1 + q), SR / 2 - 100))[size:] * win
        a, b = max(0, i), min(n, i + size)
        out[a:b] += g[a - i:b - i]
    return out


def tick(n, r):
    """Tiny crisp tick: list items, counters, small text."""
    return snapn(n, r, 3500, 14000, 0.0012) + 0.25 * modes(n, r, (3900, 6100), (0.006, 0.004), (1, 0.6))


def click_on(n, r):
    """Mechanical button: press and release."""
    x = snapn(n, r, 1500, 9000, 0.002) + 0.5 * modes(n, r, (420, 1900), (0.012, 0.006), (1, 0.6))
    place(x, 0.45 * snapn(n, r, 2500, 11000, 0.0015), r.uniform(0.055, 0.075))
    return x


def thock(n, r):
    """Deep keyboard / wooden block knock: something set down, a card landing."""
    return 0.5 * snapn(n, r, 900, 6000, 0.002) + modes(n, r, (210, 480, 1150), (0.035, 0.02, 0.008), (1, 0.6, 0.35))


def snap(n, r):
    """Sharp snap: a part locking into place, a hard cut."""
    x = 0.5 * snapn(n, r, 2000, 12000, 0.001)
    place(x, snapn(n, r, 1200, 10000, 0.004) + 0.5 * modes(n, r, (850, 2300), (0.012, 0.007), (1, 0.6)), 0.012)
    return x


def pop(n, r):
    """Soft round pop: something appearing."""
    t = np.arange(n) / SR
    f = 320 + 520 * (1 - np.exp(-t / 0.012))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.028) + 0.15 * snapn(n, r, 2000, 9000, 0.001)


def stamp(n, r):
    """Heavy stamp: titles, verdicts, big numbers."""
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-t / 0.02)) / SR) * np.exp(-t / 0.09)
    return thud + 0.5 * snapn(n, r, 600, 7000, 0.004) + 0.12 * snapn(n, r, 300, 2500, 0.06)


def latch(n, r):
    """Metal latch: two small clacks with a short ring."""
    ring = lambda a: a * (snapn(n, r, 1800, 11000, 0.0018) + 0.4 * modes(n, r, (1350, 2950, 4700), (0.03, 0.02, 0.012), (1, 0.7, 0.4)))
    x = ring(0.7)
    place(x, ring(1.0), r.uniform(0.07, 0.1))
    return x


def glass(n, r):
    """Glass tap: highlights, a clean little accent."""
    return 0.3 * snapn(n, r, 4000, 15000, 0.001) + modes(n, r, (2100, 5300, 8900), (0.16, 0.08, 0.04), (1, 0.45, 0.2))


def page(n, r):
    """One page flick: cuts between documents, chapters."""
    x = sweep(n, r, 1800, 6500) * np.hanning(n) ** 0.7 * (0.5 + 0.5 * slow(n, r, 25, 1.0))
    place(x, 0.5 * np.abs(x).max() * snapn(n, r, 1500, 9000, 0.004), 0.75 * n / SR)
    return x


def slide(n, r):
    """Something sliding across a table and stopping: panels moving in."""
    e = np.minimum(1, np.arange(n) / (0.03 * SR)) * np.linspace(1, 0.25, n)
    e[int(0.8 * n):] *= np.linspace(1, 0, n - int(0.8 * n)) ** 2
    x = sweep(n, r, 2600, 900, 0.8) * e
    k = 0.9 * np.abs(x).max()
    place(x, k * modes(n, r, (260, 700), (0.025, 0.012), (1, 0.5)), 0.8 * n / SR)
    return x


def whoosh(n, r):
    """Fast air pass: camera moves and transitions. Loudest in the middle."""
    return sweep(n, r, 400, 2600, 0.9) * np.hanning(n) ** 2


def stroke(n, r):
    """One pen or pencil stroke on paper: give it the length of the drawn line."""
    grit = 0.35 + 0.65 * slow(n, r, 45, 1.0)
    e = np.minimum(1, np.arange(n) / (0.012 * SR)) * np.linspace(1, 0.55, n) * np.minimum(1, (n - np.arange(n)) / (0.05 * SR))
    x = bp(r.standard_normal(n), 2200, 8500) * grit * e
    place(x, 0.8 * np.abs(x).max() * snapn(n, r, 1500, 8000, 0.002), 0)
    return x


def door(n, r):
    """A door opening: the handle, the latch letting go, a slow creak, air."""
    x = np.zeros(n)
    place(x, 0.8 * latch(int(0.3 * SR), r), 0.0)
    place(x, 0.9 * thock(int(0.2 * SR), r), 0.28)
    m = n - int(0.4 * SR)
    f = 150 * (1 + 0.7 * slow(m, r, 1.2, 1.0)) * np.linspace(1, 1.35, m)
    stick = np.diff(np.floor(np.cumsum(f) / SR * r.uniform(0.95, 1.05)), prepend=0)      # the hinge sticks and slips
    creak = sum(bp(stick, c * 0.85, c * 1.15) * a for c, a in ((520, 1), (1180, 0.7), (2350, 0.35)))
    e = np.hanning(m) ** 0.6 * (0.35 + 0.65 * slow(m, r, 2.5, 1.0))
    creak *= e
    place(x, 0.35 * creak / (np.abs(creak).max() + 1e-9) + 0.02 * lp(pink(m, r), 900) * np.hanning(m), 0.4)
    return x


TOUCH = {"tick": (tick, 0.06), "click": (click_on, 0.18), "thock": (thock, 0.25), "snap": (snap, 0.14), "pop": (pop, 0.2),
         "stamp": (stamp, 0.5), "latch": (latch, 0.35), "glass": (glass, 0.9), "page": (page, 0.35), "slide": (slide, 0.5),
         "whoosh": (whoosh, 0.5), "stroke": (stroke, 0.5),
         "door": (door, 2.6)}

KINDS = {f.__name__: f for f in (projector, crackle, room, hall, machine, motors, relay, tubes, city, clock, paper,
                                  typewriter, pencil, powerdown, water, drone)}


# ---------- recipes: sounds described as layers in a JSON file ----------
# tools/audio/sounds/<name>.json (shared) or <project>/sounds/<name>.json (one video; wins).
# A recipe is a touch sound: it peaks at -6 dBFS and should start on its first sample. If the
# moment that matters comes later (a bell after a crank), say so with "hit": seconds.
#
# {"about": "...", "length": 2.0, "hit": 0.27, "room": {"size": 0.25, "mix": 0.1, "tone": 6000},
#  "layers": [{"type": "hit", "at": 0, "gain": 0.8, ...}, ...]}
#
# Every layer takes at (s), gain, name (for `try --vary`), length (s; default: to the end).
# Each render varies a little by seed: ring partials drift +-3 %, timings and levels by "jitter".
RECIPE_DIRS = [Path(__file__).with_name("sounds")]


def recipe_path(name):
    for d in RECIPE_DIRS:
        p = d / f"{name}.json"
        if p.is_file():
            return p
    return None


def recipes():
    seen = {}
    for d in reversed(RECIPE_DIRS):
        for p in sorted(d.glob("*.json")) if d.is_dir() else []:
            seen[p.stem] = p
    return seen


def L_hit(n, r, p):
    """The contact: band of noise, full level at once. band [lo, hi] Hz, decay s."""
    lo, hi = p.get("band", [1200, 9000])
    return snapn(n, r, lo, min(hi, SR / 2 - 200), p.get("decay", 0.002))


def L_ring(n, r, p):
    """Struck object. freqs, decays (s), amps; spread (pitch drift per render, 0.03);
    shimmer 0..1 adds a faint second partial a few Hz off (keep low: high values wobble)."""
    t = np.arange(n) / SR
    fs, ds = p["freqs"], p.get("decays", [0.05] * len(p["freqs"]))
    amps, sp, sh = p.get("amps", [1] * len(fs)), p.get("spread", 0.03), p.get("shimmer", 0)
    x = np.zeros(n)
    for f, d, a in zip(fs, ds, amps):
        f *= r.uniform(1 - sp, 1 + sp)
        d *= r.uniform(0.85, 1.15)
        w = np.sin(2 * np.pi * f * t)
        if sh:
            w = (w + sh * np.sin(2 * np.pi * (f + r.uniform(0.8, 2.2)) * t)) / (1 + sh)
        x += a * w * np.exp(-t / d)
    return x * np.minimum(1, t / p.get("attack", 0.0005))


def L_clicks(n, r, p):
    """A run of clicks: ratchets, crank pawls, a zipper. count, span (s), curve (>1 slows at the end),
    band, decay, ring (optional freqs for a little metal in each click)."""
    x, c = np.zeros(n), int(0.04 * SR)
    lo, hi = p.get("band", [2200, 10000])
    k = p.get("count", 7)
    for t in p.get("span", 0.13) * np.linspace(0, 1, k) ** p.get("curve", 1.25):
        a = 1 - p.get("vary", 0.45) * r.random()
        y = snapn(c, r, lo, hi, p.get("decay", 0.0011))
        if p.get("ring"):
            y += 0.35 * modes(c, r, p["ring"], [0.006] * len(p["ring"]), [1, 0.6, 0.4][:len(p["ring"])])
        place(x, a * y, t)
    return x


def L_sweep(n, r, p):
    """Noise through a moving band: slides, rolls, air. from/to Hz, q, attack s, end (level at the end, 0..1),
    bumps (Hz: a rolling rumble, e.g. drawer runners), grain (0..1 roughness)."""
    e = np.minimum(1, np.arange(n) / (p.get("attack", 0.03) * SR)) * np.linspace(1, p.get("end", 1.0), n)
    e *= np.minimum(1, (n - np.arange(n)) / (0.01 * SR))
    x = sweep(n, r, p.get("from", 900), p.get("to", 420), p.get("q", 0.8))
    if p.get("grain"):
        x *= 1 - p["grain"] + p["grain"] * slow(n, r, 30, 1.0)
    x = x / (np.abs(x).max() + 1e-9)
    if p.get("bumps"):
        b = np.zeros(n)
        b[::max(1, int(SR / p["bumps"]))] = 1
        b = lp(b * r.uniform(0.5, 1, n), 400)
        x += 0.6 * b / (np.abs(b).max() + 1e-9)
    return x * e


def L_scatter(n, r, p):
    """Many tiny hits thinning out: coins, gravel, beads. count, spread (s), freq [lo, hi] Hz,
    ratios (partials of each piece), decay (s), fade (s: how fast they thin out)."""
    x, c = np.zeros(n), int(0.15 * SR)
    lo, hi = p.get("freq", [3800, 7600])
    ratios = p.get("ratios", [1, 1.48, 2.1])
    d = p.get("decay", 0.05)
    for _ in range(p.get("count", 14)):
        t = p.get("spread", 0.35) * r.exponential(0.35)
        f = r.uniform(lo, hi)
        a = r.uniform(0.3, 1) * np.exp(-t / p.get("fade", 0.4))
        y = modes(c, r, [f * k for k in ratios], [d / (i + 1) for i in range(len(ratios))], [1 / (i + 1) for i in range(len(ratios))])
        place(x, a * (y + 0.4 * snapn(c, r, min(5000, hi), 16000, 0.0006)), t)
    return x


def L_tone(n, r, p):
    """A pitched note, optionally gliding: pops, blips, mallets. freq, to (Hz), glide (s),
    attack, decay (s), harmonics [amp of 1st, 2nd, ...]."""
    t = np.arange(n) / SR
    f0, f1 = p.get("freq", 440), p.get("to", p.get("freq", 440))
    f = f1 + (f0 - f1) * np.exp(-t / max(p.get("glide", 0.02), 1e-4))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(a * np.sin(ph * (i + 1)) for i, a in enumerate(p.get("harmonics", [1])))
    return x * np.minimum(1, t / p.get("attack", 0.001)) * np.exp(-t / p.get("decay", 0.1))


def L_noise(n, r, p):
    """Shaped band of noise: breath, air, hiss. band, attack, decay (s)."""
    lo, hi = p.get("band", [300, 6000])
    t = np.arange(n) / SR
    return bp(r.standard_normal(n), lo, min(hi, SR / 2 - 200)) * np.minimum(1, t / p.get("attack", 0.01)) * np.exp(-t / p.get("decay", 0.2))


def L_sound(n, r, p):
    """Another sound as a layer: a built-in touch sound or another recipe. kind."""
    k = p["kind"]
    if k in TOUCH:
        f, length = TOUCH[k]
        y = f(int(p.get("length", length) * SR), r)
    else:
        y = render_recipe(load_recipe(k), int(r.integers(1 << 30)))
    return y / (np.abs(y).max() + 1e-9)


LAYERS = {k[2:]: v for k, v in globals().items() if k.startswith("L_")}


def room_ir(r, size=0.25, tone=6000):
    """A small room: a few early reflections, then a soft decaying tail."""
    n = int(size * SR * 1.5)
    t = np.arange(n) / SR
    tail = lp(r.standard_normal(n), tone) * np.exp(-t / (size / 6.9))
    for d in r.uniform(0.004, 0.025, 5):
        i = int(d * SR)
        tail[i] += r.uniform(0.4, 0.9)
    tail[:int(0.003 * SR)] = 0
    return tail / np.sqrt(np.sum(tail ** 2))


def load_recipe(name):
    p = recipe_path(name)
    if not p:
        sys.exit(f"no recipe called {name}")
    return json.loads(p.read_text())


def render_recipe(rec, seed):
    r = np.random.default_rng(seed)
    n = int(rec.get("length", 1.0) * SR)
    x = np.zeros(n)
    for p in rec["layers"]:
        if p.get("off"):
            continue
        if p["type"] not in LAYERS:
            sys.exit(f"unknown layer type {p['type']}; one of {', '.join(LAYERS)}")
        j = p.get("jitter", 0)
        at = max(0.0, p.get("at", 0) + (r.uniform(-j, j) * 0.02 if j and p.get("at", 0) else 0))
        m = int(p.get("length", rec.get("length", 1.0) - at) * SR)
        if m <= 0:
            continue
        y = LAYERS[p["type"]](m, r, p)
        y = y / (np.abs(y).max() + 1e-9)
        place(x, p.get("gain", 1.0) * (1 - j * r.random() * 0.3) * y, at)
    room = rec.get("room")
    if room and room.get("mix", 0) > 0:
        wet = signal.fftconvolve(x, room_ir(r, room.get("size", 0.25), room.get("tone", 6000)))[:n]
        x = x + room["mix"] * wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max()
    return x


def set_path(rec, key, value):
    """layer-name.field=value, or field=value for the recipe itself."""
    if "." in key:
        name, field = key.split(".", 1)
        hits = [p for p in rec["layers"] if p.get("name") == name]
        if not hits:
            sys.exit(f"no layer named {name}")
        for p in hits:
            p[field] = value
    else:
        rec[key] = value


def finish(x, out):
    k = min(int(0.01 * SR), len(x) // 4)
    x[-k:] *= np.linspace(1, 0, k)                       # only the end is faded; the hit stays sharp
    sf.write(out, (x * 0.5 / (np.abs(x).max() + 1e-12)).astype(np.float32), SR, subtype="PCM_24")
    return out


def make(kind, seconds, out, seed=1, fade=0.5):
    r = np.random.default_rng(seed)
    if kind not in TOUCH and kind not in KINDS and recipe_path(kind):
        rec = load_recipe(kind)
        if seconds:
            rec["length"] = seconds
        return finish(render_recipe(rec, seed), out)
    if kind in TOUCH:
        f, length = TOUCH[kind]
        n = int((seconds or length) * SR)
        x = f(n, r)
        k = min(int(0.01 * SR), n // 4)
        x[-k:] *= np.linspace(1, 0, k)                   # only the end is faded; the hit stays sharp
        sf.write(out, (x * 0.5 / np.abs(x).max()).astype(np.float32), SR, subtype="PCM_24")
        return out
    if not seconds:
        sys.exit(f"{kind} needs a length in seconds")
    n = int(seconds * SR)
    x = KINDS[kind](n, r).astype(np.float32)
    f = min(int(fade * SR), n // 2)
    if f:
        ramp = np.linspace(0, 1, f, dtype=np.float32)
        x[:f] *= ramp
        x[-f:] *= ramp[::-1]
    peak = np.abs(x).max()
    if peak > 0.7:                                       # keep sparse spot effects from spiking
        x *= 0.7 / peak
    sf.write(out, x, SR, subtype="PCM_16")
    return out


def parse_value(v):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def cmd_try(a):
    """Render variations of a recipe and post them to the review page."""
    rec = load_recipe(a.name)
    for kv in a.set or []:
        k, v = kv.split("=", 1)
        set_path(rec, k, parse_value(v))
    out = Path(".cache/sfx-try") if Path(".cache").is_dir() else Path(__file__).resolve().parents[2] / ".cache" / "sfx-try"
    out.mkdir(parents=True, exist_ok=True)
    files, labels = [], []
    if a.vary:
        k, vs = a.vary.split("=", 1)
        for v in vs.split(","):
            rr = json.loads(json.dumps(rec))
            set_path(rr, k, parse_value(v))
            f = out / f"{a.name}_{slugify(k)}_{slugify(v)}.wav"
            files.append(str(finish(render_recipe(rr, a.seed), f)))
            labels.append(f"{k}={v}")
    else:
        for i in range(a.n):
            f = out / f"{a.name}_seed{a.seed + i}.wav"
            files.append(str(finish(render_recipe(rec, a.seed + i), f)))
            labels.append(f"seed {a.seed + i}")
    note = a.note or rec.get("about", "")
    if a.set:
        note += f"  (set: {', '.join(a.set)})"
    if a.no_post:
        print("\n".join(files))
        return
    review = Path(__file__).resolve().parents[1] / "review" / "review.py"
    subprocess.run([sys.executable, str(review), "post", a.name, *files, "--labels", ",".join(l.replace(",", ";") for l in labels),
                    "--note", note], check=True)


def slugify(s):
    return "".join(c if c.isalnum() or c in ".-" else "-" for c in str(s))[:40]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "try":
        ap = argparse.ArgumentParser(prog="sfx.py try", description="Render variations of a recipe and post them to the review page.")
        ap.add_argument("_"); ap.add_argument("name")
        ap.add_argument("-n", type=int, default=4, help="how many seeds (default 4)")
        ap.add_argument("--seed", type=int, default=1)
        ap.add_argument("--vary", help="one value per option, same seed: bell.decay=0.6,1,1.5")
        ap.add_argument("--set", action="append", help="change a value first: bell.gain=0.4 (repeatable)")
        ap.add_argument("--note"); ap.add_argument("--dir", help="project folder (its sounds/ wins)")
        ap.add_argument("--no-post", action="store_true", help="only write the files")
        a = ap.parse_args()
        if a.dir:
            RECIPE_DIRS.insert(0, Path(a.dir) / "sounds")
        elif Path("sounds").is_dir():
            RECIPE_DIRS.insert(0, Path("sounds").resolve())
        cmd_try(a)
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", nargs="?")
    ap.add_argument("rest", nargs="*", help="[seconds] out.wav")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--dir", help="project folder: recipes in its sounds/ win over the shared ones")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.dir:
        RECIPE_DIRS.insert(0, Path(a.dir) / "sounds")
    if a.list or not a.kind:
        print("touch sounds (own length)")
        for k, (f, d) in TOUCH.items():
            print(f"  {k:11s} {d:4.2f}s  {f.__doc__}")
        print("beds and textures (give a length)")
        for k, f in sorted(KINDS.items()):
            print(f"  {k:11s} {(f.__doc__ or '').strip().splitlines()[0]}")
        rs = recipes()
        if rs:
            print("recipes (tools/audio/sounds, project sounds/)")
            for k, p in rs.items():
                rec = json.loads(p.read_text())
                hit = f", hits at {rec['hit']}s" if rec.get("hit") else ""
                print(f"  {k:11s} {rec.get('length', 1.0):4.2f}s  {rec.get('about', '')}{hit}")
        print("recipe layer types: " + ", ".join(LAYERS))
        sys.exit(0)
    if a.kind not in TOUCH and a.kind not in KINDS and not recipe_path(a.kind):
        sys.exit(f"no sound called {a.kind}; see --list")
    if not 1 <= len(a.rest) <= 2:
        ap.error("give [seconds] out.wav")
    print(make(a.kind, float(a.rest[0]) if len(a.rest) == 2 else None, a.rest[-1], a.seed))
