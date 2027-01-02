#!/usr/bin/env python3
"""One-page summary of a T15/T19 run workspace.

Reads only persisted evidence:

- ``plan.md`` / ``plan.events.jsonl`` for the plan and step records;
- ``cost.jsonl`` (+ ``cost.run`` marker) for cumulative spend;
- ``context.archive.json`` for current archive entries/compartments;
- ``review.queue.json`` and ``reviews/*.json`` for review verdict/failures;
- task evidence in ``plan.md`` for verify/test outcomes.

Missing usage is reported as ``unknown`` rather than invented as zero.
The tool is read-only and does not change the existing workspace format.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from cost_ledger import REFERENCE_OUTPUT_TOKEN_WEIGHT, weighted_tokens
from plan_state import parse_plan


def _read_jsonl(path: pathlib.Path) -> list[dict]:
    if not path.is_file():
        return []
    out: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            out.append(item)
    return out


def _read_json(path: pathlib.Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _plan_summary(root: pathlib.Path) -> tuple[dict, list[dict]]:
    plan_path = root / "plan.md"
    if not plan_path.is_file():
        return {"status": "unknown", "reason": "plan.md missing"}, []
    try:
        plan = parse_plan(plan_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"status": "unknown", "reason": f"plan.md unreadable: {exc}"}, []
    tasks = [
        {
            "id": task.id,
            "status": task.status,
            "verify": task.verify,
            "done_when": task.done_when,
            "requirement_refs": list(task.requirement_refs),
            "evidence": list(task.evidence),
        }
        for task in plan.tasks
    ]
    return {
        "status": "known",
        "revision": plan.revision,
        "now": plan.now,
        "tasks_done": sum(1 for task in plan.tasks if task.status == "done"),
        "tasks_total": len(plan.tasks),
        "task_statuses": {task.id: task.status for task in plan.tasks},
        "tasks": tasks,
        "budget": dict(plan.budget or {}),
    }, tasks


def _cost_summary(root: pathlib.Path, run_id: str | None) -> tuple[dict, str]:
    cost_path = root / "cost.jsonl"
    if not cost_path.is_file():
        return {
            "status": "unknown", "reason": "cost.jsonl missing",
            "run_id": run_id, "calls": None, "tokens_in": None,
            "tokens_out": None, "weighted_tokens": None,
            "reference_weighted_tokens": None, "errors": None,
            "by_component": {},
        }, "missing"
    entries = _read_jsonl(cost_path)
    source = "arg"
    if run_id is None:
        marker = root / "cost.run"
        marker_text = ""
        if marker.is_file():
            marker_text = marker.read_text(encoding="utf-8").strip()
        if marker_text:
            run_id = marker_text
            source = "cost.run"
        elif entries:
            for item in reversed(entries):
                if item.get("run_id"):
                    run_id = str(item["run_id"])
                    source = "last_entry"
                    break
    selected = [item for item in entries if run_id is None
                or item.get("run_id") == run_id]
    if not selected:
        return {
            "status": "unknown",
            "reason": "no matching cost entries",
            "run_id": run_id, "run_id_source": source,
            "calls": None, "tokens_in": None, "tokens_out": None,
            "weighted_tokens": None, "reference_weighted_tokens": None,
            "errors": None, "by_component": {},
        }, source

    def _blank() -> dict:
        return {
            "calls": 0, "tokens_in": 0, "tokens_out": 0,
            "elapsed_ms": 0.0, "errors": 0,
        }

    total = _blank()
    by_component: dict[str, dict] = {}
    for item in selected:
        component = str(item.get("component", "unknown"))
        bucket = by_component.setdefault(component, _blank())
        for target in (bucket, total):
            target["calls"] += 1
            target["tokens_in"] += int(item.get("tokens_in", 0) or 0)
            target["tokens_out"] += int(item.get("tokens_out", 0) or 0)
            target["elapsed_ms"] += float(item.get("elapsed_ms", 0) or 0)
            target["errors"] += 0 if item.get("ok", True) else 1
    for values in (*by_component.values(), total):
        values["elapsed_ms"] = round(values["elapsed_ms"], 1)
        values["weighted_tokens"] = weighted_tokens(
            values["tokens_in"], values["tokens_out"])
        values["reference_weighted_tokens"] = weighted_tokens(
            values["tokens_in"], values["tokens_out"],
            REFERENCE_OUTPUT_TOKEN_WEIGHT)
    return {
        "status": "known",
        "run_id": run_id,
        "run_id_source": source,
        **total,
        "by_component": by_component,
    }, source


def _steps_summary(root: pathlib.Path) -> dict:
    events_path = root / "plan.events.jsonl"
    if not events_path.is_file():
        return {"status": "unknown", "count": None,
                "source": "plan.events.jsonl missing"}
    events = _read_jsonl(events_path)
    count = 0
    for event in events:
        kind = str(event.get("kind", ""))
        data = event.get("data") or {}
        note = str(data.get("note", ""))
        if kind == "step.done" or (
                kind == "plan.updated" and note.startswith("events=")):
            count += 1
    return {"status": "known", "count": count, "source": "plan.events.jsonl"}


def _tests_summary(tasks: list[dict]) -> dict:
    if not tasks:
        return {"status": "unknown", "verify_commands": [],
                "tasks_with_verify_pass": 0, "verify_failures": []}
    commands: list[str] = []
    failures: list[dict] = []
    passed = 0
    for task in tasks:
        if task.get("verify") and task["verify"] not in commands:
            commands.append(task["verify"])
        evidence = task.get("evidence") or []
        for item in evidence:
            text = str(item)
            if text.startswith("verify:FAIL"):
                failures.append({"task_id": task["id"], "evidence": text})
            elif text.startswith("verify:PASS"):
                passed += 1
    return {
        "status": "known",
        "verify_commands": commands,
        "tasks_with_verify_pass": passed,
        "verify_failures": failures,
    }


def _review_summary(root: pathlib.Path, tasks: list[dict]) -> tuple[dict, dict]:
    reviews: list[dict] = []
    review_dir = root / "reviews"
    files = sorted(
        review_dir.glob("*.json"),
        key=lambda path: (path.stat().st_mtime_ns, path.name),
    ) if review_dir.is_dir() else []
    for path in files:
        payload = _read_json(path)
        if not isinstance(payload, dict):
            continue
        report = payload.get("report") if isinstance(
            payload.get("report"), dict) else payload
        if not isinstance(report, dict):
            continue
        reviews.append({
            "file": path.name,
            "review_id": report.get("review_id"),
            "verdict": report.get("verdict"),
            "findings": report.get("findings") or [],
            "node": report.get("node") or {},
            "summary": report.get("summary", ""),
        })

    queue_path = root / "review.queue.json"
    queue_payload = _read_json(queue_path)
    queue_items: list[dict] = []
    if isinstance(queue_payload, dict):
        raw = queue_payload.get("items")
    elif isinstance(queue_payload, list):
        raw = queue_payload
    else:
        raw = None
    if isinstance(raw, list):
        queue_items = [item for item in raw if isinstance(item, dict)]
    open_items = [item for item in queue_items
                  if str(item.get("status", "open")) == "open"]
    resolved_items = [item for item in queue_items
                      if str(item.get("status", "open")) != "open"]

    latest = reviews[-1] if reviews else None
    latest_verdict = latest.get("verdict") if latest else None
    if not latest_verdict:
        for item in reversed(queue_items):
            report = item.get("report")
            if isinstance(report, dict) and report.get("verdict"):
                latest_verdict = report.get("verdict")
                break
    if latest_verdict is None:
        latest_verdict = "none" if (reviews or queue_items) else "unknown"
    findings = []
    if latest:
        findings = [
            {
                "id": finding.get("id"),
                "category": finding.get("category"),
                "severity": finding.get("severity"),
                "location": finding.get("location"),
            }
            for finding in (latest.get("findings") or [])
            if isinstance(finding, dict)
        ]
    review = {
        "status": "known" if reviews or queue_items or queue_path.is_file()
        else "unknown",
        "review_count": len(reviews),
        "latest_review_id": latest.get("review_id") if latest else None,
        "latest_verdict": latest_verdict,
        "latest_findings": findings,
        "queue_present": queue_path.is_file(),
        "queue_open": len(open_items),
        "queue_resolved": len(resolved_items),
        "queue_items": queue_items,
    }
    failures = {
        "open_review_items": [
            {
                "id": item.get("id"),
                "task_id": item.get("task_id"),
                "kind": item.get("kind"),
                "reason": item.get("reason", ""),
            }
            for item in open_items
        ],
        "latest_review_findings": findings,
        "verify_failures": _tests_summary(tasks)["verify_failures"],
        "unfinished_tasks": [
            {"id": task["id"], "status": task["status"]}
            for task in tasks if task.get("status") != "done"
        ],
    }
    return review, failures


def _context_summary(root: pathlib.Path) -> dict:
    archive_path = root / "context.archive.json"
    if not archive_path.is_file():
        return {
            "status": "unknown", "entries": None, "live_entries": None,
            "compartments": None, "context_budget_tokens": "unknown",
            "context_occupancy_tokens": "unknown",
            "context_budget_ratio": "unknown",
            "reason": "context.archive.json missing",
        }
    payload = _read_json(archive_path)
    if not isinstance(payload, dict):
        return {
            "status": "unknown", "entries": None, "live_entries": None,
            "compartments": None, "context_budget_tokens": "unknown",
            "context_occupancy_tokens": "unknown",
            "context_budget_ratio": "unknown",
            "reason": "context.archive.json unreadable",
        }
    entries = payload.get("entries") or []
    compartments = payload.get("compartments") or []
    live = [
        entry for entry in entries
        if isinstance(entry, dict) and entry.get("state") == "live"
    ]
    return {
        "status": "known",
        "entries": len(entries),
        "live_entries": len(live),
        "compartments": len(compartments),
        "context_budget_tokens": "unknown",
        "context_occupancy_tokens": "unknown",
        "context_budget_ratio": "unknown",
        "reason": ("context.archive.json has entries/compartments; persisted "
                   "token occupancy/budget is not recorded"),
    }


def _runtime_log_summary(root: pathlib.Path) -> dict:
    path = root / "runtime.events.jsonl"
    if not path.is_file():
        return {
            "status": "unknown", "path": str(path), "events": None,
            "by_event": {}, "latest_review": None,
            "reason": "runtime.events.jsonl missing",
        }
    entries = _read_jsonl(path)
    by_event: dict[str, int] = {}
    latest_review = None
    for entry in entries:
        kind = str(entry.get("event", ""))
        by_event[kind] = by_event.get(kind, 0) + 1
        if kind == "review.run":
            data = entry.get("data") or {}
            latest_review = {
                "verdict": data.get("verdict"),
                "ok": data.get("ok"),
                "reviewer": data.get("reviewer") or {},
                "archive_path": data.get("archive_path", ""),
                "source": entry.get("source", ""),
            }
    return {
        "status": "known", "path": str(path), "events": len(entries),
        "by_event": by_event, "latest_review": latest_review,
    }


def summarize(root: str | pathlib.Path, run_id: str | None = None) -> dict:
    root = pathlib.Path(root).expanduser().resolve()
    plan, tasks = _plan_summary(root)
    cost, _ = _cost_summary(root, run_id)
    steps = _steps_summary(root)
    tests = _tests_summary(tasks)
    review, failures = _review_summary(root, tasks)
    context = _context_summary(root)
    runtime_log = _runtime_log_summary(root)
    receipt_payload = _read_json(root / "run.receipt.json")
    if (isinstance(receipt_payload, dict)
            and receipt_payload.get("receipt_version")):
        receipt = {
            "status": "present",
            "path": str(root / "run.receipt.json"),
            "receipt_status": receipt_payload.get("status"),
            "trace_id": receipt_payload.get("trace_id"),
            "changed_file_count": (
                receipt_payload.get("workspace_changes") or {}
            ).get("count"),
        }
    else:
        receipt = {
            "status": "missing",
            "path": str(root / "run.receipt.json"),
            "receipt_status": None,
            "trace_id": "unknown",
            "changed_file_count": None,
        }
    unknowns: list[str] = []
    if plan.get("status") == "unknown":
        unknowns.append("plan")
    if cost.get("status") == "unknown":
        unknowns.append("cost")
    if steps.get("status") == "unknown":
        unknowns.append("steps")
    if context.get("status") == "unknown":
        unknowns.append("context.entries")
    if context.get("context_budget_ratio") == "unknown":
        unknowns.append("context.budget_ratio")
    if context.get("context_occupancy_tokens") == "unknown":
        unknowns.append("context.occupancy_tokens")
    blocker_count = sum(len(failures.get(key) or []) for key in (
        "open_review_items", "verify_failures", "unfinished_tasks",
    ))
    return {
        "root": str(root),
        "plan": plan,
        "steps": steps,
        "cost": cost,
        "context": context,
        "review": review,
        "tests": tests,
        "runtime_log": runtime_log,
        "receipt": receipt,
        "failures": failures,
        "failure_count": blocker_count,
        "unknowns": unknowns,
    }


def render_text(summary: dict) -> str:
    plan = summary.get("plan") or {}
    cost = summary.get("cost") or {}
    context = summary.get("context") or {}
    review = summary.get("review") or {}
    steps = summary.get("steps") or {}
    tests = summary.get("tests") or {}
    failures = summary.get("failures") or {}
    receipt = summary.get("receipt") or {}
    runtime_log = summary.get("runtime_log") or {}

    def _cost_value(key: str) -> str:
        value = cost.get(key)
        return "unknown" if value is None else str(value)

    if plan.get("status") == "known":
        plan_line = (
            f"plan: {plan.get('tasks_done')}/{plan.get('tasks_total')} done, "
            f"revision={plan.get('revision')}, now={plan.get('now')!r}"
        )
    else:
        plan_line = f"plan: unknown ({plan.get('reason', 'missing')})"
    if steps.get("status") == "known":
        steps_line = f"steps: {steps.get('count')} ({steps.get('source')})"
    else:
        steps_line = f"steps: unknown ({steps.get('source', 'missing')})"
    cost_line = (
        f"cost: calls={_cost_value('calls')}, tokens_in={_cost_value('tokens_in')}, "
        f"tokens_out={_cost_value('tokens_out')}, "
        f"weighted={_cost_value('weighted_tokens')}, errors={_cost_value('errors')}, "
        f"run_id={cost.get('run_id') or 'unknown'}"
    )
    if context.get("status") == "known":
        context_line = (
            f"context: entries={context.get('entries')}, "
            f"live={context.get('live_entries')}, "
            f"compartments={context.get('compartments')}, "
            f"budget_ratio={context.get('context_budget_ratio')}"
        )
    else:
        context_line = "context: entries=unknown, budget_ratio=unknown"
    review_line = (
        f"review: latest={review.get('latest_verdict', 'unknown')}, "
        f"reviews={review.get('review_count')}, "
        f"queue_open={review.get('queue_open')}, "
        f"queue_resolved={review.get('queue_resolved')}, "
        f"latest_findings={len(review.get('latest_findings') or [])}"
    )
    tests_line = (
        f"tests: verify_commands={len(tests.get('verify_commands') or [])}, "
        f"verify_pass={tests.get('tasks_with_verify_pass')}, "
        f"verify_failures={len(tests.get('verify_failures') or [])}"
    )
    receipt_line = (
        f"receipt: {receipt.get('status', 'missing')}, "
        f"status={receipt.get('receipt_status', 'unknown')}, "
        f"trace_id={receipt.get('trace_id', 'unknown')}, "
        f"changed_files={receipt.get('changed_file_count')}"
    )
    failure_count = summary.get("failure_count", 0)
    failures_line = (
        f"failures: {failure_count} "
        f"(open_review_items={len(failures.get('open_review_items') or [])}, "
        f"verify_failures={len(failures.get('verify_failures') or [])}, "
        f"unfinished_tasks={len(failures.get('unfinished_tasks') or [])}; "
        f"latest_findings={len(review.get('latest_findings') or [])})"
    )
    unknowns_line = "unknowns: " + (", ".join(summary.get("unknowns") or [])
                                    if summary.get("unknowns") else "none")
    runtime_log_line = (
        f"runtime_log: {runtime_log.get('status', 'unknown')}, "
        f"events={runtime_log.get('events')}, "
        f"reviews={(runtime_log.get('by_event') or {}).get('review.run', 0)}, "
        f"gates={(runtime_log.get('by_event') or {}).get('gate.run', 0)}"
    )
    return "\n".join([
        f"root: {summary.get('root')}",
        plan_line,
        steps_line,
        cost_line,
        context_line,
        review_line,
        tests_line,
        runtime_log_line,
        receipt_line,
        failures_line,
        unknowns_line,
    ])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="run-summary",
        description="One-page summary of a T15/T19 run workspace.",
    )
    parser.add_argument("root", help="workspace or acceptance evidence directory")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    summary = summarize(root, run_id=args.run_id)
    if args.as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(render_text(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
