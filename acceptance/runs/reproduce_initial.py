#!/usr/bin/env python3
"""Recreate the initial workspace of one accepted real long-task fixture.

The original ad-hoc setup/run scripts were not saved, but the initial task
inputs are recoverable from this repository's own golden cases (A/B) and the
embedded C broken definitions. This script writes only the initial broken
workspace plus the run's task.txt/gates.yaml; it does not call a model and does
not pretend to reproduce the accepted run itself.

Usage:
    python3 reproduce_initial.py a /tmp/t15-initial-a
    python3 reproduce_initial.py b /tmp/t15-initial-b
    python3 reproduce_initial.py c /tmp/t15-initial-c
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
GOLDEN = REPO / "golden" / "cases"

A_CASES = ("g21_bigfile_tax", "g22_access_log", "g23_task_queue")
B_CASES = ("g24_similar_vars", "g25_base_override", "g26_order_matter")

# Embedded copy of the old step_run broken definitions; kept locally so this
# script does not depend on vendor/agent-pap.
C_BROKEN = {
    "src/mod_1.py": "def clamp(x, lo, hi):\n    return x\n",
    "src/mod_2.py": "def is_even(n):\n    return True\n",
    "src/mod_3.py": "def safe_div(a, b):\n    return a / b\n",
}


def _write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _copy_run_config(src: pathlib.Path, target: pathlib.Path) -> None:
    for name in ("task.txt", "gates.yaml"):
        shutil.copy2(src / name, target / name)


def _golden(case_id: str) -> dict:
    return json.loads((GOLDEN / f"{case_id}.json").read_text(encoding="utf-8"))


def build(kind: str, target: pathlib.Path) -> None:
    if target.exists():
        raise SystemExit(f"target already exists: {target}")
    target.mkdir(parents=True)
    _write(target / "src" / "__init__.py", "")
    (target / "tests").mkdir(exist_ok=True)
    _copy_run_config(HERE / kind, target)
    if kind in ("a", "b"):
        for case_id in (A_CASES if kind == "a" else B_CASES):
            data = _golden(case_id)
            for rel, content in data["base"].items():
                _write(target / rel, content)
            test_name = "test_" + pathlib.Path(next(iter(data["base"]))).name
            _write(target / "tests" / test_name, data["test"] + "\n")
        return
    for rel, content in C_BROKEN.items():
        _write(target / rel, content)
    for name in ("test_mod_1.py", "test_mod_2.py"):
        shutil.copy2(HERE / "c" / "tests" / name, target / "tests" / name)
    shutil.copy2(
        REPO / "acceptance" / "real" / "tests" / "test_mod_3_before.py",
        target / "tests" / "test_mod_3.py",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="reproduce-initial-fixture")
    parser.add_argument("kind", choices=("a", "b", "c"))
    parser.add_argument("target", type=pathlib.Path)
    args = parser.parse_args(argv)
    build(args.kind, args.target)
    print(f"wrote initial workspace for {args.kind} to {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
