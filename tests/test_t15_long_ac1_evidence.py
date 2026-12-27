"""T15-LONG-AC1 evidence: non-A/B/C 6-task real acceptance."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-long-ac1"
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


def test_t15_long_ac1_manifest_and_result():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert result["prepare_status"] == "ready"
    assert result["run_status"] == "completed"
    assert len(result["tasks"]) == 6
    assert all(task["status"] == "done" for task in result["tasks"])
    assert result["reviews"][0]["verdict"] == "PROCEED"
    assert result["tokens"]["calls"] == 11
    assert result["tests_passed"] == 6
    assert [a["status"] for a in result["attempts"]] == [
        "prepare_failed", "needs_clarification", "completed",
    ]
    assert (EVIDENCE / "error-candidates" /
            "CAND-2026-12-27-planner-next-limit.md").is_file()
    assert (EVIDENCE / "error-candidates" /
            "CAND-2026-12-27-validation-only-done-when.md").is_file()
