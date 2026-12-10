#!/bin/bash
# fetch.sh <creator> [<creator> …] — download the reference videos listed in references/<creator>/links.txt (Instagram /p/ or
# /reel/ links, YouTube, TikTok…) with the CURRENT yt-dlp (uvx; the old pip copy can't read Instagram any more) and your
# Chrome login (--cookies-from-browser chrome: used ONLY for these reference downloads). Slow on purpose: one at a time,
# PAUSE seconds between, already-downloaded files skipped, and it STOPS at the first refusal (login/rate limit) and says which.
set -uo pipefail
cd "$(dirname "$0")"; PAUSE="${PAUSE:-25}"; first=1
for c in "$@"; do
  grep -v '^#' "$c/links.txt" | grep -v '^\s*$' | while read -r u; do
    id=$(echo "$u" | sed -E 's#.*/(p|reel|reels|shorts|video)/([^/?]+).*#\2#'); [ -f "$c/$id.mp4" ] && { echo "= $c/$id (have it)"; continue; }
    [ "$first" = 1 ] || sleep "$PAUSE"; first=0
    out=$(uvx --quiet yt-dlp@latest --no-warnings --cookies-from-browser chrome -f "bv*+ba/b" --merge-output-format mp4 -o "$c/$id.%(ext)s" --no-overwrites "$u" 2>&1)
    if [ -f "$c/$id.mp4" ]; then echo "✓ $c/$id"; else echo "✗ $c/$id — STOPPING: $(echo "$out" | grep ERROR | head -1 | cut -c1-160)"; exit 9; fi
  done || exit 9
done
