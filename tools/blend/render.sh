#!/usr/bin/env bash
# Render a 3D scene JSON with headless Blender. Run from a project folder.
# Usage and scene format: see the top of tools/blend/scene.py.
set -uo pipefail
[ $# -ge 1 ] || { sed -n '5,12p' "$(dirname "$0")/scene.py"; exit 1; }
# $BLENDER, then blender on the PATH, then the Mac app
blender=${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}
[ -x "$(command -v "$blender")" ] || { echo "Blender not found: install it (https://www.blender.org/download) or set BLENDER=/path/to/blender" >&2; exit 1; }
"$blender" -b --factory-startup -noaudio --python-exit-code 1 \
  --python "$(dirname "$(readlink -f "$0")")/scene.py" -- "$@" 2>&1 \
  | grep --line-buffered -vE '^(Fra:|Blender quit|Saved: |Time: |Read prefs|Blender [0-9])'
exit "${PIPESTATUS[0]}"
