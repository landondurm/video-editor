#!/usr/bin/env bash
# auphonic-run.sh — send one WAV through the Auphonic preset in .env and download the result.
#   workflows/auphonic-run.sh <in.wav> <out.wav> [title]
# Uses AUPHONIC_API_KEY + AUPHONIC_PRESET_UUID from the repo's .env (never printed). Simple API, action=start,
# polls until Done (status 3), downloads the wav output. Then run workflows/auphonic-sync.py (jingle padding).
set -euo pipefail
IN="$1"; OUT="$2"; TITLE="${3:-$(basename "$IN" .wav)}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
set -a; . "$REPO/.env"; set +a
R=$(curl -sS -X POST https://auphonic.com/api/simple/productions.json -H "Authorization: bearer $AUPHONIC_API_KEY" \
  -F "preset=$AUPHONIC_PRESET_UUID" -F "title=$TITLE" -F "input_file=@$IN" -F "action=start")
UUID=$(python3 -c 'import json,sys; d=json.loads(sys.argv[1]); print(d["data"]["uuid"])' "$R") || { echo "submit failed: $(echo "$R" | head -c 400)"; exit 1; }
echo "production $UUID"
for i in $(seq 1 240); do
  S=$(curl -sS https://auphonic.com/api/production/$UUID.json -H "Authorization: bearer $AUPHONIC_API_KEY")
  ST=$(python3 -c 'import json,sys; d=json.loads(sys.argv[1])["data"]; print(d["status"], d.get("status_string",""))' "$S")
  case "$ST" in 3*) break;; 2\ *|9*|11*) echo "status $ST"; echo "$S" | head -c 600; exit 1;; esac
  sleep 10
done
URL=$(python3 -c '
import json,sys; d=json.loads(sys.argv[1])["data"]
fs=[f for f in d["output_files"] if f.get("ending","").startswith("wav") or f.get("format","").startswith("wav")]
print(fs[0]["download_url"])' "$S")
curl -sS -L -H "Authorization: bearer $AUPHONIC_API_KEY" -o "$OUT" "$URL"
python3 -c 'import json,sys; d=json.loads(sys.argv[1])["data"]; print("status page:", d.get("status_page","")); print("warnings:", d.get("warning_message",""))' "$S"
echo "→ $OUT"
