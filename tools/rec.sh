#!/usr/bin/env bash
# Record a voice take from the default mic straight into a project's voice/ folder.
# usage (from a project folder):  ../../tools/rec.sh [name]      -> voice/<name>.wav (default take_01, take_02, ...)
#        options: -c     also write a cleaned copy (voice/<name>_clean.wav) with tools/audio/voice_clean.sh
#                 -t N   stop by itself after N seconds (works without a keyboard, e.g. from Claude's ! prompt)
#                 -d SRC record from this input (name from --probe); remembered in tools/.rec_source
#        ../../tools/rec.sh --probe   talk for 4 s: records every input at once and shows which one hears you
# Otherwise press Enter (or Ctrl-C) to stop. Mono, 48 kHz, 24-bit.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
clean=0; secs=""; src=""
[ -f "$here/.rec_source" ] && src=$(cat "$here/.rec_source")
if [ "${1:-}" = "--probe" ]; then
  tmp=$(mktemp -d)
  mapfile -t srcs < <(pactl list short sources | awk '$2 !~ /\.monitor$/ {print $2}')
  echo "Talk now for 4 seconds..."
  for s in "${srcs[@]}"; do pw-record --target "$s" --rate 48000 --channels 1 "$tmp/$s.wav" >/dev/null 2>&1 & done
  sleep 4; kill -INT $(jobs -p) 2>/dev/null; wait 2>/dev/null || true
  for s in "${srcs[@]}"; do
    pk=$(ffmpeg -hide_banner -i "$tmp/$s.wav" -af volumedetect -f null - 2>&1 | grep -oE 'max_volume: [-0-9.]+' | cut -d' ' -f2)
    desc=$(pactl list sources | awk -v n="$s" '$1=="Name:" && $2==n {f=1} f && /Description:/ {sub(/.*Description: /,""); print; exit}')
    printf "%8s dB  %-45s  %s\n" "${pk:-?}" "$desc" "$s"
  done | sort -rn
  rm -rf "$tmp"
  echo "Pick the loudest one you were talking into:  rec.sh -d <name> ...  (it's remembered)"
  exit 0
fi
while [ $# -gt 0 ]; do
  case "$1" in
    -c) clean=1; shift ;;
    -t) secs=$2; shift 2 ;;
    -d) src=$2; echo "$src" > "$here/.rec_source"; shift 2 ;;
    *) break ;;
  esac
done
mkdir -p voice
name=${1:-}
if [ -z "$name" ]; then
  n=1; while [ -e "voice/take_$(printf %02d $n).wav" ]; do n=$((n + 1)); done
  name="take_$(printf %02d $n)"
fi
out="voice/$name.wav"
[ -e "$out" ] && { echo "$out exists; pick another name" >&2; exit 1; }

pw-record ${src:+--target "$src"} --rate 48000 --channels 1 --format s24 "$out" >/dev/null 2>&1 &
pid=$!
trap 'kill -INT $pid 2>/dev/null; wait $pid 2>/dev/null' INT
if [ -n "$secs" ]; then
  echo "Recording -> $out for ${secs}s ... talk now"
  sleep "$secs"
elif [ -t 0 ]; then
  echo "Recording -> $out   (press Enter to stop)"
  read -r _ || true
else
  echo "Recording -> $out   (no keyboard here: stop with Ctrl-C, or use -t SECONDS)"
  wait $pid || true
fi
kill -INT $pid 2>/dev/null; wait $pid 2>/dev/null || true
trap - INT

dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out" 2>/dev/null || echo 0)
peak=$(ffmpeg -hide_banner -i "$out" -af volumedetect -f null - 2>&1 | grep -oE 'max_volume: [-0-9.]+' | cut -d' ' -f2)
printf "Saved %s (%.1fs, peak %s dB)\n" "$out" "$dur" "${peak:-?}"
awk -v p="${peak:--99}" 'BEGIN{ if (p > -1) print "  warning: clipping, back off the mic or lower the input level"; else if (p < -30) print "  warning: very quiet, move closer or raise the input level" }'
if [ "$clean" = 1 ]; then
  "$here/audio/voice_clean.sh" "$out" "voice/${name}_clean.wav"
fi
