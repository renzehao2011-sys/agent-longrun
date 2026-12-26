"""T15-F6 fix evidence and planner budget contract."""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "acceptance" / "t31-f6-fix"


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


def test_t15_f6_manifest_and_real_smoke_result():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    summary = json.loads(
        (EVIDENCE / "summary.json").read_text(encoding="utf-8"))
    assert summary["tasks"][0]["exit_code"] == 0
    assert summary["tasks"][0]["status"] == "completed"
    plan = (EVIDENCE / "c" / "ws" / "plan.md").read_text(encoding="utf-8")
    assert "rounds: 3" in plan
    retry = json.loads(
        (EVIDENCE / "retry-real-smoke" / "result.json").read_text(
            encoding="utf-8"))
    assert retry["calls"] == 2
    assert retry["second_saw_feedback"] is True
    assert retry["second_saw_budget_error"] is True
    assert retry["final_budget_rounds"] >= retry["final_tasks"]
