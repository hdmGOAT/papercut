#!/usr/bin/env python3
"""AI speech restoration for voice takes (runs on the GPU).

    tools/audio/.venv-enhance/bin/python tools/audio/enhance_voice.py --model sidon   voice/take.wav [out.wav]
    tools/audio/.venv-enhance/bin/python tools/audio/enhance_voice.py --model resemble voice/take.wav [out.wav]

  sidon     re-synthesises the voice as clean 48 kHz studio speech (removes mic colour, room, noise)
  resemble  Resemble Enhance: denoise + generative enhancement to 44.1 kHz
            --denoise-only   just the denoiser stage (more faithful, less "rebuilt")

Setup (once): npm run setup voice-cleanup (Resemble Enhance only; Sidon's two .pt files go in
tools/audio/models/sidon by hand, from huggingface.co/sarulab-speech/sidon-v0.1). Output is
48 kHz mono float WAV, level-matched to the input; run studio_voice.py after it for
EQ/compression/loudness.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
SR_OUT = 48000


def load(path, sr):
    with tempfile.NamedTemporaryFile(suffix=".wav") as t:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(path), "-ac", "1", "-ar", str(sr), "-c:a", "pcm_f32le", t.name], check=True)
        x, _ = sf.read(t.name, dtype="float32")
    return torch.from_numpy(x)


# ---------- Sidon ----------
def sidon_features(wav16):
    """SeamlessM4T log-mel features, matching sarulab-speech/Sidon's extract_seamless_m4t_features."""
    f = torchaudio.compliance.kaldi.fbank(waveform=wav16[None], sample_frequency=16000, num_mel_bins=80,
                                          frame_length=25, frame_shift=10, dither=0.0, preemphasis_coefficient=0.97,
                                          remove_dc_offset=True, window_type="povey", use_energy=False,
                                          energy_floor=1.192092955078125e-07)
    f = (f - f.mean(0, keepdim=True)) / torch.sqrt(f.var(0, keepdim=True) + 1e-5)
    if f.shape[0] % 2:                                                # pad_to_multiple_of=2, padding_value=1.0
        f = torch.cat([f, torch.ones(1, f.shape[1], device=f.device)], 0)
    return f.reshape(1, f.shape[0] // 2, 160)                        # stride 2 -> 160-dim frames


@torch.inference_mode()
def run_sidon(x16, device, chunk=30.0, overlap=1.0):
    fe = torch.jit.load(str(MODELS / "sidon" / "feature_extractor_cuda.pt"), map_location=device).eval()
    dec = torch.jit.load(str(MODELS / "sidon" / "decoder_cuda.pt"), map_location=device).eval()
    n_in, hop_in = int(chunk * 16000), int((chunk - overlap) * 16000)
    ratio = SR_OUT / 16000
    out = torch.zeros(int(len(x16) * ratio) + SR_OUT)
    wsum = torch.zeros_like(out)
    fade = int(overlap * SR_OUT)
    for s in range(0, max(1, len(x16)), hop_in):
        seg = x16[s:s + n_in]
        if len(seg) < 1600:
            break
        padded = torch.zeros(n_in)                                     # Sidon's pipeline always feeds 30 s windows
        padded[:len(seg)] = seg
        feats = sidon_features(padded.to(device))
        h = fe(feats)["last_hidden_state"]
        y = dec(h.transpose(1, 2)).flatten().float().cpu()
        y = y[:int(len(seg) * ratio)]
        w = torch.ones(len(y))
        if s > 0:
            w[:fade] = torch.linspace(0, 1, fade)
        if s + n_in < len(x16):
            w[-fade:] = torch.minimum(w[-fade:], torch.linspace(1, 0, fade))
        o = int(s * ratio)
        out[o:o + len(y)] += y * w
        wsum[o:o + len(y)] += w
        if s + n_in >= len(x16):
            break
    return (out / wsum.clamp(min=1e-6))[:int(len(x16) * ratio)]


# ---------- Resemble Enhance ----------
def run_resemble(x44, device, denoise_only=False):
    from resemble_enhance.enhancer.inference import load_enhancer
    from resemble_enhance.inference import inference
    run_dir = MODELS / "resemble-enhance" / "enhancer_stage2"
    model = load_enhancer(run_dir, device)
    with torch.inference_mode():
        if denoise_only:
            y, sr = inference(model=model.denoiser, dwav=x44, sr=44100, device=device, chunk_seconds=10.0, overlap_seconds=1.0)
        else:
            model.configurate_(nfe=64, solver="midpoint", lambd=0.5, tau=0.5)
            # 10 s pieces: the default 30 s runs out of memory on an 8 GB GPU
            y, sr = inference(model=model, dwav=x44, sr=44100, device=device, chunk_seconds=10.0, overlap_seconds=1.0)
    return torchaudio.functional.resample(y.float().cpu(), sr, SR_OUT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--model", choices=["sidon", "resemble"], default="sidon")
    ap.add_argument("--denoise-only", action="store_true")
    a = ap.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tag = a.model + ("_denoise" if a.denoise_only else "")
    out = Path(a.out or str(Path(a.inp).with_name(Path(a.inp).stem + f"_{tag}.wav")))
    if a.model == "sidon":
        x = load(a.inp, 16000)
        y = run_sidon(x, device)
    else:
        x = load(a.inp, 44100)
        y = run_resemble(x, device, a.denoise_only)
    y = y.numpy()
    ref = load(a.inp, SR_OUT).numpy()
    rms = lambda v: float(np.sqrt(np.mean(v ** 2)) + 1e-9)
    y = y * (rms(ref) / rms(y))                                       # keep the take's level
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    sf.write(out, y, SR_OUT, subtype="FLOAT")
    print(f"{out}  ({a.model}{', denoise only' if a.denoise_only else ''}, {len(y) / SR_OUT:.1f}s)")


if __name__ == "__main__":
    main()
