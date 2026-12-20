"""Human review entry for O4 review-blocked tasks.

    python3 t15_review.py list --root /path/to/repo
    python3 t15_review.py accept --root /path/to/repo --id HR-... \
        --manifest gates.yaml --reason "已人工核对，接受当前实现"
    python3 t15_review.py reject --root /path/to/repo --id HR-... \
        --reason "需要修改实现"
"""
from __future__ import annotations

import argparse
import pathlib
import sys

from gate_adapter import GateManifest, load_manifest
from plan_state import PlanStore
from review_queue import ReviewQueue
from t15_driver import StepOutcome, T15Driver


def _driver(root: pathlib.Path, manifest_path: str | None) -> T15Driver:
    manifest = (load_manifest(manifest_path) if manifest_path
                else GateManifest(gates=()))
    return T15Driver(
        root, PlanStore(root), manifest,
        lambda request: StepOutcome(
            ok=False, note="human review CLI does not execute producer"),
        review_mode="every_step",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15-review")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("list", "accept", "reject"):
        child = sub.add_parser(name)
        child.add_argument("--root", required=True)
        if name != "list":
            child.add_argument("--id", required=True)
            child.add_argument("--reason", default="")
        if name in ("accept", "reject"):
            child.add_argument("--manifest")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    if args.command == "list":
        queue = ReviewQueue(root)
        for item in queue.open_items():
            verdict = ((item.report or {}).get("verdict") or "")
            print(f"{item.id}\tkind={item.kind}\ttask={item.task_id}"
                  f"\trev={item.plan_revision}\tverdict={verdict}"
                  f"\treason={item.reason}")
        return 0
    driver = _driver(root, getattr(args, "manifest", None))
    if args.command == "accept":
        if not getattr(args, "manifest", None):
            parser.error("accept requires --manifest so the full gate is re-run")
        result = driver.accept_review(args.id, args.reason)
        print(f"review accepted: {result.status} task={result.task_id}")
        return 0 if result.status == "ok" else 3
    rolled = driver.reject_review(args.id, args.reason)
    print(f"review rejected: restored={list(rolled.restored)} "
          f"conflicts={list(rolled.conflicts)}")
    return 0 if not rolled.conflicts else 4


if __name__ == "__main__":
    sys.exit(main())
