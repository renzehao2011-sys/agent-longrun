"""Agent-longrun snapshot real-task trajectory evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-agent-longrun-long"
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


def test_agent_longrun_long_manifest_and_results():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    completed = json.loads(
        (EVIDENCE / "attempts" / "long4-4task-completed" / "result.json")
        .read_text(encoding="utf-8"))
    assert completed["run_status"] == "completed"
    assert completed["final_pytest_exit"] == 0
    assert all(task["status"] == "done" for task in completed["final_tasks"])
    assert completed["archive_entry_count"] == 8
    assert completed["archive_compartments"] == 1
    truncated = json.loads(
        (EVIDENCE / "attempts" / "long2-3task-truncated" / "result.json")
        .read_text(encoding="utf-8"))
    assert truncated["run_status"] == "failed"
    assert truncated["final_pytest_exit"] == 1
    for crash, needle in (
        ("long1-secret-guard-crash", "LLMConfigError"),
        ("long3-http-exception-crash", "IncompleteRead"),
    ):
        directory = EVIDENCE / "attempts" / crash
        assert not (directory / "result.json").exists()
        assert needle in (directory / "run.log").read_text(encoding="utf-8")
