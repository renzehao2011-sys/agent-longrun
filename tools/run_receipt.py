#!/usr/bin/env python3
"""Write or idempotently backfill a run receipt for an existing workspace."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from run_receipt import ensure_receipt, receipt_path, write_receipt


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="run-receipt",
        description="Write/backfill run.receipt.json for a workspace.",
    )
    parser.add_argument("root")
    parser.add_argument("--write", action="store_true",
                        help="rewrite even if a valid receipt already exists")
    parser.add_argument("--status", default=None)
    parser.add_argument("--trace-id", default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    if args.write or args.status is not None or args.trace_id is not None:
        receipt = write_receipt(
            root, status=args.status, trace_id=args.trace_id)
    else:
        receipt = ensure_receipt(root)
    if args.as_json:
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
    else:
        print(
            f"receipt: {receipt_path(root)} "
            f"(status={receipt.get('status')}, "
            f"trace_id={receipt.get('trace_id')}, "
            f"changed_files={(receipt.get('workspace_changes') or {}).get('count')})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
