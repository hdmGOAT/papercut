"""Print beat times (seconds) of an audio file as a JSON list.
usage: .venv/bin/python -I tools/beats.py music/song.wav
"""
import json
import sys

import librosa

y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
_, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
print(json.dumps([round(float(b), 3) for b in beats]))
