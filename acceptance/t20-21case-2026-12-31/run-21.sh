#!/bin/sh
set -u
cd /root/workspace/pap-longrun
D=acceptance/t20-21case-2026-12-31
python3 review_qfp.py --reviewer auto --repeats 3 --json \
  --cost-file "$D/cost-auto.jsonl" --run-id qfp-21-auto-20261231 \
  > "$D/result-21-auto-3x.json"
python3 review_qfp.py --reviewer model --repeats 3 --json \
  --cost-file "$D/cost-model.jsonl" --run-id qfp-21-model-20261231 \
  > "$D/result-21-model-3x.json"
