"""Guard evidence for the real --real run through run_real_project."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "v11-run-tool-real-2027-01-01"
)


def _files(root: pathlib.Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != "MANIFEST.sha256"
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
        and path.suffix != ".pyc"
    }


def test_v11_run_tool_real_evidence():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    summary = json.loads((PACKET / "summary.json").read_text(encoding="utf-8"))
    assert summary["dry_run"] is False
    assert summary["real_enabled"] is True
    assert summary["exit_code"] == 0
    run_summary = summary["run_summary"]
    assert run_summary["plan"]["tasks_done"] == 4
    assert run_summary["plan"]["tasks_total"] == 4
    assert run_summary["cost"]["calls"] == 20
    assert run_summary["cost"]["tokens_in"] == 275659
    assert run_summary["cost"]["tokens_out"] == 81677
    assert run_summary["cost"]["weighted_tokens"] == 4359509
    assert run_summary["cost"]["errors"] == 0
    assert run_summary["receipt"]["status"] == "present"
    assert run_summary["receipt"]["receipt_status"] == "completed"
    assert run_summary["receipt"]["trace_id"] == "run-1798815970459989634"
    receipt = json.loads((PACKET / "run.receipt.json").read_text(
        encoding="utf-8"))
    assert receipt["receipt_version"] == "run-receipt-v1"
    assert receipt["status"] == "completed"
    assert [task["id"] for task in receipt["done_tasks"]] == [
        "T1", "T2", "T3", "T4"]
    assert receipt["workspace_changes"]["count"] == 4
    assert receipt["workspace_changes"]["files"] == [
        "core/executor.py", "core/llm.py", "core/protocol.py",
        "core/worker.py"]
    assert receipt["missing_usage"] == []
    assert "context.budget_ratio" in receipt["unknowns"]
