#!/bin/sh
set -u
cd /root/workspace/pap-longrun
python3 review_qfp.py --reviewer auto --repeats 3 --json \
  --cost-file /tmp/qfp-exp-auto-cost.jsonl --run-id qfp-exp-auto-20261231 \
  > acceptance/t20-expansion-2026-12-31/result-main-auto-3x.json
python3 review_qfp.py --reviewer model --repeats 3 --json \
  --cost-file /tmp/qfp-exp-model-cost.jsonl --run-id qfp-exp-model-20261231 \
  > acceptance/t20-expansion-2026-12-31/result-main-model-3x.json
