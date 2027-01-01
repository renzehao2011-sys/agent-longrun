#!/usr/bin/env python3
"""Evaluate declarative file criteria and print holds/does not hold/UNVERIFIED."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from file_criteria import (
    DOES_NOT_HOLD,
    HOLDS,
    UNVERIFIED,
    combine_verdicts,
    evaluate_all,
)


def _load_specs(path: pathlib.Path) -> list[str]:
    import yaml

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("file_criteria", data.get("criteria"))
    if not isinstance(data, list) or any(not isinstance(item, str) for item in data):
        raise SystemExit("criteria file must be a list of strings or mapping with file_criteria")
    return [item for item in data if item.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="check-file-criteria",
        description="Evaluate declarative file criteria (json-valid/json-keys/markdown-headings).",
    )
    parser.add_argument("--root", default=".", help="workspace root")
    parser.add_argument("--criteria", action="append", default=[],
                        help="criterion string (repeatable)")
    parser.add_argument("--criteria-file", default=None,
                        help="YAML/JSON list of criterion strings")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    specs = list(args.criteria)
    if args.criteria_file:
        specs.extend(_load_specs(pathlib.Path(args.criteria_file).expanduser()))
    root = pathlib.Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    results = evaluate_all(root, specs)
    verdict = combine_verdicts(results)
    if args.as_json:
        print(json.dumps({
            "root": str(root), "verdict": verdict, "results": results,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"root: {root}")
        for item in results:
            print(f"{item['verdict']}: {item['spec']} — {item['reason']}")
        print(f"verdict: {verdict}")
    if verdict == DOES_NOT_HOLD:
        return 1
    if verdict == HOLDS:
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
