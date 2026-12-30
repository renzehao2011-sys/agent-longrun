#!/bin/sh
set -u
cd /root/workspace/pap-longrun
python3 review_qfp.py --reviewer auto --repeats 3 --json \
  --cost-file /tmp/qfp-auto-cost.jsonl --run-id qfp-auto-20261230 \
  > /tmp/t20-qfp-auto-3x.json
python3 review_qfp.py --reviewer model --repeats 3 --json \
  --cost-file /tmp/qfp-model-cost.jsonl --run-id qfp-model-20261230 \
  > /tmp/t20-qfp-model-3x.json
python3 review_qfp.py --suite tool --reviewer auto --repeats 3 --json \
  --cost-file /tmp/qfp-tool-auto-cost.jsonl --run-id qfp-tool-auto-20261230 \
  > /tmp/t20-qfp-tool-auto-3x.json
python3 review_qfp.py --suite tool --reviewer model --repeats 3 --json \
  --cost-file /tmp/qfp-tool-model-cost.jsonl --run-id qfp-tool-model-20261230 \
  > /tmp/t20-qfp-tool-model-3x.json
