#!/usr/bin/env bash
# dupcheck.sh <video> [max_pct=8] — the smoothness guardrail from incremental-graphics.md, in ONE decode.
# Tallies exact duplicate frames (signalstats YDIF=0) over all frames; the overlay-scheduler stutter
# bug reads ~25%, clean renders ~0-3%. Exits 1 at >= max_pct. (The old inline version decoded the
# file twice, once per count; this reads the same per-frame metadata once and counts both.)
set -euo pipefail
V="${1:?usage: dupcheck.sh <video> [max_pct]}"; MAX="${2:-8}"
STATS="$(ffmpeg -nostdin -i "$V" -vf "signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=-" -an -f null - 2>/dev/null)"
DUPS=$(grep -c 'YDIF=0.000000' <<<"$STATS" || true)
TOTAL=$(grep -c 'YDIF=' <<<"$STATS" || true)
PCT=$(( TOTAL > 0 ? DUPS * 100 / TOTAL : 0 ))
echo "[dupcheck] dup frames: ${DUPS}/${TOTAL} (${PCT}%)"
if [ "$PCT" -ge "$MAX" ]; then
  echo "[dupcheck] ✗ duplicate-frame ratio >= ${MAX}% — overlay scheduler stutter, do not ship" >&2
  exit 1
fi
