#!/usr/bin/env bash
# Download a Hugging Face repo's files with 8 parallel ranged connections each (resumable).
# usage: fetch_model.sh <repo> <dest> file...
set -euo pipefail
repo=$1; dest=$2; shift 2
mkdir -p "$dest"
for f in "$@"; do
  url="https://huggingface.co/$repo/resolve/main/$f"
  out="$dest/$f"; mkdir -p "$(dirname "$out")"
  [ -s "$out" ] && { echo "have $f"; continue; }
  size=$(curl -sIL "$url" | grep -i '^content-length' | tail -1 | tr -dc 0-9)
  if [ "$size" -lt 1048576 ]; then                                # small files: one plain request
    curl -sL --retry 10 --retry-all-errors -o "$out" "$url"; echo "got $f"; continue
  fi
  n=8; part=$(( (size + n - 1) / n ))
  for i in $(seq 0 $((n - 1))); do
    a=$((i * part)); b=$((a + part - 1)); [ $b -ge $size ] && b=$((size - 1))
    p="$out.part$i"; have=$(stat -c %s "$p" 2>/dev/null || echo 0)
    want=$((b - a + 1))
    [ "$have" -ge "$want" ] && continue
    curl -sL --retry 30 --retry-all-errors --speed-limit 50000 --speed-time 20 -r $((a + have))-$b "$url" >> "$p" &
  done
  wait
  cat $(for i in $(seq 0 $((n - 1))); do echo "$out.part$i"; done) > "$out.tmp"
  if [ "$(stat -c %s "$out.tmp")" = "$size" ]; then mv "$out.tmp" "$out"; rm -f "$out".part*; echo "got $f ($((size / 1048576)) MB)"; else echo "size mismatch on $f, rerun to resume"; rm -f "$out.tmp"; exit 1; fi
done
