"""One entry for viewing all human queues, with review actions.

    python3 t15_human.py list --root /path/to/repo
    python3 t15_human.py accept-review --root /path/to/repo \
        --id HR-... --manifest gates.yaml --reason "已人工核对"
    python3 t15_human.py reject-review --root /path/to/repo \
        --id HR-... --reason "需要修改"
    python3 t15_human.py decision-choose --root /path/to/repo \
        --id D1 --choice B --reason "已人工判断"
    python3 t15_human.py ask-answer --root /path/to/repo \
        --id A1 --answer "具体答案" --reason "人工回填"
    python3 t15_human.py drift-revise --root /path/to/repo \
        --reason "明确 REVISE 说明" [--approval "人工审批"] \
        [--goal "新目标"] [--done-when "判据1" --done-when "判据2"]
    python3 t15_human.py drift-reproject --root /path/to/repo \
        --reason "人工重新立项说明"
    python3 t15_human.py hitl-list --root /path/to/repo
    python3 t15_human.py hitl-approve --root /path/to/repo \
        --id HITL-... --reason "已人工核对"
    python3 t15_human.py hitl-revoke --root /path/to/repo \
        --id HITL-... --reason "收回授权"
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from gate_adapter import GateManifest
from hitl import HitlError, HitlGate, HitlStore
from human_queue import collect_human_items, render_human_items
from plan_state import PlanStore
from requirement_backfill import answer_assumed_requirement
from t15_review import main as review_main
from t15_driver import StepOutcome, T15Driver


def _driver(root: pathlib.Path) -> T15Driver:
    return T15Driver(
        root, PlanStore(root), GateManifest(gates=()),
        lambda request: StepOutcome(
            ok=False, note="human decision CLI does not execute producer"),
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="t15-human")
    sub = parser.add_subparsers(dest="command", required=True)

    listing = sub.add_parser("list")
    listing.add_argument("--root", required=True)
    listing.add_argument("--json", action="store_true")

    for name in ("accept-review", "reject-review"):
        child = sub.add_parser(name)
        child.add_argument("--root", required=True)
        child.add_argument("--id", required=True)
        child.add_argument("--reason", default="")
        child.add_argument("--manifest")

    decision = sub.add_parser("decision-choose")
    decision.add_argument("--root", required=True)
    decision.add_argument("--id", required=True)
    decision.add_argument("--choice", required=True)
    decision.add_argument("--reason", default="")

    ask = sub.add_parser("ask-answer")
    ask.add_argument("--root", required=True)
    ask.add_argument("--id", required=True)
    ask.add_argument("--answer", required=True)
    ask.add_argument("--reason", default="")

    drift = sub.add_parser("drift-revise")
    drift.add_argument("--root", required=True)
    drift.add_argument("--reason", required=True)
    drift.add_argument("--goal", default=None)
    drift.add_argument("--done-when", action="append", default=None,
                       help="replace done_when list (repeatable)")
    drift.add_argument("--approval", default=None)

    reproject = sub.add_parser("drift-reproject")
    reproject.add_argument("--root", required=True)
    reproject.add_argument("--reason", required=True)

    hitl_list = sub.add_parser("hitl-list")
    hitl_list.add_argument("--root", required=True)
    hitl_list.add_argument("--json", action="store_true")

    for name in ("hitl-approve", "hitl-reject", "hitl-revoke"):
        child = sub.add_parser(name)
        child.add_argument("--root", required=True)
        child.add_argument("--id", required=True)
        child.add_argument("--reason", default="")

    hitl_modify = sub.add_parser("hitl-modify")
    hitl_modify.add_argument("--root", required=True)
    hitl_modify.add_argument("--id", required=True)
    hitl_modify.add_argument("--params-json", default=None)
    hitl_modify.add_argument("--scope-json", default=None)
    hitl_modify.add_argument("--reason", default="")

    args = parser.parse_args(argv)
    if args.command == "hitl-list":
        store = HitlStore(args.root)
        records = store.list_requests()
        if args.json:
            print(json.dumps(records, ensure_ascii=False, indent=2))
        else:
            for record in records:
                print(
                    f"{record.get('id')} [{record.get('status')}] "
                    f"risk={record.get('risk')} kind={record.get('kind')} "
                    f"params={record.get('params')} "
                    f"reason={record.get('risk_reason', '')}")
        return 0
    if args.command in ("hitl-approve", "hitl-reject", "hitl-revoke"):
        store = HitlStore(args.root)
        try:
            if args.command == "hitl-approve":
                record = store.approve(
                    args.id, actor="user", reason=args.reason)
            elif args.command == "hitl-reject":
                record = store.reject(
                    args.id, actor="user", reason=args.reason)
            else:
                record = store.revoke(
                    args.id, actor="user", reason=args.reason)
        except HitlError as exc:
            print(f"hitl action failed: {exc}", file=sys.stderr)
            return 2
        print(f"hitl {record.get('status')}: {record.get('id')}")
        return 0
    if args.command == "hitl-modify":
        if args.params_json is None and args.scope_json is None:
            parser.error("hitl-modify needs --params-json or --scope-json")
        try:
            params = (json.loads(args.params_json)
                      if args.params_json is not None else None)
            scope = (json.loads(args.scope_json)
                     if args.scope_json is not None else None)
            if params is not None and not isinstance(params, dict):
                parser.error("--params-json must be a JSON object")
            if scope is not None and not isinstance(scope, dict):
                parser.error("--scope-json must be a JSON object")
            gate = HitlGate.attach(args.root)
            record = gate.amend(
                args.id, params=params, scope=scope, reason=args.reason)
        except (HitlError, json.JSONDecodeError) as exc:
            print(f"hitl modify failed: {exc}", file=sys.stderr)
            return 2
        print(
            f"hitl amended: {record.get('id')} "
            f"status={record.get('status')} risk={record.get('risk')}")
        return 0
    if args.command == "list":
        items = collect_human_items(args.root)
        if args.json:
            print(json.dumps([item.to_dict() for item in items],
                             ensure_ascii=False, indent=2))
        else:
            print(render_human_items(items), end="")
        return 0
    if args.command == "decision-choose":
        resolved = _driver(pathlib.Path(args.root).resolve()).resolve_decision(
            args.id, args.choice, args.reason)
        print(f"decision resolved: {resolved.id} = {resolved.status}")
        return 0
    if args.command == "ask-answer":
        root_path = pathlib.Path(args.root).resolve()
        result = answer_assumed_requirement(
            root_path, args.id, args.answer, args.reason)
        if (root_path / "plan.md").is_file():
            rolled = _driver(root_path).invalidate_requirement(args.id)
            print(f"requirement rework: restored={list(rolled.restored)} "
                  f"conflicts={list(rolled.conflicts)}")
        print(f"ask answer recorded: {result['question_id']} "
              f"claim={result['claim_id']}")
        return 0
    if args.command == "drift-revise":
        saved = _driver(pathlib.Path(args.root).resolve()).submit_revise(
            args.reason,
            goal=args.goal,
            done_when=(tuple(args.done_when)
                       if args.done_when is not None else None),
            approval=args.approval,
        )
        print(f"drift revise recorded: plan revision {saved.revision}")
        return 0
    if args.command == "drift-reproject":
        saved = _driver(pathlib.Path(args.root).resolve()).reproject(
            args.reason)
        print(f"drift baseline reset: plan revision {saved.revision}")
        return 0
    action = "accept" if args.command == "accept-review" else "reject"
    review_args = ["--root", args.root, "--id", args.id,
                   "--reason", args.reason]
    if args.manifest:
        review_args += ["--manifest", args.manifest]
    return review_main([action, *review_args])


if __name__ == "__main__":
    sys.exit(main())
