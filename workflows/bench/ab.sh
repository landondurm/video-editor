#!/usr/bin/env bash
# ab.sh <tag> [pairs=2] — interleaved before/after runs (thermal drift hits both equally)
cd "$(dirname "$0")/../.."
for i in $(seq 1 "${2:-2}"); do
  python3 workflows/bench/bench.py --label "$1-orig$i" --flow serial --orig | tail -1
  python3 workflows/bench/bench.py --label "$1-new$i"  --flow fast        | tail -1
done
