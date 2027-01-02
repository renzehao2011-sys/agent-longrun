"""Deterministic terminal receipt for a T15/T19 run workspace.

The receipt is a derived, read-only snapshot of persisted run state:
status, done tasks, gates/tests, reviews, changed files, cost and missing
usage, plus a trace id.  It can be written by the driver before returning a
run result, or idempotently backfilled after a crash by tooling.
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

REPO = pathlib.Path(__file__).resolve().parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.run_summary import summarize

RECEIPT_FILE = "run.receipt.json"
RECEIPT_VERSION = "run-receipt-v1"


def receipt_path(root: str | pathlib.Path) -> pathlib.Path:
    return pathlib.Path(root) / RECEIPT_FILE


def _read_json(path: pathlib.Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _workspace_changes(root: pathlib.Path) -> dict:
    source_dir = root / "source.history"
    files: set[str] = set()
    by_task: dict[str, list[str]] = {}
    if source_dir.is_dir():
        for path in sorted(source_dir.glob("*.json")):
            data = _read_json(path)
            if not isinstance(data, dict):
                continue
            rels = sorted(
                set((data.get("pre") or {}).keys())
                | set((data.get("post") or {}).keys())
            )
            if rels:
                by_task[str(data.get("task_id") or path.stem)] = rels
                files.update(rels)
        return {
            "status": "known", "source": "source.history",
            "files": sorted(files), "count": len(files), "by_task": by_task,
        }
    patch = root / "final.patch"
    if patch.is_file():
        try:
            lines = patch.read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        for line in lines:
            if line.startswith("diff --git "):
                parts = line.split()
                if len(parts) >= 4 and parts[-1].startswith("b/"):
                    files.add(parts[-1][2:])
            elif line.startswith("+++ b/"):
                files.add(line[6:].strip())
        return {
            "status": "known", "source": "final.patch",
            "files": sorted(files), "count": len(files), "by_task": {},
        }
    return {
        "status": "unknown", "source": "missing",
        "files": None, "count": None, "by_task": {},
    }


def _derive_status(summary: dict, root: pathlib.Path) -> str:
    plan = summary.get("plan") or {}
    review = summary.get("review") or {}
    if (plan.get("status") == "known"
            and plan.get("tasks_total") == plan.get("tasks_done")):
        return "completed"
    drift = _read_json(root / "drift.state.json") or {}
    drift_status = str(drift.get("status", ""))
    if drift_status in ("revise_required", "human_reproject_required"):
        return drift_status
    if int(review.get("queue_open") or 0) > 0:
        return "human_review_needed"
    return "unknown"


def _trace_id(summary: dict, trace_id: str | None) -> tuple[str, str]:
    if trace_id:
        return str(trace_id), "arg"
    cost = summary.get("cost") or {}
    if cost.get("run_id"):
        return str(cost["run_id"]), str(cost.get("run_id_source") or "cost")
    return "unknown", "unknown"


def build_receipt(root: str | pathlib.Path, *,
                  status: str | None = None,
                  trace_id: str | None = None) -> dict:
    root = pathlib.Path(root).expanduser().resolve()
    summary = summarize(root)
    plan = summary.get("plan") or {}
    tasks = list(plan.get("tasks") or [])
    done_tasks = [
        {
            "id": task.get("id"),
            "verify": task.get("verify"),
            "evidence": list(task.get("evidence") or []),
        }
        for task in tasks if task.get("status") == "done"
    ]
    cost = summary.get("cost") or {}
    missing_usage = [
        key for key in ("calls", "tokens_in", "tokens_out", "weighted_tokens")
        if cost.get(key) is None
    ]
    trace, trace_source = _trace_id(summary, trace_id)
    derived_status = status or _derive_status(summary, root)
    return {
        "receipt_version": RECEIPT_VERSION,
        "trace_id": trace,
        "trace_id_source": trace_source,
        "status": derived_status,
        "done_tasks": done_tasks,
        "gates": {
            "verify_commands": (summary.get("tests") or {}).get(
                "verify_commands", []),
            "tasks_with_verify_pass": (summary.get("tests") or {}).get(
                "tasks_with_verify_pass"),
            "verify_failures": (summary.get("tests") or {}).get(
                "verify_failures", []),
        },
        "reviews": {
            "review_count": (summary.get("review") or {}).get("review_count"),
            "latest_review_id": (summary.get("review") or {}).get(
                "latest_review_id"),
            "latest_verdict": (summary.get("review") or {}).get(
                "latest_verdict"),
            "queue_open": (summary.get("review") or {}).get("queue_open"),
            "queue_resolved": (summary.get("review") or {}).get(
                "queue_resolved"),
            "latest_findings": (summary.get("review") or {}).get(
                "latest_findings", []),
        },
        "runtime_log": summary.get("runtime_log"),
        "workspace_changes": _workspace_changes(root),
        "cost": cost,
        "missing_usage": missing_usage,
        "steps": summary.get("steps"),
        "failures": summary.get("failures"),
        "unknowns": summary.get("unknowns"),
    }


def write_receipt(root: str | pathlib.Path, *,
                  status: str | None = None,
                  trace_id: str | None = None) -> dict:
    root = pathlib.Path(root).expanduser().resolve()
    receipt = build_receipt(root, status=status, trace_id=trace_id)
    root.mkdir(parents=True, exist_ok=True)
    path = receipt_path(root)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    tmp.replace(path)
    return receipt


def read_receipt(root: str | pathlib.Path):
    data = _read_json(receipt_path(root))
    if not isinstance(data, dict):
        return None
    if data.get("receipt_version") != RECEIPT_VERSION:
        return None
    return data


def ensure_receipt(root: str | pathlib.Path, *,
                   status: str | None = None,
                   trace_id: str | None = None) -> dict:
    """Backfill only when missing/corrupt; an existing valid receipt is kept."""
    existing = read_receipt(root)
    if existing is not None and status is None and trace_id is None:
        return existing
    return write_receipt(root, status=status, trace_id=trace_id)
