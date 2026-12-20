#!/bin/sh
# Offline repository gate: only this repo's tests.
# Covers ERR-032..035 tier-decision regressions; no real model, QFP, or long runs.
set -e
cd "$(dirname "$0")"
python3 -m pytest tests -q
