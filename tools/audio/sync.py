"""Find the time offset between two recordings of the same moment (e.g. webcam + phone).
Cross-correlates their audio (PHAT-weighted, 300-3000 Hz) at several points and reports
offset = time_in_A - time_in_B, so B's frame at t plays at A's t + offset.
A clap or snap at the start makes the first estimate sure; the later ones measure drift.

usage: sync.py A.(mp4|wav) B.(mov|wav) [--guess 4.0] [--search 8] [--points 6] [--stream 0]
"""
import argparse, subprocess, sys
import numpy as np

SR = 16000

def load(path, stream):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", f"0:a:{stream}", "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def estimate(a, b, t, guess, search, dur):
    seg = a[int(t * SR): int((t + dur) * SR)]
    j0 = int((t - guess - search) * SR)
    other = b[max(0, j0): j0 + len(seg) + int(2 * search * SR)]
    if len(seg) < SR or len(other) < len(seg):
        return None
    n = 1 << int(np.ceil(np.log2(len(seg) + len(other))))
    A, B = np.fft.rfft(seg, n), np.fft.rfft(other, n)
    f = np.fft.rfftfreq(n, 1 / SR)
    X = np.where((f > 300) & (f < 3000), B * np.conj(A), 0)
    cc = np.fft.irfft(X / (np.abs(X) + 1e-9), n)[: len(other)]
    k = int(np.argmax(cc))
    side = np.sort(cc)[-50:-1].mean()
    return t - (max(0, j0) + k) / SR, cc[k] / (side + 1e-9)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("a"); p.add_argument("b")
    p.add_argument("--guess", type=float, default=0.0, help="rough offset, if known (e.g. from snaps)")
    p.add_argument("--search", type=float, default=8.0, help="seconds either side of the guess")
    p.add_argument("--points", type=int, default=6)
    p.add_argument("--window", type=float, default=40.0)
    p.add_argument("--stream", type=int, default=0, help="audio stream of B (phones store several)")
    o = p.parse_args()
    a, b = load(o.a, 0), load(o.b, o.stream)
    start = max(0.0, o.guess + o.search)
    end = min(len(a) / SR, len(b) / SR + o.guess - o.search) - o.window
    rows = []
    for t in np.linspace(start, max(start, end), o.points):
        r = estimate(a, b, float(t), o.guess, o.search, o.window)
        if r:
            rows.append((t, *r))
            print(f"A {t:7.1f}s  offset {r[0]:+.4f}s  peak/sidelobe {r[1]:.1f}")
    good = [r[1] for r in rows if r[2] > 1.6]
    if not good:
        sys.exit("no clear match: give a closer --guess or a wider --search")
    print(f"offset {np.median(good):+.4f}s (A = B + offset), drift {max(good) - min(good):.4f}s over {len(good)} points")

if __name__ == "__main__":
    main()
