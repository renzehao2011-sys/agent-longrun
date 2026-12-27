"""T15-LONG-AC2: multi-big-step short planner acceptance evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

EVIDENCE = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t15-long-ac2"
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


def test_t15_long_ac2_manifest_and_multi_big_step_result():
    listed = {}
    for line in (EVIDENCE / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(EVIDENCE)
    for rel, digest in listed.items():
        assert hashlib.sha256((EVIDENCE / rel).read_bytes()).hexdigest() == digest
    result = json.loads((EVIDENCE / "result.json").read_text(encoding="utf-8"))
    assert result["run_status"] == "completed"
    assert len(result["final_tasks"]) == 8
    assert all(t["status"] == "done" for t in result["final_tasks"])
    assert result["short_planner_calls"] == 3
    assert [r["new_tasks"] for r in result["replans"]] == [
        ["T5", "T6"], ["T7", "T8"],
    ]
    assert result["steps"][-1]["task_id"] == "T8"
