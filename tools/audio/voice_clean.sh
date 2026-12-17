#!/usr/bin/env bash
# The standard cleanup for a recorded voice take (picked by ear, 2026-11-14):
#   1. Resemble Enhance, denoise stage only (AI cleanup that keeps the voice natural)
#   2. studio_voice.py: clip repair, warm EQ, gentle compression, de-ess, loudness
# usage: tools/audio/voice_clean.sh voice/take.wav [voice/take_clean.wav] [target LUFS, default -16]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
in=$1; out=${2:-${in%.*}_clean.wav}; lufs=${3:--16}
tmp=$(mktemp --suffix=.wav)
trap 'rm -f "$tmp"' EXIT
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
  "$here/.venv-enhance/bin/python" "$here/enhance_voice.py" --model resemble --denoise-only "$in" "$tmp" 2>&1 | grep -vE "it/s\]|%\||[Ww]arn" | tail -1
"$here/../../.venv/bin/python" -I "$here/studio_voice.py" "$tmp" "$out" --lufs "$lufs" 2>&1 | grep -v RuntimeWarning | head -1
echo "-> $out"
