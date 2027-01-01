"""T15-LONG-AC5: real every-step O4, gates and SIGKILL recovery evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-long-ac5"
)


def _files(root: pathlib.Path) -> set[str]:
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != "MANIFEST.sha256"
        and path.name != "app.db"
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
        and path.suffix != ".pyc"
    }


def test_t15_long_ac5_manifest_and_sigkill_recovery():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    killed = result["killed_run"]
    assert killed["returncode"] == -9
    assert killed["marker_exists"] is True
    assert killed["review_pending_exists"] is True
    assert killed["plan_tasks"][0] == {"id": "T1", "status": "active"}
    assert [c["task_id"] for c in killed["executor_calls"]] == ["T1"]
    assert killed["review_attempts"][0]["phase"] == "kill"

    resume = result["resume_result"]
    assert resume["run_status"] == "completed"
    assert [t["status"] for t in resume["final_tasks"]] == ["done"] * 4
    assert len(result["review_files"]) == 4
    assert all(r["verdict"] == "PROCEED" and r["findings"] == 0
               for r in result["review_files"])
    assert [c["task_id"] for c in result["executor_calls"]] == [
        "T1", "T2", "T3", "T4",
    ]
    assert result["review_pending_exists_final"] is False
    assert resume["tokens"]["errors"] == 0
    assert (EVIDENCE / "attempts" / "attempt1-milestone-gate" /
            "README.md").is_file()
    assert (EVIDENCE / "error-candidates" /
            "CAND-2026-12-27-every-step-review-milestone-gate.md").is_file()
