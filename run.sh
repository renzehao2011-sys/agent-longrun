#!/bin/sh
# Offline repository gate: local document links + only this repo's tests.
# No real model, QFP, or long runs.
set -e
cd "$(dirname "$0")"
python3 tools/check_links.py
python3 -m pytest tests -q
