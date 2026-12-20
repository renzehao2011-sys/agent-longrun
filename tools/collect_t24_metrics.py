#!/usr/bin/env python3
"""Collect T24 calibration metrics from T15 rerun output directories.

A rerun base directory is the output of tools/rerun_real.py (summary.json +
<kind>/ws/). A raw task workspace (containing plan.events.jsonl) is also
accepted. This tool is offline and never calls a model.

Usage:
    python3 tools/collect_t24_metrics.py /tmp/t15-rerun-real-xxxx
    python3 tools/collect_t24_metrics.py /tmp/t15-rerun-1 /tmp/t15-rerun-2 \
        --out /tmp/t24-metrics.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from plan_state import parse_plan  # noqa: E402


def _json_lines(path: pathlib.Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    items: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            items.append(item)
    return items


def _cost_metrics(root: pathlib.Path) -> dict[str, Any]:
    entries = _json_lines(root / "cost.jsonl")
    return {
        "calls": len(entries),
        "tokens_in": sum(int(e.get("tokens_in", 0) or 0) for e in entries),
        "tokens_out": sum(int(e.get("tokens_out", 0) or 0) for e in entries),
        "elapsed_ms": round(sum(float(e.get("elapsed_ms", 0) or 0) for e in entries), 1),
    }


def _plan_metrics(root: pathlib.Path) -> dict[str, Any]:
    plan_path = root / "plan.md"
    if not plan_path.is_file():
        return {"tasks_total": 0, "tasks_done": 0}
    try:
        plan = parse_plan(plan_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"tasks_total": 0, "tasks_done": 0}
    return {
        "tasks_total": len(plan.tasks),
        "tasks_done": sum(task.status == "done" for task in plan.tasks),
    }


def _run_result(log_path: pathlib.Path) -> str:
    if not log_path.is_file():
        return ""
    result = ""
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("run: ", "prepare: ")):
            result = line.strip()
    return result


def collect_workspace(root: pathlib.Path) -> dict[str, Any]:
    events = _json_lines(root / "plan.events.jsonl")
    event_counts = Counter(str(event.get("kind", "")) for event in events)
    state: dict[str, Any] = {}
    state_path = root / "drift.state.json"
    if state_path.is_file():
        try:
            raw = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
        state = {
            "drift_status": raw.get("status", ""),
            "unmapped_streak": int(raw.get("unmapped_streak", 0) or 0),
            "done_when_changes_after_revise": int(
                raw.get("done_when_changes_after_revise", 0) or 0),
            "revise_history_count": len(raw.get("revise_history") or []),
        }
    run_log = ""
    if (root / "run.log.md").is_file():
        run_log = (root / "run.log.md").read_text(encoding="utf-8")
    result = {
        "events_total": len(events),
        "event_kinds": dict(sorted(event_counts.items())),
        "drift_warn": event_counts["drift.warn"],
        "drift_revise_required": event_counts["drift.revise_required"],
        "drift_human_required": event_counts["drift.human_required"],
        "drift_reproject": event_counts["drift.reproject"],
        "budget_warnings": run_log.count("成本预警"),
        "decision_progress_reviewed": event_counts["decision.progress_reviewed"],
        "decision_reviewed": event_counts["decision.reviewed"],
        "decision_assumed": event_counts["decision.assumed"],
        "decision_rework": event_counts["decision.rework"],
        **state,
        **_plan_metrics(root),
        **_cost_metrics(root),
    }
    return result


def collect_base(base: pathlib.Path) -> list[dict[str, Any]]:
    summary_path = base / "summary.json"
    if summary_path.is_file():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        records = []
        for task in summary.get("tasks", []):
            workspace = pathlib.Path(task.get("workspace", ""))
            record = {
                "kind": task.get("kind", ""),
                "workspace": str(workspace),
                "status": task.get("status", ""),
                "exit_code": task.get("exit_code"),
                "log": task.get("log", ""),
                "run_result": _run_result(pathlib.Path(task.get("log", ""))),
                "base": str(base),
                "model": summary.get("model", ""),
                "reviewer": summary.get("reviewer", ""),
                "review_mode": summary.get("review_mode", ""),
                **collect_workspace(workspace),
            }
            records.append(record)
        return records
    if (base / "plan.events.jsonl").is_file():
        return [{
            "kind": base.parent.name,
            "workspace": str(base),
            "status": "",
            "exit_code": None,
            "base": str(base.parent),
            **collect_workspace(base),
        }]
    raise SystemExit(f"not a rerun base or workspace (no summary.json/plan.events.jsonl): {base}")


def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    keys = (
        "drift_warn", "drift_revise_required", "drift_human_required",
        "drift_reproject", "budget_warnings", "decision_progress_reviewed",
        "decision_reviewed", "decision_assumed", "decision_rework",
        "calls", "tokens_in", "tokens_out", "tasks_total", "tasks_done",
    )
    totals = {
        key: sum(int(record.get(key, 0) or 0) for record in records)
        for key in keys
    }
    totals["elapsed_ms"] = round(
        sum(float(record.get("elapsed_ms", 0) or 0) for record in records), 1)
    totals["runs"] = len(records)
    totals["completed"] = sum(record.get("exit_code") == 0 for record in records)
    totals["failed"] = sum(
        record.get("exit_code") not in (None, 0) for record in records)
    totals["needs_clarification"] = sum(
        "needs_clarification" in str(record.get("status", ""))
        or "needs_clarification" in str(record.get("run_result", ""))
        for record in records
    )
    return totals


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="collect-t24-metrics")
    parser.add_argument("bases", nargs="+", help="rerun base dirs or task workspaces")
    parser.add_argument("--out", default=None, help="write JSON here instead of stdout")
    args = parser.parse_args(argv)
    records: list[dict[str, Any]] = []
    for raw in args.bases:
        path = pathlib.Path(raw).resolve()
        if not path.exists():
            raise SystemExit(f"path does not exist: {path}")
        records.extend(collect_base(path))
    payload = {
        "runs": records,
        "aggregate": aggregate(records),
        "note": "Offline metrics only; not a T15/T19/T20 acceptance verdict.",
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out = pathlib.Path(args.out)
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
