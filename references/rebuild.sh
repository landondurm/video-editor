#!/bin/bash
# rebuild.sh <creator> — after adding links to references/<creator>/links.txt:
#   1. fetch.sh downloads only the new ones (current yt-dlp, your Chrome login, one at a time, stops on a refusal);
#   2. analyze.py re-measures the WHOLE set and recomputes the every-video / most / once split;
#   3. lists the videos presets/styles/<creator>/STYLE.md doesn't mention yet.
# Then ask Claude: "rebuild the <creator> preset" — it re-reads the contact sheets/shot frames, updates the by-eye parts of
# STYLE.md (every-video vs once, graphics and b-roll) and params.json from the repeated traits only, and re-renders the demo.
# Locked presets (presets/*.md, captions/, tiktok-raw/) are never touched.
set -euo pipefail
cd "$(dirname "$0")"; C="$1"
./fetch.sh "$C"
uv run -q analyze.py "$C" | tail -25
new=$(for f in "$C"/*.mp4; do id=$(basename "$f" .mp4); grep -q "$id" "../presets/styles/$C/STYLE.md" 2>/dev/null || echo "$id"; done)
[ -n "$new" ] && echo "not yet in the brand sheet: $new" || echo "brand sheet covers every video"
