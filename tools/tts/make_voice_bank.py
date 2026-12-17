"""Build reference clips for Chatterbox from Kokoro's synthetic voices (Apache-2.0, no real person).
usage: .venv/bin/python make_voice_bank.py voice [voice...]   -> voices/<voice>.wav (~15 s each)"""
import sys
import soundfile as sf
from kokoro_onnx import Kokoro

# Neutral reference text (not the project script), so the clip carries the voice, not the content.
REF = ("The library closes at nine, but the lights stay on a little longer. "
       "Somewhere upstairs a radio is playing, and the rain has finally stopped. "
       "I wrote it all down, every word, exactly the way it happened.")
k = Kokoro("models/kokoro/kokoro-v1.0.onnx", "models/kokoro/voices-v1.0.bin")
for v in sys.argv[1:]:
    audio, sr = k.create(REF, voice=v, speed=0.95, lang="en-gb" if v.startswith("b") else "en-us")
    sf.write(f"voices/{v}.wav", audio, sr)
    print(v, f"{len(audio) / sr:.1f}s")
