#!/bin/sh
set -u
cd /root/workspace/pap-longrun
D=acceptance/t24-real-repeats-2026-12-31
for spec in '8-2-r2 8 2' '4-2-r2 4 2' '8-2-r3 8 2' '4-2-r3 4 2'; do
  set -- $spec
  label=$1; min=$2; keep=$3
  python3 acceptance/t24-real-threshold/script.py "$label" "$min" "$keep" \
    > "$D/logs/run-$label.log" 2>&1
  if [ -f "/tmp/t24-real-$label-result.json" ]; then
    cp "/tmp/t24-real-$label-result.json" "$D/results/result-$label.json"
  fi
done
