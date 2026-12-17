#!/usr/bin/env python3
"""Make a home voice take sound closer to a studio read: repair clipping, turn breaths
down, then a dry broadcast chain (light denoise, de-mud, presence, air, compression,
de-ess, loudness). No reverb: studio voice is close and dry.

    .venv/bin/python tools/audio/studio_voice.py voice/take.wav [voice/take_studio.wav]
        --breath-db 0    turn breaths down by this many dB (off by default; ducking can leave artifacts)
        --lufs -16       target loudness (-14 for TikTok/Reels/Shorts)
        --denoise 0      spectral noise reduction in dB (off by default: it leaves a grainy texture;
                         only use ~6-10 on a noisy room)

Breaths are found as stretches that are quieter than speech but louder than the room,
unpitched, noisy (spectrally flat) and at least ~0.2 s long; they're ducked with short
fades rather than cut, so timing and natural pauses are kept.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000


def ff(args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def find_breaths(x, sr, min_len=0.2):
    hop, win = int(0.01 * sr), int(0.03 * sr)
    n = (len(x) - win) // hop
    rms, voiced, flat = np.zeros(n), np.zeros(n, bool), np.zeros(n)
    lo_lag, hi_lag = int(sr / 400), int(sr / 75)
    w = np.hanning(win)
    for i in range(n):
        f = x[i * hop:i * hop + win] * w
        rms[i] = np.sqrt(np.mean(f ** 2)) + 1e-9
        ac = np.correlate(f, f, "full")[win - 1:]
        if ac[0] > 0:
            voiced[i] = ac[lo_lag:hi_lag].max() / ac[0] > 0.45          # periodic = voiced speech
        spec = np.abs(np.fft.rfft(f)) + 1e-9
        flat[i] = np.exp(np.mean(np.log(spec))) / np.mean(spec)        # 1 = white noise, ~0 = tonal
    db = 20 * np.log10(rms)
    speech, room = np.percentile(db, 95), np.percentile(db, 10)
    cand = (db > room + 5) & (db < speech - 14) & ~voiced & (flat > 0.2)
    # group frames, allow 30 ms holes
    regions, start, gap = [], None, 0
    for i, c in enumerate(cand):
        if c:
            start = i if start is None else start
            gap = 0
        elif start is not None:
            gap += 1
            if gap > 3:
                regions.append((start, i - gap))
                start, gap = None, 0
    if start is not None:
        regions.append((start, n - 1))
    out = []
    for a, b in regions:
        if (b - a + 1) * hop / sr >= min_len and not voiced[a:b + 1].any():
            out.append((a * hop / sr, (b * hop + win) / sr))
    return out, speech, room


def duck(x, sr, regions, db, fade=0.03):
    g = np.ones(len(x))
    k = 10 ** (-db / 20)
    f = int(fade * sr)
    for t0, t1 in regions:
        a, b = int(t0 * sr), min(len(x), int(t1 * sr))
        if b - a < 2 * f:
            continue
        env = np.ones(b - a) * k
        env[:f] = np.linspace(1, k, f)
        env[-f:] = np.linspace(k, 1, f)
        g[a:b] = np.minimum(g[a:b], env)
    return x * g


CHAIN = ("highpass=f=65:p=2,"
         "equalizer=f=140:t=q:w=0.9:g=2,"                # body / chest
         "equalizer=f=300:t=q:w=1.4:g=-2,"               # a little mud off (not more: thins the voice)
         "equalizer=f=3000:t=q:w=1.4:g=1.5,"             # gentle presence
         "highshelf=f=10000:g=1,"                        # a touch of air
         "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2,"
         "deesser=i=0.3:m=0.5:f=0.5")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--breath-db", type=float, default=0)
    ap.add_argument("--lufs", type=float, default=-16)
    ap.add_argument("--denoise", type=float, default=0)
    a = ap.parse_args()
    out = Path(a.out or str(Path(a.inp).with_name(Path(a.inp).stem + "_studio.wav")))
    with tempfile.TemporaryDirectory() as td:
        pre, mid = Path(td) / "pre.wav", Path(td) / "mid.wav"
        ff(["-i", a.inp, "-af", "aformat=channel_layouts=mono,adeclip", "-ar", str(SR), "-c:a", "pcm_f32le", str(pre)])
        x, sr = sf.read(pre, dtype="float64")
        regions, speech, room = find_breaths(x, sr) if a.breath_db > 0 else ([], 0, 0)
        sf.write(mid, duck(x, sr, regions, a.breath_db), sr, subtype="FLOAT")
        # two-pass loudness: measure after the chain, then apply exact gain + limiter
        chain = (f"afftdn=nr={a.denoise}:nf=-60:tn=1," if a.denoise > 0 else "") + CHAIN
        meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mid), "-filter_complex", f"[0:a]{chain},ebur128", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        cur = float([l for l in meas.splitlines() if l.strip().startswith("I:")][-1].split()[1])
        gain = a.lufs - cur
        ff(["-i", str(mid), "-filter_complex", f"[0:a]{chain},volume={gain:.2f}dB,alimiter=limit=0.84:attack=2:release=60:level=disabled[o]",
            "-map", "[o]", "-ar", str(SR), "-c:a", "pcm_s24le", str(out)])
    print(f"{out}: {len(regions)} breaths turned down {a.breath_db:g} dB, loudness {a.lufs:g} LUFS")
    for t0, t1 in regions:
        print(f"  breath {t0:6.2f}-{t1:6.2f}s")


if __name__ == "__main__":
    main()
