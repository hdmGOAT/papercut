#!/usr/bin/env bash
# Create a new video project folder.
# usage: tools/new_project.sh my-video
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:?usage: tools/new_project.sh <name>}"
[[ "$name" =~ ^[a-z0-9][a-z0-9._-]*$ ]] || { echo "use lowercase letters, digits, dashes"; exit 1; }
dir="projects/$name"
[[ -e "$dir" ]] && { echo "$dir already exists"; exit 1; }
mkdir -p "$dir"/{footage,music,sfx,voice,exports}
# the shared workflow notes every project reads (kept in docs/, copied once)
[[ -e projects/CLAUDE.md ]] || cp docs/workflow.md projects/CLAUDE.md
title=$(echo "$name" | tr '-' ' ' | sed 's/\b./\u&/g')
cat > "$dir/plan.json" <<EOF
{
  "version": 1,
  "title": "$title",
  "logline": "",
  "audience": "",
  "targetLength": 60,
  "aspect": "16:9",
  "music": null,
  "scenes": []
}
EOF
cat > "$dir/CLAUDE.md" <<EOF
# $title

## Brief
<!-- What this video is, who it's for, where it's posted, length, tone. -->

## Footage notes
<!-- What's in footage/, good moments with timestamps, things to avoid. -->

## Decisions
<!-- Choices made along the way, so the next session knows. -->
EOF
echo "created $dir — put footage in $dir/footage, then: cd $dir && claude"
