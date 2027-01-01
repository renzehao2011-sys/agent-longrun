"""T9 real multi-turn questioner/clarify/planner/executor evidence."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t9-multiturn-2026-12-31"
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


def test_t9_multiturn_questioner_clarify_executor():
    listed = {}
    for line in (PACKET / "MANIFEST.sha256").read_text(
            encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    assert set(listed) == _files(PACKET)
    for rel, digest in listed.items():
        assert hashlib.sha256((PACKET / rel).read_bytes()).hexdigest() == digest
    data = json.loads((PACKET / "result.json").read_text(encoding="utf-8"))
    single = data["single_clarification"]
    assert single["prepare_status"] == "ready"
    assert single["planning_rounds"][0]["questions"] == 1
    assert single["planning_rounds"][0]["assumed"] == ["A1"]
    assert single["steps"][0]["status"] == "ok"
    assert single["final_all_done"] is True
    assert "return None" in single["final_source"]
    assert single["requirements_present"] and single["ask_queue_present"]
    multi = data["multi_round_execution"]
    assert multi["prepare_status"] == "ready"
    assert len(multi["questioner_calls"]) == 2
    assert multi["questioner_calls"][1]["question_count"] == 1
    assert multi["questioner_calls"][1]["gaps"]
    assert multi["replan_status"] == "ready"
    assert len(multi["short_planner_calls"]) == 2
    assert multi["steps_after_replan"][0]["status"] == "ok"
    assert multi["final_all_done"] is True
    assert [t["requirement_refs"] for t in multi["final_tasks"]] == [
        ["A1"], ["A2"]]
    assert "## A1" in multi["requirements_text"]
    assert "## A2" in multi["requirements_text"]
    assert "def snapshot" in multi["final_source"]
    assert '{"n": self.n}' in multi["final_source"]
