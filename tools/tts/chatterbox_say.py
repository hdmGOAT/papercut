"""Speak text with Chatterbox (modern neural TTS).
usage: .venv/bin/python chatterbox_say.py in.txt out.wav [--ref voice.wav] [--exaggeration 0.4] [--cfg 0.35]
Without --ref it uses the model's built-in voice. Long text is spoken sentence by sentence."""
import argparse, re
import torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--ref"); ap.add_argument("--exaggeration", type=float, default=0.4)
ap.add_argument("--cfg", type=float, default=0.4)
ap.add_argument("--ckpt", default=str(__import__("pathlib").Path(__file__).parent / "models" / "chatterbox"),
                help="local model folder (fetch with fetch_model.sh); falls back to the Hugging Face download")
a = ap.parse_args()
dev = "cuda" if torch.cuda.is_available() else "cpu"
import os
model = ChatterboxTTS.from_local(a.ckpt, dev) if os.path.exists(os.path.join(a.ckpt, "t3_cfg.safetensors")) else ChatterboxTTS.from_pretrained(device=dev)
text = open(a.inp).read().replace("‘", "'").replace("’", "'").strip()
parts = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
gap = torch.zeros(1, int(model.sr * 0.35))
chunks = []
for s in parts:
    chunks += [model.generate(s, audio_prompt_path=a.ref, exaggeration=a.exaggeration, cfg_weight=a.cfg).cpu(), gap]
ta.save(a.out, torch.cat(chunks, dim=1), model.sr)
print(a.out)
