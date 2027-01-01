"""T9 natural two-round clarification on a real project task (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t9-natural-2027-01-01"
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


def test_t9_natural_two_rounds_and_execution():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))
    assert data["prepare_status"] == "ready"
    assert data["run_status"] == "completed"
    assert len(data["planning_rounds"]) == 2
    assert data["planning_rounds"][0]["assumed"] == ["A1"]
    assert data["planning_rounds"][1]["asked"] == ["A2"]
    assert len(data["questioner_calls"]) == 2
    assert data["questioner_calls"][1]["gaps"]
    assert data["planner_calls"][0]["gaps_out"]
    assert data["planner_calls"][1]["gaps_out"] == []
    assert data["final_tasks"][0]["requirement_refs"] == ["A1", "A2"]
    assert data["all_done"] is True
    assert data["final_pytest_exit"] == 0
    assert data["requirements_anchors"] == ["## A1", "## A2"]
    assert data["ask_queue_present"] is True
    assert data["requirement_behavior_check"]["parsed"] == {
        "multiple_active": "T2", "no_active_readiness": "T1",
    }
    assert data["source_changed"] is True
    assert data["tokens"] == {
        "calls": 6, "tokens_in": 20774, "tokens_out": 5364,
        "elapsed_ms": 23387.3, "errors": 0, "weighted_tokens": 288974,
        "reference_weighted_tokens": 42230,
    }
    assert (PACKET / "logs" / "exit.txt").read_text(
        encoding="utf-8").strip() == "0"
