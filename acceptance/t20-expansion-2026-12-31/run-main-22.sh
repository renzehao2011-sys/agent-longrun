#!/bin/sh
set -u
cd /root/workspace/pap-longrun
python3 review_qfp.py --reviewer auto --repeats 3 --json \
  --cost-file /tmp/qfp-exp22-auto-cost.jsonl --run-id qfp-exp22-auto-20261231 \
  > acceptance/t20-expansion-2026-12-31/result-main22-auto-3x.json
python3 review_qfp.py --reviewer model --repeats 3 --json \
  --cost-file /tmp/qfp-exp22-model-cost.jsonl --run-id qfp-exp22-model-20261231 \
  > acceptance/t20-expansion-2026-12-31/result-main22-model-3x.json
