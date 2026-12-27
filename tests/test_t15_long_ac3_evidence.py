"""T15-LONG-AC3: human review, rollback and restart recovery evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-long-ac3"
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


def test_t15_long_ac3_manifest_and_human_recovery_result():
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
    assert result["step1_status"] == "review_blocked"
    assert result["step2_status"] == "review_blocked"
    assert result["after_t1_accept"]["execution_count_after_accept"] == 1
    assert result["after_t1_accept"]["open_review_items"] == []
    assert result["after_t2_reject"]["restored"] == ["src/calc_b.py"]
    assert result["after_t2_reject"]["task2_status"] == "active"
    assert result["retry_t2_status"] == "ok"
    assert result["driver3_run_status"] == "completed"
    assert result["t1_executions"] == 1
    assert result["t2_executions"] == 2
    assert result["t3_executions"] == 1
    assert result["final_review_queue"] == []
    assert result["final_pending_exists"] is False
    assert result["tokens"]["errors"] == 0
    assert (EVIDENCE / "attempts" / "attempt1-reviewer-leak" /
            "ws" / "review.queue.json").is_file()
    assert (EVIDENCE / "error-candidates" /
            "CAND-2026-12-27-human-accept-reviewer-leak.md").is_file()
