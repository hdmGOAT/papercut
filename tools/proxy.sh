#!/usr/bin/env bash
# Make lightweight 720p H.264 proxies for scanning footage quickly.
# usage: tools/proxy.sh projects/<name>/footage/clip.mov [more files...]
#   -> projects/<name>/.cache/proxies/footage/clip.mov.mp4
# Use proxies for contact sheets and frame checks; renders always use the original.
# Short GOP (every 12 frames) keeps scrubbing snappy. Uses NVENC when present.
set -euo pipefail

if ffmpeg -hide_banner -loglevel error -f lavfi -i nullsrc=s=256x256:d=0.1 -c:v h264_nvenc -f null - 2>/dev/null; then
  VENC=(-c:v h264_nvenc -preset p4 -cq 28 -g 12 -bf 0)
else
  VENC=(-c:v libx264 -preset veryfast -crf 26 -g 12 -bf 0)
fi

for src in "$@"; do
  abs=$(realpath "$src")
  [[ "$abs" =~ ^(.*/projects/[^/]+)/(.+)$ ]] || { echo "not inside projects/<name>/: $src"; exit 1; }
  out="${BASH_REMATCH[1]}/.cache/proxies/${BASH_REMATCH[2]}.mp4"
  if [[ -f "$out" && "$out" -nt "$abs" ]]; then echo "up to date: $out"; continue; fi
  mkdir -p "$(dirname "$out")"
  echo "proxy: $src"
  ffmpeg -hide_banner -loglevel error -stats -y -i "$abs" \
    -map 0:v:0 -map '0:a:0?' -vf "scale=-2:720,format=yuv420p" "${VENC[@]}" \
    -c:a aac -b:a 128k -ac 2 -movflags +faststart "$out.part.mp4"
  mv "$out.part.mp4" "$out"
done
