#!/bin/sh
set -u
cd /root/workspace/pap-longrun
D=acceptance/t24-real-newtasks-2027-01-01
for spec in '8-2 8 2' '8-4 8 4' '16-4 16 4' '32-4 32 4'; do
  set -- $spec
  label=$1; min=$2; keep=$3
  python3 "$D/script.py" "$label" "$min" "$keep" \
    > "$D/logs/run-$label.log" 2>&1
  code=$?
  echo "$code" > "$D/logs/exit-$label.txt"
  if [ -f "/tmp/t24-real-newtasks-$label-result.json" ]; then
    cp "/tmp/t24-real-newtasks-$label-result.json" "$D/results/result-$label.json"
  fi
done
