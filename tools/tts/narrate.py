#!/usr/bin/env python3
"""Voice a project's script sentence by sentence, lay it out with controllable pacing,
and write the narration wav + a timing file (paragraph and sentence start times).

    tools/tts/.venv/bin/python tools/tts/narrate.py projects/<name>/narration.json

Setup (once): npm run setup narration

Every sentence is cached by (text, voice settings), so changing pacing or fx re-runs in
seconds; only new or edited sentences are generated again.

narration.json:
{
  "script": "script.txt",                 # paragraphs separated by blank lines
  "out": "voice/narration.wav",
  "timing": "anim/timing.json",
  "voice": {"engine": "chatterbox", "ref": "tools/tts/voices/x.wav" (repo-relative, optional),
            "exaggeration": 0.4, "cfg": 0.4, "seed": 7}
       or  {"engine": "dectalk", "params": "[:np][:dv ap 96 pr 70][:rate 165]"},
  "says": [["SNARC", "snark"]],           # pronunciation only; the script is untouched
  "pacing": {"lead": 1.5, "sentence_gap": 0.45, "paragraph_gap": 1.3, "tail": 3.5,
             "holds": [{"after": "Learn.", "gap": 2.2}]},   # gap after a sentence containing this text
  "fx": "vintage",                        # clean | room | vintage | radio | dectalk
  "inserts": [{"after": "sentence text", "src": "footage/x.mp4", "in": 26.9, "out": 45.8, "pad": 0.7}]
                                          # leave room in the narration for a clip; recorded in the timing file
}
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
SR = 48000
FX = {
    "clean": "highpass=f=80",
    "room": "highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=120,aecho=0.8:0.6:28|47:0.10|0.07",
    "vintage": "highpass=f=100,lowpass=f=8500,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,"
               "asoftclip=type=tanh:threshold=0.9,aecho=0.8:0.55:23|41:0.10|0.06",
    "radio": "highpass=f=300,lowpass=f=3400,acompressor=threshold=-22dB:ratio=4,asoftclip=type=tanh",
    "dectalk": "highpass=f=90,lowpass=f=5200,aecho=0.8:0.5:35:0.12",
}


def sentences(par):
    return [s for s in re.split(r"(?<=[.!?])\s+", par.strip()) if s]


def norm(s):
    return s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"').lower()


def trim(x, db=-45, pad=0.03):
    thr = 10 ** (db / 20) * max(1e-9, np.abs(x).max())
    idx = np.flatnonzero(np.abs(x) > thr)
    if not len(idx):
        return x[:0]
    a = max(0, idx[0] - int(pad * SR))
    b = min(len(x), idx[-1] + int(pad * SR))
    return x[a:b]


def to48k(src, dst):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-ac", "1", "-ar", str(SR), str(dst)], check=True)


class Chatterbox:
    def __init__(self, v):
        import torch
        from chatterbox.tts import ChatterboxTTS
        self.torch, self.v = torch, v
        self.m = ChatterboxTTS.from_local(str(ROOT / "tools/tts/models/chatterbox"), "cuda" if torch.cuda.is_available() else "cpu")
        if v.get("ref"):
            self.m.prepare_conditionals(str(ROOT / v["ref"]), exaggeration=v.get("exaggeration", 0.4))

    def say(self, text, dst):
        import torchaudio as ta
        self.torch.manual_seed(self.v.get("seed", 7))
        wav = self.m.generate(text, exaggeration=self.v.get("exaggeration", 0.4), cfg_weight=self.v.get("cfg", 0.4),
                              temperature=self.v.get("temperature", 0.8)).cpu()
        with tempfile.NamedTemporaryFile(suffix=".wav") as t:
            ta.save(t.name, wav, self.m.sr)
            to48k(t.name, dst)


class DECtalk:
    DT = ROOT / "tools/tts/retro/dectalk/dist"

    def __init__(self, v):
        self.params = v.get("params", "[:np][:dv ap 96 pr 70][:rate 165]")

    def say(self, text, dst):
        subprocess.run([str(self.DT / "say"), "-fo", "p.wav", "-a", f"{self.params} {text}"], cwd=self.DT, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        to48k(self.DT / "p.wav", dst)
        (self.DT / "p.wav").unlink()


def main(cfg_path):
    cfg_path = Path(cfg_path).resolve()
    proj = cfg_path.parent
    cfg = json.loads(cfg_path.read_text())
    v, pace = cfg["voice"], cfg.get("pacing", {})
    paras = [p.strip() for p in (proj / cfg.get("script", "script.txt")).read_text().split("\n\n") if p.strip()]
    cache = proj / ".cache" / "tts"
    cache.mkdir(parents=True, exist_ok=True)
    vkey = json.dumps(v, sort_keys=True)

    def spoken(s):
        for a, b in cfg.get("says", []):
            s = s.replace(a, b)
        return s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')

    # generate what's missing
    jobs = []
    for p in paras:
        for s in sentences(p):
            h = hashlib.sha1((vkey + "|" + spoken(s)).encode()).hexdigest()[:16]
            jobs.append((s, spoken(s), cache / f"{h}.wav"))
    todo = [j for j in jobs if not j[2].exists()]
    if todo:
        eng = (Chatterbox if v["engine"] == "chatterbox" else DECtalk)(v)
        for k, (s, sp, f) in enumerate(todo, 1):
            eng.say(sp, f)
            print(f"  voiced {k}/{len(todo)}: {s[:60]}", flush=True)

    # lay out
    holds = pace.get("holds", [])
    gap_s, gap_p = pace.get("sentence_gap", 0.45), pace.get("paragraph_gap", 1.3)
    t = pace.get("lead", 1.5)
    clips, items, inserts = [], [], []
    for n, p in enumerate(paras, 1):
        starts, ends, p0 = [], [], t
        ss = sentences(p)
        for i, s in enumerate(ss):
            f = cache / f"{hashlib.sha1((vkey + '|' + spoken(s)).encode()).hexdigest()[:16]}.wav"
            x, _ = sf.read(f, dtype="float32")
            x = trim(x)
            starts.append(round(t - p0, 3))
            clips.append((t, x))
            t += len(x) / SR
            ends.append(round(t - p0, 3))
            gap = gap_s if i < len(ss) - 1 else gap_p
            for h in holds:
                if norm(h["after"]) in norm(s):
                    gap = h["gap"]
            for ins in cfg.get("inserts", []):
                if norm(ins["after"]) in norm(s):
                    pad = ins.get("pad", 0.7)
                    inserts.append({**ins, "start": round(t + pad, 3), "dur": round(ins["out"] - ins["in"], 3)})
                    gap = pad + (ins["out"] - ins["in"]) + ins.get("pad_after", pad)
            if i < len(ss) - 1 or n < len(paras):
                t += gap
        last_gap = gap if n < len(paras) else 0
        items.append({"n": n, "start": round(p0, 3), "dur": round(t - last_gap - p0, 3), "sentences": starts, "ends": ends})
    every = norm(" ".join(paras))
    for h in holds:
        if norm(h["after"]) not in every:
            print(f"  warning: hold after {h['after']!r} matches no sentence")
    total = t + pace.get("tail", 3.5)
    out = np.zeros(int(total * SR) + 1, np.float32)
    for t0, x in clips:
        i = int(t0 * SR)
        out[i:i + len(x)] += x
    with tempfile.NamedTemporaryFile(suffix=".wav") as raw:
        sf.write(raw.name, out, SR)
        dst = proj / cfg.get("out", "voice/narration.wav")
        dst.parent.mkdir(parents=True, exist_ok=True)
        chain = FX.get(cfg.get("fx", "clean"), "anull") + ",loudnorm=I=-16:TP=-2,alimiter=limit=0.63:attack=3:release=60:level=disabled"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw.name, "-af", chain, "-ar", str(SR), str(dst)], check=True)
    tp = proj / cfg.get("timing", "anim/timing.json")
    tp.parent.mkdir(parents=True, exist_ok=True)
    tp.write_text(json.dumps({"total": round(total, 3), "paragraphs": items, "inserts": inserts}, indent=1))
    for it in items:
        print(f"p{it['n']:02d}  start {it['start']:7.2f}  dur {it['dur']:6.2f}")
    print(f"total {total:.2f}s -> {dst.relative_to(proj)}")


if __name__ == "__main__":
    main(sys.argv[1])
