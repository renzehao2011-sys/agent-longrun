"""T19 real-runtime constructed goal-drift trigger chain (2027-01-01)."""
from __future__ import annotations

import hashlib
import json
import pathlib

PACKET = (
    pathlib.Path(__file__).resolve().parent.parent
    / "acceptance" / "t19-natural-2027-01-01"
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


def test_t19_natural_real_runtime_chain():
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
    assert data["plan_task_count"] == 4
    assert data["reviewer_used"] is False
    assert data["warn"]["step"]["status"] == "ok"
    assert [step["status"] for step in data["revise"]["steps"]] == [
        "ok", "ok", "revise_required",
    ]
    assert data["human"]["step"]["status"] == "human_reproject_required"
    assert data["human"]["submit_revise_blocked"] is True
    assert data["recovery"]["all_done"] is True
    assert [step["task_id"] for step in data["recovery"]["steps"]] == ["T4"]
    assert data["final_pytest_exit"] == 0
    assert data["all_tasks_done"] is True
    assert data["tokens"]["calls"] == 19
    assert data["tokens"]["tokens_in"] == 274406
    assert data["tokens"]["tokens_out"] == 111886
    assert data["tokens"]["weighted_tokens"] == 5868706
    assert data["tokens"]["errors"] == 0
    assert data["constructed_drift_counts"] == {
        "drift.warn": 3,
        "drift.revise_required": 1,
        "drift.revise": 1,
        "drift.human_required": 1,
        "drift.reproject": 1,
    }
    natural = {
        item["evidence"]: item["drift_events"]
        for item in data["natural_fullruntime_drift"]
    }
    assert natural[
        "acceptance/t15-fullruntime-2026-12-31/agent-longrun-four/plan.events.jsonl"
    ] == []
    assert natural[
        "acceptance/t15-fullruntime-2026-12-31/agent-pap-six/plan.events.jsonl"
    ] == []
    assert natural[
        "acceptance/t15-fullruntime-2026-12-31/agent-pap-six-final/plan.events.jsonl"
    ] == ["drift.warn"]
    assert (PACKET / "logs" / "exit.txt").read_text(
        encoding="utf-8").strip() == "0"
