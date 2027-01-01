#!/bin/sh
set -u
cd /root/workspace/pap-longrun
D=acceptance/t24-agent-pap-threshold-repeat-2027-01-01
SRC=acceptance/t24-agent-pap-threshold-2026-12-31
for spec in '8-2-repeat2 8 2' '4-2-repeat2 4 2'; do
  set -- $spec
  label=$1; min=$2; keep=$3
  python3 "$SRC/script.py" "$label" "$min" "$keep" > "$D/logs/run-$label.log" 2>&1
  code=$?
  echo "$code" > "$D/logs/exit-$label.txt"
  if [ -f "/tmp/t24-agent-pap-$label-result.json" ]; then
    cp "/tmp/t24-agent-pap-$label-result.json" "$D/results/result-$label.json"
  fi
done
