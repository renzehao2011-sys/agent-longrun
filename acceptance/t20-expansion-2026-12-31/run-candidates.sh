#!/bin/sh
set -u
cd /root/workspace/pap-longrun
python3 acceptance/t20-expansion-2026-12-31/script.py --reviewer auto --repeats 3 \
  --out acceptance/t20-expansion-2026-12-31/result-candidates-auto-3x.json
python3 acceptance/t20-expansion-2026-12-31/script.py --reviewer model --repeats 3 \
  --out acceptance/t20-expansion-2026-12-31/result-candidates-model-3x.json
