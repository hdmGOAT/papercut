#!/usr/bin/env bash
# Clean up a spoken voiceover.
# Usage: tools/clean_voice.sh input.(wav|mp3|m4a|mp4…) [output.wav] [target LUFS, default -16]
#   -16 LUFS = YouTube/podcast, -14 LUFS = TikTok/Reels/Shorts
# Env knobs:
#   NR=12        noise reduction, dB
#   PRESENCE=2   clarity boost at 2.8 kHz, dB (kept below the S range on purpose)
#   DEESS=-46    de-esser threshold, dB: lower = stronger (-40 light … -52 heavy)
set -euo pipefail
in="$1"; out="${2:-${in%.*}_clean.wav}"; I="${3:--16}"
NR="${NR:-12}"; PRESENCE="${PRESENCE:-2}"; DEESS="${DEESS:--46}"
mkdir -p "$(dirname "$out")"

ch=$(ffprobe -v error -select_streams a:0 -show_entries stream=channels -of csv=p=0 "$in")
[ "$ch" = 1 ] && down="c0" || down="0.5*c0+0.5*c1"

# mono -> rumble cut -> denoise -> EQ -> compress -> split-band de-ess (>4.5 kHz) -> expand pauses -> dual-mono
# pre-gain: bring quiet takes up to about -22 LUFS first, so the denoiser, compressor and gate
# thresholds below act on a normal-level signal (a -40 LUFS take otherwise gets its soft syllables gated)
raw=$(ffmpeg -hide_banner -i "$in" -af "pan=mono|c0=$down,ebur128" -f null - 2>&1 | grep -A3 "Integrated loudness" | grep -oE "I: +-?[0-9.]+" | awk '{print $2}')
pre=$(echo "-22 - ($raw)" | bc -l)
fc="[0:a]pan=mono|c0=$down,volume=${pre}dB,\
highpass=f=70:p=2,\
afftdn=nr=${NR}:nf=-70:tn=1,\
equalizer=f=250:t=q:w=1.2:g=-2,\
equalizer=f=2800:t=q:w=1.2:g=${PRESENCE},\
acompressor=threshold=-24dB:ratio=3:attack=5:release=80,\
acrossover=split=4500:order=8th[lo][hi];\
[hi]acompressor=threshold=${DEESS}dB:ratio=6:attack=0.5:release=40:knee=2[hic];\
[lo][hic]amix=inputs=2:normalize=0,\
agate=threshold=-48dB:ratio=2:range=0.1:attack=10:release=250,\
pan=stereo|c0=c0|c1=c0"

# pass 1: measure loudness of the processed stereo signal
cur=$(ffmpeg -hide_banner -i "$in" -filter_complex "$fc,ebur128" -f null - 2>&1 | grep -A3 "Integrated loudness" | grep -oE "I: +-?[0-9.]+" | awk '{print $2}')
gain=$(echo "$I - ($cur)" | bc -l)
# pass 2: exact gain + peak limiter at -2 dBFS
ffmpeg -v error -y -i "$in" -filter_complex "$fc,volume=${gain}dB,alimiter=limit=0.794:attack=2:release=60:level=false[o]" -map "[o]" \
  -ar 48000 -c:a pcm_s24le "$out"
printf "%s  (was %.1f LUFS, gain %+.1f dB)\n" "$out" "$cur" "$gain"
