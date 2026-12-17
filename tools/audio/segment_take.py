#!/usr/bin/env python3
"""Split one long natural read of a script into sentences and paragraphs.

    .venv/bin/python tools/audio/segment_take.py voice/full_take.wav script.txt \
        [--out voice/narration.wav] [--timing anim/timing.json] [--max-pause 1.2] [--para-pause 1.6]

- Transcribes the take with word times (faster-whisper) and matches it to the script.
- Retakes: if a sentence was read more than once, the LAST good reading is kept and the
  earlier ones are cut out, so you can just pause and re-read after a flub.
- Keeps your pacing; only shortens pauses longer than --max-pause (between sentences)
  or --para-pause (between paragraphs). Nothing is ever lengthened.
- Writes the narration wav and a timing file in the same format as tools/tts/narrate.py
  (paragraph start/dur, sentence starts/ends), so shots and sound cues re-time from it.
"""
import argparse
import difflib
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000


def norm_words(text):
    t = text.lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"(\d),(\d)", r"\1\2", t)
    return [w for w in re.findall(r"[a-z0-9']+", t)]


def sentences(par):
    return [s for s in re.split(r"(?<=[.!?])\s+", par.strip()) if s]


def transcribe(path):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=16)
    segs, _ = m.transcribe(str(path), language="en", word_timestamps=True, vad_filter=False)
    words = []
    for s in segs:
        for w in s.words:
            for piece in norm_words(w.word):
                words.append((piece, w.start, w.end))
    return words


def similarity(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def match_sentence(sw, tw, pos, next_sw, search=400):
    """Best window for sentence words `sw` in transcript words `tw` from `pos`. Among
    good matches, prefer the last one before the next sentence starts (= the retake)."""
    n = len(sw)
    best, cands = None, []
    hi = min(len(tw), pos + search)
    for start in range(pos, hi):
        for ln in (n - 2, n - 1, n, n + 1, n + 2):
            if ln < 1 or start + ln > len(tw):
                continue
            r = similarity(sw, [w[0] for w in tw[start:start + ln]])
            if best is None or r > best[0]:
                best = (r, start, start + ln)
            if r >= 0.8:
                cands.append((r, start, start + ln))
    if not best:
        return None
    if cands:
        # group good windows into separate readings (windows that overlap are the same reading)
        cands.sort(key=lambda c: c[1])
        readings, cur = [], [cands[0]]
        for c in cands[1:]:
            if c[1] < max(x[2] for x in cur) - 1:
                cur.append(c)
            else:
                readings.append(cur)
                cur = [c]
        readings.append(cur)
        # a later reading only counts if it starts before the next sentence does
        limit = len(tw)
        if next_sw:
            for st in range(best[2], hi):
                if similarity(next_sw, [w[0] for w in tw[st:st + len(next_sw)]]) >= 0.8:
                    limit = st
                    break
        readings = [r for r in readings if min(c[1] for c in r) < limit]
        if readings:
            last = readings[-1]
            top = max(c[0] for c in last)
            return min((c for c in last if c[0] >= top - 0.02), key=lambda c: c[1])   # best, earliest start
    return best


def refiner(x):
    """Snap whisper word times to where the voice actually starts/stops (10 ms frames)."""
    hop = SR // 100
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1)) + 1e-9)
    floor, loud = np.percentile(db, 10), np.percentile(db, 95)
    thr = floor + 0.35 * (loud - floor)

    def start(t0, t_limit):
        i = max(0, int((t0 - 0.15) * 100))
        stop = min(n, int(t_limit * 100))
        while i < stop and db[i] < thr:
            i += 1
        return i / 100 if i < stop else t0

    def end(t1, t_floor):
        i = min(n - 1, int((t1 + 0.25) * 100))
        lo = int(t_floor * 100)
        while i > lo and db[i] < thr:
            i -= 1
        return (i + 1) / 100
    return start, end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("take")
    ap.add_argument("script")
    ap.add_argument("--out", default="voice/narration.wav")
    ap.add_argument("--timing", default="anim/timing.json")
    ap.add_argument("--max-pause", type=float, default=1.2)
    ap.add_argument("--para-pause", type=float, default=1.6)
    ap.add_argument("--lead", type=float, default=1.5)
    ap.add_argument("--tail", type=float, default=4.0)
    a = ap.parse_args()

    paras = [p.strip() for p in Path(a.script).read_text().split("\n\n") if p.strip()]
    flat = [(pi, si, s) for pi, p in enumerate(paras) for si, s in enumerate(sentences(p))]
    print("transcribing...", flush=True)
    tw = transcribe(a.take)
    x, sr = sf.read(a.take, dtype="float32", always_2d=True)
    x = x.mean(1)
    if sr != SR:
        import scipy.signal as sps
        x = sps.resample_poly(x, SR, sr).astype(np.float32)

    snap_start, snap_end = refiner(x)
    picks, pos, dropped = [], 0, []
    for k, (pi, si, s) in enumerate(flat):
        sw = norm_words(s)
        nxt = norm_words(flat[k + 1][2]) if k + 1 < len(flat) else None
        m = match_sentence(sw, tw, pos, nxt)
        if not m or m[0] < 0.55:
            dropped.append(s)
            continue
        r, i0, i1 = m
        skipped = [w[0] for w in tw[pos:i0]]
        s0 = snap_start(tw[i0][1], tw[i1 - 1][2])
        s1 = snap_end(tw[i1 - 1][2], s0)
        picks.append((pi, si, s0, s1, r, skipped))
        pos = i1

    # assemble: each sentence from its words (+ small pads), pauses capped
    PRE, POST = 0.08, 0.18
    out, t, abs_marks = [], a.lead, []                                # abs_marks: (para, speech start, speech end)
    for j, (pi, si, s0, s1, r, skipped) in enumerate(picks):
        a0 = max(0.0, s0 - PRE)
        seg = x[int(a0 * SR):int((s1 + POST) * SR)]
        if j:
            natural = s0 - picks[j - 1][3]
            cap = a.para_pause if pi != picks[j - 1][0] else a.max_pause
            if skipped:                                               # a cut-out retake: use a normal pause
                natural = min(natural, 0.6 if pi == picks[j - 1][0] else cap)
            t = out[-1][0] + len(out[-1][1]) / SR - POST - (s0 - a0) + max(0.25, min(natural, cap))
        out.append((t, seg))
        abs_marks.append((pi, t + (s0 - a0), t + (s0 - a0) + (s1 - s0)))
    t = out[-1][0] + len(out[-1][1]) / SR if out else a.lead
    items = []
    for pi in sorted({m[0] for m in abs_marks}):
        ms = [m for m in abs_marks if m[0] == pi]
        p0 = ms[0][1]
        items.append({"n": pi + 1, "start": round(p0, 3), "dur": round(ms[-1][2] - p0, 3),
                      "sentences": [round(m[1] - p0, 3) for m in ms], "ends": [round(m[2] - p0, 3) for m in ms]})
    total = t + a.tail
    y = np.zeros(int(total * SR) + 1, np.float32)
    f = int(0.01 * SR)
    for t0, seg in out:
        seg = seg.copy()
        if len(seg) > 2 * f:
            seg[:f] *= np.linspace(0, 1, f)
            seg[-f:] *= np.linspace(1, 0, f)
        i = int(t0 * SR)
        y[i:i + len(seg)] += seg
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sf.write(a.out, y, SR, subtype="PCM_24")
    Path(a.timing).parent.mkdir(parents=True, exist_ok=True)
    Path(a.timing).write_text(json.dumps({"total": round(total, 3), "paragraphs": items, "source": str(a.take)}, indent=1))

    retakes = sum(1 for p in picks if len(p[5]) >= 3)  # words left out between sentences
    print(f"{len(picks)}/{len(flat)} sentences placed, {retakes} retake(s) cut, total {total:.1f}s -> {a.out}, {a.timing}")
    for p in picks:
        if len(p[5]) >= 3:
            print(f"  cut before p{p[0] + 1} s{p[1] + 1}: \"{' '.join(p[5][:12])}{' ...' if len(p[5]) > 12 else ''}\"")
        if p[4] < 0.8:
            print(f"  check p{p[0] + 1} s{p[1] + 1}: only a {p[4]:.0%} match to the script (ad-lib or misread?)")
    for s in dropped:
        print(f"  NOT FOUND in the take: {s[:70]}")


if __name__ == "__main__":
    main()
